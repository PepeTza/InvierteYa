import { motion } from 'motion/react'
import { CreditCard, Gift, Info, Pencil, Wallet } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useApp } from '../estado'
import { api, type Distribucion, type Fideicomiso, type MedioPago } from '../lib/api'
import { dinero, MEDIOS_PAGO, unidades } from '../lib/datos'
import { aparecer, Boton, Encabezado, MensajeError, Plantilla, cx } from '../components/ui'
import { useLlamada } from '../lib/useLlamada'

const SUGERIDOS = [10, 20, 40, 50, 100]
const MAX = 1000

function repartoInicial(fideicomisos: Fideicomiso[]): Record<string, number> {
  const rf = fideicomisos.find(f => f.id === 'rf_usd')
  const mix = fideicomisos.find(f => f.id === 'mix_bal')
  if (rf && mix) return { rf_usd: 70, mix_bal: 30 }
  return { [fideicomisos[0]?.id ?? '']: 100 }
}

export default function Aporte() {
  const { estado, ir, actualizar } = useApp()
  const { error, ejecutar } = useLlamada()
  const [texto, setTexto] = useState('40')
  const campo = useRef<HTMLInputElement>(null)
  const monto = Number(texto.replace(',', '.')) || 0
  const sinMedio = !estado.medioPago
  const medio: MedioPago = estado.medioPago?.medio ?? 'TARJETA'
  const infoMedio = MEDIOS_PAGO[medio]
  const IconoMedio = infoMedio.icono
  const esPrimero = estado.aportes.length === 0

  const disponibles = useMemo(() =>
    (estado.catalogo?.fideicomisos ?? []).filter(f => f.adhesion_firmada),
  [estado.catalogo])
  const [porcentajes, setPorcentajes] = useState<Record<string, number>>(() => repartoInicial(disponibles))

  useEffect(() => {
    if (disponibles.length && !Object.keys(porcentajes).some(id => disponibles.some(f => f.id === id))) {
      setPorcentajes(repartoInicial(disponibles))
    }
  }, [disponibles, porcentajes])

  const suma = Object.values(porcentajes).reduce((a, b) => a + b, 0)
  const distribucion: Distribucion[] = disponibles
    .filter(f => (porcentajes[f.id] ?? 0) > 0)
    .map(f => ({ fideicomiso_id: f.id, porcentaje: porcentajes[f.id] }))

  const tramosInvalidos = distribucion.filter(d => {
    const f = disponibles.find(x => x.id === d.fideicomiso_id)
    return f && (monto * d.porcentaje) / 100 < f.minimo_usd
  })
  const comision = monto * 0.01
  const recargo = medio === 'TARJETA' ? monto * 0.02 : 0
  const valido = !sinMedio && monto >= 5 && monto <= MAX && suma === 100 && distribucion.length > 0 && tramosInvalidos.length === 0

  function cambiar(id: string, valor: number) {
    setPorcentajes(p => ({ ...p, [id]: Math.max(0, Math.min(100, Math.round(valor))) }))
  }

  function invertir() {
    if (sinMedio || !valido) return
    actualizar({ enCurso: { monto, clave: crypto.randomUUID(), distribucion, medioPago: medio } })
    ir('resultado')
  }

  async function alternarMedio() {
    if (!estado.usuario || !estado.medioPago) return
    const siguiente: MedioPago = medio === 'TARJETA' ? 'PAGO_MOVIL' : 'TARJETA'
    const referencia = siguiente === 'TARJETA' ? '4111111111111111' : '04241234567'
    const r = await ejecutar(() => api.tokenizar(referencia))
    if (r) actualizar({
      medioPago: {
        token: r.token, medio: siguiente,
        ultimos4: referencia.slice(-4),
        marca: siguiente === 'TARJETA' ? 'Visa' : 'Pago Móvil',
      },
    })
  }

  return (
    <Plantilla
      encabezado={<Encabezado onAtras={esPrimero ? () => ir('tarjeta', -1) : () => ir('portafolio', -1)} />}
      pie={<>
        <MensajeError mensaje={error} />
        {!valido && suma !== 100 && (
          <p className="text-center text-xs font-semibold text-error">El reparto debe sumar exactamente 100% (va en {suma}%).</p>
        )}
        {sinMedio
          ? <Boton onClick={() => ir('tarjeta')}>Agregar método de pago</Boton>
          : <Boton onClick={invertir} disabled={!valido}>
            Invertir {valido ? dinero(monto) : ''}
          </Boton>}
      </>}
    >
      <div className="space-y-6 pt-2 @3xl:grid @3xl:grid-cols-[1.05fr_1fr] @3xl:items-start @3xl:gap-8 @3xl:space-y-0">
        {sinMedio && (
          <p className="flex items-center gap-2 rounded-2xl bg-aviso-suave p-3 text-sm text-aviso @3xl:col-span-2">
            <Info className="size-4 shrink-0" /> Agrega un método de pago antes de invertir. Es un paso opcional.
          </p>
        )}
        <div className="space-y-6">
          <motion.h1 {...aparecer(0)} className="text-[26px] font-extrabold tracking-tight">
            {esPrimero ? 'Tu primer aporte' : '¿Cuánto quieres invertir?'}
          </motion.h1>

          <motion.div {...aparecer(1)}>
            <label htmlFor="monto" className="text-sm font-semibold text-suave">Monto a invertir</label>
            <div onClick={() => campo.current?.focus()}
              className={cx('mt-1.5 flex cursor-text items-center gap-2 rounded-3xl border-2 bg-superficie px-5 py-4 transition focus-within:ring-4',
                monto >= 5 ? 'border-marca/30 focus-within:border-marca focus-within:ring-marca/15' : 'border-error/50 focus-within:ring-error/15')}>
              <span className="text-3xl font-extrabold text-tenue">$</span>
              <input id="monto" ref={campo} value={texto} inputMode="decimal" autoComplete="off"
                onChange={e => setTexto(e.target.value.replace(/[^\d.,]/g, '').slice(0, 7))}
                onFocus={e => e.target.select()}
                className="cifra w-full min-w-0 bg-transparent text-5xl font-extrabold outline-none" />
              <Pencil className="size-5 shrink-0 text-tenue" />
            </div>
            <p className="mt-2 text-sm font-medium text-marca">
              El 100% se reparte entre tus fideicomisos; las comisiones se cobran aparte.
            </p>
          </motion.div>

          <motion.div {...aparecer(2)} className="space-y-2">
            <p className="text-xs font-semibold text-suave">Sugeridos</p>
            <div className="flex flex-wrap gap-2">
              {SUGERIDOS.map(v => (
                <motion.button key={v} whileTap={{ scale: 0.95 }} onClick={() => setTexto(String(v))}
                  className={cx('h-10 rounded-full px-4 text-sm font-bold transition-colors',
                    monto === v ? 'bg-tinta text-white' : 'bg-superficie shadow-tarjeta hover:bg-marca-suave')}>
                  ${v}
                </motion.button>
              ))}
            </div>
          </motion.div>

          <motion.section {...aparecer(3)} className="space-y-4 rounded-3xl bg-superficie p-5 shadow-tarjeta">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="font-bold">Reparto del aporte</h2>
                <p className="text-xs text-suave">Debe sumar exactamente 100%.</p>
              </div>
              {disponibles.length > 1 && (
                <button type="button" onClick={() => setPorcentajes(repartoInicial(disponibles))}
                  className="rounded-full bg-marca-suave px-3 py-1.5 text-xs font-bold text-marca hover:bg-marca hover:text-white">
                  Reparto 70/30
                </button>
              )}
            </div>

            {disponibles.map(f => {
              const pct = porcentajes[f.id] ?? 0
              const tramo = (monto * pct) / 100
              const insuficiente = pct > 0 && tramo < f.minimo_usd
              return (
                <div key={f.id} className="space-y-2">
                  <div className="flex items-center justify-between gap-3 text-sm">
                    <span className="min-w-0 truncate font-semibold">{f.nombre}</span>
                    <span className={cx('cifra shrink-0 font-bold', insuficiente ? 'text-error' : 'text-marca')}>{pct}%</span>
                  </div>
                  {disponibles.length > 1 && (
                    <input type="range" min={0} max={100} step={5} value={pct} onChange={e => cambiar(f.id, Number(e.target.value))}
                      aria-label={`Porcentaje para ${f.nombre}`} className="w-full accent-[var(--color-marca)]" />
                  )}
                  <p className={cx('text-xs', insuficiente ? 'text-error' : 'text-suave')}>
                    {dinero(tramo)} · mínimo {dinero(f.minimo_usd)}
                    {insuficiente && ' · sube el porcentaje o el monto'}
                  </p>
                </div>
              )
            })}
            <div className={cx('flex items-center justify-between rounded-2xl px-3 py-2 text-sm font-bold',
              suma === 100 ? 'bg-lima-suave text-marca-fuerte' : 'bg-error-suave text-error')}>
              <span>Total repartido</span>
              <span className="cifra">{suma}%</span>
            </div>
          </motion.section>
        </div>

        <motion.div {...aparecer(4)} className="divide-y divide-borde rounded-3xl bg-superficie shadow-tarjeta @3xl:mt-14">
          <div className="flex items-center justify-between p-4">
            <span className="text-sm text-suave">Medio de pago</span>
            <span className="flex items-center gap-1.5 text-sm font-bold">
              <IconoMedio className="size-4 text-marca" />{estado.medioPago?.marca ?? infoMedio.nombre}
              {estado.medioPago ? ` ···· ${estado.medioPago.ultimos4}` : ''}
            </span>
          </div>
          <button type="button" onClick={alternarMedio} className="flex w-full items-center justify-center gap-1.5 p-3 text-xs font-bold text-marca hover:bg-marca-suave">
            {medio === 'TARJETA' ? <Wallet className="size-4" /> : <CreditCard className="size-4" />}
            Alternar a {medio === 'TARJETA' ? 'Pago Móvil (1% + 0%)' : 'Tarjeta (1% + 2%)'}
          </button>
          <div className="flex items-center justify-between p-4">
            <span className="text-sm text-suave">Comisión de aporte (1%)</span>
            <span className="cifra text-sm font-bold">{dinero(comision)}</span>
          </div>
          <div className="flex items-center justify-between p-4">
            <span className="text-sm text-suave">Recargo del medio ({medio === 'TARJETA' ? '2%' : '0%'})</span>
            <span className="cifra text-sm font-bold">{dinero(recargo)}</span>
          </div>
          <div className="flex items-center justify-between p-4">
            <span className="text-sm font-semibold">Total a cobrar</span>
            <span className="cifra text-lg font-extrabold text-marca">{dinero(monto + comision + recargo)}</span>
          </div>
          <div className="flex items-center gap-3 p-4">
            <span className="grid size-10 place-items-center rounded-xl bg-lima-suave"><Gift className="size-5 text-marca" /></span>
            <div className="flex-1">
              <p className="text-sm font-semibold">Al fideicomiso llega el 100%</p>
              <p className="text-xs text-suave">{dinero(monto)} · ≈ {unidades(monto / Number(disponibles[0]?.valor_unidad ?? 1))} unidades</p>
            </div>
          </div>
          <p className="flex items-start gap-2 p-4 text-xs leading-relaxed text-suave">
            <Info className="mt-0.5 size-4 shrink-0 text-marca" />
            Autorización y captura reales ocurren solo en la pasarela simulada; InvierteYa maneja tokens, nunca el PAN.
          </p>
        </motion.div>
      </div>
    </Plantilla>
  )
}
