const { validateCheckoutPayload } = require('../utils/validators');
const { NotFoundError, PaymentDeniedError } = require('../utils/errors');
const { PAYMENT_STATUS } = require('../utils/constants');

class CheckoutController {
    constructor({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher, cache }) {
        Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher, cache });
    }

    async checkout(body) {
        const input = validateCheckoutPayload(body);

        const course = input.courseId ? await this.courses.findActiveById(input.courseId) : null;
        if (!course) throw new NotFoundError('Curso não encontrado');

        const status = await this.paymentGateway.charge({ cardNumber: input.cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError('Pagamento recusado');

        // Usuário + matrícula + pagamento + auditoria: tudo ou nada.
        const { userId, enrollmentId } = await this.db.transaction(async () => {
            const userId = await this.#findOrCreateUser(input);
            const enrollmentId = await this.enrollments.create({ userId, courseId: course.id });
            await this.payments.create({ enrollmentId, amount: course.price, status });
            await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`);
            return { userId, enrollmentId };
        });

        this.cache.set(`last_checkout_${userId}`, course.title);
        return { msg: 'Sucesso', enrollment_id: enrollmentId };
    }

    async #findOrCreateUser({ name, email, password }) {
        const existing = await this.users.findByEmail(email);
        if (existing) return existing.id;
        const rawPassword = password || this.passwordHasher.randomPassword();
        return this.users.create({ name, email, passwordHash: this.passwordHasher.hash(rawPassword) });
    }
}

module.exports = CheckoutController;
