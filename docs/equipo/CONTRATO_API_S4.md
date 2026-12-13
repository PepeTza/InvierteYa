# Contrato de API e Interfaces Internas · Sesión 4 (Congelado)

**InvierteYa · Equipo D** · Versión `0.4.0-s4` · Fecha: 13-dic-2026

Este contrato sincroniza los 4 tracks de `docs/equipo/PLAN_TRABAJO_S4.md`:

| Track | Responsable | Área |
|---|---|---|
| 1 | Jesús | RegTech/KYC |
| 2 | Ronald | Producto y seguridad continua |
| 3 | David | Front y cumplimiento |
| 4 | Daniel | Operación y viabilidad |

**Compatibilidad:** los endpoints de S2 y S3 siguen funcionando. Las pruebas CP-01 a CP-56 deben seguir en verde; los únicos cambios permitidos en ellas son los de autenticación (§2.4).

Todo sigue **SIMULADO** (pasarela, banco fiduciario, SAIME, listas, KMS) y con datos **100% sintéticos**.

---

## 1. Resumen de endpoints nuevos o modificados

| Método y ruta | Rol | Track | Sección |
|---|---|---|---|
| `POST /v1/usuarios` *(modificado: devuelve `token_acceso`)* | público (alta) | 2 | §2 |
| `POST /v1/usuarios/{id}/kyc` *(modificado: KYC verificable)* | usuario | 1 | §4 |
| `POST /v1/cumplimiento/kyc/{usuario_id}/decision` | operador | 1 | §4.4 |
| `POST /v1/operaciones/rescreening` | operador | 1 | §4.5 |
| `POST /v1/rescates` · `GET /v1/usuarios/{id}/rescates` | usuario | 2 | §5 |
| `GET /v1/cumplimiento/alertas` · `PATCH /v1/cumplimiento/alertas/{id}` | operador | 1 | §6 |
| `GET /v1/cumplimiento/reportes/{id}` · `GET /v1/cumplimiento/metricas` | operador | 1 | §6 |
| `POST /v1/demo/actividad-sospechosa` | operador (demo) | 1 | §6.5 |
| `PATCH /v1/usuarios/{id}/datos-personales` · `GET .../datos-personales/exportar` | usuario | 1 | §7 |
| `GET /v1/privacidad/politica` | público | 1 | §7.4 |
| `GET /salud` · `GET /salud/listo` | público | 4 | §8 |
| `GET /v1/operaciones/monitoreo-modelos` | operador | 4 | §8.2 |

---

## 2. Autenticación por usuario y por rol (Track 2 · `app/core/autenticacion.py`)

Responde a la retroalimentación S3-3 y corrige el BOLA (OWASP API1:2023): hoy cualquier `demo-token` lee los datos de cualquier usuario.

### 2.1 Tokens (simulados; en producción OAuth2/JWT en el API Gateway)

| Token | Cómo se obtiene | Puede acceder a |
|---|---|---|
| **Usuario** `utk_<aleatorio>` | Respuesta de `POST /v1/usuarios` (campo `token_acceso`, se muestra **una sola vez**). Se guarda solo su hash SHA-256. | `/v1/usuarios/{su_propio_id}/*`, `POST /v1/aportes` y `POST /v1/rescates` (con `usuario_id` igual al suyo), `GET /v1/fideicomisos`, `GET /v1/lecciones` y `GET /v1/aportes/{id}` (solo si el aporte es suyo) |
| **Operador** (`INVIERTEYA_TOKEN_OPERADOR`, por defecto `operador-demo`) | Variable de entorno | `/v1/operaciones/*`, `/v1/cumplimiento/*`, `/v1/fiduciario/*`, `/v1/demo/*` y lectura de recursos de usuarios. **Cada acceso a datos de un usuario queda en la bitácora** con la operación `ACCESO_OPERADOR_DATOS` |
| `demo-token` (heredado S2/S3) | Variable `INVIERTEYA_TOKEN_DEMO` | Se comporta como **operador** y solo está activo si `INVIERTEYA_MODO_DEMO=1` (valor por defecto en local y en las pruebas). En el pipeline DAST se prueba con el modo demo apagado |

### 2.2 Respuesta de `POST /v1/usuarios` (agrega 2 campos)
```json
{
  "usuario_id": "usr_a1b2c3d4",
  "nombre": "María Pérez (dato sintético)",
  "kyc_aprobado": false,
  "adhesion_firmada": false,
  "perfil": null,
  "token_acceso": "utk_3f9c…",
  "aviso_token": "Guárdalo: no se vuelve a mostrar."
}
```

### 2.3 Errores
- `401 TOKEN_INVALIDO`: falta el token, es desconocido o fue revocado.
- `403 ACCESO_DENEGADO`: token de usuario sobre el recurso de otro usuario, o sobre una ruta de operador.

### 2.4 Pruebas existentes
Las pruebas HTTP de S3 (`test_catalogo_s3.py::test_cp56…`, `test_auditoria_s3.py`) siguen usando `demo-token` con el modo demo activo. Las pruebas S4 cubren usuario contra usuario (403) y usuario contra operador (403).

---

## 3. Códigos de error nuevos (formato S3: `{"codigo", "mensaje"}`)

| Código | HTTP | Cuándo |
|---|---:|---|
| `TOKEN_INVALIDO` | 401 | §2.3 |
| `ACCESO_DENEGADO` | 403 | §2.3 |
| `KYC_EN_REVISION` | 422 | Aporte o rescate mientras el KYC está en `REVISION_MANUAL` |
| `KYC_RECHAZADO` | 422 | Aporte, rescate o adhesión con el KYC rechazado |
| `IDENTIDAD_NO_VERIFICADA` | 422 | Datos de KYC con formato inválido (p. ej. una cédula que no cumple `^[VE]-\d{6,9}$`) |
| `UNIDADES_INSUFICIENTES` | 422 | El rescate pide más unidades de las disponibles en ese fideicomiso |
| `RESCATE_INVALIDO` | 422 | Se envía `unidades` y `monto` a la vez, ninguno de los dos, o un valor ≤ 0 |
| `ALERTA_NO_EXISTE` | 404 | `PATCH` o `GET` de una alerta inexistente |
| `ALERTA_YA_RESUELTA` | 422 | Se decide sobre una alerta ya descartada o escalada |
| `REPORTE_NO_EXISTE` | 404 | `GET /v1/cumplimiento/reportes/{id}` inexistente |
| `KYC_NO_EN_REVISION` | 422 | Se decide (§4.4) un KYC que no está en `REVISION_MANUAL` |
| `MOTIVO_REQUERIDO` | 422 | Decisión de KYC o de alerta con un motivo de menos de 10 caracteres |
| `SIN_CAMBIOS` | 422 | `PATCH /datos-personales` sin ningún campo |
| `POLITICA_DESACTUALIZADA` | 422 | `version_politica` distinta de la vigente |
| `TIPOLOGIA_INVALIDA` | 422 | Tipología desconocida en `/v1/demo/actividad-sospechosa` |

---

## 4. KYC verificable (Track 1 · `app/core/kyc.py`)

Responde a la retroalimentación S3-2: *"¿Contra quién confirmamos el KYC?"*

### 4.1 Contra quién se verifica

| Fuente (simulada en el MVP) | Qué confirma | Resultado posible |
|---|---|---|
| **SAIME**, registro de identidad (sintético) | Que la cédula existe, coincide con nombre y fecha de nacimiento y está vigente. **La edad sale de aquí.** | `COINCIDE` · `NO_COINCIDE` · `NO_EXISTE` |
| **Proveedor biométrico**, prueba de vida y coincidencia de selfie | Que quien se registra es una persona viva y coincide con la foto del documento | `puntaje` 0-1; `≥ 0,85` aprueba, `0,60-0,85` va a revisión, `< 0,60` rechaza |
| **Lista consolidada del Consejo de Seguridad de la ONU** | Sanciones (cribado obligatorio) | `SIN_COINCIDENCIA` · `COINCIDENCIA` |
| **OFAC SDN** | Sanciones (referencia para el banco corresponsal) | `SIN_COINCIDENCIA` · `COINCIDENCIA` |
| **Lista PEP** (personas expuestas políticamente) | Debida diligencia reforzada | `NO_PEP` · `PEP` |

**Decisión:** el proveedor KYC recomienda y el **banco fiduciario (sujeto obligado) decide**. InvierteYa aplica *"conozca al cliente de su cliente"* (Res. SUDEBAN 010.25; **verificar el artículo antes de citarlo**).

| Condición | Estado | Quién decide |
|---|---|---|
| ONU u OFAC con coincidencia, SAIME `NO_EXISTE`/`NO_COINCIDE` o biometría < 0,60 | `RECHAZADO` | Banco fiduciario (automático por regla dura y auditado) |
| PEP o biometría entre 0,60 y 0,85 | `REVISION_MANUAL` | Oficial de cumplimiento del banco (§4.4) |
| Todo limpio | `APROBADO` | Banco fiduciario |

Nivel de riesgo LC/FT: `BAJO`, `MEDIO` (PEP o biometría límite) o `ALTO` (coincidencia en listas).

### 4.2 Solicitud
`POST /v1/usuarios/{usuario_id}/kyc`
```json
{
  "cedula": "V-12345678",
  "fecha_nacimiento": "2002-03-15",
  "selfie_token": "sel_demo_ok"
}
```
- **Identidades sintéticas para pruebas y demo.** Cualquier otra cédula válida coincide en SAIME con biometría de 0,95:

  | Cédula | Resultado esperado |
  |---|---|
  | `V-00000001` | Coincidencia ONU → `RECHAZADO` |
  | `V-00000002` | PEP → `REVISION_MANUAL` |
  | `V-99999999` | SAIME `NO_EXISTE` → `RECHAZADO` |

  Con `selfie_token: "sel_demo_dudosa"` la biometría da 0,72 → `REVISION_MANUAL`; con `"sel_demo_falla"` da 0,40 → `RECHAZADO`. Una fecha de nacimiento que da menos de 18 años → `RECHAZADO`.
- **Compatibilidad S3:** con un cuerpo `{"edad": 24}` o vacío se usa una identidad de demo limpia con esa edad (resultado `APROBADO`).
- La cédula y la fecha de nacimiento se guardan **cifradas** (AES-256-GCM, `CifradorCampos`).

### 4.3 Respuesta
```json
{
  "usuario_id": "usr_a1b2c3d4",
  "kyc": "APROBADO",
  "kyc_aprobado": true,
  "edad_kyc": 24,
  "nivel_riesgo_lcft": "BAJO",
  "verificado_contra": [
    {"fuente": "SAIME (registro de identidad · simulado)", "resultado": "COINCIDE"},
    {"fuente": "Prueba de vida y biometría (proveedor KYC · simulado)", "resultado": "APROBADA", "puntaje": 0.95},
    {"fuente": "Lista consolidada del Consejo de Seguridad de la ONU (simulada)", "resultado": "SIN_COINCIDENCIA"},
    {"fuente": "OFAC SDN (simulada)", "resultado": "SIN_COINCIDENCIA"},
    {"fuente": "Lista PEP (simulada)", "resultado": "NO_PEP"}
  ],
  "recomendado_por": "Proveedor KYC aliado (simulado)",
  "decision_por": "BANCO_FIDUCIARIO",
  "motivos": [],
  "compartido_con_fiduciario": true,
  "proximo_cribado": "2027-01-13"
}
```
`kyc_aprobado` se mantiene por compatibilidad con S3 y el front.

### 4.4 Decisión humana de un KYC en revisión
`POST /v1/cumplimiento/kyc/{usuario_id}/decision` (operador)
```json
{"decision": "APROBAR", "motivo": "PEP de bajo nivel; debida diligencia reforzada completada"}
```
- `decision` admite `APROBAR` o `RECHAZAR`.
- `motivo` es obligatorio, con al menos 10 caracteres.
- Responde la misma estructura de §4.3 con `decision_por: "OFICIAL_CUMPLIMIENTO_BANCO"`.
- Queda en la bitácora con la operación `DECISION_KYC`.

### 4.5 Re-cribado periódico
`POST /v1/operaciones/rescreening` (operador; también lo ejecuta el job programado)
```json
{"usuarios_revisados": 120, "nuevas_coincidencias": 1, "pasaron_a_revision": ["usr_…"], "fecha": "2026-12-15"}
```
Una nueva coincidencia **no congela fondos en automático**: abre una alerta de cumplimiento (§6) y pasa el KYC a `REVISION_MANUAL`.

---

## 5. Rescate de unidades (Track 2 · `app/core/rescate.py`)

El rescate es el retiro del usuario. **Es distinto del reverso**: el reverso deshace un cobro fallido, mientras que el rescate vende unidades ya asignadas.

### 5.1 Solicitud
`POST /v1/rescates` (Header obligatorio: `Idempotency-Key`)
```json
{
  "usuario_id": "usr_a1b2c3d4",
  "fideicomiso_id": "rf_usd",
  "unidades": "10.0000",
  "monto": null,
  "destino": {"tipo": "PAGO_MOVIL", "token_destino": "tok_…"}
}
```
- Se envía `unidades` **o** `monto` (USD); nunca ambos. Si llega `monto`, las unidades se calculan con `ROUND_UP` a 4 decimales, sin pasar de las disponibles.
- `destino.tipo` admite `PAGO_MOVIL` o `TRANSFERENCIA`. El destino debe pertenecer al titular: la cuenta o el teléfono se tokenizan en la pasarela y **no** se guardan en claro.
- Validaciones:
  - KYC `APROBADO` (si no, `KYC_EN_REVISION` o `KYC_RECHAZADO`);
  - unidades suficientes en ese fideicomiso (`UNIDADES_INSUFICIENTES`);
  - formato válido (`RESCATE_INVALIDO`).

### 5.2 Respuesta `RescateOut`
```json
{
  "id": "rsc_9f8e7d6c5b",
  "usuario_id": "usr_a1b2c3d4",
  "fideicomiso_id": "rf_usd",
  "estado": "SOLICITADO",
  "unidades": "10.0000",
  "valor_unidad": "1.25",
  "monto_bruto": "12.50",
  "comision_rescate_usd": "0.00",
  "monto_neto": "12.50",
  "fecha_solicitud": "2026-12-15",
  "fecha_liquidacion": "2026-12-17",
  "dias_liquidacion": "T+2",
  "mensaje": "Recibirás $12.50 por Pago Móvil el 17-dic (T+2).",
  "leccion": {"paso": "ANTES_RESCATE", "…": "…"},
  "duplicado": false
}
```
- Estados: `SOLICITADO` → `LIQUIDADO` en el cierre del día de liquidación.
- `fecha_liquidacion` = día hábil T+n según `rescate_dias` del catálogo.
- **El rescate no tiene comisión en el MVP.** Las unidades se descuentan del portafolio desde que se solicita, para no rescatar dos veces.

### 5.3 Efecto en el cierre (`cerrar_dia`)
- Los rescates del día se netean por fideicomiso: `aportes_por_fideicomiso - rescates_por_fideicomiso`. Una propuesta de órdenes negativa es una **orden de venta**.
- **Nivel 2:** el abono al fideicomiso considera los rescates como salida de efectivo.
- **Nivel 3:** unidades netas × valor = custodia + efectivo.
- La respuesta del cierre agrega `rescates_por_fideicomiso` y `rescates_liquidados`.

`GET /v1/usuarios/{id}/rescates` lista los rescates del usuario.

---

## 6. Monitoreo AML con IA (Track 1 · `app/core/aml.py` + `ia/predictor_aml.py`)

### 6.1 Cuándo se evalúa
Después de cada aporte `ASIGNADO`, de cada rescate y de cada re-cribado.

**Nunca bloquea ni revierte una operación en automático.** Si el score supera el umbral, crea una **alerta** para el oficial de cumplimiento.

### 6.2 Tipologías por reglas (explicables)

| Código | Tipología | Regla de ejemplo (umbral configurable) |
|---|---|---|
| `FRACCIONAMIENTO` | Varios aportes justo por debajo de un umbral | ≥ 4 aportes en 24 h, cada uno entre 90% y 99,9% del umbral de reporte interno |
| `VELOCIDAD` | Frecuencia anómala | ≥ 8 operaciones en 24 h |
| `PASS_THROUGH` | Aporte y rescate rápido | Rescate de ≥ 80% de un aporte dentro de 72 h |
| `MULTIPLES_MEDIOS` | Varios medios de pago distintos | ≥ 3 tokens de pago distintos en 30 días |
| `INCOHERENTE_PERFIL` | Monto incoherente con el ahorro declarado | Aportes del mes > 5 × el tope del `ahorro_mensual_rango` |
| `PEP` / `LISTA` | Resultado del KYC o del re-cribado | PEP aprobado o coincidencia nueva en listas |

### 6.3 Modelo de IA
- **Isolation Forest** entrenado sobre transacciones **sintéticas** con tipologías inyectadas (`ia/generar_dataset_aml.py`, semilla 42), con split temporal.
- `score_final = max(score_reglas, score_modelo)`, en escala 0-1.
- Nivel `BAJO` (sin alerta), `MEDIO` o `ALTO`.
- Metas: **recall ≥ 0,80** en tipologías inyectadas y **tasa de falsos positivos ≤ 5%**. También se reportan precisión, AUC, alertas por cada 1.000 transacciones y sesgo por rango de edad y de ahorro (`docs/ia/metricas_aml.json`).

### 6.4 Alertas y reportes

`GET /v1/cumplimiento/alertas?estado=PENDIENTE` (operador)
```json
[{
  "alerta_id": "alr_5c4b3a",
  "usuario_id": "usr_a1b2c3d4",
  "seudonimo": "seu_8d1f…",
  "score": 0.91,
  "nivel": "ALTO",
  "tipologias": [{"codigo": "FRACCIONAMIENTO", "descripcion": "5 aportes en 24 h, cada uno entre 90% y 99,9% del umbral"}],
  "explicacion": ["5 aportes de $95–$99 en 6 horas", "Monto del mes 7 veces mayor que el ahorro declarado"],
  "operaciones": ["apt_…", "apt_…"],
  "estado": "PENDIENTE",
  "creada_en": "2026-12-15T10:42:00-04:00",
  "motor": "reglas + isolation forest (entrenado con datos sintéticos)",
  "accion_permitida": "SOLO_ALERTAR"
}]
```

`PATCH /v1/cumplimiento/alertas/{alerta_id}` (operador)
```json
{"decision": "ESCALAR", "motivo": "Patrón de fraccionamiento sin justificación de ingresos"}
```
- `decision` admite `DESCARTAR` o `ESCALAR`; `motivo` tiene al menos 10 caracteres.
- `ESCALAR` crea un **borrador de reporte de actividad sospechosa** y devuelve `reporte_id`.
- La decisión queda en la bitácora con la operación `DECISION_ALERTA_AML`.

`GET /v1/cumplimiento/reportes/{reporte_id}` (operador)
```json
{
  "reporte_id": "ras_7a6b5c",
  "estado": "BORRADOR_PARA_SUJETO_OBLIGADO",
  "destinatario": "Banco fiduciario (sujeto obligado), que lo evalúa y lo remite a la UNIF",
  "alerta_id": "alr_5c4b3a",
  "seudonimo": "seu_8d1f…",
  "hechos": ["…"],
  "tipologias": ["FRACCIONAMIENTO"],
  "operaciones": [{"id": "apt_…", "fecha": "…", "monto": "98.00", "medio_pago": "TARJETA"}],
  "analista": "operador",
  "decidido_en": "…",
  "hash_reporte": "sha256…",
  "aviso": "Confidencial: no se informa al usuario (prohibición de revelación)."
}
```

`GET /v1/cumplimiento/metricas` (operador) devuelve el contenido de `docs/ia/metricas_aml.json` y los conteos de alertas por estado.

### 6.5 Demo
`POST /v1/demo/actividad-sospechosa?usuario_id=…&tipologia=FRACCIONAMIENTO` (operador, modo demo) genera las operaciones sintéticas que disparan la tipología, para mostrarla en vivo.

---

## 7. Habeas data e información del usuario (Track 1 · Constitución art. 28)

Responde a la retroalimentación S3-3.

### 7.1 Rectificación
`PATCH /v1/usuarios/{usuario_id}/datos-personales` (titular)
```json
{"nombre": "María P. (dato sintético)", "email": "maria.p@example.com"}
```
- Vuelve a cifrar los datos y registra un historial de rectificaciones (fecha y campo; **sin** el valor anterior).
- La cédula y la fecha de nacimiento **no** se rectifican aquí: requieren un nuevo KYC.

### 7.2 Exportación
`GET /v1/usuarios/{usuario_id}/datos-personales/exportar` (titular) devuelve un JSON descargable (`Content-Disposition: attachment`) con todo lo de `GET /datos-personales`, más los aportes y rescates del titular.

### 7.3 `GET /v1/usuarios/{id}/datos-personales` agrega
```json
{
  "politica_privacidad": {"version": "2026.12-S4", "aceptada_en": "…"},
  "retencion": [
    {"categoria": "Identificación y KYC", "plazo": "10 años desde el fin de la relación", "base_legal": "Res. SUDEBAN 010.25, art. 65 (sujeto obligado)", "al_suprimir": "Se conserva cifrado durante el plazo legal"},
    {"categoria": "Respuestas del cuestionario", "plazo": "Mientras la cuenta esté activa", "base_legal": "Idoneidad (perfil)", "al_suprimir": "Se borra"},
    {"categoria": "Actividad en la app", "plazo": "12 meses", "base_legal": "Consentimiento (alertas)", "al_suprimir": "Se borra"},
    {"categoria": "Aportes, rescates y adhesiones", "plazo": "10 años desde cada operación", "base_legal": "Res. SUDEBAN 010.25, art. 65", "al_suprimir": "Se conserva con seudónimo"}
  ],
  "accesos": [{"quien": "titular", "cuando": "…"}, {"quien": "operador", "cuando": "…", "motivo": "ACCESO_OPERADOR_DATOS"}]
}
```

### 7.4 Política de privacidad versionada
- `GET /v1/privacidad/politica` devuelve `{"version", "vigente_desde", "resumen": [...]}`.
- `PUT /v1/usuarios/{id}/consentimiento` acepta `version_politica` (opcional; por defecto la vigente) y la guarda en el historial.

### 7.5 Minimización
- Fuera de `GET /datos-personales` y `/exportar` del titular, el email y la cédula salen **enmascarados**.
- Las alertas AML y los reportes usan el **seudónimo** (capa Plata). El `usuario_id` solo lo ve el operador.

---

## 8. Operación y monitoreo (Track 4)

### 8.1 Salud del servicio (`app/core/salud.py`, sin autenticación)
- `GET /salud` → `200 {"estado": "ok", "version": "0.4.0"}` (*liveness*).
- `GET /salud/listo` (*readiness*):
  - `200` si todo está bien y `503` si falla un componente;
  - cuerpo: `{"listo": true, "componentes": {"modelos": "ok", "catalogo": "ok", "kms": "ok", "bitacora_integra": true}}`.

### 8.2 Monitoreo de modelos (`ia/monitoreo_modelos.py`)
`GET /v1/operaciones/monitoreo-modelos` (operador)
```json
{
  "fecha": "2026-12-15",
  "modelos": [
    {"modelo": "perfil", "psi_max": 0.04, "variable_psi_max": "horizonte_anios", "metrica": "f1_macro", "valor": 0.91, "base": 0.92, "estado": "OK"},
    {"modelo": "abandono", "psi_max": 0.23, "variable_psi_max": "dias_desde_ultimo_aporte", "metrica": "auc_roc", "valor": 0.86, "base": 0.886, "estado": "ALERTA_DRIFT"},
    {"modelo": "flujos", "metrica": "mape_pct", "valor": 6.4, "base": 6.23, "estado": "OK"},
    {"modelo": "aml", "psi_max": 0.08, "metrica": "recall", "valor": 0.84, "base": 0.85, "estado": "OK"}
  ],
  "umbrales": {"psi_alerta": 0.2, "caida_metrica_revision": 0.05}
}
```
- Lo ejecuta a diario el job programado (Track 2).
- Si el estado es `ALERTA_DRIFT`, se abre un *issue* y se revisa el modelo con supervisión humana. **No se reentrena en automático.**

---

## 9. Auditoría

Formato S3: `{timestamp, usuario_id, ip, operacion, origen, destino, hash_previo, hash_actual}`.

**Track 1 (implementado).** Estas operaciones se registran **explícitamente desde `app/main.py`** con `bitacora.registrar(...)`, para incluir el resultado o la decisión en la operación. **Track 2 no debe agregarlas a `_RUTAS_SENSIBLES`**, porque se duplicarían.

| Método y ruta | Operación registrada |
|---|---|
| `POST /v1/usuarios/{id}/kyc` | `VERIFICACION_KYC:<estado>` |
| `POST /v1/cumplimiento/kyc/{id}/decision` | `DECISION_KYC:<decisión>` |
| `GET /v1/usuarios/{id}/datos-personales` | `CONSULTA_DATOS_PERSONALES` |
| `GET /v1/usuarios/{id}/datos-personales/exportar` | `EXPORTACION_DATOS_PERSONALES` |
| `PATCH /v1/usuarios/{id}/datos-personales` | `RECTIFICACION_DATOS` |
| `PATCH /v1/cumplimiento/alertas/{id}` | `DECISION_ALERTA_AML:<decisión>` |
| `POST /v1/operaciones/rescreening` | `RESCREENING_LISTAS` |

**Track 2 (`app/core/auditoria.py`).** Agrega a `_RUTAS_SENSIBLES` estas operaciones:
- `POST /v1/rescates` → `RESCATE`;
- el acceso de operador a datos de usuarios → `ACCESO_OPERADOR_DATOS`.

Cuando el token de operador lea datos personales, debe llamar a `servicio.datos_personales(id, quien="operador")`, que enmascara email y cédula.

**Integración del rescate con AML (Track 2).**
- Después de crear el rescate, llamar a `servicio.monitorear_operacion(usuario_id, "RESCATE", monto_usd, momento, rescate_id)`. Así se evalúa la tipología `PASS_THROUGH`.
- Guardar los rescates en `servicio.rescates` (dict `id → rescate` con `usuario_id`), para que la exportación de habeas data los incluya.

Además, el job programado diario llama a `BitacoraAuditoria.verificar_integridad()` y falla (abriendo un *issue*) si la cadena está rota.
