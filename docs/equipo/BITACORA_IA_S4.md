# Bitácora de uso de IA · Sesión 4 · Equipo D (InvierteYa)

> **Regla de la cátedra:** declarar toda herramienta de IA utilizada, validar datos y cifras contra fuentes primarias o contra la ejecución real del código, trabajar solo con datos sintéticos y pasar el código generado por SAST/SCA antes de integrarlo. El uso de IA no declarado penaliza el 50% del entregable técnico.
>
> **Cada integrante agrega sus filas el mismo día en que usa IA.** Esta bitácora se consolida con las de S1 a S3 en `S4_EquipoD_Bitacora.pdf`.

## 1. Registro de usos de IA (Sesión 4)

| Fecha | Integrante | Herramienta | Propósito | Prompt resumido | Qué usaron del resultado | Cómo lo validaron |
|---|---|---|---|---|---|---|
| 12-dic-2026 | Jesús Sayago | Claude Code (Claude) | Plan de la Sesión 4 y contrato de API | "Revisa la carpeta docs y arma el plan para desarrollar la sesión 4 con los entregables", con el PDF de instrucciones y la retroalimentación de la S3 | `docs/equipo/PLAN_TRABAJO_S4.md` y `docs/equipo/CONTRATO_API_S4.md` (tracks, rotación de roles, calendario, respuesta a la retroalimentación) | Contraste con la rúbrica S4 del PDF del curso y con el código real: se verificó que el CI no tiene `schedule`, que el KYC aprobaba siempre y que el `demo-token` permite BOLA. Los datos normativos quedaron marcados **[verificar]** en el plan §7 |
| 13-dic-2026 | Jesús Sayago | Claude Code (Claude) | KYC verificable (Track 1) | "Implementa el KYC contra SAIME, biometría y listas ONU/OFAC/PEP simuladas, con decisión del banco fiduciario, según el contrato S4 §4" | `app/core/kyc.py` y los cambios en `app/core/servicio.py` | Pruebas RT-01 a RT-07 en verde; regresión de las 64 pruebas S2-S3 en verde; Bandit sin hallazgos de severidad media o alta |
| 13-dic-2026 | Jesús Sayago | Claude Code (Claude) | Dataset sintético y modelo AML | "Genera transacciones sintéticas con tipologías inyectadas, entrena un Isolation Forest con split temporal y compáralo con las reglas" | `ia/generar_dataset_aml.py`, `ia/entrenar_aml.py`, `ia/predictor_aml.py`, `docs/ia/metricas_aml.json` y gráfico | Métricas **calculadas ejecutando scikit-learn**, no tomadas de la IA. Se detectó un sesgo (FPR 6,4% en ahorro bajo) y se mitigó con un piso de $150 (FPR 0,8%). Se declara que el piso se eligió mirando el periodo de prueba (`GOBERNANZA_IA.md` §3.2) |
| 13-dic-2026 | Jesús Sayago | Claude Code (Claude) | Motor AML, cola de alertas y habeas data | "Implementa la cola de alertas con decisión humana, el borrador de reporte y la rectificación, exportación, retención y política versionada según el contrato §6 y §7" | `app/core/aml.py`, endpoints en `app/main.py` y `app/api/esquemas.py`, `tests/test_regtech_s4.py` | 31 pruebas nuevas (RT-01 a RT-24) y 95 en total en verde; OpenAPI regenerado; Bandit `-ll` sin hallazgos |
| 13-dic-2026 | Jesús Sayago | Claude Code (Claude) | Documentación RegTech y gobernanza | "Redacta AML_KYC.md y GOBERNANZA_IA.md con los resultados reales y sus límites" | `docs/regtech/AML_KYC.md` y `docs/ia/GOBERNANZA_IA.md` | Cada cifra se copió de `metricas_aml.json` o de la Model Card. Las referencias a la Res. 010.25, la UNIF y la lista ONU quedan marcadas **[verificar]** hasta confirmarlas en la fuente primaria |

## 2. Análisis ético (Sesión 4) · *a completar por el equipo*

- **IA en cumplimiento:** la IA solo prioriza la revisión. Ninguna persona queda bloqueada ni reportada por un modelo.
- **Equidad:** se midió a quién revisa de más el sistema AML y se corrigió el sesgo contra quien ahorra poco.
- **Honestidad de las métricas:** el recall de las reglas es en parte circular (mismo equipo que diseñó las tipologías) y se dice así en la presentación.
