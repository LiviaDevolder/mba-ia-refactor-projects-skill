const express = require('express');

const { loadConfig } = require('./config');
const { openDatabase } = require('./database/connection');
const { initSchema } = require('./database/schema');

const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const ReportModel = require('./models/reportModel');

const passwordHasher = require('./services/passwordHasher');
const SimulatedPaymentGateway = require('./services/paymentGateway');
const InMemoryCache = require('./services/cache');
const { createLogger } = require('./services/logger');

const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');

const checkoutRoutes = require('./routes/checkoutRoutes');
const adminRoutes = require('./routes/adminRoutes');
const userRoutes = require('./routes/userRoutes');

const { createRequireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');

// Composition root: cria dependências e as injeta em models, services, controllers e rotas.
async function createApp(config = loadConfig()) {
    const logger = createLogger(config.logLevel);
    const db = await openDatabase(config.databaseFile);
    await initSchema(db, passwordHasher);

    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const enrollments = new EnrollmentModel(db);
    const payments = new PaymentModel(db);
    const auditLogs = new AuditLogModel(db);
    const reports = new ReportModel(db);

    const paymentGateway = new SimulatedPaymentGateway({ apiKey: config.paymentGatewayKey, logger });
    const cache = new InMemoryCache();

    const checkoutController = new CheckoutController({
        db, users, courses, enrollments, payments, auditLogs, paymentGateway, passwordHasher, cache,
    });
    const reportController = new ReportController({ reports });
    const userController = new UserController({ db, users });

    const requireAdmin = createRequireAdmin({ adminToken: config.adminToken });
    if (!config.adminToken) logger.warn('ADMIN_TOKEN não definido: rotas administrativas negarão acesso');

    const app = express();
    app.use(express.json());
    app.use(checkoutRoutes({ checkoutController }));
    app.use(adminRoutes({ reportController, requireAdmin }));
    app.use(userRoutes({ userController, requireAdmin }));
    app.use(createErrorHandler({ logger }));

    return { app, db, config, logger };
}

module.exports = { createApp };
