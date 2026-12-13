"""KYC verificable · Sesión 4 (Track 1 · Jesús) · responde a la retroalimentación S3-2:
"¿Contra quién confirmamos el KYC?".

El proveedor KYC aliado (SIMULADO) verifica la identidad contra cinco fuentes y RECOMIENDA;
el banco fiduciario, que es el sujeto obligado, DECIDE. InvierteYa aplica "conozca al cliente de
su cliente" (Res. SUDEBAN 010.25; verificar el artículo antes de citarlo).

  1. SAIME (registro de identidad) ........ la cédula existe, coincide y está vigente; de aquí sale la edad
  2. Prueba de vida + biometría ........... la selfie es de una persona viva y coincide con el documento
  3. Lista consolidada del Consejo de Seguridad de la ONU ... sanciones (cribado obligatorio)
  4. OFAC SDN ............................. sanciones (referencia para el banco corresponsal)
  5. Lista PEP ............................ personas expuestas políticamente (debida diligencia reforzada)

Todas las fuentes y listas son SINTÉTICAS (contrato S4 §4.2). Nunca se usan datos reales.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

PATRON_CEDULA = re.compile(r"^[VE]-\d{6,9}$")
EDAD_MINIMA = 18
UMBRAL_BIOMETRIA_APRUEBA = 0.85
UMBRAL_BIOMETRIA_REVISION = 0.60
DIAS_ENTRE_CRIBADOS = 30

# ---- Fuentes SINTÉTICAS (contrato S4 §4.2) ----------------------------------------------------
SAIME_NO_EXISTE = {"V-99999999"}
PUNTAJES_SELFIE = {"sel_demo_ok": 0.95, "sel_demo_dudosa": 0.72, "sel_demo_falla": 0.40}
PUNTAJE_SELFIE_DEFECTO = 0.95

FUENTE_SAIME = "SAIME (registro de identidad · simulado)"
FUENTE_BIOMETRIA = "Prueba de vida y biometría (proveedor KYC · simulado)"
FUENTE_ONU = "Lista consolidada del Consejo de Seguridad de la ONU (simulada)"
FUENTE_OFAC = "OFAC SDN (simulada)"
FUENTE_PEP = "Lista PEP (simulada)"

RECOMENDADO_POR = "Proveedor KYC aliado (simulado)"


class IdentidadInvalida(ValueError):
    """Formato de cédula o fecha de nacimiento inválido (IDENTIDAD_NO_VERIFICADA)."""


@dataclass
class ListasSimuladas:
    """Listas de cribado sintéticas. Se pueden actualizar para demostrar el re-cribado periódico."""
    onu: set[str] = field(default_factory=lambda: {"V-00000001"})
    ofac: set[str] = field(default_factory=lambda: {"V-00000001"})
    pep: set[str] = field(default_factory=lambda: {"V-00000002"})
    version: int = 1
    actualizada_en: date = field(default_factory=date.today)

    def agregar(self, lista: str, cedula: str, hoy: date | None = None):
        getattr(self, lista).add(cedula)
        self.version += 1
        self.actualizada_en = hoy or date.today()

    def cribar(self, cedula: str) -> list[dict]:
        return [
            {"fuente": FUENTE_ONU, "resultado": "COINCIDENCIA" if cedula in self.onu else "SIN_COINCIDENCIA"},
            {"fuente": FUENTE_OFAC, "resultado": "COINCIDENCIA" if cedula in self.ofac else "SIN_COINCIDENCIA"},
            {"fuente": FUENTE_PEP, "resultado": "PEP" if cedula in self.pep else "NO_PEP"},
        ]


def edad_en(fecha_nacimiento: date, hoy: date) -> int:
    return hoy.year - fecha_nacimiento.year - ((hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day))


def identidad_demo(usuario_id: str, edad: int, hoy: date | None = None) -> tuple[str, date]:
    """Compatibilidad con S3 (`{"edad": 24}`): identidad sintética limpia y estable por usuario."""
    hoy = hoy or date.today()
    n = int(hashlib.sha256(usuario_id.encode()).hexdigest()[:8], 16) % 80_000_000
    cedula = f"V-{10_000_000 + n}"
    try:
        nacimiento = hoy.replace(year=hoy.year - edad)
    except ValueError:                      # 29-feb
        nacimiento = hoy.replace(year=hoy.year - edad, day=28)
    return cedula, nacimiento - timedelta(days=1)


def _validar(cedula: str, fecha_nacimiento: str | date) -> tuple[str, date]:
    cedula = (cedula or "").strip().upper()
    if not PATRON_CEDULA.match(cedula):
        raise IdentidadInvalida("La cédula debe tener el formato V-12345678 o E-12345678.")
    if isinstance(fecha_nacimiento, date):
        return cedula, fecha_nacimiento
    try:
        return cedula, date.fromisoformat(str(fecha_nacimiento))
    except ValueError as e:
        raise IdentidadInvalida("La fecha de nacimiento debe tener el formato AAAA-MM-DD.") from e


def _consultar_saime(cedula: str, fecha_nacimiento: date, hoy: date) -> dict:
    if cedula in SAIME_NO_EXISTE:
        return {"fuente": FUENTE_SAIME, "resultado": "NO_EXISTE"}
    if fecha_nacimiento > hoy:
        return {"fuente": FUENTE_SAIME, "resultado": "NO_COINCIDE"}
    return {"fuente": FUENTE_SAIME, "resultado": "COINCIDE"}


def _biometria(selfie_token: str | None) -> dict:
    puntaje = PUNTAJES_SELFIE.get(selfie_token or "", PUNTAJE_SELFIE_DEFECTO)
    if puntaje >= UMBRAL_BIOMETRIA_APRUEBA:
        resultado = "APROBADA"
    elif puntaje >= UMBRAL_BIOMETRIA_REVISION:
        resultado = "DUDOSA"
    else:
        resultado = "FALLIDA"
    return {"fuente": FUENTE_BIOMETRIA, "resultado": resultado, "puntaje": puntaje}


def decidir(verificaciones: list[dict], edad: int | None) -> tuple[str, str, list[str]]:
    """Reglas de decisión (contrato S4 §4.1). Devuelve (estado, nivel_riesgo_lcft, motivos)."""
    r = {v["fuente"]: v for v in verificaciones}
    motivos_rechazo, motivos_revision = [], []
    saime = r.get(FUENTE_SAIME, {}).get("resultado")
    if saime == "NO_EXISTE":
        motivos_rechazo.append("La cédula no existe en el registro de identidad (SAIME).")
    elif saime == "NO_COINCIDE":
        motivos_rechazo.append("Los datos no coinciden con el registro de identidad (SAIME).")
    if edad is not None and edad < EDAD_MINIMA:
        motivos_rechazo.append(f"Solo pueden invertir mayores de {EDAD_MINIMA} años.")
    bio = r.get(FUENTE_BIOMETRIA)
    if bio and bio["resultado"] == "FALLIDA":
        motivos_rechazo.append("La prueba de vida no confirmó que la selfie coincida con el documento.")
    elif bio and bio["resultado"] == "DUDOSA":
        motivos_revision.append("Coincidencia biométrica dudosa: requiere revisión de un analista.")
    en_listas = [f for f in (FUENTE_ONU, FUENTE_OFAC) if r.get(f, {}).get("resultado") == "COINCIDENCIA"]
    for f in en_listas:
        motivos_rechazo.append(f"Coincidencia en {f}.")
    es_pep = r.get(FUENTE_PEP, {}).get("resultado") == "PEP"
    if es_pep:
        motivos_revision.append("Persona expuesta políticamente: requiere debida diligencia reforzada.")

    if en_listas:
        nivel = "ALTO"
    elif es_pep or (bio and bio["resultado"] == "DUDOSA"):
        nivel = "MEDIO"
    else:
        nivel = "BAJO"
    if motivos_rechazo:
        return "RECHAZADO", nivel, motivos_rechazo + motivos_revision
    if motivos_revision:
        return "REVISION_MANUAL", nivel, motivos_revision
    return "APROBADO", nivel, []


def verificar(cedula: str, fecha_nacimiento: str | date, selfie_token: str | None,
              listas: ListasSimuladas, hoy: date | None = None) -> dict:
    """Verificación completa contra las 5 fuentes. No guarda nada: el servicio cifra la identidad."""
    hoy = hoy or date.today()
    cedula, nacimiento = _validar(cedula, fecha_nacimiento)
    saime = _consultar_saime(cedula, nacimiento, hoy)
    edad = edad_en(nacimiento, hoy) if saime["resultado"] == "COINCIDE" else None
    verificaciones = [saime, _biometria(selfie_token), *listas.cribar(cedula)]
    estado, nivel, motivos = decidir(verificaciones, edad)
    return {"cedula": cedula, "fecha_nacimiento": nacimiento.isoformat(), "edad": edad,
            "estado": estado, "nivel_riesgo_lcft": nivel, "verificado_contra": verificaciones,
            "motivos": motivos, "es_pep": any(v["resultado"] == "PEP" for v in verificaciones),
            "version_listas": listas.version,
            "proximo_cribado": (hoy + timedelta(days=DIAS_ENTRE_CRIBADOS)).isoformat()}


def recribar(cedula: str, listas: ListasSimuladas) -> dict:
    """Re-cribado periódico: solo listas (la identidad ya se verificó)."""
    resultados = listas.cribar(cedula)
    return {"verificado_contra": resultados,
            "coincidencia_sanciones": any(v["resultado"] == "COINCIDENCIA" for v in resultados),
            "es_pep": any(v["resultado"] == "PEP" for v in resultados)}
