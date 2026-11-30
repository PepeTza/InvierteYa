# Evidencias del Pipeline DevSecOps (Sesión 3)

Evidencias reales recopiladas de la corrida en verde de GitHub Actions (`.github/workflows/devsecops.yml`, Run ID `46288654285`, commit `58f7a5f`, 29-nov-2026 — 5 de 5 jobs en `success`):

- [x] Captura del resumen de los 5 jobs en verde en GitHub Actions (`actions_pipeline_verde.png`)
- [x] `bandit-report.txt` (SAST Python: 4.298 líneas escaneadas · 0 High, 0 Medium, 3 Low · `No issues identified.`)
- [x] `pip-audit-report.txt` (SCA dependencias Python: `No known vulnerabilities found`)
- [x] `npm-audit-report.txt` (SCA dependencias front-end: `found 0 vulnerabilities`)
- [x] `gitleaks-report.json` (Escaneo historial completo Git: `[]` · 0 secretos expuestos)
- [x] `zap-report.md` + `uvicorn.log` (DAST OWASP ZAP Baseline: `PASS: 64`, `FAIL-NEW: 0`, `WARN-NEW: 4` informativos)
