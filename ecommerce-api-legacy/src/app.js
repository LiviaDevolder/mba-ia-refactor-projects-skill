const express = require('express');
const Database = require('./database/connection');
const { initDatabase } = require('./database/schema');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const passwordHasher = require('./services/passwordHasher');
const { createPaymentGateway } = require('./services/paymentGateway');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const checkoutRoutes = require('./routes/checkoutRoutes');
const adminRoutes = require('./routes/adminRoutes');
const userRoutes = require('./routes/userRoutes');
const { requireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');

// Composition root: cria o banco, os models, os services e os controllers e injeta as dependências.
async function createApp({ config, logger }) {
    const db = await Database.open(':memory:');
    await initDatabase(db, passwordHasher);

    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const enrollments = new EnrollmentModel(db);
    const payments = new PaymentModel(db);
    const auditLogs = new AuditLogModel(db);
    const paymentGateway = createPaymentGateway(config, logger);

    const checkoutController = new CheckoutController({
        db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher,
    });
    const reportController = new ReportController({ courses });
    const userController = new UserController({ users });
    const adminOnly = requireAdmin(config);

    const app = express();
    app.use(express.json());
    app.use(checkoutRoutes({ checkoutController }));
    app.use(adminRoutes({ reportController, requireAdmin: adminOnly }));
    app.use(userRoutes({ userController, requireAdmin: adminOnly }));
    app.use(createErrorHandler(logger));

    return { app, db };
}

module.exports = { createApp };
