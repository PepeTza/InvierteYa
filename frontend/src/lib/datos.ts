import {
  Baby, BadgeCheck, Banknote, Briefcase, Clock, CreditCard, Flame, HeartHandshake,
  Hourglass, Landmark, Mountain, PiggyBank, Rocket, Shield, ShieldAlert, ShoppingCart,
  Sprout, TrendingDown, TrendingUp, UserRound, Users, Wallet, X, Check,
  type LucideIcon,
} from 'lucide-react'
import type { CuestionarioS3, Etiqueta, MedioPago } from './api'

// ------------------------------------------------------------------ formato
const dosDecimales = new Intl.NumberFormat('es-VE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
export const dinero = (n: number | string) => '$' + dosDecimales.format(Number(n))
export const unidades = (n: number | string) =>
  new Intl.NumberFormat('es-VE', { maximumFractionDigits: 4 }).format(Number(n))
const entero = new Intl.NumberFormat('es-VE')
export const numero = (n: number) => entero.format(n)

// ------------------------------------------------------------------ identidad visual de perfiles
// Solo se usa para color, ícono y lema. Los valores y composiciones vienen SIEMPRE de la API (catálogo S3).
export const PORTAFOLIOS: Record<string, {
  nombre: string; color: string; suave: string; icono: LucideIcon; lema: string
}> = {
  CONSERVADOR: {
    nombre: 'Conservador', icono: Shield, lema: 'Estabilidad primero',
    color: 'var(--color-conservador)', suave: 'var(--color-conservador-suave)',
  },
  MODERADO: {
    nombre: 'Moderado', icono: Mountain, lema: 'Equilibrio y crecimiento',
    color: 'var(--color-moderado)', suave: 'var(--color-moderado-suave)',
  },
  AGRESIVO: {
    nombre: 'Agresivo', icono: Rocket, lema: 'Máximo crecimiento',
    color: 'var(--color-agresivo)', suave: 'var(--color-agresivo-suave)',
  },
}

export const INSTRUMENTOS: Record<string, { nombre: string; color: string }> = {
  // Paleta validada: pasa banda de luminosidad, separación para daltonismo y piso de visión normal.
  renta_fija: { nombre: 'Renta fija', color: '#0f7a55' },
  fondos: { nombre: 'Fondos', color: '#2f8fd0' },
  acciones: { nombre: 'Acciones', color: '#9cbf2e' },
}

export const ETIQUETAS: Record<Etiqueta, { texto: string; clase: string; icono: LucideIcon }> = {
  RECOMENDADO: { texto: 'Recomendado para ti', clase: 'bg-marca-suave text-marca', icono: BadgeCheck },
  COMPATIBLE: { texto: 'Compatible', clase: 'bg-fondo text-suave', icono: Check },
  POR_ENCIMA_DEL_PERFIL: { texto: 'Por encima de tu perfil', clase: 'bg-aviso-suave text-aviso', icono: ShieldAlert },
}

export const colorRiesgo = (riesgo: number) =>
  riesgo <= 2 ? PORTAFOLIOS.CONSERVADOR.color : riesgo === 3 ? PORTAFOLIOS.MODERADO.color : PORTAFOLIOS.AGRESIVO.color

export const MEDIOS_PAGO: Record<MedioPago, {
  nombre: string; detalle: string; recargo: string; icono: LucideIcon
}> = {
  TARJETA: { nombre: 'Tarjeta', detalle: 'Pasarela aliada · tokenizada', recargo: '2% de recargo', icono: CreditCard },
  PAGO_MOVIL: { nombre: 'Pago Móvil', detalle: 'Canal incentivado · sin recargo', recargo: '0% de recargo', icono: Wallet },
  TRANSFERENCIA: { nombre: 'Transferencia', detalle: 'Cuenta bancaria · sin recargo', recargo: '0% de recargo', icono: Landmark },
}

// ------------------------------------------------------------------ cuestionario S3 (2 tandas)
export interface Opcion {
  valor: number | string | boolean | null
  etiqueta: string
  icono?: LucideIcon
}

export interface Pregunta {
  campo: keyof CuestionarioS3
  titulo: string
  porQue: string
  tipo: 'opciones'
  opciones: Opcion[]
  permiteOmitir?: boolean
  ilustracion?: 'caida'
}

export const PREGUNTAS_TANDA1: Pregunta[] = [
  {
    campo: 'ahorro_mensual_rango',
    tipo: 'opciones',
    titulo: '¿Cuánto podrías apartar al mes sin apretarte?',
    porQue: 'Nos ayuda a sugerir un aporte que no afecte tus gastos esenciales.',
    permiteOmitir: true,
    opciones: [
      { valor: 1, etiqueta: 'Entre $5 y $20', icono: PiggyBank },
      { valor: 2, etiqueta: 'Entre $20 y $50', icono: Wallet },
      { valor: 3, etiqueta: 'Entre $50 y $100', icono: Banknote },
      { valor: 4, etiqueta: 'Más de $100', icono: TrendingUp },
    ],
  },
  {
    campo: 'horizonte_anios',
    tipo: 'opciones',
    titulo: '¿Para cuándo quieres este dinero?',
    porQue: 'A más tiempo, más puede tolerar altibajos sin afectar tu meta.',
    opciones: [
      { valor: 0.5, etiqueta: 'Para un imprevisto', icono: Clock },
      { valor: 2, etiqueta: 'Una meta en 1 a 3 años', icono: Hourglass },
      { valor: 4, etiqueta: 'Algo grande en 5 años', icono: Sprout },
      { valor: 7, etiqueta: 'Mi futuro', icono: Mountain },
    ],
  },
  {
    campo: 'objetivo',
    tipo: 'opciones',
    titulo: '¿Qué esperas de tu inversión?',
    porQue: 'Diferencia cuidar tu dinero de buscar crecimiento.',
    opciones: [
      { valor: 'proteger', etiqueta: 'Que no pierda valor', icono: Shield },
      { valor: 'crecer', etiqueta: 'Que crezca con el tiempo', icono: TrendingUp },
      { valor: 'ganar_rapido', etiqueta: 'Ganar lo más posible, rápido', icono: Flame },
    ],
  },
  {
    campo: 'reaccion_caida_20',
    tipo: 'opciones',
    titulo: 'Si tus $100 bajan a $80, ¿qué harías?',
    porQue: 'Medimos tu comodidad con las caídas, no tus ganancias pasadas.',
    ilustracion: 'caida',
    opciones: [
      { valor: 'vender_todo', etiqueta: 'Vender todo', icono: TrendingDown },
      { valor: 'esperar', etiqueta: 'Esperar a que se recupere', icono: Hourglass },
      { valor: 'comprar_mas', etiqueta: 'Aprovechar y comprar más', icono: ShoppingCart },
    ],
  },
  {
    campo: 'emergencia_200',
    tipo: 'opciones',
    titulo: 'Si mañana tienes un gasto imprevisto de $200…',
    porQue: 'Sin un fondo de emergencia nunca sugerimos un perfil agresivo.',
    permiteOmitir: true,
    opciones: [
      { valor: 'ahorros', etiqueta: 'Lo saco de mis ahorros', icono: PiggyBank },
      { valor: 'prestado', etiqueta: 'Lo pido prestado', icono: Users },
      { valor: 'no_podria', etiqueta: 'No podría cubrirlo', icono: ShieldAlert },
    ],
  },
  {
    campo: 'experiencia_tipo',
    tipo: 'opciones',
    titulo: '¿Dónde has guardado dinero antes?',
    porQue: 'Tu experiencia ayuda a explicarte el resultado en lenguaje claro.',
    opciones: [
      { valor: 'ninguna', etiqueta: 'Todavía no he invertido', icono: Sprout },
      { valor: 'ahorro_dolares', etiqueta: 'Ahorro en dólares', icono: Banknote },
      { valor: 'caja_ahorro', etiqueta: 'Caja de ahorro', icono: Landmark },
      { valor: 'acciones', etiqueta: 'Acciones o fondos', icono: Briefcase },
    ],
  },
]

export interface PreguntaTanda2 {
  id: 'hogar' | 'quiz1' | 'quiz2'
  titulo: string
  porQue: string
  opciones: Opcion[]
}

export const PREGUNTAS_TANDA2: PreguntaTanda2[] = [
  {
    id: 'hogar',
    titulo: '¿Cuántas personas mantienes con tu ingreso?',
    porQue: 'Más responsabilidades reducen la tolerancia al riesgo.',
    opciones: [
      { valor: 0, etiqueta: 'Solo yo', icono: UserRound },
      { valor: 1, etiqueta: 'Una persona', icono: HeartHandshake },
      { valor: 2, etiqueta: 'Dos personas', icono: Users },
      { valor: 3, etiqueta: 'Tres o más', icono: Baby },
    ],
  },
  {
    id: 'quiz1',
    titulo: 'Si un fondo sube 10% en un mes, ¿seguirá subiendo siempre?',
    porQue: 'Es una pregunta amistosa, no un examen: adaptamos las lecciones a ti.',
    opciones: [
      { valor: false, etiqueta: 'No, puede bajar', icono: Check },
      { valor: true, etiqueta: 'Sí, siempre sube', icono: X },
    ],
  },
  {
    id: 'quiz2',
    titulo: 'Si necesitas el dinero en 6 meses, ¿qué conviene?',
    porQue: 'Con tu respuesta afinamos el horizonte y el nivel de riesgo.',
    opciones: [
      { valor: false, etiqueta: 'Algo estable y de bajo riesgo', icono: Shield },
      { valor: true, etiqueta: 'Algo que pueda crecer mucho', icono: Rocket },
    ],
  },
]

/** Caso de María (speech): 24 años del KYC, ~$30/mes, horizonte 1–3 años → Moderado. */
export const RESPUESTAS_MARIA_S3: CuestionarioS3 = {
  tanda: 1,
  ahorro_mensual_rango: 2,
  horizonte_anios: 2,
  objetivo: 'crecer',
  reaccion_caida_20: 'esperar',
  emergencia_200: 'ahorros',
  experiencia_tipo: 'ahorro_dolares',
  dependientes: null,
  quiz_aciertos: null,
}

export const CONOCIMIENTO_POR_QUIZ: Record<number, number> = { 0: 1, 1: 3, 2: 5 }

// ------------------------------------------------------------------ demo / ISO 8583
export const ESCENARIOS = [
  { id: 'APROBADA', etiqueta: 'Aprobada', detalle: '00', pasos: ['APROBADA'], ayuda: 'El banco aprueba el pago.' },
  { id: '51', etiqueta: 'Fondos insuficientes', detalle: '51', pasos: ['51'], ayuda: 'La cuenta no tiene saldo.' },
  { id: '05', etiqueta: 'No honrar', detalle: '05', pasos: ['05'], ayuda: 'El banco rechaza sin dar el motivo.' },
  { id: '59', etiqueta: 'Sospecha de fraude', detalle: '59', pasos: ['59'], ayuda: 'El banco cree que no es el titular.' },
  { id: 'TIMEOUT', etiqueta: 'Timeout → reverso', detalle: '30 s', pasos: ['TIMEOUT'], ayuda: 'El banco no responde a tiempo: InvierteYa reversa.' },
  { id: 'FALLA_CAPTURA', etiqueta: 'Falla en captura → reverso', detalle: '96', pasos: ['APROBADA', 'FALLA_CAPTURA'], ayuda: 'Se autoriza, pero el cobro falla: se reversa.' },
] as const

export const MTI: Record<string, string> = {
  '0100': 'Solicitud de autorización',
  '0110': 'Respuesta de autorización',
  '0220': 'Aviso de completación (captura)',
  '0230': 'Respuesta de completación',
  '0400': 'Solicitud de reverso',
  '0410': 'Respuesta de reverso',
  '0420': 'Aviso de reverso',
  '0421': 'Aviso de reverso (repetido)',
  '0500': 'Reconciliación',
  '0510': 'Respuesta de reconciliación',
}

export const CAMPOS_ISO: Record<string, string> = {
  '2': 'PAN (enmascarado)', '3': 'Código de proceso', '4': 'Monto', '7': 'Fecha/hora transmisión',
  '11': 'STAN (traza)', '37': 'RRN', '38': 'Código de autorización', '39': 'Código de respuesta',
  '41': 'Terminal', '42': 'Comercio', '49': 'Moneda', '74': 'Cantidad de créditos',
  '88': 'Monto total de créditos', '90': 'Datos originales',
}

export const TARJETAS_PRUEBA = [
  { pan: '4111111111111111', marca: 'Visa' },
  { pan: '5555555555554444', marca: 'Mastercard' },
]

/** Referencias 100% sintéticas para los medios sin tarjeta (nunca datos reales). */
export const REFERENCIAS_PAGO: Record<'PAGO_MOVIL' | 'TRANSFERENCIA', string> = {
  PAGO_MOVIL: '04241234567',
  TRANSFERENCIA: '0000000123456789',
}
