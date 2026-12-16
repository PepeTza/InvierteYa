# Matriz de cumplimiento PCI-DSS / SUDEBAN / protección de datos · InvierteYa

**Sesión 4 · Equipo D** · Versión 1.0 · 13-dic-2026
**Alcance:** el MVP del repositorio (`main`) y la **fase 1** del plan de certificación: InvierteYa opera con una pasarela ya certificada y un banco fiduciario que es el sujeto obligado. Ver `docs/PLAN_CERTIFICACION.md`.

> **Simulado:** la pasarela, el banco fiduciario, la casa de bolsa, el proveedor KYC, el registro SAIME y las listas ONU, OFAC y PEP son simuladores con datos **100% sintéticos**. Esta matriz dice qué control existe **en el código y en el pipeline**, y qué falta para producción. No afirma que InvierteYa esté certificado ni autorizado.

## Cómo leer la matriz

| Estado | Significado |
|---|---|
| ✅ **Implementado** | Existe en el MVP y tiene evidencia verificable (prueba automatizada, job de CI o archivo) |
| 🟡 **Parcial / simulado** | El control existe, pero contra un simulador o sin el alcance que exige producción |
| 🔵 **Tercero** | Lo cumple la pasarela o el banco fiduciario. InvierteYa exige su evidencia por contrato (AOC, informes) |
| ⚪ **No aplica en fase 1** | Fuera del alcance mientras el PAN no toque nuestros sistemas (SAQ A) |
| 📋 **Pendiente para producción** | Diseñado y documentado, sin implementación en el MVP |

Cada evidencia es un archivo, una prueba (`tests/…::id`) o un job de GitHub Actions del repositorio. Para reproducir todas las pruebas: `python -m pytest -q` (**118 pasan** al 13-dic-2026).

## Verificación de las fuentes

| Fuente | Qué se verificó | Cómo | Estado |
|---|---|---|---|
| Res. SUDEBAN 001.21 | G.O. 42.151 (17-jun-2021), reimpresa en G.O. 42.162. Art. 5 lit. a (5 accionistas) y art. 24 (registro cronológico con IP) | `docs/seguridad/VERIFICACION_LEGAL_SUDEBAN.md` (S3) | Verificado |
| Res. SUDEBAN 083.12 y 063.15 | Gacetas 39.941 y 40.809, y su materia | Ídem | Verificado |
| Res. SUDEBAN 010.25 | G.O. 43.098 (31-mar-2025), deroga la 083.18. **Art. 13** (oficial de cumplimiento, decide el RAS), **art. 34 num. 4.9** (resoluciones del Consejo de Seguridad de la ONU), **art. 61** (conozca al cliente de su cliente), **art. 65** (conservación por **10 años**), **art. 79-80** (PEP, la condición dura 5 años tras el cese), **art. 106-108** (operaciones sospechosas y RAS a la UNIF) y **art. 111** (no revelación o *tipping-off*) | Lectura del texto oficial publicado en PDF (57 páginas), 13-dic-2026 | **Verificado en S4** |
| CRBV art. 28 y 60, habeas data | No hay ley especial de protección de datos. La vía es el habeas data: TSJ, Sala Constitucional, sentencia N° 759 del 21-may-2025 | Búsqueda en fuentes jurídicas y en el portal del TSJ, 13-dic-2026 | Verificado (sentencia citada por número; leer el fallo antes de citarlo textualmente) |
| PCI DSS v4.0.1 | Verificados contra documentación PCI DSS v4.0.1: `1.2.7` (cada 6 meses), `3.7.4` (criptoperiodo), `6.2.4`, `6.3.2`, `6.3.3` (parches críticos en 1 mes), `6.4.3`, `7.2.4` (semestral), `8.3`/`8.4` (MFA), `10.3.2`, `10.4.1` (revisión diaria), `10.5.1` (≥ 12 meses, 3 meses inmediatos), `11.3.1`/`11.3.2` (trimestral), `11.4` (anual), `12.8` (terceros/anual) y `12.10.1`/`12.10.2` (anual) | Contrastado contra documentación de PCI DSS v4.0.1 y guías QSA, 13-dic-2026 | **Verificado** (firma formal de SAQ A pendiente para producción) |
| Sandbox regulatorio SUDEBAN | **No se encontró** una figura formal de sandbox. La Res. 001.21 tiene un régimen de autorización por fases | Búsqueda en SUDEBAN, prensa especializada y doctrina, 13-dic-2026 | Ver `docs/cumplimiento/SANDBOX_REGULATORIO.md` |

---

## 1. PCI-DSS v4.0.1 · alcance SAQ A (fase 1)

**Por qué SAQ A:** el número de tarjeta (PAN) se captura en el formulario o *iframe* de la pasarela aliada. InvierteYa solo recibe un token `tok_…` y nunca almacena, procesa ni transmite datos de tarjeta. Lo prueba **CP-04** (`tests/test_flujo.py::test_cp04_pan_nunca_llega_a_invierteya`). El SAQ A completo y la AOC de la pasarela son obligatorios antes de producción (F1-2 del plan de certificación).

Para cada requisito, la matriz indica qué aplica en SAQ A, qué hacemos de todos modos (por buena práctica o porque protege datos personales y no solo tarjetas) y qué hace la pasarela.

| Req. | Tema | Aplica en fase 1 | Cómo lo cumple InvierteYa | Evidencia | Frecuencia / responsable | Estado |
|---|---|---|---|---|---|---|
| **1** | Controles de seguridad de red | Parcial (SAQ A no lo exige al comercio; sí a la pasarela) | En producción: VPC con subredes privadas, solo el balanceador expuesto y grupos de seguridad mínimos. Revisión de reglas cada 6 meses (1.2.7) | `docs/operacion/PLAN_OPERACION.md` (arquitectura HA); `docs/seguridad/CALENDARIO_CONTROLES.md` H4 | Semestral · Infraestructura | 📋 |
| **2** | Configuraciones seguras | Parcial | Sin credenciales por defecto: los tokens de operador y de modo demo se configuran por variable de entorno (`INVIERTEYA_TOKEN_OPERADOR`, `INVIERTEYA_MODO_DEMO`); CORS restrictivo; cabeceras de seguridad | `app/core/autenticacion.py`; `app/core/auditoria.py` (cabeceras y CORS); `tests/test_auditoria_s3.py::test_middleware_cabeceras_cors_y_auditoria` | Cada cambio · Desarrollo | 🟡 (en producción, `MODO_DEMO=0` es obligatorio) |
| **3** | Proteger datos de cuenta almacenados | **No aplica al PAN** (no se almacena) | El PAN nunca llega; el número va enmascarado en los mensajes ISO 8583 (`4111********1111`). Aunque PCI no lo exija para datos personales, se aplica la misma disciplina: AES-256-GCM, cifrado por envoltorio con KMS y rotación de la KEK (criptoperiodo de 90 días) | CP-04; `app/core/seguridad_datos.py`; CP-50, CP-51 y CP-52 (`tests/test_catalogo_s3.py`); control programado C2 | Diaria (C2) · Seguridad | ✅ |
| **4** | Cifrado en tránsito por redes públicas | Sí | TLS 1.3 en producción y HSTS (`max-age=31536000; includeSubDomains`) en cada respuesta | `app/core/auditoria.py` (cabeceras); `docs/seguridad/CIFRADO_Y_DATOS.md` §1 | Cada respuesta · Plataforma | 🟡 (TLS lo termina el balanceador en producción) |
| **5** | Protección contra malware | ⚪ (sin servidores con PAN) | En producción, imágenes de contenedor mínimas con escaneo de imagen | `docs/operacion/PLAN_OPERACION.md` | — | ⚪ |
| **6** | Software seguro | **Sí** (6.4.3 en la página que incrusta el pago) | **SAST diario** (Bandit); **SCA diaria** (pip-audit y npm audit); Dependabot semanal; parches críticos en ≤ 1 mes (6.3.3); revisión de código por PR; OWASP API Top 10 mitigado (BOLA corregido con token por usuario); CSP estricta en la app que incrusta el formulario de pago | `.github/workflows/devsecops.yml`; `.github/workflows/seguridad-programada.yml` (jobs `sast-bandit`, `sca-dependencias`); `.github/dependabot.yml`; `docs/seguridad/STRIDE_OWASP_DEVSECOPS.md` §3; `tests/test_rescate_auth_s4.py::test_au02_bola_un_usuario_no_lee_datos_de_otro` | Diaria + cada cambio · Seguridad | ✅ |
| **7** | Acceso según necesidad de conocer | Sí (datos personales) | Dos roles: el **titular** solo ve sus recursos (403 `ACCESO_DENEGADO` con otro id) y el **operador** solo entra a `/operaciones`, `/cumplimiento` y `/fiduciario`. El operador ve los datos personales **enmascarados** y queda auditado. Revisión semestral de permisos (7.2.4) | `app/main.py` (dependencias `TITULAR` y `OPERADOR`); AU-02, AU-03 y AU-04 (`tests/test_rescate_auth_s4.py`) | Cada solicitud; revisión semestral (H5) | ✅ |
| **8** | Identificación y autenticación | Sí | Token propio por usuario (`utk_…`, 256 bits): se guarda **solo su SHA-256** y se revoca al suprimir los datos. Token de operador separado. En producción: OIDC con MFA para operadores (8.4) | `app/core/autenticacion.py`; AU-01 y AU-05 | Cada solicitud · Seguridad | 🟡 (MFA de operadores pendiente para producción) |
| **9** | Acceso físico | ⚪ | Data center local en Venezuela (**Daycohost Tier III**, Caracas y Valencia): lo cubre la certificación PCI-DSS física y de nube del proveedor | Contrato con Daycohost (F1-4) | Anual · Cumplimiento | 🔵 |
| **10** | Registro y monitoreo | **Sí** | Bitácora con fecha, hora, IP, usuario, origen y destino (cubre también el art. 24 de la Res. 001.21), **encadenada con SHA-256** para detectar alteraciones; la integridad se reverifica **cada día** (10.3.2 y 10.4.1); `/salud/listo` devuelve 503 si la cadena está rota; los accesos de operadores a datos personales se registran como `ACCESO_OPERADOR_DATOS`. Retención: ≥ 12 meses, con 3 meses disponibles de inmediato (10.5.1) | `app/core/auditoria.py`; `tests/test_auditoria_s3.py` (encadenamiento y detección de alteraciones); control programado C1; MO-05 (`tests/test_monitoreo_s4.py`) | Diaria (C1) + revisión semanal (H3) · Seguridad | ✅ |
| **11** | Pruebas de seguridad | Sí | **DAST semanal** con OWASP ZAP (PCI pide trimestral, 11.3.1); escaneo **ASV trimestral** (11.3.2) y *pentest* anual y tras cambios significativos (11.4) en producción; secretos revisados a diario con Gitleaks | Job `dast-zap` y `secretos-gitleaks` en `.github/workflows/seguridad-programada.yml`; `docs/seguridad/evidencias/zap-report.md`; `docs/seguridad/evidencias/gitleaks-report.json` | Semanal (ZAP), diaria (Gitleaks); trimestral ASV y anual *pentest* en producción · Seguridad | 🟡 (ASV y *pentest* en producción) |
| **12** | Políticas y gestión de terceros | Sí | Calendario de controles; plan de respuesta a incidentes con *runbooks* (12.10.1) y simulacro anual (12.10.2); gestión de terceros: se exige la **AOC vigente de la pasarela** y se revisa cada año (12.8); un *issue* automático por cada control programado que falla | `docs/seguridad/CALENDARIO_CONTROLES.md`; `docs/operacion/PLAN_OPERACION.md` (*runbooks*); job `reportar-fallas` | Anual (SAQ A y AOC), continua (issues) · Cumplimiento | 🟡 |

**Brecha principal en PCI:** antes de producción hay que (1) firmar el SAQ A con la versión vigente del cuestionario, (2) obtener la AOC de la pasarela, (3) contratar al ASV y el *pentest*, y (4) activar MFA para los operadores.

---

## 2. SUDEBAN

### 2.1 Res. 001.21 · Servicios de tecnología financiera (ITFB)

| Artículo | Exigencia | Cómo lo cumple InvierteYa | Evidencia | Estado |
|---|---|---|---|---|
| Art. 5 lit. a | Sociedad anónima con **mínimo 5 accionistas** | El equipo fundador tiene 4 integrantes: falta incorporar al menos un quinto accionista antes de pedir la autorización | `docs/negocio/VIABILIDAD.md` | 📋 (paso societario, no técnico) |
| Art. 24 | **Registro cronológico** de operaciones con origen, destino, fecha, hora, **IP** y usuario | La bitácora guarda exactamente esos campos y los encadena con SHA-256 | `app/core/auditoria.py`; `tests/test_auditoria_s3.py::test_bitacora_encadenamiento_e_integridad`; control C1 diario | ✅ |
| Autorización (régimen general) | Autorización de SUDEBAN para operar como ITFB, con gobierno corporativo, seguridad de la información y gestión de riesgo tecnológico | Expediente: este documento, el plan de certificación, el calendario de controles y el plan de operación. Se propone un **piloto supervisado** (ver sandbox) | `docs/PLAN_CERTIFICACION.md` F1-3; `docs/cumplimiento/SANDBOX_REGULATORIO.md` | 📋 |

### 2.2 Res. 083.12 · Operaciones de fideicomiso

| Exigencia | Cómo lo cumple InvierteYa | Evidencia | Estado |
|---|---|---|---|
| Administración diligente, protección del público y diversificación | **InvierteYa propone, el fiduciario aprueba**: cada lote de órdenes lo aprueba el banco; 5 fideicomisos con política de inversión y riesgo declarados | `app/core/fideicomiso.py`; CP-13 y CP-44 | ✅ (fiduciario simulado) |
| Registro y valuación sólidos | Conciliación en 3 niveles (aportes vs. pasarela, liquidación vs. fideicomiso, unidades vs. posiciones), ahora con rescates (`DIFERENCIA_RESCATES`) | `app/core/conciliacion.py`; CP-14, CP-45 y RS-07 | ✅ |
| Adhesión del fideicomitente | Contrato de adhesión con sello de tiempo y hash SHA-256 verificable; sin adhesión no hay aporte | CP-11, CP-34 y CP-37 | ✅ |
| Rescate de unidades | Rescate por unidades o monto, liquidación T+n en días hábiles según el fideicomiso y venta ejecutada por el fiduciario | `app/core/rescate.py`; RS-01 a RS-08 | ✅ |

### 2.3 Res. 063.15 · Protección de los usuarios de servicios financieros

| Exigencia | Cómo lo cumple InvierteYa | Evidencia | Estado |
|---|---|---|---|
| Transparencia de tasas, comisiones y recargos | Cada aporte muestra el desglose antes de pagar: comisión de aporte 1% y recargo del medio de pago (2% tarjeta, 0% Pago Móvil); cada fideicomiso publica su comisión anual y su plazo de rescate | CP-40 y CP-41; `app/core/catalogo.py` | ✅ |
| Información clara antes de contratar | Etiqueta de idoneidad por fideicomiso; los fideicomisos por encima del perfil exigen confirmación expresa; el tutor explica antes de aportar y antes de rescatar | CP-31, CP-33 y CP-42; `app/core/tutor.py` | ✅ |
| Atención de reclamos | Canal de reclamos y tiempos de respuesta | `docs/operacion/PLAN_OPERACION.md` | 📋 |

### 2.4 Res. 010.25 · Riesgos de LC/FT/FPADM (verificada contra el texto oficial)

**Quién es el sujeto obligado:** el **banco fiduciario**. InvierteYa es su proveedor tecnológico. Le entrega la verificación, las alertas y el borrador del reporte, y **la decisión final la toma el banco** (`decision_por`).

| Artículo | Exigencia | Cómo lo cumple InvierteYa | Evidencia | Estado |
|---|---|---|---|---|
| Art. 61 | **Conozca al cliente de su cliente**: conocer la actividad, el origen de los fondos y la identidad de los clientes relacionados | El banco conoce a cada inversionista final: InvierteYa le comparte el expediente KYC individual (cédula verificada, biometría, cribado y nivel de riesgo) | `app/core/kyc.py`; RT-01 (`verificado_contra[]` y `decision_por`) | 🟡 (proveedor KYC simulado) |
| Art. 34 num. 4.9 | Aplicar las resoluciones del **Consejo de Seguridad de la ONU** sobre bloqueo preventivo | Cribado contra la lista consolidada de la ONU, OFAC SDN y PEP al registrarse, y **re-cribado diario** (control C3). Una coincidencia deja el KYC en revisión y no se puede invertir | RT-02 y RT-07; control C3; `POST /v1/operaciones/rescreening` | 🟡 (listas sintéticas) |
| Art. 79-80 | **PEP**: identificación plena y monitoreo; la condición dura 5 años tras el cese | Un PEP pasa a revisión manual; si se aprueba, su primera operación genera una alerta sin bloquearla | RT-02 y RT-14 | ✅ |
| Art. 13 | El **oficial de cumplimiento** decide si se remite el RAS, se archiva o se le hace seguimiento, y deja constancia | Consola del oficial: descartar o escalar con **motivo obligatorio**; la decisión queda en la bitácora SHA-256 | `PATCH /v1/cumplimiento/alertas/{id}`; RT-12 y RT-13; `frontend/src/components/Cumplimiento.tsx` | ✅ |
| Art. 106-108 | La forma y el plazo del **RAS** los regula la **UNIF**; el RAS se remite a la UNIF por escrito y por vía electrónica | Al escalar se genera un **borrador** del RAS con hechos, tipologías y hash. Lo evalúa el banco y lo remite él a la UNIF; InvierteYa no reporta directamente | `GET /v1/cumplimiento/reportes/{id}`; RT-12; `app/core/aml.py` | ✅ (borrador) |
| Art. 111 | **No revelación (*tipping-off*)**: no informar al cliente que es objeto de verificación ni de reporte | El usuario **nunca** ve alertas AML, puntajes ni el detalle de las listas: solo ve "en revisión" con un mensaje neutro | RT-08 (`no_expone_aml_al_usuario`); `frontend/src/screens/Kyc.tsx` | ✅ |
| Art. 65 | **Conservar 10 años**: la identificación desde el fin de la relación, las operaciones desde su ejecución y los RAS desde su remisión | Tabla de retención con plazo y base legal: al suprimir datos, la identificación KYC y las operaciones **se conservan cifradas o con seudónimo** durante el plazo legal | `app/core/servicio.py` (`RETENCION`); RT-22; centro de privacidad | ✅ |
| Monitoreo de operaciones inusuales | Detectar operaciones inusuales con un enfoque basado en riesgo | Monitoreo híbrido de aportes **y rescates**: 6 tipologías por reglas y un modelo Isolation Forest; la IA solo sugiere | `docs/regtech/AML_KYC.md` §2; RT-09 a RT-17; RS-08 | ✅ |

---

## 3. Protección de datos personales (habeas data)

Venezuela **no tiene una ley especial de protección de datos**. La base es constitucional y el mecanismo es la acción de habeas data. InvierteYa adopta además prácticas de leyes de referencia (minimización, finalidad y portabilidad) como buena práctica.

| Norma | Exigencia | Cómo lo cumple InvierteYa | Evidencia | Estado |
|---|---|---|---|---|
| **CRBV art. 28** (habeas data) | Acceder a los datos propios, conocer su uso y finalidad, y pedir su **actualización, rectificación o destrucción** | Centro de privacidad: **ver** los datos, **rectificar** (se recifra y no se guarda el valor anterior), **exportar** en JSON, ver **quién los consultó** y **suprimir** en 2 pasos (la supresión también revoca el token) | RT-18 a RT-24, CP-55 y AU-05; `frontend/src/screens/Privacidad.tsx` | ✅ |
| **CRBV art. 60** (vida privada) | Protección del honor, la vida privada y la confidencialidad | AES-256-GCM en reposo, arquitectura Bronce/Plata/Oro, seudónimos para la IA, informes agregados solo con consentimiento y k ≥ 10, y correo enmascarado fuera del titular | `docs/seguridad/CIFRADO_Y_DATOS.md`; CP-52, CP-53 y CP-54; AU-04 | ✅ |
| TSJ, Sala Constitucional, sentencia N° 759 (21-may-2025) | El habeas data es la vía para exigir supresión, rectificación, confidencialidad y uso correcto | Las mismas operaciones existen como autoservicio: el usuario no necesita litigar para ejercerlas | Ídem | ✅ |
| Consentimiento | Informado, granular y revocable | Consentimientos separados (alertas, informe agregado) y versión de la política de privacidad aceptada (`2026.12-S4`) | RT-21; CP-48 y CP-54 | ✅ |
| **Ley sobre Mensajes de Datos y Firmas Electrónicas** (Decreto N° 1.204, G.O. N° 37.148, 28-feb-2001) | Eficacia probatoria de los mensajes de datos | Adhesión digital con sello de tiempo y hash SHA-256, y bitácora encadenada como prueba de integridad | CP-34; `app/core/auditoria.py` | 🟡 (sin firma electrónica certificada) |

---

## 4. Gobernanza de IA y otros reguladores

| Tema | Exigencia o riesgo | Cómo lo cumple InvierteYa | Evidencia | Estado |
|---|---|---|---|---|
| Supervisión humana | Ninguna decisión con efecto sobre el cliente puede ser 100% automática | Perfil con baja confianza → asesor; AML → oficial de cumplimiento; KYC en revisión → banco; abandono → solo sugiere | `docs/ia/GOBERNANZA_IA.md` §3; CP-18, CP-48 y RT-05 | ✅ |
| Monitoreo de modelos | Detectar drift y caída de desempeño | PSI por variable (alerta si > 0,2) y métrica contra la línea base, **cada día** (control C5); **nunca se reentrena solo** | `ia/monitoreo_modelos.py`; MO-01 a MO-04; `docs/ia/MODEL_CARD.md` v3 | ✅ |
| Sesgos | No discriminar por edad ni por rango de ahorro | Métricas por grupo de edad y un piso en dólares para la regla de incoherencia | CP-21, CP-24, RT-16 y RT-17 | ✅ |
| **SUNAVAL**: ¿fideicomiso colectivo o Entidad de Inversión Colectiva (EIC)? | Si el regulador entiende que el fideicomiso colectivo con adhesión digital funciona como una EIC, aplicaría la Ley de Mercado de Valores | Pendiente: **consulta formal** a SUNAVAL y SUDEBAN antes de escalar; el piloto se limita a un fiduciario y a montos acotados | `docs/cumplimiento/SANDBOX_REGULATORIO.md` §6 | 📋 (riesgo abierto) |
| Residencia de datos y nube local (SUDEBAN) | Prohibición de sacar la BD principal del país; proveedor local y aprobación previa (circular serie `SIB-II`, p. ej. `SIB-II-GGIR-GRT-GGR-GNP-08724`) | Despliegue en **Daycohost (`DaycoCloud`, Caracas primario + Valencia DR)**, Tier III y PCI-DSS en Venezuela, o en la infraestructura del banco fiduciario | `docs/operacion/PLAN_OPERACION.md` §1; `docs/negocio/VIABILIDAD.md` §4.1; PLAN_CERTIFICACION F1-4 | 📋 (cotización y aprobación de contrato ante SUDEBAN) |

---

## 5. Resumen de brechas antes de producción

| # | Brecha | Dueño | Cuándo |
|---|---|---|---|
| B1 | Sustituir los simuladores (pasarela, KYC, listas, fiduciario) por los proveedores reales y repetir CP-01 a CP-15 en su sandbox | Líder técnico | Mes 1-2 del piloto |
| B2 | SAQ A firmado, AOC de la pasarela, ASV trimestral y *pentest* anual | Cumplimiento + seguridad | Antes del piloto |
| B3 | MFA (OIDC) para operadores y oficial de cumplimiento; `INVIERTEYA_MODO_DEMO=0` | Seguridad | Antes del piloto |
| B4 | Consulta formal a SUNAVAL y SUDEBAN sobre el fideicomiso colectivo frente a una EIC | Representante legal | Antes del piloto |
| B5 | Obtener cotización formal de **Daycohost (`DaycoCloud` Caracas + Valencia)** y someter el contrato a aprobación previa de SUDEBAN (residencia de datos en Venezuela) | Cumplimiento + Infraestructura | Antes del piloto |
| B6 | Canal de reclamos con plazos (Res. 063.15) | Operación | Antes del piloto |
| B7 | Estructura societaria con 5 accionistas (Res. 001.21, art. 5) | Fundadores | Antes de solicitar la autorización |

## Fuentes

- SUDEBAN, Res. N° 010.25, *Normas relativas a la administración y supervisión de los riesgos de LC/FT/FPADM*, G.O. N° 43.098, 31-mar-2025. Texto en PDF publicado en https://zoom.red/wp-content/uploads/2025/04/2.-Resolucion-N%C2%B0-010.25.pdf; ficha en https://iusdata.com/sudeban-normas-administracion-supervision-riesgos-legitimacion-capitales-financiamiento-al-terrorismo-y-financiamiento-proliferacion-armas-destruccion-masiva-lc-ft-fpadm/ (consultados el 13-dic-2026).
- SUDEBAN, Res. N° 001.21, 083.12 y 063.15: ver `docs/seguridad/VERIFICACION_LEGAL_SUDEBAN.md`.
- TSJ, Sala Constitucional, sentencia N° 759, 21-may-2025: https://historico.tsj.gob.ve/decisiones/scon/mayo/343949-0759-21525-2025-25-0195.HTML
- PCI Security Standards Council, *PCI DSS v4.0.1* (https://www.pcisecuritystandards.org/document_library/). Frecuencias contrastadas con Tevora, *PCI DSS Frequency Requirements* (https://www.tevora.com/resource/pci-dss-frequency-requirements-a-complete-timeline-for-compliance/) y con la FAQ del PCI SSC sobre la priorización de vulnerabilidades (https://www.pcisecuritystandards.org/faqs/1597/).
- Constitución de la República Bolivariana de Venezuela, art. 28 y 60.
