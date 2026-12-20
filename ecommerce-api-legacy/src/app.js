const express = require('express');
const defaultConfig = require('./config');
const { openDatabase } = require('./database/connection');
const { initDatabase } = require('./database/schema');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const passwordHasher = require('./services/passwordHasher');
const SandboxPaymentGateway = require('./services/paymentGateway');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const checkoutRoutes = require('./routes/checkoutRoutes');
const adminRoutes = require('./routes/adminRoutes');
const userRoutes = require('./routes/userRoutes');
const { requireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');
const { createLogger } = require('./utils/logger');

// Composition root: cria banco, models, services e controllers e injeta as dependências.
async function createApp({ config = defaultConfig, db, logger = createLogger(config.logLevel), paymentGateway } = {}) {
    const database = db || await openDatabase(config.dbPath);
    await initDatabase(database, passwordHasher);

    const users = new UserModel(database);
    const courses = new CourseModel(database);
    const enrollments = new EnrollmentModel(database);
    const payments = new PaymentModel(database);
    const auditLogs = new AuditLogModel(database);
    const gateway = paymentGateway || new SandboxPaymentGateway({ apiKey: config.paymentGatewayKey, logger });

    const checkoutController = new CheckoutController({
        db: database, users, courses, enrollments, payments, auditLogs, paymentGateway: gateway, passwordHasher,
    });
    const reportController = new ReportController({ courses });
    const userController = new UserController({ db: database, users, enrollments, payments });
    const adminOnly = requireAdmin(config);

    const app = express();
    app.use(express.json());
    app.use(checkoutRoutes({ checkoutController }));
    app.use(adminRoutes({ reportController, requireAdmin: adminOnly }));
    app.use(userRoutes({ userController, requireAdmin: adminOnly }));
    app.use(createErrorHandler(logger));

    return { app, db: database, logger };
}

module.exports = { createApp };
