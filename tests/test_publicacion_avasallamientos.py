"""Prueba de reconciliación de avasallamientos.

Clasifica las 567 filas del apartado 11 en:
(a) publicadas en un paquete (municipal o mes), comparadas fila a fila con el parquet de origen;
(b) derivables por suma desde un paquete publicado (totales, filas de departamento y de capital);
(c) totales no aditivos (0 en avasallamientos);
(d) excluidas con motivo (0 en avasallamientos).
La clasificación global de las 56.434 filas está en `test_publicacion_reconciliacion.py`.
"""

from __future__ import annotations

import duckdb
import pandas as pd

from publicacion.municipios import DICCIONARIO, filas_municipales
from publicacion.paquetes import APARTADOS, leer_archivo_interno, DATOS, PARQUET
from publicacion.temas import filas_mes

PUB_MUN = APARTADOS / "avasallamientos" / "denuncias_por_municipio" / "dataset.parquet"
PUB_MES = APARTADOS / "avasallamientos" / "denuncias_por_mes" / "dataset.parquet"

DEPTOS = {
    "Chuquisaca": "01", "La Paz": "02", "Cochabamba": "03", "Oruro": "04", "Potosí": "05",
    "Tarija": "06", "Santa Cruz": "07", "Beni": "08", "Pando": "09",
}


def _crudo() -> pd.DataFrame:
    return duckdb.sql(
        f"""
        SELECT cuadro, anio, valor, es_total, categoria_hoja_normalizada AS nombre,
               ambito_ine_depto AS dep, dimension
        FROM read_parquet('{PARQUET}')
        WHERE apartado_id LIKE '11_%'
        """
    ).df()


def test_apartado_tiene_567_filas() -> None:
    assert len(_crudo()) == 567


def test_publicados_municipales_coinciden_fila_a_fila() -> None:
    crudo = _crudo()
    esperado = filas_municipales()
    pub = leer_archivo_interno(PUB_MUN)
    assert len(pub) == len(esperado) == 266
    clave = ["cuadro", "anio", "departamento", "municipio"]
    cruce = pub.merge(esperado, on=clave, suffixes=("_pub", "_esp"), validate="1:1")
    assert len(cruce) == 266
    assert (cruce.valor_pub == cruce.valor_esp).all()
    assert (cruce.preliminar_pub == cruce.preliminar_esp).all()
    detalle = crudo[(~crudo.es_total) & crudo.cuadro.str.startswith("11.2")]
    assert len(detalle) == 266
    suma_origen = detalle.groupby(["cuadro", "anio"]).valor.sum()
    suma_pub = pub.groupby(["cuadro", "anio"]).valor.sum()
    assert (suma_origen.reindex(suma_pub.index) == suma_pub).all()


def test_publicados_mes_coinciden_mes_a_mes() -> None:
    crudo = _crudo()
    pub = leer_archivo_interno(PUB_MES)
    esperado = filas_mes()
    assert len(pub) == len(esperado) == 84
    cruce = pub.merge(esperado, on=["anio", "mes"], suffixes=("_pub", "_esp"), validate="1:1")
    assert len(cruce) == 84
    assert (cruce.valor_pub == cruce.valor_esp).all()
    origen = crudo[(crudo.cuadro == "11.1.1.3") & ~crudo.es_total]
    assert len(origen) == 84
    assert origen.valor.sum() == pub.valor.sum()


def test_departamento_derivable_de_municipios() -> None:
    crudo = _crudo()
    dep = crudo[(crudo.cuadro == "11.1.1.1") & ~crudo.es_total]
    pub = leer_archivo_interno(PUB_MUN)
    assert len(dep) == 63
    for fila in dep.itertuples():
        codigo = DEPTOS[fila.nombre]
        suma = pub[(pub.departamento == codigo) & (pub.anio == fila.anio)].valor.sum()
        assert round(fila.valor) == suma, f"{fila.nombre} {fila.anio}"


def test_capital_coincide_con_municipio_publicado() -> None:
    crudo = _crudo()
    capitales = crudo[(crudo.cuadro == "11.1.1.2") & ~crudo.es_total]
    dic = pd.read_csv(DICCIONARIO, dtype=str)
    pub = leer_archivo_interno(PUB_MUN)
    assert len(capitales) == 70
    for fila in capitales.itertuples():
        candidatos = dic[dic.municipio_obscd == fila.nombre]
        assert len(candidatos) == 1, f"capital sin código único: {fila.nombre}"
        codigo = candidatos.municipio.iloc[0]
        valor = pub[(pub.municipio == codigo) & (pub.anio == fila.anio)].valor
        assert len(valor) == 1, f"capital sin fila publicada: {fila.nombre} {fila.anio}"
        assert round(fila.valor) == valor.iloc[0], f"{fila.nombre} {fila.anio}"


def test_totales_derivan_de_detalle_y_meses() -> None:
    crudo = _crudo()
    pub_mun = leer_archivo_interno(PUB_MUN)
    pub_mes = leer_archivo_interno(PUB_MES)
    totales = crudo[crudo.es_total]
    assert len(totales) == 84
    tot_11_2 = totales[totales.cuadro.str.startswith("11.2")]
    assert len(tot_11_2) == 63
    suma_pub = pub_mun.groupby(["cuadro", "anio"]).valor.sum()
    for fila in tot_11_2.itertuples():
        assert round(fila.valor) == suma_pub[(fila.cuadro, fila.anio)], f"{fila.cuadro} {fila.anio}"
    tot_mes = totales[totales.cuadro == "11.1.1.3"].set_index("anio").valor
    assert (pub_mes.groupby("anio").valor.sum() == tot_mes.reindex(pub_mes.anio.unique())).all()


def test_departamento_es_prefijo_del_municipio() -> None:
    pub = leer_archivo_interno(PUB_MUN)
    assert (pub.municipio.str[:2] == pub.departamento).all()


def test_valores_enteros() -> None:
    for archivo in (PUB_MUN, PUB_MES):
        valores = pd.read_parquet(archivo).valor
        assert (valores == valores.round()).all()


def test_tipos_coinciden_con_el_esquema() -> None:
    import json

    for carpeta in (PUB_MUN.parent, PUB_MES.parent):
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        declarado = {f["name"]: f["type"] for f in pkg["resources"][0]["schema"]["fields"]}
        columnas = pd.read_parquet(carpeta / "dataset.parquet")
        assert set(declarado) == set(columnas.columns)
        for nombre, tipo in declarado.items():
            dtype = str(columnas[nombre].dtype)
            esperado = {"integer": "int", "boolean": "bool", "string": "object"}[tipo]
            assert dtype.startswith(esperado) or (tipo == "string" and dtype.startswith("str")), nombre


def test_diccionario_codigos_unicos_y_en_catalogo() -> None:
    dic = pd.read_csv(DICCIONARIO, dtype=str)
    assert dic.municipio.is_unique
    assert (dic.municipio.str[:2] == dic.departamento).all()
    assert len(dic) == 105


def test_no_hay_columnas_de_trazabilidad() -> None:
    for archivo in (PUB_MUN, PUB_MES):
        columnas = set(pd.read_parquet(archivo).columns)
        prohibidas = {"archivo", "hoja", "excel_row", "excel_col", "columna_header", "categoria", "categoria_padre"}
        assert not (columnas & prohibidas), archivo
