const { AppError } = require('../utils/errors');

// Erros do parser e do framework chegam em inglês: a resposta usa o idioma da API.
const PARSER_MESSAGES = {
    'entity.parse.failed': 'JSON inválido',
    'entity.too.large': 'Requisição grande demais',
    'encoding.unsupported': 'Tipo de conteúdo não suportado',
    'charset.unsupported': 'Tipo de conteúdo não suportado',
};

// As respostas de erro desta API sempre foram texto puro.
module.exports = (logger) => (err, req, res, next) => {
    if (res.headersSent) return next(err);

    const status = err.status || 500;
    if (err instanceof AppError) return res.status(status).type('text').send(err.message);
    if (status < 500) {
        return res.status(status).type('text').send(PARSER_MESSAGES[err.type] || 'Requisição inválida');
    }
    logger.error('Erro inesperado', { error: err.stack });
    return res.status(500).type('text').send('Erro interno');
};
