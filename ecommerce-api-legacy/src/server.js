const { loadConfig } = require('./config');
const { createLogger } = require('./services/logger');
const { createApp } = require('./app');

async function main() {
    const config = loadConfig();
    const logger = createLogger(config.logLevel);
    const { app } = await createApp({ config, logger });
    app.listen(config.port, config.host, () => {
        logger.info('LMS API iniciada', { port: config.port });
    });
}

main().catch((err) => {
    process.stderr.write(`Falha ao iniciar a aplicação: ${err.stack || err}\n`);
    process.exit(1);
});
