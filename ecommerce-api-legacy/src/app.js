const express = require('express');

const createDatabase = require('./database/connection');
const initSchema = require('./database/schema');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const AttemptLimiter = require('./services/attemptLimiter');
const passwordHasher = require('./services/passwordHasher');
const createPaymentGateway = require('./services/paymentGateway');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const createCheckoutRouter = require('./routes/checkoutRoutes');
const createAdminRouter = require('./routes/adminRoutes');
const createUserRouter = require('./routes/userRoutes');
const createRequireAdmin = require('./middlewares/auth');
const validateBody = require('./middlewares/validateBody');
const createErrorHandler = require('./middlewares/errorHandler');
const KeyedLock = require('./utils/keyedLock');
const logger = require('./utils/logger');
const { LIMITS, PASSWORD_ATTEMPTS } = require('./utils/constants');
const { NotFoundError } = require('./utils/errors');

async function createApp(config) {
    const db = createDatabase(':memory:');
    await initSchema(db, { seedDatabase: config.seedDatabase, passwordHasher });

    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const accountLock = new KeyedLock();
    const checkoutController = new CheckoutController({
        db,
        users,
        courses,
        enrollments: new EnrollmentModel(db),
        payments: new PaymentModel(db),
        auditLogs: new AuditLogModel(db),
        passwordHasher,
        paymentGateway: createPaymentGateway(config),
        accountLock,
        attemptLimiter: new AttemptLimiter(PASSWORD_ATTEMPTS),
        logger,
    });
    const requireAdmin = createRequireAdmin(config.adminToken);

    const app = express();
    app.disable('x-powered-by');
    // O corpo só é lido na rota que o usa: as administrativas autenticam antes de tudo.
    app.use(createCheckoutRouter(checkoutController, [express.json({ limit: LIMITS.bodySize }), validateBody]));
    app.use(createAdminRouter(new ReportController({ courses }), requireAdmin));
    app.use(createUserRouter(new UserController({ users, accountLock }), requireAdmin));
    app.use((req, res, next) => next(new NotFoundError()));
    app.use(createErrorHandler(logger));
    return app;
}

module.exports = createApp;
