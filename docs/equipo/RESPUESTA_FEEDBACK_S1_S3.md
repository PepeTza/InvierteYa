# Respuesta a la retroalimentación de las sesiones 1 a 3 · InvierteYa

**Sesión 4 · Equipo D** (Daniel Haro, Jesús Sayago, David Crespo, Ronald Gómez) · Versión final · 13-dic-2026

Este documento responde, observación por observación, a toda la retroalimentación recibida desde la Sesión 1. Para cada una indica **qué cambió y dónde está la evidencia** en el repositorio. Alimenta la lámina "Evolución S1 → S4" del pitch.

## 1. Sesión 3 (MVP seguro con IA)

| # | Observación del docente | Qué cambió en la S4 | Evidencia |
|---|---|---|---|
| **S3-1** | *"Las comprobaciones de seguridad se tienen que hacer regularmente, no cada vez que se cambie la aplicación."* | Los controles ahora tienen **dos disparadores**: cada cambio (PR) y **el calendario**. Todos los días corren SAST, SCA, secretos y 5 controles operativos (integridad de la bitácora, antigüedad de las llaves, re-cribado ONU/OFAC/PEP, modelo AML y drift de los modelos). DAST con ZAP cada semana y Dependabot semanal. Si algo falla se abre un *issue*. Además, 10 controles humanos periódicos con responsable | `.github/workflows/seguridad-programada.yml`; `.github/dependabot.yml`; `scripts/controles_programados.py`; `docs/seguridad/CALENDARIO_CONTROLES.md`; historial de ejecuciones en GitHub Actions |
| **S3-2** | *"¿Contra quién confirmamos el KYC?"* | El KYC ya no aprueba siempre. Se verifica contra **5 fuentes**: la cédula contra el registro del **SAIME**, prueba de vida y coincidencia biométrica de la selfie, y cribado contra la **lista del Consejo de Seguridad de la ONU**, **OFAC SDN** y **PEP**. **La decisión final la toma el banco fiduciario, que es el sujeto obligado** (Res. SUDEBAN 010.25, art. 61: conozca al cliente de su cliente). Los casos dudosos van a revisión humana y el re-cribado es diario | `app/core/kyc.py`; `POST /v1/usuarios/{id}/kyc` devuelve `verificado_contra[]` y `decision_por`; RT-01 a RT-07; `docs/regtech/AML_KYC.md` §1; pantalla `frontend/src/screens/Kyc.tsx` |
| **S3-3** | *"Revisar lo del habeas data y la información del usuario."* | (a) **Token propio por usuario**: corrige un BOLA (OWASP API1), porque antes cualquiera con el token de demo leía los datos de otro. (b) **Rectificar**, (c) **exportar** y (d) **suprimir** en autoservicio. (e) **Tabla de retención** con plazo y base legal (10 años, Res. 010.25 art. 65). (f) Registro de **quién consultó** los datos. (g) **Versión de la política** aceptada. (h) Datos **enmascarados** para el operador. (i) **Centro de privacidad** en la app | `app/core/autenticacion.py`; AU-01 a AU-06; RT-18 a RT-24; `frontend/src/screens/Privacidad.tsx`; `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md` §3 |
| S3, abierto | Encaje del fideicomiso colectivo (Res. 083.12) frente a una Entidad de Inversión Colectiva (SUNAVAL) | Se reconoce como **riesgo regulatorio abierto**: consulta formal a SUDEBAN y SUNAVAL antes del piloto, y un piloto sin acciones ni bolívares mientras no haya respuesta | `docs/cumplimiento/SANDBOX_REGULATORIO.md` §6; matriz §4 |
| Nuestra propia revisión | En la S3 la viabilidad decía "equilibrio en el año 2" | Al validar comisiones y costos con fuentes primarias, el equilibrio pasa al **mes 31 (año 3)**, con un capital de ~$210.000 | `docs/negocio/VIABILIDAD.md` §6; `scripts/viabilidad.py` |

## 2. Sesión 2 (prototipo y certificación), atendida en la S3 y vigente en la S4

| # | Observación | Respuesta | Evidencia |
|---|---|---|---|
| S2-1 | Ofrecer un catálogo de fideicomisos, no un solo portafolio | **5 fideicomisos** del banco con riesgo de 1 a 5, idoneidad automática y aporte repartido | `app/core/catalogo.py`; CP-30 a CP-45 |
| S2-2 | Que la IA sea predictiva, no solo de clasificación | Modelo de **abandono a 60 días** y **pronóstico de flujos** por fideicomiso; en la S4 se suman el **modelo AML** y el **monitoreo de drift** | `docs/ia/MODEL_CARD.md` v3; CP-22 a CP-29; MO-01 a MO-06 |
| S2-3 | Mostrar ingresos frente a gastos | Modelo de ingresos y costos reproducible con 5 fuentes de ingreso | `docs/negocio/VIABILIDAD.md` |
| S2-4 | Cuestionario más amable y confianza en el perfil | Cuestionario en **2 tandas**, "Prefiero no decirlo" y revisión humana si la confianza es baja | CP-27, CP-28 y CP-18 |
| S2-5 | Encaje en SUDEBAN y registro de operaciones | Bitácora con IP y encadenada con SHA-256 (Res. 001.21, art. 24) | `app/core/auditoria.py`; matriz §2.1 |
| S2-6 | Uso de los datos y no vender datos individuales | Arquitectura Bronce/Plata/Oro, informes agregados solo con consentimiento y k ≥ 10 | `docs/seguridad/CIFRADO_Y_DATOS.md`; CP-53 y CP-54 |

## 3. Sesión 1 (idea y modelo de negocio)

| # | Observación | Respuesta | Evidencia |
|---|---|---|---|
| S1-1 | El SOM no era consistente (12.870 usuarios en la tabla y 20.000 en el speech) | Se unifica en **12.870 usuarios**. Además se aclara que los **$3,09 M al año son volumen de aportes, no ingresos**: con el SOM, InvierteYa ingresa unos $48.000 al año por comisiones. Por eso el plan suma ingresos B2B | `docs/negocio/VIABILIDAD.md` §1 |
| S1-2 | Comisiones marcadas como "[validar]" | Se validaron contra el **tarifario oficial del BCV** (Pago Móvil P2C con tope de 1,50%, G.O. Ext. 7.073) y contra el costo de la pasarela. Resultado: con tarjeta el margen es casi cero, y el Pago Móvil es rentable solo si el banco exonera el P2C | `docs/negocio/VIABILIDAD.md` §2 |
| S1-3 | Mapa de actores y C4 desactualizados | Actualizados abajo (§4): + pasarela aliada, + banco fiduciario y fideicomiso, + proveedor KYC, + UNIF a través del banco; **sin bóveda de tarjetas propia en la fase 1** | Este documento §4 |
| S1-4 | La propuesta de valor no mostraba la IA didáctica | La IA aparece en 3 roles: **enseña** (tutor y explicaciones del perfil), **protege** (perfil prudente, AML y KYC con revisión humana) y **anticipa** (abandono y flujos para el banco) | Pitch, lámina de solución |

## 4. Diagramas actualizados

### 4.1 C4 · Nivel 1 (contexto)

```mermaid
flowchart TB
    U([Inversionista<br/>ahorra desde $5]) -->|app web / móvil| IY[InvierteYa<br/>plataforma + IA]
    OF([Oficial de cumplimiento<br/>del banco]) -->|consola de cumplimiento| IY
    IY -->|token de pago, cobro, reverso| PAS[Pasarela aliada<br/>certificada PCI]
    PAS --> SW[Suiche y bancos emisores]
    IY -->|verificar identidad y listas| KYC[Proveedor KYC<br/>SAIME · biometría · ONU · OFAC · PEP]
    IY -->|lotes de órdenes, rescates,<br/>expediente KYC, borrador de RAS| BF[Banco fiduciario<br/>sujeto obligado]
    PAS -->|liquidación T+1| BF
    BF -->|instrucciones| CB[Casa de bolsa y CVV]
    BF -->|RAS| UNIF[UNIF]
    SUD[SUDEBAN] -. supervisa .-> BF & IY
    SUN[SUNAVAL] -. supervisa .-> CB
```

### 4.2 C4 · Nivel 2 (contenedores, fase 1)

```mermaid
flowchart TB
    subgraph Cliente
      APP[App React<br/>/app]
    end
    subgraph InvierteYa
      API[API FastAPI<br/>token por usuario y operador]
      IA[Modelos de IA<br/>perfil · abandono · flujos · AML]
      CUM[Módulo de cumplimiento<br/>KYC · AML · habeas data]
      AUD[(Bitácora SHA-256)]
      DATOS[(Datos cifrados AES-256-GCM<br/>Bronce · Plata · Oro)]
      KMS[KMS]
      JOB[Tareas programadas<br/>cierre diario · controles C1-C5]
    end
    APP --> API
    API --> IA & CUM & AUD & DATOS
    DATOS --> KMS
    JOB --> API
    API --> PAS[Pasarela] & BF[Banco fiduciario] & KYC[Proveedor KYC]
```

**Lo que ya no está:** la bóveda de tarjetas propia (era de la fase 2). En la fase 1 el número de tarjeta nunca toca InvierteYa (alcance SAQ A, CP-04).

### 4.3 Mapa de actores (interés × influencia)

| Actor | Interés | Influencia | Qué gana | Cómo lo gestionamos |
|---|---|---|---|---|
| **Banco fiduciario** | Alto | **Alta** | Clientes nuevos verificados, AUM y canal digital | Contrato marco; es el sujeto obligado y aprueba cada lote |
| **SUDEBAN** | Alto | **Alta** | Inclusión financiera supervisada | Piloto supervisado con informes mensuales |
| **SUNAVAL** | Medio | Alta | Protección del inversionista | Consulta formal sobre el fideicomiso colectivo |
| **Inversionista** | Alto | Media | Invertir desde $5 y aprender | Transparencia de comisiones, tutor y centro de privacidad |
| **Pasarela aliada** | Medio | Media | Volumen de transacciones | Certificación de la integración y SAQ A |
| **Proveedor KYC** | Medio | Media | Verificaciones pagadas | SLA y listas actualizadas a diario |
| **Casa de bolsa y CVV** | Medio | Baja | Órdenes del fiduciario | Las instruye el banco, no InvierteYa |
| **UNIF** | Bajo | Alta | Reportes de calidad | Recibe el RAS del banco; InvierteYa prepara el borrador |
| **Inversionistas semilla** | Alto | Media | Retorno | Viabilidad con supuestos explícitos y equilibrio en el mes 31 |

## 5. Qué quedó pendiente (honestidad)

- Cotización escrita de **Daycohost (`DaycoCloud` Caracas + Valencia)** y aprobación previa del contrato ante SUDEBAN para cumplir residencia de datos en Venezuela (en el modelo se presupuestó a 3× el benchmark AWS; matriz §4, brecha B5).
- Precio de PostgreSQL Multi-AZ tomado de un agregador: falta confirmarlo en la calculadora de AWS.
- La comisión real de la pasarela y la exoneración del Pago Móvil P2C dependen de la negociación.
- Consulta a SUNAVAL sobre el fideicomiso colectivo.
