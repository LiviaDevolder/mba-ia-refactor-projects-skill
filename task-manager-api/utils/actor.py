from dataclasses import dataclass


@dataclass(frozen=True)
class Actor:
    """Quem faz a requisição. user_id é None quando a credencial é o ADMIN_TOKEN."""
    user_id: int | None
    is_admin: bool

    def can_manage(self, owner_id):
        return self.is_admin or (owner_id is not None and self.user_id == owner_id)
