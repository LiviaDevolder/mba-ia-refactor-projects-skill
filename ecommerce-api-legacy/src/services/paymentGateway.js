const { PAYMENT_STATUS } = require('../utils/constants');
const { ServiceUnavailableError } = require('../utils/errors');

const SIMULATED_GATEWAY = 'simulated';
const SIMULATED_APPROVED_PREFIX = '4';

/** Só para desenvolvimento: não cobra nada e aprova cartões iniciados por 4. */
class SimulatedPaymentGateway {
  async charge({ cardNumber }) {
    return cardNumber.startsWith(SIMULATED_APPROVED_PREFIX)
      ? PAYMENT_STATUS.PAID
      : PAYMENT_STATUS.DENIED;
  }
}

/** Falha fechada: sem gateway configurado, nenhum pagamento é aprovado. */
class UnconfiguredPaymentGateway {
  async charge() {
    throw new ServiceUnavailableError('Gateway de pagamento não configurado');
  }
}

function createPaymentGateway(name) {
  return name === SIMULATED_GATEWAY
    ? new SimulatedPaymentGateway()
    : new UnconfiguredPaymentGateway();
}

module.exports = createPaymentGateway;
