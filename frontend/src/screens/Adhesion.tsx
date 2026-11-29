import { AnimatePresence, motion } from 'motion/react'
import {
  AlertTriangle, Check, ChevronDown, Coins, FileSignature, Landmark, ShieldAlert, ShieldCheck,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useApp } from '../estado'
import { api, type Fideicomiso } from '../lib/api'
import { useLlamada } from '../lib/useLlamada'
import {
  aparecer, BarraComposicion, Boton, Encabezado, MensajeError, Plantilla, Simulado,
  TarjetaTutor, Titulo, cx,
} from '../components/ui'

const PUNTOS = [
  { icono: Landmark, titulo: 'Lo administra un banco', texto: 'Banco fiduciario regulado por SUDEBAN.' },
  { icono: ShieldCheck, titulo: 'Tu dinero está aparte', texto: 'Patrimonio separado del banco y de InvierteYa.' },
  { icono: Coins, titulo: 'Recibes unidades', texto: 'Cada aporte se convierte en unidades de participación.' },
]

function clausulas(f: Fideicomiso | undefined) {
  return [
    `El Usuario se adhiere como fideicomitente y beneficiario del fideicomiso ${f?.nombre ?? 'seleccionado'}.`,
    'El Banco Fiduciario administra el patrimonio autónomo según la política de inversión publicada en el catálogo.',
    'InvierteYa propone las órdenes de inversión por lote; el Fiduciario las aprueba antes de ejecutarlas.',
    'El retiro se realiza mediante el rescate de unidades en el plazo publicado para este fideicomiso.',
    'El Usuario autoriza compartir el resultado de su verificación de identidad con el Fiduciario (prevención LC/FT).',
  ]
}

export default function Adhesion() {
  const { estado, ir, actualizar } = useApp()
  const { cargando, error, ejecutar } = useLlamada()
  const [acepta, setAcepta] = useState(false)
  const [confirmaRiesgo, setConfirmaRiesgo] = useState(false)
  const [verContrato, setVerContrato] = useState(false)
  const cargado = useRef(false)
  const catalogo = estado.catalogo
  const firmada = estado.adhesion

  useEffect(() => {
    if (cargado.current || catalogo) return
    cargado.current = true
    ejecutar(() => api.catalogo(estado.usuario!.usuario_id)).then(c => {
      if (c) actualizar({ catalogo: c })
      else cargado.current = false
    })
  }, [ejecutar, actualizar, catalogo, estado.usuario])

  const elegido = catalogo?.fideicomisos.find(f => f.id === estado.fideicomisoElegido)
  const fideicomiso = elegido
    ?? catalogo?.fideicomisos.find(f => f.id === estado.perfil?.fideicomiso_recomendado)
    ?? catalogo?.fideicomisos[0]
  const yaFirmada = Boolean(fideicomiso?.adhesion_firmada)
  const adicional = catalogo?.fideicomisos.find(f => f.id === 'rf_usd' && !f.adhesion_firmada && f.id !== fideicomiso?.id)

  async function firmarAdicional(id: string) {
    const r = await ejecutar(() => api.adhesion(estado.usuario!.usuario_id, id, false))
    if (r) {
      const c = await ejecutar(() => api.catalogo(estado.usuario!.usuario_id))
      actualizar({ catalogo: c ?? catalogo })
    }
  }

  async function firmar() {
    if (!fideicomiso) return
    const r = await ejecutar(() => api.adhesion(estado.usuario!.usuario_id, fideicomiso.id, confirmaRiesgo))
    if (r) {
      const c = await ejecutar(() => api.catalogo(estado.usuario!.usuario_id))
      actualizar({
        adhesion: r,
        usuario: { ...estado.usuario!, adhesion_firmada: true },
        catalogo: c ?? catalogo,
      })
    }
  }

  if (firmada || yaFirmada) {
    return (
      <Plantilla encabezado={<Encabezado onAtras={() => ir('portafolio', -1)} />}
        pie={<>
          <MensajeError mensaje={error} />
          <Boton onClick={() => ir('tarjeta')}>Agregar método de pago</Boton>
          <Boton variante="secundario" onClick={() => ir('portafolio')}>Ir al portafolio</Boton>
        </>}>
        <div className="flex flex-col items-center gap-6 pt-8 text-center">
          <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', stiffness: 260, damping: 15 }}
            className="grid size-20 place-items-center rounded-full bg-marca text-white shadow-[0_12px_30px_-10px_rgb(15_122_85/0.7)]">
            <motion.span initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ delay: 0.2 }}>
              <Check className="size-10" strokeWidth={3} />
            </motion.span>
          </motion.div>
          <motion.div {...aparecer(1)}>
            <Titulo sub={firmada ? `Firmaste ${firmada.nombre_fideicomiso ?? 'tu fideicomiso'}.` : 'Ya eres parte del fideicomiso.'}>
              ¡Contrato firmado!
            </Titulo>
          </motion.div>
          {firmada && (
            <div className="w-full space-y-2 rounded-3xl bg-superficie p-5 text-left shadow-tarjeta">
              <p className="flex items-center gap-2 text-sm font-bold text-marca"><FileSignature className="size-4" /> Sello de tiempo y hash SHA-256</p>
              <p className="cifra text-xs break-all text-suave">{firmada.sello_tiempo}</p>
              <p className="font-mono text-xs break-all">{firmada.hash_adhesion}</p>
              <p className="text-[11px] text-suave">{firmada.algoritmo_hash} · {firmada.base_legal}</p>
              {firmada.confirmacion_riesgo_extra && (
                <p className="flex items-start gap-1.5 rounded-xl bg-aviso-suave p-2 text-xs text-aviso">
                  <ShieldAlert className="mt-px size-3.5 shrink-0" /> Confirmaste expresamente invertir por encima de tu perfil.
                </p>
              )}
            </div>
          )}
          {adicional && (
            <div className="w-full space-y-3 rounded-3xl bg-superficie p-5 text-left shadow-tarjeta">
              <p className="text-sm font-semibold">
                Para el reparto <b>70/30</b> también necesitas adhesión a <b>{adicional.nombre}</b>.
              </p>
              <p className="text-xs text-suave">Cada fideicomiso se firma por separado; tu dinero solo entra a los que aceptes.</p>
              <Boton variante="secundario" cargando={cargando} onClick={() => void firmarAdicional(adicional.id)}>
                Firmar {adicional.nombre}
              </Boton>
            </div>
          )}
          <div className="w-full text-left"><TarjetaTutor leccion={firmada?.leccion ?? estado.leccionAdhesion} retraso={0.4} /></div>
        </div>
      </Plantilla>
    )
  }

  return (
    <Plantilla
      encabezado={<Encabezado onAtras={() => ir('explorar', -1)} />}
      pie={<>
        <MensajeError mensaje={error} />
        <Boton onClick={firmar} disabled={!acepta || !fideicomiso || (fideicomiso?.requiere_confirmacion_riesgo && !confirmaRiesgo)}
          cargando={cargando} icono={<FileSignature className="size-5" />}>
          Firmar contrato
        </Boton>
      </>}
    >
      <div className="space-y-6 pt-4">
        <motion.div {...aparecer(0)}>
          <Titulo sub="Así funciona donde vivirá tu inversión.">Únete al fideicomiso</Titulo>
        </motion.div>

        {fideicomiso && (
          <motion.section {...aparecer(1)} className="space-y-4 rounded-3xl bg-superficie p-5 shadow-tarjeta">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold tracking-wide text-marca uppercase">Fideicomiso elegido</p>
                <h2 className="mt-1 text-xl font-extrabold">{fideicomiso.nombre}</h2>
              </div>
              <button onClick={() => ir('explorar', -1)} className="text-xs font-bold text-marca hover:underline">Cambiar</button>
            </div>
            <BarraComposicion composicion={fideicomiso.composicion} />
            <p className="text-xs text-suave">
              Riesgo {fideicomiso.riesgo}/5 · {fideicomiso.horizonte} · rescate {fideicomiso.rescate_dias} ·
              comisión anual {fideicomiso.comision_anual_pct}%
            </p>
            {fideicomiso.requiere_confirmacion_riesgo && (
              <div className="space-y-3 rounded-2xl bg-aviso-suave p-3">
                <p className="flex items-start gap-2 text-sm font-semibold text-aviso">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0" /> Este fideicomiso está por encima de tu perfil.
                  Puedes continuar, pero debes confirmarlo expresamente.
                </p>
                <label className="flex cursor-pointer items-start gap-2 text-sm">
                  <input type="checkbox" className="mt-0.5 accent-[var(--color-marca)]" checked={confirmaRiesgo}
                    onChange={e => setConfirmaRiesgo(e.target.checked)} />
                  <span>Confirmo que entiendo el riesgo y quiero invertir de todos modos.</span>
                </label>
              </div>
            )}
          </motion.section>
        )}

        <ul className="space-y-3 @3xl:grid @3xl:grid-cols-3 @3xl:gap-4 @3xl:space-y-0">
          {PUNTOS.map(({ icono: Icono, titulo, texto }, i) => (
            <motion.li key={titulo} {...aparecer(i + 2)} className="flex gap-3.5">
              <span className="grid size-11 shrink-0 place-items-center rounded-2xl bg-marca-suave text-marca">
                <Icono className="size-5" />
              </span>
              <div><p className="font-semibold">{titulo}</p><p className="text-sm text-suave">{texto}</p></div>
            </motion.li>
          ))}
        </ul>

        <motion.div {...aparecer(5)} className="overflow-hidden rounded-2xl border border-borde bg-superficie">
          <button onClick={() => setVerContrato(v => !v)} aria-expanded={verContrato}
            className="flex w-full items-center justify-between p-4 text-left text-sm font-semibold">
            <span className="flex items-center gap-2">Contrato de adhesión <Simulado>Sintético</Simulado></span>
            <motion.span animate={{ rotate: verContrato ? 180 : 0 }}><ChevronDown className="size-5 text-suave" /></motion.span>
          </button>
          <AnimatePresence initial={false}>
            {verContrato && (
              <motion.ol initial={{ height: 0 }} animate={{ height: 'auto' }} exit={{ height: 0 }}
                className="list-decimal space-y-2 overflow-hidden pr-4 pl-9 text-[13px] leading-relaxed text-suave">
                {clausulas(fideicomiso).map(c => <li key={c}>{c}</li>)}
                <li className="list-none pb-4" />
              </motion.ol>
            )}
          </AnimatePresence>
        </motion.div>

        <motion.label {...aparecer(6)} className="flex cursor-pointer items-start gap-3">
          <input type="checkbox" className="peer sr-only" checked={acepta} onChange={e => setAcepta(e.target.checked)} />
          <span className={cx('mt-0.5 grid size-6 shrink-0 place-items-center rounded-lg border-2 transition-colors peer-focus-visible:ring-2 peer-focus-visible:ring-marca',
            acepta ? 'border-marca bg-marca text-white' : 'border-borde bg-superficie')}>
            {acepta && <Check className="size-4" strokeWidth={3} />}
          </span>
          <span className="text-sm">Leí y acepto el contrato de adhesión a <b>{fideicomiso?.nombre ?? 'este fideicomiso'}</b>.</span>
        </motion.label>
      </div>
    </Plantilla>
  )
}
