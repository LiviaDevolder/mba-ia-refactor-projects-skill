const { NotFoundError } = require('../utils/errors');
const { parseId } = require('../utils/validators');

class UserController {
    constructor({ users, accountLock }) {
        this.users = users;
        this.accountLock = accountLock;
    }

    // Soft delete: matrículas e pagamentos continuam no histórico.
    async remove(rawId) {
        const user = await this.users.findActiveById(parseId(rawId));
        // Espera um checkout em andamento da mesma conta antes de desativá-la.
        const removed = user && await this.accountLock.run(user.email, () => this.users.softDelete(user.id));
        if (!removed) throw new NotFoundError('Usuário não encontrado');
    }
}

module.exports = UserController;
