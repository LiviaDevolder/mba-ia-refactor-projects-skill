const createApp = require('./app');
const loadConfig = require('./config');
const logger = require('./utils/logger');

function fail(error) {
    logger.error('Falha ao iniciar', { error: error.stack });
    process.exit(1);
}

async function main() {
    const config = loadConfig();
    const app = await createApp(config);
    app.listen(config.port, config.host)
        .on('listening', () => logger.info(`LMS rodando em http://${config.host}:${config.port}`))
        .on('error', fail);
}

main().catch(fail);
