import { AnimatePresence, motion } from 'motion/react'
import { ArrowDownToLine, CalendarClock, Check, CircleDollarSign, Smartphone } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useApp } from '../estado'
import { api, type Leccion, type Portafolio, type Rescate as TRescate } from '../lib/api'
import { useLlamada } from '../lib/useLlamada'
import { CONOCIMIENTO_POR_QUIZ, dinero, unidades } from '../lib/datos'
import { aparecer, Boton, Campo, Encabezado, MensajeError, Plantilla, Simulado, TarjetaTutor, Titulo, cx } from '../components/ui'

const TELEFONO_DEMO = '04140000000'       // sintético
const ESTADOS: Record<TRescate['estado'], { texto: string; clase: string }> = {
  SOLICITADO: { texto: 'Solicitado', clase: 'bg-aviso-suave text-aviso' },
  VENTA_EJECUTADA: { texto: 'Vendido · por pagar', clase: 'bg-marca-suave text-marca' },
  LIQUIDADO: { texto: 'Pagado', clase: 'bg-marca text-white' },
}

/** Rescate de unidades (contrato S4 §5). Es distinto del reverso: aquí el usuario VENDE unidades ya invertidas. */
export default function Rescate() {
  const { estado, ir } = useApp()
  const { cargando, error, ejecutar } = useLlamada()
  const [port, setPort] = useState<Portafolio | null>(null)
  const [historial, setHistorial] = useState<TRescate[]>([])
  const [leccion, setLeccion] = useState<Leccion | null>(null)
  const [fid, setFid] = useState<string | null>(null)
  const [todo, setTodo] = useState(false)
  const [monto, setMonto] = useState('10')
  const [hecho, setHecho] = useState<TRescate | null>(null)
  const clave = useRef(crypto.randomUUID())     // la misma clave si se reintenta: no se rescata dos veces
  const id = estado.usuario!.usuario_id

  useEffect(() => {
    ejecutar(() => api.portafolio(id)).then(p => {
      if (!p) return
      setPort(p)
      setFid(f => f ?? p.fideicomisos[0]?.fideicomiso_id ?? null)
    })
    ejecutar(() => api.rescates(id)).then(r => { if (r) setHistorial(r) })
    const perfil = estado.perfil?.perfil ?? 'MODERADO'
    ejecutar(() => api.leccion('ANTES_RESCATE', perfil, CONOCIMIENTO_POR_QUIZ[estado.respuestas.quiz_aciertos ?? 0] ?? 1))
      .then(l => setLeccion(l ?? null))
  }, [ejecutar, id, estado.perfil, estado.respuestas.quiz_aciertos])

  const elegido = port?.fideicomisos.find(f => f.fideicomiso_id === fid)
  const plazo = estado.catalogo?.fideicomisos.find(f => f.id === fid)?.rescate_dias
  const valor = Number(elegido?.valor_unidad ?? 0)
  const saldo = Number(elegido?.saldo ?? 0)
  const montoNum = todo ? saldo : Number(monto.replace(',', '.'))
  const uds = valor ? montoNum / valor : 0
  const valido = Boolean(elegido) && montoNum > 0 && montoNum <= saldo + 0.005
  const vacio = port !== null && port.fideicomisos.length === 0

  async function rescatar() {
    const tok = await ejecutar(() => api.tokenizar(TELEFONO_DEMO))
    if (!tok || !elegido) return
    const cantidad = todo ? { unidades: Number(elegido.unidades).toFixed(4) } : { monto: montoNum.toFixed(2) }
    const r = await ejecutar(() => api.rescatar(id, elegido.fideicomiso_id, cantidad, 'PAGO_MOVIL', tok.token, clave.current))
    if (r) {
      setHecho(r)
      clave.current = crypto.randomUUID()
      setHistorial(h => [r, ...h.filter(x => x.id !== r.id)])
    }
  }

  const lista = useMemo(() => historial.slice(0, 5), [historial])

  const pie = hecho
    ? <Boton onClick={() => ir('portafolio', -1)}>Volver a mi portafolio</Boton>
    : <Boton onClick={rescatar} cargando={cargando} disabled={!valido} icono={<ArrowDownToLine className="size-5" />}>
        Retirar {valido ? dinero(montoNum) : ''}
      </Boton>

  return (
    <Plantilla encabezado={<Encabezado onAtras={() => ir('portafolio', -1)} derecha={<Simulado />} />} pie={vacio ? undefined : pie}>
      <div className="space-y-6 pt-2">
        <motion.div {...aparecer(0)}>
          <Titulo sub="Vendes unidades al valor del día y el dinero llega a tu Pago Móvil en días hábiles. Sin comisión.">
            Retirar dinero
          </Titulo>
        </motion.div>

        {vacio && <p className="rounded-2xl bg-fondo p-4 text-sm text-suave">Aún no tienes unidades para retirar.</p>}

        <AnimatePresence mode="wait">
          {hecho ? (
            <motion.section key="hecho" initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }}
              className="space-y-4 rounded-3xl bg-marca-suave p-5">
              <div className="flex items-center gap-3">
                <span className="grid size-11 place-items-center rounded-2xl bg-marca text-white"><Check className="size-6" strokeWidth={3} /></span>
                <div>
                  <p className="font-bold">{hecho.duplicado ? 'Ya habías pedido este retiro' : 'Retiro solicitado'}</p>
                  <p className="text-sm text-suave">{hecho.mensaje}</p>
                </div>
              </div>
              <dl className="grid grid-cols-2 gap-3 rounded-2xl bg-superficie p-4 text-sm">
                <div><dt className="text-xs text-suave">Unidades vendidas</dt><dd className="cifra font-bold">{unidades(hecho.unidades)}</dd></div>
                <div><dt className="text-xs text-suave">Valor de la unidad</dt><dd className="cifra font-bold">{dinero(hecho.valor_unidad)}</dd></div>
                <div><dt className="text-xs text-suave">Recibes</dt><dd className="cifra font-bold text-marca">{dinero(hecho.monto_neto)}</dd></div>
                <div><dt className="text-xs text-suave">Llega el</dt><dd className="cifra font-bold">{hecho.fecha_liquidacion} ({hecho.dias_liquidacion})</dd></div>
              </dl>
              <ol className="space-y-1 text-xs text-suave">
                <li>1. Hoy, al cierre: el banco fiduciario vende la porción de instrumentos.</li>
                <li>2. En {hecho.dias_liquidacion} hábiles: se paga a tu Pago Móvil.</li>
              </ol>
            </motion.section>
          ) : !vacio && (
            <motion.div key="form" className="space-y-5" exit={{ opacity: 0 }}>
              <motion.section {...aparecer(1)} className="space-y-2">
                <p className="text-sm font-semibold text-suave">¿De qué fideicomiso?</p>
                <div className="space-y-2 @2xl:grid @2xl:grid-cols-2 @2xl:gap-3 @2xl:space-y-0">
                  {(port?.fideicomisos ?? []).map(f => (
                    <button key={f.fideicomiso_id} onClick={() => setFid(f.fideicomiso_id)} aria-pressed={fid === f.fideicomiso_id}
                      className={cx('flex w-full items-center justify-between rounded-2xl border bg-superficie p-4 text-left transition',
                        fid === f.fideicomiso_id ? 'border-marca ring-4 ring-marca/15' : 'border-borde hover:border-marca/40')}>
                      <span>
                        <span className="block font-semibold">{f.nombre}</span>
                        <span className="cifra block text-xs text-suave">{unidades(f.unidades)} u. × {dinero(f.valor_unidad)}</span>
                      </span>
                      <span className="cifra font-bold">{dinero(f.saldo)}</span>
                    </button>
                  ))}
                </div>
              </motion.section>

              <motion.section {...aparecer(2)} className="space-y-3">
                <div className="flex items-end gap-3">
                  <div className="flex-1">
                    <Campo etiqueta="Monto a retirar (USD)" inputMode="decimal" value={todo ? saldo.toFixed(2) : monto}
                      onChange={e => setMonto(e.target.value)} disabled={todo} />
                  </div>
                  <button onClick={() => setTodo(t => !t)} aria-pressed={todo}
                    className={cx('h-14 rounded-2xl border px-4 text-sm font-semibold transition',
                      todo ? 'border-marca bg-marca-suave text-marca' : 'border-borde bg-superficie hover:border-marca/40')}>
                    Todo
                  </button>
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <p className="flex items-center gap-1.5 rounded-xl bg-fondo p-2.5"><CircleDollarSign className="size-4 text-marca" />
                    <span className="cifra">{uds ? unidades(uds) : '—'} u.</span></p>
                  <p className="flex items-center gap-1.5 rounded-xl bg-fondo p-2.5"><CalendarClock className="size-4 text-marca" />
                    {plazo ?? 'T+n'} hábiles</p>
                  <p className="flex items-center gap-1.5 rounded-xl bg-fondo p-2.5"><Smartphone className="size-4 text-marca" />
                    Pago Móvil ···{TELEFONO_DEMO.slice(-4)}</p>
                </div>
                {montoNum > saldo + 0.005 && <p className="text-xs text-error">Solo tienes {dinero(saldo)} en este fideicomiso.</p>}
              </motion.section>
              <TarjetaTutor leccion={leccion} retraso={0.3} />
            </motion.div>
          )}
        </AnimatePresence>

        <MensajeError mensaje={error} />

        {lista.length > 0 && (
          <motion.section {...aparecer(4)} className="space-y-2">
            <p className="text-sm font-semibold text-suave">Tus retiros</p>
            {lista.map(r => (
              <div key={r.id} className="flex items-center justify-between rounded-2xl bg-superficie p-3 text-sm shadow-tarjeta">
                <span>
                  <span className="block font-semibold">{r.nombre_fideicomiso}</span>
                  <span className="cifra block text-xs text-suave">{r.fecha_solicitud} → {r.fecha_liquidacion}</span>
                </span>
                <span className="flex items-center gap-2">
                  <span className="cifra font-bold">{dinero(r.monto_neto)}</span>
                  <span className={cx('rounded-full px-2 py-0.5 text-[11px] font-bold', ESTADOS[r.estado].clase)}>{ESTADOS[r.estado].texto}</span>
                </span>
              </div>
            ))}
          </motion.section>
        )}
      </div>
    </Plantilla>
  )
}
