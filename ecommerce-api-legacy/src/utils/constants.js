const PAYMENT_STATUS = Object.freeze({
    PAID: 'PAID',
    DENIED: 'DENIED',
});

// Gateway simulado: cartões que começam com este prefixo são aprovados.
const SIMULATED_APPROVED_CARD_PREFIX = '4';

module.exports = { PAYMENT_STATUS, SIMULATED_APPROVED_CARD_PREFIX };
