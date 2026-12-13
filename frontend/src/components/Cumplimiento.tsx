import { AnimatePresence, motion } from 'motion/react'
import { Activity, BadgeAlert, FileWarning, Fingerprint, Gauge, Landmark, RefreshCw, X } from 'lucide-react'
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useApp } from '../estado'
import { api, type AlertaAml, type MetricasAml, type MonitoreoModelos, type ReporteSospechoso } from '../lib/api'
import { cx } from './ui'

type Pestana = 'alertas' | 'kyc' | 'modelos'
const NIVEL: Record<string, string> = { ALTO: 'bg-error text-white', MEDIO: 'bg-aviso text-white', BAJO: 'bg-borde text-suave' }
const ESTADO_MODELO: Record<string, string> = {
  OK: 'bg-marca-suave text-marca', ALERTA_DRIFT: 'bg-error-suave text-error', REVISION_DESEMPENO: 'bg-aviso-suave text-aviso',
}

function Boton({ children, onClick, tono = 'neutro', disabled }: {
  children: ReactNode; onClick: () => void; tono?: 'neutro' | 'peligro' | 'marca'; disabled?: boolean
}) {
  return (
    <button onClick={onClick} disabled={disabled}
      className={cx('rounded-xl px-3 py-2 text-xs font-bold transition disabled:opacity-40',
        tono === 'peligro' ? 'bg-error text-white hover:bg-error/90' : tono === 'marca' ? 'bg-marca text-white hover:bg-marca-fuerte'
          : 'border border-borde bg-superficie hover:border-marca')}>
      {children}
    </button>
  )
}

/** Decisión humana con motivo obligatorio (mínimo 10 caracteres), igual que exige la API. */
function Decision({ opciones, onDecidir }: {
  opciones: { valor: string; texto: string; tono: 'neutro' | 'peligro' | 'marca' }[]
  onDecidir: (valor: string, motivo: string) => Promise<void>
}) {
  const [motivo, setMotivo] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const valido = motivo.trim().length >= 10
  return (
    <div className="space-y-2">
      <textarea value={motivo} onChange={e => setMotivo(e.target.value)} rows={2}
        placeholder="Motivo de su decisión (obligatorio, queda en la bitácora)"
        className="w-full resize-none rounded-xl border border-borde bg-superficie p-2.5 text-xs outline-none focus:border-marca" />
      <div className="flex gap-2">
        {opciones.map(o => (
          <Boton key={o.valor} tono={o.tono} disabled={!valido || ocupado}
            onClick={async () => { setOcupado(true); await onDecidir(o.valor, motivo.trim()); setOcupado(false) }}>{o.texto}</Boton>
        ))}
      </div>
    </div>
  )
}

function Reporte({ r, onCerrar }: { r: ReporteSospechoso; onCerrar: () => void }) {
  return (
    <div className="space-y-2 rounded-2xl border border-aviso/40 bg-aviso-suave p-4 text-xs">
      <div className="flex items-center justify-between">
        <p className="flex items-center gap-1.5 font-bold"><FileWarning className="size-4 text-aviso" /> Borrador de reporte de actividad sospechosa</p>
        <button onClick={onCerrar} aria-label="Cerrar reporte"><X className="size-4" /></button>
      </div>
      <p><b>Para:</b> {r.destinatario} · <b>Estado:</b> {r.estado}</p>
      <ul className="list-disc space-y-0.5 pl-4">{[...new Set(r.hechos)].map(h => <li key={h}>{h}</li>)}</ul>
      <p><b>Analista:</b> {r.analista} · {r.motivo_analista}</p>
      <p className="font-mono text-[10px] break-all text-suave">SHA-256 {r.hash_reporte}</p>
      <p className="text-aviso">{r.aviso}</p>
    </div>
  )
}

function Alertas() {
  const [alertas, setAlertas] = useState<AlertaAml[]>([])
  const [metricas, setMetricas] = useState<MetricasAml | null>(null)
  const [reporte, setReporte] = useState<ReporteSospechoso | null>(null)
  const [error, setError] = useState<string | null>(null)

  const cargar = useCallback(async () => {
    try {
      setError(null)
      const [a, m] = await Promise.all([api.alertas(), api.metricasAml()])
      setAlertas(a); setMetricas(m)
    } catch (e) { setError((e as Error).message) }
  }, [])
  useEffect(() => { void cargar() }, [cargar])

  async function decidir(a: AlertaAml, decision: string, motivo: string) {
    try {
      const r = await api.decidirAlerta(a.alerta_id, decision as 'DESCARTAR' | 'ESCALAR', motivo)
      if (r.reporte_id) setReporte(await api.reporte(r.reporte_id))
      await cargar()
    } catch (e) { setError((e as Error).message) }
  }

  const comb = (metricas?.modelo as { combinado?: { recall: number; tasa_falsos_positivos: number; auc: number } } | null)?.combinado
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-4 gap-2 text-center text-xs">
        {[
          ['Recall (prueba)', comb ? `${Math.round(comb.recall * 100)}%` : '—'],
          ['Falsos positivos', comb ? `${(comb.tasa_falsos_positivos * 100).toFixed(1)}%` : '—'],
          ['Operaciones vistas', metricas?.operaciones_evaluadas ?? '—'],
          ['Pendientes', metricas?.alertas_por_estado?.PENDIENTE ?? 0],
        ].map(([t, v]) => (
          <div key={String(t)} className="rounded-xl bg-fondo p-2"><p className="cifra text-base font-extrabold">{v}</p><p className="text-suave">{t}</p></div>
        ))}
      </div>
      {error && <p className="rounded-xl bg-error-suave p-2 text-xs text-error">{error}</p>}
      <AnimatePresence>{reporte && <Reporte r={reporte} onCerrar={() => setReporte(null)} />}</AnimatePresence>
      {alertas.length === 0 && (
        <p className="rounded-2xl bg-fondo p-4 text-center text-xs text-suave">
          Sin alertas. En el panel de demo use “Simular actividad sospechosa”.
        </p>
      )}
      {alertas.map(a => (
        <motion.article key={a.alerta_id} layout className="space-y-2 rounded-2xl border border-borde bg-superficie p-4">
          <div className="flex items-center gap-2 text-xs">
            <span className={cx('rounded-full px-2 py-0.5 font-bold', NIVEL[a.nivel])}>{a.nivel}</span>
            <span className="cifra font-bold">score {a.score.toFixed(2)}</span>
            <span className="text-suave">reglas {a.score_reglas.toFixed(2)} · modelo {a.score_modelo?.toFixed(2) ?? '—'}</span>
            <span className="ml-auto font-mono text-[11px] text-suave" title="Seudónimo HMAC: el oficial no ve el nombre">{a.seudonimo.slice(0, 14)}…</span>
          </div>
          <p className="text-xs font-semibold">{a.tipologias.map(t => t.codigo.replaceAll('_', ' ').toLowerCase()).join(' · ')}</p>
          <ul className="list-disc space-y-0.5 pl-4 text-xs text-suave">
            {[...new Set(a.explicacion)].slice(0, 3).map(e => <li key={e}>{e}</li>)}
          </ul>
          <p className="text-[11px] text-suave">{a.motor} · {a.operaciones.length} operaciones · la IA solo alerta: decide usted.</p>
          {a.estado === 'PENDIENTE' ? (
            <Decision onDecidir={(d, m) => decidir(a, d, m)} opciones={[
              { valor: 'DESCARTAR', texto: 'Descartar', tono: 'neutro' },
              { valor: 'ESCALAR', texto: 'Escalar al banco (reporte)', tono: 'peligro' },
            ]} />
          ) : (
            <div className="flex items-center gap-2 text-xs">
              <span className={cx('rounded-full px-2 py-0.5 font-bold', a.estado === 'ESCALADA' ? 'bg-error-suave text-error' : 'bg-fondo text-suave')}>{a.estado}</span>
              <span className="text-suave">{a.decision?.motivo}</span>
              {a.reporte_id && (
                <button className="ml-auto font-bold text-marca" onClick={async () => setReporte(await api.reporte(a.reporte_id!))}>Ver reporte</button>
              )}
            </div>
          )}
        </motion.article>
      ))}
    </div>
  )
}

function KycRevision() {
  const { estado } = useApp()
  const [error, setError] = useState<string | null>(null)
  const [hecho, setHecho] = useState<string | null>(null)
  const kyc = estado.kyc
  if (!kyc || kyc.kyc !== 'REVISION_MANUAL' || hecho) {
    return (
      <p className="rounded-2xl bg-fondo p-4 text-center text-xs text-suave">
        {hecho ?? 'No hay casos KYC en revisión. En el panel de demo elija el escenario “PEP” o “Selfie dudosa” y verifique la identidad.'}
      </p>
    )
  }
  async function decidir(decision: string, motivo: string) {
    try {
      const r = await api.decidirKyc(kyc!.usuario_id, decision as 'APROBAR' | 'RECHAZAR', motivo)
      setHecho(`Caso decidido: ${r.kyc}. El usuario lo verá al tocar “Consultar mi caso”.`)
    } catch (e) { setError((e as Error).message) }
  }
  return (
    <div className="space-y-3 rounded-2xl border border-borde bg-superficie p-4 text-xs">
      <div className="flex items-center gap-2">
        <span className={cx('rounded-full px-2 py-0.5 font-bold', NIVEL[kyc.nivel_riesgo_lcft ?? 'MEDIO'])}>Riesgo LC/FT {kyc.nivel_riesgo_lcft}</span>
        <span className="text-suave">Recomienda: {kyc.recomendado_por}</span>
      </div>
      <ul className="space-y-1">
        {kyc.verificado_contra.map(v => (
          <li key={v.fuente} className="flex justify-between gap-2"><span>{v.fuente}</span>
            <span className={cx('font-bold', /COINCIDENCIA$|^PEP$|DUDOSA/.test(v.resultado) && !/SIN_/.test(v.resultado) ? 'text-error' : 'text-marca')}>{v.resultado}</span></li>
        ))}
      </ul>
      <ul className="list-disc pl-4 text-suave">{kyc.motivos.map(m => <li key={m}>{m}</li>)}</ul>
      {error && <p className="text-error">{error}</p>}
      <Decision onDecidir={decidir} opciones={[
        { valor: 'APROBAR', texto: 'Aprobar (debida diligencia reforzada)', tono: 'marca' },
        { valor: 'RECHAZAR', texto: 'Rechazar', tono: 'peligro' },
      ]} />
    </div>
  )
}

function Modelos() {
  const [datos, setDatos] = useState<MonitoreoModelos | null>(null)
  const [simular, setSimular] = useState('')
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const cargar = useCallback(async (s: string) => {
    setCargando(true); setError(null)
    try { setDatos(await api.monitoreoModelos(s || undefined)) } catch (e) { setError((e as Error).message) }
    setCargando(false)
  }, [])
  useEffect(() => { void cargar('') }, [cargar])
  return (
    <div className="space-y-3 text-xs">
      <div className="flex items-center gap-2">
        <label className="text-suave">Demo · simular drift en</label>
        <select value={simular} onChange={e => { setSimular(e.target.value); void cargar(e.target.value) }}
          className="rounded-lg border border-borde bg-superficie px-2 py-1">
          <option value="">ninguno</option>
          {['perfil', 'abandono', 'flujos', 'aml'].map(m => <option key={m}>{m}</option>)}
        </select>
        {cargando && <RefreshCw className="size-3.5 animate-spin text-suave" />}
      </div>
      {error && <p className="text-error">{error}</p>}
      <table className="w-full">
        <thead className="text-left text-suave"><tr><th className="py-1">Modelo</th><th>PSI máx.</th><th>Métrica</th><th>Actual / base</th><th>Estado</th></tr></thead>
        <tbody>
          {datos?.modelos.map(m => (
            <tr key={m.modelo} className="border-t border-borde">
              <td className="py-1.5 font-semibold">{m.modelo}</td>
              <td className="cifra">{m.psi_max?.toFixed(3) ?? '—'} <span className="text-suave">{m.variable_psi_max}</span></td>
              <td>{m.metrica}</td>
              <td className="cifra">{m.valor ?? '—'} / {m.base ?? '—'}</td>
              <td><span className={cx('rounded-full px-2 py-0.5 font-bold', ESTADO_MODELO[m.estado] ?? 'bg-fondo')}>{m.estado}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-suave">PSI &gt; 0,2 = drift. Se ejecuta a diario en el job programado; una alerta abre revisión humana, nunca reentrena sola.</p>
    </div>
  )
}

/** Consola del OFICIAL DE CUMPLIMIENTO del banco fiduciario (rol operador). No es parte de la app del usuario. */
export default function Cumplimiento({ onCerrar }: { onCerrar: () => void }) {
  const [pestana, setPestana] = useState<Pestana>('alertas')
  const pestanas: [Pestana, string, ReactNode][] = [
    ['alertas', 'Alertas AML', <BadgeAlert key="a" className="size-4" />],
    ['kyc', 'KYC en revisión', <Fingerprint key="k" className="size-4" />],
    ['modelos', 'Monitoreo de modelos', <Gauge key="m" className="size-4" />],
  ]
  return (
    <motion.div className="fixed inset-0 z-[60] flex items-center justify-center bg-tinta/50 p-4 backdrop-blur-[2px]"
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onCerrar}>
      <motion.div role="dialog" aria-label="Consola de cumplimiento" onClick={e => e.stopPropagation()}
        initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }}
        className="flex max-h-[90dvh] w-full max-w-3xl flex-col overflow-hidden rounded-3xl bg-fondo shadow-telefono">
        <header className="flex items-center gap-3 border-b border-borde bg-tinta px-5 py-4 text-white">
          <Landmark className="size-5 text-lima" />
          <div className="flex-1">
            <h2 className="font-bold">Consola del oficial de cumplimiento</h2>
            <p className="text-xs text-white/70">Banco fiduciario (sujeto obligado) · rol operador · datos sintéticos</p>
          </div>
          <button onClick={onCerrar} aria-label="Cerrar consola" className="grid size-9 place-items-center rounded-full hover:bg-white/10"><X className="size-5" /></button>
        </header>
        <nav className="flex gap-1 border-b border-borde bg-superficie px-3 py-2">
          {pestanas.map(([id, texto, icono]) => (
            <button key={id} onClick={() => setPestana(id)}
              className={cx('flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-bold transition',
                pestana === id ? 'bg-marca-suave text-marca' : 'text-suave hover:text-tinta')}>{icono}{texto}</button>
          ))}
          <span className="ml-auto flex items-center gap-1 text-[11px] text-suave"><Activity className="size-3.5" /> Todo queda en la bitácora</span>
        </nav>
        <div className="flex-1 overflow-y-auto p-5 sin-scrollbar">
          {pestana === 'alertas' ? <Alertas /> : pestana === 'kyc' ? <KycRevision /> : <Modelos />}
        </div>
      </motion.div>
    </motion.div>
  )
}
