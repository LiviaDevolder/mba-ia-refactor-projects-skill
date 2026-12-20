class UserController {
    constructor({ db, users, enrollments, payments }) {
        Object.assign(this, { db, users, enrollments, payments });
    }

    // Exclusão em cascata numa transação: nenhum pagamento/matrícula órfão.
    deleteUser(userId) {
        return this.db.transaction(async () => {
            await this.payments.deleteByUserId(userId);
            await this.enrollments.deleteByUserId(userId);
            await this.users.deleteById(userId);
        });
    }
}

module.exports = UserController;
