const { PAYMENT_STATUS } = require('../utils/constants');

const TABLES = [
    `CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        pass TEXT NOT NULL,
        deleted_at DATETIME
    )`,
    'CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
    `CREATE TABLE enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id),
        course_id INTEGER NOT NULL REFERENCES courses(id)
    )`,
    `CREATE TABLE payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER NOT NULL REFERENCES enrollments(id),
        amount REAL,
        status TEXT
    )`,
    'CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

const SEED_USER = Object.freeze({ name: 'Leonan', email: 'leonan@fullcycle.com.br', password: '123' }); // scan-ok: senha de exemplo, só usada com SEED_DATABASE=true

async function initSchema(db, { seedDatabase, passwordHasher }) {
    await db.run('PRAGMA foreign_keys = ON');
    for (const statement of TABLES) await db.run(statement);

    await db.run(
        "INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)",
    );
    if (!seedDatabase) return;

    const passwordHash = await passwordHasher.hash(SEED_USER.password);
    await db.run('INSERT INTO users (id, name, email, pass) VALUES (1, ?, ?, ?)', [SEED_USER.name, SEED_USER.email, passwordHash]);
    await db.run('INSERT INTO enrollments (id, user_id, course_id) VALUES (1, 1, 1)');
    await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, ?)', [PAYMENT_STATUS.PAID]);
}

module.exports = initSchema;
