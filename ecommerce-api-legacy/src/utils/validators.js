const { ValidationError } = require('./errors');

const BAD_REQUEST = 'Bad Request'; // mensagem original do endpoint de checkout

function parsePositiveInt(value) {
    const number = typeof value === 'string' && value.trim() !== '' ? Number(value) : value;
    return Number.isInteger(number) && number > 0 ? number : null;
}

// Converte o payload externo (campos usr/eml/pwd/c_id/card, preservados) em nomes internos.
// Regras de presença iguais às originais; tipos que antes derrubavam o processo
// (card/pwd não-string) agora retornam 400.
function validateCheckoutPayload(body) {
    const { usr: name, eml: email, pwd: password, c_id: rawCourseId, card: cardNumber } = body || {};

    if (!name || !email || !rawCourseId || !cardNumber) throw new ValidationError(BAD_REQUEST);
    if (typeof cardNumber !== 'string') throw new ValidationError(BAD_REQUEST);
    if (password && typeof password !== 'string') throw new ValidationError(BAD_REQUEST);

    return {
        name: String(name),
        email: String(email),
        password: password || null,
        courseId: parsePositiveInt(rawCourseId), // null => curso inexistente (404, como antes)
        cardNumber,
    };
}

function validateUserId(rawId) {
    const id = parsePositiveInt(rawId);
    if (!id) throw new ValidationError(BAD_REQUEST);
    return id;
}

module.exports = { validateCheckoutPayload, validateUserId };
