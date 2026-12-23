const LEVELS = { info: process.stdout, warn: process.stderr, error: process.stderr };

const write = (level) => (message, context = {}) => {
  const entry = { time: new Date().toISOString(), level, message, ...context };
  LEVELS[level].write(`${JSON.stringify(entry)}\n`);
};

module.exports = { info: write('info'), warn: write('warn'), error: write('error') };
