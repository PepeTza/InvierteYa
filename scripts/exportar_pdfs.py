"""Exporta los entregables de la Sesión 4 de Markdown a PDF (docs/entregables/S4_EquipoD_*.pdf).

Uso:  python scripts/exportar_pdfs.py            # todos
      python scripts/exportar_pdfs.py Viabilidad # solo uno

Convierte el Markdown a HTML con el estilo del equipo y lo imprime con el navegador
(Edge o Chrome) en modo headless. Los diagramas Mermaid se dibujan con mermaid.js
(se carga de jsDelivr, así que hace falta conexión). El pitch no pasa por aquí: su
fuente es docs/entregables/pitch/pitch.html.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess  # nosec B404 - solo invoca el navegador local con argumentos fijos
import sys
import tempfile
from datetime import date
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "docs" / "entregables"
MERMAID_JS = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"

# nombre -> (título, subtítulo, [documentos], orientación)
ENTREGABLES = {
    "RespuestaFeedback": ("Respuesta a la retroalimentación S1-S3", "Versión final: observación, cambio y evidencia",
                          ["docs/equipo/RESPUESTA_FEEDBACK_S1_S3.md"], "portrait"),
    "MatrizCumplimiento": ("Matriz de cumplimiento PCI-DSS / SUDEBAN", "Con evidencia por control",
                           ["docs/cumplimiento/MATRIZ_CUMPLIMIENTO.md"], "landscape"),
    "SandboxRegulatorio": ("Propuesta de sandbox regulatorio", "Piloto supervisado bajo la Res. SUDEBAN 001.21",
                           ["docs/cumplimiento/SANDBOX_REGULATORIO.md"], "portrait"),
    "RegTech_Gobernanza": ("RegTech con IA y gobernanza del modelo", "KYC verificable, AML y gobernanza; anexo: Model Card v3",
                           ["docs/regtech/AML_KYC.md", "docs/ia/GOBERNANZA_IA.md", "docs/ia/MODEL_CARD.md"], "portrait"),
    "PlanOperacion": ("Plan de operación, alta disponibilidad y continuidad", "HA, SLA, RPO/RTO, respaldos y runbooks",
                      ["docs/operacion/PLAN_OPERACION.md"], "portrait"),
    "Viabilidad": ("Viabilidad y plan de escalamiento", "Ingresos, costos citados, 12 meses y punto de equilibrio",
                   ["docs/negocio/VIABILIDAD.md"], "portrait"),
    "Guion": ("Guion de exposición y defensa", "30 min: 16 min Pitch + 10 min Demo + 4 min Aprendizajes (4 turnos secuenciales)",
              ["docs/equipo/GUION_S4.md"], "portrait"),
    "Bitacora": ("Bitácora de uso de IA y análisis ético", "Consolidada de las sesiones 2 a 4 (la S1 va como anexo)",
                 ["docs/equipo/BITACORA_IA_CONSOLIDADA.md", "docs/equipo/BITACORA_IA_S4.md",
                  "docs/equipo/BITACORA_IA_S3.md", "docs/equipo/BITACORA_IA_S2.md"], "landscape"),
}

CSS = """
@page { size: A4 %(orient)s; margin: 16mm 14mm 16mm 14mm; }
@page :first { margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", "Lato", Arial, sans-serif; color: #16352b; font-size: 10.5pt; line-height: 1.45; }
.portada { height: 100vh; display: flex; flex-direction: column; justify-content: center;
           background: #0b3d2e; color: #fff; margin: 0; padding: 0 22mm; page-break-after: always; }
.portada .marca { font-size: 40pt; font-weight: 800; }
.portada .titulo { font-size: 22pt; color: #e5a913; font-weight: 700; margin: 6mm 0 3mm; }
.portada .sub { font-size: 13pt; color: #cfe3da; }
.portada .meta { margin-top: 14mm; font-size: 10.5pt; color: #cfe3da; line-height: 1.7; }
.doc { page-break-before: always; }
.doc:first-of-type { page-break-before: auto; }
h1 { color: #0b3d2e; font-size: 19pt; border-bottom: 3px solid #e5a913; padding-bottom: 4px; margin: 0 0 10px; }
h2 { color: #0b3d2e; font-size: 14pt; margin: 18px 0 8px; page-break-after: avoid; }
h3 { color: #145a43; font-size: 12pt; margin: 14px 0 6px; page-break-after: avoid; }
h4 { color: #145a43; font-size: 11pt; margin: 10px 0 4px; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; width: 100%%; margin: 8px 0 12px; font-size: 8.8pt; page-break-inside: auto; }
th { background: #0b3d2e; color: #fff; text-align: left; padding: 5px 6px; }
td:first-child, th:first-child { min-width: 20mm; }
td { border-bottom: 1px solid #d5e2db; padding: 4px 6px; vertical-align: top; word-break: break-word; }
tr { page-break-inside: avoid; }
tr:nth-child(even) td { background: #f4f8f6; }
code { font-family: Consolas, "Courier New", monospace; font-size: 8.8pt; background: #eef3f0; padding: 0 3px; border-radius: 3px; word-break: break-all; }
pre { background: #eef3f0; padding: 8px 10px; border-radius: 6px; white-space: pre-wrap; font-size: 8.6pt; }
pre code { background: none; padding: 0; }
th code { background: rgba(255,255,255,0.18); color: #fff; }
blockquote { border-left: 4px solid #e5a913; background: #fdf8e8; margin: 8px 0; padding: 6px 12px; }
img { max-width: 100%%; max-height: 120mm; display: block; margin: 8px auto; }
.mermaid { text-align: center; margin: 10px 0; page-break-inside: avoid; }
.mermaid svg { width: 100%% !important; max-width: 100%% !important; height: auto; }
hr { border: none; border-top: 1px solid #d5e2db; margin: 14px 0; }
.fuente { font-size: 8.5pt; color: #6b7b75; margin-bottom: 8px; }
"""

_MATES = {r"\ge": "≥", r"\le": "≤", r"\times": "×", r"\approx": "≈", r"\cdot": "·", r"\%": "%"}


def _preparar(texto: str) -> str:
    """Ajusta el Markdown: dólares escapados, fórmulas simples y bloques Mermaid."""
    texto = texto.replace(r"\$", "\x00DOLAR\x00")

    def mates(m: re.Match) -> str:
        s = m.group(1)
        for k, v in _MATES.items():
            s = s.replace(k, v)
        return s.replace("{", "").replace("}", "").strip()
    texto = re.sub(r"\$([^$\n]*?\\[a-z%]+[^$\n]*?)\$", mates, texto)
    texto = texto.replace("\x00DOLAR\x00", "$")

    def mermaid(m: re.Match) -> str:
        return f'\n<div class="mermaid">\n{html.escape(m.group(1), quote=False)}\n</div>\n'
    return re.sub(r"```mermaid\n(.*?)```", mermaid, texto, flags=re.S)


def _html_documento(ruta: Path) -> str:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    cuerpo = md.convert(_preparar(ruta.read_text(encoding="utf-8")))

    def imagen(m: re.Match) -> str:
        src = m.group(1)
        if re.match(r"^[a-z]+:", src):
            return m.group(0)
        return f'src="{(ruta.parent / src).resolve().as_uri()}"'
    cuerpo = re.sub(r'src="([^"]+)"', imagen, cuerpo)
    rel = ruta.relative_to(RAIZ).as_posix()
    return f'<section class="doc"><div class="fuente">Fuente: <code>{rel}</code></div>{cuerpo}</section>'


def construir_html(nombre: str) -> str:
    titulo, sub, docs, orient = ENTREGABLES[nombre]
    lista = "<br>".join(html.escape(d) for d in docs)
    portada = (f'<div class="portada"><div class="marca">InvierteYa</div><div class="titulo">{html.escape(titulo)}</div>'
               f'<div class="sub">{html.escape(sub)}</div><div class="meta">Equipo D · Sesión 4 · '
               f'Daniel Haro · Jesús Sayago · David Crespo · Ronald Gómez<br>Exportado el {date.today():%d-%m-%Y} '
               f'desde el repositorio PepeTza/InvierteYa<br><br>Incluye:<br>{lista}<br><br>'
               f'Simulados: pasarela, banco fiduciario, proveedor KYC, SAIME y listas ONU/OFAC/PEP. Datos 100% sintéticos.'
               f'</div></div>')
    cuerpo = "".join(_html_documento(RAIZ / d) for d in docs)
    tiene_mermaid = 'class="mermaid"' in cuerpo
    script = (f'<script src="{MERMAID_JS}"></script><script>mermaid.initialize({{startOnLoad: true, '
              f'theme: "base", themeVariables: {{primaryColor: "#e8f1ec", primaryBorderColor: "#0b3d2e", '
              f'lineColor: "#145a43", fontFamily: "Segoe UI"}}, flowchart: {{htmlLabels: true}}}});</script>'
              if tiene_mermaid else "")
    estilo = CSS % {"orient": orient}
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>S4_EquipoD_{nombre}</title>'
            f'<style>{estilo}</style></head><body>{portada}{cuerpo}{script}</body></html>')


def _navegador() -> str:
    candidatos = [shutil.which("msedge"), shutil.which("chrome"),
                  r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  "/usr/bin/google-chrome", "/usr/bin/chromium"]
    for c in candidatos:
        if c and Path(c).exists():
            return c
    sys.exit("No se encontró Edge ni Chrome para imprimir el PDF.")


def exportar(nombre: str, navegador: str, tmp: Path) -> Path:
    fuente = tmp / f"S4_EquipoD_{nombre}.html"
    fuente.write_text(construir_html(nombre), encoding="utf-8")
    destino = SALIDA / f"S4_EquipoD_{nombre}.pdf"
    subprocess.run([navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",  # nosec B603
                    f"--user-data-dir={tmp / 'perfil'}", "--virtual-time-budget=20000",
                    f"--print-to-pdf={destino}", fuente.as_uri()],
                   check=True, capture_output=True, timeout=180)
    return destino


def principal(nombres: list[str]):
    navegador = _navegador()
    elegidos = nombres or list(ENTREGABLES)
    with tempfile.TemporaryDirectory() as t:
        for n in elegidos:
            destino = exportar(n, navegador, Path(t))
            print(f"{destino.relative_to(RAIZ)}  ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    principal(sys.argv[1:])
