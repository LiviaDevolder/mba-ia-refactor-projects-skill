const { PAYMENT_STATUS } = require('../utils/constants');
const {
    ValidationError, UnauthorizedError, ForbiddenError, NotFoundError, TooManyRequestsError,
} = require('../utils/errors');
const { parseCheckout } = require('../utils/validators');

class CheckoutController {
    constructor({
        db, users, courses, enrollments, payments, auditLogs,
        passwordHasher, paymentGateway, accountLock, attemptLimiter, logger,
    }) {
        Object.assign(this, {
            db, users, courses, enrollments, payments, auditLogs,
            passwordHasher, paymentGateway, accountLock, attemptLimiter, logger,
        });
    }

    async checkout(body, clientAddress) {
        const input = parseCheckout(body);

        const course = await this.courses.findActiveById(input.courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        // Um checkout por conta de cada vez: nada muda a conta entre a cobrança e a gravação.
        return this.accountLock.run(input.email, () => this.#purchase(input, course, clientAddress));
    }

    async #purchase(input, course, clientAddress) {
        const user = await this.users.findByEmail(input.email);
        if (user) await this.#authenticate(user, input, clientAddress);
        else if (!input.password) throw new ValidationError();

        // O pagamento é decidido antes de qualquer gravação.
        this.logger.info('Processando pagamento', { cardLast4: input.card.slice(-4) });
        const status = await this.paymentGateway.charge({ card: input.card, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new ValidationError('Pagamento recusado');

        const passwordHash = user ? null : await this.passwordHasher.hash(input.password);
        const enrollmentId = await this.#enroll({ input, user, course, status, passwordHash });
        return { msg: 'Sucesso', enrollment_id: enrollmentId };
    }

    async #authenticate(user, { email, password }, clientAddress) {
        const key = `${clientAddress}|${email}`;
        if (this.attemptLimiter.isBlocked(key)) throw new TooManyRequestsError();

        const matches = Boolean(password) && await this.passwordHasher.verify(password, user.pass);
        if (!matches) {
            this.attemptLimiter.registerFailure(key);
            throw new UnauthorizedError();
        }
        this.attemptLimiter.reset(key);
        if (user.deleted_at) throw new ForbiddenError('Conta desativada');
    }

    #enroll({ input, user, course, status, passwordHash }) {
        return this.db.transaction(async (tx) => {
            const userId = user
                ? user.id
                : await this.users.create({ name: input.name, email: input.email, passwordHash }, tx);

            const enrollmentId = await this.enrollments.create({ userId, courseId: course.id }, tx);
            await this.payments.create({ enrollmentId, amount: course.price, status }, tx);
            await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`, tx);
            return enrollmentId;
        });
    }
}

module.exports = CheckoutController;
