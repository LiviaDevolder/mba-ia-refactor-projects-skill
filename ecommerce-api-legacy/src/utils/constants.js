const PAYMENT_STATUS = Object.freeze({
    PAID: 'PAID',
    DENIED: 'DENIED',
});

// Regra do gateway fake/sandbox: cartões iniciados com este prefixo são aprovados.
const SANDBOX_APPROVED_CARD_PREFIX = '4';

module.exports = { PAYMENT_STATUS, SANDBOX_APPROVED_CARD_PREFIX };
