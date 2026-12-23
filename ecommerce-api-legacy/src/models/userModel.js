class UserModel {
  constructor(db) {
    this.db = db;
  }

  findActiveByEmail(email) {
    return this.db.get(
      'SELECT id, pass AS passwordHash FROM users WHERE email = ? AND deleted_at IS NULL',
      [email],
    );
  }

  async create({ name, email, passwordHash }) {
    const { lastID } = await this.db.run(
      'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
      [name, email, passwordHash],
    );
    return lastID;
  }

  /** Soft delete: matrículas e pagamentos continuam apontando para um usuário existente. */
  async softDelete(id) {
    const { changes } = await this.db.run(
      "UPDATE users SET deleted_at = datetime('now') WHERE id = ? AND deleted_at IS NULL",
      [id],
    );
    return changes > 0;
  }
}

module.exports = UserModel;
