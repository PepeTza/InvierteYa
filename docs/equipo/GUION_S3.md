# Guion de Exposición y Defensa · Sesión 3 (MVP Seguro con IA Integrada)

**InvierteYa · Equipo D** (Daniel Haro, Jesús Sayago, David Crespo, Ronald Gómez)  
**Presentación:** martes 1-dic-2026 · **Duración:** 15 min de exposición (con demo en vivo) + 5 min de preguntas  
**Presentación asociada:** `S3_EquipoD_Presentacion.pdf` (15 láminas)

> **Reglas clave para el día de la exposición:**
> 1. **Hablan los 4 integrantes** y **nadie repite el mismo rol que tuvo en la Sesión 2**.
> 2. **No leer el guion ni las láminas:** usar los mensajes clave como guía de memoria; cada integrante defiende su capa con soltura técnica.
> 3. **Transparencia explícita:** declarar en voz alta qué componentes son **simulados** (pasarela/ISO 8583, banco fiduciario, KMS en memoria, datasets sintéticos) y qué corre de forma real (FastAPI, modelos scikit-learn, AES-256-GCM, cadena SHA-256, React).

---

## 1. Matriz de tiempos y rotación de roles (15 minutos exactos)

*(Confirmar los nombres exactos en cada bloque verificando que ningún integrante repita el tema que expuso en la Sesión 2).*

| Bloque | Tiempo | Láminas | Capa que defiende | Responsable sugerido *(verificar rotación vs. S2)* |
|---|---:|---|---|---|
| **1. Apertura, Feedback S2, Negocio y Legal** | 2,5 min | L1 – L4 | Producto, modelo de ingresos/gastos y encaje SUDEBAN | *(Integrante A — quien NO abrió en S2)* |
| **2. Demo en vivo del MVP (Catálogo + 2 tandas + Aporte)** | 4,5 min | L5 – L7 | Recorrido completo en la app + API/conciliación | *(Integrante B — quien NO hizo demo en S2)* |
| **3. IA Predictiva, Model Card y Confianza** | 3,5 min | L8 – L10 | Abandono 60d, Perfil v2, Pronóstico de flujos y ética IA | *(Integrante C — quien NO expuso IA en S2)* |
| **4. DevSecOps, STRIDE, Cifrado y Datos (3 capas)** | 3,5 min | L11 – L14 | CI/CD 5 jobs, auditoría SHA-256, AES-256, Bronce/Plata/Oro, no-blockchain | *(Integrante D — quien NO expuso seguridad/técnico en S2)* |
| **5. Cierre y hoja de ruta Sesión 4** | 1,0 min | L15 | Logros, transparencia de lo simulado y próximos pasos S4 | *(Integrante A o cierre alternado)* |
| **Preguntas y defensa técnica** | 5,0 min | Todas | Defensa cruzada (todos dominan las 4 capas) | **Los 4 integrantes** |

---

## 2. Guion por bloque y lámina (mensajes clave, sin leer)

### Bloque 1 · Apertura, Feedback S2, Negocio y Legal (2,5 min · Láminas 1 a 4)

- **Lámina 1 (Portada — 15 s):**
  - Saludar y recordar en una frase qué es **InvierteYa**: inversión fraccionada desde \$5 mediante fideicomisos bancarios, ahora como **MVP seguro con IA predictiva integrada**.
  - Aclarar desde el inicio: todo lo externo (pasarela, banco fiduciario, KMS y datos de usuarios) es **simulado con datos 100% sintéticos**.
- **Lámina 2 (Respuesta a los 6 comentarios S2 — 40 s):**
  - Mostrar que **los 6 comentarios del profesor** de la Sesión 2 se tradujeron en código y controles reales:
    1. Catálogo de 5 fideicomisos con idoneidad y confirmación expresa.
    2. IA predictiva nueva (abandono a 60 días + pronóstico de flujos).
    3. Corrección del modelo de ingresos/gastos (Pago Móvil sin recargo vs. tarjeta con recargo transparente).
    4. Cuestionario en 2 tandas, lenguaje cotidiano, *"Prefiero no decirlo"* y revisión humana.
    5. Pipeline DevSecOps, auditoría inmutable con IP y encaje legal SUDEBAN verificado.
    6. Arquitectura de datos Bronce/Plata/Oro ($k \ge 10$) y prohibición de vender datos individuales.
- **Lámina 3 (Ingresos vs. Gastos — 45 s):**
  - Reconocer abiertamente el problema detectado en S2: cobrar 1% de aporte cuando la pasarela cuesta ~3% daba margen negativo en tarjeta.
  - Explicar la solución con **5 fuentes de ingreso** y **transparencia de comisiones (Res. 063.15)**:
    - Aporte por **Pago Móvil / Transferencia**: 1% comisión + **0% recargo** (canal incentivado, margen positivo).
    - Aporte con **Tarjeta**: 1% comisión + **2% recargo explícito** para cubrir el costo de pasarela.
    - **Revenue share** de la comisión anual fiduciaria (1,0%–2,5% sobre AUM), **fee B2B2C** al banco aliado, **servicios premium opcionales** e **informes agregados Capa Oro ($k \ge 10$, opt-in)**.
  - SOM unificado: 12.870 usuarios × \$20/mes ≈ **\$3,09M/año** de volumen; punto de equilibrio proyectado en **Año 2** *(supuesto del plan de negocio)*.
- **Lámina 4 (Encaje legal SUDEBAN — 30 s):**
  - **Fase 1:** InvierteYa opera como **proveedor tecnológico aliado a un banco fiduciario** autorizado por SUDEBAN (sin captar dinero ni constituirse aún como ITFB propia con 5 accionistas — Res. 001.21, Art. 5 lit. a).
  - Citar normas **vigentes verificadas en Gaceta Oficial**: Res. `001.21` (G.O. 42.151/42.162, registro cronológico con IP Art. 24), Res. `010.25` (G.O. 43.098, LC/FT y KYCC), Res. `083.12` (G.O. 39.941, fideicomisos) y Res. `063.15` (G.O. 40.809, transparencia de comisiones).

---

### Bloque 2 · Demo en vivo del MVP (4,5 min · Láminas 5 a 7)

> **Preparación previa (5 min antes de pasar al frente):**
> - Servidor `uvicorn app.main:app` arriba (sin `--reload`) en `http://127.0.0.1:8000/app` y Swagger en `/docs`.
> - En el panel de demo: pulsar **"Reiniciar recorrido"** y preseleccionar escenario **"Aprobada (00)"** antes del aporte.
> - Tener listo el **video de respaldo (3–4 min)** y `python scripts/demo_maria.py` si falla la red o el proyector.

- **Lámina 5 (Catálogo de 5 fideicomisos — 30 s):**
  - Explicar rápido la tabla de 5 fideicomisos simulados (`Liquidez USD`, `Renta Fija USD`, `Mixto Balanceado`, `Acciones BVC`, `Crecimiento Bolívares`), niveles de riesgo 1 a 5 y regla de idoneidad (`Conservador ≤ 2`, `Moderado ≤ 3`, `Agresivo ≤ 5`).
  - Destacar que elegir uno *"Por encima de tu perfil"* **no bloquea**, pero exige **confirmación expresa** y guarda sello de tiempo + `hash_adhesion` SHA-256.
- **Lámina 6 (Cuestionario en 2 tandas — 30 s):**
  - Resaltar los cambios de confianza: la edad ya viene del KYC; Tanda 1 tiene 6 preguntas cotidianas con *"¿Por qué te preguntamos esto?"* y *"Prefiero no decirlo"*; Tanda 2 (*"Afinemos tu perfil"*) es opcional tras el primer aporte.
- **Lámina 7 → Cambio a pantalla en vivo (Demo — 3,5 min):**
  1. **Registro + KYC simulado (20 s):** mostrar que el KYC aporta la edad y el backend cifra email y edad en reposo con AES-256-GCM.
  2. **Cuestionario Tanda 1 (40 s):** mostrar el enlace *"¿Por qué te preguntamos esto?"*, la caída \$100→\$80 y la opción *"Prefiero no decirlo"*.
  3. **Perfil explicable (35 s):** señalar el aviso *"modelo automático; tú decides y un asesor puede revisarla"*, los factores que suben/moderan, *"¿Qué respuesta cambiaría tu perfil?"* y el botón **"No estoy de acuerdo con mi perfil"**.
  4. **Explorar fideicomisos y adhesión (40 s):** filtrar por riesgo, comparar 2 fideicomisos, mostrar la advertencia de *"Por encima de tu perfil"* y firmar adhesión (mostrando el hash SHA-256 generado).
  5. **Aporte repartido (45 s):** distribuir **70% Renta Fija USD + 30% Mixto Balanceado**, alternar **Tarjeta (1%+2%)** vs. **Pago Móvil (1%+0%)** para evidenciar la transparencia de comisiones y confirmar el aporte (unidades asignadas por fideicomiso + traza ISO 8583 simulada).
  6. **Portafolio + Aviso de abandono + Cierre (30 s):** mostrar el consolidado por fideicomiso, activar el toggle de simulación de inactividad para ver el **aviso suave de abandono**, enseñar los controles de **consentimiento / habeas data** y ejecutar el **cierre del día** (conciliación 3 niveles por fideicomiso).

---

### Bloque 3 · IA Predictiva, Model Card y Confianza (3,5 min · Láminas 8 a 10)

- **Lámina 8 (Arquitectura de IA en 5 piezas — 40 s):**
  - Pasar de 2 piezas (S2) a **5 componentes**: Perfil v2 (reentrenado), Tutor predefinido (sin LLM = 0 alucinaciones), **Abandono 60d (nuevo)**, **Pronóstico de flujos (nuevo)** y diseño de rescate/cambio de perfil para S4.
  - Subrayar los **límites éticos no negociables**: ningún modelo mueve dinero, cambia el perfil ni predice precios del mercado; el abandono solo sugiere recordatorios suaves.
- **Lámina 9 (Modelo de abandono a 60 días — 1,5 min):**
  - Destacar el rigor metodológico: **split temporal estricto** (entrenamiento meses 1–9, prueba meses 10–12 sobre 5.000 usuarios sintéticos × 12 meses = 58.004 filas, **cero fuga del futuro**).
  - Comparación: Regresión Logística vs. **Gradient Boosting** (elegido: **AUC = 0,886**, **Recall = 0,874**, F1 = 0,811; cumple metas AUC ≥ 0,80 y Recall ≥ 0,70).
  - Explicabilidad: las señales principales son sesiones/mes, días desde el último aporte y aportes en 90 días; el endpoint devuelve hasta 3 razones legibles en español.
  - Auditoría de sesgos: AUC parejo (`0,882–0,891`) entre todos los grupos de edad y capacidad de ahorro (aunque ni edad ni ahorro entran al modelo).
- **Lámina 10 (Perfil v2 y Pronóstico de flujos — 1,2 min):**
  - **Perfil v2:** Regresión Logística (`C=10`) alcanza **91,4% exactitud**, F1 por clase `0,913 / 0,921 / 0,881`, **0 Conservador→Agresivo** y 4,6% a revisión humana (< 60% de confianza). Quienes eligen *"Prefiero no decirlo"* o solo Tanda 1 reciben tratamiento prudente (regla dura: sin fondo de emergencia nunca Agresivo).
  - **Pronóstico de flujos para el fiduciario:** Regresión Ridge con rezagos 1d/7d + quincena + fin de semana logra **MAPE 6,23%** frente a **28,86%** de la media móvil (4,6× menos error; proyección 7 días de \$57.483 en los 5 fideicomisos).

---

### Bloque 4 · DevSecOps, STRIDE, Cifrado y Datos (3,5 min · Láminas 11 a 14)

- **Lámina 11 (Pipeline DevSecOps — 50 s):**
  - Mostrar `.github/workflows/devsecops.yml` con **5 jobs automatizados**: pruebas unitarias + build front-end, **Bandit (SAST)**, **`pip-audit` + `npm audit` (SCA)**, **Gitleaks (secretos)** y **OWASP ZAP Baseline (DAST)** levantando FastAPI real en el runner.
  - Mencionar el hardening en `app/core/auditoria.py`: CORS restrictivo + cabeceras `CSP`, `HSTS`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`.
- **Lámina 12 (STRIDE, OWASP API Top 10 y Auditoría SHA-256 — 55 s):**
  - Recorrer cómo el análisis STRIDE cubre las 6 superficies críticas (registro/KYC, catálogo/adhesión, aporte repartido, pasarela/ISO 8583, cierre/conciliación, endpoints IA/privacidad) mapeadas a **OWASP API Security Top 10**.
  - Destacar la **bitácora inmutable `BitacoraAuditoria`**: encadena cada operación sensible con `hash_previo → hash_actual` (SHA-256), registrando IP, fecha/hora, usuario, origen y destino (cumpliendo Art. 24 de Res. 001.21) y verificable con `GET /v1/operaciones/auditoria`.
- **Lámina 13 (Cifrado y Capas Bronce / Plata / Oro — 55 s):**
  - Señalar el diagrama: **TLS 1.3** en tránsito, **PCI DSS SAQ A** (PAN/CVV solo toca la pasarela), **AES-256-GCM** con envoltorio KEK/DEK y rotación versionada en `app/core/seguridad_datos.py` *(KMS simulado en memoria en el MVP)*.
  - Explicar las **3 capas**: **Bronce** (PII cifrada operacional), **Plata** (seudonimizada con HMAC irreversible, 0 PII para entrenar IA) y **Oro** (agregada con **supresión automática si $k < 10$** y solo con consentimiento opt-in).
- **Lámina 14 (Ética, Habeas Data y por qué NO blockchain — 50 s):**
  - **No vendemos datos individuales** (secreto bancario + Res. 001.21 + ética).
  - **Habeas Data (Constitución art. 28):** consentimiento separado (`PUT /consentimiento`), derecho de acceso (`GET /datos-personales`) y supresión/anonimización (`DELETE /datos-personales`, preservando solo el rastro contable LC/FT exigido al banco).
  - **Por qué NO usamos blockchain:** (1) choca con el derecho de supresión (art. 28), (2) expone trazas bancarias confidenciales, (3) latencia y costo innecesarios para micro-aportes con un fiduciario regulado, y (4) nuestra cadena SHA-256 registra cada evento en $O(1)$ y permite verificación determinística de manipulaciones en toda la cadena.

---

### Bloque 5 · Cierre y Hoja de Ruta Sesión 4 (1,0 min · Lámina 15)

- **Lámina 15 (Cierre — 60 s):**
  - Resumir los 4 pilares entregados y probados en GitHub: MVP multi-fideicomiso, 3 modelos de IA evaluados con Model Card, pipeline DevSecOps + auditoría SHA-256, y cifrado AES-256 + capas Bronce/Plata/Oro.
  - Declarar con claridad la lista de lo simulado y abrir hacia la **Sesión 4**: RegTech AML/KYCC (Res. 010.25), matriz formal PCI/SUDEBAN, ruta ITFB y modelos de rescate anticipado / cambio de perfil.
  - Dar paso a las preguntas del docente.

---

## 3. Banco rápido de preguntas difíciles para los 5 min de defensa

| Pregunta probable del profesor | Respuesta directa y verificada |
|---|---|
| **¿El fideicomiso colectivo con unidades no choca con SUNAVAL (entidad de inversión colectiva)?** | Es justamente un punto que queremos validar hoy: en Fase 1 el vehículo es un **fideicomiso de inversión bancario** bajo Res. SUDEBAN 083.12 (patrimonio autónomo administrado por un banco fiduciario) y la casa de bolsa regulada por SUNAVAL solo ejecuta los lotes. Si el regulador exigiera figura de fondo mutual/EIC, se estructuraría junto a la sociedad administradora aliada en la matriz de S4. |
| **¿Por qué no piden licencia ITFB de una vez bajo Res. 001.21?** | La Res. 001.21 exige sociedad anónima con mínimo 5 accionistas (Art. 5 lit. a), capital, infraestructura certificada y autorización previa. En Fase 1 operamos como **proveedor tecnológico aliado al banco**, apalancando su licencia fiduciaria mientras validamos tracción; la ruta ITFB queda planificada para Fase 2. |
| **¿Cómo aseguran que el modelo de abandono no tiene fuga de datos del futuro?** | Usamos un **split estrictamente temporal**: las variables al corte $t$ solo leen historial $\le t$; entrenamos con cortes meses 3–7 (etiquetas hasta mes 9) y evaluamos en el corte mes 10 prediciendo meses 11–12. Hay prueba automatizada en `test_ia_s3.py`. |
| **¿Por qué elegir Gradient Boosting si Regresión Logística tenía mayor recall (0,902 vs 0,874)?** | Ambos superan las metas (AUC ≥ 0,80 y recall ≥ 0,70), pero Gradient Boosting obtiene mejor **AUC (0,886 vs 0,884)**, mejor **F1 (0,811 vs 0,808)** y reduce los falsos positivos en 114 usuarios (686 vs 800), evitando fatigar a usuarios activos con recordatorios innecesarios. |
| **¿Qué pasa si alguien pide borrar sus datos (`DELETE /datos-personales`) pero tiene aportes en el fideicomiso?** | Se anonimizan/suprimen los datos de perfilamiento y uso en Bronce/Plata y se revocan consentimientos, pero se **conserva el registro contable mínimo** exigido al banco fiduciario por normativa LC/FT (Res. 010.25) durante el plazo legal de retención. |
| **¿Cómo prueban que la bitácora SHA-256 detecta manipulación?** | Cada evento firma `SHA256(json_canonico + hash_previo)`. En `tests/test_auditoria_s3.py` alteramos un campo de un registro intermedio y `verificar_integridad()` detecta inmediatamente la ruptura de la cadena. |
| **¿Todo eso de AES-256 y KMS es real o solo teoría?** | El cifrado **AES-256-GCM** es real usando la librería `cryptography` en `app/core/seguridad_datos.py`, con nonce de 96 bits y rotación de `DEK` probada en `tests/test_catalogo_s3.py`. Lo que está **simulado en memoria** es el almacén de la llave maestra (KMS), que en producción migraría a AWS KMS o HashiCorp Vault sin cambiar la lógica de aplicación. |
