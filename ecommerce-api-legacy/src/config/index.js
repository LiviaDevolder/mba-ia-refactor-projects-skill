const fs = require('fs');
const path = require('path');

const ENV_FILE = path.resolve(__dirname, '../../.env');

function loadConfig() {
  // Variáveis já definidas no ambiente têm prioridade sobre o .env.
  if (fs.existsSync(ENV_FILE)) process.loadEnvFile(ENV_FILE);

  const { env } = process;
  return Object.freeze({
    host: env.HOST || '127.0.0.1',
    port: Number(env.PORT) || 3000,
    databasePath: env.DATABASE_PATH || ':memory:',
    seedDatabase: env.SEED_DATABASE === 'true',
    adminToken: env.ADMIN_TOKEN || '', // vazio => rotas administrativas negam acesso
    paymentGateway: env.PAYMENT_GATEWAY || '', // vazio => checkout responde 503
  });
}

module.exports = loadConfig;
