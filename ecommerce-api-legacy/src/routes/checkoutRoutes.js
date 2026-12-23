const { Router } = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = ({ checkoutController }) => {
  const router = Router();

  router.post('/api/checkout', asyncHandler(async (req, res) => {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body;
    res.json(await checkoutController.checkout({ name, email, password, courseId, cardNumber }));
  }));

  return router;
};
