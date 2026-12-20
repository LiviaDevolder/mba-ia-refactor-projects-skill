const { createApp } = require('./app');

createApp()
    .then(({ app, config, logger }) => {
        app.listen(config.port, () => logger.info(`LMS API rodando na porta ${config.port}`));
    })
    .catch((err) => {
        process.stderr.write(`Falha ao iniciar a aplicação: ${err.stack || err}\n`);
        process.exit(1);
    });
