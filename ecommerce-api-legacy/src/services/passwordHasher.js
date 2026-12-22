const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;
const SALT_BYTES = 16;

// Hash forte com salt aleatório (scrypt), formato "<salt>:<hash>" em hex.
const passwordHasher = {
    async hash(rawPassword) {
        const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
        const derived = await scrypt(rawPassword, salt, KEY_LENGTH);
        return `${salt}:${derived.toString('hex')}`;
    },

    async verify(rawPassword, stored) {
        const [salt, hash] = String(stored || '').split(':');
        if (!salt || !hash) return false;
        const expected = Buffer.from(hash, 'hex');
        const candidate = await scrypt(rawPassword, salt, KEY_LENGTH);
        return expected.length === candidate.length && crypto.timingSafeEqual(expected, candidate);
    },
};

module.exports = passwordHasher;
