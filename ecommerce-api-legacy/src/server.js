const loadConfig = require('./config');
const createApp = require('./app');
const logger = require('./utils/logger');

async function start() {
  const config = loadConfig();
  if (!config.adminToken) logger.warn('ADMIN_TOKEN ausente: rotas administrativas negam acesso');
  if (!config.paymentGateway) logger.warn('PAYMENT_GATEWAY ausente: checkout responde 503');

  const app = await createApp({ config, logger });
  app.listen(config.port, config.host, () => {
    logger.info('LMS API no ar', { host: config.host, port: config.port });
  });
}

start().catch((err) => {
  logger.error('Falha ao iniciar a aplicação', { stack: err.stack });
  process.exit(1);
});
