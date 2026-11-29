"""Command-line interface for the OBSCD E-Dossier ETL pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .crawler import DEFAULT_START_URL
from publicacion.validacion import validate_okf_bundle
from .pipeline import run_crawl, run_download, run_extract
from .pipeline import DESCARGA, INTERMEDIOS
from .viewer import run_viewer


def publicar() -> dict:
    """Construye datos/, las partes generadas de docs/ y llms.txt (paquete `publicacion`).

    Import local: la publicación lee mantenimiento/intermedios/ y no forma parte de la extracción.
    """
    from publicacion import publicar as construir

    return construir()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="obscd-etl",
        description="Crawl, download, and normalize OBSCD E-Dossier spreadsheets with unpivotr.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_crawl = subparsers.add_parser("crawl", help="Crawl OBSCD E-Dossier and build catalog.")
    p_crawl.add_argument("--url", default=DEFAULT_START_URL, help="Start URL of E-Dossier.")
    p_crawl.add_argument("--workers", type=int, default=6, help="Concurrent HTTP workers.")

    p_dl = subparsers.add_parser("download", help="Download spreadsheets listed in catalog.")
    p_dl.add_argument("--force", action="store_true", help="Re-download existing files.")
    p_dl.add_argument("--workers", type=int, default=8, help="Concurrent download workers.")

    subparsers.add_parser("extract", help="Extract and verify spreadsheets using unpivotr.")

    p_run = subparsers.add_parser(
        "run", help="Execute crawl, download, extract, and publicar end-to-end."
    )
    p_run.add_argument("--url", default=DEFAULT_START_URL, help="Start URL of E-Dossier.")
    p_run.add_argument("--force", action="store_true", help="Re-download existing files.")
    p_run.add_argument("--workers", type=int, default=8, help="Concurrent download workers.")

    p_view = subparsers.add_parser("viewer", help="Launch local verification web viewer.")
    p_view.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    p_view.add_argument("--port", type=int, default=8080, help="Bind port (default: 8080).")
    p_view.add_argument("--open", action="store_true", help="Open browser automatically.")

    subparsers.add_parser(
        "publicar",
        help="Build the published tree datos/, its catalog, and llms.txt from mantenimiento/intermedios/.",
    )

    p_vokf = subparsers.add_parser(
        "validate-okf", help="Validate the published tree datos/ (OKF v0.2 concepts and packages)."
    )
    p_vokf.add_argument(
        "--project-root", type=Path, default=Path("."), help="Project root directory."
    )
    p_vokf.add_argument(
        "--strict", action="store_true", help="Treat warnings as non-zero exit status."
    )
    p_vokf.add_argument(
        "--bundle-dir",
        type=Path,
        default=None,
        help="Tree to validate (default: <project-root>/datos): every readme.md concept and "
        "every datapackage.json below it.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "crawl":
        entries = run_crawl(start_url=args.url, max_workers=args.workers)
        payload = {"discovered_files": len(entries), "catalog": "src/extraccion/descarga/catalog.json"}
        print(json.dumps(payload))
        return 0

    if args.command == "download":
        manifest = run_download(force=args.force, max_workers=args.workers)
        ok = sum(1 for m in manifest if m["status"] in ("ok", "skipped"))
        err = sum(1 for m in manifest if m["status"] == "error")
        print(json.dumps({"downloaded_or_cached": ok, "errors": err}))
        return 1 if err else 0

    if args.command == "extract":
        summary = run_extract()
        compact = {k: v for k, v in summary.items() if k != "failed_sheets"}
        print(json.dumps(compact, ensure_ascii=False, indent=2))
        return 0

    if args.command == "run":
        entries = run_crawl(start_url=args.url, max_workers=min(args.workers, 6))
        manifest = run_download(force=args.force, max_workers=args.workers)
        summary = run_extract()
        datos_info = publicar()
        compact = {k: v for k, v in summary.items() if k != "failed_sheets"}
        compact["discovered_files"] = len(entries)
        compact["download_errors"] = sum(1 for m in manifest if m["status"] == "error")
        compact["datos"] = datos_info
        print(json.dumps(compact, ensure_ascii=False, indent=2))
        return 0

    if args.command == "publicar":
        print(json.dumps(publicar(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "validate-okf":
        bundle = args.bundle_dir if args.bundle_dir is not None else args.project_root / "datos"
        report = validate_okf_bundle(bundle, packages_root=bundle)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        has_fail = not report["valid"] or (args.strict and report["total_warnings"] > 0)
        return 1 if has_fail else 0

    if args.command == "viewer":
        run_viewer(descarga=DESCARGA, intermedios=INTERMEDIOS, host=args.host, port=args.port, open_browser=args.open)
        return 0

    return 1
