"""Validation of published package trees (datos/<apartado>/<paquete>/)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from publicacion.validacion import validate_okf_bundle


def _make_package(root: Path, policy: bool = True, bad_hash: bool = False) -> Path:
    pkg = root / "avasallamientos" / "denuncias_por_departamento"
    pkg.mkdir(parents=True)
    data = pkg / "dataset.parquet"
    pd.DataFrame({"departamento": ["00"], "anio": [2025], "valor": [4.0]}).to_parquet(data)

    digest = hashlib.sha256(data.read_bytes()).hexdigest()
    resource = {
        "name": "denuncias_por_departamento",
        "path": "dataset.parquet",
        "format": "parquet",
        "bytes": data.stat().st_size,
        "hash": f"sha256:{'0' * 64 if bad_hash else digest}",
    }
    if policy:
        resource["x-policy"] = "allow_all"
    (pkg / "datapackage.json").write_text(
        json.dumps({"name": "denuncias_por_departamento", "resources": [resource]}),
        encoding="utf-8",
    )
    (pkg / "readme.md").write_text(
        "---\n"
        "type: dataset\n"
        "title: Denuncias de avasallamiento por departamento\n"
        "skos:\n"
        "- https://schema.org/GovernmentData\n"
        "contracts:\n"
        "- type: datapackage\n"
        "  path: ./datapackage.json\n"
        "---\n\n"
        "# Denuncias de avasallamiento por departamento\n",
        encoding="utf-8",
    )
    return root


def _codes(report: dict) -> set[str]:
    return {issue["code"] for issue in report["issues"]}


def test_valid_package_tree_has_no_package_errors(tmp_path: Path) -> None:
    root = _make_package(tmp_path / "datos")
    report = validate_okf_bundle(root, packages_root=root)
    assert not {c for c in _codes(report) if c.startswith("DP-")}


def test_wrong_hash_is_reported(tmp_path: Path) -> None:
    root = _make_package(tmp_path / "datos", bad_hash=True)
    report = validate_okf_bundle(root, packages_root=root)
    assert "DP-HASH-MISMATCH" in _codes(report)
    assert report["valid"] is False


def test_missing_x_policy_is_reported(tmp_path: Path) -> None:
    root = _make_package(tmp_path / "datos", policy=False)
    report = validate_okf_bundle(root, packages_root=root)
    assert "DP-POLICY-MISSING" in _codes(report)
    assert report["valid"] is False
