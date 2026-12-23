const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;

async function hash(password) {
  const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
  const key = await scrypt(password, salt, KEY_BYTES);
  return `${salt}:${key.toString('hex')}`;
}

async function verify(password, stored) {
  const [salt, expectedHex] = stored.split(':');
  const key = await scrypt(password, salt, KEY_BYTES);
  return crypto.timingSafeEqual(Buffer.from(expectedHex, 'hex'), key);
}

module.exports = { hash, verify };
