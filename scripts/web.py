"""Monta la web del proyecto (GitHub Pages) en ``_site/``.

Qué hace:
1. Copia ``web/`` (la portada, en HTML y CSS a mano), con ``web/en/`` (la versión en
   inglés, que usa el mismo CSS e imágenes con rutas ``../``).
2. Dibuja el icono de Luzeira (``luzeira.marca``) y copia la captura de los temas.
3. Compila el editor en **modo simulado** dentro de ``_site/demo/``: el mismo editor
   que va en la app, con datos inventados y una vista previa aproximada. No habla con
   ningún servidor ni guarda nada.
4. Copia los temas incluidos a ``_site/demo/temas/`` con su lista (``temas.json``):
   la demo los carga para que se puedan ver todos (``sim/simApi.ts``).
5. Pone a la demo su política de seguridad (``DEMO_CSP``) en un ``<meta>``: GitHub
   Pages no deja poner cabeceras. Solo aquí: en ``editor/index.html`` rompería
   ``npm run dev`` (Vite mete scripts propios), y en la app la pone el servidor local.
6. Deja sus ficheros con nombre fijo y la versión en la dirección (``pin_demo_assets``):
   así una página guardada de antes nunca pide un fichero borrado.
7. La hace verse en el teléfono entera, como en un PC (``show_demo_like_a_pc``).
8. Le pone título, descripción y ``canonical`` para los buscadores (``add_demo_seo``).

Uso: ``uv run python scripts/web.py`` (necesita ``npm ci`` hecho en ``editor/``).
Para verla: ``uv run python -m http.server -d _site 8000 --bind 127.0.0.1``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
sys.path.insert(0, str(ROOT / "src"))

from luzeira.marca import draw_mark  # noqa: E402

# Lo que la demo necesita y nada más: sus propios scripts, estilos y temas; imágenes y
# fuentes de un tema subido se leen como blob:/data:. Es la CSP del servidor local
# (``luzeira.editor.servidor.CSP``) sin ``frame-ancestors``, que en un <meta> no vale
# (la portada la enseña en un iframe). ``script-src`` sale de ``default-src 'self'``.
DEMO_CSP = (
    "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; "
    "font-src 'self' blob: data:; connect-src 'self'; object-src 'none'; "
    "base-uri 'none'; form-action 'none'"
)
# Ancho con el que el teléfono dibuja la demo: cabe el editor entero y se amplía con los dedos.
DEMO_WIDTH = 1280
_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1.0" />'
_CHARSET = '<meta charset="UTF-8" />'

# Lo que enseñan los buscadores de la demo. Sin esto sale con el título de la ventana de
# la app, que no dice qué es. El canonical junta ``demo/`` y ``demo/?lang=en``, que son
# la misma página. No lleva ``noindex``: Google lo desaconseja para elegir entre páginas
# propias (developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls).
DEMO_URL = "https://eriik-rz.github.io/luzeira/demo/"
DEMO_TITLE = "Prueba el editor de temas para pantallas USB (demo) | Luzeira"
DEMO_DESCRIPTION = (
    "Prueba en el navegador, sin instalar nada, el editor de Luzeira: la app libre y "
    "gratuita para crear temas en pantallas USB tipo Turing Smart Screen."
)
# Los únicos ficheros del editor compilado para la demo (``DEMO_OUTPUT``, vite.config.ts).
DEMO_ASSETS = {"index.js", "index.css"}
_APP_TITLE = "<title>Luzeira · Editor de temas</title>"


def add_demo_csp(index: Path) -> None:
    """Mete la CSP justo después del ``charset`` del ``index.html`` de la demo: antes de
    cualquier ``<script>``, que si no ya se habría cargado sin ella."""
    html = index.read_bytes().decode("utf-8")
    if html.count(_CHARSET) != 1:
        raise SystemExit(f"{index}: no encuentro {_CHARSET} (¿ha cambiado editor/index.html?)")
    meta = f'<meta http-equiv="Content-Security-Policy" content="{DEMO_CSP}" />'
    index.write_bytes(html.replace(_CHARSET, f"{_CHARSET}\n    {meta}").encode("utf-8"))


def show_demo_like_a_pc(index: Path) -> None:
    """Fija el ancho de la demo en el teléfono: se ve el editor completo, como en un PC, en
    vez de aplastado en 375 px. En un ordenador esta etiqueta no hace nada."""
    html = index.read_bytes().decode("utf-8")
    if html.count(_VIEWPORT) != 1:
        raise SystemExit(f"{index}: no encuentro {_VIEWPORT} (¿ha cambiado editor/index.html?)")
    meta = f'<meta name="viewport" content="width={DEMO_WIDTH}" />'
    index.write_bytes(html.replace(_VIEWPORT, meta).encode("utf-8"))


def add_demo_seo(index: Path) -> None:
    """Cambia el título de la demo y le añade descripción y ``canonical``. Solo aquí: en
    la app, ``editor/index.html`` conserva el título de la ventana."""
    html = index.read_bytes().decode("utf-8")
    if html.count(_APP_TITLE) != 1:
        raise SystemExit(f"{index}: no encuentro {_APP_TITLE} (¿ha cambiado editor/index.html?)")
    head = (
        f"<title>{DEMO_TITLE}</title>\n"
        f'    <meta name="description" content="{DEMO_DESCRIPTION}" />\n'
        f'    <link rel="canonical" href="{DEMO_URL}" />'
    )
    index.write_bytes(html.replace(_APP_TITLE, head).encode("utf-8"))


def pin_demo_assets(demo: Path) -> None:
    """Añade ``?v=<huella>`` a los ficheros de la demo, que se llaman siempre igual.

    GitHub Pages deja guardar cada página 10 minutos y al publicar borra lo anterior. Con
    el nombre fijo, una página vieja carga el fichero nuevo en vez de un 404 (que dejaba el
    editor en blanco), y con la huella una página nueva no usa el fichero viejo guardado."""
    found = {p.name for p in (demo / "assets").iterdir()}
    if found != DEMO_ASSETS:
        raise SystemExit(f"{demo}: esperaba {sorted(DEMO_ASSETS)} en assets/ y hay {sorted(found)}")

    def add_version(match: re.Match[str]) -> str:
        digest = hashlib.sha256((demo / "assets" / match[1]).read_bytes()).hexdigest()
        return f'"./assets/{match[1]}?v={digest[:12]}"'

    index = demo / "index.html"
    html, count = re.subn(r'"\./assets/([^"?]+)"', add_version, index.read_bytes().decode("utf-8"))
    if count != len(DEMO_ASSETS):
        raise SystemExit(f"{index}: esperaba {len(DEMO_ASSETS)} ficheros de assets/ y hay {count}")
    index.write_bytes(html.encode("utf-8"))


def main() -> int:
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(ROOT / "web", SITE)
    draw_mark(256).save(SITE / "icono.png", optimize=True)
    draw_mark(64).save(SITE / "favicon.png", optimize=True)
    shutil.copy(ROOT / "guia" / "temas.png", SITE / "temas.png")

    npx = shutil.which("npx")
    if npx is None:
        print("Falta Node.js (npx).", file=sys.stderr)
        return 1
    env = {**os.environ, "VITE_SIMULADO": "1"}
    subprocess.run(  # noqa: S603 — npx del PATH, argumentos fijos
        [npx, "vite", "build", "--mode", "demo", "--outDir", str(SITE / "demo"), "--emptyOutDir"],
        cwd=ROOT / "editor",
        env=env,
        check=True,
    )
    pin_demo_assets(SITE / "demo")
    add_demo_csp(SITE / "demo" / "index.html")
    show_demo_like_a_pc(SITE / "demo" / "index.html")
    add_demo_seo(SITE / "demo" / "index.html")
    themes_src = ROOT / "src" / "luzeira" / "recursos" / "temas"
    themes_dst = SITE / "demo" / "temas"
    shutil.copytree(themes_src, themes_dst)
    names = sorted(p.parent.name for p in themes_src.glob("*/theme.json"))
    (themes_dst / "temas.json").write_text(json.dumps(names), encoding="utf-8")
    print(f"Web montada en {SITE} ({len(names)} temas en la demo)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
