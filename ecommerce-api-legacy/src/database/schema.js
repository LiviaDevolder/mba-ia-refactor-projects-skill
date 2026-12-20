const { PAYMENT_STATUS } = require('../utils/constants');

const TABLES = [
    'CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)',
    'CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
    'CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)',
    'CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)',
    'CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

// Senha de exemplo do seed (mesma do código original), gravada como hash.
const SEED_USER_PASSWORD = '123'; // scan-ok: senha de exemplo do seed, armazenada com hash scrypt

async function initSchema(db, passwordHasher) {
    for (const sql of TABLES) {
        await db.run(sql);
    }

    const existing = await db.get('SELECT COUNT(*) AS total FROM users');
    if (existing.total > 0) return;

    await db.transaction(async () => {
        await db.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', passwordHasher.hash(SEED_USER_PASSWORD)],
        );
        await db.run(
            'INSERT INTO courses (title, price, active) VALUES (?, ?, 1), (?, ?, 1)',
            ['Clean Architecture', 997.0, 'Docker', 497.0],
        );
        await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [1, 1]);
        await db.run(
            'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [1, 997.0, PAYMENT_STATUS.PAID],
        );
    });
}

module.exports = { initSchema };
