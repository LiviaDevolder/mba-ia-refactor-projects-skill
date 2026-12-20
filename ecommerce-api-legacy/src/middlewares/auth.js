const crypto = require('crypto');
const { UnauthorizedError, ForbiddenError } = require('../utils/errors');

function tokensMatch(provided, expected) {
    const a = Buffer.from(provided);
    const b = Buffer.from(expected);
    return a.length === b.length && crypto.timingSafeEqual(a, b);
}

// Exige ADMIN_TOKEN via header X-Admin-Token ou Authorization: Bearer <token>.
function createRequireAdmin({ adminToken }) {
    return (req, res, next) => {
        const provided = req.get('x-admin-token') || (req.get('authorization') || '').replace(/^Bearer\s+/i, '');
        if (!provided) return next(new UnauthorizedError('Autenticação de administrador requerida'));
        if (!adminToken || !tokensMatch(provided, adminToken)) return next(new ForbiddenError('Acesso negado'));
        return next();
    };
}

module.exports = { createRequireAdmin };
