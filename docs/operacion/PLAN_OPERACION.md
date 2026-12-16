# Plan de operación, alta disponibilidad y continuidad · InvierteYa

**Sesión 4 · Equipo D** · Versión 1.0 · 13-dic-2026
**Relacionado:** `docs/negocio/VIABILIDAD.md` (costos de esta arquitectura) · `docs/seguridad/CALENDARIO_CONTROLES.md` · `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md`

> **Del MVP a producción:** el MVP guarda el estado en memoria y la bitácora en un archivo JSONL. Este plan describe la **arquitectura de producción** para el piloto. Lo que ya existe en el código y sirve a la operación está en la §9: salud y preparación del servicio, controles diarios, monitoreo de modelos, idempotencia, reversos y cierre conciliado.

## 1. Arquitectura de alta disponibilidad

```mermaid
flowchart TB
    U[App web / móvil] --> DNS[DNS + WAF]
    DNS --> ALB[Balanceador de aplicaciones<br/>alta disponibilidad]
    subgraph Daycohost · Caracas (Sitio primario Tier III · PCI-DSS)
      ALB --> A1[API FastAPI<br/>contenedor · nodo A]
      ALB --> A2[API FastAPI<br/>contenedor · nodo B]
      A1 --> DB[(PostgreSQL HA<br/>primaria · réplica sincrónica)]
      A2 --> DB
      A1 --> KMS[KMS / HSM-as-a-Service<br/>llaves de cifrado]
      A2 --> KMS
      A1 --> S3[(Almacén de objetos<br/>bitácora y respaldos<br/>con bloqueo de escritura)]
      A2 --> S3
      JOB[Tareas programadas<br/>cierre diario · controles C1-C5] --> DB
      MON[Métricas, registros y alertas] -.-> A1 & A2 & DB & JOB
    end
    DB -. replicación cifrada .-> DR[(Daycohost · Valencia<br/>Sitio alterno DR Tier III)]
    S3 -. replicación .-> DR
    A1 & A2 --> PAS[Pasarela aliada]
    A1 & A2 --> BAN[Banco fiduciario]
    A1 & A2 --> KYC[Proveedor KYC]
```

| Capa | Diseño | Por qué |
|---|---|---|
| Entrada | DNS con WAF y balanceador redundante en **Daycohost Caracas** | Si cae un nodo, el tráfico sigue por el otro sin salir de Venezuela |
| API | Contenedores **sin estado**, mínimo 2 (nodos independientes), con escalado por CPU y latencia | Cualquier réplica atiende cualquier solicitud; portátil entre nubes |
| Salud | El orquestador reinicia el contenedor si falla `GET /salud`; el balanceador saca de servicio la réplica si `GET /salud/listo` responde 503 (catálogo, KMS o bitácora con problemas) | Una réplica dañada no recibe tráfico |
| Datos | PostgreSQL en **alta disponibilidad** con réplica sincrónica en espera y conmutación automática | Sin pérdida de datos si cae el nodo primario |
| Bitácora | Se escribe en la base de datos y se copia a un almacén con **bloqueo de escritura** (WORM) | Encadenada con SHA-256 y además inmutable |
| Llaves | **HSM-as-a-Service** local en Daycohost (alianza Tecnocomputación 3000 / Thales) o KMS dedicado; las llaves no salen del país | Cifrado por envoltorio (`app/core/seguridad_datos.py`) |
| Tareas | Cierre diario y controles programados como tareas con un solo ejecutor y bloqueo | El cierre no se duplica (CP-15) |
| DR | Respaldos y bitácora replicados por fibra redundante a **Daycohost Valencia (Tier III)** | Recuperación ante falla del sitio primario **sin sacar datos de Venezuela** |

**Residencia de datos en Venezuela (SUDEBAN):** para cumplir con los lineamientos de SUDEBAN sobre computación en la nube (serie `SIB-II`, p. ej. Circular `SIB-II-GGIR-GRT-GGR-GNP-08724`), toda la **Capa Bronce** (datos personales, KYC, operaciones y bitácora) se aloja en territorio venezolano en **Daycohost (`DaycoCloud`, Caracas primario + Valencia DR, Tier III y PCI-DSS físico y en nube)**, o alternativamente en la infraestructura del banco fiduciario / **Cirion CAR1 (Caracas)**. El contrato se somete a aprobación previa de SUDEBAN (PLAN_CERTIFICACION F1-4).

## 2. Nivel de servicio (SLA y SLO)

| Indicador | Objetivo | Presupuesto de error | Cómo se mide |
|---|---|---|---|
| **Disponibilidad de la API** (SLA ofrecido) | **99,5% mensual** | **3 h 39 min** de caída al mes | Sondeo externo a `/salud/listo` cada minuto |
| Latencia del aporte (de punta a punta) | p95 ≤ 2 s | 5% de solicitudes sobre 2 s | Métrica por solicitud. El prototipo midió 1,26 s (`docs/KPIS.md`) |
| Tasa de aprobación de pagos | ≥ 85% | — | Tablero de KPIs |
| Reversos | ≤ 3% de los intentos | — | Tablero de KPIs |
| Cierre diario conciliado | Antes de las 23:00, todos los días hábiles | 1 día con excepciones abiertas más de 1 día hábil por mes | Resultado de `POST /v1/operaciones/cierre` |
| Alertas AML | Decididas por el oficial en ≤ 2 días hábiles | 0 vencidas | Cola de cumplimiento |
| Controles programados | 100% de las corridas diarias | 0 fallas sin issue cerrado en 1 día hábil | `.github/workflows/seguridad-programada.yml` |

**Por qué 99,5% y no 99,9%:** el servicio depende de la pasarela y del banco, que tienen sus propios niveles. Prometemos lo que controlamos. Cuando se gasta el presupuesto de error del mes, se congelan los despliegues no urgentes hasta el mes siguiente.

## 3. RPO y RTO por componente

**RPO:** cuántos datos se pueden perder como máximo. **RTO:** cuánto tarda en volver el servicio.

| Componente | Falla | RPO | RTO | Cómo |
|---|---|---|---|---|
| Contenedor de la API | Se cae una réplica | 0 (no guarda estado) | < 1 min | El balanceador la saca y el orquestador la reemplaza |
| Nodo / cluster local | Se cae un nodo en Caracas | 0 | < 5 min | El otro nodo atiende; la base de datos conmuta a su réplica sincrónica |
| Base de datos | Corrupción o borrado por error | **≤ 5 min** | ≤ 1 h | Restauración a un punto en el tiempo desde los registros de transacciones |
| **Bitácora de auditoría** | Alteración o borrado | **0** | Detección en ≤ 24 h | Encadenada con SHA-256, se verifica a diario (control C1) y `/salud/listo` lo detecta al instante; la copia inmutable permite reconstruirla |
| Llaves (KMS / HaaS) | Rotación o borrado por error | 0 | < 1 h | Rotación sin recifrar datos (CP-51); el borrado de una llave tiene un período de espera antes de ser efectivo |
| Catálogo de fideicomisos | El banco no responde | 1 día | 0 | Caché diaria (CP-30) |
| Modelos de IA | No cargan o tienen drift | 0 | 0 | La API sigue con reglas de respaldo (CP-19, CP-25); `/salud/listo` informa "degradado_reglas" |
| **Sitio primario completo (Caracas)** | Desastre en sitio primario | **≤ 1 h** | **≤ 4 h** | Se levanta la plataforma en el sitio alterno **Daycohost Valencia** desde los respaldos replicados |

## 4. Respaldos

| Qué | Frecuencia | Retención | Protección |
|---|---|---|---|
| Base de datos (completo + registros continuos) | Diario + continuo | 35 días para restaurar a un punto en el tiempo | Cifrado con KMS/HaaS; replicado a Daycohost Valencia |
| Instantánea mensual | Mensual | **10 años** (identificación y operaciones, Res. SUDEBAN 010.25 art. 65) | Almacenamiento de archivo con bloqueo de escritura |
| Bitácora de auditoría | Continuo | 10 años | Bloqueo de escritura y cadena SHA-256 |
| Modelos de IA y su configuración | Cada versión | Todas las versiones | Versionados en el repositorio (Model Card) |

**Prueba de restauración trimestral** (control H8): se restaura el respaldo en un entorno aislado, se verifica la cadena de la bitácora y se corre la conciliación de un día. El acta queda como evidencia.

## 5. Monitoreo y alertas

| Señal | Umbral de alerta | A quién |
|---|---|---|
| `/salud/listo` responde 503 | 2 minutos seguidos | Guardia técnica (llamada) |
| Errores 5xx | > 1% en 5 min | Guardia técnica |
| Latencia p95 del aporte | > 2 s en 10 min | Guardia técnica |
| Tasa de aprobación | < 80% en 30 min | Guardia técnica + negocio (posible problema de la pasarela) |
| Reversos pendientes (`REVERSO_PENDIENTE`) | ≥ 1 | Operaciones (cola de excepciones) |
| Excepciones de conciliación | ≥ 1 al cierre | Operaciones + banco fiduciario |
| Integridad de la bitácora | `bitacora_integra = false` | Seguridad (incidente) |
| Drift de un modelo (PSI > 0,2) o caída de desempeño | Cualquiera | Dueño del modelo (`docs/ia/GOBERNANZA_IA.md` §5) |
| Alertas AML sin decidir | > 2 días hábiles | Oficial de cumplimiento |
| Control programado fallido | Cualquiera | Issue automático en GitHub |
| Accesos de operadores a datos personales | Revisión semanal | Responsable de privacidad (H3) |

**Guardia:** rotación semanal entre los 4 integrantes del equipo técnico, con respuesta en ≤ 15 min a las alertas de llamada.

## 6. *Runbooks* de incidentes

Todos siguen el mismo ciclo: **detectar → contener → diagnosticar → resolver → comunicar → registrar** (la evidencia queda en la bitácora y en un informe posterior al incidente).

### R1. La pasarela no responde
- **Detección:** sube la tasa de `TIMEOUT` y cae la tasa de aprobación.
- **Contener:** los timeouts ya disparan el **reverso automático** (CP-05); si el reverso no responde, el aporte queda en `REVERSO_PENDIENTE` en la cola de excepciones (CP-07). Se desactiva la tarjeta en la app con un aviso y **se ofrece Pago Móvil**.
- **Resolver:** contactar a la pasarela por el canal del contrato; reactivar la tarjeta cuando la tasa de aprobación vuelva a ≥ 85% durante 15 min.
- **Cerrar:** revisar uno por uno los `REVERSO_PENDIENTE` con el archivo de liquidación del día siguiente. **Nunca se cobra dos veces** (idempotencia, CP-08).

### R2. Descuadre en la conciliación
- **Detección:** el cierre devuelve `conciliado: false` con excepciones (`CAPTURADO_SIN_LIQUIDAR`, `DIFERENCIA_LIQUIDACION`, `DIFERENCIA_RESCATES`…) (CP-14, CP-45 y RS-07).
- **Contener:** no se proponen órdenes nuevas del fideicomiso afectado hasta resolverlo.
- **Diagnosticar:** comparar aporte por aporte contra el archivo de liquidación de la pasarela (nivel 1), el abono del banco (nivel 2) y las posiciones en custodia (nivel 3).
- **Resolver:** con el banco y la pasarela, en ≤ 1 día hábil; los ajustes quedan en la bitácora.

### R3. Drift o caída de desempeño de un modelo
- **Detección:** el control C5 reporta `ALERTA_DRIFT` o `REVISION_DESEMPENO` (`GET /v1/operaciones/monitoreo-modelos`).
- **Contener:** si el modelo afecta decisiones (perfil o AML), se pasa a **reglas de respaldo** y se aumenta la revisión humana.
- **Resolver:** el dueño del modelo analiza la variable que cambió, reentrena con aprobación del comité y actualiza la Model Card. **Nunca se reentrena en automático.**

### R4. La bitácora de auditoría no cuadra
- **Detección:** el control C1 o `/salud/listo` responden con `bitacora_integra: false` (MO-05).
- **Contener:** se trata como **incidente de seguridad**: se congelan los despliegues y se preserva la copia inmutable.
- **Diagnosticar:** ubicar el primer registro cuyo hash no coincide; revisar los accesos de ese período.
- **Resolver y comunicar:** informar al banco fiduciario y, si corresponde, a SUDEBAN.

### R5. Credenciales o llaves comprometidas
- **Token de un usuario:** se revoca (solo guardamos su hash) y se emite uno nuevo.
- **Token de operador:** se rota la variable `INVIERTEYA_TOKEN_OPERADOR` y se revisan sus accesos (`ACCESO_OPERADOR_DATOS`).
- **Llave maestra:** `POST /v1/operaciones/kms/rotar` reenvuelve las llaves de datos sin recifrar los datos (CP-51).
- **Secreto en el repositorio:** Gitleaks lo detecta a diario; se rota el secreto y se limpia el historial.

### R6. Caída de un nodo o del sitio primario (Caracas)
- **Nodo:** automático (balanceador y base de datos HA). Se verifica que las 2 réplicas vuelvan a estar sanas.
- **Sitio primario (Caracas):** el líder técnico declara la contingencia, se levanta el servicio en el sitio alterno **Daycohost Valencia** (sin salir de Venezuela), se apunta el DNS y se corre la conciliación del día antes de reabrir los aportes. Simulacro anual (H8).

### R7. Incidente con datos personales
- **Contener:** cortar el acceso, rotar las credenciales y preservar la evidencia.
- **Evaluar:** qué datos, de cuántos usuarios y si estaban cifrados (la cédula y los datos KYC lo están).
- **Comunicar:** avisar al banco fiduciario de inmediato y a los usuarios afectados con lo que pasó y qué hacer; informar a SUDEBAN si corresponde (informe en 24 h dentro del piloto, `SANDBOX_REGULATORIO.md` §5).

## 7. Dependencia de terceros

| Tercero | Qué pasa si falla | Qué se le exige por contrato | Plan B |
|---|---|---|---|
| Pasarela aliada | No hay pagos con tarjeta | SLA ≥ 99,5%, AOC PCI vigente, archivo de liquidación diario | Pago Móvil (R1); en la fase 2, una segunda pasarela |
| Banco fiduciario | No se pueden aprobar lotes ni rescates | Ventana de aprobación diaria, canal de excepciones, plazo de liquidación de rescates | Los aportes quedan en el fideicomiso y las órdenes se proponen al día siguiente; segundo fiduciario en el año 2 |
| Proveedor KYC | No se pueden registrar usuarios nuevos | SLA, lista actualizada a diario, datos en el país si se exige | Registro en espera ("te avisamos cuando se verifique") |
| Proveedor de nube local (Daycohost) | Caída de nodo o del sitio primario en Caracas | Certificaciones Tier III y PCI-DSS (física y en nube), SLA ≥ 99,9%, residencia en Venezuela | Replicación geo-distribuida a **Daycohost Valencia**; alternativa secundaria: **Cirion CAR1 (Caracas)** o infraestructura del banco fiduciario |

## 8. Atención al usuario y reclamos

- **Canales:** formulario en la app y correo. Cada reclamo recibe un número y queda en la bitácora.
- **Plazos internos:** acuse en ≤ 24 h y respuesta en ≤ 5 días hábiles (la Res. SUDEBAN 063.15, G.O. 40.809, fija hasta 15 días hábiles para reclamos de tarjetas y 20 días continuos para otros reclamos; nuestros plazos son más estrictos).
- **Escalamiento:** si el reclamo es sobre el fideicomiso, se traslada al banco fiduciario con copia al usuario.
- **Métrica:** reclamos por cada 1.000 usuarios y tiempo de respuesta, en el informe mensual del piloto.

## 9. Qué existe hoy en el MVP

| Capacidad operativa | Dónde | Evidencia |
|---|---|---|
| Liveness y readiness (`/salud`, `/salud/listo`) | `app/core/salud.py` | MO-05 |
| Controles diarios: bitácora, llaves, re-cribado, modelo AML y drift | `scripts/controles_programados.py`; `.github/workflows/seguridad-programada.yml` | Corrida manual del 13-dic-2026: 5 de 5 jobs en verde |
| Reverso automático y cola de excepciones | `app/core/servicio.py` | CP-05, CP-06 y CP-07 |
| Idempotencia en aportes y rescates | Ídem | CP-08 y RS-02 |
| Cierre conciliado en 3 niveles, una sola vez por día | `app/core/conciliacion.py` | CP-13, CP-14, CP-15 y RS-07 |
| Rotación de llaves sin recifrar datos | `app/core/seguridad_datos.py` | CP-51 |
| Respaldo por reglas si falla la IA | `ia/predictor*.py` | CP-19 y CP-25 |
| Monitoreo de modelos | `ia/monitoreo_modelos.py` | MO-01 a MO-06 |
| Configuración por variables de entorno (sin secretos en el código) | `INVIERTEYA_TOKEN_OPERADOR`, `INVIERTEYA_KMS_LLAVE_MAESTRA`, `INVIERTEYA_MODO_DEMO`, `INVIERTEYA_CORS_ORIGINS` | Gitleaks diario |

**Pendiente para el piloto:** persistencia en PostgreSQL (hoy en memoria), infraestructura como código, tablero de métricas, guardia y el primer simulacro de restauración.
