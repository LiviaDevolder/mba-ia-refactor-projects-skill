const { PAYMENT_STATUS } = require('../utils/constants');

const SAMPLE_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br', password: '123' }; // scan-ok: senha de exemplo do seed
const SAMPLE_COURSES = [
  { title: 'Clean Architecture', price: 997 },
  { title: 'Docker', price: 497 },
];

/** Dados de exemplo para desenvolvimento; não faz nada se o banco já tiver cursos. */
async function seedDatabase({ db, models, passwordHasher }) {
  const passwordHash = await passwordHasher.hash(SAMPLE_USER.password);

  await db.transaction(async () => {
    if (await models.courses.count() > 0) return;

    const courseIds = [];
    for (const course of SAMPLE_COURSES) courseIds.push(await models.courses.create(course));

    const userId = await models.users.create({ ...SAMPLE_USER, passwordHash });
    const enrollmentId = await models.enrollments.create({ userId, courseId: courseIds[0] });
    await models.payments.create({
      enrollmentId,
      amount: SAMPLE_COURSES[0].price,
      status: PAYMENT_STATUS.PAID,
    });
  });
}

module.exports = seedDatabase;
