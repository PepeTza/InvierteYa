# Guion de exposición y defensa · Sesión 4 (Evaluación Final)

**InvierteYa · Equipo D** (David Crespo, Daniel Haro, Ronald Gómez, Jesús Sayago)
**Duración total:** **30 minutos** (16 min Pitch · 10 min Demo en vivo · 4 min Aprendizajes de la Cátedra) + sesión de preguntas ante comité de inversión y regulador
**Láminas:** `S4_EquipoD_Pitch.pdf` (15 láminas exactas)

> **Reglas para el día:**
> 1. **Un solo turno continuo por expositor (sin saltos):** orden lineal **David → Daniel → Ronald → Jesús**.
> 2. **No leer.** Cada bloque tiene 3 a 5 mensajes clave; el resto se apoya en la visual y la demo.
> 3. **Decir en voz alta qué es simulado:** pasarela, banco fiduciario, proveedor KYC, registro SAIME, listas ONU/OFAC/PEP y datos (100% sintéticos). **Lo que es real:** API FastAPI, app React, modelos scikit-learn, AES-256-GCM, cadena SHA-256 y controles programados en GitHub Actions.
> 4. **Declarar el uso de IA:** el equipo usó Claude y Gemini; todo está en la bitácora y cada cifra se validó con el código o con una fuente primaria.

---

## 1. Hoja de ruta del Timekeeper (30 minutos · 4 turnos continuos)

| Turno | Expositor | Marca de tiempo | Duración | Fase y contenido | Láminas | Hito de transición |
|---|---|---|---:|---|---:|---|
| **1** | **David** | **00:00 – 06:00** | **6 min** | **Fase 1A completa:** Contexto (2m) + Matriz Legal PCI/SUDEBAN (2m) + Sandbox (2m) | L1 – L5 | **Cierre propuesta Sandbox (06:00)** |
| **2** | **Daniel** | **06:00 – 16:00** | **10 min** | **Fase 1B completa:** RegTech e IA (4m) + Plan Operativo (3m) + Viabilidad y Escalamiento (3m) | L6 – L12 | **Paso a demostración en vivo (16:00)** |
| **3** | **Ronald** | **16:00 – 23:00** | **7 min** | **Fase 2 (parte 1):** Cierre de brechas S1–S3 (2m) + Flujo principal PCI en vivo (5m) | L13 + App | **Paso a consola AML en vivo (23:00)** |
| **4** | **Jesús** | **23:00 – 30:00** | **7 min** | **Fase 2 (parte 2) + Fase 3:** Módulo RegTech AML en vivo (3m) + Aprendizajes de la Cátedra y cierre (4m) | App + L14–L15 | **Mensaje final y Q&A (30:00)** |

---

## 2. Turno 1 · David (00:00 – 06:00 · 6 min · Fase 1A · L1–L5)

### 01. Contexto y propuesta de valor (00:00 – 02:00 · 2 min · L1–L2)
- **L1 Portada + Problema (60 s):**
  - "InvierteYa: invertir desde $5 en fideicomisos de un banco regulado, con una IA que enseña y protege."
  - Muchos venezolanos ahorran en dólares en efectivo o en cuentas sin rendimiento y no tienen por dónde empezar.
  - Mercado obtenible unificado (corrección S1): **12.870 usuarios** × $20/mes ≈ **$3,09 M/año en aportes**. "Aclaración clave: ese es el dinero de los usuarios que entra al fideicomiso, no nuestro ingreso; Daniel muestra el ingreso real en la lámina 11."
  - Declarar en voz alta: pasarela, banco fiduciario, proveedor KYC, SAIME y listas ONU/OFAC/PEP son simulados; datos 100% sintéticos.
- **L2 Tendencias de pago y solución (60 s):**
  - En fase 1 somos el **proveedor tecnológico** de un banco fiduciario: el dinero va de la pasarela aliada (priorizando **Pago Móvil P2C**, más tarjeta como opción) directo al fideicomiso del banco. Nunca pasa por InvierteYa.
  - La IA cumple 3 roles: **enseña** (tutor y contrafactuales), **protege** (perfil prudente, KYC y AML con humano al mando) y **anticipa** (abandono y flujos).

### 02. Matriz legal: PCI-DSS 4.0 y SUDEBAN (02:00 – 04:00 · 2 min · L3–L4)
- **L3 PCI-DSS v4.0.1 (SAQ A) y seguridad continua (60 s):**
  - El número de tarjeta nunca toca nuestros sistemas: alcance **SAQ A** (CP-04).
  - Controles **todos los días** sin tocar código (`seguridad-programada.yml`, respuesta a S3-1): SAST, SCA, secretos, integridad SHA-256, llaves > 90 días, re-cribado y drift; OWASP ZAP semanal e *issue* automático si algo falla (5/5 jobs en verde, 118 pruebas).
  - Brecha honesta: ASV trimestral, *pentest* anual y MFA de operadores, antes de producción. La matriz completa (Req. 1–12) está lista en anexo para Q&A.
- **L4 SUDEBAN y habeas data (60 s):**
  - Res. 010.25 verificada en su texto oficial (G.O. 43.098): art. 61 (conozca al cliente de su cliente), art. 34.4.9 (listas ONU), art. 65 (**10 años** de conservación), art. 108 (RAS a la UNIF enviado por el banco) y art. 111 (prohibición de revelar).
  - Res. 001.21 art. 24 (bitácora con IP), Res. 083.12 (fideicomiso bancario) y Res. 063.15 (comisiones visibles antes de pagar).
  - CRBV art. 28 y 60: centro de privacidad en autoservicio (ver, corregir, exportar, borrar y ver quién consultó tus datos).
  - Residencia de datos (SUDEBAN, serie SIB-II): la base de datos principal y la Capa Bronce viven en Venezuela (**Daycohost Caracas + Valencia**, Tier III y PCI-DSS), sin sacar datos personales del país.

### 03. Sandbox regulatorio / piloto supervisado (04:00 – 06:00 · 2 min · L5)
- **L5 Piloto supervisado (120 s):**
  - "No encontramos una figura formal de sandbox en SUDEBAN, así que **no la inventamos**: proponemos un piloto supervisado bajo la Res. 001.21."
  - Límites operativos claros: **6 meses**, **1 banco fiduciario**, **2 fideicomisos de bajo riesgo en USD**, máximo **1.000 usuarios**, **$500/mes** por usuario y **$250k** de AUM.
  - Reportes mensuales al regulador, incidentes graves en ≤ 24 h y métricas de salida definidas (autorización plena o cierre ordenado con rescate del 100% de unidades).
  - Riesgo abierto declarado: consulta formal a SUNAVAL sobre si el fideicomiso colectivo se encuadra como EIC.
- **Hito 06:00:** David entrega la palabra a **Daniel**.

---

## 3. Turno 2 · Daniel (06:00 – 16:00 · 10 min · Fase 1B · L6–L12)

### 04. RegTech e IA (06:00 – 10:00 · 4 min · L6–L8)
- **L6 KYC verificable (75 s):**
  - Respuesta directa a S3-2: confirmamos contra **5 fuentes** (SAIME, biometría con prueba de vida, lista consolidada ONU, OFAC SDN y PEP) con 3 resultados: *Aprobado*, *En revisión manual* y *Rechazado*.
  - **El banco fiduciario es el sujeto obligado y toma la decisión final** (`decision_por`). Re-cribado diario automático.
- **L7 Monitoreo AML con IA (90 s):**
  - Reglas explicables + Isolation Forest sobre aportes **y** retiros.
  - Métricas combinadas sobre datos sintéticos: **recall 0,97** (meta ≥ 0,80), **FPR 2,4%** (meta ≤ 5%) y **AUC 0,985**.
  - Lectura honesta: el recall de reglas es parcialmente circular porque diseñamos las tipologías, y la precisión de 0,45 es aceptable porque una alerta solo genera revisión humana.
  - Sesgo detectado y corregido: FPR en pequeños ahorristas bajó de **6,4% → 0,8%**.
  - **Nunca bloquea ni reporta en automático**: el oficial descarta o escala con motivo, generando el borrador del RAS para el banco, todo encadenado en SHA-256.
- **L8 Gobernanza de los 4 modelos (75 s):**
  - Perfil de riesgo (regresión logística), abandono del ahorro (gradient boosting), pronóstico de flujos (Ridge) y AML (reglas + Isolation Forest): cada uno con dueño, visibilidad controlada, sesgos medidos y supervisión humana.
  - Monitoreo diario de drift con **PSI** (control C5, alerta si > 0,2): hoy **4 de 4 estables**.
  - Regla de oro: ningún modelo se reentrena en automático; ante drift entra respaldo por reglas y revisa un humano.

### 05. Plan operativo (10:00 – 13:00 · 3 min · L9–L10)
- **L9 Alta disponibilidad, SLA y continuidad (90 s):**
  - Arquitectura en **Daycohost (`DaycoCloud`, Tier III y PCI-DSS físico y en nube)**: sitio primario en **Caracas** (contenedores + PostgreSQL HA + HSM-as-a-Service) y contingencia geo-distribuida en **Valencia**, 100% dentro de Venezuela (cumpliendo SUDEBAN; alternativa local: Cirion CAR1).
  - **SLA del 99,5%** (3 h 39 min de presupuesto de error): prometemos lo que controlamos porque dependemos de pasarela y banco.
  - **RPO ≤ 5 min** en BD, **RTO ≤ 4 h** ante contingencia Caracas → Valencia y **0 pérdida** en bitácora SHA-256.
- **L10 Observabilidad y 7 runbooks (90 s):**
  - Ya activo en el MVP: `/salud` y `/salud/listo` (saca réplica dañada; devuelve **503** si falla la integridad de la bitácora, MO-05), idempotencia, reverso automático, cierre conciliado en 3 niveles y respaldo por reglas si falla la IA.
  - 7 runbooks documentados (pasarela caída, descuadre de conciliación, drift, bitácora alterada, llaves comprometidas, caída de nodo/sitio primario Caracas → Valencia e incidente de datos).
  - Capacidad medida del prototipo: **13,8 TPS** frente a pico estimado < 1,2 TPS con todo el SOM.

### 06. Viabilidad y escalamiento a 12 meses (13:00 – 16:00 · 3 min · L11–L12)
- **L11 Viabilidad financiera (95 s):**
  - **La corrección más importante:** los $3,09 M del SOM son aportes; nuestro ingreso B2C puro con el SOM es de ~$48k/año.
  - Medios de pago: con tarjeta el margen es prácticamente cero (−$0,09/$100); Pago Móvil rinde +$1/$100 **si el banco exonera el P2C** (tope BCV: 1,5%).
  - 5 fuentes de ingreso: la clave en Año 1 es la **originación** ($5 por cliente verificado pagado por el banco: $31k) más B2B (informes Oro y marca blanca).
  - Infraestructura local **Daycohost (`DaycoCloud` Caracas + Valencia)**: como Daycohost no publica tarifas en web (cotización B2B), presupuestamos un supuesto conservador de **3× el benchmark AWS** (`$202/$354`) → **~$605/mes** en piloto y **~$1.063/mes** con el SOM (**$0,08/usuario**). Incluso con prima local, la infraestructura no es el cuello de botella.
  - Resultado proyectado: Año 1 −$90.898, Año 2 −$125.339, Año 3 −$14.213 → **equilibrio en el mes 31** (corrige el "año 2" de S3) y capital requerido ~$230k.
- **L12 Escalamiento a 12 meses y pedido al comité (85 s):**
  - Crecimiento por hitos: Mes 6 (fin piloto: 1.000 activos, $63.921 AUM, infra $0,61/usuario) → Mes 12 (5.500 activos, $442.537 AUM, infra $0,19/usuario) → Año 2 (SOM: 12.870 activos, $2,42 M AUM, infra $0,08/usuario).
  - **Pedido al comité:** 1 banco fiduciario aliado (originación + exoneración P2C), **$250k** de capital semilla (cubre hasta el mes 31 con margen, ya absorbiendo DaycoCloud local) y el **piloto supervisado de 6 meses**.
- **Hito 16:00:** Daniel entrega la palabra a **Ronald** para iniciar la demostración en vivo.

---

## 4. Turno 3 · Ronald (16:00 – 23:00 · 7 min · Fase 2 parte 1 · L13 + App)

**Preparación, 5 minutos antes de iniciar la presentación:**
- `uvicorn app.main:app` corriendo y la app abierta en `http://127.0.0.1:8000/app` en pantalla grande.
- En el panel de demo, pulsar **"Reiniciar recorrido"**.
- Tener a mano el Plan B: video de respaldo (`S4_EquipoD_Demo.mp4`) y terminal lista para `python scripts/demo_maria.py`.

### 4.1 Minutos 16:00 – 18:00 (2 min) · Cierre de brechas S1–S3 (L13)
Mostrar la tabla de la lámina 13 resumiendo cada observación resuelta con evidencia real:
1. **S3-1 (Seguridad regular):** controles diarios en `seguridad-programada.yml` y ZAP semanal (5/5 en verde).
2. **S3-2 (¿Contra quién KYC?):** 5 fuentes (SAIME, biometría, ONU, OFAC, PEP) y decisión del banco fiduciario.
3. **S3-3 (Habeas data / BOLA):** token individual por usuario (403 al intentar consultar a otro) + Centro de privacidad + retención de 10 años.
4. **S1–S2:** SOM unificado, comisiones contra tarifario BCV, 5 fideicomisos y 4 modelos monitoreados.

### 4.2 Minutos 18:00 – 23:00 (5 min) · Flujo principal bajo estándares PCI-DSS (App en vivo)
| Paso | Tiempo | Qué se muestra en pantalla | Qué se dice |
|---|---:|---|---|
| 1 | 45 s | **Registro de María** | "Al registrarse, María recibe **su propio token**; solo guardamos su hash. Nadie puede leer sus datos con otro token (corrección de BOLA)." |
| 2 | 50 s | **KYC con escenario PEP** | "Se verifica contra SAIME, biometría, ONU, OFAC y PEP. Como es PEP, **queda en revisión manual**: el sistema nunca aprueba sola una alerta de riesgo medio." |
| 3 | 45 s | **Consola del oficial → aprobar KYC** | "El oficial del **banco fiduciario** (sujeto obligado) aprueba con un motivo obligatorio. Queda sellado en la bitácora SHA-256." |
| 4 | 60 s | **María consulta su caso → Perfil → Adhesión a *Mixto Balanceado* → Aporte de $40 (Pago Móvil)** | "El perfil le explica qué respuesta cambiaría su clasificación. Antes de pagar ve el desglose exacto de comisiones (Res. 063.15). Sin capturar PAN en nuestros servidores (SAQ A)." |
| 5 | 45 s | **Retiro (rescate) de $10** | "Muestra lección previa, valor de unidad del día, `Idempotency-Key` y liquidación en **T+3 hábiles** según el fideicomiso." |
| 6 | 55 s | **Centro de privacidad** | "Autoservicio de habeas data (CRBV art. 28): ver, corregir, exportar o solicitar borrado. Ve **quién consultó sus datos** y la tabla de retención (10 años por Res. 010.25)." |

- **Hito 23:00:** Ronald entrega el control de la app y el micrófono a **Jesús** para el módulo RegTech AML y el cierre.

---

## 5. Turno 4 · Jesús (23:00 – 30:00 · 7 min · Fase 2 parte 2 + Fase 3 · App + L14–L15)

### 5.1 Minutos 23:00 – 26:00 (3 min) · Módulo RegTech IA en tiempo real (App en vivo)
| Paso | Tiempo | Qué se muestra en pantalla | Qué se dice |
|---|---:|---|---|
| 7 | 90 s | **Panel de demo → disparar actividad sospechosa → Consola de cumplimiento → abrir alerta AML** | "Las reglas explicables + Isolation Forest evalúan aportes y retiros en tiempo real. La consola explica **por qué** se disparó la alerta y su score combinado. **María nunca ve esto**: la ley lo prohíbe (Res. 010.25, art. 111)." |
| 8 | 90 s | **Decisión humana: Escalar alerta con motivo → ver borrador de RAS y bitácora SHA-256** | "La IA prioriza, **el oficial decide**. Al escalar se genera automáticamente el borrador del Reporte de Actividad Sospechosa para que el **banco** lo remita a la UNIF (art. 108), dejando evidencia inmutable en la cadena SHA-256." |

- **Hito 26:00:** cierre prueba módulo AML → Jesús vuelve a las láminas (L14–L15).

### 5.2 Minutos 26:00 – 30:00 (4 min) · Fase 3: Aprendizajes de la Cátedra Fintech (L14–L15)
- **Eje 1 · Compliance-by-Design (26:00 – 27:30 · 1,5 min · L14 izq.):**
  - **Arquitectura antes que parche:** decidir desde el inicio que el dinero y el PAN no tocan InvierteYa redujo nuestro alcance PCI a SAQ A y encajó el rol de proveedor tecnológico del banco fiduciario.
  - **Ir a la fuente primaria:** leer la Res. 010.25 en Gaceta Oficial corrigió supuestos clave (10 años de retención, RAS vía banco, art. 111 de confidencialidad) y evitó inventar un sandbox inexistente.
  - **Seguridad como hábito diario:** pasar de revisar en cada *commit* a controles automáticos diarios nos enseñó cómo opera el cumplimiento continuo real.
- **Eje 2 · IA Gobernada y Auditada (27:30 – 29:00 · 1,5 min · L14 der.):**
  - **Aceleración con rigor:** la IA aceleró desarrollo y documentación, pero la disciplina fue validar cada número contra el código o una fuente primaria y registrar todo en la bitácora.
  - **Control humano no negociable:** en servicios financieros regulados la IA explica y prioriza, pero jamás bloquea, rechaza ni denuncia sin un humano responsable.
  - **Sesgos y drift se miden, no se suponen:** medir FPR por segmento nos permitió detectar y corregir un sesgo real contra pequeños ahorristas (6,4% → 0,8%) e implementar monitoreo diario con PSI.
- **Eje 3 · Visión Integral de Negocio y Cierre (29:00 – 30:00 · 1,0 min · L15):**
  - Conectar tecnología con finanzas reales nos dejó tres lecciones: diferenciar volumen de aportes ($3,09 M) de ingreso real (~$48k B2C), diseñar el producto alrededor de la economía de los rieles de pago (Pago Móvil P2C vs. tarjeta) y aceptar con transparencia que el equilibrio llega en el mes 31 y depende de alianzas bancarias.
  - **Cierre:** "Entregamos un producto funcional, 118 pruebas en verde, 9 entregables trazables y uso de IA declarado en bitácora. *Que invertir sea tan fácil como ahorrar, y tan seguro como un banco.* Quedamos atentos a sus preguntas."
- **Hito 30:00:** paso a Q&A (responden los 4 según especialidad).

---

## 6. Plan B (contingencias)

| Falla | Qué hacer |
|---|---|
| La app no carga en Fase 2 | Pasar de inmediato al video de respaldo (`S4_EquipoD_Demo.mp4`) sin perder tiempo explicando el error; como respaldo mínimo en consola, `python scripts/demo_maria.py` |
| Se atrasa Fase 1B (Daniel) | Recortar detalles de L10 (runbooks) a 2 frases; **nunca recortar L11 (viabilidad)** |
| Se atrasa la Demo (Ronald) | Abreviar pasos 4 y 5, para entregar a **Jesús** a más tardar al minuto **23:00** |
| Pregunta fuera de alcance | "No lo validamos todavía; está registrado en nuestras brechas abiertas (matriz §5)." Nunca inventar cifras |

---

## 7. Banco de preguntas (comité de inversión y regulador)

| # | Pregunta probable | Quién responde | Respuesta corta |
|---|---|---|---|
| 1 | ¿Cuánto ganan realmente? | Daniel | Con el SOM, ~$48k al año en B2C. Por eso el plan tiene originación, informes agregados y licencias. Equilibrio en el mes 31 |
| 2 | ¿Por qué el banco les pagaría $5 por cliente? | Daniel | Le llega un cliente verificado, perfilado y con un primer aporte, más barato que captarlo él. Es el supuesto más sensible y lo decimos |
| 3 | ¿Qué pasa si la pasarela cobra 4 o 5%? | Daniel | Con tarjeta el margen se vuelve negativo; por eso el Pago Móvil es el medio por defecto. Año 1: −$1.920 adicionales al 4% |
| 4 | ¿Tocan el dinero de los usuarios? | Ronald | No. La pasarela liquida en la cuenta del fideicomiso del banco. InvierteYa propone y el banco aprueba |
| 5 | ¿Contra qué confirman la identidad? | Jesús | SAIME, biometría, ONU, OFAC y PEP. El proveedor es simulado en el MVP; en producción se contrata uno real. Decide el banco |
| 6 | ¿Quién reporta a la UNIF? | Jesús | El banco, que es el sujeto obligado (Res. 010.25, art. 108). Nosotros preparamos el borrador; nunca reportamos directamente |
| 7 | ¿La IA puede bloquear o denunciar a alguien? | Jesús | No. Solo prioriza la revisión. Siempre decide un humano y queda en la bitácora |
| 8 | ¿Cómo saben que el modelo no discrimina? | Jesús | Medimos la FPR por grupo de edad y de ahorro. Encontramos un sesgo contra quien ahorra poco y lo corregimos (6,4% → 0,8%) |
| 9 | ¿Son PCI? | David | Fase 1, alcance SAQ A: el número de tarjeta no pasa por nuestros sistemas (CP-04). Falta firmar el SAQ y tener la AOC de la pasarela |
| 10 | ¿Existe el sandbox en Venezuela? | David | No encontramos una figura formal en SUDEBAN. Proponemos un piloto supervisado con límites bajo la Res. 001.21 |
| 11 | ¿No es esto una EIC que debería supervisar SUNAVAL? | David | Es el riesgo regulatorio abierto. Consulta formal antes del piloto, y sin acciones ni bolívares mientras no haya respuesta |
| 12 | ¿Cuánto tiempo guardan mis datos si pido borrarlos? | David | La identificación y las operaciones, 10 años cifradas (Res. 010.25, art. 65). El resto se borra |
| 13 | ¿Qué pasa si se cae el data center? | Daniel | Un nodo en Caracas: automático en minutos. Todo Caracas: ≤ 4 h activando el sitio alterno **Daycohost Valencia**, sin sacar datos del país |
| 14 | ¿Cómo saben que la bitácora no se alteró? | Ronald | Cadena SHA-256 verificada todos los días, y `/salud/listo` devuelve 503 si se rompe (MO-05) |
| 15 | ¿Qué hizo la IA en este proyecto? | Todos | Está en la bitácora: código, documentos y análisis. Cada cifra se validó ejecutando el código o contra la fuente primaria |
| 16 | ¿Dónde se guardan los datos personales? ¿Cumplen con mantenerlos en Venezuela? | Daniel / David | Sí. Alojamos la Capa Bronce, BD y llaves en **Daycohost (`DaycoCloud` Caracas + Valencia, Tier III y PCI-DSS)** —el mismo ecosistema que usa la banca y los suiches locales— y ya presupuestamos 3× el benchmark AWS (~$605/mes en piloto), sujeto a cotización escrita y aprobación de SUDEBAN |
