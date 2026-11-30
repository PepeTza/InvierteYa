import { AnimatePresence, motion } from 'motion/react'
import { Check, ChevronDown, Loader2, TrendingDown } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useApp } from '../estado'
import { api, type CuestionarioS3 } from '../lib/api'
import { PREGUNTAS_TANDA1, type Opcion, type Pregunta } from '../lib/datos'
import { useLlamada } from '../lib/useLlamada'
import { Boton, Encabezado, MensajeError, cx } from '../components/ui'

const TOTAL = PREGUNTAS_TANDA1.length

function Opciones({ pregunta, valor, onElegir }: {
  pregunta: Pregunta; valor: unknown; onElegir: (opcion: Opcion) => void
}) {
  return (
    <div className="space-y-2.5 @2xl:grid @2xl:grid-cols-2 @2xl:gap-3 @2xl:space-y-0">
      {pregunta.opciones.map((opcion, i) => {
        const elegida = valor === opcion.valor
        const Icono = opcion.icono
        return (
          <motion.button key={String(opcion.valor)} type="button" onClick={() => onElegir(opcion)}
            initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.06 + i * 0.04 }} whileTap={{ scale: 0.98 }}
            aria-pressed={elegida}
            className={cx('flex w-full items-center gap-3 rounded-2xl border-2 bg-superficie p-4 text-left transition-colors',
              elegida ? 'border-marca bg-marca-suave' : 'border-transparent shadow-tarjeta hover:border-marca/30')}>
            {Icono && (
              <span className={cx('grid size-10 shrink-0 place-items-center rounded-xl transition-colors',
                elegida ? 'bg-marca text-white' : 'bg-fondo text-marca')}>
                <Icono className="size-5" />
              </span>
            )}
            <span className="flex-1 font-semibold">{opcion.etiqueta}</span>
            <span className={cx('grid size-6 place-items-center rounded-full border-2 transition-colors',
              elegida ? 'border-marca bg-marca text-white' : 'border-borde')}>
              {elegida && <Check className="size-3.5" strokeWidth={3} />}
            </span>
          </motion.button>
        )
      })}
      {pregunta.permiteOmitir && (
        <button type="button" onClick={() => onElegir({ valor: null, etiqueta: 'Prefiero no decirlo' })}
          aria-pressed={valor === null}
          className={cx('w-full rounded-2xl border border-dashed px-4 py-3 text-sm font-semibold transition',
            valor === null ? 'border-marca bg-marca-suave text-marca' : 'border-borde text-suave hover:border-marca hover:text-marca @2xl:col-span-2')}>
          Prefiero no decirlo
        </button>
      )}
    </div>
  )
}

/** Mini gráfico del enunciado situacional: $100 → $80. No promete rendimientos. */
function GraficoCaida() {
  return (
    <div className="rounded-2xl bg-fondo p-4 @2xl:max-w-sm">
      <p className="text-xs font-bold tracking-wide text-suave uppercase">Tu inversión, un mes difícil</p>
      <div className="mt-3 flex items-end justify-center gap-4">
        <div className="text-center">
          <motion.div className="w-16 rounded-t-xl bg-marca" initial={{ height: 0 }} animate={{ height: 80 }}
            transition={{ duration: 0.5, ease: 'easeOut' }} />
          <p className="cifra mt-1 text-sm font-bold">$100</p>
          <p className="text-[11px] text-suave">Hoy</p>
        </div>
        <TrendingDown className="mb-8 size-6 text-aviso" />
        <div className="text-center">
          <motion.div className="w-16 rounded-t-xl bg-aviso/70" initial={{ height: 0 }} animate={{ height: 64 }}
            transition={{ delay: 0.25, duration: 0.5, ease: 'easeOut' }} />
          <p className="cifra mt-1 text-sm font-bold">$80</p>
          <p className="text-[11px] text-suave">Un mes después</p>
        </div>
      </div>
      <p className="mt-2 text-center text-[11px] text-suave">Ejemplo ilustrativo, no una predicción.</p>
    </div>
  )
}

export default function Cuestionario() {
  const { estado, ir, actualizar } = useApp()
  const { cargando, error, ejecutar } = useLlamada()
  const { respuestas, preguntaActual: actual } = estado
  const [dir, setDir] = useState<1 | -1>(1)
  const [verPorQue, setVerPorQue] = useState(false)
  const enviado = useRef(false)
  const pregunta = PREGUNTAS_TANDA1[Math.min(actual, TOTAL - 1)]
  const campo = pregunta.campo
  const respondida = Object.prototype.hasOwnProperty.call(respuestas, campo)
  const valor = respondida ? respuestas[campo] : undefined

  async function enviar(r: Partial<CuestionarioS3>) {
    if (enviado.current || !estado.usuario) return
    enviado.current = true
    const cuerpo: CuestionarioS3 = {
      tanda: 1,
      ahorro_mensual_rango: r.ahorro_mensual_rango ?? null,
      horizonte_anios: r.horizonte_anios ?? 2,
      objetivo: r.objetivo ?? 'crecer',
      reaccion_caida_20: r.reaccion_caida_20 ?? 'esperar',
      emergencia_200: r.emergencia_200 ?? null,
      experiencia_tipo: r.experiencia_tipo ?? 'ninguna',
      dependientes: null,
      quiz_aciertos: null,
    }
    const perfil = await ejecutar(() => api.perfilS3(estado.usuario!.usuario_id, cuerpo))
    if (perfil) {
      actualizar({ perfil, respuestas: cuerpo, usuario: { ...estado.usuario, perfil: perfil.perfil } })
      ir('perfil')
    } else {
      enviado.current = false
      actualizar({ preguntaActual: TOTAL - 1 })
    }
  }

  // El panel de demo puede completar las 6 respuestas: se envían solas.
  useEffect(() => {
    if (actual >= TOTAL && !enviado.current) void enviar(respuestas)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [actual])

  function responder(opcion: Opcion) {
    setVerPorQue(false)
    actualizar({ respuestas: { ...respuestas, [campo]: opcion.valor } })
  }

  function siguiente() {
    if (!respondida) return
    setDir(1)
    if (actual < TOTAL - 1) actualizar({ preguntaActual: actual + 1 })
    else void enviar(respuestas)
  }

  function atras() {
    setDir(-1)
    setVerPorQue(false)
    actualizar({ preguntaActual: actual - 1 })
  }

  const enviando = cargando || actual >= TOTAL

  return (
    <div className="flex h-full flex-col">
      <Encabezado onAtras={actual > 0 && !enviando ? atras : undefined} pasoActual={2} totalPasos={3} />
      <div className="px-6 pt-2 @2xl:mx-auto @2xl:w-full @2xl:max-w-[920px] @2xl:px-8">
        <div className="flex items-center justify-between text-sm font-semibold">
          <span className="text-marca">Perfil de riesgo · 6 preguntas breves</span>
          <span className="cifra text-suave">{Math.min(actual + 1, TOTAL)} / {TOTAL}</span>
        </div>
      </div>
      <div className="relative flex-1 overflow-hidden">
        <AnimatePresence mode="popLayout" custom={dir} initial={false}>
          <motion.div key={campo} custom={dir}
            className="absolute inset-0 overflow-y-auto px-6 pt-6 pb-4 sin-scrollbar @2xl:mx-auto @2xl:max-w-[920px] @2xl:px-8"
            variants={{
              entra: (d: number) => ({ x: d * 60, opacity: 0 }),
              centro: { x: 0, opacity: 1 },
              sale: (d: number) => ({ x: d * -60, opacity: 0 }),
            }}
            initial="entra" animate="centro" exit="sale"
            transition={{ duration: 0.28, ease: [0.2, 0.8, 0.2, 1] }}>
            <h1 className="text-[26px] leading-tight font-extrabold tracking-tight text-balance">{pregunta.titulo}</h1>
            <button type="button" onClick={() => setVerPorQue(v => !v)} aria-expanded={verPorQue}
              className="mt-2 flex items-center gap-1 text-sm font-semibold text-marca hover:underline">
              ¿Por qué te preguntamos esto?
              <motion.span animate={{ rotate: verPorQue ? 180 : 0 }}><ChevronDown className="size-4" /></motion.span>
            </button>
            <AnimatePresence initial={false}>
              {verPorQue && (
                <motion.p initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }} className="overflow-hidden text-sm text-suave">
                  <span className="block pt-1">{pregunta.porQue}</span>
                </motion.p>
              )}
            </AnimatePresence>
            {pregunta.ilustracion === 'caida' && <div className="mt-4"><GraficoCaida /></div>}
            <div className="mt-6">
              <Opciones pregunta={pregunta} valor={valor} onElegir={responder} />
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
      <div className="shrink-0 px-6 pt-2 pb-6 @2xl:border-t @2xl:border-borde @2xl:bg-superficie/70 @2xl:px-8 @2xl:py-4">
        <div className="space-y-3 @2xl:mx-auto @2xl:flex @2xl:max-w-[920px] @2xl:flex-row-reverse @2xl:items-center @2xl:gap-4 @2xl:space-y-0 @2xl:[&>button]:w-auto @2xl:[&>button]:min-w-56 @2xl:[&>button]:px-8 @2xl:[&>div]:flex-1">
          <MensajeError mensaje={error} />
          {enviando ? (
            <div className="flex h-14 items-center justify-center gap-2 font-semibold text-marca">
              <Loader2 className="size-5 animate-spin" /> Calculando tu perfil…
            </div>
          ) : (
            <Boton onClick={siguiente} disabled={!respondida}>
              {actual === TOTAL - 1 ? 'Ver mi perfil' : 'Continuar'}
            </Boton>
          )}
        </div>
      </div>
    </div>
  )
}
