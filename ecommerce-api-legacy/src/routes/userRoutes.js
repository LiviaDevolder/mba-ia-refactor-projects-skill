const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

function userRoutes({ userController, requireAdmin }) {
    const router = express.Router();

    router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
        res.send(await userController.delete(req.params.id));
    }));

    return router;
}

module.exports = userRoutes;
