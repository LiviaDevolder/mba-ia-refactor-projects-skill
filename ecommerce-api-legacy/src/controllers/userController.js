const { parseId } = require('../utils/validators');
const { NotFoundError } = require('../utils/errors');

class UserController {
    constructor({ users }) { this.users = users; }

    async delete(rawId) {
        const id = parseId(rawId);
        if (id === null || !(await this.users.softDelete(id))) {
            throw new NotFoundError('Usuário não encontrado');
        }
        return 'Usuário deletado.';
    }
}

module.exports = UserController;
