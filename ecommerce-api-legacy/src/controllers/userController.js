const { validateUserId } = require('../utils/validators');

class UserController {
    constructor({ db, users }) {
        this.db = db;
        this.users = users;
    }

    async delete(rawId) {
        const id = validateUserId(rawId);
        await this.db.transaction(() => this.users.deleteWithRelations(id));
        return 'Usuário deletado';
    }
}

module.exports = UserController;
