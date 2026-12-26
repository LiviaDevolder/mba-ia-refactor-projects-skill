import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.clock import utcnow
from utils.constants import ROLE_ADMIN, ROLE_USER

LEGACY_HASH = re.compile(r'[0-9a-f]{32}')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=ROLE_USER)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw):
        self.password = generate_password_hash(raw)

    def has_legacy_password(self):
        return bool(LEGACY_HASH.fullmatch(self.password))

    def check_password(self, raw):
        if self.has_legacy_password():
            # Só verifica bancos criados pelo código antigo; o login regrava no formato forte.
            digest = hashlib.md5(raw.encode()).hexdigest()  # scan-ok: leitura de hash legado para migração
            return hmac.compare_digest(digest, self.password)
        return check_password_hash(self.password, raw)

    def is_admin(self):
        return self.role == ROLE_ADMIN
