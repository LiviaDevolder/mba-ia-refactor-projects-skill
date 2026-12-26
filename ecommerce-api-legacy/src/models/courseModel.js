class CourseModel {
    constructor(db) {
        this.db = db;
    }

    findActiveById(id) {
        return this.db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = 1', [id]);
    }

    // Uma linha por matrícula (ou uma linha sem matrícula para curso vazio).
    findEnrollmentRows() {
        return this.db.all(`
            SELECT c.id AS courseId, c.title, e.id AS enrollmentId, u.name AS student, p.amount, p.status
            FROM courses c
            LEFT JOIN enrollments e ON e.course_id = c.id
            LEFT JOIN users u ON u.id = e.user_id
            LEFT JOIN payments p ON p.enrollment_id = e.id
            ORDER BY c.id, e.id
        `);
    }
}

module.exports = CourseModel;
