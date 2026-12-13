import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useIsPresent } from 'motion/react'
import {
  fijarTokenUsuario,
  type Aporte, type Catalogo, type Consentimiento, type CuestionarioS3, type Distribucion, type KycOut,
  type Leccion, type MedioPago, type ResultadoAdhesion, type ResultadoPerfil, type Revision, type Usuario,
} from './lib/api'

export type Pantalla =
  | 'bienvenida' | 'registro' | 'kyc' | 'cuestionario' | 'perfil'
  | 'explorar' | 'adhesion' | 'tarjeta' | 'aporte' | 'resultado'
  | 'portafolio' | 'tanda2' | 'privacidad' | 'rescate'

export const PASOS_REGISTRO: { pantallas: Pantalla[]; nombre: string }[] = [
  { pantallas: ['registro'], nombre: 'Cuenta' },
  { pantallas: ['kyc'], nombre: 'Identidad' },
  { pantallas: ['cuestionario', 'perfil'], nombre: 'Perfil' },
]

export const PASOS_EXTRA: { pantallas: Pantalla[]; nombre: string; detalle: string }[] = [
  { pantallas: ['explorar'], nombre: 'Explorar', detalle: 'Compara sin compromiso' },
  { pantallas: ['adhesion'], nombre: 'Contrato', detalle: 'Solo si decides invertir' },
  { pantallas: ['tarjeta', 'aporte', 'resultado'], nombre: 'Primer aporte', detalle: 'Paga y reparte tu inversión' },
]

export interface MedioPagoGuardado {
  token: string
  medio: MedioPago
  ultimos4: string
  marca: string
  tipo?: string
}

export interface AporteEnCurso {
  monto: number
  clave: string
  distribucion: Distribucion[]
  medioPago: MedioPago
}

export interface Estado {
  pantalla: Pantalla
  direccion: 1 | -1
  usuario?: Usuario
  kyc?: KycOut
  /** Panel de demo: identidad sintética para el próximo KYC (escenario aprobado, PEP, lista ONU…). */
  kycDemo?: { cedula: string; selfie: string; etiqueta: string }
  respuestas: Partial<CuestionarioS3>
  preguntaActual: number
  perfil?: ResultadoPerfil
  revision?: Revision
  catalogo?: Catalogo
  origenExploracion: 'onboarding' | 'portafolio'
  fideicomisoElegido?: string
  adhesion?: ResultadoAdhesion
  leccionAdhesion?: Leccion | null
  medioPago?: MedioPagoGuardado
  enCurso?: AporteEnCurso
  aportes: Aporte[]
  consentimientos?: Consentimiento
  simularInactivo: boolean
  aviso?: string
}

const INICIAL: Estado = {
  pantalla: 'bienvenida', direccion: 1, respuestas: {}, preguntaActual: 0,
  origenExploracion: 'onboarding', aportes: [], simularInactivo: false,
}
// v4 (S4): el usuario trae su propio token. Un estado v3 guardado no lo tiene y se descarta.
// El token vive solo en sessionStorage (se borra al cerrar la pestaña). Prototipo: en producción iría
// en una cookie HttpOnly emitida por el API Gateway.
const CLAVE = 'invierteya.estado.v4'

function leer(): Estado {
  try {
    const guardado = sessionStorage.getItem(CLAVE)
    const estado: Estado = guardado ? { ...INICIAL, ...JSON.parse(guardado) } : INICIAL
    fijarTokenUsuario(estado.usuario?.token_acceso)
    return estado
  } catch {
    return INICIAL
  }
}

interface Contexto {
  estado: Estado
  ir: (pantalla: Pantalla, direccion?: 1 | -1) => void
  actualizar: (cambios: Partial<Estado>) => void
  reiniciar: (aviso?: string) => void
}

const Ctx = createContext<Contexto | null>(null)

export function ProveedorEstado({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<Estado>(leer)

  useEffect(() => {
    try { sessionStorage.setItem(CLAVE, JSON.stringify(estado)) } catch { /* modo privado */ }
  }, [estado])
  useEffect(() => { fijarTokenUsuario(estado.usuario?.token_acceso) }, [estado.usuario])

  const ir = useCallback((pantalla: Pantalla, direccion: 1 | -1 = 1) =>
    setEstado(e => ({ ...e, pantalla, direccion })), [])
  const actualizar = useCallback((cambios: Partial<Estado>) => setEstado(e => ({ ...e, ...cambios })), [])
  const reiniciar = useCallback((aviso?: string) =>
    setEstado({ ...INICIAL, direccion: -1, aviso }), [])

  const valor = useMemo(() => ({ estado, ir, actualizar, reiniciar }), [estado, ir, actualizar, reiniciar])
  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>
}

export function useApp() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useApp fuera de ProveedorEstado')
  return ctx
}

/** Mientras una pantalla hace su animación de salida, sigue viendo el estado que tenía.
 *  Sin esto, al reiniciar la pantalla saliente (p. ej. Portafolio) leería un perfil ya borrado y fallaría. */
export function CongelarAlSalir({ children }: { children: ReactNode }) {
  const ctx = useApp()
  const presente = useIsPresent()
  const ultimo = useRef(ctx)
  if (presente) ultimo.current = ctx
  return <Ctx.Provider value={presente ? ctx : ultimo.current}>{children}</Ctx.Provider>
}

export const CLAVE_ESTADO = CLAVE
