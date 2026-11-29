"""unpivotr-based extraction and invertibility verification for OBSCD spreadsheets."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd
from unpivotr import (
    CellContext,
    Grid,
    HierarchyNode,
    TableFlattener,
    clean_number,
    clean_text,
    parse_date,
    parse_hierarchy_tree,
    to_slug,
)

CUADRO_RE = re.compile(r"^(?:cuadro|gr[aá]fico)\s*n[°ºo.]?\s*.*", re.IGNORECASE)
UNIT_RE = re.compile(r"^\([^)]+\)$")
YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
FOOTER_RE = re.compile(
    r"^(?:elaboraci[oó]n\s*:|fuente\s*:|nota\s*:|notas\s*:|"
    r"\(\d+\)\s*[:.]|\(\*\)\s*[:.]|\([pr]\)\s*[:.])",
    re.IGNORECASE,
)
TOTAL_LABELS = {"total", "nacional", "total general"}


@dataclass
class SheetMetadata:
    """Structural metadata detected on an OBSCD worksheet."""

    cuadro: str
    titulo: str
    ambito: str
    unidad: str
    dimension: str
    elaboracion: str
    fuente: str
    notas: str
    header_row: int
    sub_header_row: int | None
    row_start: int
    row_end: int
    col_start: int
    col_end: int
    title_year: int | None
    col_headers: dict[int, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ExtractionResult:
    """Result of extracting and verifying a single worksheet."""

    file_path: str
    sheet_name: str
    df: pd.DataFrame
    metadata: SheetMetadata | None
    invertibility_report: dict[str, Any]
    error: str | None = None

    @property
    def is_valid(self) -> bool:
        return self.error is None and bool(self.invertibility_report.get("is_invertible", False))


def _row_non_empty_cols(grid: Grid, row: int, max_col: int | None = None) -> list[int]:
    limit = max_col if max_col is not None else grid.max_col
    cols = []
    for c in range(1, limit + 1):
        if clean_text(grid.cell_value(row, c)):
            cols.append(c)
    return cols


def _extract_title_year(titulo: str, cuadro: str) -> int | None:
    years = YEAR_RE.findall(titulo)
    if years:
        return int(years[-1])
    years_cuadro = YEAR_RE.findall(cuadro)
    return int(years_cuadro[-1]) if years_cuadro else None


def _extract_ambito(titulo: str) -> str:
    if ":" in titulo:
        prefix = clean_text(titulo.split(":", 1)[0])
        if prefix and len(prefix) <= 60:
            return prefix
    return ""


def _resolve_col_headers(
    grid: Grid,
    header_row: int,
    sub_header_row: int | None,
) -> tuple[int, dict[int, str]]:
    """Find contiguous column end and build resolved header strings per data column."""
    col_headers: dict[int, str] = {}
    col_end = 1

    for c in range(2, grid.max_col + 1):
        top_raw = clean_text(grid.cell_value(header_row, c))
        if sub_header_row is not None:
            sub_raw = clean_text(grid.cell_value(sub_header_row, c))
            top_filled = clean_text(grid.row_ffill(header_row, c))
            if not top_raw and not sub_raw:
                break
            if sub_raw and top_filled:
                label = f"{top_filled} - {sub_raw}" if top_filled != sub_raw else sub_raw
            else:
                label = sub_raw or top_filled
        else:
            if not top_raw:
                break
            label = top_raw

        col_headers[c] = label
        col_end = c

    return col_end, col_headers


def detect_table_structure(grid: Grid) -> SheetMetadata:
    """Detect OBSCD table boundaries, headers, title, unit, and footer metadata."""
    if grid.max_row == 0 or grid.max_col < 2:
        raise ValueError(f"Hoja vacía o sin columnas de datos: {grid.sheet_name}")

    cuadro = ""
    cuadro_row: int | None = None
    titulo = ""
    titulo_row: int | None = None
    unidad = ""
    unidad_row: int | None = None

    scan_limit = min(grid.max_row, 15)
    for r in range(1, scan_limit + 1):
        c1 = clean_text(grid.cell_value(r, 1))
        if not c1:
            continue
        if not cuadro and CUADRO_RE.match(c1):
            cuadro = c1
            cuadro_row = r
            continue
        if not unidad and UNIT_RE.match(c1):
            unidad = c1.strip("()").strip()
            unidad_row = r
            continue

    # Title sits between cuadro_row and header_row (or first descriptive col-1 row before header)
    search_start = (cuadro_row + 1) if cuadro_row else 1
    search_end = unidad_row if unidad_row else scan_limit
    for r in range(search_start, search_end + 1):
        c1 = clean_text(grid.cell_value(r, 1))
        if not c1 or r == unidad_row:
            continue
        # Candidate header row usually has multiple non-empty columns in row r
        non_empty = _row_non_empty_cols(grid, r)
        if len(non_empty) >= 2 and 1 in non_empty:
            # Verify whether this looks like a title merged vs actual header
            c2_val = clean_text(grid.cell_value(r, 2))
            if c2_val:
                break
        if not titulo:
            titulo = c1
            titulo_row = r

    # Locate header row: first row after metadata where col 1 and col 2 have text
    header_search_start = (
        max(
            (r for r in (cuadro_row, titulo_row, unidad_row) if r is not None),
            default=0,
        )
        + 1
    )
    header_row: int | None = None
    for r in range(header_search_start, min(grid.max_row, header_search_start + 10) + 1):
        c1 = clean_text(grid.cell_value(r, 1))
        c2 = clean_text(grid.cell_value(r, 2))
        if c1 and c2:
            header_row = r
            break

    # Fallback: scan top 15 rows for any row with >= 2 contiguous non-empty columns starting at 1
    if header_row is None:
        for r in range(1, scan_limit + 1):
            c1 = clean_text(grid.cell_value(r, 1))
            c2 = clean_text(grid.cell_value(r, 2))
            if c1 and c2:
                header_row = r
                break

    if header_row is None:
        raise ValueError(f"No se encontró fila de encabezados en la hoja '{grid.sheet_name}'.")

    # Detect optional 2-level column header (e.g., empty col 1 on next row, subheaders in col >= 2)
    sub_header_row: int | None = None
    next_r = header_row + 1
    if next_r <= grid.max_row:
        next_c1 = clean_text(grid.cell_value(next_r, 1))
        next_c2 = clean_text(grid.cell_value(next_r, 2))
        if not next_c1 and next_c2 and clean_number(next_c2) is None:
            sub_header_row = next_r

    col_end, col_headers = _resolve_col_headers(grid, header_row, sub_header_row)
    if col_end < 2 or not col_headers:
        raise ValueError(f"No se encontraron columnas de valores en '{grid.sheet_name}'.")

    row_start = (sub_header_row or header_row) + 1

    # Detect footer lines and last non-empty data row
    elaboracion = ""
    fuente = ""
    notas_list: list[str] = []
    footer_start: int | None = None

    for r in range(row_start, grid.max_row + 1):
        c1 = clean_text(grid.cell_value(r, 1))
        if c1 and FOOTER_RE.match(c1):
            footer_start = r
            break

    if footer_start is not None:
        for r in range(footer_start, grid.max_row + 1):
            c1 = clean_text(grid.cell_value(r, 1))
            if not c1:
                continue
            low = c1.lower()
            if low.startswith("elaboración:") or low.startswith("elaboracion:"):
                elaboracion = c1.split(":", 1)[1].strip()
            elif low.startswith("fuente:"):
                fuente = c1.split(":", 1)[1].strip()
            else:
                notas_list.append(c1)
        data_limit = footer_start - 1
    else:
        data_limit = grid.max_row

    # Trim trailing blank rows between last data row and footer
    row_end = row_start - 1
    for r in range(data_limit, row_start - 1, -1):
        has_label = bool(clean_text(grid.cell_value(r, 1)))
        has_val = any(clean_text(grid.cell_value(r, c)) for c in range(2, col_end + 1))
        if has_label or has_val:
            row_end = r
            break

    if row_end < row_start:
        raise ValueError(f"Rango de datos vacío en '{grid.sheet_name}'.")

    dimension = clean_text(grid.cell_value(header_row, 1))
    return SheetMetadata(
        cuadro=cuadro,
        titulo=titulo,
        ambito=_extract_ambito(titulo),
        unidad=unidad,
        dimension=dimension,
        elaboracion=elaboracion,
        fuente=fuente,
        notas=" | ".join(notas_list),
        header_row=header_row,
        sub_header_row=sub_header_row,
        row_start=row_start,
        row_end=row_end,
        col_start=2,
        col_end=col_end,
        title_year=_extract_title_year(titulo, cuadro),
        col_headers=col_headers,
    )


def _disambiguate_hierarchy(
    nodes: dict[int, HierarchyNode],
) -> dict[int, tuple[HierarchyNode, str]]:
    """Ensure every row in hierarchy maps to a unique path slug."""
    counts: dict[str, int] = {}
    resolved: dict[int, tuple[HierarchyNode, str]] = {}
    for r in sorted(nodes):
        node = nodes[r]
        base = node.path_slug or f"ROW_{r}"
        seen = counts.get(base, 0) + 1
        counts[base] = seen
        unique_slug = base if seen == 1 else f"{base}_{seen}"
        resolved[r] = (node, unique_slug)
    return resolved


def _resolve_column_dates(
    col_headers: dict[int, str],
    title_year: int | None,
) -> tuple[dict[int, str], bool]:
    """Resolve ISO date per column header and whether column slug must be included in series ID."""
    col_dates: dict[int, str] = {}
    all_dates_parsed = True

    for col_idx, label in col_headers.items():
        parsed = parse_date(label, default_year=title_year)
        if parsed is None:
            all_dates_parsed = False
            parsed = f"{title_year}-01-01" if title_year else "1900-01-01"
        col_dates[col_idx] = parsed

    unique_dates = len(set(col_dates.values())) == len(col_dates)
    need_col_in_id = (not all_dates_parsed) or (not unique_dates)
    return col_dates, need_col_in_id


def _derive_table_id(meta: SheetMetadata, file_path: Path, sheet_name: str) -> str:
    if meta.cuadro:
        m = re.search(r"(\d+(?:\.\d+)+)", meta.cuadro)
        if m:
            return m.group(1)
    if re.search(r"^\d+(?:\.\d+)+$", sheet_name.strip()):
        return sheet_name.strip()
    return to_slug(file_path.stem)


def extract_sheet(
    file_path: Path | str,
    sheet_name: str,
    catalog_meta: dict[str, Any] | None = None,
) -> ExtractionResult:
    """Extract a single OBSCD worksheet into tidy format and verify bijective invertibility."""
    path = Path(file_path)
    cat = catalog_meta or {}

    try:
        grid = Grid.from_excel(path, sheet_name=sheet_name)
        meta = detect_table_structure(grid)
    except Exception as exc:
        return ExtractionResult(
            file_path=str(path),
            sheet_name=sheet_name,
            df=pd.DataFrame(),
            metadata=None,
            invertibility_report={"is_invertible": False, "error": str(exc)},
            error=str(exc),
        )

    try:
        # Must pass Path to parse_hierarchy_tree so openpyxl alignment.indent is inspected
        raw_hierarchy = parse_hierarchy_tree(
            path,
            sheet_name=sheet_name,
            col_idx=1,
            row_start=meta.row_start,
            row_end=meta.row_end,
        )
        hierarchy = _disambiguate_hierarchy(raw_hierarchy)
        col_dates, need_col_in_id = _resolve_column_dates(meta.col_headers, meta.title_year)
        table_id = _derive_table_id(meta, path, sheet_name)
        table_slug = to_slug(table_id)

        def row_filter(ctx: CellContext) -> bool:
            return ctx.row in hierarchy and ctx.col in meta.col_headers

        def resolve_id(ctx: CellContext) -> str:
            _, path_slug = hierarchy[ctx.row]
            if need_col_in_id:
                col_slug = to_slug(meta.col_headers[ctx.col])
                return f"{table_slug}__{path_slug}__{col_slug}"
            return f"{table_slug}__{path_slug}"

        def resolve_date(ctx: CellContext) -> str:
            return col_dates[ctx.col]

        def resolve_parent_text(ctx: CellContext) -> str:
            node, _ = hierarchy[ctx.row]
            parts = [p.strip() for p in node.path_text.split(">")]
            return parts[-2] if len(parts) > 1 else ""

        def resolve_is_total(ctx: CellContext) -> bool:
            node, _ = hierarchy[ctx.row]
            return node.text.strip().lower() in TOTAL_LABELS

        def resolve_is_preliminar(ctx: CellContext) -> bool:
            hdr = meta.col_headers[ctx.col]
            return bool(re.search(r"\(p\)", hdr, re.IGNORECASE))

        flattener = (
            TableFlattener(table_id)
            .from_grid(grid)
            .data_bounds(
                row_start=meta.row_start,
                col_start=meta.col_start,
                row_end=meta.row_end,
                col_end=meta.col_end,
            )
            .filter(row_filter)
            .bind("id", resolve_id)
            .bind("fecha", resolve_date)
            .bind("cuadro", table_id)
            .bind("apartado", cat.get("apartado_title", ""))
            .bind("subapartado", cat.get("subapartado_title", ""))
            .bind("ambito", meta.ambito)
            .bind("dimension", meta.dimension)
            .bind("categoria", lambda ctx: hierarchy[ctx.row][0].path_text)
            .bind("categoria_padre", resolve_parent_text)
            .bind("categoria_hoja", lambda ctx: hierarchy[ctx.row][0].text)
            .bind("nivel", lambda ctx: hierarchy[ctx.row][0].depth)
            .bind("es_total", resolve_is_total)
            .bind("anio", lambda ctx: int(col_dates[ctx.col][:4]))
            .bind("preliminar", resolve_is_preliminar)
            .bind("columna_header", lambda ctx: meta.col_headers[ctx.col])
            .bind("unidad", meta.unidad)
            .bind("titulo", meta.titulo)
            .bind("fuente", meta.fuente)
            .bind("elaboracion", meta.elaboracion)
            .bind("hoja", sheet_name)
            .bind("archivo", path.name)
        )

        df = flattener.to_dataframe(include_coords=True)
        report = flattener.verify_invertibility(df, tolerance=1e-4)
        report_dict = report.to_dict()

        if not df.empty:
            df = df.rename(columns={"_row": "excel_row", "_col": "excel_col"})

        return ExtractionResult(
            file_path=str(path),
            sheet_name=sheet_name,
            df=df,
            metadata=meta,
            invertibility_report=report_dict,
            error=None if report.is_invertible else report.summary,
        )
    except Exception as exc:
        return ExtractionResult(
            file_path=str(path),
            sheet_name=sheet_name,
            df=pd.DataFrame(),
            metadata=meta,
            invertibility_report={"is_invertible": False, "error": str(exc)},
            error=str(exc),
        )


def extract_workbook(
    file_path: Path | str,
    catalog_meta: dict[str, Any] | None = None,
) -> list[ExtractionResult]:
    """Extract all visible, non-empty worksheets from an Excel workbook."""
    path = Path(file_path)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet_names = [
            ws.title for ws in wb.worksheets if getattr(ws, "sheet_state", "visible") == "visible"
        ]
    finally:
        wb.close()

    results: list[ExtractionResult] = []
    for name in sheet_names:
        results.append(extract_sheet(path, name, catalog_meta=catalog_meta))
    return results
