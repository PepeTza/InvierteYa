# Guion de Exposición y Defensa · Sesión 3 (MVP Seguro con IA Integrada)

**InvierteYa · Equipo D** (Daniel Haro, Jesús Sayago, David Crespo, Ronald Gómez)  
**Presentación:** martes 1-dic-2026 · **Duración:** 15 min de exposición (con demo en vivo) + 5 min de preguntas  
**Presentación asociada:** `S3_EquipoD_Presentacion.pdf` (12 láminas)

> **Reglas clave para el día de la exposición:**
> 1. **Hablan los 4 integrantes**, defendiendo cada uno la capa técnica que implementó y documentó en el repositorio (Track 1–4).
> 2. **No leer el guion ni las láminas:** usar los mensajes clave como guía de memoria; cada integrante defiende su capa con soltura técnica.
> 3. **Transparencia explícita:** declarar en voz alta qué componentes son **simulados** (pasarela/ISO 8583, banco fiduciario, KMS en memoria, datasets sintéticos) y qué corre de forma real (FastAPI, modelos scikit-learn, AES-256-GCM, cadena SHA-256, React).

---

## 1. Matriz de tiempos y reparto de expositores (15 minutos exactos)

| Bloque | Tiempo | Láminas | Capa que defiende (Track del repositorio) | Responsable |
|---|---:|---|---|---|
| **1. Apertura, Negocio, Legal y Catálogo Backend** | 3,0 min | L1 – L5 | Producto, modelo de ingresos/gastos, encaje SUDEBAN y catálogo backend (Track 2) | **Jesús Sayago** |
| **2. Demo en vivo del MVP (App React + API)** | 4,0 min | L6 + Demo | Recorrido completo en la app en pantalla grande + cierre/conciliación (Track 3) | **David Crespo** |
| **3. IA Predictiva, Model Card y Confianza** | 3,5 min | L7 – L9 | Perfil v2, abandono a 60 días, pronóstico de flujos y ética IA (Track 1) | **Daniel Haro** |
| **4. DevSecOps, STRIDE, Cifrado y Privacidad** | 3,5 min | L10 – L11 | CI/CD 5 jobs en verde, auditoría SHA-256, AES-256, Bronce/Plata/Oro y no-blockchain (Track 4) | **Ronald Gómez** |
| **5. Cierre y hoja de ruta Sesión 4** | 1,0 min | L12 | Logros S3, punto a validar (SUNAVAL) y próximos pasos S4 | **Jesús Sayago** |
| **Preguntas y defensa técnica** | 5,0 min | Todas | Defensa cruzada (cada integrante respalda su capa) | **Los 4 integrantes** |

---

## 2. Guion por bloque y lámina (mensajes clave, sin leer)

### Bloque 1 · Apertura, Negocio, Legal y Catálogo Backend — Jesús Sayago (3,0 min · Láminas 1 a 5)

- **Lámina 1 (Portada — 15 s):**
  - Saludar y recordar en una frase qué es **InvierteYa**: plataforma de inversión fraccionada desde \$5 mediante fideicomisos bancarios, ahora como **MVP seguro con IA predictiva integrada**.
  - Aclarar desde el inicio: lo externo (pasarela, banco fiduciario, KMS y datos de usuarios) es **simulado con datos 100% sintéticos**.
- **Lámina 2 (InvierteYa hoy: de prototipo a MVP seguro — 35 s):**
  - Mostrar que los **6 comentarios del profesor** de la Sesión 2 se tradujeron en 4 pilares verificables en el repositorio:
    1. **Catálogo bancario:** 5 fideicomisos con idoneidad automática, adhesión firmada y aporte repartido.
    2. **IA predictiva:** abandono a 60 días, pronóstico de flujos y cuestionario en 2 tandas.
    3. **DevSecOps:** 5 controles automatizados en verde, STRIDE/OWASP y bitácora SHA-256.
    4. **Privacidad:** cifrado AES-256-GCM, capas Bronce/Plata/Oro y Habeas Data.
- **Lámina 3 (Modelo de negocio sostenible — 45 s):**
  - Reconocer el ajuste frente a S2: cobrar 1% de aporte cuando la pasarela cuesta ~3% daba margen negativo en tarjeta.
  - Explicar el esquema corregido y transparente (**Res. SUDEBAN 063.15**):
    - **Pago Móvil / Transferencia:** 1% comisión + **0% recargo** (canal principal con margen positivo desde \$5).
    - **Tarjeta:** 1% comisión + **2% recargo transparente** que cubre el costo de pasarela.
    - **Revenue share** sobre AUM (1,0%–2,5% anual con el banco fiduciario) + **fee B2B2C** al banco aliado e **informes agregados Capa Oro ($k \ge 10$, opt-in)**.
  - Proyección: SOM anual de **\$3,09M** (12.870 usuarios × \$20/mes) y punto de equilibrio estimado en **Año 2** *(supuesto del plan de negocio)*.
- **Lámina 4 (Encaje regulatorio: Fase 1 con banco fiduciario — 40 s):**
  - **Fase 1:** InvierteYa opera como **proveedor tecnológico aliado** sin captar fondos ni custodiar títulos; el dinero entra al patrimonio autónomo del banco fiduciario bajo la **regla de cuatro ojos** (InvierteYa propone lotes diarios; el banco aprueba e instruye a la casa de bolsa BVC/CVV). **Fase 2:** ruta ITFB propia (Res. 001.21, Art. 5 lit. a — 5 accionistas).
  - Citar las 4 normas vigentes verificadas en Gaceta Oficial: **001.21** (G.O. 42.162, bitácora con IP Art. 24), **010.25** (G.O. 43.098, LC/FT vigente y KYCC; deroga 083.18), **083.12** (G.O. 39.941, fideicomisos) y **063.15** (G.O. 40.809, transparencia de comisiones).
- **Lámina 5 (Catálogo de 5 fideicomisos e idoneidad — 45 s):**
  - Presentar los 5 fideicomisos simulados (`Liquidez USD`, `Renta Fija USD`, `Mixto Balanceado`, `Acciones BVC`, `Crecimiento Bolívares`), con niveles de riesgo 1 a 5, mínimos desde \$5 y nota explícita *"Rendimientos históricos simulados; no garantizan resultados futuros"*.
  - Destacar las reglas del backend: idoneidad automática (`Conservador ≤ 2`, `Moderado ≤ 3`, `Agresivo ≤ 5`), **confirmación expresa + hash SHA-256** si el usuario elige uno por encima de su perfil (no bloquea), y **aporte repartido 100%** con conciliación en 3 niveles por fideicomiso.

---

### Bloque 2 · Demo en vivo del MVP — David Crespo (4,0 min · Lámina 6 + App en vivo)

> **Preparación previa (5 min antes de pasar al frente):**
> - Servidor `uvicorn app.main:app` arriba (sin `--reload`) en `http://127.0.0.1:8000/app` (modo **pantalla grande** para la demo) y Swagger en `/docs`.
> - En el panel de demo: pulsar **"Reiniciar recorrido"** y preseleccionar escenario **"Aprobada (00)"** antes del aporte.
> - Tener listo el **video de respaldo (3–4 min)** y `python scripts/demo_maria.py` si falla la red o el proyector.

- **Lámina 6 (Demo en vivo: recorrido de extremo a extremo — 30 s):**
  - Presentar los 6 pasos del recorrido (`1. KYC → 2. Perfil → 3. Catálogo → 4. Adhesión → 5. Aporte 70/30 → 6. Cierre`) y los escenarios controlables en vivo: *Aprobada (00)*, *Rechazo (51)*, *Timeout/Reverso 0400* y *Simulación de inactividad*.
- **Cambio a pantalla en vivo en la app React (3,5 min):**
  1. **Registro + KYC simulado (20 s):** mostrar que el KYC aporta la edad automáticamente y el backend cifra email y edad en reposo con AES-256-GCM.
  2. **Cuestionario Tanda 1 (40 s):** mostrar el lenguaje cotidiano, el enlace *"¿Por qué te preguntamos esto?"*, el mini gráfico de caída \$100→\$80 y la opción *"Prefiero no decirlo"*.
  3. **Perfil explicable (35 s):** señalar el aviso *"modelo automático; tú decides y un asesor puede revisarla"*, los factores que suben/moderan, contrafactuales (*"¿Qué respuesta cambiaría tu perfil?"*), el botón **"No estoy de acuerdo con mi perfil"** y la Tanda 2 opcional.
  4. **Explorar fideicomisos y adhesión (40 s):** filtrar por riesgo, comparar 2 fideicomisos, mostrar la advertencia cuando supera el perfil y firmar adhesión (mostrando el hash SHA-256 generado).
  5. **Aporte repartido 70/30 (45 s):** distribuir **70% Renta Fija USD + 30% Mixto Balanceado**, alternar **Tarjeta (1%+2%)** vs. **Pago Móvil (1%+0%)** para evidenciar la transparencia de comisiones y confirmar el aporte (unidades asignadas + traza ISO 8583 simulada).
  6. **Portafolio + Aviso de abandono + Cierre (30 s):** mostrar el consolidado por fideicomiso, activar la simulación de inactividad para ver el **aviso suave de abandono**, enseñar los controles de **consentimiento / habeas data** y ejecutar el **cierre del día** (conciliación 3 niveles por fideicomiso).

---

### Bloque 3 · IA Predictiva, Model Card y Confianza — Daniel Haro (3,5 min · Láminas 7 a 9)

- **Lámina 7 (Perfil de riesgo: menos fricción, más confianza — 1,0 min):**
  - Explicar el rediseño orientado a confianza: **Tanda 1 de 6 preguntas** cotidianas (edad desde KYC y opción *"Prefiero no decirlo"* tratada con prudencia) + **Tanda 2 opcional**.
  - **Resultados del clasificador (Regresión Logística, 5.000 perfiles sintéticos):** **91,4% exactitud**, F1 por clase `0,913 / 0,921 / 0,881`, **0 Conservador→Agresivo** en 5 semillas probadas y **4,6% enviado a revisión humana** (confianza < 60% o cuando el usuario pulsa *"No estoy de acuerdo"*).
  - **Regla inquebrantable:** sin fondo de emergencia (\$200) el perfil nunca puede ser Agresivo.
  - **Tutor sin LLM:** microlecciones redactadas por humanos y seleccionadas por reglas (**0% riesgo de alucinaciones o promesas de rendimiento**).
- **Lámina 8 (IA predictiva: abandono del ahorro a 60 días — 1,5 min):**
  - Destacar el rigor metodológico: **split estrictamente temporal** (entrenamiento meses 1–9, prueba meses 10–12 sobre 5.000 usuarios sintéticos × 12 meses = 58.004 filas, **0 fuga del futuro**).
  - Comparación: Regresión Logística vs. **Gradient Boosting** (elegido: **AUC = 0,886** vs. meta ≥ 0,80; **Recall = 0,874** vs. meta ≥ 0,70; F1 = 0,811 y 114 falsos positivos menos).
  - **Explicable y sin sesgo:** el endpoint devuelve hasta 3 motivos legibles en español (sesiones/mes, días sin aportar, aportes en 90 días); el AUC se mantiene parejo (`0,882–0,891`) entre grupos de edad y rango de ahorro.
  - **Límite ético:** solo dispara recordatorios suaves de hábito (*"¿Quieres programar tu aporte de \$10 cada quincena?"*); nunca penaliza ni sube comisiones.
- **Lámina 9 (Pronóstico de flujos para el banco fiduciario — 1,0 min):**
  - **Planificación de lotes:** Regresión Ridge con rezagos 1d/7d, efecto quincena y fin de semana alcanza **MAPE 6,23%** frente a **28,86%** de la media móvil (**4,6× menos error**; proyección 7 días de **\$57,5k** en los 5 fideicomisos).
  - **Ecosistema de 5 piezas IA:** Perfil v2, Tutor sin LLM, Abandono 60d, Pronóstico de flujos y diseño S4 (rescate 30d + cambio de perfil).
  - **Control humano total:** ningún modelo mueve dinero, cambia el perfil ni predice precios de mercado.

---

### Bloque 4 · DevSecOps, STRIDE, Cifrado y Privacidad — Ronald Gómez (3,5 min · Láminas 10 a 11)

- **Lámina 10 (DevSecOps: 5 controles automatizados en verde — 1,8 min):**
  - Mostrar evidencia real de `.github/workflows/devsecops.yml` corriendo **5/5 jobs en verde (1m 30s)** en GitHub Actions:
    1. **Tests & Build:** 64 pruebas `pytest` en verde + build React/TS.
    2. **SAST (Bandit):** 0 alertas High / Medium en 4.298 líneas.
    3. **SCA (`pip-audit` + `npm audit`):** 0 vulnerabilidades conocidas en dependencias.
    4. **Secretos (Gitleaks):** 0 credenciales expuestas en el historial Git.
    5. **DAST (OWASP ZAP Baseline):** 64 PASS, 0 FAIL sobre FastAPI real levantado en el runner.
  - Resumir el modelado **STRIDE + OWASP API Top 10** en las 6 superficies críticas, el hardening HTTP en `app/core/auditoria.py` (`CSP`, `HSTS`, `X-Frame-Options: DENY`, `CORS` restrictivo) y la **bitácora inmutable SHA-256** (`hash_previo → hash_actual` con IP, usuario, fecha/hora, origen y destino, cumpliendo Art. 24 de Res. 001.21).
- **Lámina 11 (Privacidad por diseño: Bronce, Plata y Oro — 1,7 min):**
  - Recorrer las **3 capas de datos**:
    - **Bronce (Operativa):** PII cifrada con **AES-256-GCM** real (`cryptography`) + envoltorio y rotación KEK/DEK en `app/core/seguridad_datos.py` *(KMS simulado en memoria)*. Sin PAN ni CVV (**PCI DSS SAQ A**).
    - **Plata (IA sin PII):** ID opaco HMAC irreversible y **0 columnas personales** para entrenar los modelos de IA.
    - **Oro (Agregada, $k \ge 10$):** solo tendencias de ahorro con consentimiento *opt-in* separado; cualquier celda con menos de 10 personas se suprime automáticamente.
  - **Habeas Data (Constitución art. 28) y por qué NO blockchain:** nunca vendemos perfiles individuales (secreto bancario + Res. 001.21 + ética); los derechos de acceso y supresión (`GET`/`DELETE /datos-personales`) son incompatibles con una cadena pública inmutable. La integridad del rastro contable y de auditoría se garantiza en $O(1)$ con nuestra cadena SHA-256.

---

### Bloque 5 · Cierre y Hoja de Ruta Sesión 4 — Jesús Sayago (1,0 min · Lámina 12)

- **Lámina 12 (Lo que sigue — 60 s):**
  - **Logros Sesión 3:** MVP multi-fideicomiso conectado de extremo a extremo, 3 modelos de IA medidos con Model Card, pipeline DevSecOps 5/5 en verde y cifrado AES-256 en 3 capas.
  - **Transparencia de lo simulado:** reafirmar que pasarela ISO 8583, banco fiduciario, KMS en memoria y datasets son simulados.
  - **Punto a validar con el docente:** encaje del fideicomiso bancario colectivo (Res. 083.12) frente a la figura de Entidad de Inversión Colectiva (SUNAVAL).
  - **Hoja de ruta Sesión 4:** RegTech AML/KYCC (Res. 010.25), matriz formal PCI/SUDEBAN, ruta de licencia ITFB y modelos de segunda ola (rescate anticipado y cambio de perfil).
  - Dar paso a los 5 minutos de preguntas.

---

## 3. Banco rápido de preguntas difíciles para los 5 min de defensa

| Pregunta probable del profesor | Respuesta directa y verificada |
|---|---|
| **¿El fideicomiso colectivo con unidades no choca con SUNAVAL (entidad de inversión colectiva)?** | Es justamente el punto que dejamos abierto para validar hoy: en Fase 1 el vehículo es un **fideicomiso de inversión bancario** bajo Res. SUDEBAN 083.12 (patrimonio autónomo administrado por un banco fiduciario) y la casa de bolsa regulada por SUNAVAL solo ejecuta los lotes. Si el regulador exigiera figura de fondo mutual/EIC, se estructuraría junto a la sociedad administradora aliada en la matriz de S4. |
| **¿Por qué no piden licencia ITFB de una vez bajo Res. 001.21?** | La Res. 001.21 exige sociedad anónima con mínimo 5 accionistas (Art. 5 lit. a), capital, infraestructura certificada y autorización previa. En Fase 1 operamos como **proveedor tecnológico aliado al banco**, apalancando su licencia fiduciaria mientras validamos tracción; la ruta ITFB queda planificada para Fase 2. |
| **¿Cómo aseguran que el modelo de abandono no tiene fuga de datos del futuro?** | Usamos un **split estrictamente temporal**: las variables al corte $t$ solo leen historial $\le t$; entrenamos con cortes meses 3–7 (etiquetas hasta mes 9) y evaluamos en el corte mes 10 prediciendo meses 11–12. Hay prueba automatizada en `test_ia_s3.py`. |
| **¿Por qué elegir Gradient Boosting si Regresión Logística tenía mayor recall (0,902 vs 0,874)?** | Ambos superan las metas (AUC ≥ 0,80 y recall ≥ 0,70), pero Gradient Boosting obtiene mejor **AUC (0,886 vs 0,884)**, mejor **F1 (0,811 vs 0,808)** y reduce los falsos positivos en 114 usuarios (686 vs 800), evitando fatigar a usuarios activos con recordatorios innecesarios. |
| **¿Qué pasa si alguien pide borrar sus datos (`DELETE /datos-personales`) pero tiene aportes en el fideicomiso?** | Se anonimizan/suprimen los datos de perfilamiento y uso en Bronce/Plata y se revocan consentimientos, pero se **conserva el registro contable mínimo** exigido al banco fiduciario por normativa LC/FT (Res. 010.25) durante el plazo legal de retención. |
| **¿Cómo prueban que la bitácora SHA-256 detecta manipulación?** | Cada evento firma `SHA256(json_canonico + hash_previo)`. En `tests/test_auditoria_s3.py` alteramos un campo de un registro intermedio y `verificar_integridad()` detecta inmediatamente la ruptura de la cadena. |
| **¿Todo eso de AES-256 y KMS es real o solo teoría?** | El cifrado **AES-256-GCM** es real usando la librería `cryptography` en `app/core/seguridad_datos.py`, con nonce de 96 bits y rotación de `DEK` probada en `tests/test_catalogo_s3.py`. Lo que está **simulado en memoria** es el almacén de la llave maestra (KMS), que en producción migraría a AWS KMS o HashiCorp Vault sin cambiar la lógica de aplicación. |
