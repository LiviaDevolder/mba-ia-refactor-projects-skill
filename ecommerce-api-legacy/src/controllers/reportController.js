const { PAYMENT_STATUS } = require('../utils/constants');

const UNKNOWN_STUDENT = 'Unknown';

class ReportController {
  constructor({ models }) {
    this.models = models;
  }

  async financialReport() {
    const rows = await this.models.courses.listWithEnrollments();
    const reportByCourse = new Map();

    for (const row of rows) {
      if (!reportByCourse.has(row.courseId)) {
        reportByCourse.set(row.courseId, { course: row.courseTitle, revenue: 0, students: [] });
      }
      if (row.enrollmentId === null) continue;

      const entry = reportByCourse.get(row.courseId);
      if (row.paymentStatus === PAYMENT_STATUS.PAID) entry.revenue += row.paymentAmount;
      entry.students.push({
        student: row.studentName ?? UNKNOWN_STUDENT,
        paid: row.paymentAmount ?? 0,
      });
    }

    return [...reportByCourse.values()];
  }
}

module.exports = ReportController;
