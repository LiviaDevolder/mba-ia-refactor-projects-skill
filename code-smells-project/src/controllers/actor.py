"""Quem está fazendo a requisição, e a regra de dono do recurso."""
from dataclasses import dataclass

from src.utils.errors import ForbiddenError


@dataclass(frozen=True)
class Actor:
    usuario_id: int | None
    is_admin: bool


def exigir_dono_ou_admin(actor, usuario_id):
    if not actor.is_admin and actor.usuario_id != usuario_id:
        raise ForbiddenError("Acesso negado")
