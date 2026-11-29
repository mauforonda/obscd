"""Pruebas de las medidas de un cuadro (`temas.MEDIDAS`): comparativo internacional y recursos policiales."""

from __future__ import annotations

import duckdb
import pandas as pd

from publicacion.paquetes import APARTADOS, DATOS, DEPTO_CODIGO, PARQUET
from publicacion.temas import ISO3, MEDIDAS

PAQUETES_01 = {
    "homicidio_intencional_numero": "1.1.1",
    "homicidio_intencional_tasa_100k": "1.1.2",
    "violencia_sexual_numero": "1.1.3",
    "violencia_sexual_tasa_100k": "1.1.4",
    "trata_personas_numero": "1.1.5",
}
PAQUETES_13 = {
    "servidores_por_habitante": "13.4.1.1",
    "servidores_por_km2": "13.5.1.1",
    "habitantes_por_infraestructura": "13.6.1.1",
    "superficie_por_infraestructura": "13.7.1.1",
}


def test_tabla_de_medidas_un_tema_una_medida_una_llave() -> None:
    assert {m.nombre: m.cuadro for m in MEDIDAS if m.tema == "comparativo_internacional"} == PAQUETES_01
    assert {m.nombre: m.cuadro for m in MEDIDAS if m.tema == "recursos_policiales"} == PAQUETES_13
    assert {m.llave for m in MEDIDAS if m.tema == "comparativo_internacional"} == {"pais"}
    assert {m.llave for m in MEDIDAS if m.tema == "recursos_policiales"} == {"departamento"}
    assert len({(m.tema, m.nombre) for m in MEDIDAS}) == len({m.cuadro for m in MEDIDAS}) == len(MEDIDAS)


def _origen(cuadro: str) -> pd.DataFrame:
    return duckdb.sql(
        f"""
        SELECT anio, valor, preliminar, categoria_hoja_normalizada AS nombre, es_total
        FROM read_parquet('{PARQUET}') WHERE cuadro = '{cuadro}'
        """
    ).df()


def test_comparativo_filas_coinciden_con_origen() -> None:
    for nombre, cuadro in PAQUETES_01.items():
        origen = _origen(cuadro)
        pub = pd.read_parquet(APARTADOS / "comparativo_internacional" / nombre / "dataset.parquet")
        assert len(pub) == len(origen) == len(origen[~origen.es_total]), nombre
        origen = origen.assign(pais=origen.nombre.map(ISO3))
        cruce = pub.merge(origen, on=["pais", "anio"], suffixes=("_pub", "_src"), validate="1:1")
        assert len(cruce) == len(pub), nombre
        if pd.api.types.is_integer_dtype(cruce.valor_pub):
            assert (cruce.valor_pub == cruce.valor_src.round()).all(), nombre
        else:
            assert ((cruce.valor_pub - cruce.valor_src).abs() < 1e-9).all(), nombre


def test_comparativo_codigos_iso_validos() -> None:
    codigos = set(ISO3.values())
    for nombre in PAQUETES_01:
        pub = pd.read_parquet(APARTADOS / "comparativo_internacional" / nombre / "dataset.parquet")
        assert set(pub.pais) <= codigos, nombre
        assert pub.pais.is_unique, nombre


def test_recursos_incluyen_nacional_y_departamentos() -> None:
    for nombre, cuadro in PAQUETES_13.items():
        origen = _origen(cuadro)
        pub = pd.read_parquet(APARTADOS / "recursos_policiales" / nombre / "dataset.parquet")
        assert len(pub) == len(origen) == 10, nombre
        assert set(pub.departamento) == set(DEPTO_CODIGO.values()), nombre
        nacional = pub[pub.departamento == "00"].valor.iloc[0]
        assert abs(nacional - origen[origen.es_total].valor.iloc[0]) < 1e-9, nombre


def test_recursos_valores_coinciden_con_origen() -> None:
    for nombre, cuadro in PAQUETES_13.items():
        origen = _origen(cuadro).assign(dep=lambda t: t.nombre.map(DEPTO_CODIGO))
        pub = pd.read_parquet(APARTADOS / "recursos_policiales" / nombre / "dataset.parquet")
        cruce = pub.merge(origen, left_on="departamento", right_on="dep", validate="1:1")
        assert len(cruce) == 10, nombre
        assert ((cruce.valor_x - cruce.valor_y).abs() < 1e-9).all(), nombre


def test_sin_trazabilidad_ni_nulos() -> None:
    prohibidas = {"archivo", "hoja", "excel_row", "excel_col", "columna_header"}
    for carpeta in [APARTADOS / "comparativo_internacional" / n for n in PAQUETES_01] + [
        APARTADOS / "recursos_policiales" / n for n in PAQUETES_13
    ]:
        pub = pd.read_parquet(carpeta / "dataset.parquet")
        assert not (set(pub.columns) & prohibidas), carpeta
        assert not pub.isna().any().any(), carpeta
