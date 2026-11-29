"""Pruebas de los paquetes de referencia, clasificación de filas y documentos de docs/."""

from __future__ import annotations

import json
import re

import duckdb
import pandas as pd
import pytest

from publicacion.municipios import DICCIONARIO
from publicacion.paquetes import APARTADOS, leer_archivo_interno, DATOS, DEPARTAMENTOS, ROOT
from publicacion.referencia import CAPITALES, EL_ALTO, ISO_3166_2, DOCS, MANTENIMIENTO, TOTAL_FILAS, paquetes_publicados
from publicacion.temas import Evaluador, igual
from publicacion.validacion import validate_okf_bundle

REF = DATOS / "referencia"


@pytest.fixture(scope="module")
def territorio() -> pd.DataFrame:
    return leer_archivo_interno(REF / "territorio" / "dataset.parquet")


@pytest.fixture(scope="module")
def publicados() -> dict[str, pd.DataFrame]:
    return {r: leer_archivo_interno(APARTADOS / r / "dataset.parquet") for r in paquetes_publicados()}


def test_paquetes_de_referencia_validos() -> None:
    for nombre in ("territorio", "unidades", "delitos"):
        carpeta = REF / nombre
        assert {p.name for p in carpeta.iterdir()} == {"readme.md", "datapackage.json", "dataset.parquet"}, nombre
        rep = validate_okf_bundle(carpeta, packages_root=carpeta)
        assert rep["valid"] and rep["total_warnings"] == 0, rep["issues"]
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        df = leer_archivo_interno(carpeta / "dataset.parquet")
        campos = pkg["resources"][0]["schema"]["fields"]
        assert [f["name"] for f in campos] == list(df.columns), nombre
        assert not df.duplicated(pkg["resources"][0]["schema"]["primaryKey"]).any(), nombre


def test_territorio_sin_codigos_repetidos(territorio) -> None:
    assert territorio.municipio.is_unique
    assert territorio.municipio.str.fullmatch(r"\d{6}").all()
    assert territorio.departamento.str.fullmatch(r"0[1-9]").all()


def test_territorio_prefijos_coherentes(territorio) -> None:
    assert (territorio.municipio.str[:2] == territorio.departamento).all()
    assert (territorio.departamento.map(ISO_3166_2) == territorio.departamento_iso).all()
    deps = territorio.drop_duplicates("departamento")
    assert deps.departamento_iso.is_unique and deps.departamento_uri.is_unique
    assert (territorio.groupby("departamento")[["departamento_nombre", "departamento_iso", "departamento_uri"]].nunique() == 1).all().all()


def test_territorio_nombres_de_departamento_completos(territorio) -> None:
    nombres = territorio.drop_duplicates("departamento").set_index("departamento").departamento_nombre.to_dict()
    assert nombres == DEPARTAMENTOS
    assert territorio.departamento_nombre.notna().all() and territorio.municipio_nombre.notna().all()


def test_territorio_resto_y_capitales(territorio) -> None:
    resto = territorio[territorio.es_resto]
    assert sorted(resto.municipio) == sorted(f"{d}9999" for d in DEPARTAMENTOS)
    assert set(territorio[territorio.es_capital].municipio) == CAPITALES
    assert territorio[territorio.es_capital].departamento.is_unique
    assert not territorio.set_index("municipio").at[EL_ALTO, "es_capital"]


def test_territorio_incluye_los_105_pares_del_diccionario(territorio) -> None:
    dic = pd.read_csv(DICCIONARIO, dtype=str)
    assert len(dic) == 105
    pares = territorio[territorio.municipio_obscd.notna()]
    assert len(pares) == 105
    cruce = dic.merge(pares, on=["departamento", "municipio_obscd"], suffixes=("", "_t"), validate="1:1")
    assert len(cruce) == 105
    assert (cruce.municipio == cruce.municipio_t).all()
    assert (cruce.municipio_ine == cruce.municipio_nombre).all()
    assert (cruce.verificacion == cruce.verificacion_t).all()


def test_codigos_de_los_paquetes_en_territorio(territorio, publicados) -> None:
    municipios, departamentos = set(territorio.municipio), set(territorio.departamento) | {"00"}
    for ruta, df in publicados.items():
        if "municipio" in df:
            assert set(df.municipio.dropna()) <= municipios, ruta
        if "departamento" in df:
            assert set(df.departamento) <= departamentos, ruta


def test_unidades_cubren_los_paquetes(publicados) -> None:
    u = leer_archivo_interno(REF / "unidades" / "dataset.parquet")
    assert set(u.tipo) <= {"conteo", "tasa", "razón", "superficie"}
    assert (u.aditiva == (u.tipo == "conteo")).all()
    assert u.denominador.isna().equals(u.tipo == "conteo")
    rotulos = {pkg["resources"][0]["x-unidad"] for pkg in paquetes_publicados().values()}
    assert "" not in rotulos
    assert rotulos == set(u.unidad)
    assert u.paquetes.groupby(u.unidad).sum().sum() >= len(publicados)
    for ruta, pkg in paquetes_publicados().items():
        tipo = u[u.unidad == pkg["resources"][0]["x-unidad"]].tipo.iloc[0]
        assert ("es_total" in publicados[ruta]) <= (tipo != "conteo"), ruta


def test_delitos_cubren_las_categorias(publicados) -> None:
    d = leer_archivo_interno(REF / "delitos" / "dataset.parquet")
    assert d.groupby("categoria").delito.nunique().max() == 1
    assert d.groupby("delito").categoria.nunique().max() == 1
    categorias = set(d.categoria)
    revisados = 0
    for ruta, df in publicados.items():
        nombre = ruta.split("/")[-1]
        if not re.search(r"_por_(delito|grupo_de_delitos|tipo_de_violencia)", nombre):
            continue
        usadas = set(df.categoria) - {"Total"}
        if "categoria_padre" in df:
            usadas |= set(df.categoria_padre.dropna())
        assert usadas <= categorias, f"{ruta}: {sorted(usadas - categorias)[:5]}"
        revisados += 1
    assert revisados >= 15, revisados


def test_clasificacion_de_todas_las_filas(publicados) -> None:
    cls = pd.read_parquet(MANTENIMIENTO / "clasificacion_filas.parquet")
    assert len(cls) == TOTAL_FILAS and cls.fila.is_unique
    origen = duckdb.sql(f"SELECT count(*) FROM read_parquet('{ROOT / 'mantenimiento' / 'intermedios' / 'obscd_dossier.parquet'}')").fetchone()[0]
    assert origen == TOTAL_FILAS
    assert cls.clase.value_counts().to_dict() == {"a": 45_055, "b": 11_137, "c": 242}
    assert cls.paquete.notna().equals(cls.clase.isin(["a", "c"]))
    assert cls[["archivo", "hoja", "excel_row", "excel_col", "columna_header"]].notna().all().all()
    ev = Evaluador(publicados)
    for r in cls.itertuples():
        terminos = [(t["paquete"], t["filtro"], t["factor"]) for t in json.loads(r.formula)]
        assert igual(ev.valor(terminos), r.valor), f"fila {r.fila} ({r.cuadro} {r.anio})"
        if r.clase in ("a", "c"):
            assert terminos[0][0] == r.paquete and len(terminos) == 1, r.fila


def test_trazabilidad_lista_todos_los_cuadros() -> None:
    texto = (MANTENIMIENTO / "trazabilidad.md").read_text(encoding="utf-8")
    cuadros = duckdb.sql(f"SELECT DISTINCT cuadro FROM read_parquet('{MANTENIMIENTO / 'clasificacion_filas.parquet'}')").df().cuadro
    filas = set(re.findall(r"^\| (\d+(?:\.\d+)+) \|", texto, flags=re.M))
    assert filas == set(cuadros) and len(filas) == 556


def test_consultas_de_referencias_y_readmes_funcionan(monkeypatch) -> None:
    monkeypatch.chdir(ROOT)
    documentos = [*sorted((DOCS / "cruces").glob("*.md")), MANTENIMIENTO / "trazabilidad.md",
                  *(REF / n / "readme.md" for n in ("territorio", "unidades", "delitos"))]
    revisadas = 0
    for doc in documentos:
        for sql in re.findall(r"```sql\n(.*?)```", doc.read_text(encoding="utf-8"), flags=re.S):
            assert duckdb.sql(sql).fetchall(), f"{doc.name}: consulta sin filas"
            revisadas += 1
    assert revisadas >= 15, revisadas


def test_enlaces_locales_existen() -> None:
    docs = [*DOCS.rglob("*.md"), *MANTENIMIENTO.glob("*.md"), *(DATOS / "conceptos").glob("*.md"),
            *APARTADOS.glob("*/*/readme.md"), *REF.glob("*/readme.md"),
            ROOT / "README.md", ROOT / "llms.txt", DATOS / "index.md", DATOS / "log.md",
            *APARTADOS.glob("*/index.md"), *DATOS.glob("*/index.md")]
    assert len(list(APARTADOS.glob("*/index.md")) + list(DATOS.glob("*/index.md"))) >= 15
    for doc in docs:
        for destino in re.findall(r"\]\(([^)#]+)\)", doc.read_text(encoding="utf-8")):
            if destino.startswith(("http://", "https://")):
                continue
            assert (doc.parent / destino).exists(), f"{doc.relative_to(ROOT)}: enlace roto {destino}"
