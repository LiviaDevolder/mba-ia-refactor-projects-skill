const crypto = require('crypto');
const { UnauthorizedError, ForbiddenError } = require('../utils/errors');

const digest = (value) => crypto.createHash('sha256').update(value).digest(); // scan-ok: compara token de admin em tempo constante, não é hash de senha

// Sem ADMIN_TOKEN configurado, toda credencial é recusada.
module.exports = (adminToken) => (req, res, next) => {
    const bearer = /^Bearer +(.+)$/i.exec(req.get('authorization') || '');
    const provided = req.get('x-admin-token') || bearer?.[1];
    if (!provided) return next(new UnauthorizedError('Autenticação de administrador requerida'));
    const allowed = adminToken && crypto.timingSafeEqual(digest(provided), digest(adminToken));
    return next(allowed ? undefined : new ForbiddenError());
};
