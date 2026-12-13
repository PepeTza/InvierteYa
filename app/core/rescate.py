"""Rescate de unidades (retiro) · Sesión 4 · contrato S4 §5.

El rescate es distinto del reverso:
  - reverso: deshace un COBRO que falló (el dinero nunca llegó a invertirse);
  - rescate: el usuario VENDE unidades ya asignadas y recibe el dinero en su cuenta.

Flujo:
  1. Solicitud (día T): se valida KYC, unidades disponibles y destino; las unidades se descuentan
     del portafolio de inmediato (para no rescatar dos veces) al valor de la unidad del día.
  2. Cierre del día T: el fiduciario vende la porción de instrumentos (orden de venta) y reserva el
     efectivo "por pagar" en el fideicomiso.
  3. Cierre del día de liquidación (T+n hábiles, según `rescate_dias` del catálogo): se paga al
     usuario por Pago Móvil o transferencia y el rescate pasa a LIQUIDADO.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, ROUND_DOWN, ROUND_UP

CUATRO = Decimal("0.0001")
DESTINOS = ("PAGO_MOVIL", "TRANSFERENCIA")
COMISION_RESCATE_PCT = Decimal("0")          # el rescate no tiene comisión en el MVP (contrato §5.2)


def dias_habiles(rescate_dias: str) -> int:
    """'T+2' -> 2."""
    return int(str(rescate_dias).upper().replace("T+", "") or 0)


def fecha_liquidacion(desde: date, n: int) -> date:
    """Suma n días hábiles (lunes a viernes). Los feriados bancarios no se modelan en el MVP."""
    d = desde
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def calcular(unidades: Decimal | None, monto: Decimal | None, valor_unidad: Decimal,
             disponibles: Decimal) -> tuple[Decimal, Decimal]:
    """Devuelve (unidades a rescatar, monto bruto en USD). Lanza ValueError con el código de error."""
    if (unidades is None) == (monto is None):
        raise ValueError("RESCATE_INVALIDO")
    if unidades is not None:
        u = Decimal(unidades).quantize(CUATRO, rounding=ROUND_DOWN)
    else:
        if Decimal(monto) <= 0:
            raise ValueError("RESCATE_INVALIDO")
        u = (Decimal(monto) / valor_unidad).quantize(CUATRO, rounding=ROUND_UP)
        u = min(u, disponibles)                       # pedir "todo" en dólares no debe fallar por redondeo
    if u <= 0:
        raise ValueError("RESCATE_INVALIDO")
    if u > disponibles:
        raise ValueError("UNIDADES_INSUFICIENTES")
    bruto = (u * valor_unidad).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return u, bruto


def mensaje(neto: Decimal, destino: str, fecha: date, n: int) -> str:
    medio = "Pago Móvil" if destino == "PAGO_MOVIL" else "transferencia"
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    return f"Recibirás ${neto} por {medio} el {fecha.day}-{meses[fecha.month - 1]} (T+{n})."
