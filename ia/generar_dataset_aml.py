"""Genera el dataset SINTÉTICO de transacciones para el monitoreo AML · Sesión 4 (Track 1 · Jesús).

    python ia/generar_dataset_aml.py      ->  data/dataset_aml.csv

Cómo se construye:
  1. 4.000 usuarios sintéticos (aml_00001…) durante 120 días (1-ago-2026 → 28-nov-2026), con rango de
     edad, rango de ahorro declarado (o "prefiero no decirlo") y 1-2 medios de pago.
  2. Comportamiento NORMAL: 1-3 aportes al mes acordes con el ahorro declarado, algún aporte doble en
     el mismo día, aportes "extraordinarios" (aguinaldo/bono) y rescates parciales tras semanas.
     Estos casos legítimos y atípicos son la fuente honesta de falsos positivos.
  3. Se INYECTAN episodios de tipologías en ~5% de los usuarios (cada uno con actividad normal de fondo):
       FRACCIONAMIENTO  3-6 aportes en < 20 h, cada uno entre 88% y 99,9% del umbral de $100
       VELOCIDAD        7-12 operaciones pequeñas en < 24 h
       PASS_THROUGH     aporte de $150-$900 y rescate del 75-100% en 6-90 h
       MULTIPLES_MEDIOS 3-5 aportes con medios de pago distintos en 3-25 días
       INCOHERENTE      aportes de 4-10 veces el tope del ahorro declarado en < 30 días
     Las variantes "débiles" (3 aportes fraccionados, 7 operaciones, rescate del 75%, 4 veces el
     ahorro) quedan por debajo de las reglas a propósito: miden si el modelo aporta algo más.
  4. Cada operación queda etiquetada con su tipología (NORMAL o la inyectada) y su episodio.

No contiene personas, cédulas ni tarjetas reales; el token del medio de pago es una huella sintética.
Semilla fija (42): 100% reproducible.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RUTA_AML = RAIZ / "data" / "dataset_aml.csv"

SEMILLA = 42
N_USUARIOS_DEFECTO = 4000
INICIO = datetime(2026, 8, 1)
N_DIAS = 120
UMBRAL = 100.0
TOPE = {1: 20.0, 2: 50.0, 3: 100.0, 4: 250.0, None: 100.0}
TIPOLOGIAS = ["FRACCIONAMIENTO", "VELOCIDAD", "PASS_THROUGH", "MULTIPLES_MEDIOS", "INCOHERENTE_PERFIL"]
PCT_SOSPECHOSOS = 0.05


def _momento(rng, dia: float) -> datetime:
    """Hora del día con más actividad entre 8:00 y 22:00."""
    hora = float(np.clip(rng.normal(15, 3.5), 0, 23.9))
    return INICIO + timedelta(days=int(dia), hours=hora)


def _redondear(m: float) -> float:
    return round(float(np.clip(m, 5.0, 1000.0)), 2)


def _normales(rng, u: dict) -> list[dict]:
    ops = []
    tope = TOPE[u["ahorro_rango"]]
    lam = {1: 1.4, 2: 1.8, 3: 2.2, 4: 2.6, None: 1.6}[u["ahorro_rango"]]
    saldo = 0.0
    for mes in range(4):
        for _ in range(rng.poisson(lam)):
            dia = mes * 30 + rng.uniform(0, 30)
            monto = _redondear(tope / lam * rng.lognormal(0, 0.45))
            ops.append({"tipo": "APORTE", "monto_usd": monto, "momento": _momento(rng, dia),
                        "token": rng.choice(u["tokens"])})
            saldo += monto
            if rng.random() < 0.06:          # a veces aporta dos veces el mismo día
                ops.append({"tipo": "APORTE", "monto_usd": _redondear(monto * rng.uniform(0.5, 1.2)),
                            "momento": ops[-1]["momento"] + timedelta(hours=rng.uniform(0.2, 6)),
                            "token": rng.choice(u["tokens"])})
    if rng.random() < 0.05:                  # aguinaldo o bono: aporte extraordinario legítimo
        ops.append({"tipo": "APORTE", "monto_usd": _redondear(tope * rng.uniform(2.5, 6)),
                    "momento": _momento(rng, rng.uniform(0, N_DIAS)), "token": u["tokens"][0]})
    ops.sort(key=lambda o: o["momento"])
    if ops and rng.random() < 0.10:          # rescate parcial legítimo semanas después
        ultimo = ops[-1]["momento"]
        momento = ultimo + timedelta(days=rng.uniform(7, 40))
        if momento < INICIO + timedelta(days=N_DIAS):
            total = sum(o["monto_usd"] for o in ops)
            ops.append({"tipo": "RESCATE", "monto_usd": _redondear(total * rng.uniform(0.2, 1.0)),
                        "momento": momento, "token": None})
    for o in ops:
        o["tipologia"], o["episodio_id"] = "NORMAL", ""
    return ops


def _episodio(rng, u: dict, tipologia: str, episodio_id: str) -> list[dict]:
    inicio = rng.uniform(5, N_DIAS - 30)
    t0 = _momento(rng, inicio)
    ops = []
    if tipologia == "FRACCIONAMIENTO":
        n = int(rng.integers(3, 7))
        horas = np.sort(rng.uniform(0, 20, n))
        for h in horas:
            ops.append({"tipo": "APORTE", "monto_usd": round(UMBRAL * rng.uniform(0.88, 0.999), 2),
                        "momento": t0 + timedelta(hours=float(h)), "token": rng.choice(u["tokens"])})
    elif tipologia == "VELOCIDAD":
        n = int(rng.integers(7, 13))
        horas = np.sort(rng.uniform(0, 22, n))
        for h in horas:
            ops.append({"tipo": "APORTE", "monto_usd": _redondear(rng.uniform(5, 40)),
                        "momento": t0 + timedelta(hours=float(h)), "token": rng.choice(u["tokens"])})
    elif tipologia == "PASS_THROUGH":
        monto = _redondear(rng.uniform(150, 900))
        ops.append({"tipo": "APORTE", "monto_usd": monto, "momento": t0, "token": u["tokens"][0]})
        ops.append({"tipo": "RESCATE", "monto_usd": round(monto * rng.uniform(0.75, 1.0), 2),
                    "momento": t0 + timedelta(hours=rng.uniform(6, 90)), "token": None})
    elif tipologia == "MULTIPLES_MEDIOS":
        n = int(rng.integers(3, 6))
        dias = np.sort(rng.uniform(0, rng.uniform(3, 25), n))
        for i, d in enumerate(dias):
            ops.append({"tipo": "APORTE", "monto_usd": _redondear(rng.uniform(20, 120)),
                        "momento": t0 + timedelta(days=float(d)), "token": f"{u['usuario_id']}_ext{i}"})
    elif tipologia == "INCOHERENTE_PERFIL":
        tope = TOPE[u["ahorro_rango"]]
        total = tope * rng.uniform(4, 10)
        n = int(rng.integers(2, 5))
        dias = np.sort(rng.uniform(0, 28, n))
        for d in dias:
            ops.append({"tipo": "APORTE", "monto_usd": _redondear(total / n * rng.uniform(0.8, 1.2)),
                        "momento": t0 + timedelta(days=float(d)), "token": rng.choice(u["tokens"])})
    for o in ops:
        o["tipologia"], o["episodio_id"] = tipologia, episodio_id
    return ops


def generar(n_usuarios: int = N_USUARIOS_DEFECTO, semilla: int = SEMILLA) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    filas = []
    for i in range(1, n_usuarios + 1):
        uid = f"aml_{i:05d}"
        edad = int(np.clip(rng.normal(31, 9), 18, 70))
        ahorro = rng.choice([1, 2, 3, 4, None], p=[0.32, 0.30, 0.18, 0.08, 0.12])
        n_tokens = 1 if rng.random() < 0.8 else 2
        u = {"usuario_id": uid, "edad": edad, "ahorro_rango": ahorro,
             "tokens": [f"{uid}_t{k}" for k in range(n_tokens)]}
        ops = _normales(rng, u)
        if rng.random() < PCT_SOSPECHOSOS:
            tipologia = TIPOLOGIAS[int(rng.integers(0, len(TIPOLOGIAS)))]
            ops += _episodio(rng, u, tipologia, f"epi_{i:05d}")
        for o in ops:
            if o["momento"] >= INICIO + timedelta(days=N_DIAS):
                continue
            filas.append({"usuario_id": uid, "edad": edad,
                          "ahorro_rango": "" if ahorro is None else int(ahorro),
                          "tipo": o["tipo"], "monto_usd": o["monto_usd"],
                          "momento": o["momento"].isoformat(timespec="seconds"),
                          "token_hash": o["token"] or "", "tipologia": o["tipologia"],
                          "episodio_id": o["episodio_id"]})
    df = pd.DataFrame(filas).sort_values(["usuario_id", "momento"]).reset_index(drop=True)
    df.insert(0, "operacion_id", [f"op_{k:06d}" for k in range(1, len(df) + 1)])
    return df


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--usuarios", type=int, default=N_USUARIOS_DEFECTO)
    args = p.parse_args()
    df = generar(args.usuarios)
    RUTA_AML.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RUTA_AML, index=False)
    epis = df[df.episodio_id != ""].groupby("tipologia").episodio_id.nunique()
    print(f"{len(df)} operaciones de {df.usuario_id.nunique()} usuarios -> {RUTA_AML.relative_to(RAIZ)}")
    print("Episodios inyectados por tipología:\n" + epis.to_string())


if __name__ == "__main__":
    main()
