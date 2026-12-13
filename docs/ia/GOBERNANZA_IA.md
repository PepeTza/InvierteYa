# Gobernanza de la IA · InvierteYa

**InvierteYa · Equipo D · Sesión 4** · Responsable: Jesús Sayago (Track 1) · Monitoreo y drift (§5): Daniel Haro (Track 4)  
**Complementa:** `docs/ia/MODEL_CARD.md` (detalle técnico de cada modelo) y `docs/regtech/AML_KYC.md`

> Todos los modelos se entrenaron y midieron con **datos 100% sintéticos**. Antes de producción deben recalibrarse con datos reales autorizados, bajo este mismo marco.

---

## 1. Inventario de modelos y responsables

| Modelo | Qué hace | Quién ve el resultado | Riesgo si se equivoca | Nivel de riesgo del uso | Dueño del modelo | Aprueba cambios |
|---|---|---|---|---|---|---|
| **Perfil de riesgo v2** (regresión logística) | Sugiere Conservador / Moderado / Agresivo | Usuario y banco (idoneidad) | Invertir en algo más riesgoso de lo adecuado | **Alto** (idoneidad regulada) | Equipo de IA | Cumplimiento + banco fiduciario |
| **Abandono del ahorro** (gradient boosting) | Probabilidad de dejar de aportar en 60 días | Usuario (aviso suave, solo con consentimiento) | Un recordatorio de más o de menos | Bajo | Equipo de IA | Producto |
| **Pronóstico de flujos** (Ridge) | Flujo neto por fideicomiso, mañana y 7 días | Banco fiduciario | Lote mal dimensionado (el banco ajusta) | Medio | Equipo de IA | Banco fiduciario |
| **AML de anomalías** (Isolation Forest + reglas) | Puntaje de actividad sospechosa | **Solo el oficial de cumplimiento** | No detectar un caso, o revisar a un inocente | **Alto** (LC/FT) | Cumplimiento | Oficial de cumplimiento del banco |

Cada modelo tiene una **versión** guardada con el artefacto (`ia/*.joblib`; para AML `aml-if-2026.12-s4`) y sus métricas en `docs/ia/metricas*.json`.

---

## 2. Explicabilidad: qué se explica y a quién

| Modelo | Al usuario | Al operador o regulador |
|---|---|---|
| Perfil | Explicación en lenguaje simple, **qué respuesta lo cambiaría** (contrafactual), probabilidad y aviso *"lo sugiere un modelo; tú decides"* | Importancia de variables (Model Card §3), puntaje por reglas vs modelo |
| Abandono | Hasta 3 factores legibles y una sugerencia suave | Importancia por permutación (Model Card §2.3) |
| Flujos | — | Error por fideicomiso (MAE, MAPE) |
| AML | **Nada**: prohibición de revelación (la ley impide avisar al investigado) | Cada alerta trae **tipologías con números concretos** (p. ej. *"5 aportes en 24 h entre 90% y 99,9% del umbral"*), el desglose `score_reglas` / `score_modelo` y, si alertó el modelo, los rasgos atípicos. El reporte lista hechos y operaciones |

**Principio:** una alerta que el oficial no puede entender no se puede defender ante el regulador. Por eso las reglas (explicables) van **primero** y el modelo es la **segunda línea**.

---

## 3. Gestión de sesgos

### 3.1 Qué se mide

| Modelo | Grupos auditados | Métrica de equidad | Resultado (sintético) |
|---|---|---|---|
| Perfil | Edad, ahorro, "prefiero no decir", tanda | Exactitud y % Agresivo predicho vs real | Exactitud ≥ 89,6% en todos los grupos; 0 Conservador→Agresivo (Model Card §3.3) |
| Abandono | Edad, ahorro | AUC y recall por grupo | AUC entre 0,882 y 0,891 (Model Card §2.4) |
| AML | Rango de edad, rango de ahorro | **Tasa de falsos positivos** por grupo (a quién se revisa de más) | Ver §3.2 |

En AML la métrica de equidad relevante es la **tasa de falsos positivos**: un falso positivo significa que un cliente legítimo queda bajo revisión.

### 3.2 Hallazgo y mitigación en el modelo AML

**v1 (sin mitigar).** La regla `INCOHERENTE_PERFIL` (aportes de 30 días > 5 × el ahorro declarado) causaba **todos** los falsos positivos. Además revisaba de más a quien declara ahorrar poco:

| Rango de ahorro declarado | FPR v1 | FPR v2 (mitigado) |
|---|---:|---:|
| 1 ($5-$20) | **6,4%** | **0,8%** |
| 2 ($20-$50) | 3,5% | 3,5% |
| 3 ($50-$100) | 2,1% | 2,1% |
| 4 (> $100) | 1,1% | 1,1% |
| No declarado | 4,8% | 4,8% |
| **Global** | **4,0%** | **2,4%** |

- **Causa:** para alguien con un tope de $20, un aguinaldo de $120 ya es "6 veces su ahorro", aunque el monto no tenga relevancia para LC/FT.
- **Mitigación (v2):** la regla exige además un **piso de $150** en 30 días (`MIN_APORTES_INCOHERENTE_USD`).
- **Efecto:** el FPR global bajó de 4,0% a 2,4% sin perder recall (0,973 en ambas versiones).

**Riesgos que siguen abiertos:**
- El grupo 51+ tiene un FPR de 5,3%, pero son pocos usuarios: hay que vigilarlo.
- "No declarado" tiene 4,8%, porque sin dato se usa un tope prudente de $100.
- **El piso de $150 se eligió después de mirar el periodo de prueba.** Por lo tanto debe **validarse con datos nuevos** antes de producción. Lo declaramos para que no se lea como un resultado independiente.

### 3.3 Variables prohibidas
Ningún modelo usa **nombre, cédula, sexo, ubicación, nacionalidad ni el PAN**. La edad solo entra en el modelo de perfil (lo exige la idoneidad) y en AML solo se usa para **auditar** el sesgo.

---

## 4. Supervisión humana: la IA sugiere, una persona decide

| Decisión | ¿La IA decide sola? | Quién decide | Cómo se impide que decida sola |
|---|---|---|---|
| Perfil del usuario | No | Usuario (confirma) / asesor si la probabilidad es < 60% o el usuario no está de acuerdo | Revisión humana automática bajo 60%; botón *"No estoy de acuerdo"*; mientras se revisa, se asigna el perfil **más conservador** |
| Fideicomiso por encima del perfil | No | Usuario, con confirmación expresa | `CONFIRMACION_RIESGO_REQUERIDA` |
| Recordatorio de ahorro | No | Usuario (lo puede ignorar o retirar el consentimiento) | `accion_permitida = SOLO_SUGERIR_RECORDATORIO` |
| Lote de órdenes | No | Banco fiduciario aprueba la propuesta | InvierteYa propone, el banco ejecuta |
| **KYC** | No | **Banco fiduciario**; si está en revisión, su **oficial de cumplimiento** con motivo | Estados `REVISION_MANUAL` y `RECHAZADO` + `DECISION_KYC` en la bitácora |
| **Alerta AML** | No: **nunca bloquea, revierte ni reporta** | **Oficial de cumplimiento** (descartar o escalar, con motivo) | `accion_permitida = SOLO_ALERTAR` + `DECISION_ALERTA_AML` en la bitácora |
| **Reporte de actividad sospechosa** | No | **Banco fiduciario** (sujeto obligado) lo remite a la UNIF | InvierteYa solo genera el **borrador** |
| Coincidencia nueva en listas | No congela fondos en automático | Oficial de cumplimiento del banco | Pasa a `REVISION_MANUAL` + alerta `ALTO` |

**Trazabilidad:** toda decisión humana queda en la bitácora inmutable encadenada con SHA-256 (`GET /v1/operaciones/auditoria`). Registra quién, cuándo, qué decidió y desde qué IP.

---

## 5. Monitoreo de los modelos *(Track 4)*

Contrato S4 §8.2. `ia/monitoreo_modelos.py` lo ejecuta a diario el control C5 de `seguridad-programada.yml` y lo expone en `GET /v1/operaciones/monitoreo-modelos`.

| Señal | Cómo se mide | Umbral | Acción |
|---|---|---|---|
| Drift de datos | PSI por variable (entrada actual vs entrenamiento) | PSI > 0,2 | `ALERTA_DRIFT`: se abre un *issue* y el dueño del modelo lo revisa |
| Caída de desempeño | AUC, recall o F1 actual vs línea base | Caída > 0,05 | Revisión del modelo |
| AML: carga operativa | Alertas por 1.000 operaciones y % descartadas por el oficial | > 2 veces la línea base | Recalibrar umbrales (con aprobación de cumplimiento) |
| AML: retroalimentación | Alertas escaladas vs descartadas | Tendencia mensual | Insumo para ajustar reglas |

### 5.1 Cómo se mide (ventanas)

| Modelo | Referencia | Ventana actual | Variables con PSI | Métrica vs línea base |
|---|---|---|---|---|
| Perfil | 70% más antiguo de `dataset_sintetico.csv` | 30% más reciente (1.500 cuestionarios) | edad, ingreso, % invertible, horizonte, ahorro, dependientes, conocimiento | F1 macro (base 0,9076, validación cruzada) |
| Abandono | Mes anterior (ventana móvil) | Último mes con etiqueta (mes 10, 5.000 usuarios) | aportes 90d, días sin aportar, % rechazos, sesiones, lecciones, monto promedio | AUC (base 0,8655, mes 7) |
| Flujos | 305 días de entrenamiento | Últimos 60 días | Variación diaria de aportes y rescates | MAPE (base 6,23%) |
| AML | Días 0–79 (operaciones normales) | Días 80–120 | Monto, edad, rango de ahorro, hora, es rescate | Recall (base 0,973) |

Decisiones de diseño, con su razón:
- **Abandono usa el mes anterior como referencia** y excluye `meses_activo`: las variables acumuladas (antigüedad, lecciones vistas) crecen con el tiempo por construcción y contra todo el histórico daban "drift" falso (PSI 7,1 en `meses_activo`). Esto se detectó en la primera ejecución y se corrigió antes de integrar.
- **Flujos usa la variación diaria**, no el monto: la serie tiene tendencia y estacionalidad (quincenas), y el monto siempre "derivaría" sin que el modelo empeore.
- **Si un modelo no carga**, su estado es `ERROR` o `SIN_MODELO` y los demás se siguen monitoreando. La API opera con reglas de respaldo.

### 5.2 Resultados (ejecución del 13-dic-2026)

| Modelo | PSI máximo (variable) | Métrica actual | Línea base | Estado |
|---|---|---|---|---|
| Perfil | 0,009 (edad) | F1 macro 0,897 | 0,908 | OK |
| Abandono | 0,021 (lecciones vistas) | AUC 0,886 | 0,866 | OK |
| Flujos | 0,133 (variación de rescates) | MAPE 6,23% | 6,23% | OK (cambio moderado, en observación) |
| AML | 0,003 (edad) | Recall 0,973 | 0,973 | OK |

**Prueba de que el control detecta:** `GET /v1/operaciones/monitoreo-modelos?simular_drift=<modelo>` desplaza una variable de ese modelo. Cada uno pasa a `ALERTA_DRIFT` y los demás quedan en OK (prueba MO-03). La caída de desempeño se prueba en MO-04.

**Limitación honesta:** en flujos y AML la métrica "actual" es la del período de prueba temporal guardado en `metricas_*.json`, porque no hay producción real con etiquetas nuevas. En producción, las etiquetas llegan con retraso (abandono a 60 días; AML cuando el oficial decide), así que el PSI es la señal temprana y la métrica, la confirmación.

**Frecuencia:** a diario, dentro del job `seguridad-programada.yml` (control C5). Si hay alerta, el job falla y abre un *issue*. **Nunca se reentrena en automático.**

---

## 6. Ciclo de vida

1. **Desarrollo:** datos sintéticos o seudonimizados (capa Plata), semilla fija, split temporal y métricas contra metas escritas **antes** de entrenar.
2. **Validación independiente:** otra persona del equipo corre `pytest` y revisa las métricas, el sesgo y la Model Card. Todo el código pasa SAST/SCA en el pipeline.
3. **Aprobación:** el dueño del modelo propone y aprueba quien indica §1 (cumplimiento o banco para los modelos de riesgo alto).
4. **Despliegue:** artefacto versionado. **La versión de scikit-learn queda fijada** en `requirements.txt` (`<1.10`), porque un modelo guardado con una versión no siempre carga en otra. El CI lo detectó: con scikit-learn 1.10 el Isolation Forest no cargaba. Si el modelo no carga, la API sigue funcionando **solo con reglas** (`motor` lo indica en cada respuesta) y deja una advertencia en el log. Para subir de versión hay que reentrenar y volver a medir (pasos 1 a 3).
5. **Monitoreo:** §5.
6. **Reentrenamiento:** **nunca automático**. Se dispara por drift, caída de desempeño o un cambio de regla, y repite los pasos 1 a 3.
7. **Retiro:** si un modelo no se puede explicar o muestra un sesgo no mitigable, vuelve a **reglas** y se documenta.

---

## 7. Límites no negociables

- La IA **no** promete rendimientos ni recomienda valores individuales (sería asesoría regulada).
- La IA **no** mueve dinero, no cambia el perfil, no bloquea operaciones y no reporta a autoridades por sí sola.
- Al usuario **nunca** se le informa de una alerta AML.
- Los datos de entrenamiento **nunca** incluyen PII directa. En producción se entrena solo sobre la capa Plata.
- No se ingresan datos reales en herramientas de IA públicas (regla de la cátedra).
