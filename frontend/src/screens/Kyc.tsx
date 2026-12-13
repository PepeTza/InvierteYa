import { AnimatePresence, motion } from 'motion/react'
import { Check, Clock, IdCard, Landmark, ScanFace, ShieldAlert, ShieldCheck, ListChecks } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useApp } from '../estado'
import { api, type KycOut } from '../lib/api'
import { useLlamada } from '../lib/useLlamada'
import { aparecer, Boton, Campo, Encabezado, MensajeError, Plantilla, Simulado, Titulo, cx } from '../components/ui'

// Contrato S4 §4: el proveedor KYC aliado verifica y RECOMIENDA; decide el banco fiduciario (sujeto obligado).
const PASOS = [
  { icono: IdCard, titulo: 'Cédula contra el SAIME', detalle: 'Que exista y coincida tu fecha de nacimiento' },
  { icono: ScanFace, titulo: 'Selfie y prueba de vida', detalle: 'Que seas tú y estés presente' },
  { icono: ListChecks, titulo: 'Listas ONU, OFAC y PEP', detalle: 'Cribado exigido por la normativa LC/FT' },
]
const POR_DEFECTO = { cedula: 'V-12345678', selfie: 'sel_demo_ok' }

/** Nombre corto de la fuente para el usuario: "SAIME (registro de identidad · simulado)" -> "SAIME". */
const fuenteCorta = (f: string) => f.replace(/\s*\(.*\)\s*$/, '')

function Resultado({ kyc }: { kyc: KycOut }) {
  const aprobado = kyc.kyc === 'APROBADO'
  const revision = kyc.kyc === 'REVISION_MANUAL'
  const Icono = aprobado ? ShieldCheck : revision ? Clock : ShieldAlert
  return (
    <motion.section initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
      className={cx('space-y-4 rounded-3xl border p-5',
        aprobado ? 'border-marca/30 bg-marca-suave' : revision ? 'border-aviso/30 bg-aviso-suave' : 'border-error/30 bg-error-suave')}>
      <div className="flex items-center gap-3">
        <span className={cx('grid size-11 place-items-center rounded-2xl text-white',
          aprobado ? 'bg-marca' : revision ? 'bg-aviso' : 'bg-error')}><Icono className="size-6" /></span>
        <div>
          <p className="font-bold">
            {aprobado ? 'Identidad verificada' : revision ? 'Tu caso está en revisión' : 'No pudimos abrir tu cuenta'}
          </p>
          <p className="text-sm text-suave">
            {aprobado ? 'Decidió el banco fiduciario con la verificación del proveedor KYC.'
              : revision ? 'Un oficial de cumplimiento del banco fiduciario revisará tu caso.'
                : 'El banco fiduciario no aprobó la apertura. Puedes escribir a soporte.'}
          </p>
        </div>
      </div>
      <div className="rounded-2xl bg-superficie/80 p-4">
        <p className="mb-2 text-xs font-bold tracking-wide text-suave uppercase">Verificado contra</p>
        <ul className="space-y-1.5">
          {kyc.verificado_contra.map(v => (
            <li key={v.fuente} className="flex items-center gap-2 text-sm">
              {/* Solo se muestra el resultado de cada fuente si se aprobó: el detalle de listas lo maneja el banco. */}
              <Check className={cx('size-4 shrink-0', aprobado ? 'text-marca' : 'text-suave')} strokeWidth={3} />
              <span className="flex-1">{fuenteCorta(v.fuente)}</span>
              {aprobado && v.puntaje != null && <span className="cifra text-xs text-suave">{Math.round(v.puntaje * 100)}%</span>}
            </li>
          ))}
        </ul>
        <p className="mt-3 flex items-start gap-2 text-xs text-suave">
          <Landmark className="mt-0.5 size-3.5 shrink-0 text-marca" />
          Fuentes y proveedor simulados. Recomienda el proveedor KYC aliado; decide el banco fiduciario (sujeto obligado).
          {aprobado && kyc.proximo_cribado && <> Volvemos a revisar las listas cada mes.</>}
        </p>
      </div>
    </motion.section>
  )
}

export default function Kyc() {
  const { estado, ir, actualizar } = useApp()
  const { cargando, error, ejecutar } = useLlamada()
  const demo = estado.kycDemo ?? POR_DEFECTO
  const [cedula, setCedula] = useState(demo.cedula)
  const [nacimiento, setNacimiento] = useState('2002-03-15')
  // -1: sin empezar · 0..2: verificando el paso i · 3: con resultado
  const [fase, setFase] = useState(estado.kyc ? 3 : -1)
  const kyc = estado.kyc
  const valido = /^[VE]-\d{6,9}$/.test(cedula.trim()) && /^\d{4}-\d{2}-\d{2}$/.test(nacimiento)

  useEffect(() => { if (estado.kycDemo) setCedula(estado.kycDemo.cedula) }, [estado.kycDemo])

  async function verificar() {
    actualizar({ kyc: undefined })
    for (let i = 0; i < PASOS.length; i++) {
      setFase(i)
      await new Promise(r => setTimeout(r, 750))
    }
    const r = await ejecutar(() => api.kyc(estado.usuario!.usuario_id, {
      cedula: cedula.trim().toUpperCase(), fecha_nacimiento: nacimiento, selfie_token: demo.selfie,
    }))
    if (!r) { setFase(-1); return }
    actualizar({ kyc: r })
    setFase(3)
  }

  /** Tras la decisión del oficial (vista de cumplimiento), el usuario consulta el estado. */
  async function consultarDecision() {
    const d = await ejecutar(() => api.datosPersonales(estado.usuario!.usuario_id))
    if (d?.kyc && kyc) actualizar({ kyc: { ...kyc, kyc: d.kyc.estado as KycOut['kyc'], kyc_aprobado: d.kyc.estado === 'APROBADO' } })
  }

  const pie = kyc?.kyc === 'APROBADO'
    ? <Boton onClick={() => ir('cuestionario')}>Continuar</Boton>
    : kyc?.kyc === 'REVISION_MANUAL'
      ? <Boton variante="secundario" cargando={cargando} onClick={consultarDecision}>Consultar mi caso</Boton>
      : kyc?.kyc === 'RECHAZADO'
        ? <Boton variante="secundario" onClick={() => ir('bienvenida', -1)}>Volver al inicio</Boton>
        : <Boton onClick={verificar} cargando={fase >= 0 && fase < 3} disabled={!valido}>Verificar identidad</Boton>

  return (
    <Plantilla
      encabezado={<Encabezado onAtras={() => ir('registro', -1)} pasoActual={1} totalPasos={3} derecha={<Simulado />} />}
      pie={pie}
    >
      <div className="space-y-6 pt-4">
        <motion.div {...aparecer(0)}>
          <Titulo sub="Lo exige la normativa contra la legitimación de capitales. Datos de prueba: no uses tu cédula real.">
            Verifica tu identidad
          </Titulo>
        </motion.div>

        {!kyc && (
          <motion.div {...aparecer(1)} className="space-y-4 @2xl:grid @2xl:grid-cols-2 @2xl:gap-4 @2xl:space-y-0">
            <Campo etiqueta="Cédula" value={cedula} onChange={e => setCedula(e.target.value)} placeholder="V-12345678"
              disabled={fase >= 0} />
            <Campo etiqueta="Fecha de nacimiento" type="date" value={nacimiento} onChange={e => setNacimiento(e.target.value)}
              disabled={fase >= 0} />
          </motion.div>
        )}

        <div className="space-y-3">
          {PASOS.map(({ icono: Icono, titulo, detalle }, i) => {
            const listo = fase > i
            const activo = fase === i
            return (
              <motion.div key={titulo} {...aparecer(i + 2)}
                className={cx('relative flex items-center gap-4 overflow-hidden rounded-3xl border bg-superficie p-4 transition-colors',
                  listo ? 'border-marca/40' : activo ? 'border-marca' : 'border-borde')}>
                <div className={cx('grid size-12 place-items-center rounded-2xl transition-colors',
                  listo ? 'bg-marca text-white' : 'bg-marca-suave text-marca')}>
                  {listo
                    ? <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }}><Check className="size-6" strokeWidth={3} /></motion.div>
                    : <Icono className="size-6" />}
                </div>
                <div>
                  <p className="font-semibold">{titulo}</p>
                  <p className="text-sm text-suave">{activo ? 'Consultando…' : detalle}</p>
                </div>
                {activo && (
                  <motion.div className="absolute inset-y-0 w-24 bg-gradient-to-r from-transparent via-marca/15 to-transparent"
                    initial={{ left: '-30%' }} animate={{ left: '110%' }}
                    transition={{ duration: 1, repeat: Infinity, ease: 'linear' }} />
                )}
              </motion.div>
            )
          })}
        </div>

        <AnimatePresence>{kyc && <Resultado kyc={kyc} />}</AnimatePresence>
        <MensajeError mensaje={error} />
      </div>
    </Plantilla>
  )
}
