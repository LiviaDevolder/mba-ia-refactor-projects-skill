const STATEMENTS = [
  'PRAGMA foreign_keys = ON',
  `CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    pass TEXT NOT NULL,
    deleted_at DATETIME
  )`,
  // Conta excluída não bloqueia um novo cadastro com o mesmo e-mail.
  `CREATE UNIQUE INDEX IF NOT EXISTS idx_users_active_email
    ON users (email) WHERE deleted_at IS NULL`,
  `CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    price REAL NOT NULL,
    active INTEGER NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    course_id INTEGER NOT NULL REFERENCES courses (id)
  )`,
  'CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments (course_id)',
  `CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    enrollment_id INTEGER NOT NULL UNIQUE REFERENCES enrollments (id),
    amount REAL NOT NULL,
    status TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY,
    action TEXT NOT NULL,
    created_at DATETIME NOT NULL
  )`,
];

async function createSchema(db) {
  for (const statement of STATEMENTS) await db.run(statement);
}

module.exports = createSchema;
