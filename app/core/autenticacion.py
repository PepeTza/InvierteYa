"""Autenticación por usuario y por rol · Sesión 4 · contrato S4 §2.

Responde a la retroalimentación S3-3 y corrige el BOLA (OWASP API1:2023, *Broken Object Level
Authorization*): en la S3 cualquier `demo-token` podía leer los datos personales de cualquier usuario.

  * Token de USUARIO `utk_…`: se emite UNA vez al registrarse; solo se guarda su hash SHA-256.
    Solo da acceso a los recursos del propio usuario.
  * Token de OPERADOR (`INVIERTEYA_TOKEN_OPERADOR`, por defecto `operador-demo`): operaciones,
    cumplimiento, fiduciario y demo. Cada lectura de datos de un usuario queda en la bitácora.
  * `demo-token` (heredado S2/S3): actúa como operador SOLO si `INVIERTEYA_MODO_DEMO=1` (por defecto
    en local y en las pruebas). En producción se apaga.

SIMULADO: en producción serían tokens OAuth2/JWT de corta duración validados en el API Gateway.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass


class ErrorAcceso(Exception):
    def __init__(self, codigo: str, mensaje: str, http: int):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.http = codigo, mensaje, http


@dataclass(frozen=True)
class Identidad:
    rol: str                         # USUARIO | OPERADOR
    usuario_id: str | None = None
    via_demo: bool = False

    @property
    def es_operador(self) -> bool:
        return self.rol == "OPERADOR"

    @property
    def quien(self) -> str:
        return "operador" if self.es_operador else "titular"


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _modo_demo() -> bool:
    return os.getenv("INVIERTEYA_MODO_DEMO", "1") == "1"


class RegistroTokens:
    """Tokens de usuario en memoria (solo hashes)."""

    def __init__(self):
        self._por_hash: dict[str, str] = {}

    def emitir(self, usuario_id: str) -> str:
        token = "utk_" + secrets.token_urlsafe(24)
        self._por_hash[_hash(token)] = usuario_id
        return token

    def revocar_usuario(self, usuario_id: str) -> int:
        hashes = [h for h, u in self._por_hash.items() if u == usuario_id]
        for h in hashes:
            del self._por_hash[h]
        return len(hashes)

    def identificar(self, token: str | None) -> Identidad:
        if not token:
            raise ErrorAcceso("TOKEN_INVALIDO", "Falta el token de acceso.", 401)
        operador = os.getenv("INVIERTEYA_TOKEN_OPERADOR", "operador-demo")
        if hmac.compare_digest(token, operador):
            return Identidad("OPERADOR")
        if _modo_demo() and hmac.compare_digest(token, os.getenv("INVIERTEYA_TOKEN_DEMO", "demo-token")):
            return Identidad("OPERADOR", via_demo=True)
        usuario_id = self._por_hash.get(_hash(token))
        if usuario_id is None:
            raise ErrorAcceso("TOKEN_INVALIDO", "Token inválido o revocado.", 401)
        return Identidad("USUARIO", usuario_id)


def exigir_titular(ident: Identidad, usuario_id: str | None):
    """El usuario solo accede a lo suyo; el operador accede a todo (y queda auditado)."""
    if ident.es_operador:
        return
    if usuario_id is None or ident.usuario_id != usuario_id:
        raise ErrorAcceso("ACCESO_DENEGADO", "No puedes acceder a los datos de otro usuario.", 403)


def exigir_operador(ident: Identidad):
    if not ident.es_operador:
        raise ErrorAcceso("ACCESO_DENEGADO", "Esta operación es solo para operadores autorizados.", 403)
