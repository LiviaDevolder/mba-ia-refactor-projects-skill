const { ValidationError } = require('./errors');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim().length > 0;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Valida o payload de checkout. Os nomes externos (usr, eml, pwd, c_id, card) são contrato da API.
function validateCheckoutPayload(body) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body || {};

    if (!usr || !eml || !rawCourseId || !card) throw new ValidationError('Bad Request');
    if (!isNonEmptyString(usr) || !isNonEmptyString(eml) || !EMAIL_PATTERN.test(eml)) {
        throw new ValidationError('Bad Request');
    }
    if (typeof card !== 'string' || !/^\d+$/.test(card)) throw new ValidationError('Bad Request');
    if (pwd !== undefined && pwd !== null && typeof pwd !== 'string') throw new ValidationError('Bad Request');

    const courseId = Number(rawCourseId);
    if (!Number.isInteger(courseId) || courseId <= 0) throw new ValidationError('Bad Request');

    return { name: usr.trim(), email: eml.trim(), password: pwd || null, courseId, cardNumber: card };
}

function parseId(value) {
    const id = Number(value);
    if (!Number.isInteger(id) || id <= 0) throw new ValidationError('Bad Request');
    return id;
}

module.exports = { validateCheckoutPayload, parseId };
