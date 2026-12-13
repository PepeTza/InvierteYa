"""Monitoreo AML con IA · Sesión 4 (Track 1 · Jesús) · contrato S4 §6.

Motor híbrido que se evalúa después de cada operación (aporte asignado, rescate o re-cribado):
  reglas de tipologías (explicables)  +  Isolation Forest (ia/predictor_aml.py)
  score_final = max(score_reglas, score_modelo)  ->  BAJO (< 0,5) · MEDIO (< 0,8) · ALTO

NUNCA bloquea, revierte ni reporta en automático: solo crea una alerta para el OFICIAL DE
CUMPLIMIENTO, que decide (DESCARTAR o ESCALAR, con motivo). Escalar genera el BORRADOR del reporte
de actividad sospechosa para el banco fiduciario (sujeto obligado), que lo evalúa y lo remite a la
UNIF. Las alertas y reportes identifican al usuario con su seudónimo (capa Plata).
"""
from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta
from pathlib import Path

from app.core.seguridad_datos import hash_documento
from ia import predictor_aml as modelo

UMBRAL_ALERTA = 0.5
UMBRAL_ALTO = 0.8
RUTA_METRICAS = Path(__file__).resolve().parents[2] / "docs" / "ia" / "metricas_aml.json"

# Reglas de tipologías (umbrales configurables · contrato S4 §6.2)
MIN_APORTES_FRACCIONADOS_24H = 4
MIN_OPERACIONES_24H = 8
MIN_RESCATE_VS_APORTES_72H = 0.80
MIN_MEDIOS_30D = 3
MAX_APORTES_VS_AHORRO = 5.0
# Mitigación de sesgo (v2): sin un piso en dólares la regla marcaba 6 veces más a quien ahorra poco
# (rango 1) que a quien ahorra mucho (rango 4). Ver docs/ia/GOBERNANZA_IA.md §3.
MIN_APORTES_INCOHERENTE_USD = 150.0

PESO_TIPOLOGIA = {"LISTA": 0.95, "FRACCIONAMIENTO": 0.90, "PASS_THROUGH": 0.85, "VELOCIDAD": 0.70,
                  "INCOHERENTE_PERFIL": 0.65, "MULTIPLES_MEDIOS": 0.60, "PEP": 0.55}
# Ventana de operaciones que se adjuntan a la alerta (y al reporte) según la tipología
VENTANA_HORAS = {"FRACCIONAMIENTO": 24, "VELOCIDAD": 24, "PASS_THROUGH": 72, "MULTIPLES_MEDIOS": 24 * 30,
                 "INCOHERENTE_PERFIL": 24 * 30}

DESCRIPCION = {
    "FRACCIONAMIENTO": "Varios aportes justo por debajo del umbral interno de reporte",
    "VELOCIDAD": "Frecuencia de operaciones anómala",
    "PASS_THROUGH": "Aporte y rescate rápido (el dinero entra y sale)",
    "MULTIPLES_MEDIOS": "Varios medios de pago distintos en poco tiempo",
    "INCOHERENTE_PERFIL": "Montos incoherentes con el ahorro mensual declarado",
    "PEP": "Primera operación de una persona expuesta políticamente",
    "LISTA": "Coincidencia nueva en listas de sanciones",
}


def hash_token(token: str | None) -> str | None:
    """El token del medio de pago no se guarda: solo su huella para contar medios distintos."""
    return hashlib.sha256(token.encode()).hexdigest()[:16] if token else None


def nivel(score: float) -> str:
    return "ALTO" if score >= UMBRAL_ALTO else "MEDIO" if score >= UMBRAL_ALERTA else "BAJO"


def evaluar_reglas(v: dict, es_pep: bool, primera_operacion: bool) -> list[dict]:
    """Tipologías detectadas por reglas, con la explicación en lenguaje simple."""
    t = []
    if v["cerca_umbral_24h"] >= MIN_APORTES_FRACCIONADOS_24H:
        t.append({"codigo": "FRACCIONAMIENTO",
                  "descripcion": f"{v['cerca_umbral_24h']} aportes en 24 h, cada uno entre 90% y 99,9% "
                                 f"del umbral de ${modelo.UMBRAL_REPORTE_USD:.0f}"})
    if v["ops_24h"] >= MIN_OPERACIONES_24H:
        t.append({"codigo": "VELOCIDAD", "descripcion": f"{v['ops_24h']} operaciones en 24 h"})
    if v["es_rescate"] and v["rescate_vs_aportes_72h"] >= MIN_RESCATE_VS_APORTES_72H:
        t.append({"codigo": "PASS_THROUGH",
                  "descripcion": f"Rescate del {v['rescate_vs_aportes_72h']:.0%} de lo aportado en las "
                                 "últimas 72 h"})
    if v["medios_30d"] >= MIN_MEDIOS_30D:
        t.append({"codigo": "MULTIPLES_MEDIOS", "descripcion": f"{v['medios_30d']} medios de pago distintos "
                                                               "en 30 días"})
    if v["aportes_30d_vs_ahorro"] > MAX_APORTES_VS_AHORRO and v["aportes_30d_usd"] >= MIN_APORTES_INCOHERENTE_USD:
        t.append({"codigo": "INCOHERENTE_PERFIL",
                  "descripcion": f"Aportes de 30 días {v['aportes_30d_vs_ahorro']:.1f} veces mayores que el "
                                 "ahorro mensual declarado"})
    if es_pep and primera_operacion:
        t.append({"codigo": "PEP", "descripcion": DESCRIPCION["PEP"]})
    return t


def score_reglas(tipologias: list[dict]) -> float:
    if not tipologias:
        return 0.0
    pesos = sorted((PESO_TIPOLOGIA[x["codigo"]] for x in tipologias), reverse=True)
    return round(min(0.99, pesos[0] + 0.05 * (len(pesos) - 1)), 4)


class MonitorAML:
    """Libro de operaciones por usuario, cola de alertas y borradores de reporte (en memoria)."""

    def __init__(self):
        self.operaciones: dict[str, list[dict]] = {}
        self.alertas: dict[str, dict] = {}
        self.reportes: dict[str, dict] = {}
        self.evaluadas = 0

    # ---------------------------------------------------------------- evaluación
    def evaluar(self, usuario: dict, op: dict) -> dict:
        """Evalúa una operación nueva sin guardarla. `usuario`: usuario_id, seudonimo, ahorro_rango, es_pep."""
        previas = self.operaciones.get(usuario["usuario_id"], [])
        v = modelo.caracteristicas(op, previas, usuario.get("ahorro_rango"))
        tipologias = evaluar_reglas(v, usuario.get("es_pep", False), primera_operacion=not previas)
        s_reglas = score_reglas(tipologias)
        s_modelo = modelo.puntaje(v)
        score = max(s_reglas, s_modelo or 0.0)
        explicacion = [x["descripcion"] for x in tipologias]
        if s_modelo is not None and s_modelo >= UMBRAL_ALERTA:
            explicacion.append(self._explicar_modelo(v, s_modelo))
        return {"score": round(score, 4), "nivel": nivel(score), "score_reglas": s_reglas,
                "score_modelo": s_modelo, "tipologias": tipologias, "explicacion": explicacion,
                "variables": v}

    @staticmethod
    def _explicar_modelo(v: dict, s: float) -> str:
        rasgos = []
        if v["monto_24h"] >= modelo.UMBRAL_REPORTE_USD:
            rasgos.append(f"${v['monto_24h']:.0f} movidos en 24 h")
        if v["aportes_30d_vs_ahorro"] > 2:
            rasgos.append(f"{v['aportes_30d_vs_ahorro']:.1f} veces el ahorro declarado")
        if v["horas_desde_anterior"] < 1:
            rasgos.append("operaciones con minutos de diferencia")
        detalle = "; ".join(rasgos) if rasgos else "combinación de monto y frecuencia poco común"
        return f"Patrón atípico según el modelo (puntaje {s:.2f}): {detalle}"

    def registrar_operacion(self, usuario: dict, op: dict) -> dict | None:
        """Evalúa y guarda la operación. Devuelve la alerta creada o actualizada, o None."""
        r = self.evaluar(usuario, op)
        historial = self.operaciones.setdefault(usuario["usuario_id"], [])
        historial.append(op)
        self.evaluadas += 1
        if r["score"] < UMBRAL_ALERTA:
            return None
        horas = max([VENTANA_HORAS.get(t["codigo"], 0) for t in r["tipologias"]] or [0])
        desde = op["momento"] - timedelta(hours=horas)
        relacionadas = sorted([o for o in historial if desde <= o["momento"] <= op["momento"]] if horas else [op],
                              key=lambda o: o["momento"])
        return self._alertar(usuario, r, relacionadas, op["momento"])

    def alertar_lista(self, usuario: dict, detalle: str, momento: datetime | None = None) -> dict:
        """Re-cribado con coincidencia nueva en listas: alerta ALTA (no congela fondos en automático)."""
        r = {"score": PESO_TIPOLOGIA["LISTA"], "nivel": nivel(PESO_TIPOLOGIA["LISTA"]),
             "score_reglas": PESO_TIPOLOGIA["LISTA"], "score_modelo": None,
             "tipologias": [{"codigo": "LISTA", "descripcion": detalle}], "explicacion": [detalle]}
        return self._alertar(usuario, r, [], momento or datetime.now())

    def _alertar(self, usuario: dict, r: dict, ops: list[dict], momento: datetime) -> dict:
        abierta = next((a for a in self.alertas.values()
                        if a["usuario_id"] == usuario["usuario_id"] and a["estado"] == "PENDIENTE"), None)
        if abierta:                               # una sola alerta abierta por usuario: se actualiza
            codigos = {t["codigo"] for t in abierta["tipologias"]}
            abierta["tipologias"] += [t for t in r["tipologias"] if t["codigo"] not in codigos]
            abierta["explicacion"] += [e for e in r["explicacion"] if e not in abierta["explicacion"]]
            abierta["operaciones"] += [o["id"] for o in ops if o["id"] not in abierta["operaciones"]]
            abierta["score"] = max(abierta["score"], r["score"])
            abierta["nivel"] = nivel(abierta["score"])
            abierta["actualizada_en"] = momento.astimezone().isoformat(timespec="seconds")
            return abierta
        alerta = {"alerta_id": "alr_" + secrets.token_hex(3), "usuario_id": usuario["usuario_id"],
                  "seudonimo": usuario["seudonimo"], "score": r["score"], "nivel": r["nivel"],
                  "score_reglas": r["score_reglas"], "score_modelo": r["score_modelo"],
                  "tipologias": list(r["tipologias"]), "explicacion": list(r["explicacion"]),
                  "operaciones": [o["id"] for o in ops], "estado": "PENDIENTE",
                  "creada_en": momento.astimezone().isoformat(timespec="seconds"), "actualizada_en": None,
                  "motor": ("reglas + isolation forest (entrenado con datos sintéticos)" if modelo.disponible()
                            else "reglas (modelo no entrenado: correr python ia/entrenar_aml.py)"),
                  "accion_permitida": "SOLO_ALERTAR", "decision": None}
        self.alertas[alerta["alerta_id"]] = alerta
        return alerta

    # ---------------------------------------------------------------- decisión humana
    def listar(self, estado: str | None = None) -> list[dict]:
        orden = {"ALTO": 0, "MEDIO": 1, "BAJO": 2}
        alertas = [a for a in self.alertas.values() if estado is None or a["estado"] == estado]
        return sorted(alertas, key=lambda a: (orden[a["nivel"]], -a["score"], a["creada_en"]))

    def decidir(self, alerta_id: str, decision: str, motivo: str, analista: str,
                momento: datetime | None = None) -> dict:
        from app.core.servicio import ErrorNegocio

        alerta = self.alertas.get(alerta_id)
        if alerta is None:
            raise ErrorNegocio("ALERTA_NO_EXISTE", "La alerta no existe.")
        if alerta["estado"] != "PENDIENTE":
            raise ErrorNegocio("ALERTA_YA_RESUELTA", f"La alerta ya fue {alerta['estado'].lower()}.")
        if decision not in ("DESCARTAR", "ESCALAR"):
            raise ErrorNegocio("DECISION_INVALIDA", "La decisión debe ser DESCARTAR o ESCALAR.")
        if len((motivo or "").strip()) < 10:
            raise ErrorNegocio("MOTIVO_REQUERIDO", "Explica el motivo de la decisión (mínimo 10 caracteres).")
        cuando = (momento or datetime.now()).astimezone().isoformat(timespec="seconds")
        alerta["estado"] = "DESCARTADA" if decision == "DESCARTAR" else "ESCALADA"
        alerta["decision"] = {"decision": decision, "motivo": motivo.strip()[:500], "analista": analista,
                              "decidido_en": cuando}
        reporte_id = self._crear_reporte(alerta)["reporte_id"] if decision == "ESCALAR" else None
        alerta["reporte_id"] = reporte_id
        return {**alerta, "reporte_id": reporte_id}

    def _crear_reporte(self, alerta: dict) -> dict:
        ops = {o["id"]: o for o in self.operaciones.get(alerta["usuario_id"], [])}
        detalle = [{"id": i, "tipo": ops[i]["tipo"], "fecha": ops[i]["momento"].isoformat(timespec="seconds"),
                    "monto": f"{ops[i]['monto_usd']:.2f}", "medio_pago": ops[i].get("medio_pago")}
                   for i in alerta["operaciones"] if i in ops]
        cuerpo = {
            "reporte_id": "ras_" + secrets.token_hex(3),
            "estado": "BORRADOR_PARA_SUJETO_OBLIGADO",
            "destinatario": "Banco fiduciario (sujeto obligado), que lo evalúa y lo remite a la UNIF",
            "alerta_id": alerta["alerta_id"], "seudonimo": alerta["seudonimo"],
            "hechos": alerta["explicacion"], "tipologias": [t["codigo"] for t in alerta["tipologias"]],
            "operaciones": detalle, "score": alerta["score"], "nivel": alerta["nivel"],
            "analista": alerta["decision"]["analista"], "motivo_analista": alerta["decision"]["motivo"],
            "decidido_en": alerta["decision"]["decidido_en"],
            "aviso": "Confidencial: no se informa al usuario (prohibición de revelación).",
        }
        cuerpo["hash_reporte"] = hash_documento(cuerpo)
        self.reportes[cuerpo["reporte_id"]] = cuerpo
        return cuerpo

    def reporte(self, reporte_id: str) -> dict:
        from app.core.servicio import ErrorNegocio

        if reporte_id not in self.reportes:
            raise ErrorNegocio("REPORTE_NO_EXISTE", "El reporte no existe.")
        return self.reportes[reporte_id]

    def metricas(self) -> dict:
        modelo_metricas = json.loads(RUTA_METRICAS.read_text(encoding="utf-8")) if RUTA_METRICAS.exists() else None
        por_estado: dict[str, int] = {}
        for a in self.alertas.values():
            por_estado[a["estado"]] = por_estado.get(a["estado"], 0) + 1
        return {"modelo": modelo_metricas, "modelo_disponible": modelo.disponible(),
                "operaciones_evaluadas": self.evaluadas, "alertas_por_estado": por_estado,
                "alertas_por_1000_operaciones": round(1000 * len(self.alertas) / self.evaluadas, 2)
                if self.evaluadas else 0.0,
                "umbrales": {"alerta": UMBRAL_ALERTA, "alto": UMBRAL_ALTO,
                             "umbral_reporte_interno_usd": modelo.UMBRAL_REPORTE_USD}}
