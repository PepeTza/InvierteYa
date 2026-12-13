"""Modelo AML de anomalías (Isolation Forest) · Sesión 4 (Track 1 · Jesús).

Este módulo define las CARACTERÍSTICAS de cada operación (una sola fuente de verdad para el
entrenamiento en ia/entrenar_aml.py y para la API en app/core/aml.py) y carga el modelo entrenado.

El modelo solo produce un puntaje 0-1: nunca bloquea ni reporta. La decisión es del oficial de
cumplimiento (supervisión humana). Entrenado con datos 100% sintéticos.
"""
from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

RUTA_MODELO = Path(__file__).resolve().parent / "modelo_aml.joblib"

# Umbral interno de reporte por operación (USD). Configurable; contrato S4 §6.2.
UMBRAL_REPORTE_USD = 100.0
# Tope mensual por rango de ahorro declarado en el cuestionario (1: $5-20, 2: $20-50, 3: $50-100, 4: >$100).
TOPE_AHORRO_USD = {1: 20.0, 2: 50.0, 3: 100.0, 4: 250.0}
TOPE_AHORRO_NO_DECLARADO = 100.0

VARIABLES = ["monto_usd", "log_monto", "ops_24h", "monto_24h", "ops_7d", "aportes_30d_vs_ahorro",
             "medios_30d", "horas_desde_anterior", "es_rescate", "rescate_vs_aportes_72h",
             "cerca_umbral", "cerca_umbral_24h"]


def tope_ahorro(ahorro_rango: int | None) -> float:
    return TOPE_AHORRO_USD.get(int(ahorro_rango), TOPE_AHORRO_NO_DECLARADO) if ahorro_rango else \
        TOPE_AHORRO_NO_DECLARADO


def _cerca_umbral(monto: float) -> bool:
    return 0.90 * UMBRAL_REPORTE_USD <= monto < UMBRAL_REPORTE_USD


def caracteristicas(op: dict, previas: list[dict], ahorro_rango: int | None) -> dict:
    """Variables de una operación a partir de las operaciones PREVIAS del mismo usuario.

    Cada operación: {"tipo": "APORTE"|"RESCATE", "monto_usd": float, "momento": datetime,
    "token_hash": str | None}.
    """
    t: datetime = op["momento"]
    ventana = [p for p in previas if p["momento"] <= t] + [op]

    def en(horas: float) -> list[dict]:
        return [p for p in ventana if p["momento"] > t - timedelta(hours=horas)]

    v24, v72, v7d, v30d = en(24), en(72), en(24 * 7), en(24 * 30)
    aportes_30d = sum(p["monto_usd"] for p in v30d if p["tipo"] == "APORTE")
    aportes_72h_previos = sum(p["monto_usd"] for p in v72 if p["tipo"] == "APORTE" and p is not op)
    anteriores = [p["momento"] for p in previas if p["momento"] <= t]
    horas = (t - max(anteriores)).total_seconds() / 3600 if anteriores else 720.0
    es_rescate = op["tipo"] == "RESCATE"
    return {
        "monto_usd": op["monto_usd"],
        "log_monto": math.log1p(op["monto_usd"]),
        "ops_24h": len(v24),
        "monto_24h": sum(p["monto_usd"] for p in v24),
        "ops_7d": len(v7d),
        "aportes_30d_vs_ahorro": aportes_30d / tope_ahorro(ahorro_rango),
        "aportes_30d_usd": aportes_30d,           # no entra al modelo: lo usa la regla INCOHERENTE_PERFIL
        "medios_30d": len({p["token_hash"] for p in v30d if p.get("token_hash")}),
        "horas_desde_anterior": min(horas, 720.0),
        "es_rescate": float(es_rescate),
        "rescate_vs_aportes_72h": (min(5.0, op["monto_usd"] / aportes_72h_previos)
                                   if es_rescate and aportes_72h_previos > 0 else 0.0),
        "cerca_umbral": float(_cerca_umbral(op["monto_usd"]) and not es_rescate),
        "cerca_umbral_24h": sum(1 for p in v24 if p["tipo"] == "APORTE" and _cerca_umbral(p["monto_usd"])),
    }


def calibrar(puntajes_crudos, cuantil_alerta: float) -> dict:
    """Puntos de anclaje para llevar el puntaje crudo del Isolation Forest a la escala 0-1."""
    import numpy as np

    s = np.asarray(puntajes_crudos)
    return {"p50": float(np.quantile(s, 0.50)), "umbral": float(np.quantile(s, cuantil_alerta)),
            "maximo": float(s.max()), "cuantil_alerta": cuantil_alerta}


def a_escala(crudo: float, cal: dict) -> float:
    """< umbral -> [0, 0,5) · >= umbral -> [0,5, 1]. 0,5 es el umbral de alerta del modelo."""
    p50, umbral, maximo = cal["p50"], cal["umbral"], cal["maximo"]
    if crudo < umbral:
        return round(max(0.0, 0.5 * (crudo - p50) / (umbral - p50)), 4)
    return round(0.5 + 0.5 * min(1.0, (crudo - umbral) / max(1e-9, maximo - umbral)), 4)


@lru_cache(maxsize=1)
def _cargar():
    if not RUTA_MODELO.exists():
        return None
    try:
        import joblib

        return joblib.load(RUTA_MODELO)
    except Exception as e:  # noqa: BLE001 - la API sigue funcionando solo con reglas
        # No falla en silencio: suele ser otra versión de scikit-learn (fijada en requirements.txt).
        logging.getLogger(__name__).warning("Modelo AML no disponible (%s: %s); se usan solo reglas.",
                                            type(e).__name__, e)
        return None


def disponible() -> bool:
    return _cargar() is not None


def puntaje(variables: dict) -> float | None:
    """Puntaje 0-1 del modelo, o None si el modelo no está entrenado (la API usa solo reglas)."""
    paquete = _cargar()
    if paquete is None:
        return None
    import pandas as pd

    x = pd.DataFrame([[variables[v] for v in VARIABLES]], columns=VARIABLES)
    crudo = float(-paquete["modelo"].score_samples(x)[0])
    return a_escala(crudo, paquete["calibracion"])


def version() -> str | None:
    paquete = _cargar()
    return paquete.get("version") if paquete else None
