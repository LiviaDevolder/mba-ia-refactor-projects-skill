const crypto = require('crypto');

const KEY_LENGTH = 64;
const SALT_BYTES = 16;

// Hash scrypt com salt aleatório (substitui o "badCrypto" baseado em base64).
const passwordHasher = Object.freeze({
    hash(rawPassword) {
        const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
        const hash = crypto.scryptSync(rawPassword, salt, KEY_LENGTH).toString('hex');
        return `${salt}:${hash}`;
    },

    verify(rawPassword, stored) {
        const [salt, hash] = String(stored).split(':');
        if (!salt || !hash) return false;
        const candidate = crypto.scryptSync(rawPassword, salt, KEY_LENGTH);
        const expected = Buffer.from(hash, 'hex');
        return expected.length === candidate.length && crypto.timingSafeEqual(expected, candidate);
    },

    // Usuários criados no checkout sem senha recebem uma senha aleatória (antes: "123456" fixo).
    randomPassword() {
        return crypto.randomBytes(18).toString('base64url');
    },
});

module.exports = passwordHasher;
