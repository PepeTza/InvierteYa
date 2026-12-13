// Cliente de la API S4 de InvierteYa (backend FastAPI) y de la pasarela SIMULADA.
// Autenticación SIMULADA (contrato S4 §2): el registro devuelve un token PROPIO del usuario (utk_…)
// que solo da acceso a sus datos. Las vistas del operador (cumplimiento, cierre, demo) usan el token
// de operador. En producción serían OAuth2/JWT validados en el API Gateway.
// El front-end solo muestra lo que decide el backend: las reglas de negocio viven en app/core/.

const TOKEN_OPERADOR = 'operador-demo'
const RUTAS_OPERADOR = ['/v1/operaciones', '/v1/cumplimiento', '/v1/demo', '/v1/fiduciario']
let tokenUsuario: string | null = null

/** Lo fija el estado de la app al registrarse o al recargar la página. */
export function fijarTokenUsuario(token: string | null | undefined) { tokenUsuario = token ?? null }

function tokenPara(ruta: string) {
  return RUTAS_OPERADOR.some(r => ruta.startsWith(r)) ? TOKEN_OPERADOR : tokenUsuario
}

export type Perfil = 'CONSERVADOR' | 'MODERADO' | 'AGRESIVO'
export type Etiqueta = 'RECOMENDADO' | 'COMPATIBLE' | 'POR_ENCIMA_DEL_PERFIL'
export type MedioPago = 'TARJETA' | 'PAGO_MOVIL' | 'TRANSFERENCIA'

export interface Leccion {
  id: string
  paso: string
  perfil: string
  nivel: string
  titulo: string
  texto: string
}

export interface Usuario {
  usuario_id: string
  nombre: string
  kyc_aprobado: boolean
  adhesion_firmada: boolean
  perfil: Perfil | null
  token_acceso?: string | null
}

export type EstadoKyc = 'PENDIENTE' | 'APROBADO' | 'REVISION_MANUAL' | 'RECHAZADO'

export interface Verificacion {
  fuente: string
  resultado: string
  puntaje: number | null
}

export interface KycOut {
  usuario_id: string
  kyc: EstadoKyc
  kyc_aprobado: boolean
  edad_kyc: number | null
  nivel_riesgo_lcft: 'BAJO' | 'MEDIO' | 'ALTO' | null
  verificado_contra: Verificacion[]
  recomendado_por: string | null
  decision_por: string | null
  motivos: string[]
  compartido_con_fiduciario: boolean
  proximo_cribado: string | null
}

export interface KycIn {
  cedula: string
  fecha_nacimiento: string
  selfie_token: string
}

export interface Fideicomiso {
  id: string
  nombre: string
  riesgo: number
  horizonte: string
  minimo_usd: number
  comision_anual_pct: number
  rescate_dias: string
  valor_unidad: string
  rendimiento_anual_simulado_pct: number
  composicion: Record<string, number>
  etiqueta: Etiqueta | null
  etiqueta_texto: string | null
  requiere_confirmacion_riesgo: boolean
  adhesion_firmada: boolean
}

export interface Catalogo {
  usuario_id: string | null
  perfil_usuario: Perfil | null
  riesgo_maximo_perfil: number | null
  nota_rendimiento: string
  actualizado_en: string | null
  fideicomisos: Fideicomiso[]
}

/** Tanda 1. `null` en dinero/emergencia = "Prefiero no decirlo" (tratamiento prudente). */
export interface CuestionarioS3 {
  tanda: 1 | 2
  edad?: number | null
  ahorro_mensual_rango: 1 | 2 | 3 | 4 | null
  horizonte_anios: 0.5 | 2 | 4 | 7
  objetivo: 'proteger' | 'crecer' | 'ganar_rapido'
  reaccion_caida_20: 'vender_todo' | 'esperar' | 'comprar_mas'
  emergencia_200: 'ahorros' | 'prestado' | 'no_podria' | null
  experiencia_tipo: 'ninguna' | 'ahorro_dolares' | 'caja_ahorro' | 'acciones'
  dependientes?: number | null
  quiz_aciertos?: 0 | 1 | 2 | null
}

export interface ResultadoPerfil {
  perfil: Perfil
  puntaje: number
  puntaje_maximo: number
  explicacion: string
  factores_suben: string[]
  factores_moderan: string[]
  avisos: string[]
  leccion: Leccion | null
  motor: string
  perfil_reglas: Perfil | null
  probabilidad: number | null
  probabilidades: Record<string, number> | null
  revision_humana: boolean
  tanda_completada: number
  campos_omitidos: string[]
  que_cambiaria: string[]
  aviso_transparencia: string | null
  nota_rendimiento: string | null
  fideicomiso_recomendado: string | null
}

export interface Revision {
  revision_id: string
  estado: 'PENDIENTE_ASESOR'
  perfil_actual: Perfil
  mensaje: string
}

export interface ResultadoAdhesion {
  usuario_id: string
  adhesion: string
  fideicomitente_y_beneficiario: boolean
  fideicomiso_id: string | null
  nombre_fideicomiso: string | null
  etiqueta: Etiqueta | null
  confirmacion_riesgo_extra: boolean
  sello_tiempo: string
  hash_adhesion: string
  algoritmo_hash: string
  version_contrato: string
  base_legal: string
  leccion: Leccion | null
}

export interface Distribucion {
  fideicomiso_id: string
  porcentaje: number
}

export interface Asignacion {
  fideicomiso_id: string
  nombre: string
  porcentaje: number
  monto: string
  unidades: string
  valor_unidad: string
}

export type EstadoAporte =
  | 'PENDIENTE' | 'AUTORIZADO' | 'CAPTURADO' | 'ASIGNADO' | 'RECHAZADO'
  | 'EN_REVERSO' | 'REVERSADO' | 'REVERSO_PENDIENTE'

export interface MensajeIso {
  mti: string
  campos: Record<string, string>
}

export interface Aporte {
  id: string
  usuario_id: string
  portafolio: string
  monto: string
  estado: EstadoAporte
  unidades: string | null
  mensaje: string | null
  leccion: Leccion | null
  rrn: string | null
  auth_code: string | null
  eventos: { estado: string; detalle: string }[]
  iso8583: MensajeIso[]
  latencia_total_ms: number | null
  duplicado: boolean
  registrado?: number
  medio_pago: MedioPago
  comision_aporte_pct: number
  recargo_medio_pago_pct: number
  comision_aporte_usd: string
  recargo_medio_pago_usd: string
  comision_total_usd: string
  monto_cobrado: string | null
  distribucion: Distribucion[]
  asignaciones: Asignacion[]
}

export interface FideicomisoPortafolio {
  fideicomiso_id: string
  nombre: string
  riesgo: number
  unidades: string
  valor_unidad: string
  saldo: string
  composicion: Record<string, number>
  comision_anual_pct: number
  aportes: number
  etiqueta: Etiqueta | null
}

export interface Portafolio {
  usuario_id: string
  portafolio: Perfil | null
  unidades: string
  valor_unidad: string
  saldo: string
  composicion: Record<string, number>
  aportes: number
  leccion: Leccion | null
  fideicomisos: FideicomisoPortafolio[]
  nota_rendimiento: string | null
}

export interface RiesgoAbandono {
  usuario_id: string
  probabilidad_abandono: number
  en_riesgo: boolean
  nivel_riesgo: 'BAJO' | 'MEDIO' | 'ALTO'
  umbral_alerta: number
  factores: string[]
  sugerencia_suave: string | null
  accion_permitida: 'SOLO_SUGERIR_RECORDATORIO'
  aviso_etico: string
  motor: string
  consentimiento_alertas: boolean
  datos_simulados: boolean
  variables: Record<string, unknown>
}

export interface Consentimiento {
  usuario_id: string
  consentimientos: Record<string, boolean>
  actualizado_en: string
  historial: Record<string, unknown>[]
  nota: string
}

export interface DatosPersonales {
  usuario_id: string
  suprimido: boolean
  datos_identificacion: Record<string, unknown>
  kyc_aprobado: boolean
  perfil: Perfil | null
  respuestas_cuestionario: Record<string, unknown> | null
  adhesiones: Record<string, unknown>[]
  aportes: Record<string, unknown>
  consentimientos: Record<string, boolean>
  historial_consentimientos: Record<string, unknown>[]
  revisiones_perfil: Record<string, unknown>[]
  finalidades: string[]
  destinatarios: Record<string, unknown>[]
  proteccion: Record<string, unknown>
  conservacion: string
  base_legal: string
  kyc: { estado: string; verificado_contra: string[]; decision_por: string | null } | null
  politica_privacidad: { version: string; aceptada_en: string } | null
  retencion: { categoria: string; plazo: string; base_legal: string; al_suprimir: string }[]
  historial_rectificaciones: { campo: string; cuando: string; [k: string]: unknown }[]
  accesos: { quien: string; cuando: string; motivo: string }[]
}

export interface Politica {
  version: string
  vigente_desde: string
  resumen: string[]
}

export interface Supresion {
  usuario_id: string
  estado: string
  seudonimo: string
  suprimido: string[]
  conservado: string[]
  motivo_conservacion: string
}

export type EstadoRescate = 'SOLICITADO' | 'VENTA_EJECUTADA' | 'LIQUIDADO'
export type DestinoRescate = 'PAGO_MOVIL' | 'TRANSFERENCIA'

export interface Rescate {
  id: string
  usuario_id: string
  fideicomiso_id: string
  nombre_fideicomiso: string
  estado: EstadoRescate
  unidades: string
  valor_unidad: string
  monto_bruto: string
  comision_rescate_usd: string
  monto_neto: string
  destino_tipo: DestinoRescate
  fecha_solicitud: string
  fecha_liquidacion: string
  dias_liquidacion: string
  mensaje: string
  leccion: Leccion | null
  eventos: { estado: string; detalle: string }[]
  duplicado: boolean
}

// ---------------------------------------------------------------- vista del oficial de cumplimiento
export type Tipologia = 'FRACCIONAMIENTO' | 'VELOCIDAD' | 'PASS_THROUGH' | 'MULTIPLES_MEDIOS' | 'INCOHERENTE_PERFIL'

export interface AlertaAml {
  alerta_id: string
  usuario_id: string
  seudonimo: string
  score: number
  nivel: 'BAJO' | 'MEDIO' | 'ALTO'
  score_reglas: number
  score_modelo: number | null
  tipologias: { codigo: string; descripcion: string }[]
  explicacion: string[]
  operaciones: string[]
  estado: 'PENDIENTE' | 'DESCARTADA' | 'ESCALADA'
  creada_en: string
  actualizada_en: string | null
  motor: string
  accion_permitida: 'SOLO_ALERTAR'
  decision: { decision: string; motivo: string; analista: string; [k: string]: unknown } | null
  reporte_id: string | null
}

export interface ReporteSospechoso {
  reporte_id: string
  estado: string
  destinatario: string
  alerta_id: string
  seudonimo: string
  hechos: string[]
  tipologias: string[]
  operaciones: Record<string, unknown>[]
  score: number
  nivel: string
  analista: string
  motivo_analista: string
  decidido_en: string
  hash_reporte: string
  aviso: string
}

export interface MetricasAml {
  modelo: { version?: string; recall?: number; tasa_falsos_positivos?: number; auc?: number; [k: string]: unknown } | null
  modelo_disponible: boolean
  operaciones_evaluadas: number
  alertas_por_estado: Record<string, number>
  alertas_por_1000_operaciones: number
  umbrales: Record<string, number>
}

export interface MonitoreoModelos {
  fecha: string
  modelos: {
    modelo: string; psi_max: number | null; variable_psi_max: string | null; metrica: string | null
    valor: number | null; base: number | null; estado: string; ventana_actual: string | null
  }[]
  umbrales: Record<string, unknown>
  simulado: string | null
  nota: string
}

export interface ExcepcionConciliacion {
  tipo: string
  [k: string]: unknown
}

export interface NivelConciliacion {
  nivel: number
  cuadra: boolean
  excepciones: ExcepcionConciliacion[]
}

export interface ResultadoCierre {
  fecha: string
  conciliado: boolean
  niveles: NivelConciliacion[]
  excepciones: ExcepcionConciliacion[]
  propuesta_ordenes: { fideicomiso_id: string; instrumento: string; monto_centavos: number }[]
  batch: { aprobada: boolean; ordenes?: number; motivo?: string; nota: string }
  ya_cerrado: boolean
  ordenes_venta?: { fideicomiso_id: string; instrumento: string; monto_centavos: number }[]
  rescates_liquidados?: string[]
  rescates_por_pagar_centavos?: number
}

export class ErrorApi extends Error {
  codigo: string
  status: number
  constructor(status: number, codigo: string, mensaje: string) {
    super(mensaje)
    this.status = status
    this.codigo = codigo
  }
}

async function llamar<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  let resp: Response
  try {
    resp = await fetch(ruta, {
      ...opciones,
      headers: {
        'Content-Type': 'application/json',
        ...(tokenPara(ruta) ? { Authorization: `Bearer ${tokenPara(ruta)}` } : {}),
        ...opciones.headers,
      },
    })
  } catch {
    throw new ErrorApi(0, 'SIN_CONEXION',
      'No hay conexión con el servidor de InvierteYa. ¿Está corriendo uvicorn?')
  }
  const cuerpo = await resp.json().catch(() => null)
  if (!resp.ok) {
    const codigo = cuerpo?.codigo ?? `HTTP_${resp.status}`
    let mensaje = cuerpo?.mensaje ?? 'Ocurrió un error inesperado.'
    if (Array.isArray(cuerpo?.detail)) mensaje = 'Revisa los datos ingresados.'
    else if (typeof cuerpo?.detail === 'string') mensaje = cuerpo.detail
    throw new ErrorApi(resp.status, codigo, mensaje)
  }
  return cuerpo as T
}

const post = <T>(ruta: string, cuerpo?: unknown, headers?: HeadersInit) =>
  llamar<T>(ruta, { method: 'POST', body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo), headers })

export const api = {
  registrar: (nombre: string, email: string) => post<Usuario>('/v1/usuarios', { nombre, email }),
  kyc: (id: string, datos: KycIn) => post<KycOut>(`/v1/usuarios/${id}/kyc`, datos),
  catalogo: (usuarioId?: string, riesgoMax?: number) => {
    const parametros = new URLSearchParams()
    if (usuarioId) parametros.set('usuario_id', usuarioId)
    if (riesgoMax) parametros.set('riesgo_max', String(riesgoMax))
    const sufijo = parametros.size ? `?${parametros}` : ''
    return llamar<Catalogo>(`/v1/fideicomisos${sufijo}`)
  },
  perfilS3: (id: string, respuestas: CuestionarioS3) =>
    post<ResultadoPerfil>(`/v1/usuarios/${id}/perfil`, respuestas),
  tanda2: (id: string, dependientes: number | null, quizAciertos: 0 | 1 | 2 | null) =>
    llamar<ResultadoPerfil>(`/v1/usuarios/${id}/perfil/tanda2`, {
      method: 'PATCH', body: JSON.stringify({ dependientes, quiz_aciertos: quizAciertos }),
    }),
  revisionPerfil: (id: string, motivo: string) =>
    post<Revision>(`/v1/usuarios/${id}/perfil/revision`, { motivo }),
  adhesion: (id: string, fideicomisoId: string, confirmacionRiesgoExtra: boolean) =>
    post<ResultadoAdhesion>(`/v1/usuarios/${id}/adhesion`, {
      acepta: true, fideicomiso_id: fideicomisoId,
      confirmacion_riesgo_extra: confirmacionRiesgoExtra,
    }),
  aportar: (usuarioId: string, monto: number, tokenTarjeta: string, clave: string,
    distribucion: Distribucion[], medioPago: MedioPago) =>
    post<Aporte>('/v1/aportes', {
      usuario_id: usuarioId, monto, token_tarjeta: tokenTarjeta,
      medio_pago: medioPago, distribucion,
    }, { 'Idempotency-Key': clave }),
  portafolio: (id: string) => llamar<Portafolio>(`/v1/usuarios/${id}/portafolio`),
  riesgoAbandono: (id: string, simularInactivo = false) =>
    llamar<RiesgoAbandono>(`/v1/usuarios/${id}/riesgo-abandono?simular_inactivo=${simularInactivo}`),
  consentimiento: (id: string, datos: { informes_agregados: boolean; alertas_ahorro: boolean }) =>
    llamar<Consentimiento>(`/v1/usuarios/${id}/consentimiento`, {
      method: 'PUT', body: JSON.stringify(datos),
    }),
  datosPersonales: (id: string) => llamar<DatosPersonales>(`/v1/usuarios/${id}/datos-personales`),
  rectificar: (id: string, cambios: { nombre?: string; email?: string }) =>
    llamar<DatosPersonales>(`/v1/usuarios/${id}/datos-personales`, { method: 'PATCH', body: JSON.stringify(cambios) }),
  exportar: (id: string) => llamar<Record<string, unknown>>(`/v1/usuarios/${id}/datos-personales/exportar`),
  suprimirDatos: (id: string) => llamar<Supresion>(`/v1/usuarios/${id}/datos-personales`, { method: 'DELETE' }),
  politica: () => llamar<Politica>('/v1/privacidad/politica'),
  // Rescate de unidades (S4 · contrato §5): unidades O monto, nunca ambos.
  rescatar: (usuarioId: string, fideicomisoId: string, cantidad: { unidades?: string; monto?: string },
    destino: DestinoRescate, tokenDestino: string, clave: string) =>
    post<Rescate>('/v1/rescates', {
      usuario_id: usuarioId, fideicomiso_id: fideicomisoId, ...cantidad,
      destino: { tipo: destino, token_destino: tokenDestino },
    }, { 'Idempotency-Key': clave }),
  rescates: (id: string) => llamar<Rescate[]>(`/v1/usuarios/${id}/rescates`),
  // ---- operador (oficial de cumplimiento del banco fiduciario) ----
  alertas: (estado?: AlertaAml['estado']) =>
    llamar<AlertaAml[]>(`/v1/cumplimiento/alertas${estado ? `?estado=${estado}` : ''}`),
  decidirAlerta: (alertaId: string, decision: 'DESCARTAR' | 'ESCALAR', motivo: string) =>
    llamar<AlertaAml>(`/v1/cumplimiento/alertas/${alertaId}`, {
      method: 'PATCH', body: JSON.stringify({ decision, motivo }),
    }),
  reporte: (reporteId: string) => llamar<ReporteSospechoso>(`/v1/cumplimiento/reportes/${reporteId}`),
  metricasAml: () => llamar<MetricasAml>('/v1/cumplimiento/metricas'),
  decidirKyc: (usuarioId: string, decision: 'APROBAR' | 'RECHAZAR', motivo: string) =>
    post<KycOut>(`/v1/cumplimiento/kyc/${usuarioId}/decision`, { decision, motivo }),
  rescreening: (demoUsuarioId?: string) =>
    post<{ usuarios_revisados: number; nuevas_coincidencias: number; pasaron_a_revision: string[] }>(
      `/v1/operaciones/rescreening${demoUsuarioId ? `?demo_usuario_id=${demoUsuarioId}` : ''}`),
  actividadSospechosa: (usuarioId: string, tipologia: Tipologia) =>
    post<{ alerta_id: string | null; operaciones_sinteticas: number; nota: string }>(
      `/v1/demo/actividad-sospechosa?usuario_id=${usuarioId}&tipologia=${tipologia}`),
  monitoreoModelos: (simularDrift?: string) =>
    llamar<MonitoreoModelos>(`/v1/operaciones/monitoreo-modelos${simularDrift ? `?simular_drift=${simularDrift}` : ''}`),
  leccion: (paso: string, perfil: Perfil, conocimiento: number) =>
    llamar<Leccion | null>(`/v1/lecciones?paso=${paso}&perfil=${perfil}&conocimiento=${conocimiento}`),
  // reemplazar=true: cada clic define el PRÓXIMO pago (no se acumula una cola).
  forzar: (escenarios: readonly string[]) =>
    post<{ forzados: string[] }>(`/v1/demo/forzar-escenario?reemplazar=true&${
      escenarios.map(e => `escenarios=${encodeURIComponent(e)}`).join('&')}`),
  reiniciarDemo: () => post<{ reiniciado: boolean }>('/v1/demo/reiniciar'),
  cierre: (inyectarDescuadre: boolean) =>
    post<ResultadoCierre>(`/v1/operaciones/cierre?inyectar_descuadre=${inyectarDescuadre}`),
  // Esto lo expone la PASARELA (su formulario/SDK), no InvierteYa: el PAN nunca llega a nuestro backend.
  tokenizar: (referencia: string) => post<{ token: string }>('/pasarela/v1/tokens', { pan: referencia }),
}
