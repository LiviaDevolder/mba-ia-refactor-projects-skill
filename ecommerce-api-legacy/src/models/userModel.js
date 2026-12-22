class UserModel {
    constructor(db) { this.db = db; }

    // Inclui usuários removidos (soft delete) para que o e-mail não seja reaproveitado.
    findByEmail(email) {
        return this.db.get('SELECT id, name, email, pass, deleted_at FROM users WHERE email = ?', [email]);
    }

    async create({ name, email, passwordHash }) {
        const { lastID } = await this.db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
        return lastID;
    }

    // Soft delete: matrículas e pagamentos são histórico financeiro e continuam íntegros.
    async softDelete(id) {
        const { changes } = await this.db.run(
            "UPDATE users SET deleted_at = datetime('now') WHERE id = ? AND deleted_at IS NULL", [id]);
        return changes > 0;
    }
}

module.exports = UserModel;
