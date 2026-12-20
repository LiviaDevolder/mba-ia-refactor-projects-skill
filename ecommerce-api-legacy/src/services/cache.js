// Cache em memória instanciado na composition root e injetado (substitui o globalCache do módulo).
class InMemoryCache {
    #store = new Map();

    set(key, value) {
        this.#store.set(key, value);
    }

    get(key) {
        return this.#store.get(key);
    }
}

module.exports = InMemoryCache;
