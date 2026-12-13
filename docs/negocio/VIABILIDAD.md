# Viabilidad y plan de escalamiento · InvierteYa

**Sesión 4 · Equipo D** · Versión 1.0 · 13-dic-2026
**Modelo reproducible:** `python scripts/viabilidad.py` genera todas las cifras de este documento. Cada parámetro del script dice si es un **precio citado** o un **supuesto**.

> **Simulado / supuesto:** las cifras de negocio son una proyección con supuestos explícitos, no resultados reales. Los precios de la nube y los topes de comisión del BCV se tomaron de fuentes primarias (ver Fuentes). Los supuestos se validan con el banco fiduciario y la pasarela antes del piloto.

## 1. Corrección de la Sesión 1: qué significa el SOM

En la S1 y la S3 dijimos que el SOM era de **12.870 usuarios × $20 al mes × 12 ≈ $3,09 millones al año**. La cifra está bien calculada, pero **es el volumen de aportes que pasaría por la plataforma, no el ingreso de InvierteYa**. El dinero va a los fideicomisos del banco. InvierteYa cobra un porcentaje pequeño de ese volumen.

| Concepto | Con el SOM (12.870 usuarios × $20/mes) | Quién se queda el dinero |
|---|---|---|
| Aportes al año | **$3,09 M** | Los fideicomisos (es dinero de los usuarios) |
| Comisión de aporte del 1% | $30.900 al año | InvierteYa |
| Participación en la comisión de administración (40% de 1,75% anual sobre el AUM) | Unos $17.000 al año (con un AUM de ~$2,4 M) | InvierteYa; el resto, el banco |

**Conclusión para el comité de inversión:** con un ticket de $20, el B2C solo cubre los costos fijos con unos **23.500 usuarios activos**, casi el doble del SOM. Por eso el plan incluye **ingresos B2B** (originación, informes agregados y licencia de marca blanca) y la subida gradual del ticket. Es la corrección más importante respecto a la S1.

## 2. Las comisiones, validadas

| Comisión | Valor | Validación |
|---|---|---|
| Comisión de aporte | 1% | Producto. Se publica antes de pagar (Res. SUDEBAN 063.15) |
| Recargo con tarjeta | 2% | Producto. Traslada al usuario parte del costo de la pasarela |
| Costo de la pasarela (tarjeta) | **3% (supuesto)** | Las pasarelas no publican tarifas reguladas: un comparador comercial muestra 4% en débito y 5% en crédito para una pasarela local. **Hay que pedir el tarifario por escrito** |
| Pago Móvil P2C (cobro al comercio) | **Tope de 1,50%** | Tarifario del BCV vigente desde el 15-sep-2026 (G.O. Ext. N° 7.073): "Persona a Comercio (P2C): hasta el 1,50% del monto del pago" |
| Comisión anual de administración | 1% a 2,5% según el fideicomiso | Catálogo (`app/core/catalogo.py`); se reparte con el banco |

### Margen de transacción por cada $100 aportados

| Medio | Caso base | Riesgo |
|---|---|---|
| Tarjeta | **−$0,09**: el 1% + 2% que cobramos no alcanza a cubrir el 3% de la pasarela sobre el monto cobrado | Si la pasarela cobra 4%, el margen cae a −$1,12 |
| Pago Móvil | **+$1,00**, **si el banco fiduciario exonera el P2C** hacia la cuenta del fideicomiso (el tope del BCV es un máximo) | Al tope del 1,5%, el margen cae a −$0,51 |

**Decisiones que salen de esto:**
1. Promover el **Pago Móvil** como medio por defecto (el piloto supone una mezcla de 60/40).
2. Negociar la **exoneración del P2C** con el banco fiduciario: el banco gana AUM y clientes nuevos.
3. Mantener la tarjeta solo como opción de conveniencia, sin margen, y revisar el recargo cuando se conozca el tarifario real de la pasarela.

## 3. Cinco fuentes de ingreso

| # | Fuente | Cómo funciona | Supuesto | Peso en el año 1 |
|---|---|---|---|---|
| 1 | **Comisión de aporte** | 1% de cada aporte | Producto | $4.660 |
| 2 | **Recargo por medio de pago** | 2% con tarjeta; cubre la pasarela | Producto | $3.728 (sin margen) |
| 3 | **Participación en la comisión de administración** | 40% de la comisión anual de los fideicomisos | A negociar en el contrato marco | $942 (crece con el AUM) |
| 4 | **Originación pagada por el banco** | El banco paga por cada cliente nuevo con KYC aprobado: le llega verificado, perfilado y con un primer aporte | $5 por cliente (menor que lo que le cuesta captar un cliente digital) | $31.060 |
| 5 | **B2B: informes agregados y marca blanca** | Informes Oro (k ≥ 10, solo con consentimiento) desde el mes 9; licencia de la plataforma a otros fiduciarios desde el año 2 | $400/mes por informe; $2.500/mes por licencia | $2.400 |

La fuente 4 es la que más pesa en el año 1, y por eso es el **supuesto más sensible**: si el banco no la paga, la pérdida del año 1 sube en unos $31.000. Se valida en la negociación del contrato marco.

## 4. Costos

### 4.1 Infraestructura en la nube (AWS us-east-1, precios del 13-dic-2026)

Arquitectura de alta disponibilidad de `docs/operacion/PLAN_OPERACION.md`: 2 contenedores (uno por zona), balanceador, PostgreSQL Multi-AZ, KMS y registros.

| Componente | Precio citado | Hasta 1.000 usuarios | 12.870 usuarios (SOM) |
|---|---|---|---|
| Cómputo: Fargate, 0,5 vCPU y 1 GB por tarea | $0,000011244 por vCPU-segundo; $0,000001235 por GB-segundo | 2 tareas: $36 | 4 tareas: $72 |
| Balanceador (ALB) | $0,0225/hora + $0,008 por LCU-hora | $22 | $22 |
| PostgreSQL db.t4g.medium Multi-AZ | $0,129/hora (agregador; **confirmar en la calculadora de AWS**) | $94 | $188 (clase mayor) |
| KMS: 3 llaves | $1 por llave al mes + $0,03 por 10.000 solicitudes | $3 | $5 |
| Registros (CloudWatch Logs, 12 meses) | $0,50 por GB ingerido + $0,03 por GB almacenado | $6 | $26 |
| S3, NAT, DNS y copias a otra región | Supuesto | $40 | $40 |
| **Total al mes** | | **$202** | **$354** |

La infraestructura **no es el problema**: con el SOM cuesta menos de **$0,03 por usuario al mes**. La prueba de carga del prototipo dio 13,8 TPS (`docs/KPIS.md`); con el SOM, el pico estimado es menos de 1 aporte por segundo.

### 4.2 Otros costos (supuestos)

| Costo | Valor | Comentario |
|---|---|---|
| Equipo | $6.000/mes en el año 1 (4 fundadores); $12.000/mes desde el año 2 | Suma soporte, cumplimiento y un desarrollador |
| Asesoría legal y regulatoria | $800/mes | Expediente ante SUDEBAN, consulta a SUNAVAL y contratos |
| Seguridad y certificación | $6.000/año | *Pentest* anual, ASV trimestral y SAQ A (`docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md`) |
| Proveedor KYC | $1 por verificación (1,25 verificaciones por alta) | Confirmar con el proveedor |
| Adquisición (CAC) | $4 por usuario nuevo | Marketing digital y referidos |

## 5. Escalamiento a 12 meses

Meses 1 a 6: **piloto supervisado** con un tope de 1.000 usuarios (`docs/cumplimiento/SANDBOX_REGULATORIO.md`). Meses 7 a 12: autorización plena y crecimiento hasta 5.500 usuarios activos (43% del SOM). El modelo supone que el 4% de los activos deja de aportar cada mes.

| Mes | Activos | Altas | Aportes del mes | AUM | Ingresos | Costos | Resultado |
|---|---|---|---|---|---|---|---|
| 1 | 150 | 150 | 3.000 | 3.000 | 806 | 8.325 | −7.519 |
| 2 | 300 | 156 | 6.000 | 8.940 | 893 | 8.394 | −7.500 |
| 3 | 450 | 162 | 9.000 | 17.761 | 982 | 8.462 | −7.480 |
| 4 | 600 | 168 | 12.000 | 29.406 | 1.073 | 8.531 | −7.458 |
| 5 | 800 | 224 | 16.000 | 44.818 | 1.434 | 8.875 | −7.441 |
| 6 | 1.000 | 232 | 20.000 | 63.921 | 1.557 | 8.967 | −7.410 |
| 7 | 1.500 | 540 | 30.000 | 92.643 | 3.294 | 10.708 | −7.414 |
| 8 | 2.100 | 660 | 42.000 | 132.790 | 4.133 | 11.488 | −7.354 |
| 9 | 2.800 | 784 | 56.000 | 186.134 | 5.437 | 12.313 | −6.877 |
| 10 | 3.600 | 912 | 72.000 | 254.412 | 6.404 | 13.185 | −6.780 |
| 11 | 4.500 | 1.044 | 90.000 | 339.323 | 7.838 | 14.102 | −6.264 |
| 12 | 5.500 | 1.180 | 110.000 | 442.537 | 8.938 | 15.195 | −6.257 |
| **Año 1** | | | **466.000** | | **42.790** | **128.545** | **−85.754** |

Costo por usuario activo en el mes 12: infraestructura $0,06 y costo total $2,76. La pérdida mensual se reduce de forma sostenida a medida que el AUM crece.

### Indicadores técnicos al escalar

| Indicador | Mes 6 (fin del piloto) | Mes 12 | SOM |
|---|---|---|---|
| Usuarios activos | 1.000 | 5.500 | 12.870 |
| Aportes al día (promedio) | ~33 | ~180 | ~420 |
| TPS pico estimado (10× el promedio en 1 hora) | < 0,1 | < 0,5 | < 1,2 |
| Capacidad medida del prototipo | 13,8 TPS | 13,8 TPS | 13,8 TPS |
| Contenedores | 2 | 4 | 4 |

## 6. Tres años y punto de equilibrio

| Año | Activos al cierre | Aportes del año | AUM al cierre | Ingresos (de ellos B2B) | Costos | Resultado | Acumulado |
|---|---|---|---|---|---|---|---|
| 1 | 5.500 | $466.000 | $442.537 | $42.790 ($2.400) | $128.545 | −$85.754 | −$85.754 |
| 2 | 12.870 (SOM) | $2,28 M | $2,42 M | $136.012 ($27.000) | $252.998 | −$116.987 | −$202.741 |
| 3 | 19.305 | $5,89 M (aporte promedio de $30) | $7,22 M | $304.809 ($94.200) | $310.357 | −$5.548 | −$208.288 |

- **Punto de equilibrio mensual: mes 31** (mes 7 del año 3), cuando el AUM supera los ~$5 M y hay 2 a 3 licencias de marca blanca.
- **Capital necesario: unos $210.000** para cubrir las pérdidas acumuladas. Con un margen de seguridad, se piden **$250.000** en una ronda semilla.
- **Corrección de la S3:** el guion de la S3 decía "equilibrio en el año 2". Con los supuestos validados de esta sesión, el equilibrio llega en el **año 3**.

## 7. Sensibilidad (resultado del año 1)

| Caso | Resultado del año 1 | Diferencia con el caso base |
|---|---|---|
| Caso base | −$85.754 | — |
| Pago Móvil al tope del BCV (1,5%, sin exoneración) | −$89.990 | −$4.236 |
| Pasarela de tarjeta al 4% | −$87.674 | −$1.920 |
| Aporte promedio de $15 | −$86.647 | −$893 |
| Aporte promedio de $30 | −$83.969 | +$1.785 |
| Sin pago por originación del banco | ≈ −$116.800 | −$31.060 |

Lo que más mueve el resultado **no es la tecnología ni las comisiones de pago**: es el **acuerdo con el banco** (originación y reparto de la comisión de administración) y los **ingresos B2B**. Por eso la negociación del contrato marco es el hito de negocio más importante antes del piloto.

## 8. Riesgos de viabilidad y mitigación

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El banco no paga originación ni comparte la comisión de administración | Alto | Negociarlo en el contrato marco con datos del piloto (costo de captación del banco frente a $5) |
| La pasarela cobra más del 3% | Medio | Pago Móvil por defecto; revisar el recargo con el tarifario real |
| Inflación y devaluación | Medio | Producto en USD; los costos de nube están en USD |
| El regulador ve el fideicomiso colectivo como una EIC (SUNAVAL) | Alto | Consulta formal antes del piloto (`SANDBOX_REGULATORIO.md` §6) |
| Abandono mayor al 4% mensual | Medio | Modelo de riesgo de abandono con alertas que el usuario autoriza (`docs/ia/MODEL_CARD.md`) |
| Dependencia de un solo banco | Medio | Segundo fiduciario y licencias de marca blanca desde el año 2 |
| Estructura societaria | Bajo | Incorporar un quinto accionista (Res. 001.21, art. 5) |

## Fuentes

- AWS, páginas oficiales de precios, us-east-1, consultadas el 13-dic-2026: Fargate (https://aws.amazon.com/fargate/pricing/), Elastic Load Balancing (https://aws.amazon.com/elasticloadbalancing/pricing/), KMS (https://aws.amazon.com/kms/pricing/) y CloudWatch (https://aws.amazon.com/cloudwatch/pricing/).
- RDS PostgreSQL db.t4g.medium Multi-AZ: Spare Cores (https://sparecores.com/database/aws/db.t4g.medium); la página oficial (https://aws.amazon.com/rds/postgresql/pricing/) muestra la tabla solo con JavaScript. **Confirmar en la calculadora de AWS.**
- Banco Central de Venezuela, *Tarifas, comisiones y recargos* vigentes desde el 15-sep-2026, G.O. Extraordinaria N° 7.073 (https://www.bcv.org.ve/system/files/documentos/171.pdf) y versión vigente desde el 22-sep-2026 (https://www.bcv.org.ve/system/files/documentos/191.pdf).
- Tarifas de pasarelas locales (referencia comercial, no oficial): https://vexwallet.co/vexpay/mejores/pasarelas-de-pago-venezuela
- SOM y aporte objetivo: Sesión 1 (`docs/equipo/CONTEXTO_INVIERTEYA_S2.md` §6). Capacidad: `docs/KPIS.md`.
