"""Unit tests for the OBSCD E-Dossier HTML parsers and crawler."""

from __future__ import annotations

from extraccion.crawler import (
    crawl_dossier,
    parse_apartados,
    parse_spreadsheet_links,
    parse_subapartados,
)

BASE_URL = "https://obscd.mingobierno.gob.bo"

MAIN_HTML = """
<html><body>
<div class="view-dossier-apartados-principales">
  <a href="/node/351">
    <div class="obscd-dossier-card">
      <div class="obscd-dossier-numero">01</div>
      <h3 class="obscd-dossier-titulo">Comparativo Internacional</h3>
    </div>
  </a>
  <a href="/node/353">
    <div class="obscd-dossier-card">
      <div class="obscd-dossier-numero">03</div>
      <h3 class="obscd-dossier-titulo">Delitos en Violencia Familiar</h3>
    </div>
  </a>
</div>
</body></html>
"""

APARTADO_351_HTML = """
<html><head><title>01 Comparativo Internacional | OBSCD</title></head>
<body>
<article><h2>01 Comparativo Internacional</h2></article>
<div class="view-dossier-archivos">
  <a href="/sites/default/files/1.1.1%20Homicidio.xlsx">1.1.1 Homicidio.xlsx</a>
  <a href="/sites/default/files/1.1.2%20Tasa.xlsx">1.1.2 Tasa.xlsx</a>
</div>
</body></html>
"""

APARTADO_353_HTML = """
<html><head><title>03 Delitos en Violencia Familiar | OBSCD</title></head>
<body>
<article><h2>03 Delitos en Violencia Familiar</h2></article>
<div class="view-dossier-subapartados">
  <a href="/node/365"><h3>3.2 Estadísticas Departamentales</h3></a>
</div>
<div class="view-dossier-archivos">
  <a href="/sites/default/files/3.1.1.1%20Violencia.xlsx">3.1.1.1 Violencia.xlsx</a>
</div>
</body></html>
"""

SUBAPARTADO_365_HTML = """
<html><head><title>3.2 Estadísticas Departamentales | OBSCD</title></head>
<body>
<article><h2>3.2 Estadísticas Departamentales</h2></article>
<div class="view-dossier-archivos">
  <a href="/sites/default/files/3.2.1.1%20Chuquisaca.xlsx">3.2.1.1 Chuquisaca.xlsx</a>
</div>
</body></html>
"""


class _FakeResponse:
    def __init__(self, text: str, status_code: int = 200) -> None:
        self.text = text
        self.status_code = status_code

    def raise_for_status(self) -> None:
        return None


class _FakeSession:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages = pages

    def get(self, url: str, timeout: int = 25) -> _FakeResponse:
        return _FakeResponse(self.pages[url])


def test_parse_apartados() -> None:
    apartados = parse_apartados(MAIN_HTML, f"{BASE_URL}/node/350")
    assert apartados == [
        (f"{BASE_URL}/node/351", "01 Comparativo Internacional"),
        (f"{BASE_URL}/node/353", "03 Delitos en Violencia Familiar"),
    ]


def test_parse_subapartados_and_spreadsheets() -> None:
    subs = parse_subapartados(APARTADO_353_HTML, f"{BASE_URL}/node/353")
    assert subs == [(f"{BASE_URL}/node/365", "3.2 Estadísticas Departamentales")]

    files = parse_spreadsheet_links(APARTADO_351_HTML, f"{BASE_URL}/node/351")
    assert len(files) == 2
    assert files[0][0] == f"{BASE_URL}/sites/default/files/1.1.1%20Homicidio.xlsx"
    assert files[0][1] == "1.1.1 Homicidio.xlsx"


def test_crawl_dossier_bfs(tmp_path) -> None:
    session = _FakeSession(
        {
            f"{BASE_URL}/node/350": MAIN_HTML,
            f"{BASE_URL}/node/351": APARTADO_351_HTML,
            f"{BASE_URL}/node/353": APARTADO_353_HTML,
            f"{BASE_URL}/node/365": SUBAPARTADO_365_HTML,
        }
    )
    entries = crawl_dossier(
        start_url=f"{BASE_URL}/node/350",
        catalog_dir=tmp_path,
        session=session,  # type: ignore[arg-type]
    )
    assert len(entries) == 4
    urls = [e.url for e in entries]
    assert f"{BASE_URL}/sites/default/files/3.2.1.1%20Chuquisaca.xlsx" in urls
    assert (tmp_path / "catalog.json").exists()
    assert (tmp_path / "catalog.csv").exists()

    dep_entry = next(e for e in entries if "3.2.1.1" in e.filename)
    assert dep_entry.apartado_node == "353"
    assert dep_entry.subapartado_node == "365"
    assert dep_entry.subapartado_title == "3.2 Estadísticas Departamentales"
