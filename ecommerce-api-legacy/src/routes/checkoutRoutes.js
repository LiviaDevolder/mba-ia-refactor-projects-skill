const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const { validateCheckoutPayload } = require('../utils/validators');

module.exports = function checkoutRoutes({ checkoutController }) {
    const router = express.Router();

    router.post('/api/checkout', asyncHandler(async (req, res) => {
        const input = validateCheckoutPayload(req.body);
        const result = await checkoutController.checkout(input);
        res.status(200).json(result);
    }));

    return router;
};
