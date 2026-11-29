import { motion } from 'motion/react'
import {
  ArrowRight, BadgeCheck, CalendarClock, Check, CircleDollarSign, Filter, GitCompareArrows,
  Info, ShieldAlert, TrendingUp, X,
} from 'lucide-react'
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useApp } from '../estado'
import { api, type Fideicomiso } from '../lib/api'
import { dinero, ETIQUETAS } from '../lib/datos'
import { useLlamada } from '../lib/useLlamada'
import {
  BarraComposicion, Boton, Encabezado, MensajeError, Plantilla, Simulado, Titulo, cx,
} from '../components/ui'

const RIESGOS = [1, 2, 3, 4, 5]

function Riesgo({ nivel }: { nivel: number }) {
  return (
    <span className="inline-flex items-center gap-1" title={`Riesgo ${nivel} de 5`}>
      {RIESGOS.map(n => (
        <span key={n} className={cx('size-2 rounded-full', n <= nivel ? 'bg-marca' : 'bg-borde')} />
      ))}
      <span className="cifra ml-1 text-xs font-semibold text-suave">{nivel}/5</span>
    </span>
  )
}

function TarjetaFideicomiso({ f, comparando, puedeComparar, onComparar, onElegir, i }: {
  f: Fideicomiso; comparando: boolean; puedeComparar: boolean
  onComparar: () => void; onElegir: () => void; i: number
}) {
  const etiqueta = f.etiqueta ? ETIQUETAS[f.etiqueta] : null
  const EtiquetaIcono = etiqueta?.icono
  const porEncima = f.requiere_confirmacion_riesgo
  return (
    <motion.article {...{ initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 },
      transition: { delay: Math.min(i * 0.07, 0.35), duration: 0.35 } }}
      className={cx('flex flex-col rounded-3xl bg-superficie p-5 shadow-tarjeta ring-1 transition',
        porEncima ? 'ring-aviso/30' : etiqueta?.icono === BadgeCheck ? 'ring-marca/30' : 'ring-transparent')}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-lg leading-tight font-extrabold">{f.nombre}</h3>
          <p className="mt-1 text-xs text-suave">Valor de la unidad · <span className="cifra font-semibold text-tinta">${Number(f.valor_unidad).toFixed(2)}</span></p>
        </div>
        {f.adhesion_firmada && (
          <span className="flex items-center gap-1 rounded-full bg-lima-suave px-2 py-1 text-[11px] font-bold text-marca-fuerte">
            <Check className="size-3" /> Tu fideicomiso
          </span>
        )}
      </div>

      {etiqueta && (
        <span className={cx('mt-3 inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold', etiqueta.clase)}>
          {EtiquetaIcono && <EtiquetaIcono className="size-3.5" />}{etiqueta.texto}
        </span>
      )}
      {porEncima && (
        <p className="mt-2 flex items-start gap-1.5 rounded-xl bg-aviso-suave p-2 text-xs text-aviso">
          <ShieldAlert className="mt-px size-3.5 shrink-0" /> Requiere confirmación expresa antes de firmar.
        </p>
      )}

      <div className="mt-4 grid grid-cols-2 gap-y-3 text-xs">
        <div><p className="text-suave">Riesgo</p><div className="mt-1"><Riesgo nivel={f.riesgo} /></div></div>
        <div><p className="text-suave">Horizonte</p><p className="mt-1 font-semibold">{f.horizonte}</p></div>
        <div><p className="text-suave">Mínimo</p><p className="cifra mt-1 font-semibold">{dinero(f.minimo_usd)}</p></div>
        <div><p className="text-suave">Comisión anual</p><p className="cifra mt-1 font-semibold">{f.comision_anual_pct}%</p></div>
        <div><p className="text-suave">Rescate</p><p className="mt-1 font-semibold">{f.rescate_dias}</p></div>
        <div>
          <p className="flex items-center gap-1 text-suave"><TrendingUp className="size-3" /> Histórico simulado</p>
          <p className="cifra mt-1 font-semibold">{f.rendimiento_anual_simulado_pct}%</p>
        </div>
      </div>

      <div className="mt-5 border-t border-borde pt-4">
        <BarraComposicion composicion={f.composicion} />
      </div>

      <div className="mt-5 flex gap-2">
        <button type="button" onClick={onComparar} disabled={!comparando && !puedeComparar}
          aria-pressed={comparando}
          className={cx('flex h-11 shrink-0 items-center gap-1.5 rounded-2xl border px-3 text-xs font-semibold transition disabled:opacity-40',
            comparando ? 'border-marca bg-marca-suave text-marca' : 'border-borde hover:border-marca')}>
          <GitCompareArrows className="size-4" />{comparando ? 'Quitar' : 'Comparar'}
        </button>
        <Boton onClick={onElegir} className="h-11 flex-1 text-sm">
          {f.adhesion_firmada ? 'Aportar aquí' : 'Elegir'}<ArrowRight className="size-4" />
        </Boton>
      </div>
    </motion.article>
  )
}

function Comparador({ fideicomisos, onQuitar }: { fideicomisos: Fideicomiso[]; onQuitar: (id: string) => void }) {
  const filas: { etiqueta: string; valor: (f: Fideicomiso) => ReactNode }[] = [
    { etiqueta: 'Riesgo', valor: f => <Riesgo nivel={f.riesgo} /> },
    { etiqueta: 'Horizonte', valor: f => f.horizonte },
    { etiqueta: 'Mínimo', valor: f => <span className="cifra">{dinero(f.minimo_usd)}</span> },
    { etiqueta: 'Comisión anual', valor: f => <span className="cifra">{f.comision_anual_pct}%</span> },
    { etiqueta: 'Rescate', valor: f => f.rescate_dias },
    { etiqueta: 'Histórico simulado', valor: f => <span className="cifra">{f.rendimiento_anual_simulado_pct}%</span> },
    { etiqueta: 'Idoneidad', valor: f => f.etiqueta_texto ?? 'Sin perfil' },
  ]
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-[104px_1fr_1fr] gap-2 text-sm">
        <span />
        {fideicomisos.map(f => (
          <div key={f.id} className="flex items-start justify-between gap-1 rounded-xl bg-fondo p-2">
            <span className="text-xs leading-tight font-bold">{f.nombre}</span>
            <button onClick={() => onQuitar(f.id)} aria-label={`Quitar ${f.nombre}`} className="shrink-0 text-suave hover:text-error">
              <X className="size-3.5" />
            </button>
          </div>
        ))}
        {filas.map(fila => (
          <div key={fila.etiqueta} className="contents">
            <span className="py-2 text-xs font-semibold text-suave">{fila.etiqueta}</span>
            {fideicomisos.map(f => <span key={f.id} className="border-t border-borde py-2 text-xs">{fila.valor(f)}</span>)}
          </div>
        ))}
      </div>
      <p className="flex items-start gap-1.5 text-[11px] text-suave">
        <Info className="mt-px size-3.5 shrink-0" /> Rendimientos históricos simulados; no garantizan resultados futuros.
      </p>
    </div>
  )
}

export default function ExplorarFideicomisos() {
  const { estado, ir, actualizar } = useApp()
  const desdePortafolio = estado.origenExploracion === 'portafolio'
  const { error, ejecutar } = useLlamada()
  const [filtro, setFiltro] = useState<number | null>(null)
  const [comparar, setComparar] = useState<string[]>([])
  const cargado = useRef(false)
  const catalogo = estado.catalogo

  useEffect(() => {
    if (cargado.current || catalogo) return
    cargado.current = true
    ejecutar(() => api.catalogo(estado.usuario!.usuario_id)).then(c => {
      if (c) actualizar({ catalogo: c })
      else cargado.current = false
    })
  }, [ejecutar, actualizar, catalogo, estado.usuario])

  const visibles = useMemo(() =>
    (catalogo?.fideicomisos ?? []).filter(f => filtro === null || f.riesgo <= filtro),
  [catalogo, filtro])
  const comparados = comparar
    .map(id => catalogo?.fideicomisos.find(f => f.id === id))
    .filter((f): f is Fideicomiso => Boolean(f))

  function alternarComparar(id: string) {
    setComparar(actual => actual.includes(id)
      ? actual.filter(x => x !== id)
      : actual.length < 2 ? [...actual, id] : [actual[1], id])
  }

  function elegir(f: Fideicomiso) {
    actualizar({ fideicomisoElegido: f.id })
    ir('adhesion')
  }

  return (
    <Plantilla
      encabezado={<Encabezado onAtras={() => ir(desdePortafolio ? 'portafolio' : 'perfil', -1)} />}
      pie={<>
        <MensajeError mensaje={error} />
        <Boton onClick={() => ir('adhesion')} disabled={!catalogo?.fideicomisos.length}>
          Continuar con el recomendado
        </Boton>
        {desdePortafolio && (
          <Boton variante="secundario" onClick={() => ir('portafolio')}>Volver al portafolio</Boton>
        )}
      </>}
    >
      <div className="space-y-6 pt-2">
        <Titulo sub="Opcional · compara cinco fideicomisos según tu perfil. Puedes invertir ahora o volver después.">
          Explora dónde invertir
        </Titulo>

        <div className="flex items-start gap-2 rounded-2xl bg-aviso-suave p-3 text-xs leading-relaxed text-aviso">
          <Simulado>Rendimiento</Simulado>
          <span>{catalogo?.nota_rendimiento ?? 'Rendimientos históricos simulados; no garantizan resultados futuros.'}</span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="flex items-center gap-1.5 text-xs font-bold text-suave"><Filter className="size-4" /> Riesgo máximo</span>
          {([null, ...RIESGOS] as (number | null)[]).map(n => (
            <button key={n ?? 'todos'} type="button" onClick={() => setFiltro(n)} aria-pressed={filtro === n}
              className={cx('h-9 rounded-full border px-3.5 text-xs font-bold transition',
                filtro === n ? 'border-marca bg-marca text-white' : 'border-borde bg-superficie hover:border-marca')}>
              {n === null ? 'Todos' : `≤ ${n}`}
            </button>
          ))}
          {catalogo?.actualizado_en && (
            <span className="ml-auto flex items-center gap-1 text-[11px] text-suave">
              <CalendarClock className="size-3.5" /> Actualizado {catalogo.actualizado_en.slice(0, 10)}
            </span>
          )}
        </div>

        {comparados.length === 2 && (
          <motion.section {...{ initial: { opacity: 0, y: -8 }, animate: { opacity: 1, y: 0 } }}
            className="space-y-3 rounded-3xl bg-superficie p-4 shadow-tarjeta">
            <h2 className="flex items-center gap-2 font-bold"><GitCompareArrows className="size-4 text-marca" /> Comparando dos fideicomisos</h2>
            <Comparador fideicomisos={comparados} onQuitar={alternarComparar} />
          </motion.section>
        )}

        {catalogo && !catalogo.fideicomisos.length && (
          <p className="rounded-2xl bg-superficie p-6 text-center text-sm text-suave">Cargando el catálogo del banco…</p>
        )}

        <div className="grid items-start gap-4 @2xl:grid-cols-2 @5xl:grid-cols-3">
          {visibles.map((f, i) => (
            <TarjetaFideicomiso key={f.id} f={f} i={i}
              comparando={comparar.includes(f.id)} puedeComparar={comparar.length < 2}
              onComparar={() => alternarComparar(f.id)} onElegir={() => elegir(f)} />
          ))}
        </div>

        {catalogo && filtro !== null && visibles.length === 0 && (
          <p className="rounded-2xl bg-superficie p-6 text-center text-sm text-suave">
            No hay fideicomisos con riesgo ≤ {filtro}. Prueba con otro filtro.
          </p>
        )}

        <p className="flex items-center justify-center gap-1.5 text-xs text-suave">
          <CircleDollarSign className="size-3.5" /> Desde {dinero(5)} · todos los valores son sintéticos.
        </p>
      </div>
    </Plantilla>
  )
}
