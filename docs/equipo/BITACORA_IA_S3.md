# Bitácora de uso de IA y Análisis Ético — Sesión 3 · Equipo D (InvierteYa)

> **Regla de la cátedra:** declarar toda herramienta de IA utilizada, validar datos/cifras contra fuentes
> primarias o ejecución real de código, trabajar solo con datos sintéticos y pasar el código generado por
> SAST/SCA antes de integrarlo. El uso de IA no declarado penaliza el 50% del entregable técnico.

## Declaración de uso de IA

El Equipo D utilizó asistentes de IA (Antigravity / Gemini y Claude) durante la Sesión 3 para planificación,
definición del contrato de API, generación de código de modelos predictivos, backend, front-end, pipeline
DevSecOps y redacción de documentación técnica. Todas las métricas de los modelos de IA (precisión, recall,
F1, AUC, MAPE, MAE y sesgos por grupo) fueron **calculadas ejecutando código con scikit-learn** sobre datos
**100% sintéticos**; ninguna persona ni tarjeta real fue ingresada en herramientas de IA.

---

## 1. Registro de usos de IA (Sesión 3)

| Fecha | Integrante | Herramienta | Propósito | Prompt resumido | Qué usaron del resultado | Cómo lo validaron |
|---|---|---|---|---|---|---|
| 25-nov-2026 | Daniel Haro | Antigravity (Gemini) | Dividir la Sesión 3 en 4 tracks y congelar el contrato de API | "Tengo el plan de la Sesión 3 y las instrucciones del curso; divide el trabajo para 4 personas sin conflictos de Git y congela el contrato de API" | `docs/equipo/PLAN_TRABAJO_S3.md` y `docs/equipo/CONTRATO_API_S3.md` con propiedad de archivos, ramas y payloads JSON | Contraste directo con la rúbrica de la Sesión 3, el plan de respuesta a la S2 y la estructura real del repositorio |
| 25-nov-2026 | Daniel Haro | Antigravity (Gemini) | Dataset sintético de comportamiento y flujos diarios (IA predictiva) | "Genera un dataset sintético de 5.000 usuarios por 12 meses de eventos (aportes, rechazos 51/05, sesiones, lecciones, rescates) y una serie diaria de flujos por fideicomiso" | `ia/generar_dataset_comportamiento.py`, `data/dataset_comportamiento.csv`, `data/dataset_flujos_diarios.csv` y `docs/ia/DATASET_COMPORTAMIENTO.md` | Ejecución reproducible con semilla fija 42; pruebas automáticas (`test_ia_s3.py`) verificando 0 columnas PII y separación temporal estricta |
| 25-nov-2026 | Daniel Haro | Antigravity (Gemini) | Entrenar y medir el modelo predictivo de abandono y el pronóstico de flujos | "Compara regresión logística vs gradient boosting con split temporal (meses 1–9 vs 10–12) para predecir abandono a 60 días y construye un pronóstico simple de flujos (media móvil vs regresión)" | `ia/entrenar_abandono.py`, `ia/predictor_abandono.py`, `ia/pronostico_flujos.py`, gráficos ROC/confusión/importancia/flujos y JSON de métricas | Métricas calculadas con `scikit-learn`; validación de AUC ≥ 0,80, recall ≥ 0,70, análisis de sesgo por edad/ahorro y pruebas unitarias en verde |
| 25-nov-2026 | Daniel Haro | Antigravity (Gemini) | Reentrenar el modelo de perfil para el cuestionario conversacional en 2 tandas | "Actualiza el modelo de perfil para aceptar rangos de ahorro, imprevisto de $200, 'Prefiero no decirlo' como faltante prudente y 2 tandas, manteniendo 0 Conservador→Agresivo" | Actualización de `app/core/perfil.py`, `ia/comun.py`, `ia/generar_dataset.py`, `ia/entrenar.py`, `ia/predictor.py` y `docs/ia/MODEL_CARD.md` | Ejecución de `ia/entrenar.py`, pruebas `CP-16` a `CP-21` y nuevas pruebas S3 (`CP-22` a `CP-30`) + verificación de compatibilidad con `test_flujo.py` |
| 27-nov-2026 | Jesús Sayago | Claude (Opus 5.5) | Catálogo de 5 fideicomisos, aportes repartidos, privacidad/habeas data y módulo AES-256-GCM/KMS | "Implementa el Track 2 contra CONTRATO_API_S3.md: catálogo de 5 fideicomisos con idoneidad, adhesión firmada SHA-256, aporte repartido 100% con recargo tarjeta vs. Pago Móvil, endpoints IA/2 tandas, habeas data y cifrado AES-256-GCM con KMS simulado y capa Oro (k ≥ 10)" | `app/core/catalogo.py`, `app/core/fideicomiso.py`, `app/core/conciliacion.py`, `app/core/servicio.py`, `app/core/seguridad_datos.py`, `app/api/esquemas.py`, `app/main.py`, `docs/openapi.yaml` y `tests/test_catalogo_s3.py` (CP-30 a CP-56) | Pruebas automatizadas `pytest` (CP-30 a CP-56 y regresión de `test_flujo.py`), regeneración de `docs/openapi.yaml` desde FastAPI y validación en CI/CD con SAST (Bandit), SCA (`pip-audit`) y DAST (OWASP ZAP) |
| 29-nov-2026 | David Crespo | Claude Code (OpenCode) | Front-end MVP S3 (Explorar fideicomisos, cuestionario 2 tandas, aporte repartido, portafolio/IA/privacidad y panel de demo) | "Implementa el MVP de la Sesión 3 en el front-end respetando el contrato de API congelado y el guion de demo; usa solo datos sintéticos y deja el reparto 70/30 verificable" | `frontend/src/lib/api.ts`, `frontend/src/estado.tsx`, `frontend/src/lib/datos.ts`, `App.tsx`, `PanelDemo.tsx` y las pantallas `Cuestionario`, `Perfil`, `ExplorarFideicomisos`, `Adhesion`, `Tarjeta`, `Aporte`, `Resultado`, `Tanda2` y `Portafolio` | `npm run typecheck && npm run build` en verde (solo aviso de chunk >500 kB), `npm audit` con 0 vulnerabilidades, `pytest -q` con 64 pruebas en verde y smoke HTTP E2E: registro → KYC → Tanda 1 → catálogo → 2 adhesiones → aporte 70/30 ASIGNADO → portafolio → abandono ALTO → Tanda 2 → cierre conciliado |
| 29-nov-2026 | David Crespo | Claude Code (OpenCode) | Refinamiento UX para grabación: onboarding obligatorio hasta perfil, guía opcional de explorar/pago/aporte, vista "Explorar" independiente y pantalla grande | "Separa lo obligatorio de la guía opcional, evita que Explorar vuelva al onboarding y añade un modo pantalla grande para grabar la demo sin mostrar el panel del presentador" | `App.tsx`, `estado.tsx`, `PanelDemo.tsx` y ajustes de texto en `Registro`, `Kyc`, `Cuestionario`, `Perfil`, `ExplorarFideicomisos`, `Adhesion`, `Tarjeta`, `Aporte`, `Portafolio` y `Tanda2` | `npm run typecheck && npm run build` en verde, `pytest -q` con 64 pruebas en verde y `GET /app` con 200; flujo validado con `origenExploracion` y botón "Ir a mi portafolio" después del perfil |
| 26-nov-2026 | Ronald Gómez | Antigravity (Gemini) | Pipeline DevSecOps (GitHub Actions), auditoría SHA-256, STRIDE/OWASP, cifrado/datos y verificación legal SUDEBAN | "Implementa el pipeline DevSecOps de 5 jobs, el módulo de auditoría inmutable SHA-256 + cabeceras HTTP/CORS, el modelado STRIDE/OWASP, el documento de cifrado/capas Bronce-Plata-Oro y verifica las citas SUDEBAN" | `.github/workflows/devsecops.yml`, `app/core/auditoria.py`, `tests/test_auditoria_s3.py`, `docs/seguridad/STRIDE_OWASP_DEVSECOPS.md`, `docs/seguridad/CIFRADO_Y_DATOS.md`, `docs/seguridad/arquitectura_datos.mmd` y `docs/seguridad/VERIFICACION_LEGAL_SUDEBAN.md` | Compilación y prueba local (`py_compile` + validación stdlib de cadena SHA-256 y detección de alteraciones), revisión contra `CONTRATO_API_S3.md` y contraste de Gacetas Oficiales SUDEBAN vía búsqueda web |

---

## 2. Análisis ético consolidado (Sesión 3)

### 2.1 Confianza y transparencia en la IA (Comentario 4)
- **Redacción no invasiva:** el cuestionario elimina preguntas sensibles directas (*"¿cuánto ganas?"*) y las reemplaza por situaciones cotidianas (*"¿cuánto podrías apartar al mes sin apretarte?"*, *"si mañana tuvieras un gasto imprevisto de \$200..."*), con la salida cómoda **"Prefiero no decirlo"** tratada de forma prudente y un enlace **"¿Por qué te preguntamos esto?"** en cada paso.
- **No ocultamos la automatización:** la pantalla de perfil declara explícitamente *"Esta sugerencia la hace un modelo automático; tú decides y un asesor puede revisarla"*.
- **Contestabilidad:** se muestra qué factores suben o moderan el perfil, qué respuesta lo cambiaría y un botón **"No estoy de acuerdo con mi perfil"** que abre revisión humana.

### 2.2 Límites éticos de la IA predictiva (Comentario 2)
- **Ningún modelo mueve dinero ni cambia el perfil por sí solo:** tanto el clasificador de perfil como el modelo de abandono solo sugieren.
- **El abandono nunca penaliza al usuario:** la predicción de riesgo de abandono se usa exclusivamente para enviar avisos suaves de apoyo al hábito de ahorro (*"¿Quieres programar tu aporte de \$10 cada quincena?"*), nunca para cobrar comisiones mayores, restringir el servicio ni ejercer presión indebida.
- **Sin promesas de rendimiento:** ningún modelo predice precios de mercado ni promete ganancias; todo rendimiento histórico simulado lleva el aviso *"no garantiza resultados futuros"*.

### 2.3 Equidad y control de sesgos
- Tanto el modelo de **perfil de riesgo** como el modelo de **abandono** se evalúan de forma desagregada por **grupo de edad** (18–24, 25–40, 41+) y **rango de ahorro/ingreso** (ver `docs/ia/MODEL_CARD.md`).
- Las variables sensibles como edad e ingreso tienen peso acotado y están sujetas a pruebas automatizadas para detectar disparidades de exactitud o tasas desproporcionadas de falsos positivos.

### 2.4 Ética en el uso y monetización de datos (Comentario 6)
- **No se venden datos individuales:** la Res. SUDEBAN 001.21 (confidencialidad de operaciones) y el secreto bancario impiden comercializar perfiles individuales, además de destruir la confianza del usuario.
- **Privacidad por diseño (3 capas):** los datos entran cifrados con AES-256 (Bronce), se seudonimizan para entrenar modelos sin nombre ni cédula (Plata) y solo salen como **informes agregados con $k \ge 10$ personas por celda** (Oro), suprimiendo cualquier celda más pequeña.
- **Consentimiento granular y habeas data:** el consentimiento para informes agregados es opcional, está separado de los términos del servicio y puede retirarse desde la app, respetando los derechos de acceso, rectificación y supresión (Constitución, art. 28).
