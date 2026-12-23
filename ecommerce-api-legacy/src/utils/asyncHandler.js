/** Encaminha ao error handler as rejeições de handlers async (o Express 4 não faz isso). */
module.exports = (handler) => (req, res, next) =>
  Promise.resolve(handler(req, res, next)).catch(next);
