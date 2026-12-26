const express = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = (controller, bodyParsers) => {
    const router = express.Router();
    router.post('/api/checkout', bodyParsers, asyncHandler(async (req, res) => {
        res.status(200).json(await controller.checkout(req.body, req.ip));
    }));
    return router;
};
