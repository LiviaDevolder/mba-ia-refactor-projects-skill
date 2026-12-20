const crypto = require('crypto');
const { UnauthorizedError, ForbiddenError } = require('../utils/errors');

function safeEqual(a, b) {
    const left = Buffer.from(a);
    const right = Buffer.from(b);
    return left.length === right.length && crypto.timingSafeEqual(left, right);
}

// Exige o token ADMIN_TOKEN via `X-Admin-Token` ou `Authorization: Bearer <token>`.
function requireAdmin(config) {
    return (req, res, next) => {
        const provided = req.get('x-admin-token') || (req.get('authorization') || '').replace(/^Bearer\s+/i, '').trim();
        if (!provided) return next(new UnauthorizedError());
        if (!config.adminToken || !safeEqual(provided, config.adminToken)) return next(new ForbiddenError());
        return next();
    };
}

module.exports = { requireAdmin };
