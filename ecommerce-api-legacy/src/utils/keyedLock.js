// Executa em série as tarefas de uma mesma chave; chaves diferentes correm em paralelo.
class KeyedLock {
    #tails = new Map();

    run(key, task) {
        const result = (this.#tails.get(key) || Promise.resolve()).then(task);
        const tail = result.catch(() => {});
        this.#tails.set(key, tail);
        tail.then(() => {
            if (this.#tails.get(key) === tail) this.#tails.delete(key);
        });
        return result;
    }
}

module.exports = KeyedLock;
