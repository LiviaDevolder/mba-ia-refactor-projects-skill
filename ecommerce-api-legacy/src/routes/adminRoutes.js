const express = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = (controller, requireAdmin) => {
    const router = express.Router();
    router.get('/api/admin/financial-report', requireAdmin, asyncHandler(async (req, res) => {
        res.json(await controller.financialReport());
    }));
    return router;
};
