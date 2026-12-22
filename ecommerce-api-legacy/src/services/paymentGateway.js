const { PAYMENT_STATUS } = require('../utils/constants');
const { ServiceUnavailableError } = require('../utils/errors');

const SIMULATED_APPROVED_PREFIX = '4';

// Simulação de desenvolvimento: só é usada com PAYMENT_GATEWAY=simulated.
class SimulatedPaymentGateway {
    constructor({ logger }) { this.logger = logger; }

    async charge({ cardNumber, amount }) {
        const status = cardNumber.startsWith(SIMULATED_APPROVED_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        this.logger.info('Pagamento simulado processado', { last4: cardNumber.slice(-4), amount, status });
        return status;
    }
}

// Sem gateway configurado nenhum pagamento é aprovado (falha fechada → 503).
class UnconfiguredPaymentGateway {
    async charge() {
        throw new ServiceUnavailableError('Gateway de pagamento não configurado');
    }
}

function createPaymentGateway(config, logger) {
    if (config.paymentGateway === 'simulated') return new SimulatedPaymentGateway({ logger });
    logger.warn('PAYMENT_GATEWAY não configurado: checkouts serão recusados com 503');
    return new UnconfiguredPaymentGateway();
}

module.exports = { createPaymentGateway };
