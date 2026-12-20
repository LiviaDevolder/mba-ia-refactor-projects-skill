const { PAYMENT_STATUS, SIMULATED_APPROVED_CARD_PREFIX } = require('../utils/constants');

// Gateway SIMULADO, isolado atrás da interface charge(). Para um gateway real,
// crie outra implementação com o mesmo método e injete-a em src/app.js.
class SimulatedPaymentGateway {
    constructor({ apiKey, logger }) {
        this.apiKey = apiKey;
        this.logger = logger;
    }

    async charge({ cardNumber, amount }) {
        this.logger.info(`Processando pagamento de ${amount} no cartão final ${cardNumber.slice(-4)}`);
        return cardNumber.startsWith(SIMULATED_APPROVED_CARD_PREFIX)
            ? PAYMENT_STATUS.PAID
            : PAYMENT_STATUS.DENIED;
    }
}

module.exports = SimulatedPaymentGateway;
