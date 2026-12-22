const { validateCheckoutPayload } = require('../utils/validators');
const { PAYMENT_STATUS } = require('../utils/constants');
const {
    ConflictError, ForbiddenError, NotFoundError, PaymentDeniedError, UnauthorizedError,
} = require('../utils/errors');

class CheckoutController {
    constructor({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher }) {
        Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher });
    }

    // Matrícula + pagamento + auditoria numa única transação: qualquer falha desfaz tudo.
    async checkout(body) {
        const input = validateCheckoutPayload(body);

        const course = await this.courses.findActiveById(input.courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        return this.db.transaction(async () => {
            const userId = await this.#resolveUser(input);
            if (await this.enrollments.exists(userId, course.id)) {
                throw new ConflictError('Usuário já matriculado neste curso');
            }

            const status = await this.paymentGateway.charge({ cardNumber: input.cardNumber, amount: course.price });
            if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError();

            const enrollmentId = await this.enrollments.create(userId, course.id);
            await this.payments.create({ enrollmentId, amount: course.price, status });
            await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`);
            return { msg: 'Sucesso', enrollment_id: enrollmentId };
        });
    }

    // Usuário existente só é usado se a senha conferir; novo usuário é criado com hash forte.
    async #resolveUser({ name, email, password }) {
        const existing = await this.users.findByEmail(email);
        if (!existing) {
            const passwordHash = await this.passwordHasher.hash(password);
            return this.users.create({ name, email, passwordHash });
        }
        if (!(await this.passwordHasher.verify(password, existing.pass))) {
            throw new UnauthorizedError('Credenciais inválidas');
        }
        if (existing.deleted_at) throw new ForbiddenError('Usuário inativo');
        return existing.id;
    }
}

module.exports = CheckoutController;
