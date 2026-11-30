# Reporte OWASP ZAP Baseline — InvierteYa (Sesión 3)

- **Workflow:** `.github/workflows/devsecops.yml` (Job: `DAST básico con OWASP ZAP`)
- **Run ID:** `46288654285` · **Commit:** `58f7a5f` (`feat/s3-frontend-mvp`) · **Fecha:** `2026-11-29T17:16:19Z`
- **URL de corrida:** https://github.com/PepeTza/InvierteYa/actions/runs/46288654285/job/141426972102
- **Objetivo escaneado:** `http://127.0.0.1:8000` (API FastAPI v0.3.0 + front-end React servido en `/app/`)

## Resumen del escaneo pasivo

| Métrica | Cantidad | Estado |
|---|---:|---|
| **PASS** | **64** | ✅ |
| **FAIL-NEW** | **0** | ✅ |
| **FAIL-INPROG** | **0** | ✅ |
| **WARN-NEW** | **4** | ⚠️ Informativo / Bajo (revisados) |
| **INFO / IGNORE** | **0** | — |

## Controles críticos verificados en PASS (selección)
- `Anti-clickjacking Header [10020]` — PASS (`X-Frame-Options: DENY` + `frame-ancestors 'none'`)
- `X-Content-Type-Options Header Missing [10021]` — PASS (`nosniff`)
- `Strict-Transport-Security Header [10035]` — PASS (`HSTS`)
- `Content Security Policy (CSP) Header Not Set [10038]` — PASS (`CSP` activa)
- `Permissions Policy Header Not Set [10063]` — PASS (`Permissions-Policy` activa)
- `PII Disclosure [10062]` — PASS (0 exposición de PII)
- `Information Disclosure - Debug Error Messages [10023]` — PASS
- `Cross-Domain Misconfiguration [10098]` — PASS (CORS restrictivo)
- `Vulnerable JS Library [10003]` — PASS (0 librerías JS vulnerables)

## Advertencias (WARN-NEW: 4) y análisis de remediación

| Código ZAP | Advertencia | Ocurrencias | Evaluación / Decisión |
|---|---|---:|---|
| `10049` | Non-Storable Content | 6 | Esperado en respuestas dinámicas de API y SPA; no representa vulnerabilidad. |
| `10055` | CSP: `style-src unsafe-inline` | 2 | Requerido por estilos inline de Swagger UI (`/docs`) y librerías de animación en el MVP; en producción se restringirá con *nonces* CSP. |
| `10109` | Modern Web Application | 2 | Aviso informativo indicando que `/app/` es una SPA React/Vite. |
| `90004` | Cross-Origin-Embedder-Policy Header Missing | 9 | Opcional para aplicaciones que no usan `SharedArrayBuffer`; documentado como mejora de endurecimiento en Fase 2. |

*(Nota técnica del runner: el contenedor ZAP reportó `AccessDeniedException` al escribir el archivo HTML en `/zap/wrk/zap-report.html`, por lo que este reporte consolida la salida textual íntegra del job de GitHub Actions y el log `uvicorn.log` adjunto en el artefacto `zap-reports`).*
