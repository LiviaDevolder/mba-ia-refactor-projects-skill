const express = require('express');

const Database = require('./database/connection');
const createSchema = require('./database/schema');
const seedDatabase = require('./database/seed');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const passwordHasher = require('./services/passwordHasher');
const createPaymentGateway = require('./services/paymentGateway');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const checkoutRoutes = require('./routes/checkoutRoutes');
const reportRoutes = require('./routes/reportRoutes');
const userRoutes = require('./routes/userRoutes');
const createRequireAdmin = require('./middlewares/auth');
const createErrorHandler = require('./middlewares/errorHandler');

/** Composition root: cria as dependências e as injeta. */
async function createApp({ config, logger }) {
  const db = await Database.open(config.databasePath);
  await createSchema(db);

  const models = {
    users: new UserModel(db),
    courses: new CourseModel(db),
    enrollments: new EnrollmentModel(db),
    payments: new PaymentModel(db),
    auditLogs: new AuditLogModel(db),
  };
  if (config.seedDatabase) await seedDatabase({ db, models, passwordHasher });

  const paymentGateway = createPaymentGateway(config.paymentGateway);
  const requireAdmin = createRequireAdmin(config.adminToken);

  const app = express();
  app.use(express.json());
  app.use(checkoutRoutes({
    checkoutController: new CheckoutController({
      db, models, passwordHasher, paymentGateway, logger,
    }),
  }));
  app.use(reportRoutes({ reportController: new ReportController({ models }), requireAdmin }));
  app.use(userRoutes({ userController: new UserController({ models }), requireAdmin }));
  app.use(createErrorHandler(logger));

  return app;
}

module.exports = createApp;
