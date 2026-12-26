const { LIMITS } = require('./constants');
const { ValidationError } = require('./errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = new RegExp(`^\\d{${LIMITS.cardMinDigits},${LIMITS.cardMaxDigits}}$`);
const DIGITS_PATTERN = /^\d+$/;
// Controle, formatação invisível (ex.: zero-width) e surrogates soltos.
const INVISIBLE_PATTERN = /[\p{Cc}\p{Cf}\p{Cs}]/u;

// Aceita inteiro positivo como número ou texto só com dígitos; devolve null se inválido.
function parsePositiveInteger(value) {
    const isDigits = typeof value === 'string' && DIGITS_PATTERN.test(value);
    if (typeof value !== 'number' && !isDigits) return null;
    const number = Number(value);
    return Number.isSafeInteger(number) && number > 0 ? number : null;
}

function isText(value, maxLength) {
    return typeof value === 'string' && value.trim().length > 0 && value.length <= maxLength
        && !INVISIBLE_PATTERN.test(value);
}

// Os nomes usr, eml, pwd, c_id e card fazem parte do contrato público da API.
function parseCheckout(body) {
    const { usr: name, eml, pwd: password, c_id: rawCourseId, card } = body || {};
    const courseId = parsePositiveInteger(rawCourseId);
    const email = typeof eml === 'string' ? eml.trim().toLowerCase() : '';
    const hasPassword = password !== undefined && password !== null && password !== '';

    const valid = isText(name, LIMITS.nameLength)
        && isText(email, LIMITS.emailLength) && EMAIL_PATTERN.test(email)
        && courseId !== null
        && typeof card === 'string' && CARD_PATTERN.test(card)
        && (!hasPassword || (typeof password === 'string' && password.length <= LIMITS.passwordLength));
    if (!valid) throw new ValidationError();

    return { name, email, password: hasPassword ? password : null, courseId, card };
}

function parseId(value) {
    const id = parsePositiveInteger(value);
    if (id === null) throw new ValidationError();
    return id;
}

// Percorre sem recursão para não estourar a pilha com entradas muito aninhadas.
function exceedsDepth(value, maxDepth) {
    const pending = [[value, 1]];
    while (pending.length > 0) {
        const [current, depth] = pending.pop();
        if (current === null || typeof current !== 'object') continue;
        if (depth > maxDepth) return true;
        for (const child of Object.values(current)) pending.push([child, depth + 1]);
    }
    return false;
}

module.exports = { parseCheckout, parseId, exceedsDepth };
