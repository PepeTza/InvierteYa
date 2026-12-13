# RegTech con IA · KYC verificable y monitoreo AML

**InvierteYa · Equipo D · Sesión 4 · Track 1 (Jesús Sayago)**  
**Código:** `app/core/kyc.py`, `app/core/aml.py`, `ia/generar_dataset_aml.py`, `ia/entrenar_aml.py`, `ia/predictor_aml.py`  
**Pruebas:** `tests/test_regtech_s4.py` (RT-01 a RT-24) · **Contrato:** `docs/equipo/CONTRATO_API_S4.md` §4, §6 y §7

> **Alcance:** todo es **SIMULADO** y con datos **100% sintéticos**: el proveedor KYC, el registro SAIME, las listas ONU, OFAC y PEP, y las transacciones. Ninguna persona, cédula ni tarjeta real se usó en el código ni en herramientas de IA. Las referencias a la Res. SUDEBAN 010.25 se verificaron contra su texto oficial el 13-dic-2026 (ver `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md` §2.4).

---

## 1. Respuesta a la retroalimentación S3-2: *"¿Contra quién confirmamos el KYC?"*

En la S3, `aprobar_kyc` **aprobaba siempre**. En la S4 la identidad se verifica contra cinco fuentes, y la decisión la toma quien tiene la obligación legal.

| # | Fuente (simulada en el MVP) | Qué confirma | Resultado |
|---|---|---|---|
| 1 | **SAIME**, registro de identidad | Que la cédula existe, coincide con la fecha de nacimiento y está vigente. **La edad sale de aquí** y ya no se pregunta. | `COINCIDE` · `NO_COINCIDE` · `NO_EXISTE` |
| 2 | **Prueba de vida y biometría** del proveedor KYC | Que la selfie es de una persona viva y coincide con el documento | Puntaje 0-1: ≥ 0,85 aprueba, 0,60-0,85 revisión, < 0,60 rechaza |
| 3 | **Lista consolidada del Consejo de Seguridad de la ONU** | Sanciones (Res. 010.25, art. 34 num. 4.9) | `SIN_COINCIDENCIA` · `COINCIDENCIA` |
| 4 | **OFAC SDN** | Sanciones (referencia para el banco corresponsal en USD) | `SIN_COINCIDENCIA` · `COINCIDENCIA` |
| 5 | **Lista PEP** | Persona expuesta políticamente: debida diligencia reforzada | `NO_PEP` · `PEP` |

### 1.1 ¿Quién decide?

- El **proveedor KYC aliado** verifica y **recomienda**.
- El **banco fiduciario decide**, porque es el **sujeto obligado** ante SUDEBAN en materia de LC/FT/FPADM.
- InvierteYa no custodia fondos en la fase 1. Aplica *"conozca al cliente de su cliente"* (KYCC) y le comparte el expediente al banco (Res. SUDEBAN 010.25, art. 61).

| Condición | Estado | Quién decide | Puede invertir |
|---|---|---|---|
| ONU u OFAC con coincidencia, SAIME `NO_EXISTE`/`NO_COINCIDE`, biometría < 0,60 o menor de 18 años | `RECHAZADO` | Banco fiduciario (regla dura, auditada) | No (`KYC_RECHAZADO`) |
| PEP o biometría entre 0,60 y 0,85 | `REVISION_MANUAL` | **Oficial de cumplimiento del banco**, con motivo obligatorio | Todavía no (`KYC_EN_REVISION`) |
| Todo limpio | `APROBADO` | Banco fiduciario | Sí |

Nivel de riesgo LC/FT: `BAJO`, `MEDIO` (PEP o biometría límite) o `ALTO` (coincidencia en listas).

### 1.2 Secuencia

```mermaid
sequenceDiagram
    actor U as Usuario
    participant IY as InvierteYa
    participant K as Proveedor KYC (simulado)
    participant S as SAIME (simulado)
    participant L as Listas ONU · OFAC · PEP
    participant B as Banco fiduciario (sujeto obligado)
    U->>IY: cédula + fecha de nacimiento + selfie
    IY->>K: verificar identidad
    K->>S: ¿existe y coincide?
    K->>K: prueba de vida y biometría
    K->>L: cribado
    K-->>IY: resultado + recomendación (verificado_contra[])
    IY->>IY: cifra cédula y fecha (AES-256-GCM)
    IY->>B: expediente KYCC
    alt limpio
        B-->>IY: APROBADO
    else PEP o biometría dudosa
        B-->>IY: REVISION_MANUAL → decide el oficial de cumplimiento
    else listas, SAIME o biometría fallida
        B-->>IY: RECHAZADO
    end
    IY-->>U: estado + "verificado contra" (sin detalles de listas a terceros)
```

### 1.3 Re-cribado periódico

- **`POST /v1/operaciones/rescreening`** vuelve a cribar a todos los usuarios aprobados contra la versión vigente de las listas. Lo ejecuta a diario el control C3 de `seguridad-programada.yml`.
- Una **coincidencia nueva no congela fondos en automático**: pasa el KYC a `REVISION_MANUAL` y abre una alerta AML de nivel `ALTO` (tipología `LISTA`) para el oficial.
- Cada usuario tiene su `proximo_cribado`, a 30 días.

---

## 2. Monitoreo AML con IA

### 2.1 Cómo funciona

Después de cada **aporte asignado**, de cada **rescate** (punto de entrada `monitorear_operacion`, que también usa el Track 2) y de cada **re-cribado**:

```
operación ─► variables (historial del usuario, sin PII) ─┬─► reglas de tipologías ─► score_reglas
                                                         └─► Isolation Forest ──────► score_modelo
score_final = max(score_reglas, score_modelo)  →  < 0,5 sin alerta · 0,5-0,8 MEDIO · ≥ 0,8 ALTO
```

- **Nunca bloquea, revierte ni reporta en automático** (`accion_permitida = "SOLO_ALERTAR"`). Crea o actualiza **una sola alerta abierta por usuario** en la cola del oficial.
- **Prohibición de revelación:** la respuesta del aporte no dice nada de AML (prueba RT-08).
- Las alertas y reportes identifican al usuario con su **seudónimo HMAC** (capa Plata). El token del medio de pago **no se guarda**: solo su huella SHA-256, para contar medios distintos.
- La alerta adjunta las operaciones de la ventana de cada tipología: 24 h, 72 h o 30 días.

### 2.2 Tipologías por reglas (explicables)

| Código | Tipología | Regla (configurable en `app/core/aml.py`) | Peso |
|---|---|---|---:|
| `LISTA` | Coincidencia nueva en listas (re-cribado) | Siempre | 0,95 |
| `FRACCIONAMIENTO` | Aportes justo por debajo del umbral | ≥ 4 aportes en 24 h, cada uno entre 90% y 99,9% del umbral interno de $100 | 0,90 |
| `PASS_THROUGH` | Aporte y rescate rápido | Rescate ≥ 80% de lo aportado en las últimas 72 h | 0,85 |
| `VELOCIDAD` | Frecuencia anómala | ≥ 8 operaciones en 24 h | 0,70 |
| `INCOHERENTE_PERFIL` | Monto incoherente con el ahorro declarado | Aportes de 30 días > 5 × el tope del rango de ahorro **y** ≥ $150 | 0,65 |
| `MULTIPLES_MEDIOS` | Varios medios de pago | ≥ 3 medios distintos en 30 días | 0,60 |
| `PEP` | Primera operación de un PEP aprobado | Solo la primera operación | 0,55 |

`score_reglas` = peso mayor + 0,05 por cada tipología adicional (máximo 0,99).

> El umbral interno de $100 por operación es un **parámetro de diseño del MVP**, no un umbral regulatorio. El umbral real lo fija el manual de cumplimiento del banco fiduciario.

### 2.3 Modelo de anomalía (Isolation Forest)

- **Por qué Isolation Forest:** en AML casi no hay casos confirmados para entrenar un clasificador supervisado. Un modelo **no supervisado** aprende cómo se ve la actividad normal y señala lo raro, incluso patrones que no están en las reglas.
- **Variables (11, sin PII):**
  - monto y log del monto;
  - operaciones y monto en 24 h;
  - operaciones en 7 días;
  - aportes de 30 días / ahorro declarado;
  - medios de pago en 30 días;
  - horas desde la operación anterior;
  - si es rescate y rescate / aportes de 72 h;
  - cercanía al umbral y aportes cercanos al umbral en 24 h.
- **Calibración:** el puntaje crudo se lleva a 0-1. El percentil 99,5 del entrenamiento equivale a 0,5 (umbral de alerta).
- **Latencia medida:** ≈ 24 ms por operación (300 árboles) en la laptop de desarrollo.

### 2.4 Datos y método de evaluación

- **Dataset:** `data/dataset_aml.csv` contiene 31.178 operaciones de 3.993 usuarios sintéticos en 120 días (semilla 42).
  - Incluye comportamiento normal con casos legítimos atípicos: aportes dobles, aguinaldos y rescates.
  - Tiene **190 episodios** inyectados de 5 tipologías. Algunas variantes son "débiles" y quedan por debajo de las reglas a propósito.
- **Split temporal:** entrena con los días 1-80 (20.878 operaciones) y mide con los días 81-120 (10.300 operaciones, **37 episodios** y **3.436 usuarios normales**).
- **Métricas por caso**, que es como trabaja el oficial de cumplimiento:
  - **recall** = episodios con alguna operación alertada;
  - **tasa de falsos positivos (FPR)** = usuarios normales con alguna alerta en 40 días.

### 2.5 Resultados (`docs/ia/metricas_aml.json`)

| Motor | Recall | FPR | Precisión | AUC | Operaciones marcadas / 1.000 |
|---|---:|---:|---:|---:|---:|
| Solo reglas | 0,973 | 2,3% | 0,448 | 0,980 | 32,1 |
| Solo modelo (Isolation Forest) | 0,243 | **0,06%** | **0,846** | 0,945 | 1,8 |
| **Combinado (lo que usa la API)** | **0,973** | **2,4%** | 0,445 | **0,985** | 32,4 |
| Meta | ≥ 0,80 ✓ | ≤ 5% ✓ | — | — | — |

![Detección por tipología](../ia/aml_deteccion_por_tipologia.png)

| Tipología | Reglas | Modelo | Combinado |
|---|---:|---:|---:|
| Fraccionamiento | 1,00 | 0,67 | 1,00 |
| Pass-through | 1,00 | 0,57 | 1,00 |
| Velocidad | 1,00 | 0,25 | 1,00 |
| Múltiples medios | 1,00 | 0,20 | 1,00 |
| Incoherente con el perfil | 0,92 | 0,00 | 0,92 |

### 2.6 Lectura honesta de los resultados

1. **Las reglas detectan casi todo porque las tipologías y las reglas las diseñó el mismo equipo.** Ese recall es en parte circular. Es la cota alta en datos sintéticos, no la esperada en producción.
2. **El modelo solo detecta poco (recall 0,24), pero casi no se equivoca** (precisión 0,85 y FPR 0,06%). Además mejora el **ordenamiento** de la cola: el AUC combinado (0,985) es mayor que el de las reglas (0,980). Su papel es ser la **segunda línea** para patrones que ninguna regla describe.
3. **La muestra de prueba es pequeña:** 37 episodios. Un episodio cambia el recall en ~2,7 puntos.
4. **Precisión de 0,45:** de cada 100 usuarios alertados, ~55 son legítimos. Es aceptable porque **solo generan una revisión humana**, nunca un bloqueo. Con una tasa base de ~1%, cualquier detector con FPR > 0 tiene precisión moderada.
5. El sesgo detectado y su mitigación están en `docs/ia/GOBERNANZA_IA.md` §3.

---

## 3. Decisión humana, reporte y auditoría

| Paso | Endpoint | Quién | Queda en la bitácora SHA-256 |
|---|---|---|---|
| Ver la cola (de mayor a menor riesgo) | `GET /v1/cumplimiento/alertas?estado=PENDIENTE` | Oficial de cumplimiento | — |
| Decidir con motivo (≥ 10 caracteres) | `PATCH /v1/cumplimiento/alertas/{id}` → `DESCARTAR` o `ESCALAR` | Oficial | `DECISION_ALERTA_AML:<decisión>` |
| Borrador del reporte de actividad sospechosa | `GET /v1/cumplimiento/reportes/{id}` | El **banco fiduciario** lo evalúa y lo remite a la **UNIF** por escrito y por vía electrónica (Res. 010.25, art. 13 y 108); al usuario no se le informa (art. 111) | Hash SHA-256 del reporte |
| Decidir un KYC en revisión | `POST /v1/cumplimiento/kyc/{id}/decision` | Oficial del banco | `DECISION_KYC:<decisión>` |
| Re-cribado | `POST /v1/operaciones/rescreening` | Job programado | `RESCREENING_LISTAS` |
| Métricas | `GET /v1/cumplimiento/metricas` | Cumplimiento / gobernanza | — |

- Una alerta ya resuelta no se puede volver a decidir (`ALERTA_YA_RESUELTA`).
- El reporte lleva el aviso *"Confidencial: no se informa al usuario"*.

**Demo en vivo:** `POST /v1/demo/actividad-sospechosa?usuario_id=…&tipologia=FRACCIONAMIENTO` genera operaciones **sintéticas** solo en el libro AML. No mueven dinero ni pasan por la pasarela.

---

## 4. Habeas data e información del usuario (retroalimentación S3-3, parte backend)

| Derecho o control (Constitución art. 28) | Endpoint o mecanismo | Prueba |
|---|---|---|
| Acceso, con **quién consultó** | `GET /v1/usuarios/{id}/datos-personales` (`accesos[]` + bitácora `CONSULTA_DATOS_PERSONALES`) | RT-19, RT-24 |
| **Rectificación** (nombre y email; se vuelven a cifrar; el historial no guarda el valor anterior) | `PATCH /v1/usuarios/{id}/datos-personales` | RT-18, RT-24 |
| **Exportación** portable (JSON descargable) | `GET /v1/usuarios/{id}/datos-personales/exportar` | RT-20, RT-24 |
| Supresión (la identificación KYC se conserva cifrada por LC/FT) | `DELETE /v1/usuarios/{id}/datos-personales` | RT-22 |
| **Retención** por categoría, con plazo y base legal | Campo `retencion[]` (10 años, Res. 010.25 art. 65) | RT-19 |
| **Política de privacidad versionada** | `GET /v1/privacidad/politica` (público) + `version_politica` en el consentimiento | RT-21, RT-24 |
| **Minimización**: email y cédula enmascarados fuera de la vista del titular; seudónimo en AML | `datos_personales(quien="operador")`, alertas | RT-09, RT-19 |
| Cifrado en reposo de la cédula y la fecha de nacimiento | AES-256-GCM (`CifradorCampos`) | RT-04 |

**Autenticación (integrada en la S4):** cada usuario tiene su propio token y solo accede a sus recursos; el operador usa un token aparte y ve los datos enmascarados, con el acceso registrado como `ACCESO_OPERADOR_DATOS` (`app/core/autenticacion.py`; pruebas AU-01 a AU-06). El `demo-token` solo funciona como operador en modo demo.

---

## 5. Cómo reproducir

```bash
python ia/generar_dataset_aml.py      # data/dataset_aml.csv
python ia/entrenar_aml.py             # ia/modelo_aml.joblib + docs/ia/metricas_aml.json + gráfico
python -m pytest -v tests/test_regtech_s4.py
```
