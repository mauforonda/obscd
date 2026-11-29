"""Pipeline orchestration and output generation for OBSCD E-Dossier ETL."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from unpivotr import to_slug

from .crawler import (
    DEFAULT_START_URL,
    DossierFile,
    crawl_dossier,
    download_catalog,
    load_catalog,
    save_catalog,
)
from .extractor import ExtractionResult, extract_workbook
from .semantics import build_dimension_tables, enrich_dataframe

ROOT = Path(__file__).resolve().parents[2]
DESCARGA = ROOT / "src" / "extraccion" / "descarga"
INTERMEDIOS = ROOT / "mantenimiento" / "intermedios"


def run_crawl(
    start_url: str = DEFAULT_START_URL,
    max_workers: int = 6,
) -> list[DossierFile]:
    """Crawl the OBSCD E-Dossier site and write catalog.json / catalog.csv."""
    return crawl_dossier(start_url=start_url, max_workers=max_workers, catalog_dir=DESCARGA)


def run_download(
    force: bool = False,
    max_workers: int = 8,
) -> list[dict[str, Any]]:
    """Download all spreadsheets listed in DESCARGA/catalog.json into DESCARGA/raw/."""
    catalog_path = DESCARGA / "catalog.json"
    if not catalog_path.exists():
        raise FileNotFoundError(f"Catalogo no encontrado: {catalog_path}. Ejecute 'crawl' primero.")

    entries = load_catalog(catalog_path)
    results = download_catalog(
        entries=entries,
        raw_dir=DESCARGA / "raw",
        force=force,
        max_workers=max_workers,
    )
    save_catalog(entries, DESCARGA)

    manifest_path = DESCARGA / "download_manifest.json"
    manifest_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


def _collect_inputs() -> list[tuple[Path, dict[str, Any]]]:
    catalog_path = DESCARGA / "catalog.json"
    items: list[tuple[Path, dict[str, Any]]] = []
    seen: set[Path] = set()

    if catalog_path.exists():
        for entry in load_catalog(catalog_path):
            if entry.local_path:
                p = Path(entry.local_path)
                if p.exists() and p not in seen:
                    seen.add(p)
                    items.append((p, entry.to_dict()))

    raw_dir = DESCARGA / "raw"
    if raw_dir.exists():
        for p in sorted(raw_dir.rglob("*.xlsx")):
            if p not in seen:
                seen.add(p)
                items.append((p, {"apartado_title": p.parent.name, "subapartado_title": ""}))

    return items


def run_extract() -> dict[str, Any]:
    """Extract all downloaded spreadsheets using unpivotr and emit tidy datasets + audit."""
    inputs = _collect_inputs()
    if not inputs:
        raise FileNotFoundError(f"No se encontraron archivos .xlsx en {DESCARGA / 'raw'}.")

    processed_dir = INTERMEDIOS
    by_apartado_dir = processed_dir / "por_apartado"
    processed_dir.mkdir(parents=True, exist_ok=True)
    by_apartado_dir.mkdir(parents=True, exist_ok=True)

    all_frames: list[pd.DataFrame] = []
    sheet_audits: list[dict[str, Any]] = []
    file_errors: list[dict[str, str]] = []
    cuadro_notes: dict[str, str] = {}

    for path, meta in inputs:
        try:
            results: list[ExtractionResult] = extract_workbook(path, catalog_meta=meta)
        except Exception as exc:
            file_errors.append({"file": str(path), "error": str(exc)})
            continue

        for res in results:
            if not res.df.empty:
                all_frames.append(res.df)
                if res.metadata and res.metadata.notas:
                    cuadro_id = str(res.df["cuadro"].iloc[0])
                    cuadro_notes[cuadro_id] = res.metadata.notas
            sheet_audits.append(
                {
                    "file": res.file_path,
                    "sheet": res.sheet_name,
                    "observations": len(res.df),
                    "is_valid": res.is_valid,
                    "error": res.error,
                    "invertibility": res.invertibility_report,
                }
            )

    if all_frames:
        combined = enrich_dataframe(pd.concat(all_frames, ignore_index=True))
    else:
        combined = pd.DataFrame()

    parquet_path = processed_dir / "obscd_dossier.parquet"
    csv_path = processed_dir / "obscd_dossier.csv"
    combined.to_parquet(parquet_path, index=False)
    combined.to_csv(csv_path, index=False)

    if not combined.empty and "apartado" in combined.columns:
        for apartado_val, group in combined.groupby("apartado", dropna=False):
            slug = to_slug(str(apartado_val or "sin_apartado")).lower() or "sin_apartado"
            group.to_csv(by_apartado_dir / f"{slug}.csv", index=False)

    catalog_path = DESCARGA / "catalog.json"
    catalog_entries = (
        [e.to_dict() for e in load_catalog(catalog_path)] if catalog_path.exists() else []
    )
    dim_tables = build_dimension_tables(
        combined, catalog_entries=catalog_entries, cuadro_notes=cuadro_notes
    )
    dim_dir = processed_dir / "dimensiones"
    dim_dir.mkdir(parents=True, exist_ok=True)
    dim_outputs: dict[str, dict[str, Any]] = {}
    for name, dim_df in dim_tables.items():
        dim_pq = dim_dir / f"{name}.parquet"
        dim_csv = dim_dir / f"{name}.csv"
        dim_df.to_parquet(dim_pq, index=False)
        dim_df.to_csv(dim_csv, index=False)
        dim_outputs[name] = {"rows": len(dim_df), "parquet": str(dim_pq), "csv": str(dim_csv)}

    invertible_count = sum(1 for s in sheet_audits if s["is_valid"])
    failed_sheets = [s for s in sheet_audits if not s["is_valid"]]

    summary: dict[str, Any] = {
        "total_files": len(inputs),
        "file_errors_count": len(file_errors),
        "file_errors": file_errors,
        "total_sheets": len(sheet_audits),
        "invertible_sheets": invertible_count,
        "failed_sheets_count": len(failed_sheets),
        "total_observations": len(combined),
        "outputs": {
            "parquet": str(parquet_path),
            "csv": str(csv_path),
            "por_apartado_dir": str(by_apartado_dir),
            "dimensiones": dim_outputs,
        },
        "failed_sheets": failed_sheets,
    }

    audit_path = processed_dir / "audit_report.json"
    audit_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary
