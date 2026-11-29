"""Unit tests for the unpivotr-based OBSCD spreadsheet extractor."""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font

from extraccion.extractor import extract_workbook


def _save_wb(wb: openpyxl.Workbook, path: Path) -> Path:
    wb.save(path)
    return path


def test_extract_wide_time_series_with_stray_col(tmp_path: Path) -> None:
    """Layout 2.1.1: wide years with 2025(p), footnotes, and stray unlabelled Col I."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "2.1.1"
    ws["A2"] = "CUADRO N° 2.1.1"
    ws["A3"] = "BOLIVIA: DENUNCIAS DE DELITOS, POR AÑO, SEGÚN GRUPO DE DELITOS, 2023 – 2025(p)"
    ws["A4"] = "(En número)"
    ws["A5"] = "Grupo de delitos"
    ws["B5"] = 2023
    ws["C5"] = 2024
    ws["D5"] = "2025(p)"

    ws["A6"] = "TOTAL"
    ws["B6"], ws["C6"], ws["D6"] = 100, 110, 120
    ws["A7"] = "Violencia Familiar"
    ws["B7"], ws["C7"], ws["D7"] = 60, 65, 70
    ws["A8"] = "Delitos contra la propiedad"
    ws["B8"], ws["C8"], ws["D8"] = 40, 45, 50
    # Stray unlabelled scratchpad value in column E (should be excluded from col_end)
    ws["E7"] = 999999

    ws["A9"] = "Elaboración: OBSCD."
    ws["A10"] = "Fuente: Policía Boliviana."
    ws["A11"] = "(p): Preliminar"

    path = _save_wb(wb, tmp_path / "2.1.1_test.xlsx")
    results = extract_workbook(path, catalog_meta={"apartado_title": "02 Alta connotación social"})
    assert len(results) == 1
    res = results[0]
    assert res.is_valid
    assert res.invertibility_report["lost_cells_count"] == 0
    assert len(res.df) == 9
    assert set(res.df["anio"]) == {2023, 2024, 2025}
    assert 999999 not in set(res.df["valor"])
    assert res.df.loc[res.df["anio"] == 2025, "preliminar"].all()
    assert res.df.loc[res.df["categoria_hoja"] == "TOTAL", "es_total"].all()
    assert res.metadata is not None
    assert res.metadata.fuente == "Policía Boliviana."


def test_extract_single_year_cross_section(tmp_path: Path) -> None:
    """Layout 1.1.1: non-date column header 'Cantidad' with year 2024 in title."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "1.1.1"
    ws["A2"] = "CUADRO N° 1.1.1"
    ws["A3"] = "AMÉRICA LATINA Y EL CARIBE: HOMICIDIO INTENCIONAL, POR PAÍS, 2024"
    ws["A4"] = "(En número)"
    ws["A5"] = "País"
    ws["B5"] = "Cantidad"
    ws["A6"], ws["B6"] = "Brasil", 39625
    ws["A7"], ws["B7"] = "Bolivia*", 350
    ws["A8"] = "Elaboración: OBSCD."
    ws["A9"] = "Fuente: UNODC."

    path = _save_wb(wb, tmp_path / "1.1.1_test.xlsx")
    results = extract_workbook(path)
    res = results[0]
    assert res.is_valid
    assert len(res.df) == 2
    assert set(res.df["fecha"]) == {"2024-01-01"}
    assert set(res.df["anio"]) == {2024}
    assert res.df["unidad"].iloc[0] == "En número"


def test_extract_indented_hierarchy_with_subtotals(tmp_path: Path) -> None:
    """Layout 3.1.2.2: indent=0 parents + repeated indent=1 child labels."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "3.1.2.2"
    ws["A2"] = "CUADRO N° 3.1.2.2"
    ws["A3"] = "BOLIVIA: VIOLENCIA FAMILIAR, SEGÚN SEXO Y GRUPO DE EDAD, 2023 – 2024"
    ws["A4"] = "(En número)"
    ws["A5"], ws["B5"], ws["C5"] = "Sexo y grupo de edad", 2023, 2024

    rows = [
        ("Total", 0, 100, 120),
        ("Hombres", 0, 30, 35),
        ("0 - 17", 1, 10, 12),
        ("Indeterminado", 1, 20, 23),
        ("Mujeres", 0, 70, 85),
        ("0 - 17", 1, 40, 50),
        ("Indeterminado", 1, 30, 35),
    ]
    for offset, (label, indent, v23, v24) in enumerate(rows, start=6):
        c = ws.cell(row=offset, column=1, value=label)
        c.alignment = Alignment(indent=indent)
        c.font = Font(bold=(indent == 0))
        ws.cell(row=offset, column=2, value=v23)
        ws.cell(row=offset, column=3, value=v24)

    ws["A13"] = "Elaboración: OBSCD."

    path = _save_wb(wb, tmp_path / "3.1.2.2_test.xlsx")
    res = extract_workbook(path)[0]
    assert res.is_valid
    assert len(res.df) == 14  # 7 rows x 2 years, zero duplicate drops
    assert set(res.df["nivel"]) == {0, 1}
    assert "Hombres > 0 - 17" in set(res.df["categoria"])
    assert "Mujeres > 0 - 17" in set(res.df["categoria"])


def test_extract_indented_hierarchy_empty_parents(tmp_path: Path) -> None:
    """Layout 3.1.1.5: parent rows (Lunes, Martes) have no numbers; children indented."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "3.1.1.5"
    ws["A2"] = "CUADRO N° 3.1.1.5"
    ws["A3"] = "BOLIVIA: DENUNCIAS POR DÍA Y HORA, 2023 – 2024"
    ws["A4"] = "(En número)"
    ws["A5"], ws["B5"], ws["C5"] = "Día y hora", 2023, 2024
    ws["A6"], ws["B6"], ws["C6"] = "Total", 50, 60

    ws["A7"] = "Lunes"
    ws["A7"].alignment = Alignment(indent=0)
    ws["A8"] = "00:00 - 05:59"
    ws["A8"].alignment = Alignment(indent=1)
    ws["B8"], ws["C8"] = 20, 25

    ws["A9"] = "Martes"
    ws["A9"].alignment = Alignment(indent=0)
    ws["A10"] = "00:00 - 05:59"
    ws["A10"].alignment = Alignment(indent=1)
    ws["B10"], ws["C10"] = 30, 35

    ws["A11"] = "Fuente: Policía Boliviana."

    path = _save_wb(wb, tmp_path / "3.1.1.5_test.xlsx")
    res = extract_workbook(path)[0]
    assert res.is_valid
    assert len(res.df) == 6
    assert "Lunes > 00:00 - 05:59" in set(res.df["categoria"])
    assert "Martes > 00:00 - 05:59" in set(res.df["categoria"])


def test_extract_grafico_with_blank_gap_before_footer(tmp_path: Path) -> None:
    """Layout 13.4.1.1: GRÁFICO N° header and blank rows between data and footer."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "13.4.1.1"
    ws["A2"] = "GRÁFICO N° 13.4.1.1"
    ws["A3"] = "BOLIVIA: TASA DE SERVIDORES POLICIALES, POR DEPARTAMENTO, 2024"
    ws["A4"] = "(Por 1000 habitantes)"
    ws["A5"], ws["B5"] = "Departamento", 2024
    ws["A6"], ws["B6"] = "NACIONAL", 2.7816
    ws["A7"], ws["B7"] = "Pando", 7.028

    ws["A11"] = "Elaboración: OBSCD."
    ws["A12"] = "Fuente: Policía Boliviana."

    path = _save_wb(wb, tmp_path / "13.4.1.1_test.xlsx")
    res = extract_workbook(path)[0]
    assert res.is_valid
    assert len(res.df) == 2
    assert res.metadata is not None
    assert res.metadata.row_end == 7
    assert res.df.loc[res.df["categoria_hoja"] == "NACIONAL", "es_total"].all()
