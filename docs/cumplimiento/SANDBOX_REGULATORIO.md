# Propuesta de sandbox regulatorio (piloto supervisado) · InvierteYa

**Sesión 4 · Equipo D** · Versión 1.0 · 13-dic-2026
**Relacionado:** `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md` · `docs/PLAN_CERTIFICACION.md` · `docs/operacion/PLAN_OPERACION.md`

## 1. ¿Existe un sandbox regulatorio en Venezuela?

**No encontramos una figura formal de sandbox de SUDEBAN** (búsqueda del 13-dic-2026 en el sitio de SUDEBAN, en prensa especializada y en doctrina). Lo que sí existe:

- La **Res. SUDEBAN 001.21** regula las Instituciones de Tecnología Financiera del Sector Bancario (ITFB) con un régimen de **autorización previa**. La doctrina señala que ese régimen se presta para una "fase de prueba" antes de la entrada plena al mercado, pero **la resolución no crea un sandbox** (Revista Venezolana de Derecho Mercantil, N° 11, 2023).
- La literatura venezolana sí discute el sandbox como herramienta, por ejemplo para el sector asegurador (RVDM N° 13, 2024), sin una norma bancaria equivalente.

**Por eso proponemos un *piloto supervisado*:** una autorización acotada bajo la Res. 001.21, con límites operativos, salvaguardas e informes periódicos a SUDEBAN. Funciona como un sandbox, pero **no inventa una figura legal que no existe**. Si el regulador crea una figura formal, esta propuesta se adapta a ella.

## 2. Qué se quiere probar

| Hipótesis | Cómo se mide | Meta para salir |
|---|---|---|
| H1. Un venezolano sin experiencia invierte desde $5 en un fideicomiso regulado, con su identidad verificada | Registro → KYC aprobado → primer aporte | ≥ 60% de los KYC aprobados hacen su primer aporte |
| H2. El flujo de pagos es confiable | KPIs transaccionales del prototipo (`docs/KPIS.md`) contra la pasarela real | Aprobación ≥ 85%, p95 ≤ 2 s, reversos ≤ 3% y 0 cobros duplicados |
| H3. El modelo "InvierteYa propone, el fiduciario aprueba" cuadra todos los días | Conciliación en 3 niveles, incluidos los rescates | 100% de los días conciliados o con excepciones resueltas en ≤ 1 día hábil |
| H4. La IA de cumplimiento ayuda sin decidir sola | Alertas AML resueltas por el oficial; falsos positivos | 100% de las alertas decididas por un humano en ≤ 2 días hábiles; falsos positivos ≤ el umbral de la Model Card |
| H5. El usuario ejerce sus derechos sobre sus datos sin fricción | Solicitudes del centro de privacidad | 100% de las solicitudes atendidas en el acto (autoservicio) |

## 3. Alcance y límites operativos

| Dimensión | Límite del piloto | Por qué |
|---|---|---|
| Duración | **6 meses**, prorrogables una vez por 6 más con autorización | Suficiente para ver 6 cierres mensuales y la estacionalidad de diciembre |
| Fiduciarios | **1 banco fiduciario** | Un solo sujeto obligado reduce el riesgo operativo y simplifica la supervisión |
| Productos | **2 fideicomisos de bajo riesgo**: *Liquidez USD* (riesgo 1, rescate T+1) y *Renta Fija USD* (riesgo 2, rescate T+2) | Sin renta variable ni bolívares hasta demostrar H2 y H3 |
| Moneda | Solo **USD** | Evita el riesgo cambiario en el piloto |
| Usuarios | Máximo **1.000** inversionistas, por invitación y en lista de espera | Alrededor del 8% del SOM (12.870); ver `docs/negocio/VIABILIDAD.md` |
| Aporte | Mínimo **$5**; máximo **$500 por usuario al mes** | Encaja con el ahorro objetivo y baja la exposición a LC/FT |
| Saldo por usuario | Máximo **$3.000** | Limita la pérdida potencial por usuario |
| Activos bajo gestión (AUM) | Tope de **$250.000** en total | Al alcanzarlo se suspenden los aportes nuevos; los rescates siguen |
| Medios de pago | Tarjeta (vía pasarela, SAQ A) y Pago Móvil | Los que ya prueba el MVP |

## 4. Salvaguardas

| Riesgo | Salvaguarda | Evidencia en el MVP |
|---|---|---|
| Fraude o LC/FT | KYC verificado (SAIME, biometría, ONU, OFAC y PEP), re-cribado diario, monitoreo AML de aportes y rescates, decisión humana del oficial y borrador del RAS para el banco | RT-01 a RT-17, RS-08 y control C3 |
| Pérdida del dinero del usuario | Los fondos **nunca pasan por InvierteYa**: van de la pasarela a la cuenta del fideicomiso en el banco | `docs/PLAN_CERTIFICACION.md`; CP-13 |
| Cobro duplicado o perdido | Idempotencia en aportes y rescates, reverso automático y cola de excepciones | CP-05 a CP-08 y RS-02 |
| Asesoría inadecuada | Perfil con IA y supervisión humana; los fideicomisos por encima del perfil requieren confirmación; el piloto ofrece solo riesgo 1 y 2 | CP-12, CP-18 y CP-33 |
| Brecha de datos | Cifrado AES-256-GCM, token por usuario, bitácora encadenada y controles de seguridad diarios | Matriz §1 y §3 |
| Falla de la plataforma | Alta disponibilidad, `/salud/listo` y *runbooks* | `docs/operacion/PLAN_OPERACION.md` |
| Reversibilidad | El usuario puede **rescatar todo en cualquier momento** (T+1 o T+2) | RS-01 a RS-07 |

**Comunicación al usuario:** antes de aportar, la app dice que el servicio está en un piloto supervisado, con qué límites, y que los fondos los administra el banco fiduciario.

## 5. Informes al regulador

| Informe | Frecuencia | Contenido |
|---|---|---|
| Operativo | **Mensual** | Usuarios, aportes, rescates, AUM, KPIs de H2, conciliaciones y excepciones, incidentes y disponibilidad |
| Cumplimiento | Mensual (lo emite el banco) | Alertas AML, decisiones, RAS remitidos (sin detalle, por no revelación), KYC en revisión y tiempos |
| Reclamos | Mensual | Reclamos recibidos, tiempos de respuesta y causas |
| Seguridad | Trimestral | Resultado de los controles programados, hallazgos abiertos y su plazo de corrección |
| Incidente grave | **En 24 horas** | Qué pasó, a cuántos usuarios afectó y qué se hizo |

## 6. Consulta pendiente a SUNAVAL

En la Sesión 3 quedó abierta una pregunta: si el **fideicomiso colectivo con adhesión digital** (Res. SUDEBAN 083.12) puede ser visto como una **Entidad de Inversión Colectiva**, que supervisa SUNAVAL. Antes de iniciar el piloto se presenta una **consulta formal conjunta** a SUDEBAN y SUNAVAL. Mientras no haya respuesta:

- el piloto no ofrece fideicomisos con acciones (*Acciones BVC*) ni en bolívares;
- las compras de títulos las ejecuta siempre una casa de bolsa autorizada, por instrucción del fiduciario;
- si la respuesta exige otra figura, se aplica el plan de salida (§8, cierre ordenado).

## 7. Criterios de salida

| Resultado | Condición | Siguiente paso |
|---|---|---|
| **Éxito** | Se cumplen H1 a H5 durante 3 meses seguidos, sin incidentes graves sin resolver | Pedir la autorización plena como ITFB; abrir los 5 fideicomisos y subir los límites por etapas |
| **Extender** | Se cumplen H2, H3 y H4, pero no H1 | Prórroga de 6 meses con ajustes de producto |
| **Cierre ordenado** | Incidente grave, H3 sin cumplir 2 meses seguidos, o lo ordena el regulador | Plan de salida (§8) |

## 8. Plan de salida (cierre ordenado)

1. Aviso a los usuarios con **30 días** de anticipación; se suspenden los aportes nuevos el mismo día.
2. Rescate de oficio de todas las unidades al valor del día de cierre, liquidado en T+1/T+2 a la cuenta o Pago Móvil registrado.
3. Conciliación final certificada por el fiduciario.
4. Entrega al banco de los expedientes KYC, que el banco conserva **10 años** (Res. 010.25, art. 65); supresión del resto de los datos según la tabla de retención.
5. Informe final a SUDEBAN.

## Fuentes

- SUDEBAN, Res. N° 001.21 y 010.25: ver `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md`.
- Revista Venezolana de Derecho Mercantil N° 11 (2023), *La neobanca en Venezuela: aspectos de regulación*: http://www.ulpiano.org.ve/revistas/bases/artic/texto/RVDM/11/RVDM_2023_11_397-424.pdf
- Revista Venezolana de Derecho Mercantil N° 13 (2024), *Sandbox regulatorio en materia de la actividad aseguradora*: http://www.ulpiano.org.ve/revistas/bases/artic/texto/RVDM/13/RVDM_2024_13_310-324.pdf
- Holland & Knight (2021), *SUDEBAN emite normas que regulan los servicios de tecnología financiera*: https://www.hklaw.com/-/media/files/insights/publications/2021/07/sudebanissuesrulesregulatingfinteches.pdf?la=es
