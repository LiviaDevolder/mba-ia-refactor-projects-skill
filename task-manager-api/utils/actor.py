from dataclasses import dataclass
from typing import Optional

from utils.errors import ForbiddenError


@dataclass(frozen=True)
class Actor:
    """Quem faz a requisição. user_id é None para o ADMIN_TOKEN."""
    user_id: Optional[int]
    is_admin: bool

    def require_owner(self, owner_id):
        if not self.is_admin and (owner_id is None or owner_id != self.user_id):
            raise ForbiddenError('Acesso negado')
