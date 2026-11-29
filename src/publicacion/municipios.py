"""Diccionario de municipios OBSCD y filas municipales con código INE de 6 dígitos.

El diccionario (`src/publicacion/insumos/municipios_obscd.csv`) tiene una fila por par (departamento, nombre en OBSCD).
La unión es exacta por clave: ningún paso compara nombres por similitud.
"""

from __future__ import annotations

import pandas as pd

from publicacion.paquetes import ROOT, consulta

DICCIONARIO = ROOT / "src" / "publicacion" / "insumos" / "municipios_obscd.csv"
RESTO = "Resto de municipios"


def cargar_diccionario() -> pd.DataFrame:
    dic = pd.read_csv(DICCIONARIO, dtype=str)
    dup = dic[dic.duplicated("municipio", keep=False)]
    assert dup.empty, f"código repetido en el diccionario: {dup.municipio.tolist()}"
    mal = dic[dic.municipio.str[:2] != dic.departamento]
    assert mal.empty, f"prefijo distinto al departamento: {mal.municipio_obscd.tolist()}"
    return dic


def filas_municipales() -> pd.DataFrame:
    """Filas de detalle municipal de avasallamientos (sin totales) con código INE de 6 dígitos."""
    crudo = consulta(
        """
        SELECT cuadro, anio, valor, preliminar, ambito_ine_depto AS departamento,
               categoria_hoja_normalizada AS municipio_obscd, es_total
        FROM read_parquet('{PARQUET}')
        WHERE apartado_id LIKE '11_%' AND dimension ILIKE '%unicip%'
          AND ambito_ine_depto <> '00'
        """
    )
    detalle = crudo[~crudo.es_total].copy()
    es_resto = detalle.municipio_obscd.str.lower().str.startswith("resto")
    dic = cargar_diccionario()[["departamento", "municipio_obscd", "municipio", "municipio_ine"]]
    unidos = detalle[~es_resto].merge(
        dic, on=["departamento", "municipio_obscd"], how="left", validate="m:1"
    )
    assert len(unidos) == int((~es_resto).sum()), "la unión cambió el número de filas"
    sin_codigo = unidos[unidos.municipio.isna()]
    assert sin_codigo.empty, f"municipios sin código: {sin_codigo.municipio_obscd.unique().tolist()}"

    resto = detalle[es_resto].copy()
    resto["municipio"] = resto.departamento + "9999"
    resto["municipio_ine"] = RESTO

    todo = pd.concat(
        [unidos.drop(columns=["municipio_obscd"]), resto.drop(columns=["municipio_obscd"])],
        ignore_index=True,
    ).rename(columns={"municipio_ine": "municipio_nombre"})
    assert (todo.municipio.str[:2] == todo.departamento).all(), "departamento distinto del prefijo"
    assert (todo.valor.round() == todo.valor).all(), "valor no entero en un cuadro de conteo"
    todo["valor"] = todo.valor.round().astype("int64")
    todo["anio"] = todo.anio.astype("int32")
    todo["preliminar"] = todo.preliminar.astype(bool)
    todo = todo.sort_values(["municipio", "anio"]).reset_index(drop=True)
    return todo[["departamento", "municipio", "municipio_nombre", "anio", "preliminar", "valor", "cuadro"]]


def municipios_por_cuadro(municipal: pd.DataFrame) -> dict:
    """Cuadro → lista de municipios con nombre ("Nombre (código)"), sin la fila de resto."""
    salida = {}
    for cuadro, grupo in municipal.groupby("cuadro"):
        nombres = sorted(
            {f"{r.municipio_nombre} ({r.municipio})" for r in grupo.itertuples() if r.municipio_nombre != RESTO}
        )
        salida[cuadro] = nombres
    return salida


def codigo_capital(dic: pd.DataFrame, nombres: pd.Series) -> pd.DataFrame:
    """Código INE de municipios capitales por nombre. El nombre debe ser único en el diccionario."""
    usados = dic[dic.municipio_obscd.isin(nombres.unique())]
    repetidos = usados[usados.municipio_obscd.duplicated(keep=False)]
    assert repetidos.empty, f"nombre de capital no único: {repetidos.municipio_obscd.tolist()}"
    salida = pd.DataFrame({"municipio_obscd": nombres.values}).merge(
        usados[["municipio_obscd", "municipio", "municipio_ine"]], on="municipio_obscd", how="left", validate="m:1"
    )
    assert salida.municipio.notna().all(), f"capital sin código: {salida.municipio_obscd[salida.municipio.isna()].unique()}"
    return salida
