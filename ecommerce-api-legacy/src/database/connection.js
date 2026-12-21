const { AsyncLocalStorage } = require('async_hooks');
const sqlite3 = require('sqlite3');

// Wrapper Promise sobre o driver de callbacks do sqlite3.
function openDatabase(filename) {
    return new Promise((resolve, reject) => {
        const raw = new sqlite3.Database(filename, (err) => (err ? reject(err) : resolve(wrap(raw))));
    });
}

function wrap(raw) {
    const rawRun = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            return resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
    const rawGet = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
    const rawAll = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
    const close = () => new Promise((resolve, reject) => {
        raw.close((err) => (err ? reject(err) : resolve()));
    });

    // Uma única conexão é compartilhada: transações e comandos avulsos passam por uma fila, para que
    // ninguém leia dados ainda não confirmados nem escreva no meio da transação de outra requisição.
    // Comandos feitos dentro da própria transação (identificada pelo contexto async) vão direto.
    const insideTransaction = new AsyncLocalStorage();
    let queue = Promise.resolve();
    const enqueue = (work) => {
        const result = queue.then(work);
        queue = result.catch(() => {});
        return result;
    };
    const queued = (command) => (sql, params) => (
        insideTransaction.getStore() ? command(sql, params) : enqueue(() => command(sql, params))
    );
    const run = queued(rawRun);
    const get = queued(rawGet);
    const all = queued(rawAll);

    const transaction = (work) => enqueue(() => insideTransaction.run(true, async () => {
        await rawRun('BEGIN');
        try {
            const value = await work();
            await rawRun('COMMIT');
            return value;
        } catch (err) {
            await rawRun('ROLLBACK');
            throw err;
        }
    }));

    return { run, get, all, close, transaction };
}

module.exports = { openDatabase };
