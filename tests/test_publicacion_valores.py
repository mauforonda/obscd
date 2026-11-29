"""Los valores de las columnas de texto con pocos valores figuran en el datapackage y en el readme."""

from __future__ import annotations

import json

import pandas as pd

from publicacion.paquetes import APARTADOS, leer_archivo_interno, COLUMNAS_SIN_LISTA_EN_README, DATOS

PAQUETES_CON_CATEGORIA = [
    APARTADOS / "delitos_contra_la_libertad" / "denuncias_por_delito",
    APARTADOS / "delitos_contra_las_personas" / "denuncias_por_delito",
]


def _paquetes() -> list:
    return sorted(p.parent for p in DATOS.glob("*/*/datapackage.json"))


def test_enum_coincide_con_los_valores_del_parquet() -> None:
    for carpeta in _paquetes():
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        datos = pd.read_parquet(carpeta / "dataset.parquet")
        for campo in pkg["resources"][0]["schema"]["fields"]:
            enum = campo.get("constraints", {}).get("enum")
            if enum is None:
                continue
            assert sorted(enum) == sorted(datos[campo["name"]].dropna().unique().tolist()), (carpeta, campo["name"])


def test_readme_lista_cada_valor_enum() -> None:
    for carpeta in _paquetes():
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        readme = (carpeta / "readme.md").read_text(encoding="utf-8")
        for campo in pkg["resources"][0]["schema"]["fields"]:
            if campo["name"] in COLUMNAS_SIN_LISTA_EN_README:
                continue
            for valor in campo.get("constraints", {}).get("enum", []):
                assert f"- {valor}" in readme, (carpeta, campo["name"], valor)


def test_delitos_listados_en_libertad() -> None:
    carpeta = APARTADOS / "delitos_contra_la_libertad" / "denuncias_por_delito"
    pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
    campo = next(f for f in pkg["resources"][0]["schema"]["fields"] if f["name"] == "delito")
    assert {"Rapto", "Secuestro"} <= set(campo["constraints"]["enum"])
    assert "- Secuestro" in (carpeta / "readme.md").read_text(encoding="utf-8")
