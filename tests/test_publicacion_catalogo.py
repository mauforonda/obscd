"""Pruebas del catálogo de datos/, llms.txt, los comandos publicar y validate-okf, y el retiro del bundle OKF."""

from __future__ import annotations

import json
import re
import subprocess
import sys

import pytest

from extraccion import cli
from publicacion import catalogo
from publicacion.paquetes import APARTADOS, DATOS, ROOT

ENLACE = re.compile(r"\]\(([^)#]+)\)")


def _paquetes() -> list[str]:
    paquetes = [*APARTADOS.glob("*/*/datapackage.json"), *DATOS.glob("referencia/*/datapackage.json")]
    return sorted(p.parent.relative_to(DATOS).as_posix() for p in paquetes)


def _generados() -> dict[str, bytes]:
    rutas = [
        ROOT / "llms.txt",
        DATOS / "log.md",
        *DATOS.glob("index.md"),
        *DATOS.glob("*/index.md"),
    ]
    return {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in sorted(rutas)}


def test_catalogo_lista_cada_paquete_una_vez() -> None:
    enlaces = []
    raiz = {DATOS.resolve(), APARTADOS.resolve()}
    for idx in [DATOS / "index.md", *DATOS.glob("*/index.md"), *APARTADOS.glob("*/index.md")]:
        for destino in ENLACE.findall(idx.read_text(encoding="utf-8")):
            ruta = (idx.parent / destino).resolve()
            if ruta.name == "readme.md" and ruta.parent.parent.parent in raiz:
                enlaces.append(ruta.parent.relative_to(DATOS.resolve()).as_posix())
    assert sorted(enlaces) == _paquetes()


def test_llms_lista_cada_paquete_una_vez() -> None:
    texto = (ROOT / "llms.txt").read_text(encoding="utf-8")
    enlaces = [
        m.removeprefix("datos/").removesuffix("/readme.md")
        for m in ENLACE.findall(texto)
        if m.endswith("/readme.md")
    ]
    assert sorted(enlaces) == _paquetes()


def test_llms_sin_okf_ni_hashes_ni_campos_x() -> None:
    texto = (ROOT / "llms.txt").read_text(encoding="utf-8").lower()
    assert "okf" not in texto
    assert "sha256" not in texto
    assert not re.search(r"\bx-[a-z]", texto)
    assert not re.search(r"\b\d{4}-\d{2}-\d{2}\b", texto), "llms.txt con fecha"


def test_index_sin_frontmatter_ni_lineage() -> None:
    for idx in [DATOS / "index.md", *DATOS.glob("*/index.md")]:
        texto = idx.read_text(encoding="utf-8")
        assert not texto.lstrip().startswith("---"), idx
        assert "lineage" not in texto, idx


def test_catalogo_determinista() -> None:
    catalogo.construir()
    primero = _generados()
    catalogo.construir()
    assert _generados() == primero


def test_validate_okf_valida_datos_por_defecto(capsys) -> None:
    assert cli.main(["validate-okf", "--strict", "--project-root", str(ROOT)]) == 0
    por_defecto = json.loads(capsys.readouterr().out)
    assert cli.main(["validate-okf", "--strict", "--bundle-dir", str(ROOT / "datos")]) == 0
    explicito = json.loads(capsys.readouterr().out)
    assert por_defecto["valid"] and por_defecto["total_warnings"] == 0
    assert {k: v for k, v in por_defecto.items() if k != "target"} == {
        k: v for k, v in explicito.items() if k != "target"
    }
    assert por_defecto["concept_count"] >= len(_paquetes())


def test_comandos_publicar_sin_build_okf_ni_build_datos() -> None:
    for retirado in ("build-okf", "build-datos"):
        with pytest.raises(SystemExit):
            cli.build_parser().parse_args([retirado])
    assert cli.build_parser().parse_args(["publicar"]).command == "publicar"


def test_import_extraccion_sin_constructor_okf() -> None:
    # El constructor okf fue retirado: ningún módulo okf_builder existe ni se importa.
    codigo = (
        "import pathlib, sys, extraccion, extraccion.cli, extraccion.viewer, publicacion\n"
        "assert not [m for m in sys.modules if 'okf_builder' in m]\n"
        "carpetas = [pathlib.Path(extraccion.__file__).parent, pathlib.Path(publicacion.__file__).parent]\n"
        "assert not [p for c in carpetas for p in c.glob('okf_builder*.py')]\n"
    )
    subprocess.run([sys.executable, "-c", codigo], check=True)
    assert not (ROOT / "okf").exists()
    assert not (ROOT / "datapackage.json").exists()


def _importados(archivo) -> set[str]:
    import ast

    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres |= {a.name for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            nombres.add(nodo.module)
    return nombres


def test_dependencia_en_un_solo_sentido() -> None:
    # obscd (extracción) solo llega a publicacion desde cli.py; publicacion no importa obscd.
    for archivo in (ROOT / "src" / "obscd").glob("*.py"):
        if archivo.name != "cli.py":
            assert not any(m.split(".")[0] == "publicacion" for m in _importados(archivo)), archivo.name
    for archivo in (ROOT / "src" / "publicacion").glob("*.py"):
        assert not any(m.split(".")[0] == "obscd" for m in _importados(archivo)), archivo.name
