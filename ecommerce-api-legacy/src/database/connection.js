const sqlite3 = require('sqlite3');
const { AsyncLocalStorage } = require('async_hooks');

// Wrapper Promise sobre o driver de callbacks do sqlite3.
// Há uma única conexão: comandos avulsos e transações passam pela mesma fila, e os comandos
// de dentro de uma transação (identificados via AsyncLocalStorage) rodam direto, sem esperar a fila.
class Database {
    constructor(raw) {
        this.raw = raw;
        this.queue = Promise.resolve();
        this.txContext = new AsyncLocalStorage();
    }

    static open(filename = ':memory:') {
        return new Promise((resolve, reject) => {
            const raw = new sqlite3.Database(filename, (err) => (err ? reject(err) : resolve(new Database(raw))));
        });
    }

    run(sql, params = []) { return this.#dispatch(() => this.#run(sql, params)); }
    get(sql, params = []) { return this.#dispatch(() => this.#call('get', sql, params)); }
    all(sql, params = []) { return this.#dispatch(() => this.#call('all', sql, params)); }
    exec(sql) { return this.#dispatch(() => new Promise((resolve, reject) => this.raw.exec(sql, (err) => (err ? reject(err) : resolve())))); }

    // Executa fn dentro de BEGIN/COMMIT; qualquer exceção faz ROLLBACK e é relançada.
    transaction(fn) {
        if (this.txContext.getStore()) return fn();
        return this.#enqueue(() => this.txContext.run(true, async () => {
            await this.#run('BEGIN IMMEDIATE');
            try {
                const result = await fn();
                await this.#run('COMMIT');
                return result;
            } catch (err) {
                await this.#run('ROLLBACK');
                throw err;
            }
        }));
    }

    close() {
        return this.#enqueue(() => new Promise((resolve, reject) => this.raw.close((err) => (err ? reject(err) : resolve()))));
    }

    #dispatch(task) {
        return this.txContext.getStore() ? task() : this.#enqueue(task);
    }

    #enqueue(task) {
        const result = this.queue.then(task);
        this.queue = result.catch(() => {});
        return result;
    }

    #run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.raw.run(sql, params, function onRun(err) {
                if (err) return reject(err);
                return resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    #call(method, sql, params) {
        return new Promise((resolve, reject) => {
            this.raw[method](sql, params, (err, result) => (err ? reject(err) : resolve(result)));
        });
    }
}

module.exports = Database;
