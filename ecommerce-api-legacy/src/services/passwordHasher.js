const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;

async function hash(raw) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const key = await scrypt(raw, salt, KEY_BYTES);
    return `${salt}:${key.toString('hex')}`;
}

async function verify(raw, stored) {
    const [salt, key] = stored.split(':');
    const candidate = await scrypt(raw, salt, KEY_BYTES);
    return crypto.timingSafeEqual(Buffer.from(key, 'hex'), candidate);
}

module.exports = { hash, verify };
