// Configuração lida do ambiente. Nenhum segredo literal: valores de desenvolvimento ficam em .env.example.
function loadConfig(env = process.env) {
    return Object.freeze({
        port: Number(env.PORT) || 3000,
        host: env.HOST || '127.0.0.1', // só local por padrão; HOST=0.0.0.0 expõe explicitamente
        adminToken: env.ADMIN_TOKEN || '', // vazio => rotas administrativas negam acesso
        paymentGateway: env.PAYMENT_GATEWAY || '', // 'simulated' só em desenvolvimento; vazio => falha fechada
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        logLevel: env.LOG_LEVEL || 'info',
    });
}

module.exports = { loadConfig };
