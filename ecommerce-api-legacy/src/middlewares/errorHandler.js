const { AppError } = require('../utils/errors');

// Error handler central. Mantém o formato do legado (texto puro) e preserva os 4xx do framework
// (JSON malformado → 400, payload grande → 413 etc.). Detalhes de erros internos só no log.
function createErrorHandler(logger) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (err instanceof AppError) return res.status(err.status).send(err.message);

        const frameworkStatus = Number(err.status || err.statusCode);
        if (frameworkStatus >= 400 && frameworkStatus < 500) {
            return res.status(frameworkStatus).send(frameworkStatus === 400 ? 'Bad Request' : err.message);
        }

        logger.error('Erro inesperado', { method: req.method, path: req.path, error: err.message, stack: err.stack });
        return res.status(500).send('Erro interno');
    };
}

module.exports = { createErrorHandler };
