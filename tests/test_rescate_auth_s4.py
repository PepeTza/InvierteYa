"""Sesión 4 · Track 2: autenticación por usuario (corrige BOLA) y rescate de unidades.

RS-01..RS-08 rescate (servicio, cierre y conciliación) · AU-01..AU-06 autenticación y API.
Datos 100% sintéticos (PAN de prueba, teléfonos inventados).
"""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from app.core import rescate as rescate_mod
from app.core.servicio import ErrorNegocio, InvierteYa
from tests.test_catalogo_s3 import MODERADO_S3, TARJETA, _asgi, usuario_con_perfil

PM_DESTINO = "pm_tok_04140000000"     # destino de Pago Móvil ya tokenizado (sintético)


@pytest.fixture
def con_unidades():
    """Usuario con KYC, adhesión a rf_usd y un aporte de $100 ya asignado."""
    s = InvierteYa()
    u = usuario_con_perfil(s, "MODERADO")
    s.firmar_adhesion(u.id, True, "rf_usd")
    t = s.pasarela.tokenizar(TARJETA)
    s.pasarela.forzar("APROBADA")
    a = s.crear_aporte(u.id, 10000, t, "ap-1", distribucion=[{"fideicomiso_id": "rf_usd", "porcentaje": 100}])
    assert a["estado"] == "ASIGNADO"
    return s, u


def _rescatar(s, u, clave="r-1", **kw):
    datos = dict(destino_tipo="PAGO_MOVIL", token_destino=PM_DESTINO)
    datos.update(kw)
    return s.solicitar_rescate(u.id, "rf_usd", clave, **datos)


# ================================================================== rescate (servicio)
def test_rs01_rescate_por_unidades_descuenta_del_portafolio(con_unidades):
    s, u = con_unidades
    antes = s.unidades_disponibles(u.id, "rf_usd")
    r = _rescatar(s, u, unidades="10")
    assert r["estado"] == "SOLICITADO" and r["unidades"] == "10.0000"
    valor = Decimal(r["valor_unidad"])
    assert Decimal(r["monto_bruto"]) == (Decimal(10) * valor).quantize(Decimal("0.01"))
    assert r["comision_rescate_usd"] == "0.00" and r["monto_neto"] == r["monto_bruto"]
    assert s.unidades_disponibles(u.id, "rf_usd") == antes - 10
    port = s.portafolio(u.id)
    fila = next(f for f in port["fideicomisos"] if f["fideicomiso_id"] == "rf_usd")
    assert Decimal(fila["unidades"]) == antes - 10
    assert r["leccion"] is not None and "T+" in r["mensaje"]


def test_rs02_idempotencia_no_rescata_dos_veces(con_unidades):
    s, u = con_unidades
    r1 = _rescatar(s, u, "misma", unidades="5")
    r2 = _rescatar(s, u, "misma", unidades="5")
    assert r2["duplicado"] is True and r2["id"] == r1["id"]
    assert len(s.rescates) == 1


def test_rs03_validaciones_unidades_monto_y_destino(con_unidades):
    s, u = con_unidades
    disponibles = s.unidades_disponibles(u.id, "rf_usd")
    with pytest.raises(ErrorNegocio) as e:
        _rescatar(s, u, "x1", unidades=str(disponibles + 1))
    assert e.value.codigo == "UNIDADES_INSUFICIENTES"
    for clave, kw in (("x2", {"unidades": "1", "monto": "1"}), ("x3", {}), ("x4", {"monto": "0"})):
        with pytest.raises(ErrorNegocio) as e:
            _rescatar(s, u, clave, **kw)
        assert e.value.codigo == "RESCATE_INVALIDO"
    with pytest.raises(ErrorNegocio) as e:
        _rescatar(s, u, "x5", unidades="1", token_destino=None)
    assert e.value.codigo == "RESCATE_INVALIDO"
    assert s.rescates == {}


def test_rs04_rescatar_todo_por_monto_no_falla_por_redondeo(con_unidades):
    s, u = con_unidades
    disponibles = s.unidades_disponibles(u.id, "rf_usd")
    valor = s._fideicomiso("rf_usd")["valor_unidad"]
    monto = (disponibles * valor).quantize(Decimal("0.01"))
    r = _rescatar(s, u, monto=str(monto))
    assert Decimal(r["unidades"]) == disponibles
    assert s.unidades_disponibles(u.id, "rf_usd") == 0
    assert all(f["fideicomiso_id"] != "rf_usd" for f in s.portafolio(u.id)["fideicomisos"])


def test_rs05_exige_kyc_aprobado():
    s = InvierteYa()
    u = s.registrar("Sin KYC (sintético)", "sinkyc@example.com")
    with pytest.raises(ErrorNegocio) as e:
        _rescatar(s, u, unidades="1")
    assert e.value.codigo.startswith("KYC_")


def test_rs06_liquidacion_en_dias_habiles():
    viernes = date(2026, 12, 18)
    assert rescate_mod.fecha_liquidacion(viernes, 1) == date(2026, 12, 21)      # lunes
    assert rescate_mod.fecha_liquidacion(viernes, 3) == date(2026, 12, 23)
    assert rescate_mod.dias_habiles("T+2") == 2


def test_rs07_cierre_vende_concilia_y_liquida_en_t_mas_n(con_unidades):
    s, u = con_unidades
    hoy = date.today()
    r = _rescatar(s, u, unidades="20")
    c = s.cerrar_dia(hoy)
    assert c["conciliado"] is True, c["excepciones"]
    assert c["rescates_por_fideicomiso"] == {"rf_usd": r["monto_centavos"]}
    assert c["ordenes_venta"] and all(o["tipo"] == "VENTA" for o in c["ordenes_venta"])
    assert -sum(o["monto_centavos"] for o in c["ordenes_venta"]) <= r["monto_centavos"]
    assert s.rescates[r["id"]]["estado"] == "VENTA_EJECUTADA"
    assert c["rescates_por_pagar_centavos"] == r["monto_centavos"]
    # Día de liquidación (T+n hábiles): se paga al usuario
    liquida = date.fromisoformat(r["fecha_liquidacion"])
    dia, ultimo = hoy, None
    while dia < liquida:
        dia += timedelta(days=1)
        ultimo = s.cerrar_dia(dia)
        assert ultimo["conciliado"] is True, ultimo["excepciones"]
    assert ultimo["rescates_liquidados"] == [r["id"]] and ultimo["rescates_por_pagar_centavos"] == 0
    assert s.rescates[r["id"]]["estado"] == "LIQUIDADO"
    assert s.fideicomiso.pagos_rescates[0]["monto_centavos"] == r["monto_centavos"]


def test_rs08_rescate_pasa_por_monitoreo_aml(con_unidades):
    s, u = con_unidades
    r = _rescatar(s, u, unidades="10")
    ops = s.aml.operaciones.get(u.id, [])
    assert any(o["id"] == r["id"] and o["tipo"] == "RESCATE" for o in ops)
    assert "token_destino" not in r and len(r["token_destino_huella"]) >= 16


# ================================================================== autenticación y API
def _cliente():
    import app.main as m
    m.servicio = InvierteYa()
    m.bitacora.reiniciar()

    def llamar(metodo, ruta, cuerpo=None, token="operador-demo", extra=None):
        h = {**({"Authorization": f"Bearer {token}"} if token else {}), **(extra or {})}
        return asyncio.run(_asgi(m.app, metodo, ruta, cuerpo, h))
    return m, llamar


def _usuario_api(llamar, nombre, email):
    est, _, u = llamar("POST", "/v1/usuarios", {"nombre": nombre, "email": email}, token=None)
    assert est == 201 and u["token_acceso"].startswith("utk_")
    return u["usuario_id"], u["token_acceso"]


def test_au01_registro_publico_emite_token_y_solo_guarda_hash():
    m, llamar = _cliente()
    uid, tok = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    guardado = m.servicio.tokens._por_hash
    assert tok not in guardado and len(next(iter(guardado))) == 64 and guardado[next(iter(guardado))] == uid
    est, _, err = llamar("GET", f"/v1/usuarios/{uid}/portafolio", token=None)
    assert est == 401 and err["codigo"] == "TOKEN_INVALIDO"
    est, _, err = llamar("GET", f"/v1/usuarios/{uid}/portafolio", token="utk_inventado")
    assert est == 401 and err["codigo"] == "TOKEN_INVALIDO"


def test_au02_bola_un_usuario_no_lee_datos_de_otro():
    _, llamar = _cliente()
    a, tok_a = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    b, _ = _usuario_api(llamar, "Beto (sintético)", "beto@example.com")
    assert llamar("GET", f"/v1/usuarios/{a}/datos-personales", token=tok_a)[0] == 200
    for metodo, ruta in (("GET", f"/v1/usuarios/{b}/datos-personales"),
                         ("GET", f"/v1/usuarios/{b}/datos-personales/exportar"),
                         ("DELETE", f"/v1/usuarios/{b}/datos-personales"),
                         ("GET", f"/v1/usuarios/{b}/portafolio"),
                         ("GET", f"/v1/usuarios/{b}/rescates"),
                         ("GET", f"/v1/fideicomisos?usuario_id={b}")):
        est, _, err = llamar(metodo, ruta, token=tok_a)
        assert est == 403 and err["codigo"] == "ACCESO_DENEGADO", ruta


def test_au03_usuario_no_entra_a_rutas_de_operador():
    _, llamar = _cliente()
    _, tok = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    for metodo, ruta in (("GET", "/v1/operaciones/auditoria"), ("GET", "/v1/cumplimiento/alertas"),
                         ("POST", "/v1/operaciones/cierre"), ("POST", "/v1/demo/reiniciar"),
                         ("GET", "/v1/fiduciario/informe-agregado")):
        est, _, err = llamar(metodo, ruta, token=tok)
        assert est == 403 and err["codigo"] == "ACCESO_DENEGADO", ruta


def test_au04_operador_ve_datos_enmascarados_y_queda_auditado():
    _, llamar = _cliente()
    uid, _ = _usuario_api(llamar, "Ana (sintética)", "ana.perez@example.com")
    est, _, d = llamar("GET", f"/v1/usuarios/{uid}/datos-personales")
    assert est == 200 and d["datos_identificacion"]["email"] != "ana.perez@example.com"
    _, _, aud = llamar("GET", f"/v1/operaciones/auditoria?usuario_id={uid}")
    assert "ACCESO_OPERADOR_DATOS" in [r["operacion"] for r in aud["registros"]]


def test_au05_demo_token_solo_en_modo_demo_y_supresion_revoca(monkeypatch):
    _, llamar = _cliente()
    uid, tok = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    assert llamar("GET", "/v1/cumplimiento/metricas", token="demo-token")[0] == 200
    monkeypatch.setenv("INVIERTEYA_MODO_DEMO", "0")
    assert llamar("GET", "/v1/cumplimiento/metricas", token="demo-token")[0] == 401
    monkeypatch.delenv("INVIERTEYA_MODO_DEMO")
    assert llamar("DELETE", f"/v1/usuarios/{uid}/datos-personales", token=tok)[0] == 200
    est, _, err = llamar("GET", f"/v1/usuarios/{uid}/datos-personales", token=tok)
    assert est == 401 and err["codigo"] == "TOKEN_INVALIDO"


def test_au06_api_rescate_con_idempotencia_bola_y_auditoria():
    m, llamar = _cliente()
    uid, tok = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    otro, tok_otro = _usuario_api(llamar, "Beto (sintético)", "beto@example.com")
    llamar("POST", f"/v1/usuarios/{uid}/kyc", {"edad": 30}, token=tok)
    llamar("POST", f"/v1/usuarios/{uid}/perfil", {"tanda": 1, **MODERADO_S3}, token=tok)
    llamar("POST", f"/v1/usuarios/{uid}/adhesion", {"acepta": True, "fideicomiso_id": "liq_usd"}, token=tok)
    _, _, t = llamar("POST", "/pasarela/v1/tokens", {"pan": TARJETA}, token=None)
    llamar("POST", "/v1/demo/forzar-escenario?escenarios=APROBADA&reemplazar=true")
    est, _, a = llamar("POST", "/v1/aportes", {"usuario_id": uid, "monto": 40, "token_tarjeta": t["token"],
                                               "medio_pago": "TARJETA",
                                               "distribucion": [{"fideicomiso_id": "liq_usd", "porcentaje": 100}]},
                       token=tok, extra={"Idempotency-Key": "ap-api"})
    assert est == 201, a
    cuerpo = {"usuario_id": uid, "fideicomiso_id": "liq_usd", "unidades": "5",
              "destino": {"tipo": "PAGO_MOVIL", "token_destino": PM_DESTINO}}
    assert llamar("POST", "/v1/rescates", cuerpo, token=tok)[0] == 422            # falta Idempotency-Key
    est, _, err = llamar("POST", "/v1/rescates", cuerpo, token=tok_otro, extra={"Idempotency-Key": "r1"})
    assert est == 403 and err["codigo"] == "ACCESO_DENEGADO"
    est, _, r = llamar("POST", "/v1/rescates", cuerpo, token=tok, extra={"Idempotency-Key": "r1"})
    assert est == 201 and r["estado"] == "SOLICITADO" and r["dias_liquidacion"] == "T+1"
    est, _, r2 = llamar("POST", "/v1/rescates", cuerpo, token=tok, extra={"Idempotency-Key": "r1"})
    assert r2["duplicado"] is True and r2["id"] == r["id"]
    est, _, lista = llamar("GET", f"/v1/usuarios/{uid}/rescates", token=tok)
    assert est == 200 and [x["id"] for x in lista] == [r["id"]]
    est, _, err = llamar("POST", "/v1/rescates", {**cuerpo, "unidades": "99999"}, token=tok,
                         extra={"Idempotency-Key": "r2"})
    assert est == 422 and err["codigo"] == "UNIDADES_INSUFICIENTES"
    _, _, aud = llamar("GET", f"/v1/operaciones/auditoria?usuario_id={uid}")
    assert aud["integra"] is True and "RESCATE:OK" in [x["operacion"] for x in aud["registros"]]
