const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const { parseId } = require('../utils/validators');

module.exports = function userRoutes({ userController, requireAdmin }) {
    const router = express.Router();

    router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
        await userController.deleteUser(parseId(req.params.id));
        res.send('Usuário deletado');
    }));

    return router;
};
