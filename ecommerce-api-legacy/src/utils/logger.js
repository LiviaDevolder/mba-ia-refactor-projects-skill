const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const write = (lvl, stream) => (message, meta) => {
        if (LEVELS[lvl] < threshold) return;
        const entry = { time: new Date().toISOString(), level: lvl, message, ...(meta || {}) };
        stream.write(`${JSON.stringify(entry)}\n`);
    };
    return {
        debug: write('debug', process.stdout),
        info: write('info', process.stdout),
        warn: write('warn', process.stderr),
        error: write('error', process.stderr),
    };
}

module.exports = { createLogger };
