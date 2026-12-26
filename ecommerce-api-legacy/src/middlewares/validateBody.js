const { LIMITS } = require('../utils/constants');
const { ValidationError } = require('../utils/errors');
const { exceedsDepth } = require('../utils/validators');

module.exports = (req, res, next) => {
    next(exceedsDepth(req.body, LIMITS.jsonDepth) ? new ValidationError('JSON inválido') : undefined);
};
