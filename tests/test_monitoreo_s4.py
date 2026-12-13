"""Sesión 4 · Track 4: monitoreo de modelos (PSI y desempeño) y salud del servicio. MO-01..MO-06."""
from __future__ import annotations

import numpy as np
import pytest

from ia import monitoreo_modelos as mon
from tests.test_rescate_auth_s4 import _cliente, _usuario_api


def test_mo01_psi_cero_si_igual_y_alto_si_desplazado():
    rng = np.random.default_rng(7)
    ref = rng.normal(100, 15, 5000)
    assert mon.psi(ref, rng.normal(100, 15, 3000)) < 0.1             # misma distribución: estable
    assert mon.psi(ref, rng.normal(130, 15, 3000)) > mon.PSI_ALERTA   # desplazada: drift


def test_mo02_los_4_modelos_estables_en_la_ventana_actual():
    r = mon.monitorear()
    assert [m["modelo"] for m in r["modelos"]] == ["perfil", "abandono", "flujos", "aml"]
    for m in r["modelos"]:
        assert m["estado"] == "OK", m
        assert m["psi_max"] is not None and m["psi_max"] <= mon.PSI_ALERTA
    assert r["umbrales"]["psi_alerta"] == 0.2


@pytest.mark.parametrize("modelo", ["perfil", "abandono", "flujos", "aml"])
def test_mo03_simular_drift_dispara_alerta_solo_en_ese_modelo(modelo):
    r = mon.monitorear(simular_drift=modelo)
    estados = {m["modelo"]: m["estado"] for m in r["modelos"]}
    assert estados[modelo] == "ALERTA_DRIFT"
    assert all(e == "OK" for k, e in estados.items() if k != modelo)


def test_mo04_caida_de_desempeno_pide_revision():
    base = {"psi_max": 0.01, "metrica": "auc_roc", "base": 0.87}
    assert mon._estado({**base, "valor": 0.85}) == "OK"
    assert mon._estado({**base, "valor": 0.80}) == "REVISION_DESEMPENO"
    assert mon._estado({"psi_max": 0.01, "metrica": "mape_pct", "base": 6.2, "valor": 9.0}) == "REVISION_DESEMPENO"
    with pytest.raises(ValueError):
        mon.monitorear(simular_drift="otro")


def test_mo05_salud_sin_token_y_listo_detecta_bitacora_alterada():
    from dataclasses import replace
    m, llamar = _cliente()
    est, _, v = llamar("GET", "/salud", token=None)
    assert est == 200 and v == {"estado": "ok", "version": "0.4.0"}
    uid, _ = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    llamar("GET", f"/v1/usuarios/{uid}/datos-personales")              # deja un registro en la bitácora
    est, _, l = llamar("GET", "/salud/listo", token=None)
    assert est == 200 and l["listo"] is True
    assert l["componentes"] == {"modelos": "ok", "catalogo": "ok", "kms": "ok", "bitacora_integra": True}
    regs = m.bitacora._registros
    regs[0] = replace(regs[0], operacion="ALTERADO")
    est, _, l = llamar("GET", "/salud/listo", token=None)
    assert est == 503 and l["listo"] is False and l["componentes"]["bitacora_integra"] is False


def test_mo06_api_monitoreo_solo_operador():
    _, llamar = _cliente()
    _, tok = _usuario_api(llamar, "Ana (sintética)", "ana@example.com")
    assert llamar("GET", "/v1/operaciones/monitoreo-modelos", token=tok)[0] == 403
    est, _, r = llamar("GET", "/v1/operaciones/monitoreo-modelos?simular_drift=abandono")
    assert est == 200 and {m["modelo"]: m["estado"] for m in r["modelos"]}["abandono"] == "ALERTA_DRIFT"
    assert r["simulado"] == "abandono"
