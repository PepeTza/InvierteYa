# Plan de Trabajo · Sesión 4 (Producto final, cumplimiento y pitch · Evaluación Final)

**InvierteYa · Equipo D** (Daniel Haro, Jesús Sayago, David Crespo, Ronald Gómez)  
**Carga en aula virtual:** domingo 20-dic-2026, 23:59 (retraso: −2 pts/día; después de 2 días vale 0)  
**Presentación:** martes 22-dic-2026 · 15 min + 10 min de preguntas ante un jurado que actúa como **comité de inversión y regulador** · peso **30%**

> **Objetivo de este documento:** dividir la Sesión 4 en **4 tracks paralelos con archivos separados**, como en la S3, para que cada integrante aporte commits verificables en su propia rama (coevaluación) y **construya lo que va a defender** en el speech.
>
> Todos trabajan contra el contrato congelado `docs/equipo/CONTRATO_API_S4.md`.
>
> **Fuente de la consigna:** *Instrucciones del Proyecto Fintech con IA — Alumnos* (pág. 5-8). Atender la retroalimentación escrita de las sesiones 1 a 3 **forma parte de la nota de la Sesión 4**.

---

## 1. Rúbrica de la Sesión 4 y responsables

### 1.1 Entregable técnico (10 pts, grupal)

| Criterio de evaluación | Pts | Qué lo cubre | Responsable principal |
|---|---:|---|---|
| Producto final y evolución respecto a sesiones previas | 2,5 | Autenticación por usuario, rescate de unidades, KYC verificable, centro de privacidad y respuesta a la retroalimentación S1-S3 | **Ronald** (producto) + **Jesús** (backend) + **David** (front-end) |
| Matriz de cumplimiento PCI-DSS / SUDEBAN con evidencias | 2,5 | PCI-DSS 4.0 req. 1 a 12 + SUDEBAN + protección de datos, con evidencia por control; propuesta de sandbox regulatorio | **David** |
| RegTech con IA y gobernanza del modelo | 2,0 | Monitoreo AML/KYC con IA + gobernanza de los 4 modelos | **Jesús** (+ Daniel en monitoreo de modelos) |
| Operación, alta disponibilidad y continuidad | 1,5 | HA, SLA, respaldo y recuperación (RPO/RTO), monitoreo y *runbooks* | **Daniel** |
| Viabilidad y plan de escalamiento | 1,5 | Ingresos, costos de infraestructura y escalamiento a 12 meses | **Daniel** |

### 1.2 Resto de la nota
- **Presentación (4 pts, grupal):** narrativa, diseño, evidencia técnica y coherencia con lo entregado.
- **Speech y defensa (6 pts, individual):** hablan los 4 integrantes. **Nadie repite el rol de la S3.**

### 1.3 Entregables obligatorios de la consigna S4
- [ ] Versión final del producto, con las observaciones de las sesiones 1 a 3 resueltas.
- [ ] Matriz de cumplimiento: requisitos PCI-DSS 4.0 aplicables (1 al 12), normativa SUDEBAN y protección de datos, con evidencia por control.
- [ ] Propuesta de ingreso a sandbox regulatorio: alcance, límites operativos y métricas de salida.
- [ ] Automatización RegTech con IA (monitoreo AML de transacciones y reportes regulatorios).
- [ ] Gobernanza de IA: explicabilidad, gestión de sesgos, supervisión humana y monitoreo del modelo.
- [ ] Plan de operación: alta disponibilidad, SLA, respaldo y recuperación (RPO/RTO) y monitoreo.
- [ ] Viabilidad: modelo de ingresos, costos de infraestructura y plan de escalamiento a 12 meses.
- [ ] Pitch de inversión de máximo 15 láminas (PDF), guion del speech y bitácora de IA consolidada.

---

## 2. Respuesta a la retroalimentación (S1 a S3)

| # | Observación del docente | Cambio en S4 | Evidencia | Track |
|---|---|---|---|---|
| **S3-1** | *"Las comprobaciones de seguridad se tienen que hacer regularmente, no cada vez que se cambie la aplicación."* | Ejecución **programada** (`schedule`) del pipeline: SAST, SCA y secretos a diario; DAST (OWASP ZAP) semanal. Dependabot semanal (pip, npm, GitHub Actions). Job nocturno que reverifica la cadena de auditoría SHA-256 y avisa de llaves KMS con más de 90 días. Si algo falla, se abre un *issue* automático. Calendario formal de controles alineado con PCI-DSS 4.0. | Historial de ejecuciones `schedule` en Actions, reportes con fecha en `docs/seguridad/evidencias/` y `docs/seguridad/CALENDARIO_CONTROLES.md` | 2 (Ronald) |
| **S3-2** | *"¿Contra quién confirmamos el KYC?"* | El KYC deja de aprobar siempre. El proveedor KYC (simulado) verifica: (a) la cédula contra el registro de identidad **SAIME**; (b) prueba de vida y coincidencia biométrica de la selfie; (c) cribado contra la **lista consolidada del Consejo de Seguridad de la ONU**, **OFAC SDN** y **personas expuestas políticamente (PEP)**. Calcula el riesgo LC/FT. **La aprobación final la da el banco fiduciario, que es el sujeto obligado**; InvierteYa aplica *"conozca al cliente de su cliente"* (Res. SUDEBAN 010.25). Re-cribado periódico contra listas actualizadas. | `POST /v1/usuarios/{id}/kyc` devuelve `verificado_contra[]` y `decision_por`; pruebas por estado; diagrama de secuencia del KYC | 1 (Jesús) |
| **S3-3** | *"Revisar lo del habeas data y la información del usuario."* | (a) **Token por usuario**: cada usuario solo accede a sus propios datos (hoy cualquier `demo-token` lee los de otro: BOLA, OWASP API1). (b) Derecho de **rectificación**. (c) **Exportación** portable. (d) **Tabla de retención** por categoría con plazo y base legal. (e) Registro de **quién consultó** los datos personales. (f) Consentimiento con **versión de la política de privacidad**. (g) Datos enmascarados fuera de la vista del titular. (h) **Centro de privacidad** en la app. | Prueba de BOLA (403 al consultar a otro usuario), endpoints nuevos, captura del front | 2 (Ronald, autenticación) · 1 (Jesús, backend) · 3 (David, front) |
| **S1** | SOM inconsistente (12.870 vs 20.000), comisiones "[validar]", mapa de stakeholders y C4 desactualizados, propuesta de valor sin la IA didáctica | SOM unificado en **12.870 usuarios × $20 × 12 ≈ $3,09 M/año**; comisiones contrastadas con tarifarios locales y con el costo de la pasarela; C4 y stakeholders con pasarela aliada y banco fiduciario, sin bóveda propia en fase 1 | `S4_EquipoD_Viabilidad.pdf` + lámina "Evolución S1→S4" | 4 (Daniel) · 2 (Ronald, C4) |
| **S2** (6 comentarios) | Ya atendidos en S3: catálogo de fideicomisos, IA predictiva, ingresos vs gastos, cuestionario en 2 tandas, encaje SUDEBAN y uso de datos | Se resumen en la tabla de evolución | `docs/equipo/RESPUESTA_FEEDBACK_S1_S3.md` | 2 (Ronald) |
| **S3, abierto** | Fideicomiso colectivo (Res. 083.12) frente a entidad de inversión colectiva (SUNAVAL) | Límite operativo del piloto y consulta formal al regulador dentro de la propuesta de sandbox | Matriz + `SANDBOX_REGULATORIO.md` | 3 (David) |

---

## 3. División por integrante, rama Git y propiedad de archivos

### Regla de oro para evitar conflictos de merge
Igual que en la S3, cada integrante crea su rama desde `main` y solo modifica los archivos de su track.

`app/main.py` y `app/core/servicio.py` son de **Jesús**. Ronald (autenticación y rescate) y Daniel (`/salud`) entregan su lógica en **módulos propios**, y el cableado en `main.py` se coordina contra `CONTRATO_API_S4.md`, como se hizo con la auditoría en la S3.

**Orden de merge:** Ronald → Jesús → Daniel → David.

---

### Track 1 — Jesús Sayago (`feat/s4-regtech-kyc`)
**Responsabilidad:** RegTech con IA (monitoreo AML y reportes), KYC verificable, habeas data en el backend y gobernanza de la IA.  
**Speech:** RegTech y gobernanza (en S3 fue negocio y legal).

- **Archivos propios:**
  - `app/core/kyc.py` *(nuevo: proveedor KYC simulado con registro SAIME sintético, biometría, listas ONU/OFAC/PEP, riesgo LC/FT y re-cribado)*
  - `app/core/aml.py` *(nuevo: reglas de tipologías, score combinado, cola de alertas y borrador de reporte)*
  - `ia/generar_dataset_aml.py`, `ia/entrenar_aml.py`, `ia/predictor_aml.py` *(nuevos: transacciones sintéticas con tipologías inyectadas y modelo de anomalía Isolation Forest)*
  - `app/core/servicio.py`, `app/api/esquemas.py`, `app/main.py` *(endpoints de KYC, cumplimiento y habeas data; cableado de los módulos de Ronald y Daniel)*
  - `tests/test_regtech_s4.py` *(nuevo)*
  - `docs/regtech/AML_KYC.md`, `docs/ia/GOBERNANZA_IA.md`, `docs/ia/metricas_aml.json` *(nuevos)*
  - `docs/openapi.yaml` (regenerar con `python scripts/generar_openapi.py`)
- **Definición de hecho (DoD):**
  - [ ] KYC verificable según §4 del contrato: estados `APROBADO`, `REVISION_MANUAL` y `RECHAZADO`; `verificado_contra[]`; decisión final del banco fiduciario; revisión manual resuelta por un humano en `POST /v1/cumplimiento/kyc/{usuario_id}/decision`; re-cribado en `POST /v1/operaciones/rescreening`. Compatibilidad con el KYC de S3 (`{"edad": 24}`, que usa una identidad de demo).
  - [ ] Monitoreo AML que se evalúa después de cada aporte y rescate. **Nunca bloquea en automático, solo alerta.** Debe incluir:
    - tipologías por reglas: fraccionamiento, velocidad, aporte y rescate rápido (*pass-through*), varios medios de pago, monto incoherente con el ahorro declarado y PEP;
    - modelo de anomalía (Isolation Forest);
    - score combinado y cola de alertas para el **oficial de cumplimiento**.
  - [ ] `PATCH /v1/cumplimiento/alertas/{id}` con decisión humana (`DESCARTAR` o `ESCALAR`) y motivo obligatorio. Escalar genera el **borrador del reporte de actividad sospechosa** para el sujeto obligado, que lo remite a la UNIF. Todo queda en la bitácora SHA-256.
  - [ ] Métricas del modelo AML sobre datos sintéticos: precisión, recall, AUC, tasa de falsos positivos y alertas por cada 1.000 transacciones; sesgo por rango de edad y de ahorro. Metas: **recall ≥ 0,80 en tipologías inyectadas** y **falsos positivos ≤ 5%**.
  - [ ] Habeas data en el backend (S3-3 b-g): `PATCH /datos-personales`, `GET /datos-personales/exportar`, tabla de retención, versión de la política en el consentimiento, registro de accesos y enmascarado.
  - [ ] `GOBERNANZA_IA.md` cubre perfil, abandono, flujos y AML:
    - explicabilidad (qué se muestra y a quién);
    - sesgos medidos;
    - supervisión humana (la IA nunca decide sola);
    - monitoreo de drift y desempeño (lo aporta Daniel);
    - ciclo de vida: reentrenamiento, versión y retiro;
    - responsables.
  - [ ] Pruebas nuevas en verde y regresión completa (`pytest`).

---

### Track 2 — Ronald Gómez (`feat/s4-producto-seguridad-continua`)
**Responsabilidad:** seguridad continua (S3-1), autenticación por usuario (S3-3 a), rescate de unidades, evolución del producto y demo final.  
**Speech:** apertura, evolución S1→S4 y demo (en S3 fue seguridad).

- **Archivos propios:**
  - `.github/workflows/devsecops.yml` *(agregar `schedule`)*
  - `.github/workflows/seguridad-programada.yml`, `.github/dependabot.yml` *(nuevos)*
  - `app/core/autenticacion.py` *(nuevo: token por usuario y token de operador)*
  - `app/core/rescate.py` *(nuevo: rescate de unidades y liquidación T+n)*
  - `app/core/auditoria.py` *(rutas sensibles nuevas: consulta de datos personales, rescates, cumplimiento y decisiones de KYC)*
  - `tests/test_rescate_auth_s4.py` *(nuevo)*
  - `docs/seguridad/CALENDARIO_CONTROLES.md`, `docs/seguridad/evidencias/` *(reportes programados con fecha)*
  - `docs/equipo/RESPUESTA_FEEDBACK_S1_S3.md` *(nuevo)*
  - `docs/diagramas/c4_*.mmd/.png` y el mapa de stakeholders actualizado
- **Definición de hecho (DoD):**
  - [ ] `schedule` activo con al menos **una ejecución programada real visible en Actions antes del 18-dic**. Cadencias: SAST, SCA y Gitleaks a diario; ZAP semanal; Dependabot semanal; reverificación de la cadena de auditoría y antigüedad de llaves a diario. *Issue* automático si algo falla.
  - [ ] `CALENDARIO_CONTROLES.md`: control → frecuencia → disparador → evidencia → responsable, alineado con PCI-DSS 4.0 (6.3.3, 11.3.1, 11.3.2, 11.4, 3.7 y 10.4; **verificar la numeración contra el estándar oficial**).
  - [ ] Autenticación según §2 del contrato. Un usuario que consulta a otro recibe `403 ACCESO_DENEGADO`. El token de operador queda limitado a `/operaciones`, `/cumplimiento`, `/fiduciario` y `/demo`, y cada acceso de operador a datos de un usuario queda auditado.
  - [ ] Rescate según §5 del contrato:
    - por unidades o por monto y por fideicomiso, con `Idempotency-Key`;
    - valor de la unidad del día y fecha de liquidación T+n (`rescate_dias`);
    - lección `ANTES_RESCATE`;
    - entra al cierre como salida de efectivo, con órdenes de venta y niveles 2 y 3 que cuadran;
    - es distinto del reverso.
  - [ ] Pruebas de BOLA y rescate en verde y regresión completa.

---

### Track 3 — David Crespo (`feat/s4-frontend-cumplimiento`)
**Responsabilidad:** front-end final (KYC, privacidad, rescate y vista del oficial de cumplimiento), matriz de cumplimiento y propuesta de sandbox regulatorio.  
**Speech:** cumplimiento y sandbox (en S3 fue la demo).

- **Archivos propios:**
  - `frontend/src/lib/api.ts`, `frontend/src/estado.tsx` *(token por usuario, endpoints S4)*
  - `frontend/src/screens/Kyc.tsx` *(verificación paso a paso: cédula, selfie y resultado con "verificado contra")*
  - `frontend/src/screens/Privacidad.tsx` *(nueva: acceso, rectificación, exportar, suprimir, consentimientos, retención y política)*
  - `frontend/src/screens/Rescate.tsx` *(nueva)*
  - `frontend/src/screens/Cumplimiento.tsx` *(nueva, vista operador: alertas AML con explicación, descartar o escalar, ver borrador de reporte, decidir KYC en revisión)*
  - `frontend/src/components/PanelDemo.tsx` *(forzar actividad sospechosa y KYC en revisión)*
  - `frontend/dist/` *(compilado)*
  - `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md`, `docs/cumplimiento/SANDBOX_REGULATORIO.md` *(nuevos)*
- **Definición de hecho (DoD):**
  - [ ] Matriz de cumplimiento con **una fila por control**: requisito, aplica / no aplica / cubierto por la pasarela (SAQ A), cómo se cumple, **evidencia enlazada** (archivo, prueba, job de CI o captura), responsable y frecuencia. Cubre:
    - **PCI-DSS 4.0, requisitos 1 a 12**, partiendo del alcance SAQ A de `docs/PLAN_CERTIFICACION.md`;
    - **SUDEBAN**: Res. 001.21 (ITFB y registro con IP), 083.12 (fideicomisos), 063.15 (protección al usuario y comisiones) y 010.25 (LC/FT/FPADM y KYC/KYCC);
    - **protección de datos**: CRBV art. 28 y 60, y Ley sobre Mensajes de Datos y Firmas Electrónicas.
  - [ ] `SANDBOX_REGULATORIO.md`:
    - **Alcance**: fase 1, un banco fiduciario, solo fideicomisos de riesgo 1-2 y solo USD.
    - **Límites operativos**: número máximo de usuarios, aporte máximo por operación y por mes, AUM máximo y duración de 6 meses.
    - **Salvaguardas**: KYC verificable, AML, reversos, conciliación y fondo de contingencia.
    - **Métricas de salida**: aprobación y latencia p95, disponibilidad, incidentes, quejas, alertas AML resueltas en plazo y conciliación sin descuadres abiertos.
    - **Plan de salida**: graduación o cierre ordenado con devolución de unidades.
    - **Consulta formal** SUNAVAL/SUDEBAN.
    - **Verificar** si SUDEBAN tiene una figura formal de sandbox; si no, plantearlo como piloto supervisado bajo la Res. 001.21 y decirlo así.
  - [ ] `npm run typecheck && npm run build` sin errores y **video de respaldo** de 3 a 4 min con el flujo final.

---

### Track 4 — Daniel Haro (`feat/s4-operacion-viabilidad`)
**Responsabilidad:** plan de operación y continuidad, monitoreo de modelos, viabilidad y escalamiento, y Model Card v3.  
**Speech:** operación, viabilidad y cierre (en S3 fue IA).

- **Archivos propios:**
  - `docs/operacion/PLAN_OPERACION.md` *(nuevo)*
  - `docs/negocio/VIABILIDAD.md` *(nuevo)*
  - `ia/monitoreo_modelos.py`, `tests/test_monitoreo_s4.py` *(nuevos: PSI de drift y caída de AUC o recall frente a umbrales)*
  - `app/core/salud.py` *(nuevo: `/salud` y `/salud/listo`; Jesús lo cablea en `main.py`)*
  - `docs/ia/MODEL_CARD.md` *(v3: agrega AML y monitoreo)*
  - *Opcional:* modelo de rescate anticipado a 30 días (Model Card §5) para la liquidez del fiduciario
- **Definición de hecho (DoD):**
  - [ ] `PLAN_OPERACION.md`:
    - arquitectura de alta disponibilidad (multi-zona, réplicas y balanceador);
    - **SLA** objetivo con presupuesto de error;
    - **RPO/RTO por componente** (base de datos, bitácora de auditoría, KMS, catálogo y modelos);
    - respaldos cifrados con prueba de restauración y plan de recuperación ante desastres;
    - monitoreo (métricas, alertas y tableros);
    - *runbooks* de incidentes: pasarela caída, descuadre de conciliación, drift del modelo y llave comprometida;
    - dependencia de terceros (pasarela y banco) con su SLA.
  - [ ] `monitoreo_modelos.py` calcula PSI por variable y desempeño de los 4 modelos, con umbrales: PSI > 0,2 genera alerta y una caída de AUC mayor de 0,05 genera revisión. Expuesto en `GET /v1/operaciones/monitoreo-modelos` y ejecutado por el job programado de Ronald.
  - [ ] `VIABILIDAD.md`:
    - ingresos con 5 fuentes (comisión de aporte de 1%, recargo de tarjeta de 2%, comisión del fiduciario compartida, informes agregados Oro con consentimiento y plan premium/B2B), coherentes con el código;
    - **costos de infraestructura cloud con precios citados de fuentes primarias**;
    - escalamiento a 12 meses: usuarios, TPS, AUM, costo por usuario y punto de equilibrio;
    - corrección del SOM (12.870) y de las comisiones de la S1.
  - [ ] Cifras validadas y citadas; `pytest` en verde.

---

### Trabajo de todos
- `docs/equipo/BITACORA_IA_S4.md`: **cada integrante agrega su fila el mismo día en que usa IA.**
- **Bitácora consolidada S1-S4** con el análisis ético final.
- `docs/equipo/GUION_S4.md`, con un banco de preguntas de comité de inversión y de regulador.
- Pitch de máximo 15 láminas.
- Ensayo general con jurado simulado.

---

## 4. Calendario de integración (sáb 12-dic → mar 22-dic)

| Día | Hito de coordinación | Jesús (RegTech/KYC) | Ronald (Producto/SecOps) | David (Front/Cumplimiento) | Daniel (Operación/Viabilidad) |
|---|---|---|---|---|---|
| **Sáb 12 / Dom 13** | Congelar `CONTRATO_API_S4.md` y crear ramas | `kyc.py` + dataset AML sintético | `schedule` + Dependabot (para que corra el primer cron) + `autenticacion.py` | Esqueleto de la matriz (PCI 1-12) y pantallas con datos mock del contrato | Estructura del plan de operación y modelo de costos |
| **Lun 14** | **Checkpoint 1 (20:00):** PR de Ronald (autenticación + CI programado) | Endpoints KYC + modelo AML entrenado | `rescate.py` + pruebas BOLA | Pantallas KYC y Privacidad | `monitoreo_modelos.py` + `salud.py` |
| **Mar 15 / Mié 16** | — | Cola de alertas, reporte, habeas data y `GOBERNANZA_IA.md` | Rescate en el cierre + `CALENDARIO_CONTROLES.md` + `RESPUESTA_FEEDBACK_S1_S3.md` | Rescate + Cumplimiento + `SANDBOX_REGULATORIO.md` | `VIABILIDAD.md` + Model Card v3 |
| **Jue 17** | **Checkpoint 2 (20:00):** merge a `main` Ronald → Jesús → Daniel → David; pipeline completo en verde | `openapi.yaml` + métricas AML | C4 y stakeholders actualizados | Conectar el front a la API real | Cifras citadas y revisadas |
| **Vie 18** | **Congelamiento de código (20:00)** | Pruebas E2E + capturas Swagger | Verificar la ejecución `schedule` y las evidencias | Matriz con enlaces finales + `npm run build` | Revisión cruzada de la matriz y el plan de operación |
| **Sáb 19** | Láminas, guion, video y **ensayo 1** | Láminas RegTech y gobernanza | Láminas de apertura y evolución + guion de la demo | **Video de respaldo** + láminas de cumplimiento | Láminas de operación y viabilidad |
| **Dom 20** | **Carga antes de las 20:00** (margen hasta las 23:59) | Exportar PDFs y bitácora consolidada | Revisión final de PDFs | Revisión de video y PDFs | Revisión de cifras en PDFs |
| **Lun 21** | **Ensayo general** con jurado simulado | | | | |
| **Mar 22** | **Evaluación final** | | | | |

---

## 5. Entregables PDF a cargar (domingo 20-dic, 23:59)

Convención obligatoria: `S4_EquipoD_<Entregable>.pdf`. Todo el código vive en Git.

1. `S4_EquipoD_RespuestaFeedback.pdf` — versión final del producto y observaciones de S1 a S3 resueltas (desde `RESPUESTA_FEEDBACK_S1_S3.md`).
2. `S4_EquipoD_MatrizCumplimiento.pdf` — desde `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md`.
3. `S4_EquipoD_SandboxRegulatorio.pdf` — desde `docs/cumplimiento/SANDBOX_REGULATORIO.md`.
4. `S4_EquipoD_RegTech_Gobernanza.pdf` — `AML_KYC.md` + `GOBERNANZA_IA.md`, con la Model Card v3 como anexo.
5. `S4_EquipoD_PlanOperacion.pdf` — desde `docs/operacion/PLAN_OPERACION.md`.
6. `S4_EquipoD_Viabilidad.pdf` — desde `docs/negocio/VIABILIDAD.md`.
7. `S4_EquipoD_Pitch.pdf` — **máximo 15 láminas**, una idea por lámina, capturas reales y **marcando todo lo simulado**.
8. `S4_EquipoD_Guion.pdf` — quién habla, en qué lámina y mensaje clave (no se lee durante el speech).
9. `S4_EquipoD_Bitacora.pdf` — bitácora de IA **consolidada S1-S4** con el análisis ético.
10. **Video de respaldo** de la demo (enlace o archivo, según permita el aula virtual).

---

## 6. Speech (15 min + 10 de preguntas) y rotación de roles

> **Reglas del profesor:** hablan los 4 integrantes; **nadie repite el mismo rol dos veces seguidas**; no se lee el guion; las láminas indican lo simulado; el jurado actúa como **comité de inversión y regulador**.

| Bloque | Min | Contenido | Responsable (rol S3 → S4) |
|---|---:|---|---|
| 1. Apertura y evolución | 2 | El problema con un dato (SOM corregido) y qué cambió de S1 a S4 con la retroalimentación resuelta | **Ronald** (seguridad → producto) |
| 2. Demo del producto final | 4 | KYC verificado → aporte → rescate → centro de privacidad → alerta AML en la vista del oficial | **Ronald** |
| 3. Cumplimiento | 3 | Matriz PCI-DSS/SUDEBAN con evidencias y propuesta de sandbox regulatorio | **David** (demo → cumplimiento) |
| 4. RegTech con IA y gobernanza | 3 | Monitoreo AML/KYC, métricas, supervisión humana y gobernanza de los 4 modelos | **Jesús** (negocio → IA/RegTech) |
| 5. Operación, viabilidad y cierre | 3 | HA, SLA, RPO/RTO, costos, escalamiento a 12 meses, riesgos abiertos y siguiente paso | **Daniel** (IA → operación y negocio) |
| Preguntas | 10 | Defensa cruzada: cada uno responde por su capa | **Los 4** |

---

## 7. Datos que se verifican contra la fuente primaria antes de llevarlos a las láminas

> Regla de la cátedra: todo dato obtenido con IA se valida contra una fuente primaria y se cita.

- [ ] **PCI-DSS v4.0**: numeración y frecuencia de los requisitos 6.3.3, 11.3.1, 11.3.2, 11.4, 3.6/3.7, 8.x y 10.4. También el alcance de SAQ A.
- [ ] **Res. SUDEBAN 010.25**: obligaciones de KYC/KYCC, plazo de conservación de registros y canal del reporte de actividad sospechosa a la UNIF a través del sujeto obligado.
- [ ] **Sandbox regulatorio**: si SUDEBAN tiene una figura formal. Si no la tiene, se presenta como piloto supervisado bajo la Res. 001.21.
- [ ] **SAIME** como fuente de verificación de identidad, y **listas de la ONU** que son de cribado obligatorio.
- [ ] **Precios de infraestructura cloud** usados en la viabilidad (con fecha de consulta).

---

## 8. Preguntas para validar con el profesor antes del martes 22
- ¿Es suficiente que el banco fiduciario, como sujeto obligado, tome la decisión final del KYC con InvierteYa aplicando KYCC, o espera que InvierteYa sea sujeto obligado desde la fase 1?
- ¿El fideicomiso colectivo con unidades se acepta como fideicomiso bancario (Res. 083.12) o lo ve como entidad de inversión colectiva (SUNAVAL)? *(Abierto desde la S3.)*
