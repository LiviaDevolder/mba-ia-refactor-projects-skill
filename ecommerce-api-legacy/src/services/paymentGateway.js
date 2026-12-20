const { PAYMENT_STATUS, SANDBOX_APPROVED_CARD_PREFIX } = require('../utils/constants');

// Gateway sandbox: mantém a regra legada (cartões iniciados com "4" aprovados) atrás de uma
// interface `charge`, para que um gateway real possa ser injetado na composition root.
class SandboxPaymentGateway {
    constructor({ apiKey, logger }) {
        this.apiKey = apiKey;
        this.logger = logger;
    }

    async charge({ cardNumber, amount }) {
        this.logger.info('Processando pagamento', { last4: cardNumber.slice(-4), amount });
        const approved = cardNumber.startsWith(SANDBOX_APPROVED_CARD_PREFIX);
        return { status: approved ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED };
    }
}

module.exports = SandboxPaymentGateway;
