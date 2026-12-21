const { STATUS_CODES } = require('http');
const { AppError } = require('../utils/errors');

// Error handler central. Mantém o formato original dos erros desta API: texto puro.
function createErrorHandler({ logger }) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (err instanceof AppError) {
            return res.status(err.status).send(err.message);
        }
        if (err.type === 'entity.parse.failed') {
            return res.status(400).send('Bad Request');
        }
        // Erros de cliente do próprio Express (413, 415, URL malformada...): mantém o status, sem detalhes internos.
        if (err.status >= 400 && err.status < 500) {
            return res.status(err.status).send(STATUS_CODES[err.status] || 'Bad Request');
        }
        logger.error(`Erro inesperado em ${req.method} ${req.originalUrl}`, err);
        return res.status(500).send('Erro interno');
    };
}

module.exports = { createErrorHandler };
