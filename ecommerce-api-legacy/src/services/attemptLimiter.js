// Limita senhas erradas por chave dentro de uma janela de tempo, em memória.
class AttemptLimiter {
    #entries = new Map();

    constructor({ maxFailures, windowMs, maxKeys }) {
        this.maxFailures = maxFailures;
        this.windowMs = windowMs;
        this.maxKeys = maxKeys;
    }

    isBlocked(key) {
        return (this.#current(key)?.failures ?? 0) >= this.maxFailures;
    }

    registerFailure(key) {
        const entry = this.#current(key);
        if (entry) {
            entry.failures += 1;
            return;
        }
        // Descarta a chave mais antiga para a memória não crescer sem limite.
        if (this.#entries.size >= this.maxKeys) this.#entries.delete(this.#entries.keys().next().value);
        this.#entries.set(key, { failures: 1, expiresAt: Date.now() + this.windowMs });
    }

    reset(key) {
        this.#entries.delete(key);
    }

    #current(key) {
        const entry = this.#entries.get(key);
        if (entry && entry.expiresAt <= Date.now()) {
            this.#entries.delete(key);
            return undefined;
        }
        return entry;
    }
}

module.exports = AttemptLimiter;
