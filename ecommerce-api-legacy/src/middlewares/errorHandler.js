const { STATUS_CODES } = require('http');
const { AppError } = require('../utils/errors');

/** Erros saem em texto puro, o formato que a API sempre usou. */
module.exports = (logger) => (err, req, res, next) => {
  if (res.headersSent) return next(err);

  if (err instanceof AppError) return res.status(err.status).send(err.message);

  // Erros 4xx do próprio Express (JSON malformado, corpo grande demais...) mantêm o status.
  if (err.status >= 400 && err.status < 500) {
    return res.status(err.status).send(STATUS_CODES[err.status]);
  }

  logger.error('Erro inesperado', { method: req.method, path: req.path, stack: err.stack });
  return res.status(500).send('Erro interno');
};
