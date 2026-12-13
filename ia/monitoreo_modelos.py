"""Monitoreo de los 4 modelos de IA · Sesión 4 · contrato S4 §8.2 y GOBERNANZA_IA §5.

Para cada modelo compara la ventana ACTUAL con la de ENTRENAMIENTO (referencia):
  * Drift de datos: PSI (Population Stability Index) por variable de entrada.
        PSI = Σ (actual% − ref%) · ln(actual% / ref%)   con 10 tramos por cuantiles de la referencia.
        < 0,1 estable · 0,1–0,2 cambio moderado · > 0,2 cambio significativo → ALERTA_DRIFT.
  * Desempeño: métrica actual vs línea base del entrenamiento. Si cae más que la tolerancia
    (0,05 en AUC, recall o F1; 2 puntos de MAPE) → REVISION_DESEMPENO.

Lo ejecuta a diario el job programado (scripts/controles_programados.py, C5) y lo expone
GET /v1/operaciones/monitoreo-modelos. NUNCA reentrena en automático: una alerta abre un issue
y el dueño del modelo decide con supervisión humana.

SIMULADO: en el MVP la "ventana actual" es el tramo más reciente de cada dataset sintético
(no hay producción real). `simular_drift` desplaza una variable para demostrar que el control detecta.
"""
from __future__ import annotations

import json
import logging
import warnings
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATOS, DOCS = RAIZ / "data", RAIZ / "docs" / "ia"
PSI_ALERTA = 0.2
TOLERANCIA = {"f1_macro": 0.05, "auc_roc": 0.05, "recall": 0.05, "mape_pct": 2.0}
MAYOR_ES_MEJOR = {"f1_macro": True, "auc_roc": True, "recall": True, "mape_pct": False}
MODELOS = ("perfil", "abandono", "flujos", "aml")
log = logging.getLogger("invierteya.ia.monitoreo")


def psi(referencia, actual, tramos: int = 10) -> float:
    ref = np.asarray(pd.to_numeric(pd.Series(referencia), errors="coerce").dropna(), dtype=float)
    act = np.asarray(pd.to_numeric(pd.Series(actual), errors="coerce").dropna(), dtype=float)
    if len(ref) == 0 or len(act) == 0:
        return 0.0
    cortes = np.unique(np.quantile(ref, np.linspace(0, 1, tramos + 1)[1:-1]))
    p_ref = np.bincount(np.searchsorted(cortes, ref, side="right"), minlength=len(cortes) + 1) / len(ref)
    p_act = np.bincount(np.searchsorted(cortes, act, side="right"), minlength=len(cortes) + 1) / len(act)
    p_ref, p_act = np.clip(p_ref, 1e-4, None), np.clip(p_act, 1e-4, None)
    return round(float(np.sum((p_act - p_ref) * np.log(p_act / p_ref))), 4)


def _psi_por_variable(ref: pd.DataFrame, act: pd.DataFrame, variables: list[str]) -> dict[str, float]:
    return {v: psi(ref[v], act[v]) for v in variables}


def _json(nombre: str) -> dict:
    return json.loads((DOCS / nombre).read_text(encoding="utf-8"))


def _desplazar(df: pd.DataFrame, variable: str) -> pd.DataFrame:
    df = df.copy()
    df[variable] = pd.to_numeric(df[variable], errors="coerce") * 1.8 + df[variable].std()
    return df


# ------------------------------------------------------------------ un bloque por modelo
@lru_cache(maxsize=1)
def _datos_perfil():
    df = pd.read_csv(DATOS / "dataset_sintetico.csv")
    corte = int(len(df) * 0.7)
    return df.iloc[:corte], df.iloc[corte:]


def _perfil(simular: bool) -> dict:
    from sklearn.metrics import f1_score
    from ia import predictor
    from ia.comun import preparar_x
    ref, act = _datos_perfil()
    variables = ["edad", "ingreso_rango", "pct_invertible", "horizonte_anios", "ahorro_mensual_rango",
                 "dependientes", "conocimiento"]
    if simular:
        act = _desplazar(act, "horizonte_anios")
    base = _json("metricas.json")["comparacion"]["regresion_logistica"]["f1_macro_validacion_cruzada"]
    paquete, valor = predictor.cargar(), None
    if paquete is not None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pred = paquete["modelo"].predict(preparar_x(act))
        valor = round(float(f1_score(act["perfil"], pred, average="macro")), 4)
    return {"modelo": "perfil", "psis": _psi_por_variable(ref, act, variables), "metrica": "f1_macro",
            "valor": valor, "base": base, "ventana_actual": f"{len(act)} cuestionarios más recientes"}


@lru_cache(maxsize=1)
def _datos_abandono():
    df = pd.read_csv(DATOS / "dataset_comportamiento.csv")
    df = df[df["abandona_60d"].notna()]          # los últimos meses aún no tienen la etiqueta (60 días)
    ultimo = df["mes"].max()
    # Datos de comportamiento: referencia = mes anterior (ventana móvil). Las variables acumuladas
    # (lecciones vistas, antigüedad) crecen con el tiempo y darían "drift" falso contra todo el histórico.
    return df[df["mes"] == ultimo - 1], df[df["mes"] == ultimo]


def _abandono(simular: bool) -> dict:
    from sklearn.metrics import roc_auc_score
    from ia import predictor_abandono
    from ia.entrenar_abandono import preparar_x_abandono
    ref, act = _datos_abandono()
    # meses_activo se excluye: sube 1 cada mes por construcción (la cohorte envejece).
    variables = ["aportes_90d", "dias_desde_ultimo_aporte", "pct_pagos_rechazados",
                 "sesiones_por_mes", "lecciones_vistas", "monto_promedio"]
    if simular:
        act = _desplazar(act, "dias_desde_ultimo_aporte")
    m = _json("metricas_abandono.json")
    base = m["comparacion"][m["modelo_elegido"]]["auc_validacion_mes7"]
    paquete, valor = predictor_abandono.cargar(), None
    if paquete is not None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            proba = paquete["modelo"].predict_proba(preparar_x_abandono(act))[:, 1]
        valor = round(float(roc_auc_score(act["abandona_60d"], proba)), 4)
    return {"modelo": "abandono", "psis": _psi_por_variable(ref, act, variables), "metrica": "auc_roc",
            "valor": valor, "base": base, "ventana_actual": f"mes {int(act['mes'].iloc[0])} ({len(act)} usuarios)"}


def _flujos(simular: bool) -> dict:
    df = pd.read_csv(DATOS / "dataset_flujos_diarios.csv")
    total = df.groupby("dia_idx")[["aportes_brutos_usd", "rescates_usd"]].sum().reset_index()
    m = _json("metricas_flujos.json")
    prueba = int(m["dias_prueba"])
    ref, act = total.iloc[:-prueba].copy(), total.iloc[-prueba:].copy()
    if simular:
        act = _desplazar(act, "aportes_brutos_usd")
    # Los montos de una serie con tendencia se comparan en variación diaria (estacionaria).
    variables = ["var_aportes", "var_rescates"]
    for d in (ref, act):
        d["var_aportes"] = d["aportes_brutos_usd"].pct_change()
        d["var_rescates"] = d["rescates_usd"].pct_change()
    valor = m["comparacion_total"][m["modelo_elegido"]]["mape_pct"]
    return {"modelo": "flujos", "psis": _psi_por_variable(ref.iloc[1:], act.iloc[1:], variables),
            "metrica": "mape_pct", "valor": valor, "base": valor,
            "ventana_actual": f"últimos {prueba} días (MAPE del período de prueba)"}


@lru_cache(maxsize=1)
def _datos_aml():
    df = pd.read_csv(DATOS / "dataset_aml.csv", parse_dates=["momento"])
    df = df[df["tipologia"].isna() | (df["tipologia"] == "NORMAL")] if "tipologia" in df else df
    dia = (df["momento"] - df["momento"].min()).dt.days
    df = df.assign(es_rescate=(df["tipo"] == "RESCATE").astype(int), hora=df["momento"].dt.hour,
                   ahorro_rango=df["ahorro_rango"].fillna(0))
    return df[dia < 80], df[dia >= 80]


def _aml(simular: bool) -> dict:
    ref, act = _datos_aml()
    if simular:
        act = _desplazar(act, "monto_usd")
    m = _json("metricas_aml.json")
    return {"modelo": "aml", "psis": _psi_por_variable(ref, act, ["monto_usd", "edad", "ahorro_rango", "hora",
                                                                  "es_rescate"]),
            "metrica": "recall", "valor": m["combinado"]["recall"], "base": m["combinado"]["recall"],
            "ventana_actual": "días 80-120 (recall del período de prueba temporal)"}


_BLOQUES = {"perfil": _perfil, "abandono": _abandono, "flujos": _flujos, "aml": _aml}


def _estado(r: dict) -> str:
    if r["psi_max"] is not None and r["psi_max"] > PSI_ALERTA:
        return "ALERTA_DRIFT"
    if r["valor"] is None:
        return "SIN_MODELO"
    caida = (r["base"] - r["valor"]) if MAYOR_ES_MEJOR[r["metrica"]] else (r["valor"] - r["base"])
    return "REVISION_DESEMPENO" if caida > TOLERANCIA[r["metrica"]] else "OK"


def monitorear(simular_drift: str | None = None, fecha: date | None = None) -> dict:
    """Devuelve el estado de los 4 modelos (formato del contrato S4 §8.2)."""
    if simular_drift is not None and simular_drift not in MODELOS:
        raise ValueError(f"simular_drift debe ser uno de {MODELOS}")
    modelos = []
    for nombre in MODELOS:
        try:
            r = _BLOQUES[nombre](simular_drift == nombre)
        except Exception as e:                                  # un modelo roto no tumba el monitoreo
            log.warning("Monitoreo de %s falló: %s", nombre, e)
            modelos.append({"modelo": nombre, "psi_max": None, "variable_psi_max": None, "metrica": None,
                            "valor": None, "base": None, "estado": "ERROR", "detalle": str(e)})
            continue
        psis = r.pop("psis")
        variable = max(psis, key=psis.get) if psis else None
        r.update(psi_max=psis.get(variable) if variable else None, variable_psi_max=variable,
                 psi_por_variable=psis)
        r["estado"] = _estado(r)
        modelos.append(r)
    return {"fecha": (fecha or date.today()).isoformat(), "modelos": modelos,
            "umbrales": {"psi_alerta": PSI_ALERTA, "caida_metrica_revision": TOLERANCIA["recall"],
                         "tolerancia_por_metrica": TOLERANCIA},
            "simulado": simular_drift,
            "nota": "Ventanas actuales = tramo más reciente de los datasets sintéticos. "
                    "Una alerta abre revisión humana; no se reentrena en automático."}


if __name__ == "__main__":
    print(json.dumps(monitorear(), indent=2, ensure_ascii=False))
