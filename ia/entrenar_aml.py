"""Entrena y mide el modelo AML (Isolation Forest) · Sesión 4 (Track 1 · Jesús).

    python ia/generar_dataset_aml.py   # si no existe data/dataset_aml.csv
    python ia/entrenar_aml.py
        -> ia/modelo_aml.joblib
        -> docs/ia/metricas_aml.json
        -> docs/ia/aml_deteccion_por_tipologia.png

Método:
  * Split TEMPORAL: entrena con las operaciones de los días 1-80 y mide con los días 81-120.
  * El Isolation Forest es NO supervisado: no ve las etiquetas (como en producción, donde casi no hay
    casos confirmados). Las etiquetas de tipología solo se usan para medir.
  * Se comparan 3 motores con el mismo umbral de alerta (0,5): solo reglas, solo modelo y combinado
    (max de ambos, que es lo que usa la API).
  * Métricas a nivel de CASO, que es como trabaja el oficial de cumplimiento:
      - recall: episodios inyectados (en el periodo de prueba) con al menos una operación alertada;
      - tasa de falsos positivos: usuarios sin tipología inyectada que reciben alguna alerta en 40 días;
      - precisión: usuarios alertados que sí tenían un episodio;
      - AUC: puntaje máximo del episodio vs puntaje máximo del usuario normal;
      - operaciones marcadas por cada 1.000;
      - sesgo: tasa de falsos positivos por rango de edad y de ahorro.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score

import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app.core import aml  # noqa: E402
from ia import predictor_aml as P  # noqa: E402
from ia.generar_dataset_aml import INICIO, RUTA_AML, generar  # noqa: E402

RUTA_METRICAS = RAIZ / "docs" / "ia" / "metricas_aml.json"
RUTA_GRAFICO = RAIZ / "docs" / "ia" / "aml_deteccion_por_tipologia.png"
DIA_CORTE = 80
CUANTIL_ALERTA = 0.995
VERSION = "aml-if-2026.12-s4"


def _cargar() -> pd.DataFrame:
    if not RUTA_AML.exists():
        RUTA_AML.parent.mkdir(parents=True, exist_ok=True)
        generar().to_csv(RUTA_AML, index=False)
    df = pd.read_csv(RUTA_AML, keep_default_na=False)
    df["momento"] = pd.to_datetime(df["momento"])
    return df


def _variables(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula las variables de cada operación con SOLO su historial previo (sin fuga del futuro)."""
    filas = []
    for _, g in df.groupby("usuario_id", sort=False):
        ahorro = g["ahorro_rango"].iloc[0]
        ahorro = int(ahorro) if str(ahorro).strip() else None
        previas: list[dict] = []
        for r in g.itertuples(index=False):
            op = {"tipo": r.tipo, "monto_usd": float(r.monto_usd), "momento": r.momento.to_pydatetime(),
                  "token_hash": r.token_hash or None}
            v = P.caracteristicas(op, previas, ahorro)
            reglas = aml.evaluar_reglas(v, es_pep=False, primera_operacion=not previas)
            filas.append({"operacion_id": r.operacion_id,
                          **{k: x for k, x in v.items() if k != "monto_usd"}, "score_reglas": aml.score_reglas(reglas),
                          "tipologias_reglas": ",".join(t["codigo"] for t in reglas)})
            previas.append(op)
    return df.merge(pd.DataFrame(filas), on="operacion_id")


def _metricas(prueba: pd.DataFrame, columna: str, normales: set[str]) -> dict:
    alerta = prueba[columna] >= aml.UMBRAL_ALERTA
    epis = prueba[prueba.episodio_id != ""].groupby("episodio_id").agg(
        tipologia=("tipologia", "first"), score=(columna, "max"))
    detectados = epis.score >= aml.UMBRAL_ALERTA
    norm = prueba[prueba.usuario_id.isin(normales)].groupby("usuario_id")[columna].max()
    fp = norm >= aml.UMBRAL_ALERTA
    usuarios_alertados = set(prueba.loc[alerta, "usuario_id"])
    verdaderos = usuarios_alertados - normales
    y = np.r_[np.ones(len(epis)), np.zeros(len(norm))]
    s = np.r_[epis.score.values, norm.values]
    return {
        "recall": round(float(detectados.mean()), 4),
        "recall_por_tipologia": {t: round(float(v), 4) for t, v in
                                 epis.assign(d=detectados).groupby("tipologia").d.mean().items()},
        "tasa_falsos_positivos": round(float(fp.mean()), 4),
        "precision": round(len(verdaderos) / len(usuarios_alertados), 4) if usuarios_alertados else 0.0,
        "auc": round(float(roc_auc_score(y, s)), 4),
        "operaciones_marcadas_por_1000": round(1000 * float(alerta.mean()), 2),
        "episodios_prueba": int(len(epis)),
        "usuarios_normales_prueba": int(len(norm)),
    }


def _sesgo(prueba: pd.DataFrame, normales: set[str]) -> dict:
    n = prueba[prueba.usuario_id.isin(normales)].groupby("usuario_id").agg(
        edad=("edad", "first"), ahorro=("ahorro_rango", "first"), score=("score_combinado", "max"))
    n["fp"] = n.score >= aml.UMBRAL_ALERTA
    n["rango_edad"] = pd.cut(n.edad, [17, 25, 35, 50, 120], labels=["18-25", "26-35", "36-50", "51+"])
    n["ahorro"] = n.ahorro.replace("", "no_declarado").astype(str)
    return {
        "fpr_por_rango_edad": {str(k): round(float(v), 4) for k, v in
                               n.groupby("rango_edad", observed=True).fp.mean().items()},
        "fpr_por_rango_ahorro": {str(k): round(float(v), 4) for k, v in n.groupby("ahorro").fp.mean().items()},
    }


def _grafico(metricas: dict):
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    tipos = list(metricas["combinado"]["recall_por_tipologia"])
    x = np.arange(len(tipos))
    fig, ax = plt.subplots(figsize=(9, 4.2))
    colores = {"reglas": "#9aa5b1", "modelo": "#5b8def", "combinado": "#1f3a93"}
    for i, motor in enumerate(["reglas", "modelo", "combinado"]):
        vals = [metricas[motor]["recall_por_tipologia"].get(t, 0) for t in tipos]
        ax.bar(x + (i - 1) * 0.27, vals, 0.27, label=motor.capitalize(), color=colores[motor])
    ax.axhline(0.80, color="#c0392b", lw=1, ls="--", label="Meta recall 0,80")
    ax.set_xticks(x, [t.replace("_", " ").title() for t in tipos], fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Episodios detectados")
    ax.set_title("Monitoreo AML · detección por tipología (datos sintéticos, días 81-120)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=8, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(RUTA_GRAFICO, dpi=150)
    plt.close(fig)


def main():
    df = _variables(_cargar())
    corte = INICIO + timedelta(days=DIA_CORTE)
    entreno, prueba = df[df.momento < corte], df[df.momento >= corte].copy()

    modelo = IsolationForest(n_estimators=300, max_samples=512, contamination="auto", random_state=42)
    modelo.fit(entreno[P.VARIABLES])
    cal = P.calibrar(-modelo.score_samples(entreno[P.VARIABLES]), CUANTIL_ALERTA)
    crudos = -modelo.score_samples(prueba[P.VARIABLES])
    prueba["score_modelo"] = [P.a_escala(float(c), cal) for c in crudos]
    prueba["score_combinado"] = prueba[["score_reglas", "score_modelo"]].max(axis=1)

    sospechosos = set(df.loc[df.episodio_id != "", "usuario_id"])
    normales = set(prueba.usuario_id) - sospechosos
    metricas = {
        "version": VERSION,
        "fecha_entrenamiento": datetime.now().date().isoformat(),
        "datos": "100% sintéticos (ia/generar_dataset_aml.py, semilla 42)",
        "operaciones": {"total": int(len(df)), "entrenamiento_dias_1_80": int(len(entreno)),
                        "prueba_dias_81_120": int(len(prueba))},
        "umbral_alerta": aml.UMBRAL_ALERTA, "cuantil_calibracion": CUANTIL_ALERTA,
        "metas": {"recall_min": 0.80, "tasa_falsos_positivos_max": 0.05},
        "reglas": _metricas(prueba, "score_reglas", normales),
        "modelo": _metricas(prueba, "score_modelo", normales),
        "combinado": _metricas(prueba, "score_combinado", normales),
        "sesgo_combinado": _sesgo(prueba, normales),
        "variables": P.VARIABLES,
    }
    c = metricas["combinado"]
    metricas["cumple_metas"] = c["recall"] >= 0.80 and c["tasa_falsos_positivos"] <= 0.05

    joblib.dump({"modelo": modelo, "calibracion": cal, "variables": P.VARIABLES, "version": VERSION},
                P.RUTA_MODELO)
    RUTA_METRICAS.write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")
    _grafico(metricas)
    for motor in ("reglas", "modelo", "combinado"):
        m = metricas[motor]
        print(f"{motor:10s} recall={m['recall']:.3f}  FPR={m['tasa_falsos_positivos']:.3f}  "
              f"precision={m['precision']:.3f}  AUC={m['auc']:.3f}  marcadas/1000={m['operaciones_marcadas_por_1000']}")
        print(f"{'':10s} por tipología: {m['recall_por_tipologia']}")
    print("Sesgo (FPR combinado):", metricas["sesgo_combinado"])
    print("Cumple metas:", metricas["cumple_metas"])


if __name__ == "__main__":
    main()
