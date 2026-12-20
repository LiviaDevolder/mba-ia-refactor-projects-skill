const crypto = require('crypto');

const KEY_LENGTH = 64;

function hash(rawPassword) {
    const salt = crypto.randomBytes(16).toString('hex');
    const derived = crypto.scryptSync(rawPassword, salt, KEY_LENGTH).toString('hex');
    return `${salt}:${derived}`;
}

function verify(rawPassword, stored) {
    const [salt, expected] = String(stored).split(':');
    if (!salt || !expected) return false;
    const candidate = crypto.scryptSync(rawPassword, salt, KEY_LENGTH);
    const expectedBuffer = Buffer.from(expected, 'hex');
    return expectedBuffer.length === candidate.length && crypto.timingSafeEqual(expectedBuffer, candidate);
}

// Usuários criados no checkout sem senha recebem uma senha aleatória (inutilizável), nunca um default fixo.
function randomPassword() {
    return crypto.randomBytes(24).toString('base64url');
}

module.exports = { hash, verify, randomPassword };
