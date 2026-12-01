"""Export the UML diagrams of docs/uml to PNG and PDF (Livrable 2).

Usage, from the repository root:
    uv run python scripts/render_uml.py --plantuml path/to/plantuml-mit.jar

PlantUML (MIT build, Maven Central net.sourceforge.plantuml:plantuml-mit)
needs Java. The PDF is the SVG printed by a Chromium browser (Edge or
Chrome), so it stays vector and readable at any zoom. Neither tool is a
dependency of the project: they run as external programs.
"""

import argparse
import logging
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from agritech.core.logging_config import configure_logging

UML_DIR = Path(__file__).resolve().parents[1] / "docs" / "uml"
EXPORT_DIR = UML_DIR / "export"
BROWSERS = (
    "msedge",
    "chrome",
    "chromium",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
)
# PlantUML writes the drawing size in pixels on the root <svg> element.
SVG_SIZE = re.compile(r'width="(\d+)px"[^>]*height="(\d+)px"')
logger = logging.getLogger("render_uml")


def find_browser(explicit: str | None) -> str:
    candidates = (explicit,) if explicit else BROWSERS
    for candidate in candidates:
        found = shutil.which(candidate) or (
            candidate if Path(candidate).is_file() else None
        )
        if found:
            return found
    raise SystemExit("No Chromium browser found: pass --browser")


def run_plantuml(jar: Path, file_type: str) -> None:
    sources = sorted(str(path) for path in UML_DIR.glob("*.puml"))
    command = ["java", "-jar", str(jar), "-charset", "UTF-8", f"-t{file_type}"]
    subprocess.run([*command, "-o", str(EXPORT_DIR), *sources], check=True)


def svg_to_pdf(svg: Path, browser: str) -> Path:
    """Print the SVG on a single page of exactly its own size."""
    match = SVG_SIZE.search(svg.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError(f"{svg.name}: no size on the root element")
    width, height = match.groups()
    page = (
        f"<style>@page {{ size: {width}px {height}px; margin: 0 }}"
        "body { margin: 0 }</style>"
        f'<img src="{svg.as_uri()}" width="{width}" height="{height}">'
    )
    pdf = svg.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as folder:
        html = Path(folder) / "page.html"
        html.write_text(page, encoding="utf-8")
        subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
        )
    return pdf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plantuml", type=Path, required=True, help="PlantUML jar")
    parser.add_argument("--browser", help="Edge or Chrome executable")
    args = parser.parse_args()

    browser = find_browser(args.browser)
    EXPORT_DIR.mkdir(exist_ok=True)
    run_plantuml(args.plantuml, "png")
    run_plantuml(args.plantuml, "svg")
    for svg in sorted(EXPORT_DIR.glob("*.svg")):
        logger.info("%s written", svg_to_pdf(svg, browser).name)
        svg.unlink()


if __name__ == "__main__":
    configure_logging()
    main()
