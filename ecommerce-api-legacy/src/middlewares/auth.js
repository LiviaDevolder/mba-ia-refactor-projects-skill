const crypto = require('crypto');
const { ForbiddenError, UnauthorizedError } = require('../utils/errors');

const digest = (value) => crypto.createHash('sha256').update(value).digest();

// Exige ADMIN_TOKEN via "X-Admin-Token" ou "Authorization: Bearer <token>".
// Sem token → 401; token errado ou ADMIN_TOKEN não configurado → 403.
function requireAdmin(config) {
    return (req, res, next) => {
        const bearer = (req.get('authorization') || '').replace(/^Bearer\s+/i, '').trim();
        const provided = (req.get('x-admin-token') || bearer).trim();
        if (!provided) return next(new UnauthorizedError('Autenticação de administrador requerida'));
        const ok = Boolean(config.adminToken) && crypto.timingSafeEqual(digest(provided), digest(config.adminToken));
        return ok ? next() : next(new ForbiddenError('Acesso negado'));
    };
}

module.exports = { requireAdmin };
