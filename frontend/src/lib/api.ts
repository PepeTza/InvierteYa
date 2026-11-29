// Cliente de la API S3 de InvierteYa (backend FastAPI) y de la pasarela SIMULADA.
// Autenticación SIMULADA: Bearer demo-token (en producción sería OAuth2/JWT en el API Gateway).
// El front-end solo muestra lo que decide el backend: las reglas de negocio viven en app/core/.

const TOKEN_DEMO = 'demo-token'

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
}

export interface KycOut {
  usuario_id: string
  kyc: string
  compartido_con_fiduciario: boolean
  edad_kyc: number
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
  propuesta_ordenes: { portafolio: string; instrumento: string; monto_centavos: number }[]
  batch: { aprobada: boolean; ordenes?: number; motivo?: string; nota: string }
  ya_cerrado: boolean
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
        Authorization: `Bearer ${TOKEN_DEMO}`,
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
  kyc: (id: string, edad?: number) => post<KycOut>(`/v1/usuarios/${id}/kyc`, edad ? { edad } : undefined),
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
  suprimirDatos: (id: string) =>
    llamar<{ usuario_id: string; estado: string; seudonimo: string; suprimido: string[]; conservado: string[]; motivo_conservacion: string }>(
      `/v1/usuarios/${id}/datos-personales`, { method: 'DELETE' }),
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
