"""API de InvierteYa (MVP · Sesión 3 → Sesión 4) + banco fiduciario y pasarela de pago SIMULADOS.

Ejecutar:
    pip install -r requirements.txt
    uvicorn app.main:app --reload
Luego abrir http://127.0.0.1:8000/docs  (Swagger UI con la especificación OpenAPI 3)
La especificación en JSON queda en http://127.0.0.1:8000/openapi.json

Autenticación SIMULADA (S4 · contrato §2):
  * token de USUARIO `utk_…` que devuelve POST /v1/usuarios: solo da acceso a los datos propios;
  * token de OPERADOR (`operador-demo`): operaciones, cumplimiento, fiduciario y demo;
  * `demo-token` actúa como operador solo con INVIERTEYA_MODO_DEMO=1 (por defecto en local).
En producción serían tokens OAuth2/JWT validados en el API Gateway.
"""
import os
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Body, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api import esquemas as E
from app.core import catalogo as cat
from app.core import tutor
from app.core import salud
from app.core.auditoria import _extraer_ip_cliente, configurar_seguridad
from app.core.autenticacion import ErrorAcceso, Identidad, exigir_operador, exigir_titular
from app.core.perfil import Cuestionario
from app.core.servicio import ErrorNegocio, InvierteYa

app = FastAPI(
    title="InvierteYa API (MVP · Sesión 4)",
    version="0.4.0",
    description=(
        "Inversión fraccionada desde $5 a través de un **catálogo de 5 fideicomisos** administrados por "
        "un banco, con perfil de riesgo explicable (cuestionario en 2 tandas), aporte repartido, IA "
        "predictiva (abandono y flujos) y protección de datos (AES-256-GCM, habeas data, k ≥ 10).\n\n"
        "**Todo lo externo está SIMULADO:** pasarela, adquirente, suiche, emisor, banco fiduciario, "
        "casa de bolsa, CVV y KMS. Solo datos sintéticos."
    ),
    openapi_tags=[
        {"name": "Usuarios", "description": "Registro, KYC verificable (SAIME, biometría, ONU/OFAC/PEP) y "
                                            "contrato de adhesión por fideicomiso"},
        {"name": "Fideicomisos", "description": "Catálogo del banco etiquetado por idoneidad"},
        {"name": "Perfil y tutor", "description": "Cuestionario en 2 tandas, perfil, revisión humana y lecciones"},
        {"name": "Aportes", "description": "Aporte repartido, comisiones, unidades por fideicomiso y reverso"},
        {"name": "IA predictiva", "description": "Riesgo de abandono (solo sugiere) y pronóstico de flujos"},
        {"name": "Privacidad", "description": "Consentimiento, habeas data (art. 28: acceso, rectificación, "
                                              "exportación, supresión) e informes agregados Oro"},
        {"name": "Cumplimiento", "description": "RegTech: alertas AML con IA para el oficial de cumplimiento, "
                                                "reportes y decisiones humanas de KYC"},
        {"name": "Operaciones", "description": "Cierre del día (conciliación por fideicomiso), batch, KMS y auditoría"},
        {"name": "Banco fiduciario simulado", "description": "Catálogo que publica el banco (mock)"},
        {"name": "Pasarela simulada", "description": "Lo que expone la pasarela aliada (mock)"},
    ],
)
# Hardening (Track 4 · Ronald): CORS restrictivo, cabeceras HTTP seguras y bitácora inmutable
# encadenada por SHA-256 de las operaciones sensibles (Res. SUDEBAN 001.21).
bitacora = configurar_seguridad(app)

servicio = InvierteYa()
seguridad = HTTPBearer(auto_error=False, description=(
    "Simulado: token de usuario `utk_…` (lo devuelve el registro) o de operador `operador-demo`. "
    "`demo-token` actúa como operador solo en modo demo."))


def identidad(cred: HTTPAuthorizationCredentials | None = Depends(seguridad)) -> Identidad:
    return servicio.tokens.identificar(cred.credentials if cred else None)


def titular(usuario_id: str, ident: Identidad = Depends(identidad)) -> Identidad:
    """Corrige el BOLA (OWASP API1): un usuario solo accede a sus propios recursos."""
    exigir_titular(ident, usuario_id)
    return ident


def operador(ident: Identidad = Depends(identidad)) -> Identidad:
    exigir_operador(ident)
    return ident


TITULAR, OPERADOR = [Depends(titular)], [Depends(operador)]


@app.exception_handler(ErrorAcceso)
def manejar_error_acceso(_, exc: ErrorAcceso):
    return JSONResponse(status_code=exc.http, content={"codigo": exc.codigo, "mensaje": exc.mensaje},
                        headers={"WWW-Authenticate": "Bearer"} if exc.http == 401 else None)


@app.exception_handler(ErrorNegocio)
def manejar_error_negocio(_, exc: ErrorNegocio):
    codigo_http = {"USUARIO_NO_EXISTE": 404, "PRONOSTICO_NO_DISPONIBLE": 503, "ALERTA_NO_EXISTE": 404,
                   "REPORTE_NO_EXISTE": 404}.get(exc.codigo, 422)
    return JSONResponse(status_code=codigo_http, content={"codigo": exc.codigo, "mensaje": exc.mensaje})


def _auditar(request: Request, usuario_id: str | None, operacion: str, destino: str):
    """Bitácora SHA-256 de las decisiones humanas y de los accesos a datos personales (contrato S4 §9).
    Se registran aquí, y no en el middleware, para no duplicar eventos."""
    bitacora.registrar(usuario_id=usuario_id or "no_identificado", ip=_extraer_ip_cliente(request),
                       operacion=operacion, origen="api_invierteya", destino=destino)


def _usuario_out(u) -> E.UsuarioOut:
    return E.UsuarioOut(usuario_id=u.id, nombre=u.nombre, kyc_aprobado=u.kyc_aprobado,
                        adhesion_firmada=u.adhesion_firmada, perfil=u.perfil)


# ------------------------------------------------------------------ API InvierteYa
v1 = APIRouter(prefix="/v1", dependencies=[Depends(identidad)])
publico = APIRouter(prefix="/v1")                    # sin token: registro y política de privacidad


@publico.post("/usuarios", response_model=E.UsuarioOut, status_code=201, tags=["Usuarios"])
def registrar(datos: E.RegistroIn):
    """Registro (datos sintéticos). El email se guarda cifrado con AES-256-GCM. Devuelve el
    **token de acceso del usuario** una sola vez (solo se guarda su hash)."""
    u = servicio.registrar(datos.nombre, datos.email)
    return _usuario_out(u).model_copy(update={"token_acceso": servicio.tokens.emitir(u.id),
                                              "aviso_token": "Guárdalo: no se vuelve a mostrar."})


@v1.post("/usuarios/{usuario_id}/kyc", dependencies=TITULAR, response_model=E.KycOut, tags=["Usuarios"],
         responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def kyc(usuario_id: str, request: Request, datos: E.KycIn | None = Body(None)):
    """KYC verificable (S4): el proveedor KYC aliado (simulado) verifica la cédula contra **SAIME**, la
    prueba de vida y biometría, y las listas **ONU, OFAC y PEP**; el **banco fiduciario** (sujeto obligado)
    decide. Estados: `APROBADO`, `REVISION_MANUAL` (lo decide un oficial) o `RECHAZADO`. La cédula y la
    fecha de nacimiento se guardan cifradas. Sin `cedula` usa una identidad de demo (compatibilidad S3)."""
    d = datos or E.KycIn()
    r = servicio.verificar_kyc(usuario_id, d.cedula, d.fecha_nacimiento, d.selfie_token, d.edad)
    _auditar(request, usuario_id, f"VERIFICACION_KYC:{r['kyc']}", "proveedor_kyc_y_fiduciario")
    return r


@v1.post("/usuarios/{usuario_id}/adhesion", dependencies=TITULAR, response_model=E.AdhesionOut, tags=["Usuarios"],
         responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def adhesion(usuario_id: str, datos: E.AdhesionIn):
    """Firma electrónica del contrato de adhesión **a un fideicomiso del catálogo**: el usuario pasa a ser
    fideicomitente y beneficiario. Guarda sello de tiempo y hash SHA-256 del documento.
    Si el fideicomiso está *Por encima de tu perfil* exige `confirmacion_riesgo_extra: true`
    (si no, `422 CONFIRMACION_RIESGO_REQUERIDA`)."""
    return servicio.firmar_adhesion(usuario_id, datos.acepta, datos.fideicomiso_id,
                                    datos.confirmacion_riesgo_extra)


@v1.get("/fideicomisos", response_model=E.CatalogoOut, tags=["Fideicomisos"],
        responses={404: {"model": E.Error}})
def fideicomisos(usuario_id: str | None = None,
                 riesgo_max: int | None = Query(None, ge=1, le=5, description="Filtro por nivel de riesgo"),
                 ident: Identidad = Depends(identidad)):
    """Catálogo del banco (caché diaria) con la etiqueta de idoneidad para el perfil del usuario:
    `RECOMENDADO` → `COMPATIBLE` → `POR_ENCIMA_DEL_PERFIL`."""
    if usuario_id is not None:
        exigir_titular(ident, usuario_id)
    return servicio.listar_fideicomisos(usuario_id, riesgo_max)


@v1.post("/usuarios/{usuario_id}/perfil", dependencies=TITULAR, response_model=E.PerfilOut, tags=["Perfil y tutor"],
         responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def perfil(usuario_id: str, c: E.CuestionarioS3In | E.CuestionarioIn):
    """Tanda 1 del cuestionario conversacional (formato S3; la edad sale del KYC) o el formato de
    10 preguntas de la Sesión 2. Devuelve perfil, explicación simple, qué lo cambiaría y una lección."""
    if isinstance(c, E.CuestionarioS3In):
        return servicio.evaluar_perfil_s3(usuario_id, c.model_dump())
    return servicio.evaluar_perfil(usuario_id, Cuestionario(**c.model_dump()))


@v1.patch("/usuarios/{usuario_id}/perfil/tanda2", dependencies=TITULAR, response_model=E.PerfilOut, tags=["Perfil y tutor"],
          responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def perfil_tanda2(usuario_id: str, datos: E.Tanda2In):
    """'Afinemos tu perfil': hogar + quiz amistoso. Recalcula con la Tanda 1 guardada."""
    return servicio.completar_tanda2(usuario_id, datos.dependientes, datos.quiz_aciertos)


@v1.post("/usuarios/{usuario_id}/perfil/revision", dependencies=TITULAR, response_model=E.RevisionOut, status_code=201,
         tags=["Perfil y tutor"], responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def perfil_revision(usuario_id: str, datos: E.RevisionIn):
    """Botón 'No estoy de acuerdo con mi perfil': el caso pasa a revisión de un asesor humano."""
    return servicio.solicitar_revision(usuario_id, datos.motivo)


@v1.get("/lecciones", response_model=E.Leccion | None, tags=["Perfil y tutor"])
def leccion(paso: E.Paso, perfil: E.Perfil = "CONSERVADOR",
            conocimiento: int = Query(1, ge=1, le=5)):
    """Tutor con contenido predefinido: selecciona la lección según paso, perfil y nivel."""
    return tutor.seleccionar(paso, perfil, conocimiento)


@v1.post("/aportes", response_model=E.AporteOut, status_code=201, tags=["Aportes"],
         responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def crear_aporte(datos: E.AporteIn, ident: Identidad = Depends(identidad),
                 idempotency_key: str = Header(..., alias="Idempotency-Key",
                                               description="Evita cobros dobles si se reintenta")):
    """Diagramas 1-3: autoriza, captura y asigna unidades **en cada fideicomiso de la distribución**;
    reversa ante timeout o falla. Comisión transparente: 1% de aporte + 2% de recargo solo con TARJETA
    (se cobra encima: se invierte el 100% del monto). Si se repite la misma Idempotency-Key, devuelve
    el resultado original (`duplicado: true`)."""
    exigir_titular(ident, datos.usuario_id)
    distribucion = [d.model_dump() for d in datos.distribucion] if datos.distribucion else None
    return servicio.crear_aporte(datos.usuario_id, round(datos.monto * 100), datos.token_tarjeta,
                                 idempotency_key, distribucion=distribucion, medio_pago=datos.medio_pago)


@v1.get("/aportes/{aporte_id}", response_model=E.AporteOut, tags=["Aportes"],
        responses={404: {"model": E.Error}})
def ver_aporte(aporte_id: str, ident: Identidad = Depends(identidad)):
    if aporte_id not in servicio.aportes:
        raise HTTPException(status_code=404, detail="Aporte no encontrado")
    exigir_titular(ident, servicio.aportes[aporte_id]["usuario_id"])
    return servicio.aportes[aporte_id]


# ---------- Rescates (S4 · contrato §5)
@v1.post("/rescates", response_model=E.RescateOut, status_code=201, tags=["Aportes"],
         responses={403: {"model": E.Error}, 404: {"model": E.Error}, 422: {"model": E.Error}})
def crear_rescate(datos: E.RescateIn, ident: Identidad = Depends(identidad),
                  idempotency_key: str = Header(..., alias="Idempotency-Key",
                                                description="Evita rescatar dos veces si se reintenta")):
    """Rescate de unidades (retiro): por `unidades` **o** por `monto`, de un fideicomiso. Se valora con el
    valor de la unidad del día y se paga T+n hábiles (`rescate_dias` del catálogo) por Pago Móvil o
    transferencia. Es distinto del reverso. Sin comisión en el MVP."""
    exigir_titular(ident, datos.usuario_id)
    return servicio.solicitar_rescate(datos.usuario_id, datos.fideicomiso_id, idempotency_key,
                                      unidades=datos.unidades, monto=datos.monto,
                                      destino_tipo=datos.destino.tipo, token_destino=datos.destino.token_destino)


@v1.get("/usuarios/{usuario_id}/rescates", dependencies=TITULAR, response_model=list[E.RescateOut],
        tags=["Aportes"], responses={403: {"model": E.Error}, 404: {"model": E.Error}})
def rescates(usuario_id: str):
    """Rescates del usuario, del más reciente al más antiguo."""
    return servicio.rescates_usuario(usuario_id)


@v1.get("/usuarios/{usuario_id}/portafolio", dependencies=TITULAR, response_model=E.PortafolioOut, tags=["Aportes"],
        responses={404: {"model": E.Error}})
def portafolio(usuario_id: str):
    """Consolidado total y desglose por fideicomiso."""
    return servicio.portafolio(usuario_id)


# ---------- IA predictiva (Daniel: ia/predictor_abandono.py · ia/pronostico_flujos.py)
@v1.get("/usuarios/{usuario_id}/riesgo-abandono", dependencies=TITULAR, response_model=E.RiesgoAbandonoOut,
        tags=["IA predictiva"], responses={404: {"model": E.Error}})
def riesgo_abandono(usuario_id: str, simular_inactivo: bool = Query(
        False, description="Solo demo: simula un usuario inactivo para mostrar el aviso suave")):
    """Probabilidad de que el usuario deje de ahorrar en 60 días. **Solo sugiere** un recordatorio:
    nunca mueve dinero, cambia el perfil ni cobra. Respeta el consentimiento `alertas_ahorro`."""
    return servicio.riesgo_abandono(usuario_id, simular_inactivo)


@v1.get("/fiduciario/pronostico-flujos", dependencies=OPERADOR, response_model=E.PronosticoOut, tags=["IA predictiva"],
        responses={503: {"model": E.Error}})
def pronostico_flujos():
    """Pronóstico de flujos netos por fideicomiso (mañana y 7 días) para planificar los lotes."""
    return servicio.pronostico_flujos()


# ---------- Privacidad y habeas data
@v1.put("/usuarios/{usuario_id}/consentimiento", dependencies=TITULAR, response_model=E.ConsentimientoOut, tags=["Privacidad"],
        responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def consentimiento(usuario_id: str, datos: E.ConsentimientoIn):
    """Otorga o retira, en cualquier momento, consentimientos separados de los términos. Registra la
    versión de la política de privacidad aceptada."""
    return servicio.actualizar_consentimiento(usuario_id, datos.informes_agregados, datos.alertas_ahorro,
                                              datos.version_politica)


@v1.get("/usuarios/{usuario_id}/datos-personales", dependencies=TITULAR, response_model=E.DatosPersonalesOut, tags=["Privacidad"],
        responses={404: {"model": E.Error}})
def datos_personales(usuario_id: str, request: Request, ident: Identidad = Depends(titular)):
    """Derecho de acceso (Constitución art. 28): qué datos guardamos, para qué, con quién, cuánto tiempo,
    cómo se protegen y **quién los consultó**. Cada consulta queda en la bitácora. Si consulta un
    operador, email y cédula salen enmascarados y queda registrado como `ACCESO_OPERADOR_DATOS`."""
    r = servicio.datos_personales(usuario_id, quien=ident.quien)
    _auditar(request, usuario_id, "CONSULTA_DATOS_PERSONALES" if not ident.es_operador
             else "ACCESO_OPERADOR_DATOS", "repositorio_datos_personales")
    return r


@v1.patch("/usuarios/{usuario_id}/datos-personales", dependencies=TITULAR, response_model=E.DatosPersonalesOut, tags=["Privacidad"],
          responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def rectificar_datos_personales(usuario_id: str, datos: E.RectificacionIn, request: Request):
    """Derecho de rectificación (art. 28): nombre y email. Se vuelven a cifrar y queda el historial
    (fecha y campo, sin el valor anterior). La cédula requiere un nuevo KYC."""
    r = servicio.rectificar_datos(usuario_id, datos.nombre, datos.email)
    _auditar(request, usuario_id, "RECTIFICACION_DATOS", "repositorio_datos_personales")
    return r


@v1.get("/usuarios/{usuario_id}/datos-personales/exportar", dependencies=TITULAR, response_model=E.ExportacionOut,
        tags=["Privacidad"], responses={404: {"model": E.Error}})
def exportar_datos_personales(usuario_id: str, request: Request):
    """Portabilidad: descarga en JSON todos tus datos y el detalle de tus aportes y rescates."""
    r = servicio.exportar_datos(usuario_id)
    _auditar(request, usuario_id, "EXPORTACION_DATOS_PERSONALES", "repositorio_datos_personales")
    return JSONResponse(E.ExportacionOut(**r).model_dump(), headers={
        "Content-Disposition": f'attachment; filename="invierteya_datos_{usuario_id}.json"'})


@v1.delete("/usuarios/{usuario_id}/datos-personales", dependencies=TITULAR, response_model=E.SupresionOut, tags=["Privacidad"],
           responses={404: {"model": E.Error}})
def suprimir_datos_personales(usuario_id: str):
    """Derecho de supresión: anonimiza los datos de uso; conserva solo el registro contable (LC/FT)."""
    return servicio.suprimir_datos(usuario_id)


@v1.get("/fiduciario/informe-agregado", dependencies=OPERADOR, response_model=E.InformeAgregadoOut, tags=["Privacidad"])
def informe_agregado():
    """Capa Oro: saldo por perfil y fideicomiso de quienes consintieron; las celdas con < 10 personas
    se suprimen. Nunca se comparten ni venden datos individuales."""
    return servicio.informe_agregado()


# ---------- Cumplimiento (RegTech · S4): la IA solo alerta; decide el oficial de cumplimiento
@v1.get("/cumplimiento/alertas", dependencies=OPERADOR, response_model=list[E.AlertaOut], tags=["Cumplimiento"])
def alertas(estado: str | None = Query(None, pattern="^(PENDIENTE|DESCARTADA|ESCALADA)$")):
    """Cola de alertas AML (reglas de tipologías + Isolation Forest), de mayor a menor riesgo. El usuario
    aparece con su seudónimo; nunca se le informa de la alerta (prohibición de revelación)."""
    return servicio.alertas_aml(estado)


@v1.patch("/cumplimiento/alertas/{alerta_id}", dependencies=OPERADOR, response_model=E.AlertaOut, tags=["Cumplimiento"],
          responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def decidir_alerta(alerta_id: str, datos: E.DecisionAlertaIn, request: Request):
    """Decisión HUMANA con motivo obligatorio: `DESCARTAR` o `ESCALAR`. Escalar genera el borrador del
    reporte de actividad sospechosa para el banco fiduciario (sujeto obligado), que lo remite a la UNIF."""
    r = servicio.decidir_alerta(alerta_id, datos.decision, datos.motivo)
    _auditar(request, r["usuario_id"], f"DECISION_ALERTA_AML:{datos.decision}", "oficial_cumplimiento")
    return r


@v1.get("/cumplimiento/reportes/{reporte_id}", dependencies=OPERADOR, response_model=E.ReporteOut, tags=["Cumplimiento"],
        responses={404: {"model": E.Error}})
def reporte(reporte_id: str):
    """Borrador del reporte de actividad sospechosa (sellado con SHA-256)."""
    return servicio.reporte_sospechoso(reporte_id)


@v1.get("/cumplimiento/metricas", dependencies=OPERADOR, response_model=E.MetricasAmlOut, tags=["Cumplimiento"])
def metricas_aml():
    """Métricas del modelo AML (datos sintéticos) y conteo de alertas por estado."""
    return servicio.metricas_aml()


@v1.post("/cumplimiento/kyc/{usuario_id}/decision", dependencies=OPERADOR, response_model=E.KycOut, tags=["Cumplimiento"],
         responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def decidir_kyc(usuario_id: str, datos: E.DecisionKycIn, request: Request):
    """El oficial de cumplimiento del banco decide un KYC en `REVISION_MANUAL` (PEP o biometría dudosa)."""
    r = servicio.decidir_kyc(usuario_id, datos.decision, datos.motivo)
    _auditar(request, usuario_id, f"DECISION_KYC:{datos.decision}", "oficial_cumplimiento_banco")
    return r


@v1.post("/operaciones/rescreening", dependencies=OPERADOR, response_model=E.RescreeningOut, tags=["Cumplimiento"])
def rescreening(request: Request, demo_usuario_id: str | None = Query(
        None, description="Solo demo: agrega la cédula de este usuario a la lista ONU sintética antes del cribado")):
    """Re-cribado periódico contra las listas vigentes (lo ejecuta el job programado). Una coincidencia
    nueva NO congela fondos: abre una alerta y pasa el KYC a revisión manual."""
    r = servicio.rescreening(demo_usuario_id=demo_usuario_id)
    _auditar(request, None, "RESCREENING_LISTAS", "listas_sanciones")
    return r


@v1.post("/demo/actividad-sospechosa", dependencies=OPERADOR, response_model=E.ActividadSospechosaOut, tags=["Cumplimiento"],
         responses={404: {"model": E.Error}, 422: {"model": E.Error}})
def actividad_sospechosa(usuario_id: str, tipologia: E.Tipologia = "FRACCIONAMIENTO"):
    """Solo demo: genera operaciones SINTÉTICAS (no mueven dinero) que disparan la tipología pedida."""
    return servicio.simular_actividad_sospechosa(usuario_id, tipologia)


# ---------- Operaciones
@v1.post("/operaciones/cierre", dependencies=OPERADOR, tags=["Operaciones"])
def cierre(fecha: date | None = None, inyectar_descuadre: bool = False):
    """Job T+1: liquidación de la pasarela, abono a cada fideicomiso, conciliación en 3 niveles por
    fideicomiso y propuesta de órdenes por lote (InvierteYa propone, el fiduciario aprueba).
    `inyectar_descuadre=true` simula que la pasarela omite una transacción (para la demo)."""
    return servicio.cerrar_dia(fecha or date.today(), inyectar_descuadre)


@v1.get("/operaciones/monitoreo-modelos", dependencies=OPERADOR, response_model=E.MonitoreoModelosOut,
        tags=["Operaciones"])
def monitoreo_modelos(simular_drift: E.ModeloIA | None = Query(
        None, description="Demo: desplaza una variable de ese modelo para ver la ALERTA_DRIFT")):
    """Drift de datos (PSI por variable) y desempeño vs línea base de los 4 modelos (contrato S4 §8.2).
    Lo corre a diario el job programado. Una alerta abre revisión humana: **no se reentrena solo**."""
    from ia.monitoreo_modelos import monitorear
    return monitorear(simular_drift)


@v1.post("/operaciones/kms/rotar", dependencies=OPERADOR, response_model=E.RotacionLlavesOut, tags=["Operaciones"])
def rotar_llaves():
    """KMS SIMULADO: rota la llave maestra y re-envuelve las llaves de datos (los datos no se re-cifran)."""
    return servicio.rotar_llaves()


@v1.get("/operaciones/auditoria", dependencies=OPERADOR, tags=["Operaciones"])
def auditoria(usuario_id: str | None = None, limite: int = Query(50, ge=1, le=500)):
    """Bitácora inmutable (Res. SUDEBAN 001.21) y verificación de la cadena SHA-256."""
    return {"integra": bitacora.verificar_integridad(),
            "registros": bitacora.listar(usuario_id=usuario_id, limite=limite)}


@v1.post("/demo/forzar-escenario", dependencies=OPERADOR, tags=["Operaciones"])
def forzar(escenarios: list[str] = Query(..., description=(
        "APROBADA, 51, 05, 59, TIMEOUT, FALLA_CAPTURA, REVERSO_SIN_RESPUESTA")),
           reemplazar: bool = Query(False, description="Vacía la cola antes de agregar los escenarios")):
    """Solo para la demo: fuerza el resultado de las próximas operaciones de la pasarela."""
    if reemplazar:
        servicio.pasarela.forzados.clear()
    servicio.pasarela.forzar(*escenarios)
    return {"forzados": servicio.pasarela.forzados}


@v1.post("/demo/reiniciar", dependencies=OPERADOR, tags=["Operaciones"])
def reiniciar_demo():
    """Solo para la demo: borra usuarios, aportes, cierres y escenarios forzados (todo vive en memoria)."""
    global servicio
    servicio = InvierteYa()
    return {"reiniciado": True}


# ------------------------------------------------------------------ Banco fiduciario simulado
banco = APIRouter(prefix="/fiduciario/v1", tags=["Banco fiduciario simulado"])


@banco.get("/fideicomisos", response_model=E.CatalogoBancoOut)
def catalogo_banco():
    """Catálogo que publica el banco fiduciario (simulado). InvierteYa lo cachea una vez al día."""
    return cat.catalogo_banco()


# ------------------------------------------------------------------ Pasarela simulada
psp = APIRouter(prefix="/pasarela/v1", tags=["Pasarela simulada"])


def _resp(r) -> E.RespuestaPasarela:
    return E.RespuestaPasarela(status=r.status, response_code=r.response_code,
                               authorization_id=r.authorization_id, auth_code=r.auth_code,
                               rrn=r.rrn, latencia_ms=r.latencia_ms, iso=r.iso)


@psp.post("/tokens", response_model=E.TokenOut, status_code=201)
def tokenizar(datos: E.TokenIn):
    """Formulario/SDK de la pasarela: recibe el PAN (solo de PRUEBA) o el teléfono de Pago Móvil
    (sintético) y devuelve un token."""
    return E.TokenOut(token=servicio.pasarela.tokenizar(datos.pan))


@psp.post("/authorizations", response_model=E.RespuestaPasarela)
def autorizar(d: E.AutorizacionIn):
    """ISO 8583 0100/0110 hacia adquirente, suiche y emisor."""
    return _resp(servicio.pasarela.autorizar(d.token, d.amount, d.reference))


@psp.post("/captures", response_model=E.RespuestaPasarela)
def capturar(d: E.CapturaIn):
    """ISO 8583 0220/0230."""
    return _resp(servicio.pasarela.capturar(d.authorization_id, d.amount))


@psp.post("/reversals", response_model=E.RespuestaPasarela)
def reversar(d: E.ReversoIn):
    """ISO 8583 0400/0410 con campo 90; si no hay respuesta, aviso 0420 y repeticiones 0421."""
    return _resp(servicio.pasarela.reversar(d.original_reference, d.reason))


@psp.post("/refunds", response_model=E.RespuestaPasarela)
def devolver(d: E.DevolucionIn):
    """Devolución de un cobro ya capturado (cobros huérfanos detectados en conciliación)."""
    return _resp(servicio.pasarela.devolver(d.authorization_id))


@psp.get("/settlements/{fecha}")
def liquidacion(fecha: date):
    """Archivo de liquidación diario (insumo del nivel 1 de conciliación)."""
    return servicio.pasarela.liquidacion(fecha)


# ------------------------------------------------------------------ Salud (sin token · S4 §8.1)
@app.get("/salud", response_model=E.SaludOut, tags=["Salud"])
def salud_vivo():
    """*Liveness*: el proceso responde (si falla, el orquestador reinicia el contenedor)."""
    return salud.vivo()


@app.get("/salud/listo", response_model=E.ListoOut, tags=["Salud"], responses={503: {"model": E.ListoOut}})
def salud_listo():
    """*Readiness*: catálogo, KMS, bitácora íntegra y modelos (sin modelos = degradado a reglas, sigue listo)."""
    ok, cuerpo = salud.listo(servicio, bitacora)
    return cuerpo if ok else JSONResponse(status_code=503, content=cuerpo)


# ------------------------------------------------------------------ Público (sin token)
@publico.get("/privacidad/politica", response_model=E.PoliticaOut, tags=["Privacidad"])
def politica_privacidad():
    """Política de privacidad vigente (versionada). Se registra qué versión acepta cada usuario."""
    return servicio.politica_privacidad()


app.include_router(publico)
app.include_router(v1)
app.include_router(banco)
app.include_router(psp)


# ------------------------------------------------------------------ Front-end (React)
# `cd frontend && npm run build` genera frontend/dist; aquí se sirve en /app (un solo servidor para la demo).
FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND.is_dir():
    app.mount("/app", StaticFiles(directory=FRONTEND, html=True), name="frontend")


@app.get("/", include_in_schema=False)
def inicio():
    if FRONTEND.is_dir():
        return RedirectResponse("/app/")
    return {"servicio": "InvierteYa API (MVP · Sesión 4)", "docs": "/docs", "openapi": "/openapi.json",
            "app": "Compila el front-end: cd frontend && npm install && npm run build"}
