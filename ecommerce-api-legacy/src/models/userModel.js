class UserModel {
    constructor(db) {
        this.db = db;
    }

    // Inclui contas desativadas: o e-mail continua reservado por elas.
    findByEmail(email) {
        return this.db.get('SELECT id, pass, deleted_at FROM users WHERE email = ?', [email]);
    }

    async create({ name, email, passwordHash }, conn = this.db) {
        const { lastID } = await conn.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [name, email, passwordHash],
        );
        return lastID;
    }

    findActiveById(id) {
        return this.db.get('SELECT id, email FROM users WHERE id = ? AND deleted_at IS NULL', [id]);
    }

    async softDelete(id) {
        const { changes } = await this.db.run(
            "UPDATE users SET deleted_at = datetime('now') WHERE id = ? AND deleted_at IS NULL",
            [id],
        );
        return changes > 0;
    }
}

module.exports = UserModel;
