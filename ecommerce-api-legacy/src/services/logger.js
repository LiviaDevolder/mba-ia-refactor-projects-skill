const LEVELS = { debug: 10, info: 20, warn: 30, error: 40, silent: 100 };

// Logger mínimo com níveis; única saída de log da aplicação.
function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const write = (name, stream) => (message, extra) => {
        if (LEVELS[name] < threshold) return;
        const line = `${new Date().toISOString()} [${name.toUpperCase()}] ${message}`;
        stream.write(extra ? `${line} ${extra.stack || extra}\n` : `${line}\n`);
    };
    return {
        debug: write('debug', process.stdout),
        info: write('info', process.stdout),
        warn: write('warn', process.stderr),
        error: write('error', process.stderr),
    };
}

module.exports = { createLogger };
