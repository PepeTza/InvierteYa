# Bitácora de uso de IA consolidada · Sesiones 1 a 4 · Equipo D (InvierteYa)

**Versión final para `S4_EquipoD_Bitacora.pdf`** · 13-dic-2026

> **Regla de la cátedra:** declarar toda herramienta de IA usada, validar cada dato o cifra contra una fuente primaria o contra la ejecución real del código, trabajar solo con datos sintéticos y pasar el código generado por SAST/SCA antes de integrarlo. El uso de IA no declarado penaliza el 50% del entregable técnico.

## 1. Declaración

El Equipo D usó asistentes de IA durante todo el proyecto: **Claude (Anthropic)**, a través del chat y de Claude Code, y **Antigravity (Gemini, Google)**. Los usó para planificar, programar, redactar documentación y verificar fuentes. **Todo** lo generado fue revisado e integrado por el equipo mediante pull requests que pasan el pipeline DevSecOps: pruebas, Bandit (SAST), pip-audit y npm audit (SCA), Gitleaks y OWASP ZAP (DAST).

- **Datos:** a la IA nunca se le entregaron datos personales, tarjetas ni credenciales reales. Los usuarios, cédulas, transacciones y listas de sanciones son **100% sintéticos**; las tarjetas son números de prueba.
- **Cifras:** todas las métricas de los modelos, los KPIs y las cifras de viabilidad se **calcularon ejecutando el código** del repositorio, no las estimó la IA.
- **Normativa y precios:** se verificaron contra la fuente primaria (Gaceta Oficial, texto oficial de la resolución, tarifario del BCV y páginas oficiales de precios). Lo que no se pudo confirmar quedó marcado **[verificar]**.

## 2. Resumen por sesión

| Sesión | Usos registrados | Herramientas | Para qué se usó | Detalle |
|---|---:|---|---|---|
| **S1** · Idea y modelo de negocio | Ver el entregable de la S1 | Claude | Investigación de mercado, modelo de negocio y ficha de IA | Bitácora entregada con el documento de la S1 |
| **S2** · Prototipo y certificación | 16 | Claude, Claude Code y Lucidchart | Backend simulado con ISO 8583, diagramas, baseline de IA, plan de certificación, front y verificación ISO 8583 | `docs/equipo/BITACORA_IA_S2.md` |
| **S3** · MVP seguro con IA | 8 | Claude, Claude Code (OpenCode) y Antigravity (Gemini) | Catálogo de fideicomisos, IA predictiva (abandono y flujos), cifrado AES-256-GCM, DevSecOps, STRIDE y front del MVP | `docs/equipo/BITACORA_IA_S3.md` |
| **S4** · Producto final y cumplimiento | 14 | Claude Code (Claude) y Antigravity (Gemini) | KYC verificable, AML con IA, habeas data, seguridad programada, token por usuario, rescate, monitoreo de drift, front, matriz, sandbox, operación, viabilidad, revisión y cierre | `docs/equipo/BITACORA_IA_S4.md` |

## 3. Cómo validamos lo que produjo la IA

| Tipo de resultado | Cómo se validó | Ejemplos donde la validación **corrigió** a la IA o a nosotros |
|---|---|---|
| Código | Pruebas automatizadas (**118** al cierre de la S4), revisión en PR y pipeline DevSecOps | S2: el cierre del día se duplicaba; se agregó CP-15. S4: un BOLA en los endpoints de usuario; se corrigió con un token por usuario |
| Métricas de IA | Ejecución con scikit-learn sobre datos sintéticos y semilla fija | S4: un falso drift (PSI 7,1) por un error de método; se corrigió y se documentó |
| Sesgos | Métricas por grupo de edad y de ahorro | S4: el modelo AML revisaba de más a quien ahorra poco (FPR 6,4%); con la mitigación bajó a 0,8% |
| Normativa | Texto oficial (G.O.) | S3: se distinguió la Res. 083.12 (vigente) de la 083.18 (derogada). S4: los artículos exactos de la Res. 010.25, y la confirmación de que **no existe** un sandbox formal de SUDEBAN |
| Cifras de negocio | Script reproducible y fuentes primarias | S4: el SOM de $3,09 M era volumen de aportes, no ingreso; el equilibrio pasó del año 2 al mes 31 |

## 4. Análisis ético consolidado

1. **La IA sugiere, el humano decide.** Ningún modelo aprueba, bloquea, reporta ni mueve dinero por sí solo: el perfil lo revisa un asesor si la confianza es baja, el KYC dudoso lo decide el banco y las alertas AML las decide el oficial de cumplimiento con un motivo escrito.
2. **Transparencia con el usuario,** salvo donde la ley la prohíbe. El usuario ve por qué recibió su perfil y qué lo cambiaría. Lo único que no ve son las alertas AML (prohibición de revelación, Res. 010.25 art. 111).
3. **Equidad medida, no supuesta.** Cada modelo se audita por grupo y los sesgos encontrados se corrigieron y se documentaron.
4. **Privacidad por diseño.** Cifrado, seudónimos para la IA, informes solo agregados (k ≥ 10) y con consentimiento, y derechos de habeas data en autoservicio.
5. **Honestidad.** Se publican los límites de los resultados (el recall circular de las reglas AML, la muestra pequeña, los simuladores) y se corrigen las cifras de sesiones anteriores cuando estaban mal.
6. **Responsabilidad sobre lo que hizo la IA.** El equipo responde por cada línea integrada. Quien presenta cada bloque debe poder explicarlo sin la IA.
