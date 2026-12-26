function loadConfig(env = process.env) {
    return Object.freeze({
        host: env.HOST || '127.0.0.1',
        port: Number(env.PORT) || 3000,
        adminToken: env.ADMIN_TOKEN || '',
        paymentGateway: env.PAYMENT_GATEWAY || '',
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        seedDatabase: env.SEED_DATABASE === 'true',
    });
}

module.exports = loadConfig;
