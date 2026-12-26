const sqlite3 = require('sqlite3');
const KeyedLock = require('../utils/keyedLock');

function promisifyDriver(driver) {
    return {
        run: (sql, params = []) => new Promise((resolve, reject) => {
            driver.run(sql, params, function onRun(err) {
                if (err) return reject(err);
                return resolve({ lastID: this.lastID, changes: this.changes });
            });
        }),
        get: (sql, params = []) => new Promise((resolve, reject) => {
            driver.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
        }),
        all: (sql, params = []) => new Promise((resolve, reject) => {
            driver.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
        }),
    };
}

// A conexão é única: tudo passa pela mesma fila para que nenhuma leitura
// concorrente enxergue dados de uma transação ainda não confirmada.
function createDatabase(filename) {
    const driver = new sqlite3.Database(filename);
    const raw = promisifyDriver(driver);
    const queue = new KeyedLock();
    const enqueue = (task) => queue.run('connection', task);

    return {
        run: (sql, params) => enqueue(() => raw.run(sql, params)),
        get: (sql, params) => enqueue(() => raw.get(sql, params)),
        all: (sql, params) => enqueue(() => raw.all(sql, params)),
        // `work` recebe a conexão direta e deve usá-la em todos os comandos.
        transaction: (work) => enqueue(async () => {
            await raw.run('BEGIN');
            try {
                const result = await work(raw);
                await raw.run('COMMIT');
                return result;
            } catch (error) {
                // Se o SQLite já desfez a transação, o erro original é o que importa.
                await raw.run('ROLLBACK').catch(() => {});
                throw error;
            }
        }),
        close: () => enqueue(() => new Promise((resolve, reject) => {
            driver.close((err) => (err ? reject(err) : resolve()));
        })),
    };
}

module.exports = createDatabase;
