class CourseModel {
  constructor(db) {
    this.db = db;
  }

  findActiveById(id) {
    return this.db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = 1', [id]);
  }

  async count() {
    const { total } = await this.db.get('SELECT COUNT(*) AS total FROM courses');
    return total;
  }

  async create({ title, price }) {
    const { lastID } = await this.db.run(
      'INSERT INTO courses (title, price, active) VALUES (?, ?, 1)',
      [title, price],
    );
    return lastID;
  }

  /** Uma linha por matrícula; curso sem matrícula aparece uma vez, com enrollmentId nulo. */
  listWithEnrollments() {
    return this.db.all(`
      SELECT c.id AS courseId, c.title AS courseTitle,
             e.id AS enrollmentId, u.name AS studentName,
             p.amount AS paymentAmount, p.status AS paymentStatus
      FROM courses c
      LEFT JOIN enrollments e ON e.course_id = c.id
      LEFT JOIN users u ON u.id = e.user_id
      LEFT JOIN payments p ON p.enrollment_id = e.id
      ORDER BY c.id, e.id`);
  }
}

module.exports = CourseModel;
