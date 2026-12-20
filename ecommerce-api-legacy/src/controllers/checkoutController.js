const { NotFoundError, PaymentDeclinedError } = require('../utils/errors');
const { PAYMENT_STATUS } = require('../utils/constants');

class CheckoutController {
    constructor({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher }) {
        Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher });
    }

    async checkout({ name, email, password, courseId, cardNumber }) {
        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const existingUser = await this.users.findByEmail(email);

        // A cobrança acontece antes de qualquer escrita: pagamento recusado não deixa dados parciais.
        const { status } = await this.paymentGateway.charge({ cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

        return this.db.transaction(async () => {
            const userId = existingUser
                ? existingUser.id
                : await this.users.create({
                    name,
                    email,
                    passwordHash: this.passwordHasher.hash(password || this.passwordHasher.randomPassword()),
                });

            const enrollmentId = await this.enrollments.create(userId, course.id);
            await this.payments.create({ enrollmentId, amount: course.price, status });
            await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`);

            return { msg: 'Sucesso', enrollment_id: enrollmentId };
        });
    }
}

module.exports = CheckoutController;
