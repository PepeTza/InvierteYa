"""Modelo de viabilidad de InvierteYa · Sesión 4 (docs/negocio/VIABILIDAD.md).

Reproduce todas las cifras del documento: `python scripts/viabilidad.py`.
Cada parámetro dice si es un PRECIO CITADO (fuente primaria) o un SUPUESTO (a validar).
Todo en USD por mes, salvo que se indique otra cosa.
"""
from __future__ import annotations

HORAS_MES = 730

# --------------------------------------------------------------------------- precios citados (benchmark técnico)
# Daycohost (DaycoCloud, Tier III + PCI-DSS en Caracas y Valencia) y Cirion CAR1 no publican tarifas abiertas
# en línea (cotización B2B a la medida). Se usan precios públicos de AWS us-east-1 (consultados el 13-dic-2026)
# como benchmark técnico de los mismos recursos y se aplica FACTOR_NUBE_LOCAL (supuesto conservador 3x) para
# presupuestar la nube local en Venezuela con residencia de datos (SUDEBAN) y contingencia Caracas + Valencia.
FARGATE_VCPU_H = 0.000011244 * 3600     # aws.amazon.com/fargate/pricing (Linux/x86, por vCPU-segundo)
FARGATE_GB_H = 0.000001235 * 3600       # ídem, por GB-segundo
ALB_H = 0.0225                          # aws.amazon.com/elasticloadbalancing/pricing
ALB_LCU_H = 0.008                       # ídem
KMS_LLAVE_MES = 1.00                    # aws.amazon.com/kms/pricing
KMS_10K_SOLICITUDES = 0.03              # ídem
LOGS_INGESTA_GB = 0.50                  # aws.amazon.com/cloudwatch/pricing
LOGS_ALMACEN_GB = 0.03                  # ídem
RDS_T4G_MEDIUM_MULTIAZ_H = 0.129        # PostgreSQL Multi-AZ; agregador Spare Cores (la página de AWS no lo
                                        # muestra sin JavaScript) -> confirmar en la calculadora de AWS
FACTOR_NUBE_LOCAL = 3.0                 # SUPUESTO: prima conservadora 3x sobre benchmark AWS por DaycoCloud local
                                        # (Caracas + Valencia DR, Tier III, PCI-DSS, HaaS). Confirmar con cotización.
# BCV, tarifario vigente desde el 15-sep-2026 (G.O. Ext. N° 7.073): Pago Móvil P2C "hasta 1,50%".
PAGO_MOVIL_P2C_TOPE = 0.015

# --------------------------------------------------------------------------- supuestos de negocio
COMISION_APORTE = 0.01                  # producto (Res. 063.15: publicada) · app/core/servicio.py
RECARGO_TARJETA = 0.02                  # producto · app/core/servicio.py
COSTO_PASARELA_TARJETA = 0.03           # SUPUESTO S2 (app/core/pasarela_simulada.py); validar con la pasarela
COSTO_PAGO_MOVIL = 0.0                  # SUPUESTO: el banco fiduciario exonera el P2C hacia la cuenta del
                                        # fideicomiso (el tope del BCV es un máximo). Sensibilidad: 1,5%
MEZCLA_TARJETA = 0.40                   # SUPUESTO: 40% tarjeta, 60% Pago Móvil
APORTE_MENSUAL = 20.0                   # S1: ahorro objetivo por usuario activo
COMISION_ADMIN_PROMEDIO = 0.0175        # catálogo (1% a 2,5%), ponderado por la mezcla de perfiles 28/62/10
PARTICIPACION_ADMIN = 0.40              # SUPUESTO: InvierteYa recibe el 40% de la comisión de administración
RESCATES_MENSUALES_AUM = 0.02           # SUPUESTO: 2% del AUM se rescata cada mes
ORIGINACION_POR_KYC = 5.0               # SUPUESTO: el banco paga $5 por cliente nuevo con KYC aprobado
INFORME_AGREGADO_MES = 400.0            # SUPUESTO: suscripción al informe agregado (k >= 10, con consentimiento)
LICENCIA_MARCA_BLANCA_MES = 2500.0      # SUPUESTO (año 2+): licencia de la plataforma a otro fiduciario
COSTO_KYC = 1.00                        # SUPUESTO: costo por verificación del proveedor KYC
KYC_POR_ALTA = 1.25                     # se verifica a 1,25 personas por cada alta (rechazos y abandonos)
CAC = 4.0                               # SUPUESTO: costo de adquisición por usuario nuevo (marketing digital)
ABANDONO_MENSUAL = 0.04                 # SUPUESTO: 4% de los usuarios activos deja de aportar cada mes
EQUIPO_MES = 6000.0                     # SUPUESTO: 4 fundadores (US$1.500 c/u) en el año 1
EQUIPO_MES_AÑO2 = 12000.0               # SUPUESTO: + soporte, cumplimiento y un desarrollador
LEGAL_CUMPLIMIENTO_MES = 800.0          # SUPUESTO: asesoría legal y regulatoria externa
SEGURIDAD_ANUAL = 6000.0                # SUPUESTO: pentest anual + ASV trimestral + SAQ A

# Usuarios activos al cierre de cada mes. Meses 1-6: piloto supervisado (tope de 1.000, ver
# docs/cumplimiento/SANDBOX_REGULATORIO.md). Meses 7-12: autorización plena y crecimiento.
ACTIVOS_12M = [150, 300, 450, 600, 800, 1000, 1500, 2100, 2800, 3600, 4500, 5500]
SOM = 12870                             # S1: mercado obtenible (usuarios)


def infraestructura(activos: int, factor_local: float = FACTOR_NUBE_LOCAL) -> dict:
    """Costo mensual en nube local (Daycohost DaycoCloud Caracas + Valencia DR) sobre benchmark AWS."""
    tareas = 2 if activos <= 5000 else 4                         # mínimo 2 nodos API en HA
    computo = tareas * (0.5 * FARGATE_VCPU_H + 1 * FARGATE_GB_H) * HORAS_MES
    balanceador = (ALB_H + 1 * ALB_LCU_H) * HORAS_MES
    base_datos = RDS_T4G_MEDIUM_MULTIAZ_H * HORAS_MES * (1 if activos <= 5000 else 2)  # luego, una clase mayor
    solicitudes_kms = max(activos, 1) * 60                         # ~60 operaciones cifradas por usuario al mes
    kms = 3 * KMS_LLAVE_MES + solicitudes_kms / 10000 * KMS_10K_SOLICITUDES
    gb_logs = 5 + activos * 0.002
    registros = gb_logs * LOGS_INGESTA_GB + gb_logs * 12 * LOGS_ALMACEN_GB   # 12 meses retenidos
    otros = 40.0                                                    # SUPUESTO: almacenamiento WORM, red, DNS y replicación DR
    benchmark_aws = computo + balanceador + base_datos + kms + registros + otros
    total = benchmark_aws * factor_local
    return {"computo": computo, "balanceador": balanceador, "base_datos": base_datos, "kms": kms,
            "registros": registros, "otros": otros, "benchmark_aws": benchmark_aws,
            "factor_local": factor_local, "total": total}


def proyectar(activos_por_mes: list[int], aporte=APORTE_MENSUAL, costo_pm=COSTO_PAGO_MOVIL,
              costo_tarjeta=COSTO_PASARELA_TARJETA, informes=None, licencias=None, equipo=None,
              activos_previos=0, aum_inicial=0.0, factor_local=FACTOR_NUBE_LOCAL) -> list[dict]:
    filas, aum, previos = [], aum_inicial, activos_previos
    for i, activos in enumerate(activos_por_mes):
        altas = max(0, activos - previos * (1 - ABANDONO_MENSUAL))
        aportes = activos * aporte
        tarjeta, pm = aportes * MEZCLA_TARJETA, aportes * (1 - MEZCLA_TARJETA)
        # Ingresos (5 fuentes)
        i_comision = aportes * COMISION_APORTE
        i_recargo = tarjeta * RECARGO_TARJETA
        aum = aum * (1 - RESCATES_MENSUALES_AUM) + aportes
        i_admin = aum * COMISION_ADMIN_PROMEDIO / 12 * PARTICIPACION_ADMIN
        i_originacion = altas * ORIGINACION_POR_KYC
        i_b2b = (informes[i] if informes else 0) * INFORME_AGREGADO_MES + \
                (licencias[i] if licencias else 0) * LICENCIA_MARCA_BLANCA_MES
        ingresos = i_comision + i_recargo + i_admin + i_originacion + i_b2b
        # Costos
        c_pagos = tarjeta * (1 + COMISION_APORTE + RECARGO_TARJETA) * costo_tarjeta + pm * (1 + COMISION_APORTE) * costo_pm
        c_infra = infraestructura(activos, factor_local=factor_local)["total"]
        c_kyc = altas * KYC_POR_ALTA * COSTO_KYC
        c_cac = altas * CAC
        c_fijos = (equipo[i] if equipo else EQUIPO_MES) + LEGAL_CUMPLIMIENTO_MES + SEGURIDAD_ANUAL / 12
        costos = c_pagos + c_infra + c_kyc + c_cac + c_fijos
        filas.append({"mes": i + 1, "activos": activos, "altas": round(altas), "aportes": aportes, "aum": aum,
                      "i_comision": i_comision, "i_recargo": i_recargo, "i_admin": i_admin,
                      "i_originacion": i_originacion, "i_b2b": i_b2b, "ingresos": ingresos,
                      "c_pagos": c_pagos, "c_infra": c_infra, "c_kyc": c_kyc, "c_cac": c_cac,
                      "c_fijos": c_fijos, "costos": costos, "resultado": ingresos - costos})
        previos = activos
    return filas


def _m(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def margen_por_aporte(costo_pm=COSTO_PAGO_MOVIL, costo_tarjeta=COSTO_PASARELA_TARJETA) -> dict:
    """Margen de transacción por cada $100 aportados, por medio de pago."""
    tarjeta = 100 * (COMISION_APORTE + RECARGO_TARJETA) - 100 * (1 + COMISION_APORTE + RECARGO_TARJETA) * costo_tarjeta
    pm = 100 * COMISION_APORTE - 100 * (1 + COMISION_APORTE) * costo_pm
    return {"tarjeta": tarjeta, "pago_movil": pm}


def principal():
    print("## Infraestructura (USD/mes)")
    for n in (1000, 5500, SOM):
        print(n, {k: round(v, 2) for k, v in infraestructura(n).items()})

    print("\n## Margen por cada $100 aportados")
    print("base:", margen_por_aporte())
    print("Pago Móvil al tope BCV 1,5%:", margen_por_aporte(costo_pm=PAGO_MOVIL_P2C_TOPE))
    print("tarjeta al 4%:", margen_por_aporte(costo_tarjeta=0.04))

    informes = [0] * 8 + [1, 1, 2, 2]
    año1 = proyectar(ACTIVOS_12M, informes=informes)
    print("\n## Año 1, mes a mes")
    print("| Mes | Activos | Altas | Aportes | AUM | Ingresos | Costos | Resultado |")
    print("|---|---|---|---|---|---|---|---|")
    for f in año1:
        print(f"| {f['mes']} | {_m(f['activos'])} | {_m(f['altas'])} | {_m(f['aportes'])} | {_m(f['aum'])} | "
              f"{_m(f['ingresos'])} | {_m(f['costos'])} | {_m(f['resultado'])} |")
    tot = {k: sum(f[k] for f in año1) for k in año1[0] if k not in ("mes", "activos", "aum", "altas")}
    print("Totales año 1:", {k: round(v) for k, v in tot.items()})

    # Años 2 y 3: se alcanza el SOM al cierre del año 2; el aporte promedio sube a $30 en el año 3;
    # licencias de marca blanca a otros fiduciarios desde el año 2.
    activos_a2 = [round(5500 + (SOM - 5500) * (m / 12)) for m in range(1, 13)]
    activos_a3 = [round(SOM * (1 + 0.5 * m / 12)) for m in range(1, 13)]
    a2 = proyectar(activos_a2, informes=[2] * 6 + [3] * 6, licencias=[0] * 6 + [1] * 6,
                   equipo=[EQUIPO_MES_AÑO2] * 12, activos_previos=5500, aum_inicial=año1[-1]["aum"])
    a3 = proyectar(activos_a3, aporte=30.0, informes=[4] * 12, licencias=[2] * 6 + [3] * 6,
                   equipo=[EQUIPO_MES_AÑO2] * 12, activos_previos=activos_a2[-1], aum_inicial=a2[-1]["aum"])
    print("\n## Resumen 3 años")
    acumulado = 0.0
    for nombre, filas in (("Año 1", año1), ("Año 2", a2), ("Año 3", a3)):
        ing, cos = sum(f["ingresos"] for f in filas), sum(f["costos"] for f in filas)
        acumulado += ing - cos
        b2b = sum(f["i_b2b"] for f in filas)
        primer_mes_positivo = next((f["mes"] for f in filas if f["resultado"] > 0), None)
        print(f"{nombre}: activos fin {_m(filas[-1]['activos'])} | aportes {_m(sum(f['aportes'] for f in filas))} | "
              f"AUM fin {_m(filas[-1]['aum'])} | ingresos {_m(ing)} (B2B {_m(b2b)}) | costos {_m(cos)} | "
              f"resultado {_m(ing - cos)} | acumulado {_m(acumulado)} | primer mes positivo: {primer_mes_positivo}")

    print("\n## Sensibilidad del año 1 (resultado anual)")
    base = sum(f["resultado"] for f in año1)
    casos = {
        "base": base,
        "Pago Móvil al tope BCV (1,5%)": sum(f["resultado"] for f in proyectar(ACTIVOS_12M, costo_pm=PAGO_MOVIL_P2C_TOPE, informes=informes)),
        "pasarela al 4%": sum(f["resultado"] for f in proyectar(ACTIVOS_12M, costo_tarjeta=0.04, informes=informes)),
        "aporte de $15": sum(f["resultado"] for f in proyectar(ACTIVOS_12M, aporte=15.0, informes=informes)),
        "aporte de $30": sum(f["resultado"] for f in proyectar(ACTIVOS_12M, aporte=30.0, informes=informes)),
        "DaycoCloud a 4x benchmark": sum(f["resultado"] for f in proyectar(ACTIVOS_12M, factor_local=4.0, informes=informes)),
    }
    for k, v in casos.items():
        print(f"{k}: {_m(v)}")

    # Ingreso por usuario activo al mes, en régimen (con el AUM de un usuario de 12 meses)
    aum_usuario = sum(APORTE_MENSUAL * (1 - RESCATES_MENSUALES_AUM) ** k for k in range(12))
    arpu = APORTE_MENSUAL * COMISION_APORTE + aum_usuario * COMISION_ADMIN_PROMEDIO / 12 * PARTICIPACION_ADMIN
    fijos = EQUIPO_MES + LEGAL_CUMPLIMIENTO_MES + SEGURIDAD_ANUAL / 12 + infraestructura(SOM)["total"]
    print(f"\nARPU transaccional + administración: {arpu:.3f} USD/mes; AUM por usuario a 12 meses: {aum_usuario:.0f}")
    print(f"Usuarios para cubrir costos fijos del año 1 solo con B2C: {fijos / arpu:,.0f}")


if __name__ == "__main__":
    principal()
