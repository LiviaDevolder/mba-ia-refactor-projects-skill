// Configuração lida do ambiente. Nenhum segredo literal: defaults só de desenvolvimento.
function loadConfig(env = process.env) {
    return Object.freeze({
        port: Number(env.PORT) || 3000,
        databaseFile: env.DATABASE_FILE || ':memory:',
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        adminToken: env.ADMIN_TOKEN || '', // vazio => rotas administrativas negam acesso
        logLevel: env.LOG_LEVEL || 'info',
    });
}

module.exports = { loadConfig };
