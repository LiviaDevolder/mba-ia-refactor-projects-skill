const { PAYMENT_STATUS } = require('../utils/constants');
const {
  ConflictError, NotFoundError, UnauthorizedError, ValidationError,
} = require('../utils/errors');
const { validateCheckout } = require('../utils/validators');

const CARD_VISIBLE_DIGITS = 4;

class CheckoutController {
  constructor({ db, models, passwordHasher, paymentGateway, logger }) {
    this.db = db;
    this.models = models;
    this.passwordHasher = passwordHasher;
    this.paymentGateway = paymentGateway;
    this.logger = logger;
  }

  async checkout(input) {
    const { name, email, password, courseId, cardNumber } = validateCheckout(input);

    const course = await this.models.courses.findActiveById(courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const account = await this.#authenticateOrPrepareAccount({ name, email, password });
    const enrollmentId = await this.db.transaction(
      () => this.#enrollAndCharge({ account, course, cardNumber }),
    );

    return { msg: 'Sucesso', enrollment_id: enrollmentId };
  }

  /** Conta existente exige a senha dela; conta nova só é gravada dentro da transação. */
  async #authenticateOrPrepareAccount({ name, email, password }) {
    const user = await this.models.users.findActiveByEmail(email);
    if (!user) {
      return { name, email, passwordHash: await this.passwordHasher.hash(password) };
    }
    if (!(await this.passwordHasher.verify(password, user.passwordHash))) {
      throw new UnauthorizedError('Credenciais inválidas');
    }
    return { email, id: user.id };
  }

  /** A cobrança é o último passo: qualquer falha de escrita acontece antes de cobrar. */
  async #enrollAndCharge({ account, course, cardNumber }) {
    const userId = await this.#resolveUserId(account);
    const enrollmentId = await this.models.enrollments.create({ userId, courseId: course.id });
    await this.models.payments.create({
      enrollmentId,
      amount: course.price,
      status: PAYMENT_STATUS.PAID,
    });
    await this.models.auditLogs.record(`Checkout curso ${course.id} por ${userId}`);

    this.logger.info('Processando pagamento', {
      enrollmentId,
      cardLast4: cardNumber.slice(-CARD_VISIBLE_DIGITS),
    });
    const status = await this.paymentGateway.charge({ cardNumber, amount: course.price });
    if (status !== PAYMENT_STATUS.PAID) throw new ValidationError('Pagamento recusado');

    return enrollmentId;
  }

  /** Reconfere a conta: ela pode ter sido criada ou excluída por outra requisição. */
  async #resolveUserId(account) {
    const current = await this.models.users.findActiveByEmail(account.email);
    if (current?.id !== account.id) {
      throw new ConflictError('A conta foi alterada durante o checkout, tente novamente');
    }
    return current ? current.id : this.models.users.create(account);
  }
}

module.exports = CheckoutController;
