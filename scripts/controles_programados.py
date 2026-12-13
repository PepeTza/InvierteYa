"""Controles operativos PROGRAMADOS · Sesión 4 (retroalimentación S3-1).

"Las comprobaciones de seguridad se tienen que hacer regularmente, no cada vez que se cambie la app."
Este script lo ejecuta todos los días `.github/workflows/seguridad-programada.yml` (y se puede correr
a mano). Cada control se ejecuta de verdad y, si alguno falla, el script termina con código 1: el
workflow abre un issue automático.

    python scripts/controles_programados.py [--salida controles-report.json]

Controles:
  C1 Integridad de la bitácora de auditoría SHA-256. En producción verifica el archivo persistido
     (variable INVIERTEYA_BITACORA_RUTA); en el MVP genera una cadena con un flujo sintético y además
     comprueba que una alteración SÍ se detecta (prueba de efectividad del control).
  C2 Antigüedad de la llave maestra (KEK) del KMS: > 90 días -> falla (rotación pendiente).
  C3 Re-cribado contra listas ONU/OFAC/PEP: una coincidencia nueva debe pasar a revisión y abrir alerta.
  C4 Modelo AML: carga con la versión instalada de scikit-learn y sus métricas cumplen las metas.
  C5 Monitoreo de drift de los modelos (ia/monitoreo_modelos.py), si está disponible.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from app.core import aml  # noqa: E402
from app.core.auditoria import BitacoraAuditoria  # noqa: E402
from app.core.seguridad_datos import KMSSimulado  # noqa: E402
from app.core.servicio import InvierteYa  # noqa: E402
from ia import predictor_aml  # noqa: E402

DIAS_MAX_LLAVE = 90


def c1_integridad_bitacora() -> dict:
    ruta = os.getenv("INVIERTEYA_BITACORA_RUTA")
    if ruta and Path(ruta).exists():
        b = BitacoraAuditoria(ruta)
        ok = b.verificar_integridad()
        return {"ok": ok, "modo": "archivo persistido", "registros": len(b.listar()),
                "detalle": "Cadena íntegra" if ok else "CADENA ROTA: posible alteración de la bitácora"}
    b = BitacoraAuditoria()
    for i in range(25):
        b.registrar(usuario_id=f"usr_sint{i:02d}", ip="127.0.0.1", operacion="APORTE:OK",
                    origen="usuario_app", destino="pasarela_y_fideicomiso")
    integra = b.verificar_integridad()
    b._registros[10] = replace(b._registros[10], operacion="APORTE:ALTERADO")   # sabotaje controlado
    detecta = not b.verificar_integridad()
    return {"ok": integra and detecta, "modo": "cadena sintética (MVP sin persistencia)", "registros": 25,
            "detalle": f"Cadena íntegra: {integra} · alteración detectada: {detecta}"}


def c2_antiguedad_llaves(hoy: datetime) -> dict:
    estado = KMSSimulado().estado()
    activa = next(v for v in estado["versiones"] if v["version"] == estado["version_activa"])
    dias = (hoy - datetime.fromisoformat(activa["creada_en"])).days
    return {"ok": dias <= DIAS_MAX_LLAVE, "version_activa": activa["version"], "dias": dias,
            "detalle": f"KEK activa con {dias} días (máximo {DIAS_MAX_LLAVE})",
            "nota": "MVP: el KMS simulado crea la KEK al iniciar; en producción se lee del KMS real."}


def c3_rescreening(hoy: date) -> dict:
    s = InvierteYa()
    usuarios = []
    for i in range(20):
        u = s.registrar(f"Usuario sintético {i}", f"sint{i}@example.com")
        s.verificar_kyc(u.id, f"V-3{i:07d}", "1995-05-05", "sel_demo_ok", hoy=hoy)
        usuarios.append(u)
    sin_cambios = s.rescreening(hoy=hoy)
    s.listas.agregar("onu", "V-30000007", hoy)          # la lista ONU sintética se actualiza
    r = s.rescreening(hoy=hoy)
    alertas = s.alertas_aml("PENDIENTE")
    ok = (sin_cambios["nuevas_coincidencias"] == 0 and r["nuevas_coincidencias"] == 1
          and usuarios[7].kyc_estado == "REVISION_MANUAL" and len(alertas) == 1)
    return {"ok": ok, "usuarios_revisados": r["usuarios_revisados"], "version_listas": r["version_listas"],
            "detalle": f"Coincidencia nueva detectada: {r['nuevas_coincidencias']} · alertas abiertas: {len(alertas)}"}


def c4_modelo_aml() -> dict:
    disponible = predictor_aml.disponible()
    m = json.loads(aml.RUTA_METRICAS.read_text(encoding="utf-8")) if aml.RUTA_METRICAS.exists() else {}
    c = m.get("combinado", {})
    cumple = c.get("recall", 0) >= 0.80 and c.get("tasa_falsos_positivos", 1) <= 0.05
    return {"ok": disponible and cumple, "modelo_disponible": disponible, "version": predictor_aml.version(),
            "recall": c.get("recall"), "tasa_falsos_positivos": c.get("tasa_falsos_positivos"),
            "detalle": ("Modelo cargado y metas cumplidas" if disponible and cumple else
                        "El modelo no carga (¿otra versión de scikit-learn?) o no cumple metas")}


def c5_drift() -> dict:
    try:
        from ia.monitoreo_modelos import monitorear
    except ImportError:
        return {"ok": True, "omitido": True, "detalle": "ia/monitoreo_modelos.py aún no existe"}
    r = monitorear()
    alertas = [x["modelo"] for x in r["modelos"] if x["estado"] != "OK"]
    return {"ok": not alertas, "modelos": r["modelos"],
            "detalle": "Sin drift" if not alertas else f"Revisar: {', '.join(alertas)}"}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--salida", default="controles-report.json")
    args = p.parse_args()
    ahora = datetime.now(timezone.utc)
    controles = {
        "C1_integridad_bitacora": c1_integridad_bitacora(),
        "C2_antiguedad_llaves_kms": c2_antiguedad_llaves(ahora),
        "C3_rescreening_listas": c3_rescreening(ahora.date()),
        "C4_modelo_aml": c4_modelo_aml(),
        "C5_drift_modelos": c5_drift(),
    }
    reporte = {"ejecutado_en": ahora.isoformat(timespec="seconds"),
               "todos_ok": all(c["ok"] for c in controles.values()), "controles": controles}
    Path(args.salida).write_text(json.dumps(reporte, indent=2, ensure_ascii=False), encoding="utf-8")

    lineas = ["## Controles operativos programados", "", f"Ejecutado: {reporte['ejecutado_en']}", "",
              "| Control | Resultado | Detalle |", "|---|---|---|"]
    lineas += [f"| {k} | {'✅' if c['ok'] else '❌'} | {c['detalle']} |" for k, c in controles.items()]
    resumen = "\n".join(lineas)
    print(resumen)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(resumen + "\n")
    return 0 if reporte["todos_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
