import { animate, motion, useMotionValue, useTransform } from 'motion/react'
import {
  AlertTriangle, BrainCircuit, Check, Cpu, HelpCircle, TrendingDown, TrendingUp, UserCheck,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useApp } from '../estado'
import { api, type Perfil as TPerfil, type Revision } from '../lib/api'
import { PORTAFOLIOS } from '../lib/datos'
import { useLlamada } from '../lib/useLlamada'
import {
  aparecer, BarraComposicion, Boton, Encabezado, Hoja, MensajeError, Plantilla, TarjetaTutor,
} from '../components/ui'

const MOTIVOS = [
  'Creo que mi tolerancia al riesgo es menor',
  'Creo que mi tolerancia al riesgo es mayor',
  'Una respuesta fue mal interpretada',
  'Quiero hablar con un asesor antes de invertir',
]

/** Medidor semicircular del puntaje con las zonas de cada perfil. */
function Medidor({ puntaje, maximo, color }: { puntaje: number; maximo: number; color: string }) {
  const valor = useMotionValue(0)
  const angulo = useTransform(valor, v => -90 + (v / maximo) * 180)
  const texto = useTransform(valor, v => v.toFixed(1).replace('.', ','))
  useEffect(() => {
    const c = animate(valor, puntaje, { duration: 1.1, ease: [0.2, 0.8, 0.2, 1], delay: 0.3 })
    return c.stop
  }, [puntaje, valor])

  const arco = (desde: number, hasta: number) => {
    const p = (v: number) => {
      const a = Math.PI - (v / maximo) * Math.PI
      return [100 + 80 * Math.cos(a), 100 - 80 * Math.sin(a)]
    }
    const [x1, y1] = p(desde), [x2, y2] = p(hasta)
    return `M ${x1} ${y1} A 80 80 0 0 1 ${x2} ${y2}`
  }
  const zonas = [[0, 6.8, 'var(--color-conservador)'], [7.2, 12.8, 'var(--color-moderado)'], [13.2, maximo, 'var(--color-agresivo)']] as const

  return (
    <div className="relative mx-auto w-56">
      <svg viewBox="0 0 200 112" className="w-full">
        {zonas.map(([d, h, c]) => (
          <path key={c} d={arco(d, h)} fill="none" stroke={c} strokeOpacity={0.22} strokeWidth="14" strokeLinecap="round" />
        ))}
        <motion.g style={{ rotate: angulo, originX: 0.5, originY: 1 }}>
          <line x1="100" y1="100" x2="100" y2="34" stroke={color} strokeWidth="5" strokeLinecap="round" />
        </motion.g>
        <circle cx="100" cy="100" r={9} fill={color} />
        <circle cx="100" cy="100" r={4} fill="white" />
      </svg>
      <p className="mt-1 text-center text-sm text-suave">
        Puntaje <motion.span className="cifra font-bold text-tinta">{texto}</motion.span> de {maximo}
      </p>
    </div>
  )
}

const pct = (v: number) => `${Math.round(v * 100)}%`

/** Confianza del modelo frente al umbral de revisión humana (60%). */
function ConfianzaModelo({ probabilidades, asignado, revision }: {
  probabilidades: Record<string, number>; asignado: TPerfil; revision: boolean
}) {
  const orden: TPerfil[] = ['CONSERVADOR', 'MODERADO', 'AGRESIVO']
  return (
    <div className="space-y-3">
      <div className="flex items-baseline justify-between">
        <p className="flex items-center gap-1.5 text-sm font-semibold"><BrainCircuit className="size-4 text-marca" /> Confianza del modelo</p>
        <p className="cifra text-2xl font-extrabold">{pct(probabilidades[asignado] ?? 0)}</p>
      </div>
      <ul className="space-y-2">
        {orden.map((k, i) => {
          const v = probabilidades[k] ?? 0
          return (
            <li key={k} className="grid grid-cols-[88px_1fr_40px] items-center gap-2 text-xs" title={`${PORTAFOLIOS[k].nombre}: ${pct(v)}`}>
              <span className={k === asignado ? 'font-bold' : 'text-suave'}>{PORTAFOLIOS[k].nombre}</span>
              <span className="relative h-2.5 rounded-full bg-fondo">
                <motion.span className="absolute inset-y-0 left-0 rounded-full"
                  style={{ background: PORTAFOLIOS[k].color, opacity: k === asignado ? 1 : 0.45 }}
                  initial={{ width: 0 }} animate={{ width: `${Math.max(v * 100, 1)}%` }}
                  transition={{ delay: 0.3 + i * 0.1, duration: 0.6, ease: 'easeOut' }} />
                <span className="absolute -inset-y-1 w-px bg-tinta/40" style={{ left: '60%' }} />
              </span>
              <span className="cifra text-right font-semibold">{pct(v)}</span>
            </li>
          )
        })}
      </ul>
      <p className="text-[11px] text-suave">La línea marca el 60%: por debajo, un asesor revisa el perfil.</p>
      {revision && (
        <p className="flex items-center gap-1.5 rounded-xl bg-conservador-suave px-3 py-2 text-xs font-semibold text-conservador">
          <UserCheck className="size-4" /> Un asesor revisará tu perfil
        </p>
      )}
    </div>
  )
}

function Factores({ suben, moderan, explicacion }: { suben: string[]; moderan: string[]; explicacion: string }) {
  const grupos = [
    { titulo: 'Suben tu tolerancia', items: suben, icono: TrendingUp, clase: 'bg-marca-suave text-marca' },
    { titulo: 'La moderan', items: moderan, icono: TrendingDown, clase: 'bg-aviso-suave text-aviso' },
  ].filter(g => g.items.length)
  return (
    <motion.section {...aparecer(3)} className="space-y-4 rounded-3xl bg-superficie p-5 shadow-tarjeta">
      <h2 className="font-bold">¿Por qué este perfil?</h2>
      <p className="text-[15px] leading-relaxed text-suave">{explicacion}</p>
      {grupos.map(({ titulo, items, icono: Icono, clase }) => (
        <div key={titulo} className="space-y-2">
          <p className="text-xs font-bold tracking-wide text-suave uppercase">{titulo}</p>
          <ul className="space-y-2">
            {items.map(t => (
              <li key={t} className="flex items-center gap-2.5 text-[15px]">
                <span className={`grid size-7 shrink-0 place-items-center rounded-lg ${clase}`}><Icono className="size-4" /></span>
                {t}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </motion.section>
  )
}

export default function Perfil() {
  const { estado, ir, actualizar } = useApp()
  const { error, ejecutar } = useLlamada()
  const [abrirRevision, setAbrirRevision] = useState(false)
  const [motivo, setMotivo] = useState<string | null>(null)
  const [revision, setRevision] = useState<Revision | null>(estado.revision ?? null)
  const cargado = useRef(false)
  const r = estado.perfil!
  const p = PORTAFOLIOS[r.perfil]
  const Icono = p.icono
  const recomendado = estado.catalogo?.fideicomisos.find(f => f.id === r.fideicomiso_recomendado)

  useEffect(() => {
    if (cargado.current || estado.catalogo) return
    cargado.current = true
    ejecutar(() => api.catalogo(estado.usuario!.usuario_id)).then(c => {
      if (c) actualizar({ catalogo: c })
      else cargado.current = false
    })
  }, [ejecutar, actualizar, estado.catalogo, estado.usuario])

  async function pedirRevision() {
    if (!motivo) return
    const res = await ejecutar(() => api.revisionPerfil(estado.usuario!.usuario_id, motivo))
    if (res) {
      setRevision(res)
      actualizar({ revision: res })
      setAbrirRevision(false)
    }
  }

  return (
    <Plantilla
      encabezado={<Encabezado pasoActual={2} totalPasos={3} />}
      pie={<>
        <MensajeError mensaje={error} />
        <Boton onClick={() => ir('portafolio')}>Ir a mi portafolio</Boton>
        <Boton variante="secundario" onClick={() => {
          actualizar({ origenExploracion: 'onboarding' })
          ir('explorar')
        }}>Seguir guía (opcional)</Boton>
      </>}
    >
      <div className="space-y-6 pt-2 @3xl:grid @3xl:grid-cols-[0.9fr_1.1fr] @3xl:items-start @3xl:gap-8 @3xl:space-y-0">
        <div className="space-y-6 @3xl:sticky @3xl:top-0 @3xl:rounded-3xl @3xl:bg-superficie @3xl:p-6 @3xl:shadow-tarjeta">
          <div className="text-center">
            <motion.div initial={{ scale: 0, rotate: -20 }} animate={{ scale: 1, rotate: 0 }}
              transition={{ type: 'spring', stiffness: 260, damping: 16 }}
              className="mx-auto grid size-16 place-items-center rounded-3xl"
              style={{ background: p.suave, color: p.color }}>
              <Icono className="size-8" />
            </motion.div>
            <motion.p {...aparecer(1)} className="mt-4 text-sm font-semibold text-suave">Tu perfil es</motion.p>
            <motion.h1 {...aparecer(2)} className="text-4xl font-extrabold tracking-tight" style={{ color: p.color }}>
              {p.nombre}
            </motion.h1>
            <motion.p {...aparecer(3)} className="text-sm font-medium text-suave">{p.lema}</motion.p>
          </div>
          <motion.div {...aparecer(3)}>
            {r.probabilidades
              ? <ConfianzaModelo probabilidades={r.probabilidades} asignado={r.perfil} revision={r.revision_humana} />
              : <Medidor puntaje={r.puntaje} maximo={r.puntaje_maximo} color={p.color} />}
          </motion.div>
          <p className="hidden items-center justify-center gap-1.5 text-xs text-suave @3xl:flex">
            <Cpu className="size-3.5" /> {r.motor}
          </p>
        </div>

        <div className="space-y-6">
          <motion.div {...aparecer(2)} className="rounded-2xl border border-lima bg-lima-suave p-4 text-sm leading-relaxed">
            <p className="flex items-start gap-2 font-semibold text-marca-fuerte">
              <HelpCircle className="mt-0.5 size-4 shrink-0" />
              Esta sugerencia la hace un modelo automático; tú decides y un asesor puede revisarla.
            </p>
            {r.aviso_transparencia && <p className="mt-2 text-suave">{r.aviso_transparencia}</p>}
          </motion.div>

          <Factores suben={r.factores_suben} moderan={r.factores_moderan} explicacion={r.explicacion} />

          {r.que_cambiaria.length > 0 && (
            <motion.section {...aparecer(4)} className="space-y-2 rounded-3xl bg-superficie p-5 shadow-tarjeta">
              <h2 className="font-bold">¿Qué respuesta cambiaría tu perfil?</h2>
              {r.que_cambiaria.map(t => (
                <p key={t} className="flex gap-2 text-sm text-suave"><Check className="mt-0.5 size-4 shrink-0 text-marca" />{t}</p>
              ))}
            </motion.section>
          )}

          {r.avisos.map(a => (
            <motion.div key={a} {...aparecer(5)} className="flex gap-2 rounded-2xl bg-aviso-suave p-3 text-sm text-aviso">
              <AlertTriangle className="mt-0.5 size-4 shrink-0" />{a}
            </motion.div>
          ))}

          {recomendado && (
            <motion.section {...aparecer(5)} className="space-y-4 rounded-3xl bg-superficie p-5 shadow-tarjeta">
              <div className="flex items-baseline justify-between">
                <h2 className="font-bold">Portafolio sugerido</h2>
                <span className="text-sm text-suave">{recomendado.nombre}</span>
              </div>
              <BarraComposicion composicion={recomendado.composicion} />
              <p className="text-[11px] text-suave">{r.nota_rendimiento}</p>
            </motion.section>
          )}

          <motion.section {...aparecer(5)} className="rounded-2xl bg-marca-suave p-4 text-sm">
            <p className="flex items-center gap-2 font-bold text-marca-fuerte"><Check className="size-4" /> Lo obligatorio ya terminó.</p>
            <p className="mt-1 text-suave">Ahora puedes abrir tu portafolio o seguir una guía opcional para explorar, contratar y aportar.</p>
          </motion.section>

          <TarjetaTutor leccion={r.leccion} retraso={0.6} />

          <Boton variante="secundario" onClick={() => setAbrirRevision(true)} icono={<UserCheck className="size-5" />}>
            No estoy de acuerdo con mi perfil
          </Boton>
          {revision && (
            <p className="rounded-2xl bg-conservador-suave p-3 text-center text-sm font-semibold text-conservador">
              {revision.mensaje}
            </p>
          )}
        </div>
      </div>

      <Hoja abierta={abrirRevision} onCerrar={() => setAbrirRevision(false)} titulo="Revisión humana">
        <div className="space-y-4">
          <p className="text-sm text-suave">Un asesor revisará tu caso. Ningún modelo cambiará tu perfil por sí solo.</p>
          <div className="space-y-2">
            {MOTIVOS.map(m => (
              <button key={m} type="button" onClick={() => setMotivo(m)}
                className={`w-full rounded-2xl border-2 p-3 text-left text-sm font-semibold transition ${
                  motivo === m ? 'border-marca bg-marca-suave' : 'border-borde hover:border-marca/40'}`}>
                {m}
              </button>
            ))}
          </div>
          <Boton onClick={pedirRevision} disabled={!motivo}>Enviar a revisión</Boton>
        </div>
      </Hoja>
    </Plantilla>
  )
}
