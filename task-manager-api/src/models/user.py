import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from src.database import db
from src.utils.clock import utcnow
from src.utils.constants import ROLE_ADMIN, ROLE_USER

LEGACY_HASH_PATTERN = re.compile(r'[0-9a-f]{32}')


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
        """Serialização pública: nunca inclui o hash da senha."""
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
        return bool(LEGACY_HASH_PATTERN.fullmatch(self.password))

    def check_password(self, raw):
        if self.has_legacy_password():
            digest = hashlib.md5(raw.encode()).hexdigest()  # scan-ok: só verifica hash antigo para migrar no login
            return hmac.compare_digest(digest, self.password)
        return check_password_hash(self.password, raw)

    def is_admin(self):
        return self.role == ROLE_ADMIN
