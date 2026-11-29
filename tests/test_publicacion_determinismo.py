"""Pruebas de determinismo: fecha de generación fija y hashes declarados."""

from __future__ import annotations

import hashlib
import json
import re

import pytest
import yaml

from publicacion import paquetes
from publicacion.paquetes import DATOS, ROOT, fecha_generacion


def _sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_generadores_sin_reloj():
    for modulo in (ROOT / "src" / "publicacion").glob("*.py"):
        texto = modulo.read_text(encoding="utf-8")
        assert not re.search(r"datetime\.now|date\.today|time\.time\(|import random|uuid", texto), modulo.name


def test_fecha_source_date_epoch(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1795824000")
    assert fecha_generacion() == "2026-11-28T00:00:00Z"


def test_fecha_log(monkeypatch, tmp_path):
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    log = tmp_path / "log.md"
    log.write_text("# Bitácora\n\n## 2026-11-27\n\n* a\n\n## 2026-12-01\n\n* b\n", encoding="utf-8")
    monkeypatch.setattr(paquetes, "LOG", log)
    assert fecha_generacion() == "2026-12-01T00:00:00Z"
    log.write_text("# Bitácora\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        fecha_generacion()


def test_fecha_publicada_igual_a_log(monkeypatch):
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    fecha = fecha_generacion()
    for readme in DATOS.glob("*/*/readme.md"):
        assert f"updated_at: '{fecha}'" in readme.read_text(encoding="utf-8"), readme
    for doc in ("docs/fuentes.md", "mantenimiento/trazabilidad.md"):
        assert f"Fecha de generación: {fecha}." in (ROOT / doc).read_text(encoding="utf-8")


def test_hashes_declarados():
    for dp in DATOS.glob("*/*/datapackage.json"):
        paquete = json.loads(dp.read_text(encoding="utf-8"))
        for recurso in paquete["resources"]:
            archivo = dp.parent / recurso["path"]
            assert recurso["hash"] == f"sha256:{_sha(archivo)}", archivo
            assert recurso["bytes"] == archivo.stat().st_size, archivo
        for fuente in paquete.get("x-fuente", {}).get("archivos", []):
            if "sha256" in fuente:
                assert fuente["sha256"] == _sha(ROOT / fuente["path"]), fuente["path"]
        frontmatter = yaml.safe_load((dp.parent / "readme.md").read_text(encoding="utf-8").split("---\n")[1])
        for paso in frontmatter["lineage"]["transformations"]:
            assert paso["hash"] == f"sha256:{_sha(ROOT / paso['tool'])}", dp.parent
