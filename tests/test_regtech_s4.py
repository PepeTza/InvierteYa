"""Casos de prueba de la Sesión 4 · Track 1 (RegTech: KYC verificable, monitoreo AML y habeas data).

RT-01 a RT-24. Ejecutar:  python -m pytest -v tests/test_regtech_s4.py
Todo con datos sintéticos (contrato S4 §4.2: cédulas de demo).
"""
import asyncio
import json
from datetime import date, datetime, timedelta

import pytest

from app.core import aml, kyc
from app.core.perfil import Cuestionario
from app.core.servicio import ErrorNegocio, InvierteYa
from ia import predictor_aml
from tests.test_catalogo_s3 import MODERADO_S3, TARJETA, _asgi

HOY = date(2026, 12, 15)


def onboarding(s: InvierteYa, cedula="V-12345678", nacimiento="2002-03-15", selfie="sel_demo_ok"):
    u = s.registrar("Ana (sintética)", "ana@example.com")
    s.verificar_kyc(u.id, cedula, nacimiento, selfie, hoy=HOY)
    return u


def listo_para_aportar(s: InvierteYa, **kw):
    u = onboarding(s, **kw)
    s.evaluar_perfil_s3(u.id, dict(MODERADO_S3))
    s.firmar_adhesion(u.id, True)
    return u


# ============================================================= KYC verificable (S3-2)
def test_rt01_kyc_limpio_verifica_contra_5_fuentes_y_decide_el_banco():
    s = InvierteYa()
    u = s.registrar("Ana", "ana@example.com")
    r = s.verificar_kyc(u.id, "V-12345678", "2002-03-15", "sel_demo_ok", hoy=HOY)
    assert r["kyc"] == "APROBADO" and r["kyc_aprobado"] is True
    assert r["edad_kyc"] == 24                                  # la edad sale del SAIME, no se pregunta
    fuentes = [v["fuente"] for v in r["verificado_contra"]]
    assert any("SAIME" in f for f in fuentes) and any("ONU" in f for f in fuentes)
    assert any("OFAC" in f for f in fuentes) and any("PEP" in f for f in fuentes)
    assert any("biometría" in f for f in fuentes)
    assert r["decision_por"] == "BANCO_FIDUCIARIO" and r["recomendado_por"].startswith("Proveedor KYC")
    assert r["nivel_riesgo_lcft"] == "BAJO" and r["proximo_cribado"] == "2027-01-14"


@pytest.mark.parametrize("cedula,selfie,estado,nivel", [
    ("V-00000001", "sel_demo_ok", "RECHAZADO", "ALTO"),          # lista ONU (y OFAC)
    ("V-99999999", "sel_demo_ok", "RECHAZADO", "BAJO"),          # no existe en SAIME
    ("V-12345678", "sel_demo_falla", "RECHAZADO", "BAJO"),       # prueba de vida fallida
    ("V-00000002", "sel_demo_ok", "REVISION_MANUAL", "MEDIO"),   # PEP
    ("V-12345678", "sel_demo_dudosa", "REVISION_MANUAL", "MEDIO"),  # biometría 0,72
])
def test_rt02_kyc_estados_segun_fuente(cedula, selfie, estado, nivel):
    s = InvierteYa()
    u = s.registrar("Ana", "ana@example.com")
    r = s.verificar_kyc(u.id, cedula, "1990-01-01", selfie, hoy=HOY)
    assert r["kyc"] == estado and r["nivel_riesgo_lcft"] == nivel and r["motivos"]
    assert r["kyc_aprobado"] is False


def test_rt03_kyc_formato_invalido_y_menor_de_edad():
    s = InvierteYa()
    u = s.registrar("Ana", "ana@example.com")
    with pytest.raises(ErrorNegocio) as e:
        s.verificar_kyc(u.id, "12345678", "1990-01-01", None, hoy=HOY)
    assert e.value.codigo == "IDENTIDAD_NO_VERIFICADA"
    r = s.verificar_kyc(u.id, "V-12345678", "2010-01-01", None, hoy=HOY)
    assert r["kyc"] == "RECHAZADO" and any("18" in m for m in r["motivos"])


def test_rt04_kyc_compatible_s3_y_cedula_cifrada():
    s = InvierteYa()
    u = s.registrar("Ana", "ana@example.com")
    r = s.aprobar_kyc(u.id, edad=30)
    assert r["kyc"] == "APROBADO" and r["edad_kyc"] == 30
    sobre = json.dumps(u.pii)
    cedula = s._leer_pii(u)["cedula"]
    assert kyc.PATRON_CEDULA.match(cedula) and cedula not in sobre       # en reposo va cifrada


def test_rt05_kyc_en_revision_bloquea_aportar_hasta_decision_humana():
    s = InvierteYa()
    u = onboarding(s, cedula="V-00000002")                     # PEP
    with pytest.raises(ErrorNegocio) as e:
        s.firmar_adhesion(u.id, True)
    assert e.value.codigo == "KYC_EN_REVISION"
    with pytest.raises(ErrorNegocio) as e:
        s.decidir_kyc(u.id, "APROBAR", "corto")
    assert e.value.codigo == "MOTIVO_REQUERIDO"
    r = s.decidir_kyc(u.id, "APROBAR", "PEP de bajo nivel; debida diligencia reforzada completada")
    assert r["kyc"] == "APROBADO" and r["decision_por"] == "OFICIAL_CUMPLIMIENTO_BANCO"
    with pytest.raises(ErrorNegocio) as e:
        s.decidir_kyc(u.id, "RECHAZAR", "ya no está en revisión, no aplica")
    assert e.value.codigo == "KYC_NO_EN_REVISION"


def test_rt06_kyc_rechazado_no_puede_invertir():
    s = InvierteYa()
    u = onboarding(s, cedula="V-00000001")
    with pytest.raises(ErrorNegocio) as e:
        s.firmar_adhesion(u.id, True)
    assert e.value.codigo == "KYC_RECHAZADO"


def test_rt07_rescreening_coincidencia_nueva_pasa_a_revision_y_alerta_sin_congelar():
    s = InvierteYa()
    limpio = onboarding(s, cedula="V-11111111")
    sancionado = onboarding(s, cedula="V-22222222")
    r = s.rescreening(hoy=HOY)
    assert r["usuarios_revisados"] == 2 and r["nuevas_coincidencias"] == 0
    s.listas.agregar("onu", "V-22222222", HOY)                  # la lista ONU se actualiza
    r = s.rescreening(hoy=HOY)
    assert r["nuevas_coincidencias"] == 1 and r["pasaron_a_revision"] == [sancionado.id]
    assert sancionado.kyc_estado == "REVISION_MANUAL" and limpio.kyc_estado == "APROBADO"
    alerta = s.alertas_aml("PENDIENTE")[0]
    assert alerta["tipologias"][0]["codigo"] == "LISTA" and alerta["nivel"] == "ALTO"


# ============================================================= Monitoreo AML con IA
def test_rt08_aporte_normal_no_genera_alerta_y_no_expone_aml_al_usuario():
    s = InvierteYa()
    u = listo_para_aportar(s)
    s.pasarela.forzar("APROBADA")
    a = s.crear_aporte(u.id, 2000, s.pasarela.tokenizar(TARJETA), "n1")
    assert a["estado"] == "ASIGNADO"
    assert not any("aml" in k or "alerta" in k for k in a)      # prohibición de revelación
    assert s.alertas_aml() == [] and s.aml.evaluadas == 1


def test_rt09_fraccionamiento_crea_alerta_explicable_con_seudonimo():
    s = InvierteYa()
    u = listo_para_aportar(s)
    r = s.simular_actividad_sospechosa(u.id, "FRACCIONAMIENTO")
    alerta = s.aml.alertas[r["alerta_id"]]
    assert "FRACCIONAMIENTO" in [t["codigo"] for t in alerta["tipologias"]]
    assert alerta["score"] >= aml.UMBRAL_ALTO and alerta["nivel"] == "ALTO"
    assert alerta["accion_permitida"] == "SOLO_ALERTAR" and alerta["explicacion"]
    assert alerta["seudonimo"].startswith("seu_") and "Ana" not in json.dumps(alerta)
    assert len(alerta["operaciones"]) >= 4


@pytest.mark.parametrize("tipologia", ["VELOCIDAD", "PASS_THROUGH", "MULTIPLES_MEDIOS", "INCOHERENTE_PERFIL"])
def test_rt10_cada_tipologia_de_demo_dispara_su_regla(tipologia):
    s = InvierteYa()
    u = listo_para_aportar(s)
    r = s.simular_actividad_sospechosa(u.id, tipologia)
    assert tipologia in [t["codigo"] for t in s.aml.alertas[r["alerta_id"]]["tipologias"]]


def test_rt11_una_sola_alerta_abierta_por_usuario():
    s = InvierteYa()
    u = listo_para_aportar(s)
    s.simular_actividad_sospechosa(u.id, "FRACCIONAMIENTO")
    s.simular_actividad_sospechosa(u.id, "MULTIPLES_MEDIOS")
    pendientes = s.alertas_aml("PENDIENTE")
    assert len(pendientes) == 1
    assert {"FRACCIONAMIENTO", "MULTIPLES_MEDIOS"} <= {t["codigo"] for t in pendientes[0]["tipologias"]}


def test_rt12_escalar_genera_borrador_de_reporte_para_el_sujeto_obligado():
    s = InvierteYa()
    u = listo_para_aportar(s)
    alerta_id = s.simular_actividad_sospechosa(u.id, "PASS_THROUGH")["alerta_id"]
    with pytest.raises(ErrorNegocio) as e:
        s.decidir_alerta(alerta_id, "ESCALAR", "breve")
    assert e.value.codigo == "MOTIVO_REQUERIDO"
    r = s.decidir_alerta(alerta_id, "ESCALAR", "Aporte y rescate en 48 h sin justificación")
    assert r["estado"] == "ESCALADA" and r["reporte_id"]
    rep = s.reporte_sospechoso(r["reporte_id"])
    assert rep["estado"] == "BORRADOR_PARA_SUJETO_OBLIGADO" and "UNIF" in rep["destinatario"]
    assert len(rep["hash_reporte"]) == 64 and "PASS_THROUGH" in rep["tipologias"]
    assert {o["tipo"] for o in rep["operaciones"]} == {"APORTE", "RESCATE"}
    with pytest.raises(ErrorNegocio) as e:
        s.decidir_alerta(alerta_id, "DESCARTAR", "intento de cambiar una decisión tomada")
    assert e.value.codigo == "ALERTA_YA_RESUELTA"


def test_rt13_descartar_no_genera_reporte_y_alerta_inexistente():
    s = InvierteYa()
    u = listo_para_aportar(s)
    alerta_id = s.simular_actividad_sospechosa(u.id, "VELOCIDAD")["alerta_id"]
    r = s.decidir_alerta(alerta_id, "DESCARTAR", "Cliente explicó aportes de una tanda familiar")
    assert r["estado"] == "DESCARTADA" and r["reporte_id"] is None and s.aml.reportes == {}
    with pytest.raises(ErrorNegocio) as e:
        s.decidir_alerta("alr_nada", "DESCARTAR", "no existe esta alerta")
    assert e.value.codigo == "ALERTA_NO_EXISTE"


def test_rt14_pep_aprobado_alerta_en_su_primera_operacion_sin_bloquearla():
    s = InvierteYa()
    u = onboarding(s, cedula="V-00000002")
    s.decidir_kyc(u.id, "APROBAR", "Debida diligencia reforzada completada")
    s.evaluar_perfil_s3(u.id, dict(MODERADO_S3))
    s.firmar_adhesion(u.id, True)
    s.pasarela.forzar("APROBADA")
    a = s.crear_aporte(u.id, 2000, s.pasarela.tokenizar(TARJETA), "pep1")
    assert a["estado"] == "ASIGNADO"                              # la IA nunca bloquea
    assert [t["codigo"] for t in s.alertas_aml()[0]["tipologias"]] == ["PEP"]


def test_rt15_reglas_pass_through_con_rescate_de_track2():
    s = InvierteYa()
    u = listo_para_aportar(s)
    t0 = datetime(2026, 12, 10, 10)
    assert s.monitorear_operacion(u.id, "APORTE", 200, t0, "apt_x", token="tok") is None
    alerta = s.monitorear_operacion(u.id, "RESCATE", 180, t0 + timedelta(hours=30), "rsc_x")
    assert alerta and [t["codigo"] for t in alerta["tipologias"]] == ["PASS_THROUGH"]
    assert alerta["operaciones"] == ["apt_x", "rsc_x"]
    # Rescate de la misma proporción pero semanas después: no es pass-through
    s2 = InvierteYa()
    u2 = listo_para_aportar(s2)
    s2.monitorear_operacion(u2.id, "APORTE", 50, t0, "apt_y", token="tok")
    assert s2.monitorear_operacion(u2.id, "RESCATE", 45, t0 + timedelta(days=30), "rsc_y") is None


def test_rt16_regla_incoherente_tiene_piso_en_dolares_mitigacion_de_sesgo():
    v = {"cerca_umbral_24h": 0, "ops_24h": 1, "es_rescate": 0.0, "rescate_vs_aportes_72h": 0.0,
         "medios_30d": 1, "aportes_30d_vs_ahorro": 6.0, "aportes_30d_usd": 120.0}
    assert aml.evaluar_reglas(v, es_pep=False, primera_operacion=False) == []      # $120: no material
    v["aportes_30d_usd"] = 600.0
    assert [t["codigo"] for t in aml.evaluar_reglas(v, False, False)] == ["INCOHERENTE_PERFIL"]


def test_rt17_metricas_del_modelo_cumplen_metas_y_sesgo_acotado():
    m = json.loads(aml.RUTA_METRICAS.read_text(encoding="utf-8"))
    c = m["combinado"]
    assert m["datos"].startswith("100% sintéticos")
    assert c["recall"] >= 0.80 and c["tasa_falsos_positivos"] <= 0.05
    assert c["auc"] >= m["reglas"]["auc"]                         # el modelo suma en el ranking
    fpr = m["sesgo_combinado"]["fpr_por_rango_ahorro"]
    assert fpr["1"] <= 0.05                                       # la mitigación quitó el sesgo contra quien ahorra poco
    assert predictor_aml.disponible() and set(predictor_aml.VARIABLES) <= set(
        predictor_aml.caracteristicas({"tipo": "APORTE", "monto_usd": 10, "momento": datetime(2026, 1, 1),
                                       "token_hash": None}, [], 1))


# ============================================================= Habeas data (S3-3)
def test_rt18_rectificacion_recifra_y_no_guarda_el_valor_anterior():
    s = InvierteYa()
    u = onboarding(s)
    sobre_antes = dict(u.pii)
    d = s.rectificar_datos(u.id, email="ana.nueva@example.com")
    assert d["datos_identificacion"]["email"] == "ana.nueva@example.com"
    assert u.pii != sobre_antes
    assert d["historial_rectificaciones"][0]["campo"] == "email"
    assert "ana@example.com" not in json.dumps(d["historial_rectificaciones"])
    with pytest.raises(ErrorNegocio) as e:
        s.rectificar_datos(u.id)
    assert e.value.codigo == "SIN_CAMBIOS"


def test_rt19_acceso_registra_quien_consulto_y_enmascara_fuera_del_titular():
    s = InvierteYa()
    u = onboarding(s)
    titular = s.datos_personales(u.id)
    assert titular["datos_identificacion"]["cedula"] == "V-12345678"
    op = s.datos_personales(u.id, quien="operador")
    assert op["datos_identificacion"]["cedula"] == "V-****5678"
    assert op["datos_identificacion"]["email"] == "a***@example.com"
    assert [a["quien"] for a in op["accesos"]] == ["titular", "operador"]
    assert op["accesos"][-1]["motivo"] == "ACCESO_OPERADOR_DATOS"
    assert op["retencion"] and op["politica_privacidad"]["version"] == "2026.12-S4"
    assert op["kyc"]["decision_por"] == "BANCO_FIDUCIARIO"


def test_rt20_exportacion_incluye_aportes():
    s = InvierteYa()
    u = listo_para_aportar(s)
    s.pasarela.forzar("APROBADA")
    s.crear_aporte(u.id, 2000, s.pasarela.tokenizar(TARJETA), "e1")
    x = s.exportar_datos(u.id)
    assert x["titular"]["usuario_id"] == u.id and len(x["detalle_aportes"]) == 1
    assert x["detalle_aportes"][0]["monto"] == "20.00" and x["detalle_rescates"] == []
    assert u.accesos[-1]["motivo"] == "EXPORTACION_DATOS_PERSONALES"


def test_rt21_politica_versionada_en_consentimiento():
    s = InvierteYa()
    u = onboarding(s)
    assert u.politica_aceptada["version"] == "2026.12-S4"
    with pytest.raises(ErrorNegocio) as e:
        s.actualizar_consentimiento(u.id, informes_agregados=True, version_politica="2020.01")
    assert e.value.codigo == "POLITICA_DESACTUALIZADA"
    r = s.actualizar_consentimiento(u.id, informes_agregados=True, version_politica="2026.12-S4")
    assert r["politica_privacidad"]["version"] == "2026.12-S4"


def test_rt22_supresion_conserva_la_identificacion_kyc_cifrada():
    s = InvierteYa()
    u = onboarding(s)
    r = s.suprimir_datos(u.id)
    assert any("KYC" in c for c in r["conservado"])
    pii = s._leer_pii(u)
    assert pii["email"] is None and pii["cedula"] == "V-12345678"


# ============================================================= API HTTP
def _cliente():
    import app.main as m
    m.servicio = InvierteYa()
    m.bitacora.reiniciar()
    auth = {"Authorization": "Bearer demo-token"}

    def llamar(metodo, ruta, cuerpo=None, extra=None, con_token=True):
        h = {**(auth if con_token else {}), **(extra or {})}
        return asyncio.run(_asgi(m.app, metodo, ruta, cuerpo, h))
    return m, llamar


def test_rt23_api_kyc_cumplimiento_y_auditoria():
    m, llamar = _cliente()
    _, _, u = llamar("POST", "/v1/usuarios", {"nombre": "Pepe (sintético)", "email": "pepe@example.com"})
    uid = u["usuario_id"]
    est, _, err = llamar("POST", f"/v1/usuarios/{uid}/kyc", {"cedula": "123", "fecha_nacimiento": "1990-01-01"})
    assert est == 422 and err["codigo"] == "IDENTIDAD_NO_VERIFICADA"
    est, _, k = llamar("POST", f"/v1/usuarios/{uid}/kyc",
                       {"cedula": "V-00000002", "fecha_nacimiento": "1985-06-01", "selfie_token": "sel_demo_ok"})
    assert est == 200 and k["kyc"] == "REVISION_MANUAL" and len(k["verificado_contra"]) == 5
    est, _, k = llamar("POST", f"/v1/cumplimiento/kyc/{uid}/decision",
                       {"decision": "APROBAR", "motivo": "Debida diligencia reforzada completada"})
    assert est == 200 and k["decision_por"] == "OFICIAL_CUMPLIMIENTO_BANCO"
    llamar("POST", f"/v1/usuarios/{uid}/perfil", {"tanda": 1, **MODERADO_S3})
    est, _, sim = llamar("POST", f"/v1/demo/actividad-sospechosa?usuario_id={uid}&tipologia=FRACCIONAMIENTO")
    assert est == 200 and sim["alerta_id"]
    est, _, alertas = llamar("GET", "/v1/cumplimiento/alertas?estado=PENDIENTE")
    assert est == 200 and alertas[0]["alerta_id"] == sim["alerta_id"]
    est, _, d = llamar("PATCH", f"/v1/cumplimiento/alertas/{sim['alerta_id']}",
                       {"decision": "ESCALAR", "motivo": "Fraccionamiento sin justificación de ingresos"})
    assert est == 200 and d["estado"] == "ESCALADA"
    est, _, rep = llamar("GET", f"/v1/cumplimiento/reportes/{d['reporte_id']}")
    assert est == 200 and rep["estado"] == "BORRADOR_PARA_SUJETO_OBLIGADO"
    assert llamar("GET", "/v1/cumplimiento/reportes/ras_nada")[0] == 404
    assert llamar("PATCH", "/v1/cumplimiento/alertas/alr_nada",
                  {"decision": "DESCARTAR", "motivo": "no existe esta alerta"})[0] == 404
    est, _, met = llamar("GET", "/v1/cumplimiento/metricas")
    assert est == 200 and met["modelo_disponible"] and met["alertas_por_estado"] == {"ESCALADA": 1}
    est, _, rs = llamar("POST", f"/v1/operaciones/rescreening?demo_usuario_id={uid}")
    assert est == 200 and rs["pasaron_a_revision"] == [uid]
    _, _, aud = llamar("GET", "/v1/operaciones/auditoria?limite=100")
    ops = [r["operacion"] for r in aud["registros"]]
    assert aud["integra"] is True
    for esperado in ("VERIFICACION_KYC:REVISION_MANUAL", "DECISION_KYC:APROBAR", "DECISION_ALERTA_AML:ESCALAR",
                     "RESCREENING_LISTAS"):
        assert esperado in ops


def test_rt24_api_habeas_data_y_politica_publica():
    m, llamar = _cliente()
    est, _, pol = llamar("GET", "/v1/privacidad/politica", con_token=False)
    assert est == 200 and pol["version"] == "2026.12-S4"
    _, _, u = llamar("POST", "/v1/usuarios", {"nombre": "Luisa (sintética)", "email": "luisa@example.com"})
    uid, yo = u["usuario_id"], {"Authorization": f"Bearer {u['token_acceso']}"}   # token del titular (S4)
    llamar("POST", f"/v1/usuarios/{uid}/kyc", {"edad": 28}, extra=yo)
    est, _, d = llamar("PATCH", f"/v1/usuarios/{uid}/datos-personales", {"email": "no-es-un-email"}, extra=yo)
    assert est == 422
    est, _, d = llamar("PATCH", f"/v1/usuarios/{uid}/datos-personales", {"email": "luisa.p@example.com"}, extra=yo)
    assert est == 200 and d["datos_identificacion"]["email"] == "luisa.p@example.com"
    est, h, x = llamar("GET", f"/v1/usuarios/{uid}/datos-personales/exportar", extra=yo)
    assert est == 200 and "attachment" in h["content-disposition"] and x["titular"]["usuario_id"] == uid
    est, _, d = llamar("GET", f"/v1/usuarios/{uid}/datos-personales", extra=yo)
    assert est == 200 and len(d["accesos"]) == 3 and d["kyc"]["estado"] == "APROBADO"
    _, _, aud = llamar("GET", f"/v1/operaciones/auditoria?usuario_id={uid}")
    ops = [r["operacion"] for r in aud["registros"]]
    assert {"RECTIFICACION_DATOS", "EXPORTACION_DATOS_PERSONALES", "CONSULTA_DATOS_PERSONALES"} <= set(ops)
