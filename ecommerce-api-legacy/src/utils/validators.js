const { ValidationError } = require('./errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{13,19}$/;
const ID_PATTERN = /^\d{1,15}$/; // cabe em Number.MAX_SAFE_INTEGER e no INTEGER de 64 bits do SQLite

function isNonEmptyString(value) {
    return typeof value === 'string' && value.trim().length > 0;
}

// Converte um id vindo do cliente (número ou string de dígitos). Retorna null se o formato for inválido.
function parseId(value) {
    if (typeof value === 'number') {
        return Number.isSafeInteger(value) && value > 0 ? value : null;
    }
    if (typeof value === 'string' && ID_PATTERN.test(value)) {
        const id = Number(value);
        return id > 0 ? id : null;
    }
    return null;
}

// Payload de POST /api/checkout. Os nomes externos (usr, eml, pwd, c_id, card) fazem parte do contrato.
function validateCheckoutPayload(body) {
    const payload = body && typeof body === 'object' && !Array.isArray(body) ? body : {};
    const { usr, eml, pwd, c_id: rawCourseId, card } = payload;

    if (![usr, eml, pwd, card].every(isNonEmptyString)) throw new ValidationError();
    const courseId = parseId(rawCourseId);
    if (courseId === null) throw new ValidationError();

    const email = eml.trim().toLowerCase();
    const cardNumber = card.trim();
    if (!EMAIL_PATTERN.test(email) || !CARD_PATTERN.test(cardNumber)) throw new ValidationError();

    return { name: usr.trim(), email, password: pwd, courseId, cardNumber };
}

module.exports = { parseId, validateCheckoutPayload };
