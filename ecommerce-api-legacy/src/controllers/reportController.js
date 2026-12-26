const { PAYMENT_STATUS } = require('../utils/constants');

class ReportController {
    constructor({ courses }) {
        this.courses = courses;
    }

    async financialReport() {
        const report = new Map();
        for (const row of await this.courses.findEnrollmentRows()) {
            if (!report.has(row.courseId)) {
                report.set(row.courseId, { course: row.title, revenue: 0, students: [] });
            }
            if (row.enrollmentId === null) continue;

            const entry = report.get(row.courseId);
            if (row.status === PAYMENT_STATUS.PAID) entry.revenue += row.amount;
            entry.students.push({ student: row.student ?? 'Unknown', paid: row.amount ?? 0 });
        }
        return [...report.values()];
    }
}

module.exports = ReportController;
