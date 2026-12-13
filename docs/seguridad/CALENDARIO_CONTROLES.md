# Calendario de controles de seguridad · InvierteYa

**Sesión 4 · responde a la retroalimentación S3-1:** *"Las comprobaciones de seguridad se tienen que hacer regularmente, no cada vez que se cambie la aplicación."*

En la S3 el pipeline DevSecOps solo corría cuando alguien hacía *push* o abría un PR. Desde la S4 los controles tienen **dos disparadores independientes**:
- **por cambio:** `devsecops.yml` en cada PR y *push*; nada entra a `main` sin pasar;
- **por calendario:** `seguridad-programada.yml`, Dependabot y revisiones humanas periódicas. Corren aunque nadie toque el código, porque cada día aparecen vulnerabilidades nuevas en dependencias que no cambiaron.

> Ya se confirmaron con una fuente secundaria (QSA) 1.2.7, 6.3.3, 10.4.1, 11.3.1 y 11.3.2; las referencias PCI-DSS v4.0 que siguen marcadas **[verificar]** se confirman contra el texto oficial del PCI SSC antes de llevarlas a la matriz y a las láminas. Con pasarela aliada y página de pago alojada por ella (alcance SAQ A), varios requisitos aplican de forma parcial: el detalle está en `docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md`.

## 1. Controles automáticos

| # | Control | Frecuencia | Disparador | Herramienta | Evidencia | Si falla | Referencia |
|---|---|---|---|---|---|---|---|
| A1 | Análisis estático del código (SAST) | **Diaria** + cada cambio | `schedule` 10:00 UTC + PR | Bandit (`-ll`) | Artefacto `bandit-report-<run>` | Issue automático; bloquea el merge | PCI 6.2.4 **[verificar]** |
| A2 | Vulnerabilidades en dependencias (SCA) | **Diaria** + cada cambio | `schedule` + PR | pip-audit, npm audit | Artefacto `sca-reports-<run>` | Issue automático; parche crítico en ≤ 30 días | PCI 6.3.3 (parches críticos en un mes) |
| A3 | Actualización de dependencias | **Semanal** (lunes) | Dependabot | `.github/dependabot.yml` (pip, npm, actions) | PRs de Dependabot | El PR pasa el pipeline completo antes de integrarse | PCI 6.3.2 (inventario de componentes) **[verificar]** |
| A4 | Secretos expuestos en el historial | **Diaria** + cada cambio | `schedule` + PR | Gitleaks (historial completo) | Artefacto `gitleaks-report-<run>` | Issue automático; rotar el secreto | PCI 3.x / 8.3 (credenciales) **[verificar]** |
| A5 | Pruebas dinámicas (DAST) | **Semanal** (lunes 11:00 UTC) + cada cambio | `schedule` + PR | OWASP ZAP Baseline | Artefacto `zap-reports-<run>` | Issue automático | PCI 11.3.1 pide escaneo interno **trimestral**; nosotros lo hacemos semanal |
| A6 | Integridad de la bitácora de auditoría SHA-256 | **Diaria** | `schedule` | `scripts/controles_programados.py` C1 | `controles-report-<run>` | Issue automático; investigación de incidente | PCI 10.4.1 (revisión diaria de logs) y 10.3.2 **[verificar]**; Res. SUDEBAN 001.21 art. 24 |
| A7 | Antigüedad de la llave maestra (KEK) | **Diaria** | `schedule` | Script C2 (máximo 90 días) | `controles-report-<run>` | Issue automático; rotar con `POST /v1/operaciones/kms/rotar` | PCI 3.7.4 (criptoperiodo) **[verificar]** |
| A8 | Re-cribado contra listas ONU, OFAC y PEP | **Diaria** (prueba del control) / mensual por usuario | `schedule` + `POST /v1/operaciones/rescreening` | Script C3 | `controles-report-<run>` | Coincidencia → KYC en revisión + alerta AML | Res. SUDEBAN 010.25, art. 34 num. 4.9 |
| A9 | Modelo AML: carga y metas | **Diaria** | `schedule` | Script C4 | `controles-report-<run>` | Issue; la API sigue con reglas | `docs/ia/GOBERNANZA_IA.md` §6 |
| A10 | Drift de los modelos de IA | **Diaria** | `schedule` | Script C5 (`ia/monitoreo_modelos.py`) | `controles-report-<run>` | Issue y revisión humana del modelo | `docs/ia/GOBERNANZA_IA.md` §5 |
| A11 | Pruebas unitarias, de seguridad y build | Cada cambio | PR y *push* | pytest, `tsc`, Vite | Pipeline `devsecops.yml` | Bloquea el merge | — |

## 2. Controles humanos periódicos

| # | Control | Frecuencia | Responsable | Evidencia | Referencia |
|---|---|---|---|---|---|
| H1 | Revisar los issues de seguridad programada y cerrar o escalar | Diaria (días hábiles) | Responsable de seguridad | Issue cerrado con explicación | — |
| H2 | Revisar la cola de alertas AML | Diaria | Oficial de cumplimiento (banco) | Decisiones en la bitácora (`DECISION_ALERTA_AML`) | Res. 010.25, art. 13 |
| H3 | Revisar accesos de operadores a datos personales | Semanal | Responsable de privacidad | Consulta de la bitácora (`ACCESO_OPERADOR_DATOS`) | CRBV art. 28; PCI 10.4 **[verificar]** |
| H4 | Revisar las reglas del firewall de la nube y los grupos de seguridad | Semestral | Infraestructura | Acta de revisión | PCI 1.2.7 |
| H5 | Revisar usuarios y permisos de operadores | Semestral | Seguridad | Lista firmada | PCI 7.2.4 **[verificar]** |
| H6 | Escaneo externo por un ASV aprobado | Trimestral (en producción) | Seguridad + proveedor ASV | Informe ASV | PCI 11.3.2 |
| H7 | Prueba de penetración | Anual y tras cambios significativos (en producción) | Proveedor externo | Informe de *pentest* | PCI 11.4.1-11.4.3 **[verificar]** |
| H8 | Simulacro de respuesta a incidentes y restauración de respaldos | Anual (restauración: trimestral) | Operación | Acta del simulacro; ver `docs/operacion/PLAN_OPERACION.md` | PCI 12.10.2 **[verificar]** |
| H9 | Validación anual de cumplimiento PCI (SAQ A) | Anual | Cumplimiento | SAQ A firmado | PCI DSS v4.0 |
| H10 | Revisión de la gobernanza de IA (sesgos y métricas) | Trimestral | Dueños de los modelos + cumplimiento | Model Card actualizada | `GOBERNANZA_IA.md` |

## 3. Cómo se demuestra

1. **Historial de ejecuciones programadas:** GitHub → Actions → *Seguridad programada*, filtro `event: schedule`. Las capturas con fecha van en `docs/seguridad/evidencias/`.
2. **Reportes descargables** de cada ejecución: artefactos `*-report-<run_id>`, conservados 90 días.
3. **Resumen legible** de los controles operativos en la página de cada ejecución (*job summary*).
4. **Issues automáticos** cuando algo falla. Muestran que el control **detecta**, no solo que corre.
5. Se puede ejecutar a mano con **Run workflow** (`workflow_dispatch`), por ejemplo antes de la demo.
