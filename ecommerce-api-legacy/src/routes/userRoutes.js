const express = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = (controller, requireAdmin) => {
    const router = express.Router();
    router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
        await controller.remove(req.params.id);
        res.send('Usuário deletado');
    }));
    return router;
};
