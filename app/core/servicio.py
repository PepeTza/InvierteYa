"""Servicio central de InvierteYa (lógica de negocio, sin dependencias web) · Sesión 3 + S4.

Orquesta el flujo de los diagramas 1 a 4 con el catálogo de fideicomisos:
  registro -> KYC simulado (aporta la edad) -> cuestionario en 2 tandas / perfil
  catálogo etiquetado por idoneidad -> adhesión POR FIDEICOMISO (sello de tiempo + SHA-256)
  aporte repartido entre fideicomisos (suma 100%) con comisión transparente por medio de pago:
          autorización -> captura -> asignación de unidades por fideicomiso (+ tutor)
          o reverso si hay timeout o falla
  cierre del día: liquidación T+1 -> conciliación 3 niveles por fideicomiso -> órdenes por lote
  IA: riesgo de abandono (solo sugiere) y pronóstico de flujos para el fiduciario
  privacidad: consentimiento separado, habeas data (acceso y supresión), PII cifrada en reposo,
          informes agregados Oro con k >= 10.
  S4 (Track 1): KYC verificable contra SAIME, biometría y listas ONU/OFAC/PEP con decisión del banco
          fiduciario; monitoreo AML con IA que solo alerta al oficial de cumplimiento; habeas data
          completo (rectificación, exportación, retención, política versionada y registro de accesos).

Todo se guarda en memoria: es un prototipo. Solo datos sintéticos.
"""
from __future__ import annotations

import secrets
import time
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from app.core import aml as aml_mod
from app.core import catalogo as cat
from app.core import conciliacion, kyc as kyc_mod, perfil as perfil_mod, rescate as rescate_mod, tutor
from app.core.autenticacion import RegistroTokens
from app.core.fideicomiso import FideicomisoSimulado, a_dolares, calcular_unidades
from app.core.pasarela_simulada import ConfigPasarela, PasarelaSimulada
from app.core.seguridad_datos import (CifradorCampos, KMSSimulado, a_capa_plata, agregar_capa_oro,
                                      hash_documento)
from ia import predictor

ORDEN_RIESGO = ["CONSERVADOR", "MODERADO", "AGRESIVO"]

MONTO_MINIMO = 500        # $5,00 en centavos
MONTO_MAXIMO = 100_000    # $1.000 por aporte (límite supuesto, validar con cumplimiento)
EDAD_KYC_DEFECTO = 24     # contrato S3 §2.1

# Transparencia de comisiones (Res. SUDEBAN 063.15) · contrato S3 §3.2
COMISION_APORTE_PCT = Decimal("1.0")
RECARGO_MEDIO_PAGO_PCT = {"TARJETA": Decimal("2.0"), "PAGO_MOVIL": Decimal("0.0"),
                          "TRANSFERENCIA": Decimal("0.0")}
VERSION_CONTRATO_ADHESION = "ADH-FID-2026.11-S3"

MENSAJES_RECHAZO = {
    "51": "Tu banco no aprobó el pago, posiblemente por saldo insuficiente.",
}
MENSAJE_RECHAZO_GENERICO = ("Tu banco no aprobó el pago. Comunícate con tu banco "
                            "o intenta con otra tarjeta.")  # se usa también para 59 (fraude)

# Habeas data (S4 · contrato §7)
POLITICA_PRIVACIDAD = {
    "version": "2026.12-S4",
    "vigente_desde": "2026-12-14",
    "resumen": [
        "Usamos tus datos solo para prestarte el servicio de inversión, evaluar tu perfil y cumplir la "
        "normativa contra la legitimación de capitales.",
        "Tu identidad la verifica un proveedor KYC aliado y la aprueba el banco fiduciario.",
        "Tus datos sensibles se guardan cifrados (AES-256-GCM).",
        "Puedes consultar, rectificar, exportar y suprimir tus datos cuando quieras (Constitución, art. 28).",
        "Nunca vendemos datos individuales; los informes agregados solo con tu consentimiento y k >= 10.",
    ],
}
RETENCION = [
    {"categoria": "Identificación y KYC", "plazo": "10 años desde el fin de la relación",
     "base_legal": "Res. SUDEBAN 010.25, art. 65 (sujeto obligado)", "al_suprimir": "Se conserva cifrado durante el plazo legal"},
    {"categoria": "Respuestas del cuestionario", "plazo": "Mientras la cuenta esté activa",
     "base_legal": "Idoneidad (perfil)", "al_suprimir": "Se borra"},
    {"categoria": "Actividad en la app", "plazo": "12 meses",
     "base_legal": "Consentimiento (alertas)", "al_suprimir": "Se borra"},
    {"categoria": "Aportes, rescates y adhesiones", "plazo": "10 años desde cada operación",
     "base_legal": "Res. SUDEBAN 010.25, art. 65", "al_suprimir": "Se conserva con seudónimo"},
]
CAMPOS_RECTIFICABLES = ("nombre", "email")


def enmascarar_cedula(cedula: str | None) -> str | None:
    return f"{cedula[:2]}****{cedula[-4:]}" if cedula else None


def _enmascarar_email(email: str | None) -> str | None:
    if not email or "@" not in email:
        return email
    local, dominio = email.split("@", 1)
    return f"{local[:1]}***@{dominio}"


def _ahora_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


CONSENTIMIENTOS_DEFECTO = {
    # Separado de los términos y desactivado por defecto (opt-in): informes agregados Oro.
    "informes_agregados": False,
    # Avisos suaves de ahorro (modelo de abandono). Se puede retirar en cualquier momento.
    "alertas_ahorro": True,
}


class ErrorNegocio(Exception):
    def __init__(self, codigo: str, mensaje: str):
        super().__init__(mensaje)
        self.codigo, self.mensaje = codigo, mensaje


@dataclass
class Usuario:
    id: str
    nombre: str
    pii: dict = field(default_factory=dict, repr=False)   # email y edad KYC cifrados (AES-256-GCM)
    kyc_aprobado: bool = False
    kyc_estado: str = "PENDIENTE"                          # PENDIENTE | APROBADO | REVISION_MANUAL | RECHAZADO
    kyc_resultado: dict | None = None                     # sin PII: fuentes, nivel de riesgo y decisión
    es_pep: bool = False
    adhesion_firmada: bool = False                        # firmó al menos una adhesión
    adhesiones: dict[str, dict] = field(default_factory=dict)   # fideicomiso_id -> documento firmado
    adhesion_general: dict | None = None                  # S2: adhesión sin fideicomiso antes del perfil
    perfil: str | None = None
    conocimiento: int = 1
    lecciones_vistas: set[str] = field(default_factory=set)
    cuestionario_cifrado: dict | None = field(default=None, repr=False)
    registrado_en: datetime = field(default_factory=datetime.now)
    consentimientos: dict[str, bool] = field(default_factory=lambda: dict(CONSENTIMIENTOS_DEFECTO))
    historial_consentimientos: list[dict] = field(default_factory=list)
    consultas: int = 0                                    # sesiones/consultas (insumo del modelo de abandono)
    suprimido: bool = False
    politica_aceptada: dict = field(default_factory=dict)
    historial_rectificaciones: list[dict] = field(default_factory=list)
    accesos: list[dict] = field(default_factory=list)     # quién consultó los datos personales


def _centavos_pct(monto_centavos: int, pct: Decimal) -> int:
    return int((Decimal(monto_centavos) * pct / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


class InvierteYa:
    def __init__(self, config_pasarela: ConfigPasarela | None = None, kms: KMSSimulado | None = None):
        self.pasarela = PasarelaSimulada(config_pasarela)
        self.fideicomiso = FideicomisoSimulado()
        self.catalogo = cat.CatalogoCache()
        self.kms = kms or KMSSimulado()
        self.cifrador = CifradorCampos(self.kms)
        self.usuarios: dict[str, Usuario] = {}
        self.aportes: dict[str, dict] = {}
        self.idempotencia: dict[tuple[str, str], str] = {}   # (usuario, clave) -> aporte_id
        self.excepciones: list[dict] = []
        self.cierres: dict[str, dict] = {}                   # fecha -> resultado (el cierre corre una vez)
        self.revisiones_perfil: list[dict] = []              # probabilidad < 60% o desacuerdo del usuario
        self._pronostico: tuple[date, dict] | None = None
        self.listas = kyc_mod.ListasSimuladas()               # ONU / OFAC / PEP sintéticas
        self.aml = aml_mod.MonitorAML()
        self.tokens = RegistroTokens()                       # token por usuario (S4 · corrige BOLA)
        self.rescates: dict[str, dict] = {}
        self.idempotencia_rescates: dict[tuple[str, str], str] = {}

    # ------------------------------------------------------------------ usuarios y PII cifrada
    def registrar(self, nombre: str, email: str) -> Usuario:
        u = Usuario(id="usr_" + secrets.token_hex(4), nombre=nombre)
        u.pii = self.cifrador.cifrar({"email": email, "edad": None}, self._ctx_pii(u.id))
        u.politica_aceptada = {"version": POLITICA_PRIVACIDAD["version"], "aceptada_en": _ahora_iso()}
        self.usuarios[u.id] = u
        return u

    @staticmethod
    def _ctx_pii(usuario_id: str) -> str:
        return f"usuario:{usuario_id}:pii"

    @staticmethod
    def _ctx_cuestionario(usuario_id: str) -> str:
        return f"usuario:{usuario_id}:cuestionario"

    def _leer_pii(self, u: Usuario) -> dict:
        return self.cifrador.descifrar(u.pii, self._ctx_pii(u.id))

    def _guardar_pii(self, u: Usuario, datos: dict):
        u.pii = self.cifrador.cifrar(datos, self._ctx_pii(u.id))

    def _usuario(self, usuario_id: str) -> Usuario:
        if usuario_id not in self.usuarios:
            raise ErrorNegocio("USUARIO_NO_EXISTE", "El usuario no existe.")
        return self.usuarios[usuario_id]

    def _usuario_activo(self, usuario_id: str) -> Usuario:
        u = self._usuario(usuario_id)
        if u.suprimido:
            raise ErrorNegocio("USUARIO_SUPRIMIDO", "El usuario ejerció su derecho de supresión de datos.")
        return u

    def edad_kyc(self, usuario_id: str) -> int:
        edad = self._leer_pii(self._usuario(usuario_id)).get("edad")
        return edad if edad is not None else EDAD_KYC_DEFECTO

    def aprobar_kyc(self, usuario_id: str, edad: int | None = None) -> dict:
        """Compatibilidad S3 (`{"edad": 24}`): verifica una identidad sintética limpia con esa edad."""
        return self.verificar_kyc(usuario_id, edad=edad)

    def verificar_kyc(self, usuario_id: str, cedula: str | None = None, fecha_nacimiento: str | None = None,
                      selfie_token: str | None = None, edad: int | None = None,
                      hoy: date | None = None) -> dict:
        """KYC verificable (S4 · contrato §4): el proveedor KYC aliado (simulado) verifica contra SAIME,
        biometría y listas ONU/OFAC/PEP y recomienda; el banco fiduciario (sujeto obligado) decide.
        La cédula y la fecha de nacimiento se guardan cifradas (AES-256-GCM)."""
        u = self._usuario_activo(usuario_id)
        hoy = hoy or date.today()
        if cedula is None:
            edad = edad if edad is not None else (self._leer_pii(u).get("edad") or EDAD_KYC_DEFECTO)
            cedula, fecha_nacimiento = kyc_mod.identidad_demo(u.id, edad, hoy)
        try:
            r = kyc_mod.verificar(cedula, fecha_nacimiento, selfie_token, self.listas, hoy)
        except kyc_mod.IdentidadInvalida as e:
            raise ErrorNegocio("IDENTIDAD_NO_VERIFICADA", str(e)) from e
        datos = self._leer_pii(u)
        datos.update({"cedula": r["cedula"], "fecha_nacimiento": r["fecha_nacimiento"], "edad": r["edad"]})
        self._guardar_pii(u, datos)
        decision_por = ("OFICIAL_CUMPLIMIENTO_BANCO (pendiente)" if r["estado"] == "REVISION_MANUAL"
                        else "BANCO_FIDUCIARIO")
        u.es_pep = r["es_pep"]
        u.kyc_resultado = {"verificado_contra": r["verificado_contra"], "nivel_riesgo_lcft": r["nivel_riesgo_lcft"],
                           "motivos": r["motivos"], "decision_por": decision_por,
                           "proximo_cribado": r["proximo_cribado"], "version_listas": r["version_listas"],
                           "verificado_en": _ahora_iso(), "decisiones": []}
        self._fijar_estado_kyc(u, r["estado"])
        return self._kyc_out(u)

    def _fijar_estado_kyc(self, u: Usuario, estado: str):
        u.kyc_estado = estado
        u.kyc_aprobado = estado == "APROBADO"

    def _kyc_out(self, u: Usuario) -> dict:
        r = u.kyc_resultado or {}
        return {"usuario_id": u.id, "kyc": u.kyc_estado, "kyc_aprobado": u.kyc_aprobado,
                "edad_kyc": self._leer_pii(u).get("edad"), "nivel_riesgo_lcft": r.get("nivel_riesgo_lcft"),
                "verificado_contra": r.get("verificado_contra", []), "recomendado_por": kyc_mod.RECOMENDADO_POR,
                "decision_por": r.get("decision_por"), "motivos": r.get("motivos", []),
                "compartido_con_fiduciario": True, "proximo_cribado": r.get("proximo_cribado")}

    def decidir_kyc(self, usuario_id: str, decision: str, motivo: str, analista: str = "oficial_cumplimiento") -> dict:
        """Decisión HUMANA del oficial de cumplimiento del banco sobre un KYC en revisión (contrato §4.4)."""
        u = self._usuario_activo(usuario_id)
        if u.kyc_estado != "REVISION_MANUAL":
            raise ErrorNegocio("KYC_NO_EN_REVISION", f"El KYC está {u.kyc_estado}; solo se decide uno en revisión.")
        if decision not in ("APROBAR", "RECHAZAR"):
            raise ErrorNegocio("DECISION_INVALIDA", "La decisión debe ser APROBAR o RECHAZAR.")
        if len((motivo or "").strip()) < 10:
            raise ErrorNegocio("MOTIVO_REQUERIDO", "Explica el motivo de la decisión (mínimo 10 caracteres).")
        u.kyc_resultado["decision_por"] = "OFICIAL_CUMPLIMIENTO_BANCO"
        u.kyc_resultado["decisiones"].append({"decision": decision, "motivo": motivo.strip()[:500],
                                              "analista": analista, "fecha": _ahora_iso()})
        self._fijar_estado_kyc(u, "APROBADO" if decision == "APROBAR" else "RECHAZADO")
        return self._kyc_out(u)

    def rescreening(self, hoy: date | None = None, demo_usuario_id: str | None = None) -> dict:
        """Re-cribado periódico de los usuarios aprobados contra las listas vigentes (contrato §4.5).
        Una coincidencia nueva NO congela fondos en automático: abre una alerta y pasa a revisión."""
        hoy = hoy or date.today()
        if demo_usuario_id:                       # solo demo: la cédula aparece en la lista ONU sintética
            cedula = self._leer_pii(self._usuario_activo(demo_usuario_id)).get("cedula")
            if not cedula:
                raise ErrorNegocio("KYC_PENDIENTE", "El usuario aún no tiene identidad verificada.")
            self.listas.agregar("onu", cedula, hoy)
        revisados, coincidencias, a_revision = 0, 0, []
        for u in self.usuarios.values():
            if u.suprimido or u.kyc_estado != "APROBADO":
                continue
            cedula = self._leer_pii(u).get("cedula")
            if not cedula:
                continue
            revisados += 1
            r = kyc_mod.recribar(cedula, self.listas)
            u.kyc_resultado["proximo_cribado"] = (hoy + timedelta(days=kyc_mod.DIAS_ENTRE_CRIBADOS)).isoformat()
            if r["coincidencia_sanciones"]:
                coincidencias += 1
                a_revision.append(u.id)
                u.kyc_resultado.update({"verificado_contra": [v for v in u.kyc_resultado["verificado_contra"]
                                                              if v["fuente"] == kyc_mod.FUENTE_SAIME
                                                              or v["fuente"] == kyc_mod.FUENTE_BIOMETRIA]
                                        + r["verificado_contra"],
                                        "nivel_riesgo_lcft": "ALTO",
                                        "decision_por": "OFICIAL_CUMPLIMIENTO_BANCO (pendiente)",
                                        "motivos": ["Coincidencia nueva en listas de sanciones (re-cribado)."]})
                self._fijar_estado_kyc(u, "REVISION_MANUAL")
                self.aml.alertar_lista(self._contexto_aml(u),
                                       f"Coincidencia nueva en listas de sanciones (versión {self.listas.version})")
        return {"usuarios_revisados": revisados, "nuevas_coincidencias": coincidencias,
                "pasaron_a_revision": a_revision, "fecha": hoy.isoformat(), "version_listas": self.listas.version}

    def _exigir_kyc(self, u: Usuario):
        if u.kyc_estado == "REVISION_MANUAL":
            raise ErrorNegocio("KYC_EN_REVISION", "Tu verificación de identidad está en revisión por el banco.")
        if u.kyc_estado == "RECHAZADO":
            raise ErrorNegocio("KYC_RECHAZADO", "Tu verificación de identidad no fue aprobada por el banco.")
        if not u.kyc_aprobado:
            raise ErrorNegocio("KYC_PENDIENTE", "Debe completar la verificación de identidad.")

    # ------------------------------------------------------------------ catálogo
    def _fideicomiso(self, fideicomiso_id: str) -> dict:
        f = self.catalogo.fideicomiso(fideicomiso_id)
        if f is None:
            raise ErrorNegocio("FIDEICOMISO_NO_EXISTE", f"El fideicomiso '{fideicomiso_id}' no existe en el catálogo.")
        return f

    def _adheridos(self, u: Usuario) -> set[str]:
        ids = set(u.adhesiones)
        if u.adhesion_general and u.perfil:
            ids.add(cat.FIDEICOMISO_POR_DEFECTO[u.perfil])   # compatibilidad S2
        return ids

    def listar_fideicomisos(self, usuario_id: str | None = None, riesgo_max: int | None = None) -> dict:
        u = self._usuario(usuario_id) if usuario_id else None
        perfil = u.perfil if u else None
        return {
            "usuario_id": u.id if u else None,
            "perfil_usuario": perfil,
            "riesgo_maximo_perfil": cat.RIESGO_MAXIMO_PERFIL.get(perfil) if perfil else None,
            "nota_rendimiento": cat.NOTA_RENDIMIENTO,
            "actualizado_en": self.catalogo.actualizado_en if self.catalogo.obtener() else None,
            "fideicomisos": cat.listar_para_perfil(self.catalogo.obtener(), perfil, riesgo_max,
                                                   self._adheridos(u) if u else set()),
        }

    # ------------------------------------------------------------------ adhesión por fideicomiso
    def firmar_adhesion(self, usuario_id: str, acepta: bool, fideicomiso_id: str | None = None,
                        confirmacion_riesgo_extra: bool = False, momento: datetime | None = None) -> dict:
        u = self._usuario_activo(usuario_id)
        self._exigir_kyc(u)
        if not acepta:
            raise ErrorNegocio("ADHESION_RECHAZADA", "Sin aceptar el contrato de adhesión no se puede invertir.")
        if fideicomiso_id is None and u.perfil:
            fideicomiso_id = cat.FIDEICOMISO_POR_DEFECTO[u.perfil]

        f, etiqueta = None, None
        if fideicomiso_id is not None:
            f = self._fideicomiso(fideicomiso_id)
            if not u.perfil:
                raise ErrorNegocio("PERFIL_PENDIENTE",
                                   "Completa el cuestionario para evaluar si el fideicomiso es adecuado para ti.")
            etiqueta = cat.etiquetar(f["riesgo"], u.perfil)
            if etiqueta == "POR_ENCIMA_DEL_PERFIL" and not confirmacion_riesgo_extra:
                raise ErrorNegocio("CONFIRMACION_RIESGO_REQUERIDA",
                                   f"'{f['nombre']}' tiene más riesgo que tu perfil {u.perfil.capitalize()}. "
                                   "Puedes elegirlo, pero necesitamos tu confirmación expresa.")

        sello = (momento or datetime.now()).astimezone().isoformat(timespec="seconds")
        documento = {"contrato": "ADHESION_FIDEICOMISO", "version_contrato": VERSION_CONTRATO_ADHESION,
                     "usuario_id": u.id, "fideicomiso_id": fideicomiso_id, "perfil": u.perfil,
                     "etiqueta_idoneidad": etiqueta,
                     "confirmacion_riesgo_extra": bool(confirmacion_riesgo_extra),
                     "acepta": True, "sello_tiempo": sello}
        firmado = {**documento, "hash_adhesion": hash_documento(documento)}
        if fideicomiso_id is None:
            u.adhesion_general = firmado
        else:
            u.adhesiones[fideicomiso_id] = firmado
        u.adhesion_firmada = True

        leccion = self._leccion(u, "ANTES_PRIMER_APORTE") if u.perfil else None
        return {"usuario_id": u.id, "adhesion": "FIRMADA", "fideicomitente_y_beneficiario": True,
                "fideicomiso_id": fideicomiso_id, "nombre_fideicomiso": f["nombre"] if f else None,
                "etiqueta": etiqueta, "confirmacion_riesgo_extra": bool(confirmacion_riesgo_extra),
                "sello_tiempo": sello, "hash_adhesion": firmado["hash_adhesion"], "algoritmo_hash": "SHA-256",
                "version_contrato": VERSION_CONTRATO_ADHESION,
                "base_legal": "Decreto-Ley sobre Mensajes de Datos y Firmas Electrónicas",
                "leccion": leccion}

    # ------------------------------------------------------------------ perfil (2 tandas)
    def evaluar_perfil(self, usuario_id: str, c: perfil_mod.Cuestionario) -> dict:
        """Perfil con el modelo (ia/) + reglas de seguridad + supervisión humana.
        Si el modelo no está disponible, se usan las reglas de app/core/perfil.py."""
        u = self._usuario_activo(usuario_id)
        resultado = perfil_mod.evaluar(c)          # reglas: puntaje, explicación y respaldo
        resultado.update({"perfil_reglas": resultado["perfil"], "probabilidad": None,
                          "probabilidades": None, "revision_humana": False,
                          "motor": "reglas (modelo no disponible; correr python ia/entrenar.py)"})
        pred = predictor.predecir(c)
        if pred:
            perfil = pred["perfil"]
            avisos = list(pred["avisos"])
            if pred["revision_humana"]:
                # Probabilidad < 60%: un asesor revisa el caso. Mientras tanto se asigna el perfil
                # MÁS CONSERVADOR entre el modelo y las reglas (nunca se arriesga de más).
                perfil = min(perfil, resultado["perfil_reglas"], key=ORDEN_RIESGO.index)
                avisos.append("Tu perfil será revisado por un asesor. Mientras tanto te asignamos "
                              f"provisionalmente el perfil {perfil.capitalize()}.")
                self.revisiones_perfil.append({"revision_id": "rev_" + secrets.token_hex(4),
                                               "origen": "PROBABILIDAD_BAJA", "usuario_id": u.id,
                                               "perfil_modelo": pred["perfil_modelo"],
                                               "perfil_reglas": resultado["perfil_reglas"],
                                               "perfil_provisional": perfil,
                                               "probabilidad": pred["probabilidad"],
                                               "estado": "PENDIENTE_ASESOR"})
            resultado.update({"perfil": perfil, "avisos": avisos,
                              "explicacion": perfil_mod.explicar(resultado["detalle_puntos"], perfil),
                              "probabilidad": pred["probabilidad"],
                              "probabilidades": pred["probabilidades"],
                              "revision_humana": pred["revision_humana"], "motor": pred["motor"]})
        u.perfil, u.conocimiento = resultado["perfil"], c.conocimiento or 1
        # Las respuestas (situación financiera) son sensibles: se guardan cifradas.
        u.cuestionario_cifrado = self.cifrador.cifrar(asdict(c), self._ctx_cuestionario(u.id))
        resultado["fideicomiso_recomendado"] = cat.FIDEICOMISO_POR_DEFECTO[u.perfil]
        resultado["leccion"] = self._leccion(u, "CUESTIONARIO_COMPLETO")
        return resultado

    def evaluar_perfil_s3(self, usuario_id: str, respuestas: dict) -> dict:
        """Tanda 1 (o 1+2) del cuestionario conversacional. La edad sale del KYC si no se envía."""
        datos = {k: v for k, v in respuestas.items() if k != "tanda"}
        if datos.get("edad") is None:
            datos["edad"] = self.edad_kyc(usuario_id)
        return self.evaluar_perfil(usuario_id, perfil_mod.Cuestionario.desde_s3(**datos))

    def _cuestionario_guardado(self, u: Usuario) -> perfil_mod.Cuestionario:
        if u.cuestionario_cifrado is None:
            raise ErrorNegocio("PERFIL_PENDIENTE", "Primero completa la Tanda 1 del cuestionario.")
        return perfil_mod.Cuestionario(**self.cifrador.descifrar(u.cuestionario_cifrado,
                                                                 self._ctx_cuestionario(u.id)))

    def completar_tanda2(self, usuario_id: str, dependientes: int | None, quiz_aciertos: int | None) -> dict:
        """'Afinemos tu perfil': combina la Tanda 1 guardada con hogar + quiz y recalcula."""
        u = self._usuario_activo(usuario_id)
        c = self._cuestionario_guardado(u)
        conocimiento = perfil_mod.QUIZ_A_CONOCIMIENTO.get(quiz_aciertos) if quiz_aciertos is not None else None
        c2 = replace(c, dependientes=dependientes, conocimiento=conocimiento, tanda_completada=2)
        return self.evaluar_perfil(u.id, c2)

    def solicitar_revision(self, usuario_id: str, motivo: str) -> dict:
        """Botón 'No estoy de acuerdo con mi perfil': el caso pasa a un asesor humano."""
        u = self._usuario_activo(usuario_id)
        if not u.perfil:
            raise ErrorNegocio("PERFIL_PENDIENTE", "Aún no tienes un perfil que revisar.")
        revision = {"revision_id": "rev_" + secrets.token_hex(4), "origen": "DESACUERDO_USUARIO",
                    "usuario_id": u.id, "perfil_actual": u.perfil, "motivo": motivo.strip()[:500],
                    "estado": "PENDIENTE_ASESOR",
                    "creada_en": datetime.now().astimezone().isoformat(timespec="seconds")}
        self.revisiones_perfil.append(revision)
        return {"revision_id": revision["revision_id"], "estado": revision["estado"],
                "perfil_actual": u.perfil, "mensaje": "Un asesor humano revisará tu perfil."}

    def _leccion(self, u: Usuario, paso: str) -> dict | None:
        l = tutor.seleccionar(paso, u.perfil or "CONSERVADOR", u.conocimiento, u.lecciones_vistas)
        if l:
            u.lecciones_vistas.add(l["id"])
        return l

    # ------------------------------------------------------------------ aportes repartidos
    def _validar_distribucion(self, u: Usuario, monto_centavos: int,
                              distribucion: list[dict] | None) -> list[dict]:
        if not distribucion:
            distribucion = [{"fideicomiso_id": cat.FIDEICOMISO_POR_DEFECTO[u.perfil], "porcentaje": 100}]
        ids = [d["fideicomiso_id"] for d in distribucion]
        porcentajes = [Decimal(str(d["porcentaje"])) for d in distribucion]
        if len(set(ids)) != len(ids) or any(p <= 0 for p in porcentajes) or sum(porcentajes) != 100:
            raise ErrorNegocio("DISTRIBUCION_INVALIDA",
                               "La distribución debe sumar exactamente 100%, sin fideicomisos repetidos.")
        adheridos = self._adheridos(u)
        montos = cat.distribuir_centavos(monto_centavos, [float(p) for p in porcentajes])
        tramos = []
        for fid, pct, monto in zip(ids, porcentajes, montos):
            f = self._fideicomiso(fid)
            if fid not in adheridos:
                raise ErrorNegocio("ADHESION_PENDIENTE",
                                   f"Debes firmar la adhesión al fideicomiso '{f['nombre']}' antes de aportar.")
            if cat.requiere_confirmacion(f["riesgo"], u.perfil) and \
                    not u.adhesiones.get(fid, {}).get("confirmacion_riesgo_extra"):
                # El perfil bajó después de la adhesión: hay que volver a confirmar expresamente.
                raise ErrorNegocio("CONFIRMACION_RIESGO_REQUERIDA",
                                   f"'{f['nombre']}' quedó por encima de tu perfil actual; confirma de nuevo la adhesión.")
            minimo = int(Decimal(str(f["minimo_usd"])) * 100)
            if monto < minimo:
                raise ErrorNegocio("MONTO_MINIMO_FIDEICOMISO",
                                   f"A '{f['nombre']}' le tocarían ${a_dolares(monto)}; su aporte mínimo es "
                                   f"${a_dolares(minimo)}.")
            tramos.append({"fideicomiso_id": fid, "nombre": f["nombre"], "porcentaje": float(pct),
                           "monto_centavos": monto, "valor_unidad": f["valor_unidad"]})
        return tramos

    def crear_aporte(self, usuario_id: str, monto_centavos: int, token: str,
                     clave_idempotencia: str, momento: datetime | None = None,
                     distribucion: list[dict] | None = None, medio_pago: str = "TARJETA") -> dict:
        t0 = time.perf_counter()
        u = self._usuario(usuario_id)

        # Caso A del diagrama 3: solicitud duplicada -> se devuelve el resultado original.
        previo = self.idempotencia.get((u.id, clave_idempotencia))
        if previo:
            return {**self.aportes[previo], "duplicado": True}

        if u.suprimido:
            raise ErrorNegocio("USUARIO_SUPRIMIDO", "El usuario ejerció su derecho de supresión de datos.")
        self._exigir_kyc(u)
        if not u.adhesion_firmada:
            raise ErrorNegocio("ADHESION_PENDIENTE", "Debe firmar el contrato de adhesión al fideicomiso.")
        if not u.perfil:
            raise ErrorNegocio("PERFIL_PENDIENTE", "Debe completar el cuestionario de perfil.")
        if not MONTO_MINIMO <= monto_centavos <= MONTO_MAXIMO:
            raise ErrorNegocio("MONTO_INVALIDO", "El aporte debe estar entre $5 y $1.000.")
        if medio_pago not in RECARGO_MEDIO_PAGO_PCT:
            raise ErrorNegocio("MEDIO_PAGO_INVALIDO", "Medio de pago no soportado.")
        tramos = self._validar_distribucion(u, monto_centavos, distribucion)

        # Comisión transparente: se cobra encima del aporte, así se invierte el 100% del monto.
        comision = _centavos_pct(monto_centavos, COMISION_APORTE_PCT)
        recargo = _centavos_pct(monto_centavos, RECARGO_MEDIO_PAGO_PCT[medio_pago])
        cobrado = monto_centavos + comision + recargo

        momento = momento or datetime.now()
        aporte = {"id": "apt_" + secrets.token_hex(5), "usuario_id": u.id, "portafolio": u.perfil,
                  "monto_centavos": monto_centavos, "monto": str(a_dolares(monto_centavos)),
                  "medio_pago": medio_pago,
                  "comision_aporte_pct": float(COMISION_APORTE_PCT),
                  "recargo_medio_pago_pct": float(RECARGO_MEDIO_PAGO_PCT[medio_pago]),
                  "comision_aporte_centavos": comision, "recargo_medio_pago_centavos": recargo,
                  "comision_aporte_usd": str(a_dolares(comision)),
                  "recargo_medio_pago_usd": str(a_dolares(recargo)),
                  "comision_total_usd": str(a_dolares(comision + recargo)),
                  "monto_cobrado_centavos": cobrado, "monto_cobrado": str(a_dolares(cobrado)),
                  "distribucion": [{"fideicomiso_id": t["fideicomiso_id"], "porcentaje": t["porcentaje"]}
                                   for t in tramos],
                  "asignaciones": [],
                  "estado": "PENDIENTE", "fecha": momento.date().isoformat(),
                  "creado_en": momento.isoformat(timespec="seconds"),
                  "authorization_id": None, "rrn": None, "auth_code": None,
                  "unidades": None, "mensaje": None, "leccion": None,
                  "eventos": [], "iso8583": [], "latencia_pasarela_ms": 0.0, "duplicado": False}
        self.aportes[aporte["id"]] = aporte
        self.idempotencia[(u.id, clave_idempotencia)] = aporte["id"]
        u.consultas += 1

        def evento(estado: str, detalle: str = ""):
            aporte["estado"] = estado
            aporte["eventos"].append({"estado": estado, "detalle": detalle})

        evento("PENDIENTE", "Validaciones de KYC, adhesión, perfil, monto y distribución superadas")

        # Diagrama 1: autorización (por el monto cobrado: aporte + comisión + recargo)
        r = self.pasarela.autorizar(token, cobrado, aporte["id"], momento)
        aporte["iso8583"] += r.iso
        aporte["latencia_pasarela_ms"] += r.latencia_ms
        aporte["authorization_id"], aporte["rrn"], aporte["auth_code"] = r.authorization_id, r.rrn, r.auth_code

        if r.status == "INVALID_TOKEN":
            evento("RECHAZADO", "Token del medio de pago inválido")
            aporte["mensaje"] = "No pudimos procesar tu medio de pago. Vuelve a ingresarlo."
        elif r.status == "DECLINED":
            evento("RECHAZADO", f"Código de respuesta {r.response_code}")
            aporte["mensaje"] = MENSAJES_RECHAZO.get(r.response_code, MENSAJE_RECHAZO_GENERICO)
        elif r.status == "TIMEOUT":
            evento("EN_REVERSO", "Sin respuesta del emisor en 30 s")
            self._reversar(aporte, "TIMEOUT", evento, momento)
        else:
            evento("AUTORIZADO", f"Código de autorización {r.auth_code}")
            # Diagrama 2: captura inmediata
            c = self.pasarela.capturar(r.authorization_id, cobrado, momento)
            aporte["iso8583"] += c.iso
            aporte["latencia_pasarela_ms"] += c.latencia_ms
            if c.status != "CAPTURED":
                evento("EN_REVERSO", f"Falla en la captura ({c.response_code})")
                self._reversar(aporte, "FALLA_CAPTURA", evento, momento)
            else:
                evento("CAPTURADO", f"RRN {c.rrn}")
                total = Decimal(0)
                for t in tramos:
                    unidades = calcular_unidades(t["monto_centavos"], t["fideicomiso_id"], t["valor_unidad"])
                    total += unidades
                    aporte["asignaciones"].append({
                        "fideicomiso_id": t["fideicomiso_id"], "nombre": t["nombre"],
                        "porcentaje": t["porcentaje"], "monto_centavos": t["monto_centavos"],
                        "monto": str(a_dolares(t["monto_centavos"])), "unidades": str(unidades),
                        "valor_unidad": str(t["valor_unidad"])})
                aporte["unidades"] = str(total)
                detalle = ", ".join(f"{a['nombre']} {a['porcentaje']:g}%" for a in aporte["asignaciones"])
                evento("ASIGNADO", f"{total} unidades · {detalle}")
                aporte["mensaje"] = f"¡Listo! Recibiste {total} unidades de participación."
                aporte["leccion"] = self._leccion(u, "UNIDADES_ASIGNADAS")
                # Monitoreo AML (S4): solo alerta al oficial de cumplimiento; nunca se le informa al
                # usuario (prohibición de revelación) ni se bloquea la operación.
                self.monitorear_operacion(u.id, "APORTE", monto_centavos / 100, momento, aporte["id"],
                                          token=token, medio_pago=medio_pago)

        aporte["latencia_total_ms"] = round(aporte["latencia_pasarela_ms"]
                                            + (time.perf_counter() - t0) * 1000, 1)
        return dict(aporte)

    def _reversar(self, aporte: dict, motivo: str, evento, momento: datetime):
        rv = self.pasarela.reversar(aporte["authorization_id"], motivo, momento)
        aporte["iso8583"] += rv.iso
        aporte["latencia_pasarela_ms"] += rv.latencia_ms
        if rv.status == "REVERSED":
            evento("REVERSADO", "Reverso confirmado (0410)")
            aporte["mensaje"] = "No se realizó el cobro. Si ves una retención, tu banco la liberará."
        else:
            evento("REVERSO_PENDIENTE", "Sin respuesta: aviso 0420 + 3 repeticiones 0421; va a conciliación")
            aporte["mensaje"] = "Estamos confirmando tu pago con el banco. No vuelvas a intentarlo aún."
            self.excepciones.append({"tipo": "REVERSO_PENDIENTE", "aporte_id": aporte["id"]})

    # ------------------------------------------------------------------ rescate de unidades (S4)
    def unidades_disponibles(self, usuario_id: str, fideicomiso_id: str) -> Decimal:
        asignadas = sum((Decimal(asg["unidades"]) for a in self.aportes.values()
                         if a["usuario_id"] == usuario_id and a["estado"] == "ASIGNADO"
                         for asg in a["asignaciones"] if asg["fideicomiso_id"] == fideicomiso_id), Decimal(0))
        rescatadas = sum((Decimal(r["unidades"]) for r in self.rescates.values()
                          if r["usuario_id"] == usuario_id and r["fideicomiso_id"] == fideicomiso_id), Decimal(0))
        return asignadas - rescatadas

    def solicitar_rescate(self, usuario_id: str, fideicomiso_id: str, clave_idempotencia: str,
                          unidades: str | Decimal | None = None, monto: str | Decimal | None = None,
                          destino_tipo: str = "PAGO_MOVIL", token_destino: str | None = None,
                          momento: datetime | None = None) -> dict:
        """Contrato S4 §5: vende unidades ya asignadas. Distinto del reverso (que deshace un cobro fallido)."""
        u = self._usuario(usuario_id)
        previo = self.idempotencia_rescates.get((u.id, clave_idempotencia))
        if previo:
            return {**self.rescates[previo], "duplicado": True}
        if u.suprimido:
            raise ErrorNegocio("USUARIO_SUPRIMIDO", "El usuario ejerció su derecho de supresión de datos.")
        self._exigir_kyc(u)
        f = self._fideicomiso(fideicomiso_id)
        if destino_tipo not in rescate_mod.DESTINOS or not token_destino:
            raise ErrorNegocio("RESCATE_INVALIDO", "Indica el destino del dinero (Pago Móvil o transferencia).")
        disponibles = self.unidades_disponibles(u.id, fideicomiso_id)
        try:
            uds, bruto = rescate_mod.calcular(Decimal(str(unidades)) if unidades is not None else None,
                                              Decimal(str(monto)) if monto is not None else None,
                                              f["valor_unidad"], disponibles)
        except ValueError as e:
            codigo = str(e)
            raise ErrorNegocio(codigo, "Pide unidades o monto (uno solo, mayor que cero)." if codigo == "RESCATE_INVALIDO"
                               else f"Solo tienes {disponibles} unidades en '{f['nombre']}'.") from e
        momento = momento or datetime.now()
        n = rescate_mod.dias_habiles(f["rescate_dias"])
        liquida = rescate_mod.fecha_liquidacion(momento.date(), n)
        comision = (bruto * rescate_mod.COMISION_RESCATE_PCT / 100).quantize(Decimal("0.01"))
        neto = bruto - comision
        r = {"id": "rsc_" + secrets.token_hex(5), "usuario_id": u.id, "fideicomiso_id": fideicomiso_id,
             "nombre_fideicomiso": f["nombre"], "estado": "SOLICITADO", "unidades": str(uds),
             "valor_unidad": str(f["valor_unidad"]), "monto_bruto": str(bruto),
             "comision_rescate_usd": str(comision), "monto_neto": str(neto),
             "monto_centavos": int(neto * 100), "destino_tipo": destino_tipo,
             "token_destino_huella": aml_mod.hash_token(token_destino),
             "fecha_solicitud": momento.date().isoformat(), "fecha_liquidacion": liquida.isoformat(),
             "dias_liquidacion": f"T+{n}", "mensaje": rescate_mod.mensaje(neto, destino_tipo, liquida, n),
             "leccion": self._leccion(u, "ANTES_RESCATE"), "creado_en": momento.isoformat(timespec="seconds"),
             "eventos": [{"estado": "SOLICITADO", "detalle": f"{uds} unidades a ${f['valor_unidad']}"}],
             "duplicado": False}
        self.rescates[r["id"]] = r
        self.idempotencia_rescates[(u.id, clave_idempotencia)] = r["id"]
        u.consultas += 1
        # Monitoreo AML (pass-through): solo alerta al oficial; no se informa al usuario.
        self.monitorear_operacion(u.id, "RESCATE", float(neto), momento, r["id"], medio_pago=destino_tipo)
        return dict(r)

    def rescates_usuario(self, usuario_id: str) -> list[dict]:
        u = self._usuario(usuario_id)
        return sorted((dict(r) for r in self.rescates.values() if r["usuario_id"] == u.id),
                      key=lambda r: r["creado_en"], reverse=True)

    def _procesar_rescates(self, fecha: date) -> dict:
        """Cierre: vende lo solicitado hoy (orden de venta) y paga lo que liquida hoy o antes."""
        hoy = fecha.isoformat()
        ventas, por_fid, pagados = [], {}, []
        for r in self.rescates.values():
            if r["estado"] == "SOLICITADO" and r["fecha_solicitud"] <= hoy:
                ventas += self.fideicomiso.vender(r["fideicomiso_id"], r["monto_centavos"])
                por_fid[r["fideicomiso_id"]] = por_fid.get(r["fideicomiso_id"], 0) + r["monto_centavos"]
                r["estado"] = "VENTA_EJECUTADA"
                r["eventos"].append({"estado": "VENTA_EJECUTADA", "detalle": f"Orden de venta del cierre {hoy}"})
            if r["estado"] == "VENTA_EJECUTADA" and r["fecha_liquidacion"] <= hoy:
                self.fideicomiso.pagar(r["fideicomiso_id"], r["monto_centavos"], r["id"], hoy)
                r["estado"] = "LIQUIDADO"
                r["eventos"].append({"estado": "LIQUIDADO", "detalle": f"Pagado por {r['destino_tipo']} el {hoy}"})
                pagados.append(r["id"])
        pendiente = sum(self.fideicomiso.por_pagar.values())
        reservado = sum(r["monto_centavos"] for r in self.rescates.values() if r["estado"] == "VENTA_EJECUTADA")
        exc = [] if pendiente == reservado else [{"tipo": "DIFERENCIA_RESCATES",
                                                  "diferencia_centavos": pendiente - reservado,
                                                  "accion": "Revisar pagos de rescates con el fiduciario"}]
        return {"rescates_por_fideicomiso": por_fid, "ordenes_venta": ventas, "rescates_liquidados": pagados,
                "por_pagar_centavos": pendiente, "excepciones": exc}

    # ------------------------------------------------------------------ portafolio consolidado
    def portafolio(self, usuario_id: str) -> dict:
        u = self._usuario(usuario_id)
        u.consultas += 1
        catalogo = self.catalogo.obtener()
        asignados = [a for a in self.aportes.values()
                     if a["usuario_id"] == u.id and a["estado"] == "ASIGNADO"]
        por_fid: dict[str, dict] = {}
        for a in asignados:
            for asg in a["asignaciones"]:
                p = por_fid.setdefault(asg["fideicomiso_id"], {"unidades": Decimal(0), "aportes": 0})
                p["unidades"] += Decimal(asg["unidades"])
                p["aportes"] += 1
        for r in self.rescates.values():                     # S4: las unidades rescatadas salen al solicitar
            if r["usuario_id"] == u.id and r["fideicomiso_id"] in por_fid:
                por_fid[r["fideicomiso_id"]]["unidades"] -= Decimal(r["unidades"])
        por_fid = {f: p for f, p in por_fid.items() if p["unidades"] > 0}

        fideicomisos, saldo_total, unidades_total = [], Decimal(0), Decimal(0)
        mezcla = {"renta_fija": Decimal(0), "fondos": Decimal(0), "acciones": Decimal(0)}
        for fid in cat.IDS:
            if fid not in por_fid:
                continue
            f, p = catalogo[fid], por_fid[fid]
            saldo = (p["unidades"] * f["valor_unidad"]).quantize(Decimal("0.01"))
            saldo_total += saldo
            unidades_total += p["unidades"]
            for instrumento, pct in f["composicion"].items():
                mezcla[instrumento] += saldo * pct
            fideicomisos.append({"fideicomiso_id": fid, "nombre": f["nombre"], "riesgo": f["riesgo"],
                                 "unidades": str(p["unidades"]), "valor_unidad": str(f["valor_unidad"]),
                                 "saldo": str(saldo), "composicion": f["composicion"],
                                 "comision_anual_pct": f["comision_anual_pct"], "aportes": p["aportes"],
                                 "etiqueta": cat.etiquetar(f["riesgo"], u.perfil)})

        principal = catalogo[cat.FIDEICOMISO_POR_DEFECTO[u.perfil]] if u.perfil else None
        if saldo_total > 0:
            composicion = {k: int((v / saldo_total).to_integral_value(rounding=ROUND_HALF_UP))
                           for k, v in mezcla.items()}
            composicion["renta_fija"] += 100 - sum(composicion.values())   # que sume 100
            valor_unidad = (saldo_total / unidades_total).quantize(Decimal("0.0001"))
        else:
            composicion = dict(principal["composicion"]) if principal else {}
            valor_unidad = principal["valor_unidad"] if principal else Decimal(0)
        return {"usuario_id": u.id, "portafolio": u.perfil, "unidades": str(unidades_total),
                "valor_unidad": str(valor_unidad), "saldo": str(saldo_total.quantize(Decimal("0.01"))),
                "composicion": composicion, "aportes": len(asignados), "fideicomisos": fideicomisos,
                "nota_rendimiento": cat.NOTA_RENDIMIENTO,
                "leccion": self._leccion(u, "VER_PORTAFOLIO") if not u.suprimido else None}

    # ------------------------------------------------------------------ IA predictiva
    VARIABLES_DEMO_INACTIVO = {"meses_activo": 6, "aportes_90d": 0, "dias_desde_ultimo_aporte": 65,
                               "pct_pagos_rechazados": 0.20, "sesiones_por_mes": 0.3,
                               "lecciones_vistas": 1, "tuvo_caida_unidad": True}

    def variables_abandono(self, u: Usuario, ahora: datetime | None = None) -> dict:
        """Variables del modelo de abandono calculadas con la actividad real del usuario."""
        ahora = ahora or datetime.now()
        intentos = [a for a in self.aportes.values() if a["usuario_id"] == u.id]
        asignados = [a for a in intentos if a["estado"] == "ASIGNADO"]
        meses = max(1, (ahora - u.registrado_en).days // 30 + 1)
        fechas = [datetime.fromisoformat(a["creado_en"]) for a in asignados]
        ultimo = max(fechas) if fechas else u.registrado_en
        montos = [float(a["monto"]) for a in asignados]
        return {
            "meses_activo": meses,
            "aportes_90d": sum(1 for f in fechas if f >= ahora - timedelta(days=90)),
            "dias_desde_ultimo_aporte": max(0, (ahora - ultimo).days),
            "pct_pagos_rechazados": round(sum(1 for a in intentos if a["estado"] == "RECHAZADO")
                                          / len(intentos), 4) if intentos else 0.0,
            "sesiones_por_mes": round((u.consultas + 1) / meses, 2),
            "lecciones_vistas": len(u.lecciones_vistas),
            "perfil": u.perfil or "MODERADO",
            "monto_promedio": round(sum(montos) / len(montos), 2) if montos else 20.0,
            "tuvo_caida_unidad": False,
        }

    def riesgo_abandono(self, usuario_id: str, simular_inactivo: bool = False,
                        ahora: datetime | None = None) -> dict:
        """Llama al modelo de Daniel (ia/predictor_abandono.py). Solo sugiere; nunca cobra ni restringe."""
        from ia.predictor_abandono import predecir_abandono

        u = self._usuario(usuario_id)
        variables = self.variables_abandono(u, ahora)
        if simular_inactivo:                      # solo para la demo de la presentación
            variables.update(self.VARIABLES_DEMO_INACTIVO)
        r = predecir_abandono(variables)
        consiente = u.consentimientos.get("alertas_ahorro", False) and not u.suprimido
        if not consiente:
            r["sugerencia_suave"] = None          # retiró el consentimiento: no se le envían avisos
        return {"usuario_id": u.id, **r, "consentimiento_alertas": consiente,
                "datos_simulados": simular_inactivo, "variables": variables}

    def pronostico_flujos(self, hoy: date | None = None) -> dict:
        """Llama a ia/pronostico_flujos.py (Daniel); se cachea una vez al día."""
        hoy = hoy or date.today()
        if self._pronostico and self._pronostico[0] == hoy:
            return self._pronostico[1]
        try:
            from ia.pronostico_flujos import obtener_pronostico_fiduciario
            r = obtener_pronostico_fiduciario()
        except Exception as e:  # el endpoint nunca debe tumbar la API
            raise ErrorNegocio("PRONOSTICO_NO_DISPONIBLE",
                               f"No se pudo calcular el pronóstico ({type(e).__name__}).") from e
        catalogo = self.catalogo.obtener()
        for f in r.get("por_fideicomiso", []):
            if f["fideicomiso_id"] in catalogo:
                f["nombre"] = catalogo[f["fideicomiso_id"]]["nombre"]
        self._pronostico = (hoy, r)
        return r

    # ------------------------------------------------------------------ RegTech: monitoreo AML (S4)
    def _contexto_aml(self, u: Usuario) -> dict:
        ahorro = None
        if u.cuestionario_cifrado is not None:
            ahorro = self._cuestionario_guardado(u).ahorro_mensual_rango
        return {"usuario_id": u.id, "seudonimo": self.kms.seudonimo(u.id), "ahorro_rango": ahorro,
                "es_pep": u.es_pep}

    def monitorear_operacion(self, usuario_id: str, tipo: str, monto_usd: float, momento: datetime,
                             operacion_id: str, token: str | None = None, medio_pago: str | None = None) -> dict | None:
        """Punto de entrada AML para aportes (aquí) y rescates (Track 2). Devuelve la alerta o None.
        El token del medio de pago no se guarda: solo su huella SHA-256 para contar medios distintos."""
        u = self._usuario(usuario_id)
        op = {"id": operacion_id, "tipo": tipo, "monto_usd": float(monto_usd), "momento": momento,
              "token_hash": aml_mod.hash_token(token), "medio_pago": medio_pago}
        return self.aml.registrar_operacion(self._contexto_aml(u), op)

    def alertas_aml(self, estado: str | None = None) -> list[dict]:
        return self.aml.listar(estado)

    def decidir_alerta(self, alerta_id: str, decision: str, motivo: str, analista: str = "oficial_cumplimiento") -> dict:
        return self.aml.decidir(alerta_id, decision, motivo, analista)

    def reporte_sospechoso(self, reporte_id: str) -> dict:
        return self.aml.reporte(reporte_id)

    def metricas_aml(self) -> dict:
        return self.aml.metricas()

    def simular_actividad_sospechosa(self, usuario_id: str, tipologia: str,
                                     ahora: datetime | None = None) -> dict:
        """Solo demo (contrato §6.5): genera operaciones SINTÉTICAS en el libro AML (no mueven dinero ni
        pasan por la pasarela) que disparan la tipología pedida, para mostrar la alerta en vivo."""
        u = self._usuario_activo(usuario_id)
        ahora = ahora or datetime.now()
        h = lambda horas: ahora - timedelta(hours=horas)   # noqa: E731
        tope = aml_mod.modelo.tope_ahorro(self._contexto_aml(u)["ahorro_rango"])
        planes = {
            "FRACCIONAMIENTO": [("APORTE", m, h(6 - i), "tok_demo_1") for i, m in
                                enumerate([95.0, 97.5, 98.0, 96.0, 99.0])],
            "VELOCIDAD": [("APORTE", 10.0, h(20 - 2 * i), "tok_demo_1") for i in range(9)],
            "PASS_THROUGH": [("APORTE", 400.0, h(48), "tok_demo_1"), ("RESCATE", 380.0, h(0), None)],
            "MULTIPLES_MEDIOS": [("APORTE", 30.0, h(24 * (5 - 2 * i)), f"tok_demo_{i}") for i in range(3)],
            "INCOHERENTE_PERFIL": [("APORTE", max(tope * 2.5, 75.0), h(24 * (10 - 4 * i)), "tok_demo_1")
                                   for i in range(3)],
        }
        if tipologia not in planes:
            raise ErrorNegocio("TIPOLOGIA_INVALIDA", f"Tipologías de demo: {', '.join(planes)}.")
        alerta = None
        for tipo, monto, momento, token in planes[tipologia]:
            alerta = self.monitorear_operacion(u.id, tipo, monto, momento, "sim_" + secrets.token_hex(4),
                                               token=token, medio_pago="DEMO_SINTETICO") or alerta
        return {"usuario_id": u.id, "tipologia": tipologia, "operaciones_sinteticas": len(planes[tipologia]),
                "alerta_id": alerta["alerta_id"] if alerta else None,
                "nota": "Operaciones sintéticas solo en el libro AML: no mueven dinero ni pasan por la pasarela."}

    # ------------------------------------------------------------------ privacidad / habeas data
    def actualizar_consentimiento(self, usuario_id: str, informes_agregados: bool | None = None,
                                  alertas_ahorro: bool | None = None, version_politica: str | None = None) -> dict:
        u = self._usuario_activo(usuario_id)
        version = version_politica or POLITICA_PRIVACIDAD["version"]
        if version != POLITICA_PRIVACIDAD["version"]:
            raise ErrorNegocio("POLITICA_DESACTUALIZADA",
                               f"La política vigente es la versión {POLITICA_PRIVACIDAD['version']}.")
        if u.politica_aceptada.get("version") != version:
            u.politica_aceptada = {"version": version, "aceptada_en": _ahora_iso()}
        cambios = {k: v for k, v in {"informes_agregados": informes_agregados,
                                     "alertas_ahorro": alertas_ahorro}.items() if v is not None}
        ahora = datetime.now().astimezone().isoformat(timespec="seconds")
        for k, v in cambios.items():
            if u.consentimientos.get(k) != v:
                u.historial_consentimientos.append({"consentimiento": k, "valor": v, "fecha": ahora})
            u.consentimientos[k] = v
        return {"usuario_id": u.id, "consentimientos": dict(u.consentimientos),
                "actualizado_en": ahora, "historial": list(u.historial_consentimientos),
                "politica_privacidad": dict(u.politica_aceptada),
                "nota": "Este consentimiento es independiente de los términos y puedes cambiarlo cuando quieras."}

    @staticmethod
    def politica_privacidad() -> dict:
        return dict(POLITICA_PRIVACIDAD)

    def _registrar_acceso(self, u: Usuario, quien: str, motivo: str):
        u.accesos.append({"quien": quien, "cuando": _ahora_iso(), "motivo": motivo})

    def datos_personales(self, usuario_id: str, quien: str = "titular") -> dict:
        """Derecho de acceso (habeas data, Constitución art. 28). Cada consulta queda registrada; fuera
        de la vista del titular, el email y la cédula salen enmascarados (contrato S4 §7.5)."""
        u = self._usuario(usuario_id)
        self._registrar_acceso(u, quien, "CONSULTA_DATOS_PERSONALES" if quien == "titular"
                               else "ACCESO_OPERADOR_DATOS")
        pii = self._leer_pii(u)
        titular = quien == "titular"
        respuestas = None
        if u.cuestionario_cifrado is not None:
            c = self._cuestionario_guardado(u)
            respuestas = {k: getattr(c, k) for k in (
                "ahorro_mensual_rango", "horizonte_anios", "objetivo", "reaccion_caida_20",
                "emergencia_200", "experiencia_tipo", "dependientes", "conocimiento", "tanda_completada")}
        intentos = [a for a in self.aportes.values() if a["usuario_id"] == u.id]
        asignados = [a for a in intentos if a["estado"] == "ASIGNADO"]
        adhesiones = list(u.adhesiones.values()) + ([u.adhesion_general] if u.adhesion_general else [])
        return {
            "usuario_id": u.id,
            "suprimido": u.suprimido,
            "datos_identificacion": {
                "nombre": u.nombre,
                "email": pii.get("email") if titular else _enmascarar_email(pii.get("email")),
                "cedula": pii.get("cedula") if titular else enmascarar_cedula(pii.get("cedula")),
                "fecha_nacimiento": pii.get("fecha_nacimiento") if titular else None,
                "edad_kyc": pii.get("edad")},
            "kyc_aprobado": u.kyc_aprobado,
            "kyc": {"estado": u.kyc_estado,
                    "verificado_contra": [v["fuente"] for v in (u.kyc_resultado or {}).get("verificado_contra", [])],
                    "decision_por": (u.kyc_resultado or {}).get("decision_por")},
            "perfil": u.perfil,
            "respuestas_cuestionario": respuestas,
            "adhesiones": adhesiones,
            "aportes": {"intentos": len(intentos), "asignados": len(asignados),
                        "total_invertido_usd": str(a_dolares(sum(a["monto_centavos"] for a in asignados)))},
            "consentimientos": dict(u.consentimientos),
            "historial_consentimientos": list(u.historial_consentimientos),
            "revisiones_perfil": [r for r in self.revisiones_perfil if r["usuario_id"] == u.id],
            "finalidades": ["Prestar el servicio de inversión a través del fideicomiso",
                            "Evaluar la idoneidad (perfil de riesgo) exigida por la regulación",
                            "Avisos suaves de ahorro (solo si lo consientes)",
                            "Informes agregados anónimos con k >= 10 (solo si lo consientes)"],
            "destinatarios": [{"destinatario": "Banco fiduciario aliado", "datos": "KYC, adhesiones y aportes"},
                              {"destinatario": "Proveedor KYC aliado",
                               "datos": "Cédula, fecha de nacimiento y selfie (solo para verificar la identidad)"},
                              {"destinatario": "Pasarela de pago aliada", "datos": "Solo el token del medio de pago"}],
            "proteccion": {"cifrado_en_reposo": "AES-256-GCM (cifrado por sobre)",
                           "campos_cifrados": ["email", "cedula", "fecha_nacimiento", "edad_kyc",
                                               "respuestas_cuestionario"],
                           "version_llave_activa": self.kms.version_activa,
                           "seudonimo_analitica": self.kms.seudonimo(u.id)},
            "conservacion": ("Los registros contables y de aportes se conservan el plazo exigido por la "
                             "normativa contra la legitimación de capitales (LC/FT); los datos de uso se "
                             "pueden suprimir con DELETE /v1/usuarios/{id}/datos-personales."),
            "base_legal": "Constitución de la República Bolivariana de Venezuela, art. 28 (habeas data)",
            "politica_privacidad": dict(u.politica_aceptada),
            "retencion": [dict(r) for r in RETENCION],
            "historial_rectificaciones": list(u.historial_rectificaciones),
            "accesos": list(u.accesos),
        }

    def rectificar_datos(self, usuario_id: str, nombre: str | None = None, email: str | None = None) -> dict:
        """Derecho de rectificación (art. 28). La cédula y la fecha de nacimiento NO se rectifican aquí:
        requieren un nuevo KYC. El historial guarda fecha y campo, nunca el valor anterior."""
        u = self._usuario_activo(usuario_id)
        cambios = {k: v.strip() for k, v in {"nombre": nombre, "email": email}.items()
                   if v is not None and v.strip()}
        if not cambios:
            raise ErrorNegocio("SIN_CAMBIOS", f"Indica al menos un campo a rectificar: {', '.join(CAMPOS_RECTIFICABLES)}.")
        ahora = _ahora_iso()
        if "nombre" in cambios:
            u.nombre = cambios["nombre"]
        if "email" in cambios:
            datos = self._leer_pii(u)
            datos["email"] = cambios["email"]
            self._guardar_pii(u, datos)               # se vuelve a cifrar con una llave de datos nueva
        for campo in cambios:
            u.historial_rectificaciones.append({"campo": campo, "fecha": ahora})
        return self.datos_personales(u.id)

    def exportar_datos(self, usuario_id: str) -> dict:
        """Portabilidad: todo lo de datos_personales + el detalle de aportes (y rescates, si existen)."""
        u = self._usuario(usuario_id)
        datos = self.datos_personales(u.id)
        datos["accesos"][-1]["motivo"] = "EXPORTACION_DATOS_PERSONALES"
        u.accesos[-1]["motivo"] = "EXPORTACION_DATOS_PERSONALES"
        aportes = [{"id": a["id"], "fecha": a["fecha"], "monto": a["monto"], "medio_pago": a["medio_pago"],
                    "comision_total_usd": a["comision_total_usd"], "estado": a["estado"],
                    "distribucion": a["distribucion"], "unidades": a["unidades"],
                    "asignaciones": [{k: x[k] for k in ("fideicomiso_id", "monto", "unidades", "valor_unidad")}
                                     for x in a["asignaciones"]]}
                   for a in self.aportes.values() if a["usuario_id"] == u.id]
        rescates = [dict(r) for r in getattr(self, "rescates", {}).values() if r.get("usuario_id") == u.id]
        return {"formato": "InvierteYa · exportación de datos personales (JSON)", "generado_en": _ahora_iso(),
                "titular": datos, "detalle_aportes": aportes, "detalle_rescates": rescates}

    def suprimir_datos(self, usuario_id: str) -> dict:
        """Derecho de supresión: anonimiza los datos de uso y conserva solo el registro contable."""
        u = self._usuario(usuario_id)
        seudonimo = self.kms.seudonimo(u.id)
        if not u.suprimido:
            ahora = datetime.now().astimezone().isoformat(timespec="seconds")
            u.nombre = "Usuario suprimido"
            pii = self._leer_pii(u)                   # la identificación KYC se conserva cifrada (LC/FT)
            self._guardar_pii(u, {"email": None, "edad": None, "cedula": pii.get("cedula"),
                                  "fecha_nacimiento": pii.get("fecha_nacimiento")})
            u.cuestionario_cifrado = None
            u.lecciones_vistas.clear()
            u.consultas = 0
            for k in u.consentimientos:
                u.consentimientos[k] = False
            u.historial_consentimientos.append({"consentimiento": "*", "valor": False, "fecha": ahora})
            u.suprimido = True
            self.tokens.revocar_usuario(u.id)              # S4: el token deja de funcionar
        return {"usuario_id": u.id, "estado": "DATOS_DE_USO_SUPRIMIDOS", "seudonimo": seudonimo,
                "suprimido": ["nombre", "email", "edad_kyc", "respuestas_cuestionario",
                              "lecciones_vistas", "actividad_en_la_app", "consentimientos"],
                "conservado": ["aportes y movimientos contables", "adhesiones firmadas (hash SHA-256)",
                               "perfil de idoneidad vigente al invertir",
                               "identificación KYC (cédula y fecha de nacimiento) cifrada"],
                "motivo_conservacion": ("Obligación de conservar registros de operaciones para el banco "
                                        "fiduciario (normativa LC/FT y SUDEBAN).")}

    def informe_agregado(self, k: int = 10) -> dict:
        """Capa Oro: saldo invertido por perfil y fideicomiso, solo de quienes consintieron y con k >= 10."""
        bronce = []
        for a in self.aportes.values():
            u = self.usuarios.get(a["usuario_id"])
            if a["estado"] != "ASIGNADO" or u is None or u.suprimido \
                    or not u.consentimientos.get("informes_agregados"):
                continue
            edad = self._leer_pii(u).get("edad")
            for asg in a["asignaciones"]:
                bronce.append({"usuario_id": u.id, "nombre": u.nombre, "edad": edad, "perfil": a["portafolio"],
                               "fideicomiso_id": asg["fideicomiso_id"],
                               "monto_usd": asg["monto_centavos"] / 100})
        plata = a_capa_plata(bronce, self.kms)
        oro = agregar_capa_oro(plata, ["perfil", "fideicomiso_id"], "monto_usd", k=k)
        oro["personas_que_consintieron"] = sum(1 for u in self.usuarios.values()
                                              if u.consentimientos.get("informes_agregados") and not u.suprimido)
        return oro

    def rotar_llaves(self) -> dict:
        """Rotación de la llave maestra (KMS simulado) y re-envoltura de todas las llaves de datos."""
        anterior = self.kms.version_activa
        nueva = self.kms.rotar()
        reenvueltos = 0
        for u in self.usuarios.values():
            u.pii = self.cifrador.reenvolver(u.pii)
            reenvueltos += 1
            if u.cuestionario_cifrado is not None:
                u.cuestionario_cifrado = self.cifrador.reenvolver(u.cuestionario_cifrado)
                reenvueltos += 1
        return {"version_anterior": anterior, "version_activa": nueva,
                "registros_reenvueltos": reenvueltos, "kms": self.kms.estado()}

    # ------------------------------------------------------------------ cierre del día
    def cerrar_dia(self, fecha: date, inyectar_descuadre: bool = False) -> dict:
        """T+1: liquidación -> abono al fideicomiso -> conciliación 3 niveles -> batch de órdenes."""
        if fecha.isoformat() in self.cierres:
            # Un día se cierra una sola vez: repetirlo duplicaría el abono en el fideicomiso.
            return {**self.cierres[fecha.isoformat()], "ya_cerrado": True}
        del_dia = [a for a in self.aportes.values() if a["fecha"] == fecha.isoformat()]
        liquidacion = self.pasarela.liquidacion(fecha)

        if inyectar_descuadre and liquidacion["transacciones"]:
            # Para la demo: simulamos que la pasarela "pierde" una transacción del archivo.
            perdida = liquidacion["transacciones"].pop(0)
            liquidacion["total_bruto"] -= perdida["monto"]
            liquidacion["total_comisiones"] -= perdida["comision"]
            liquidacion["total_neto"] = liquidacion["total_bruto"] - liquidacion["total_comisiones"]

        asignados = [a for a in del_dia if a["estado"] == "ASIGNADO"]
        por_fid: dict[str, int] = {}
        for a in asignados:
            for asg in a["asignaciones"]:
                por_fid[asg["fideicomiso_id"]] = por_fid.get(asg["fideicomiso_id"], 0) + asg["monto_centavos"]
        comision_aporte = sum(a["comision_aporte_centavos"] for a in asignados)
        recargo = sum(a["recargo_medio_pago_centavos"] for a in asignados)
        ingresos_iya = comision_aporte + recargo

        # El banco fiduciario recibe: abono neto del adquirente + cobertura de la comisión de la
        # pasarela (la paga InvierteYa) - ingresos de InvierteYa (comisión de aporte + recargo).
        cobertura = liquidacion["total_comisiones"]
        abono = liquidacion["total_neto"] + cobertura - ingresos_iya
        self.fideicomiso.recibir_abono(fecha.isoformat(), abono, por_fid)

        # Propuesta de órdenes de compra por fideicomiso (InvierteYa propone, el fiduciario aprueba)
        propuesta = self.fideicomiso.proponer_ordenes(por_fid)
        batch = self.fideicomiso.aprobar_y_ejecutar(propuesta)
        rescates = self._procesar_rescates(fecha)              # S4: órdenes de venta y pagos

        n1 = conciliacion.nivel1_pagos_vs_liquidacion(del_dia, liquidacion)
        n2 = conciliacion.nivel2_aportes_vs_fideicomiso(
            por_fid, liquidacion["total_neto"], cobertura, ingresos_iya,
            self.fideicomiso.abonos_por_fideicomiso.get(fecha.isoformat(), {}))
        unidades: dict[str, Decimal] = {}
        tramos: dict[str, int] = {}
        for a in self.aportes.values():
            if a["estado"] == "ASIGNADO":
                for asg in a["asignaciones"]:
                    fid = asg["fideicomiso_id"]
                    unidades[fid] = unidades.get(fid, Decimal(0)) + Decimal(asg["unidades"])
                    tramos[fid] = tramos.get(fid, 0) + 1
        for r in self.rescates.values():
            if r["fecha_solicitud"] > fecha.isoformat():
                continue
            unidades[r["fideicomiso_id"]] = unidades.get(r["fideicomiso_id"], Decimal(0)) - Decimal(r["unidades"])
            tramos[r["fideicomiso_id"]] = tramos.get(r["fideicomiso_id"], 0) + 1
        valores = {fid: f["valor_unidad"] for fid, f in self.catalogo.obtener().items()}
        n3 = conciliacion.nivel3_unidades_vs_custodia(unidades, self.fideicomiso.estado_posiciones(),
                                                      tramos, valores)

        excepciones = n1["excepciones"] + n2["excepciones"] + n3["excepciones"] + rescates["excepciones"]
        resultado = {"fecha": fecha.isoformat(), "conciliado": not excepciones,
                     "niveles": [n1, n2, n3], "excepciones": excepciones,
                     "aportes_por_fideicomiso": por_fid,
                     "ingresos_invierteya": {"comision_aporte_centavos": comision_aporte,
                                             "recargo_medio_pago_centavos": recargo,
                                             "costo_pasarela_centavos": cobertura,
                                             "margen_neto_centavos": ingresos_iya - cobertura},
                     "propuesta_ordenes": propuesta, "batch": batch,
                     "rescates_por_fideicomiso": rescates["rescates_por_fideicomiso"],
                     "ordenes_venta": rescates["ordenes_venta"],
                     "rescates_liquidados": rescates["rescates_liquidados"],
                     "rescates_por_pagar_centavos": rescates["por_pagar_centavos"],
                     "iso_cierre_pasarela": liquidacion["iso_cierre"], "ya_cerrado": False}
        self.cierres[fecha.isoformat()] = resultado
        return resultado
