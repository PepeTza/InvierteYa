import { AnimatePresence, motion } from 'motion/react'
import { BrainCircuit, Check, ChevronLeft, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { useApp } from '../estado'
import { api, type ResultadoPerfil } from '../lib/api'
import { PORTAFOLIOS, PREGUNTAS_TANDA2 } from '../lib/datos'
import { useLlamada } from '../lib/useLlamada'
import { Boton, Encabezado, MensajeError, Plantilla, Titulo, cx } from '../components/ui'

type Respuestas = {
  hogar?: number
  quiz1?: boolean
  quiz2?: boolean
}

export default function Tanda2() {
  const { estado, ir, actualizar } = useApp()
  const { cargando, error, ejecutar } = useLlamada()
  const [paso, setPaso] = useState(0)
  const [respuestas, setRespuestas] = useState<Respuestas>({})
  const [resultado, setResultado] = useState<ResultadoPerfil | null>(null)
  const pregunta = PREGUNTAS_TANDA2[paso]
  const elegida = pregunta ? respuestas[pregunta.id] : undefined

  function responder(valor: number | boolean) {
    setRespuestas(r => ({ ...r, [pregunta.id]: valor }))
  }

  async function terminar() {
    const dependientes = respuestas.hogar ?? 0
    const aciertos = Number(respuestas.quiz1 === false) + Number(respuestas.quiz2 === true)
    const r = await ejecutar(() => api.tanda2(estado.usuario!.usuario_id, dependientes, aciertos as 0 | 1 | 2))
    if (r) {
      setResultado(r)
      actualizar({
        perfil: r,
        usuario: { ...estado.usuario!, perfil: r.perfil },
        respuestas: {
          ...estado.respuestas,
          tanda: 2,
          dependientes,
          quiz_aciertos: aciertos as 0 | 1 | 2,
        },
      })
    }
  }

  if (resultado) {
    const p = PORTAFOLIOS[resultado.perfil]
    const Icono = p.icono
    return (
      <Plantilla encabezado={<Encabezado />}
        pie={<Boton onClick={() => ir('portafolio')}>Volver a mi portafolio</Boton>}>
        <div className="flex flex-col items-center gap-6 pt-10 text-center">
          <motion.div initial={{ scale: 0, rotate: -12 }} animate={{ scale: 1, rotate: 0 }}
            transition={{ type: 'spring', stiffness: 260, damping: 16 }}
            className="grid size-20 place-items-center rounded-3xl" style={{ background: p.suave, color: p.color }}>
            <Icono className="size-10" />
          </motion.div>
          <Titulo sub="Gracias por ayudarnos a afinar tu perfil.">Perfil actualizado</Titulo>
          <p className="text-3xl font-extrabold" style={{ color: p.color }}>{p.nombre}</p>
          <p className="max-w-md text-sm leading-relaxed text-suave">{resultado.explicacion}</p>
          {resultado.avisos.map(a => (
            <p key={a} className="rounded-2xl bg-aviso-suave px-4 py-2 text-sm text-aviso">{a}</p>
          ))}
        </div>
      </Plantilla>
    )
  }

  return (
    <Plantilla
      encabezado={<Encabezado onAtras={paso > 0 ? () => setPaso(p => p - 1) : () => ir('portafolio', -1)} />}
      pie={<>
        <MensajeError mensaje={error} />
        <Boton disabled={elegida === undefined} cargando={cargando}
          onClick={() => paso < PREGUNTAS_TANDA2.length - 1 ? setPaso(p => p + 1) : void terminar()}>
          {paso < PREGUNTAS_TANDA2.length - 1 ? 'Continuar' : 'Afinar mi perfil'}
        </Boton>
      </>}
    >
      <div className="space-y-6 pt-4">
        <div className="flex items-center gap-2 text-sm font-bold text-marca">
          <BrainCircuit className="size-4" /> Afinemos tu perfil · Parte 2 de 2
        </div>
        <Titulo sub="Tres preguntas cortas. Es opcional y no mueve tu dinero.">Conozcamos un poco más</Titulo>
        <p className="cifra text-xs font-semibold text-suave">{paso + 1} / {PREGUNTAS_TANDA2.length}</p>

        <AnimatePresence mode="wait">
          <motion.section key={pregunta.id} initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }}
            className="space-y-4 rounded-3xl bg-superficie p-5 shadow-tarjeta">
            <h2 className="text-xl leading-tight font-extrabold">{pregunta.titulo}</h2>
            <p className="flex items-start gap-1.5 text-xs text-suave">
              <Sparkles className="mt-px size-3.5 shrink-0 text-marca" />{pregunta.porQue}
            </p>
            <div className="grid gap-2 @2xl:grid-cols-2">
              {pregunta.opciones.map((opcion, i) => {
                const Icono = opcion.icono
                const seleccionada = elegida === opcion.valor
                return (
                  <motion.button key={String(opcion.valor)} type="button" onClick={() => responder(opcion.valor as number | boolean)}
                    initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
                    className={cx('flex items-center gap-3 rounded-2xl border-2 p-3 text-left text-sm font-semibold transition',
                      seleccionada ? 'border-marca bg-marca-suave' : 'border-borde hover:border-marca/40')}>
                    {Icono && <Icono className={cx('size-5 shrink-0', seleccionada ? 'text-marca' : 'text-suave')} />}
                    <span className="flex-1">{opcion.etiqueta}</span>
                    {seleccionada && <span className="grid size-5 place-items-center rounded-full bg-marca text-white"><Check className="size-3" strokeWidth={3} /></span>}
                  </motion.button>
                )
              })}
            </div>
          </motion.section>
        </AnimatePresence>
        <p className="flex items-center justify-center gap-1.5 text-xs text-suave">
          <ChevronLeft className="size-3.5" /> Puedes volver y cambiar tus respuestas.
        </p>
      </div>
    </Plantilla>
  )
}
