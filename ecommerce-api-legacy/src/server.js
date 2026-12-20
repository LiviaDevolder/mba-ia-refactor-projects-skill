const config = require('./config');
const { createApp } = require('./app');

createApp({ config })
    .then(({ app, logger }) => {
        app.listen(config.port, () => logger.info('LMS API rodando', { port: config.port }));
    })
    .catch((err) => {
        process.stderr.write(`Falha ao iniciar a aplicação: ${err.stack || err}\n`);
        process.exit(1);
    });
