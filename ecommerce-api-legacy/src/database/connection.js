const { AsyncLocalStorage } = require('async_hooks');
const sqlite3 = require('sqlite3');

/**
 * Wrapper Promise sobre o driver de callbacks.
 *
 * Há uma única conexão, então tudo passa por uma fila: uma consulta avulsa nunca
 * roda no meio da transação de outra requisição. Os comandos emitidos dentro de
 * `transaction` são reconhecidos pelo AsyncLocalStorage e executam direto.
 */
class Database {
  #driver;
  #queue = Promise.resolve();
  #transactionScope = new AsyncLocalStorage();

  constructor(driver) {
    this.#driver = driver;
  }

  static open(filename) {
    return new Promise((resolve, reject) => {
      const driver = new sqlite3.Database(filename, (err) =>
        err ? reject(err) : resolve(new Database(driver)));
    });
  }

  run(sql, params = []) {
    return this.#schedule(() => this.#execute(sql, params));
  }

  get(sql, params = []) {
    return this.#schedule(() => this.#query('get', sql, params));
  }

  all(sql, params = []) {
    return this.#schedule(() => this.#query('all', sql, params));
  }

  transaction(work) {
    return this.#enqueue(() => this.#transactionScope.run(true, async () => {
      await this.run('BEGIN IMMEDIATE');
      try {
        const result = await work();
        await this.run('COMMIT');
        return result;
      } catch (err) {
        // O SQLite pode já ter desfeito a transação sozinho; o erro que importa é o original.
        await this.run('ROLLBACK').catch(() => {});
        throw err;
      }
    }));
  }

  #schedule(task) {
    return this.#transactionScope.getStore() ? task() : this.#enqueue(task);
  }

  #enqueue(task) {
    const result = this.#queue.then(task);
    this.#queue = result.catch(() => {});
    return result;
  }

  #execute(sql, params) {
    return new Promise((resolve, reject) => {
      this.#driver.run(sql, params, function onRun(err) {
        if (err) reject(err);
        else resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  #query(method, sql, params) {
    return new Promise((resolve, reject) => {
      this.#driver[method](sql, params, (err, result) => (err ? reject(err) : resolve(result)));
    });
  }
}

module.exports = Database;
