const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

const LIMITS = Object.freeze({
    nameLength: 100,
    emailLength: 254,
    passwordLength: 128,
    cardMinDigits: 13,
    cardMaxDigits: 19,
    jsonDepth: 10,
    // Comporta JSON muito aninhado (recusado por profundidade) sem aceitar corpos grandes.
    bodySize: '256kb',
});

const PASSWORD_ATTEMPTS = Object.freeze({
    maxFailures: 5,
    windowMs: 15 * 60 * 1000,
    maxKeys: 10000,
});

module.exports = { PAYMENT_STATUS, LIMITS, PASSWORD_ATTEMPTS };
