"""Salud del servicio · Sesión 4 · contrato S4 §8.1 (sin autenticación, sin datos personales).

  * GET /salud        (liveness): el proceso responde. Si falla, el orquestador REINICIA el contenedor.
  * GET /salud/listo  (readiness): los componentes críticos funcionan. Si falla (503), el balanceador
    deja de enviarle tráfico a esta réplica hasta que se recupere (ver docs/operacion/PLAN_OPERACION.md).
"""
from __future__ import annotations

VERSION = "0.4.0"


def vivo() -> dict:
    return {"estado": "ok", "version": VERSION}


def listo(servicio, bitacora) -> tuple[bool, dict]:
    componentes: dict = {}
    try:
        from ia import predictor, predictor_abandono, predictor_aml
        cargados = [predictor.cargar() is not None, predictor_abandono.cargar() is not None,
                    predictor_aml.disponible()]
        # Sin modelos la API sigue operando con reglas de respaldo: degradado, no caído.
        componentes["modelos"] = "ok" if all(cargados) else "degradado_reglas"
    except Exception:  # pragma: no cover - defensivo
        componentes["modelos"] = "degradado_reglas"
    try:
        componentes["catalogo"] = "ok" if len(servicio.catalogo.obtener()) > 0 else "falla"
    except Exception:
        componentes["catalogo"] = "falla"
    try:
        sobre = servicio.cifrador.cifrar("ping", "salud")
        componentes["kms"] = "ok" if servicio.cifrador.descifrar(sobre, "salud") == "ping" else "falla"
    except Exception:
        componentes["kms"] = "falla"
    componentes["bitacora_integra"] = bool(bitacora.verificar_integridad())
    ok = (componentes["catalogo"] == "ok" and componentes["kms"] == "ok" and componentes["bitacora_integra"])
    return ok, {"listo": ok, "version": VERSION, "componentes": componentes}
