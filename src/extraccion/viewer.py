"""Local web viewer backend for verifying OBSCD E-Dossier ETL accuracy."""

from __future__ import annotations

import json
import math
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import openpyxl
import pandas as pd
from unpivotr import clean_number, clean_text, col_to_letter

from .crawler import DossierFile, load_catalog
from .extractor import extract_sheet
from publicacion.validacion import validate_okf_bundle

STATIC_HTML_PATH = Path(__file__).resolve().parent / "static" / "viewer.html"


def _sanitize_json(obj: Any) -> Any:
    """Recursively convert NaN/inf and numpy/pandas scalars into strict JSON-safe values."""
    if obj is None:
        return None
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, int):
        return int(obj)
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json(v) for v in obj]
    if pd.isna(obj):
        return None
    if hasattr(obj, "item"):
        return _sanitize_json(obj.item())
    return str(obj)


def _json_bytes(payload: Any) -> bytes:
    clean = _sanitize_json(payload)
    return json.dumps(clean, ensure_ascii=False, allow_nan=False).encode("utf-8")


ROOT_REPO = Path(__file__).resolve().parents[2]


class ViewerDataStore:
    """In-memory index of OBSCD catalog, Parquet dataset, and audit report."""

    def __init__(self, descarga: Path, intermedios: Path) -> None:
        self.descarga = Path(descarga)
        self.intermedios = Path(intermedios)
        self._lock = threading.Lock()
        self._detail_cache: dict[int, dict[str, Any]] = {}

        parquet_path = self.intermedios / "obscd_dossier.parquet"
        audit_path = self.intermedios / "audit_report.json"
        catalog_path = self.descarga / "catalog.json"

        self.df = pd.read_parquet(parquet_path) if parquet_path.exists() else pd.DataFrame()
        self.audit: dict[str, Any] = (
            json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
        )
        self.catalog: list[DossierFile] = (
            load_catalog(catalog_path) if catalog_path.exists() else []
        )

        self._grouped: dict[tuple[str, str], pd.DataFrame] = {}
        self._by_archivo: dict[str, pd.DataFrame] = {}
        if not self.df.empty:
            for (archivo, apartado), group in self.df.groupby(
                ["archivo", "apartado"], dropna=False, sort=False
            ):
                self._grouped[(str(archivo), str(apartado))] = group.reset_index(drop=True)
            for archivo, group in self.df.groupby("archivo", dropna=False, sort=False):
                self._by_archivo[str(archivo)] = group.reset_index(drop=True)

        self._failed_keys: set[tuple[str, str]] = set()
        for failed in self.audit.get("failed_sheets", []):
            fname = Path(str(failed.get("file", ""))).name
            sheet = str(failed.get("sheet", ""))
            self._failed_keys.add((fname, sheet))

        self.items: list[dict[str, Any]] = self._build_items()

    def _resolve_local_path(self, raw_path: str) -> Path:
        p = Path(raw_path)
        if p.exists():
            return p
        if not p.is_absolute():
            candidate = ROOT_REPO / p
            if candidate.exists():
                return candidate
        return p

    def _build_items(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []

        if self.catalog:
            for idx, entry in enumerate(self.catalog):
                archivo = Path(entry.local_path).name if entry.local_path else entry.filename
                apartado = entry.apartado_title
                sub_df = self._grouped.get((archivo, apartado))
                if sub_df is None:
                    sub_df = self._by_archivo.get(archivo, pd.DataFrame())
                items.append(
                    self._summarize_item(
                        idx=idx,
                        sub_df=sub_df,
                        archivo=archivo,
                        apartado=apartado,
                        subapartado=entry.subapartado_title,
                        local_path=entry.local_path,
                        url=entry.url,
                    )
                )
            return items

        # Fallback if catalog.json is absent: index directly from Parquet groups
        for idx, ((archivo, apartado), sub_df) in enumerate(self._grouped.items()):
            items.append(
                self._summarize_item(
                    idx=idx,
                    sub_df=sub_df,
                    archivo=archivo,
                    apartado=apartado,
                    subapartado="",
                    local_path=str(self.descarga / "raw" / archivo),
                    url="",
                )
            )
        return items

    def _summarize_item(
        self,
        idx: int,
        sub_df: pd.DataFrame,
        archivo: str,
        apartado: str,
        subapartado: str,
        local_path: str,
        url: str,
    ) -> dict[str, Any]:
        if sub_df.empty:
            return {
                "idx": idx,
                "cuadro": "",
                "titulo": archivo,
                "apartado": apartado,
                "subapartado": subapartado,
                "ambito": "",
                "dimension": "",
                "unidad": "",
                "fuente": "",
                "archivo": archivo,
                "local_path": local_path,
                "url": url,
                "hoja": "",
                "observations": 0,
                "min_anio": None,
                "max_anio": None,
                "has_hierarchy": False,
                "has_preliminar": False,
                "has_total": False,
                "is_valid": False,
            }

        first = sub_df.iloc[0]
        hoja = str(first.get("hoja", ""))
        is_failed = (archivo, hoja) in self._failed_keys
        return {
            "idx": idx,
            "cuadro": str(first.get("cuadro", "")),
            "titulo": str(first.get("titulo", "")),
            "apartado": str(first.get("apartado", apartado)),
            "subapartado": str(first.get("subapartado", subapartado)),
            "ambito": str(first.get("ambito", "")),
            "dimension": str(first.get("dimension", "")),
            "unidad": str(first.get("unidad", "")),
            "fuente": str(first.get("fuente", "")),
            "archivo": archivo,
            "local_path": local_path,
            "url": url,
            "hoja": hoja,
            "dimension_id": str(first.get("dimension_id", "")),
            "sujeto_estadistico": str(first.get("sujeto_estadistico", "")),
            "ambito_iso": str(first.get("ambito_iso", "")),
            "unidad_id": str(first.get("unidad_id", "")),
            "observations": int(len(sub_df)),
            "min_anio": int(sub_df["anio"].min()) if "anio" in sub_df else None,
            "max_anio": int(sub_df["anio"].max()) if "anio" in sub_df else None,
            "has_hierarchy": bool((sub_df["nivel"] > 0).any()) if "nivel" in sub_df else False,
            "has_preliminar": bool(sub_df["preliminar"].any()) if "preliminar" in sub_df else False,
            "has_total": bool(sub_df["es_total"].any()) if "es_total" in sub_df else False,
            "is_valid": not is_failed,
        }

    def get_overview(self) -> dict[str, Any]:
        """Return global KPIs, aggregated breakdowns, and item index."""
        by_apartado: list[dict[str, Any]] = []
        by_unidad: list[dict[str, Any]] = []
        by_anio: list[dict[str, Any]] = []

        if not self.df.empty:
            ap_df = (
                self.df.groupby("apartado", dropna=False)
                .agg(observations=("valor", "size"), cuadros=("cuadro", "nunique"))
                .reset_index()
                .sort_values("apartado")
            )
            by_apartado = ap_df.to_dict(orient="records")

            un_df = (
                self.df.groupby("unidad", dropna=False)
                .agg(observations=("valor", "size"), cuadros=("cuadro", "nunique"))
                .reset_index()
                .sort_values("observations", ascending=False)
            )
            by_unidad = un_df.to_dict(orient="records")

            an_df = (
                self.df.groupby("anio", dropna=False)
                .agg(observations=("valor", "size"))
                .reset_index()
                .sort_values("anio")
            )
            by_anio = an_df.to_dict(orient="records")

        summary = {
            "total_files": int(self.audit.get("total_files", len(self.items))),
            "total_sheets": int(self.audit.get("total_sheets", len(self.items))),
            "invertible_sheets": int(
                self.audit.get(
                    "invertible_sheets",
                    sum(1 for it in self.items if it["is_valid"]),
                )
            ),
            "failed_sheets_count": int(self.audit.get("failed_sheets_count", 0)),
            "total_observations": int(self.audit.get("total_observations", len(self.df))),
            "min_anio": int(self.df["anio"].min()) if not self.df.empty else None,
            "max_anio": int(self.df["anio"].max()) if not self.df.empty else None,
            "apartados_count": len(by_apartado),
        }

        return {
            "summary": summary,
            "by_apartado": by_apartado,
            "by_unidad": by_unidad,
            "by_anio": by_anio,
            "items": self.items,
        }

    def get_okf_summary(self) -> dict[str, Any]:
        """Return validation status of the published tree datos/, llms.txt, and dimension counts."""
        root = ROOT_REPO
        datos_dir = root / "datos"
        llms = root / "llms.txt"
        if not datos_dir.is_dir():
            return {"available": False}

        report = validate_okf_bundle(datos_dir, packages_root=datos_dir)
        llms_title = None
        if llms.is_file():
            primera = llms.read_text(encoding="utf-8").splitlines()[:1]
            llms_title = primera[0].lstrip("# ").strip() if primera else None
        dim_dir = self.intermedios / "dimensiones"
        dim_counts: dict[str, int] = {}
        if dim_dir.is_dir():
            for pq in sorted(dim_dir.glob("*.parquet")):
                dim_counts[pq.stem] = len(pd.read_parquet(pq))

        return {
            "available": True,
            "validation": report,
            "packages": len(list(datos_dir.glob("*/*/datapackage.json"))),
            "llms_txt": llms.is_file(),
            "llms_title": llms_title,
            "dimensions": dim_counts,
        }

    def get_sheet_detail(self, idx: int) -> dict[str, Any]:
        """Inspect original Excel grid alongside unpivotr-extracted tidy observations."""
        if idx < 0 or idx >= len(self.items):
            raise KeyError(f"Sheet index {idx} out of range.")

        with self._lock:
            cached = self._detail_cache.get(idx)
            if cached is not None:
                return cached

        item = self.items[idx]
        path = self._resolve_local_path(item["local_path"])
        if not path.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {path}")

        pq_df = self._grouped.get((item["archivo"], item["apartado"]))
        if pq_df is None:
            pq_df = self._by_archivo.get(item["archivo"], pd.DataFrame())

        wb = openpyxl.load_workbook(path, data_only=True)
        try:
            sheet_name = item["hoja"] if item["hoja"] in wb.sheetnames else wb.active.title
            ws = wb[sheet_name]

            # Compute compact bounding box of non-empty cells to avoid huge empty styled borders
            eff_max_row = 1
            eff_max_col = 1
            raw_cells: dict[tuple[int, int], tuple[Any, int, bool]] = {}
            for r in range(1, ws.max_row + 1):
                for c in range(1, ws.max_column + 1):
                    cell = ws.cell(row=r, column=c)
                    val = cell.value
                    if val is not None and str(val).strip() != "":
                        eff_max_row = max(eff_max_row, r)
                        eff_max_col = max(eff_max_col, c)
                        indent = (
                            int(cell.alignment.indent)
                            if (cell.alignment and cell.alignment.indent)
                            else 0
                        )
                        bold = bool(cell.font and cell.font.bold)
                        raw_cells[(r, c)] = (val, indent, bold)
        finally:
            wb.close()

        live_res = extract_sheet(
            path,
            sheet_name=sheet_name,
            catalog_meta={
                "apartado_title": item["apartado"],
                "subapartado_title": item["subapartado"],
            },
        )
        meta = live_res.metadata
        live_df = live_res.df

        parquet_match = _compare_parquet_and_live(pq_df, live_df)
        active_df = pq_df if not pq_df.empty else live_df

        records: list[dict[str, Any]] = []
        coord_to_obs: dict[tuple[int, int], int] = {}
        if not active_df.empty:
            raw_records = active_df.to_dict(orient="records")
            for obs_idx, rec in enumerate(raw_records):
                r_num = int(rec["excel_row"])
                c_num = int(rec["excel_col"])
                coord_to_obs[(r_num, c_num)] = obs_idx
                records.append(rec)

        grid_rows: list[list[dict[str, Any]]] = []
        outside_numeric_cells: list[dict[str, Any]] = []
        header_rows = set()
        if meta is not None:
            header_rows.add(meta.header_row)
            if meta.sub_header_row is not None:
                header_rows.add(meta.sub_header_row)

        for r in range(1, eff_max_row + 1):
            row_cells: list[dict[str, Any]] = []
            for c in range(1, eff_max_col + 1):
                val, indent, bold = raw_cells.get((r, c), (None, 0, False))
                obs_index = coord_to_obs.get((r, c))
                zone = _classify_cell(r, c, val, meta, header_rows, obs_index)

                if zone == "outside_numeric":
                    outside_numeric_cells.append(
                        {
                            "row": r,
                            "col": c,
                            "address": f"{col_to_letter(c)}{r}",
                            "raw_value": val,
                        }
                    )

                cell_obj: dict[str, Any] = {
                    "row": r,
                    "col": c,
                    "address": f"{col_to_letter(c)}{r}",
                    "val": val,
                    "zone": zone,
                    "indent": indent,
                    "bold": bold,
                }
                if obs_index is not None:
                    cell_obj["obs_index"] = obs_index
                row_cells.append(cell_obj)
            grid_rows.append(row_cells)

        total_checks = _compute_total_checks(records, meta.unidad if meta else item["unidad"])

        detail = {
            "item": item,
            "metadata": meta.to_dict() if meta else None,
            "invertibility": live_res.invertibility_report,
            "parquet_match": parquet_match,
            "grid": {
                "max_row": eff_max_row,
                "max_col": eff_max_col,
                "col_letters": [col_to_letter(c) for c in range(1, eff_max_col + 1)],
                "rows": grid_rows,
            },
            "records": records,
            "outside_numeric_cells": outside_numeric_cells,
            "total_checks": total_checks,
        }

        with self._lock:
            self._detail_cache[idx] = detail
        return detail


def _classify_cell(
    r: int,
    c: int,
    val: Any,
    meta: Any,
    header_rows: set[int],
    obs_index: int | None,
) -> str:
    text = clean_text(val)
    if meta is None:
        return "raw" if text else "empty"

    if r in header_rows and 1 <= c <= meta.col_end:
        return "header"
    if r < meta.header_row:
        if text:
            return "meta"
        return "empty"
    if meta.row_start <= r <= meta.row_end:
        if c == 1:
            return "label" if text else "empty"
        if meta.col_start <= c <= meta.col_end:
            return "data_extracted" if obs_index is not None else "data_empty"
        if clean_number(val) is not None:
            return "outside_numeric"
        return "outside_text" if text else "empty"

    # r > meta.row_end
    if c == 1 and text:
        return "footer"
    if clean_number(val) is not None:
        return "outside_numeric"
    return "outside_text" if text else "empty"


def _compare_parquet_and_live(pq_df: pd.DataFrame, live_df: pd.DataFrame) -> dict[str, Any]:
    def to_coord_map(df: pd.DataFrame) -> dict[tuple[int, int], float]:
        if df.empty:
            return {}
        return {
            (int(row["excel_row"]), int(row["excel_col"])): float(row["valor"])
            for _, row in df.iterrows()
        }

    pq_map = to_coord_map(pq_df)
    live_map = to_coord_map(live_df)
    all_keys = set(pq_map) | set(live_map)
    diff_count = 0
    for k in all_keys:
        v1 = pq_map.get(k)
        v2 = live_map.get(k)
        if v1 is None or v2 is None or abs(v1 - v2) > 1e-6:
            diff_count += 1

    return {
        "ok": diff_count == 0 and len(pq_map) == len(live_map),
        "live_count": len(live_map),
        "parquet_count": len(pq_map),
        "diff_count": diff_count,
    }


def _compute_total_checks(records: list[dict[str, Any]], unidad: str) -> list[dict[str, Any]]:
    """Reconcile TOTAL row against component rows on count ('En número') sheets."""
    if unidad.strip().lower() != "en número" or not records:
        return []

    total_rows = {r["excel_row"] for r in records if r.get("es_total") and r.get("nivel", 0) == 0}
    if len(total_rows) != 1:
        return []

    total_row_num = next(iter(total_rows))
    level0_components = [
        r for r in records if r.get("nivel", 0) == 0 and r["excel_row"] != total_row_num
    ]
    if level0_components:
        comp_records = level0_components
    else:
        comp_records = [r for r in records if r.get("nivel") == 1]

    if not comp_records:
        return []

    col_order: list[str] = []
    seen_cols: set[str] = set()
    for r in sorted(records, key=lambda x: int(x["excel_col"])):
        hdr = str(r.get("columna_header", ""))
        if hdr not in seen_cols:
            seen_cols.add(hdr)
            col_order.append(hdr)

    total_by_col = {
        str(r["columna_header"]): float(r["valor"])
        for r in records
        if r["excel_row"] == total_row_num
    }
    sum_by_col: dict[str, float] = {}
    for r in comp_records:
        hdr = str(r["columna_header"])
        sum_by_col[hdr] = sum_by_col.get(hdr, 0.0) + float(r["valor"])

    checks: list[dict[str, Any]] = []
    for hdr in col_order:
        if hdr not in total_by_col:
            continue
        t_val = total_by_col[hdr]
        s_val = sum_by_col.get(hdr, 0.0)
        diff = abs(t_val - s_val)
        checks.append(
            {
                "columna_header": hdr,
                "total_value": t_val,
                "sum_components": s_val,
                "diff": diff,
                "ok": diff <= 1e-2,
            }
        )
    return checks


def create_server(
    descarga: Path,
    intermedios: Path,
    host: str = "127.0.0.1",
    port: int = 8080,
) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer serving the OBSCD verification viewer."""
    store = ViewerDataStore(descarga, intermedios)
    html_bytes = STATIC_HTML_PATH.read_bytes()

    class ViewerHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path == "/index.html":
                self._send(HTTPStatus.OK, "text/html; charset=utf-8", html_bytes)
                return

            if path == "/api/overview":
                self._send(
                    HTTPStatus.OK,
                    "application/json; charset=utf-8",
                    _json_bytes(store.get_overview()),
                )
                return

            if path == "/api/okf":
                self._send(
                    HTTPStatus.OK,
                    "application/json; charset=utf-8",
                    _json_bytes(store.get_okf_summary()),
                )
                return

            if path.startswith("/api/sheet/"):
                raw_idx = path[len("/api/sheet/") :].strip("/")
                if not raw_idx.isdigit():
                    self._send(
                        HTTPStatus.NOT_FOUND,
                        "application/json; charset=utf-8",
                        _json_bytes({"error": "Invalid sheet index"}),
                    )
                    return
                try:
                    detail = store.get_sheet_detail(int(raw_idx))
                except (KeyError, FileNotFoundError) as exc:
                    self._send(
                        HTTPStatus.NOT_FOUND,
                        "application/json; charset=utf-8",
                        _json_bytes({"error": str(exc)}),
                    )
                    return
                self._send(
                    HTTPStatus.OK,
                    "application/json; charset=utf-8",
                    _json_bytes(detail),
                )
                return

            self._send(
                HTTPStatus.NOT_FOUND,
                "application/json; charset=utf-8",
                _json_bytes({"error": "Not found"}),
            )

    return ThreadingHTTPServer((host, port), ViewerHandler)


def run_viewer(
    descarga: Path,
    intermedios: Path,
    host: str = "127.0.0.1",
    port: int = 8080,
    open_browser: bool = False,
) -> None:
    """Start the verification viewer HTTP server and block until interrupted."""
    server = create_server(descarga=descarga, intermedios=intermedios, host=host, port=port)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}/"
    print(f"OBSCD Visor activo en {url}", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
