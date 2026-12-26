function write(stream, level, message, context) {
    const suffix = context ? ` ${JSON.stringify(context)}` : '';
    stream.write(`${new Date().toISOString()} ${level} ${message}${suffix}\n`);
}

module.exports = {
    info: (message, context) => write(process.stdout, 'INFO', message, context),
    error: (message, context) => write(process.stderr, 'ERROR', message, context),
};
