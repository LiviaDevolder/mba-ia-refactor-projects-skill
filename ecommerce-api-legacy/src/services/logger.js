const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };

// Logger mínimo com níveis, uma linha JSON por evento. Nunca registre cartão completo, senha ou chaves.
function createLogger(level = 'info', stream = process.stdout) {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const write = (name) => (message, meta = {}) => {
        if (LEVELS[name] < threshold) return;
        const entry = { time: new Date().toISOString(), level: name, message, ...meta };
        if (meta instanceof Error) Object.assign(entry, { error: meta.message, stack: meta.stack });
        stream.write(`${JSON.stringify(entry)}\n`);
    };
    return { debug: write('debug'), info: write('info'), warn: write('warn'), error: write('error') };
}

module.exports = { createLogger };
