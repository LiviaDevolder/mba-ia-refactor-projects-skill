const { NotFoundError } = require('../utils/errors');
const { parseId } = require('../utils/validators');

class UserController {
  constructor({ models }) {
    this.models = models;
  }

  async remove(rawId) {
    const id = parseId(rawId);
    const removed = id !== null && await this.models.users.softDelete(id);
    if (!removed) throw new NotFoundError('Usuário não encontrado');
    return 'Usuário deletado';
  }
}

module.exports = UserController;
