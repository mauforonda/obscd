"""Unit and HTTP integration tests for the OBSCD verification viewer."""

from __future__ import annotations

import http.client
import json
import threading
from pathlib import Path

import openpyxl

from extraccion.crawler import DossierFile, save_catalog
from extraccion.pipeline import run_extract
from extraccion import pipeline
from extraccion.viewer import ViewerDataStore, create_server


def _build_fixture_corpus(tmp: Path) -> tuple[Path, Path]:
    descarga = tmp / "descarga"
    intermedios = tmp / "intermedios"
    raw_ap2 = descarga / "raw" / "02_alta_connotacion_social"
    raw_ap13 = descarga / "raw" / "13_indicadores"
    raw_ap2.mkdir(parents=True, exist_ok=True)
    raw_ap13.mkdir(parents=True, exist_ok=True)

    # 1. Count workbook with TOTAL row and stray unlabelled Col E value
    wb1 = openpyxl.Workbook()
    ws1 = wb1.active
    ws1.title = "2.1.1"
    ws1["A2"] = "CUADRO N° 2.1.1"
    ws1["A3"] = "BOLIVIA: DENUNCIAS DE DELITOS, 2023 – 2024"
    ws1["A4"] = "(En número)"
    ws1["A5"], ws1["B5"], ws1["C5"] = "Grupo", 2023, 2024
    ws1["A6"], ws1["B6"], ws1["C6"] = "TOTAL", 100, 150
    ws1["A7"], ws1["B7"], ws1["C7"] = "Delito A", 60, 90
    ws1["E7"] = 9999  # stray cell outside col_end
    ws1["A8"], ws1["B8"], ws1["C8"] = "Delito B", 40, 60
    ws1["A9"] = "Fuente: Policía Boliviana."
    p1 = raw_ap2 / "2.1.1_sample.xlsx"
    wb1.save(p1)

    # 2. Rate workbook (total_checks must be skipped)
    wb2 = openpyxl.Workbook()
    ws2 = wb2.active
    ws2.title = "13.4.1.1"
    ws2["A2"] = "GRÁFICO N° 13.4.1.1"
    ws2["A3"] = "BOLIVIA: TASA POR DEPARTAMENTO, 2024"
    ws2["A4"] = "(Por 1000 habitantes)"
    ws2["A5"], ws2["B5"] = "Departamento", 2024
    ws2["A6"], ws2["B6"] = "NACIONAL", 2.78
    ws2["A7"], ws2["B7"] = "Pando", 7.03
    ws2["A9"] = "Fuente: Policía Boliviana."
    p2 = raw_ap13 / "13.4.1.1_sample.xlsx"
    wb2.save(p2)

    save_catalog(
        [
            DossierFile(
                apartado_node="352",
                apartado_title="02 Alta connotación social",
                subapartado_node="",
                subapartado_title="",
                link_text=p1.name,
                url="https://obscd.mingobierno.gob.bo/sites/default/files/2.1.1.xlsx",
                filename=p1.name,
                local_path=str(p1),
            ),
            DossierFile(
                apartado_node="363",
                apartado_title="13 Indicadores",
                subapartado_node="",
                subapartado_title="",
                link_text=p2.name,
                url="https://obscd.mingobierno.gob.bo/sites/default/files/13.4.1.1.xlsx",
                filename=p2.name,
                local_path=str(p2),
            ),
        ],
        descarga,
    )
    pipeline.DESCARGA = descarga
    pipeline.INTERMEDIOS = intermedios
    run_extract()
    return descarga, intermedios


def test_viewer_store_overview_and_sheet_detail(tmp_path: Path) -> None:
    descarga, intermedios = _build_fixture_corpus(tmp_path)
    store = ViewerDataStore(descarga, intermedios)

    overview = store.get_overview()
    assert overview["summary"]["total_files"] == 2
    assert overview["summary"]["invertible_sheets"] == 2
    assert overview["summary"]["total_observations"] == 8
    assert len(overview["items"]) == 2

    detail0 = store.get_sheet_detail(0)
    assert detail0["parquet_match"]["ok"] is True
    assert detail0["invertibility"]["is_invertible"] is True
    assert len(detail0["outside_numeric_cells"]) == 1
    assert detail0["outside_numeric_cells"][0]["address"] == "E7"
    assert detail0["outside_numeric_cells"][0]["raw_value"] == 9999
    assert len(detail0["total_checks"]) == 2
    assert all(check["ok"] for check in detail0["total_checks"])

    # Verify extracted grid cells point back to records via obs_index
    cell_b7 = detail0["grid"]["rows"][6][1]
    assert cell_b7["address"] == "B7"
    assert cell_b7["zone"] == "data_extracted"
    obs = detail0["records"][cell_b7["obs_index"]]
    assert obs["valor"] == 60.0
    assert obs["categoria_hoja"] == "Delito A"

    detail1 = store.get_sheet_detail(1)
    assert detail1["parquet_match"]["ok"] is True
    assert detail1["total_checks"] == []


def test_viewer_http_server_endpoints(tmp_path: Path) -> None:
    descarga, intermedios = _build_fixture_corpus(tmp_path)
    server = create_server(descarga, intermedios, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", "/")
        r = conn.getresponse()
        body = r.read().decode("utf-8")
        assert r.status == 200
        assert "OBSCD Visor de Verificación ETL" in body

        conn.request("GET", "/api/overview")
        r = conn.getresponse()
        ov = json.loads(r.read().decode("utf-8"))
        assert r.status == 200
        assert ov["summary"]["total_files"] == 2

        conn.request("GET", "/api/sheet/0")
        r = conn.getresponse()
        d0 = json.loads(r.read().decode("utf-8"))
        assert r.status == 200
        assert d0["item"]["cuadro"] == "2.1.1"

        conn.request("GET", "/api/okf")
        r = conn.getresponse()
        okf_res = json.loads(r.read().decode("utf-8"))
        assert r.status == 200
        assert "available" in okf_res

        conn.request("GET", "/api/sheet/999")
        r = conn.getresponse()
        r.read()
        assert r.status == 404
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
