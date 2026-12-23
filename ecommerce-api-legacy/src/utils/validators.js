const { ValidationError } = require('./errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{12,19}$/;
const CARD_SEPARATORS = /[\s-]/g;
const INVALID_INPUT = 'Bad Request'; // mensagem que o checkout sempre devolveu

function requireText(value) {
  if (typeof value !== 'string' || !value.trim()) throw new ValidationError(INVALID_INPUT);
  return value;
}

function requireMatch(value, pattern) {
  if (!pattern.test(value)) throw new ValidationError(INVALID_INPUT);
  return value;
}

/** Aceita número ou texto numérico. Devolve null se não for um id que possa existir. */
function parseId(value) {
  const isNumericText = typeof value === 'string' && /^\d+$/.test(value);
  const id = isNumericText ? Number(value) : value;
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}

function requireId(value) {
  const isInteger = Number.isInteger(value) || (typeof value === 'string' && /^\d+$/.test(value));
  if (!isInteger || Number(value) === 0) throw new ValidationError(INVALID_INPUT);
  return parseId(value); // inteiro fora do intervalo vira null: curso inexistente (404)
}

function validateCheckout({ name, email, password, courseId, cardNumber }) {
  return {
    name: requireText(name).trim(),
    email: requireMatch(requireText(email).trim().toLowerCase(), EMAIL_PATTERN),
    password: requireText(password),
    courseId: requireId(courseId),
    cardNumber: requireMatch(requireText(cardNumber).replace(CARD_SEPARATORS, ''), CARD_PATTERN),
  };
}

module.exports = { parseId, validateCheckout };
