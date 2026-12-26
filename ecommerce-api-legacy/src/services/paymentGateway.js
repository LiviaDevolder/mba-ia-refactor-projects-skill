const { PAYMENT_STATUS } = require('../utils/constants');
const { ServiceUnavailableError } = require('../utils/errors');

const SIMULATED_APPROVED_PREFIX = '4';

// Só para desenvolvimento: ligado exclusivamente por PAYMENT_GATEWAY=simulated.
class SimulatedPaymentGateway {
    async charge({ card }) {
        return card.startsWith(SIMULATED_APPROVED_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }
}

// Sem gateway configurado nenhum pagamento é aprovado.
class UnconfiguredPaymentGateway {
    async charge() {
        throw new ServiceUnavailableError('Gateway de pagamento não configurado');
    }
}

function createPaymentGateway({ paymentGateway }) {
    return paymentGateway === 'simulated' ? new SimulatedPaymentGateway() : new UnconfiguredPaymentGateway();
}

module.exports = createPaymentGateway;
