import { motion } from 'motion/react'
import { Download, Eye, FileText, Pencil, ShieldCheck, Timer, Trash2, UserRoundCheck } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { useApp } from '../estado'
import { api, type DatosPersonales, type Politica } from '../lib/api'
import { useLlamada } from '../lib/useLlamada'
import { aparecer, Boton, Campo, Encabezado, Hoja, MensajeError, Plantilla, Titulo, cx } from '../components/ui'

const hora = (iso: string) => new Date(iso).toLocaleString('es-VE', { dateStyle: 'short', timeStyle: 'short' })
const QUIEN: Record<string, string> = { titular: 'Tú', operador: 'Operador de InvierteYa (datos enmascarados)' }
const MOTIVO: Record<string, string> = {
  CONSULTA_DATOS_PERSONALES: 'Consulta', EXPORTACION_DATOS_PERSONALES: 'Exportación',
  RECTIFICACION_DATOS: 'Rectificación', ACCESO_OPERADOR_DATOS: 'Acceso de operador',
}

function Bloque({ icono, titulo, children, i }: { icono: ReactNode; titulo: string; children: ReactNode; i: number }) {
  return (
    <motion.section {...aparecer(i)} className="space-y-3 rounded-3xl bg-superficie p-5 shadow-tarjeta">
      <h2 className="flex items-center gap-2 font-bold"><span className="text-marca">{icono}</span>{titulo}</h2>
      {children}
    </motion.section>
  )
}

/** Centro de privacidad · habeas data (Constitución art. 28): acceso, rectificación, portabilidad,
 *  consentimientos, retención, registro de accesos y supresión. Responde a la retroalimentación S3-3. */
export default function Privacidad() {
  const { estado, ir, actualizar, reiniciar } = useApp()
  const { cargando, error, ejecutar } = useLlamada()
  const [datos, setDatos] = useState<DatosPersonales | null>(null)
  const [politica, setPolitica] = useState<Politica | null>(null)
  const [verPolitica, setVerPolitica] = useState(false)
  const [editando, setEditando] = useState(false)
  const [nombre, setNombre] = useState('')
  const [email, setEmail] = useState('')
  const [confirmarBorrado, setConfirmarBorrado] = useState(false)
  const id = estado.usuario!.usuario_id

  useEffect(() => {
    ejecutar(() => api.datosPersonales(id)).then(d => { if (d) setDatos(d) })
    ejecutar(() => api.politica()).then(p => { if (p) setPolitica(p) })
  }, [ejecutar, id])

  const ident = (datos?.datos_identificacion ?? {}) as Record<string, string | number | null>

  function empezarEdicion() {
    setNombre(String(ident.nombre ?? '')); setEmail(String(ident.email ?? '')); setEditando(true)
  }

  async function guardar() {
    const cambios: { nombre?: string; email?: string } = {}
    if (nombre.trim() !== ident.nombre) cambios.nombre = nombre.trim()
    if (email.trim() !== ident.email) cambios.email = email.trim()
    const d = await ejecutar(() => api.rectificar(id, cambios))
    if (d) {
      setDatos(d); setEditando(false)
      if (cambios.nombre && estado.usuario) actualizar({ usuario: { ...estado.usuario, nombre: cambios.nombre } })
    }
  }

  async function exportar() {
    const x = await ejecutar(() => api.exportar(id))
    if (!x) return
    const url = URL.createObjectURL(new Blob([JSON.stringify(x, null, 2)], { type: 'application/json' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: `invierteya-mis-datos-${id}.json` })
    a.click(); URL.revokeObjectURL(url)
    ejecutar(() => api.datosPersonales(id)).then(d => { if (d) setDatos(d) })
  }

  async function alternarConsentimiento(clave: 'informes_agregados' | 'alertas_ahorro') {
    if (!datos) return
    const c = await ejecutar(() => api.consentimiento(id, {
      informes_agregados: Boolean(datos.consentimientos.informes_agregados),
      alertas_ahorro: Boolean(datos.consentimientos.alertas_ahorro),
      ...{ [clave]: !datos.consentimientos[clave] },
    }))
    if (c) { setDatos({ ...datos, consentimientos: c.consentimientos }); actualizar({ consentimientos: c }) }
  }

  async function suprimir() {
    if (!confirmarBorrado) { setConfirmarBorrado(true); return }
    const r = await ejecutar(() => api.suprimirDatos(id))
    if (r) reiniciar(`Datos suprimidos. Conservamos solo ${r.conservado.length} registros exigidos por la ley, cifrados y seudonimizados.`)
  }

  return (
    <Plantilla encabezado={<Encabezado onAtras={() => ir('portafolio', -1)} />}>
      <div className="space-y-5 pt-2 pb-4 @3xl:grid @3xl:grid-cols-2 @3xl:gap-5 @3xl:space-y-0">
        <motion.div {...aparecer(0)} className="@3xl:col-span-2">
          <Titulo sub="Tus derechos sobre tus datos (Constitución, art. 28): ver, corregir, llevártelos y borrarlos.">
            Centro de privacidad
          </Titulo>
        </motion.div>

        <Bloque i={1} icono={<UserRoundCheck className="size-5" />} titulo="Lo que sabemos de ti">
          {editando ? (
            <div className="space-y-3">
              <Campo etiqueta="Nombre" value={nombre} onChange={e => setNombre(e.target.value)} />
              <Campo etiqueta="Correo" type="email" value={email} onChange={e => setEmail(e.target.value)} />
              <p className="text-xs text-suave">La cédula y la fecha de nacimiento se corrigen con un nuevo KYC.</p>
              <div className="flex gap-2">
                <Boton variante="secundario" className="h-11" onClick={() => setEditando(false)}>Cancelar</Boton>
                <Boton className="h-11" cargando={cargando} onClick={guardar}>Guardar</Boton>
              </div>
            </div>
          ) : (
            <>
              <dl className="space-y-1.5 text-sm">
                {([['Nombre', 'nombre'], ['Correo', 'email'], ['Cédula', 'cedula'], ['Nacimiento', 'fecha_nacimiento']] as const).map(([t, k]) => (
                  <div key={k} className="flex justify-between gap-3">
                    <dt className="text-suave">{t}</dt><dd className="cifra text-right font-semibold">{ident[k] ?? '—'}</dd>
                  </div>
                ))}
                <div className="flex justify-between gap-3">
                  <dt className="text-suave">Identidad</dt>
                  <dd className="text-right font-semibold">{datos?.kyc?.estado === 'APROBADO' ? 'Verificada' : datos?.kyc?.estado ?? '—'}</dd>
                </div>
              </dl>
              {datos?.kyc?.verificado_contra && datos.kyc.verificado_contra.length > 0 && (
                <p className="rounded-2xl bg-fondo p-3 text-xs text-suave">
                  Verificada contra: {datos.kyc.verificado_contra.map(f => f.replace(/\s*\(.*\)\s*$/, '')).join(' · ')}
                </p>
              )}
              <button onClick={empezarEdicion} className="flex items-center gap-1.5 text-sm font-semibold text-marca">
                <Pencil className="size-4" /> Corregir mis datos
              </button>
              {datos && datos.historial_rectificaciones.length > 0 && (
                <p className="text-xs text-suave">Correcciones registradas: {datos.historial_rectificaciones.length}</p>
              )}
            </>
          )}
        </Bloque>

        <Bloque i={2} icono={<ShieldCheck className="size-5" />} titulo="Tus permisos">
          {([['alertas_ahorro', 'Avisos suaves de ahorro (modelo de abandono)'], ['informes_agregados', 'Informes agregados anónimos (k ≥ 10)']] as const).map(([clave, texto]) => (
            <label key={clave} className="flex cursor-pointer items-center justify-between gap-3 rounded-2xl bg-fondo p-3 text-sm">
              <span>{texto}</span>
              <input type="checkbox" className="size-4 accent-[var(--color-marca)]" checked={Boolean(datos?.consentimientos[clave])}
                onChange={() => void alternarConsentimiento(clave)} />
            </label>
          ))}
          <button onClick={() => setVerPolitica(true)} className="flex items-center gap-1.5 text-sm font-semibold text-marca">
            <FileText className="size-4" /> Política de privacidad
            {datos?.politica_privacidad && <span className="font-normal text-suave">· aceptaste la versión {datos.politica_privacidad.version}</span>}
          </button>
        </Bloque>

        <Bloque i={3} icono={<Eye className="size-5" />} titulo="Quién consultó tus datos">
          <ul className="max-h-44 space-y-1.5 overflow-y-auto text-sm sin-scrollbar">
            {[...(datos?.accesos ?? [])].reverse().map((a, i) => (
              <li key={i} className="flex justify-between gap-3">
                <span className={cx(a.quien !== 'titular' && 'font-semibold text-aviso')}>{QUIEN[a.quien] ?? a.quien}
                  <span className="font-normal text-suave"> · {MOTIVO[a.motivo] ?? a.motivo}</span></span>
                <span className="cifra shrink-0 text-xs text-suave">{hora(a.cuando)}</span>
              </li>
            ))}
          </ul>
          <p className="text-xs text-suave">Cada acceso queda también en la bitácora de auditoría encadenada (SHA-256).</p>
        </Bloque>

        <Bloque i={4} icono={<Timer className="size-5" />} titulo="Cuánto tiempo los guardamos">
          <ul className="space-y-2 text-sm">
            {(datos?.retencion ?? []).map(r => (
              <li key={r.categoria} className="rounded-2xl bg-fondo p-3">
                <p className="flex justify-between gap-3 font-semibold"><span>{r.categoria}</span><span className="text-right text-xs text-suave">{r.plazo}</span></p>
                <p className="text-xs text-suave">{r.base_legal} · Si pides borrarlos: {r.al_suprimir.toLowerCase()}</p>
              </li>
            ))}
          </ul>
        </Bloque>

        <motion.section {...aparecer(5)} className="space-y-3 @3xl:col-span-2 @3xl:flex @3xl:gap-3 @3xl:space-y-0">
          <Boton variante="secundario" onClick={exportar} icono={<Download className="size-5" />}>Descargar mis datos (JSON)</Boton>
          <Boton variante="secundario" onClick={suprimir}
            className={cx(confirmarBorrado ? 'border-error bg-error text-white hover:bg-error' : 'text-error hover:border-error hover:bg-error-suave')}
            icono={<Trash2 className="size-5" />}>
            {confirmarBorrado ? 'Toca otra vez para confirmar' : 'Borrar mis datos'}
          </Boton>
        </motion.section>
        {confirmarBorrado && (
          <p className="text-xs text-suave @3xl:col-span-2">
            Se borran tu perfil, respuestas y datos de uso. Por la normativa LC/FT se conservan cifrados la identidad y el registro contable, durante el plazo legal.
          </p>
        )}
        <div className="@3xl:col-span-2"><MensajeError mensaje={error} /></div>
      </div>

      <Hoja abierta={verPolitica} onCerrar={() => setVerPolitica(false)} titulo={`Política de privacidad ${politica?.version ?? ''}`}>
        <ul className="space-y-2 text-sm">
          {(politica?.resumen ?? []).map(t => <li key={t} className="rounded-2xl bg-fondo p-3">{t}</li>)}
        </ul>
        <p className="mt-3 text-xs text-suave">Vigente desde {politica?.vigente_desde}.</p>
      </Hoja>
    </Plantilla>
  )
}
