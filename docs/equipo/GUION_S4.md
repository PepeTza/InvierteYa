# Guion de exposición y defensa · Sesión 4 (producto final, cumplimiento y pitch)

**InvierteYa · Equipo D** (Ronald Gómez, David Crespo, Jesús Sayago, Daniel Haro)
**Presentación:** martes 22-dic-2026 · **15 min de exposición + 10 min de preguntas** · El jurado actúa como **comité de inversión y regulador**
**Láminas:** `S4_EquipoD_Pitch.pdf` (15 láminas)

> **Reglas para el día:**
> 1. **Hablan los 4.** Nadie repite el rol de la S3 (S3: Jesús negocio, David demo, Daniel IA, Ronald seguridad).
> 2. **No leer.** Cada bloque tiene 3 a 5 mensajes clave; el resto se cuenta con la demo.
> 3. **Decir en voz alta qué es simulado:** pasarela, banco fiduciario, proveedor KYC, registro SAIME, listas ONU/OFAC/PEP y datos (100% sintéticos). **Lo que es real:** API FastAPI, app React, modelos scikit-learn, AES-256-GCM, cadena SHA-256 y controles programados en GitHub Actions.
> 4. **Declarar el uso de IA:** el equipo usó Claude y Gemini; todo está en la bitácora y cada cifra se validó con el código o con una fuente primaria.

## 1. Tiempos y responsables

| Bloque | Min | Láminas | Responsable (rol S3 → S4) |
|---|---:|---|---|
| 1. Apertura: problema, dato y evolución S1 → S4 | 2 | L1 a L4 | **Ronald** (seguridad → producto) |
| 2. Demo del producto final | 4 | L5 + app en vivo | **Ronald** |
| 3. Seguridad continua, matriz PCI/SUDEBAN y piloto supervisado | 3 | L6 a L9 | **David** (demo → cumplimiento) |
| 4. RegTech con IA y gobernanza de los 4 modelos | 3 | L10 a L12 | **Jesús** (negocio → IA y RegTech) |
| 5. Operación, viabilidad, escalamiento y cierre | 3 | L13 a L15 | **Daniel** (IA → operación y negocio) |
| Preguntas del comité y del regulador | 10 | Todas | Los 4 (§4) |

## 2. Mensajes clave por bloque

### Bloque 1 · Ronald · Apertura (2 min)

- **L1 Portada (10 s):** "InvierteYa: invertir desde $5 en fideicomisos de un banco regulado, con una IA que enseña y protege."
- **L2 El problema (40 s):**
  - Muchos venezolanos ahorran en dólares en efectivo o en cuentas que no rinden, y no saben por dónde empezar.
  - Nuestro mercado obtenible: **12.870 usuarios** que ahorran $20 al mes, unos **$3,09 M al año en aportes**. "Ojo: eso es dinero de los usuarios que va al fideicomiso, no es nuestro ingreso. Daniel lo explica al final."
- **L3 Evolución S1 → S4 (40 s):** las 3 observaciones de la S3, y qué cambió en cada una:
  1. "Las comprobaciones se hacen **todos los días**, no solo cuando cambia el código."
  2. "El KYC se confirma **contra 5 fuentes** y **decide el banco**."
  3. "Cada usuario tiene su **propio token** y un **centro de privacidad**."
- **L4 La solución (30 s):** el modelo de la fase 1 (el dinero va de la pasarela al fideicomiso del banco, nunca a InvierteYa). La IA tiene 3 roles: **enseña, protege y anticipa**.

### Bloque 2 · Ronald · Demo (4 min)

**Preparación, 5 minutos antes:**
- `uvicorn app.main:app` corriendo y la app abierta en `http://127.0.0.1:8000/app` en pantalla grande.
- En el panel de demo, "Reiniciar recorrido".
- Tener a mano el video de respaldo (`S4_EquipoD_Demo.mp4`).

| Paso | Qué se muestra | Qué se dice |
|---|---|---|
| 1 | Registro | "Al registrarse, María recibe **su propio token**. Solo guardamos su hash." |
| 2 | KYC con el escenario **PEP** | "Se verifica contra SAIME, biometría, ONU, OFAC y PEP. Como es PEP, **queda en revisión**: el sistema no decide solo." |
| 3 | Consola del oficial → KYC en revisión → aprobar | "El oficial del **banco** aprueba con un motivo. Queda en la bitácora." |
| 4 | María: "Consultar mi caso" → verificada | |
| 5 | Perfil (atajo de María), adhesión a *Mixto Balanceado*, aporte de $40 con Pago Móvil | "Ve el desglose de comisiones antes de pagar (Res. 063.15)." |
| 6 | Retiro de $10 | "Se liquida en **T+3 hábiles**, según el fideicomiso." |
| 7 | Centro de privacidad | "Ve, corrige, descarga o borra sus datos. Ve **quién los consultó** y cuánto tiempo se guardan: 10 años por la Res. 010.25." |
| 8 | Panel de demo → actividad sospechosa → consola → alerta → **escalar** | "La IA marca, **el humano decide**. Al escalar se genera el borrador del reporte para que el banco lo envíe a la UNIF. María **nunca** ve esto: la ley lo prohíbe." |

**Si la demo falla:** pasar al video sin explicar el error.

### Bloque 3 · David · Cumplimiento (3 min)

- **L6 Seguridad continua (40 s):**
  - Todos los días, sin que nadie toque el código: SAST, SCA, secretos, integridad de la bitácora, llaves, re-cribado y drift.
  - Cada semana: ZAP. Si algo falla, se abre un issue.
  - "Esto responde a la observación de la S3. Ya corre en GitHub Actions."
- **L7 Matriz PCI-DSS (50 s):**
  - El número de tarjeta nunca toca InvierteYa: alcance **SAQ A** (CP-04).
  - Los 12 requisitos, cada uno con su evidencia en el repositorio.
  - Brecha honesta: ASV, *pentest* y MFA de operadores, antes de producción.
- **L8 SUDEBAN y habeas data (50 s):**
  - Res. 010.25 verificada en su texto oficial: art. 61 (conozca al cliente de su cliente), 65 (**10 años** de conservación), 108 (RAS a la UNIF) y 111 (no revelar).
  - Res. 001.21, art. 24: registro con IP.
  - CRBV art. 28: el habeas data en autoservicio.
- **L9 Piloto supervisado (40 s):**
  - "No encontramos una figura formal de sandbox en SUDEBAN, así que **no la inventamos**: proponemos un piloto supervisado bajo la Res. 001.21."
  - 6 meses, 1 banco, 2 fideicomisos de bajo riesgo en USD, 1.000 usuarios, $500 al mes por usuario y $250k de AUM.
  - Informes mensuales y plan de salida.

### Bloque 4 · Jesús · RegTech e IA (3 min)

- **L10 ¿Contra quién confirmamos el KYC? (50 s):**
  - Se verifica contra 5 fuentes, con 3 resultados posibles.
  - **El sujeto obligado es el banco**: InvierteYa le entrega el expediente y el banco decide (`decision_por`).
  - Re-cribado diario.
- **L11 AML con IA (70 s):**
  - Reglas explicables más un modelo de anomalías (Isolation Forest).
  - Resultados combinados: **recall 0,97, FPR 2,4% y AUC 0,985**.
  - Decir la lectura honesta: el recall de las reglas es en parte circular porque el mismo equipo diseñó las tipologías, y la precisión de 0,45 es aceptable porque una alerta solo genera una revisión humana.
  - Sesgo encontrado y corregido: FPR de 6,4% → 0,8% para quien ahorra poco.
- **L12 Gobernanza de los 4 modelos (60 s):**
  - Cada modelo tiene dueño, explicación, sesgos medidos y supervisión humana.
  - **Monitoreo de drift diario (PSI)**: nunca se reentrena en automático.
  - "Ninguna persona queda bloqueada ni reportada por un modelo."

### Bloque 5 · Daniel · Operación y viabilidad (3 min)

- **L13 Operación (50 s):**
  - Dos zonas, base de datos replicada y una segunda región.
  - **SLA del 99,5%**: prometemos lo que controlamos, porque dependemos de la pasarela y del banco.
  - Pérdida de datos ≤ 5 min y recuperación ≤ 4 h ante un desastre regional.
  - 7 runbooks; `/salud/listo` saca de servicio una réplica dañada.
- **L14 Viabilidad (90 s):**
  - **La corrección más importante**: los $3,09 M son aportes. Nuestro ingreso con el SOM es de unos $48k al año.
  - Con tarjeta el margen es casi cero; el Pago Móvil es rentable si el banco exonera el P2C (el BCV fija un tope de 1,5%).
  - Hay 5 fuentes de ingreso. La que más pesa es la **originación**: el banco nos paga $5 por cada cliente verificado.
  - Infraestructura: **~$202 al mes** en piloto (**~$354/mes** con el SOM, < $0,03/usuario).
  - **Equilibrio en el mes 31**: se piden **$250k**.
- **L15 Cierre (40 s):**
  - "Pedimos: un banco fiduciario aliado, $250k de capital semilla y el piloto supervisado."
  - Próximos pasos: contrato marco, SAQ A y consulta a SUNAVAL.
  - Frase final: *"Que invertir sea tan fácil como ahorrar, y tan seguro como un banco."*

## 3. Plan B

| Falla | Qué hacer |
|---|---|
| La app no carga | Video de respaldo (`S4_EquipoD_Demo.mp4`); como respaldo mínimo de pagos y cierre en consola, `python scripts/demo_maria.py` |
| Se pasa el tiempo | Daniel recorta la L13 a 2 frases; nunca recortar la L14 |
| Pregunta que nadie sabe | "No lo validamos todavía; está en nuestras brechas (matriz §5)." No inventar cifras |

## 4. Banco de preguntas (comité de inversión y regulador)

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
| 13 | ¿Qué pasa si se cae la nube? | Daniel | Una zona: automático en minutos. La región: ≤ 4 h con los respaldos de la segunda región |
| 14 | ¿Cómo saben que la bitácora no se alteró? | Ronald | Cadena SHA-256 verificada todos los días, y `/salud/listo` devuelve 503 si se rompe (MO-05) |
| 15 | ¿Qué hizo la IA en este proyecto? | Todos | Está en la bitácora: código, documentos y análisis. Cada cifra se validó ejecutando el código o contra la fuente primaria |
