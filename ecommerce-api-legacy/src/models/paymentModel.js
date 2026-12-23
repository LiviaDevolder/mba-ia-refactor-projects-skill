class PaymentModel {
  constructor(db) {
    this.db = db;
  }

  async create({ enrollmentId, amount, status }) {
    await this.db.run(
      'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
      [enrollmentId, amount, status],
    );
  }
}

module.exports = PaymentModel;
