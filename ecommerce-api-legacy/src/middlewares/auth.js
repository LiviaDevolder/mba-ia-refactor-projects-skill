const crypto = require('crypto');
const { ForbiddenError, UnauthorizedError } = require('../utils/errors');

const digest = (value) => crypto.createHash('sha256').update(value).digest();

/** Compara os digests para que nem o tamanho do token vaze pelo tempo de resposta. */
const tokensMatch = (provided, expected) =>
  crypto.timingSafeEqual(digest(provided), digest(expected));

function readToken(req) {
  const [, bearer] = /^Bearer\s+(.+)$/i.exec(req.get('authorization') || '') || [];
  return req.get('x-admin-token') || bearer;
}

/** Sem ADMIN_TOKEN configurado, todo token é recusado. */
module.exports = (adminToken) => (req, res, next) => {
  const provided = readToken(req);
  if (!provided) return next(new UnauthorizedError('Autenticação de administrador requerida'));
  if (!adminToken || !tokensMatch(provided, adminToken)) {
    return next(new ForbiddenError('Acesso negado'));
  }
  return next();
};
