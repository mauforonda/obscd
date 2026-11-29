"""Reconciliación de todas las filas de origen.

Cada fila de `obscd_dossier.parquet` está en un grupo: (a) publicada, (b) derivable por suma desde paquetes
publicados, (c) total no aditivo conservado en un paquete, (d) excluida. Las pruebas leen los paquetes desde
disco y el parquet de origen con duckdb. Las llaves esperadas se calculan desde el origen, por número de fila,
sin usar los filtros que registra el constructor.
"""

from __future__ import annotations

import re

import duckdb
import pandas as pd
import pytest

from publicacion.municipios import DICCIONARIO
from publicacion.paquetes import APARTADOS, leer_archivo_interno, DATOS, MESES, PARQUET
from publicacion.temas import ISO3

TOTAL_FILAS = 56_434
DEPTOS = {
    "Chuquisaca": "01", "La Paz": "02", "Cochabamba": "03", "Oruro": "04", "Potosí": "05",
    "Tarija": "06", "Santa Cruz": "07", "Beni": "08", "Pando": "09",
}
PAQUETES_01 = {"1.1.1": "homicidio_intencional_numero", "1.1.2": "homicidio_intencional_tasa_100k",
               "1.1.3": "violencia_sexual_numero", "1.1.4": "violencia_sexual_tasa_100k",
               "1.1.5": "trata_personas_numero"}
RECURSOS = {"13.4.1.1": "servidores_por_habitante", "13.5.1.1": "servidores_por_km2",
            "13.6.1.1": "habitantes_por_infraestructura", "13.7.1.1": "superficie_por_infraestructura"}
AVASALLAMIENTO_MUN = "avasallamientos/denuncias_por_municipio"
AVASALLAMIENTO_MES = "avasallamientos/denuncias_por_mes"
SENTINELA = "\x00nulo"


def _limpiar(texto: str) -> str:
    """Etiqueta normalizada: sin marcas de nota (1), (*), (p) ni asteriscos."""
    return re.sub(r"\s*\((?:\d+|\*|p)\)", "", str(texto)).replace("*", "").strip()


@pytest.fixture(scope="module")
def origen() -> pd.DataFrame:
    df = duckdb.sql(
        f"""
        SELECT file_row_number AS fila, cuadro, anio, valor, preliminar, es_total,
               categoria, categoria_hoja_normalizada AS hoja, categoria_padre, ambito_ine_depto AS dep
        FROM read_parquet('{PARQUET}', file_row_number = true)
        """
    ).df()
    df["anio"] = df.anio.astype(int)
    return df


@pytest.fixture(scope="module")
def dic() -> pd.DataFrame:
    return pd.read_csv(DICCIONARIO, dtype=str)


@pytest.fixture(scope="module")
def disco(temas) -> dict[str, pd.DataFrame]:
    rutas = set(temas["paquetes"]) | {AVASALLAMIENTO_MUN, AVASALLAMIENTO_MES}
    for reg in temas["registro"].values():
        rutas |= {t[0] for t in reg["terminos"]}
    rutas |= {f"comparativo_internacional/{n}" for n in PAQUETES_01.values()}
    rutas |= {f"recursos_policiales/{n}" for n in RECURSOS.values()}
    return {r: leer_archivo_interno(APARTADOS / r / "dataset.parquet") for r in rutas}


def _codigo_municipio(dic: pd.DataFrame, dep: pd.Series, nombre: pd.Series) -> pd.Series:
    """Código INE por (departamento, nombre de la fuente); `dd9999` para "Resto de municipios"."""
    base = pd.DataFrame({"departamento": dep.values, "municipio_obscd": nombre.values})
    cod = base.merge(dic, on=["departamento", "municipio_obscd"], how="left", validate="m:1").municipio
    resto = base.municipio_obscd.str.lower().str.startswith("resto")
    cod[resto.values] = base.departamento[resto.values] + "9999"
    assert cod.notna().all(), f"municipio sin código: {base.municipio_obscd[cod.isna().values].unique()}"
    return pd.Series(cod.values, index=dep.index)


def _codigo_capital(dic: pd.DataFrame, nombre: pd.Series) -> pd.Series:
    unicos = dic.drop_duplicates("municipio_obscd", keep=False).set_index("municipio_obscd").municipio
    cod = nombre.map(unicos)
    assert cod.notna().all(), f"capital sin código único: {nombre[cod.isna()].unique()}"
    return cod


def _esperado(o: pd.DataFrame, columnas, dic: pd.DataFrame) -> pd.DataFrame:
    """Llaves del paquete calculadas desde las filas de origen."""
    exp = pd.DataFrame({"fila": o.fila, "cuadro": o.cuadro, "anio": o.anio}, index=o.index)
    etiqueta = o.hoja.map(_limpiar)
    if "categoria" in columnas:
        exp["categoria"] = etiqueta.where(~o.es_total, "Total")
    if "mes" in columnas:
        exp["mes"] = etiqueta.map(MESES)
        assert exp.mes.notna().all()
    if "municipio" in columnas:
        if (o.dep != "00").all():  # cuadros municipales de un departamento
            exp["departamento"] = o.dep
            exp["municipio"] = _codigo_municipio(dic, o.dep, o.hoja)
        else:  # municipios capitales: fila de total con departamento 00 y municipio nulo
            cod = _codigo_capital(dic, o.hoja.where(~o.es_total, "Sucre"))
            exp["municipio"] = cod.where(~o.es_total, None)
            exp["departamento"] = cod.str[:2].where(~o.es_total, "00")
    elif "categoria" in columnas or "mes" in columnas:
        exp["departamento"] = o.dep
    else:  # cuadro por departamento: el departamento está en la etiqueta
        exp["departamento"] = etiqueta.map(DEPTOS).where(~o.es_total, "00")
        assert exp.departamento.notna().all()
    padre = o.categoria_padre.fillna("").map(lambda p: _limpiar(p.split(" > ")[-1]) if p else None)
    exp["_padre"] = padre.where(~o.es_total, None)
    return exp


def test_paquetes_en_disco_iguales_a_la_construccion(temas, disco) -> None:
    for ruta, p in temas["paquetes"].items():
        esperado = p.df.drop(columns="fila").reset_index(drop=True)
        cols = sorted(esperado.columns)
        pd.testing.assert_frame_equal(disco[ruta].reset_index(drop=True)[cols], esperado[cols], check_dtype=True, obj=ruta)


def test_publicadas_coinciden_con_origen_por_fila(temas, disco, origen, dic) -> None:
    """(a) y (c): cada fila publicada se encuentra en su paquete con llaves calculadas desde el origen."""
    cls = temas["clasificacion"]
    pub = cls[cls.clase.isin(["a", "c"])]
    o = origen.set_index("fila", drop=False)
    for ruta, g in pub.groupby("paquete"):
        paquete = disco[ruta].reset_index(drop=True).assign(_id=lambda t: range(len(t)))
        src = o.loc[g.fila]
        exp = _esperado(src, paquete.columns, dic)
        llaves = [c for c in ("cuadro", "anio", "departamento", "municipio", "mes", "categoria") if c in paquete]
        izq, der = exp.copy(), paquete.copy()
        for c in llaves:
            if der[c].dtype == object:
                izq[c] = izq[c].fillna(SENTINELA)
                der[c] = der[c].fillna(SENTINELA)
        cruce = izq.merge(der, on=llaves, how="left")
        assert cruce._id.notna().all(), f"{ruta}: fila publicada no encontrada por sus llaves de origen"
        if "categoria_padre" in cruce:
            repetidas = cruce.fila.duplicated(keep=False)
            mismo_padre = cruce.categoria_padre.fillna(SENTINELA) == cruce._padre.fillna(SENTINELA)
            cruce = cruce[~repetidas | mismo_padre]
        assert cruce.fila.is_unique, f"{ruta}: llaves de origen ambiguas"
        assert len(cruce) == len(paquete) and cruce._id.is_unique, f"{ruta}: filas del paquete sin origen"
        s = o.loc[cruce.fila]
        assert (cruce.preliminar.values == s.preliminar.values).all(), ruta
        assert ((cruce.valor.values - s.valor.values).__abs__() <= 1e-9 * s.valor.abs().clip(lower=1).values).all(), \
            f"{ruta}: valor distinto"
        if "es_total" in cruce:
            assert (cruce.es_total.values == s.es_total.values).all(), ruta


def _grupos(frames: dict, cache: dict, ruta: str, cols: tuple) -> dict:
    """{llave del filtro: (Σ valor, cuadros de las filas, hay total)} para un paquete y unas columnas."""
    if (ruta, cols) not in cache:
        df = frames[ruta]
        if "grupo" in cols:
            df = df.assign(grupo=df.categoria_padre.where(df.categoria_padre.notna(), df.categoria))
        if "es_total" not in df:
            df = df.assign(es_total=False)
        tabla = {}
        for k, g in df.groupby(list(cols), dropna=False):
            k = k if isinstance(k, tuple) else (k,)
            tabla[tuple(None if pd.isna(x) else x for x in k)] = (g.valor.sum(), frozenset(g.cuadro), bool(g.es_total.any()))
        cache[(ruta, cols)] = tabla
    return cache[(ruta, cols)]


def test_derivables_se_obtienen_sumando_paquetes(temas, disco, origen) -> None:
    """(b): Σ factor · Σ valor(paquete, filtro) es igual al valor de origen.

    Además, la fórmula no se refiere a la propia fila: una hoja se deriva de otro cuadro, y un total o padre
    se deriva de filas que no son totales.
    """
    cls = temas["clasificacion"]
    der = cls[cls.clase == "b"]
    assert len(der) > 0
    o = origen.set_index("fila")
    padres = set(zip(origen.cuadro, origen.anio, origen.categoria_padre))
    cache: dict = {}
    for r in der.itertuples():
        total, cuadros, con_total = 0.0, set(), False
        for t in r.terminos:
            ruta, filtro = t[0], t[1]
            factor = t[2] if len(t) > 2 else 1.0
            cols = tuple(sorted(filtro))
            grupo = _grupos(disco, cache, ruta, cols).get(tuple(filtro[c] for c in cols))
            assert grupo is not None, f"fila {r.fila} ({r.cuadro} {r.anio}): término sin filas en {ruta} {filtro}"
            total += grupo[0] * factor
            cuadros |= grupo[1]
            con_total |= grupo[2]
        src = o.loc[r.fila]
        assert abs(total - src.valor) <= 1e-9 * max(1.0, abs(src.valor)), f"fila {r.fila} ({r.cuadro} {r.anio}): {total} != {src.valor}"
        es_padre = (src.cuadro, int(src.anio), src.categoria) in padres or bool(src.es_total)
        if not es_padre:
            assert src.cuadro not in cuadros, f"fila {r.fila} ({r.cuadro} {r.anio}): la hoja se deriva de su propio cuadro"
        assert not con_total, f"fila {r.fila} ({r.cuadro} {r.anio}): la fórmula suma una fila de total"


def test_no_aditivas_son_totales(temas, origen) -> None:
    cls = temas["clasificacion"]
    c = cls[cls.clase == "c"]
    assert origen.set_index("fila").loc[c.fila].es_total.all()


def _clases_fuera_de_temas(origen: pd.DataFrame, disco: dict, dic: pd.DataFrame) -> pd.Series:
    """Apartados 01 y 11 y cuadros 13.4–13.7: cada fila se busca o se suma en su paquete publicado."""
    clases: dict[int, str] = {}

    def igual(a, b) -> bool:
        return abs(a - b) <= 1e-9 * max(1.0, abs(b))

    # 01: un paquete por cuadro, llave país (ISO 3166-1 alfa-3).
    for cuadro, nombre in PAQUETES_01.items():
        pub = disco[f"comparativo_internacional/{nombre}"].set_index(["pais", "anio"]).valor
        for r in origen[origen.cuadro == cuadro].itertuples():
            assert igual(pub[(ISO3[r.hoja], r.anio)], r.valor), f"{cuadro} {r.hoja} {r.anio}"
            clases[r.fila] = "a"
    # 13.4–13.7: departamentos (a) y fila nacional no aditiva (c).
    for cuadro, nombre in RECURSOS.items():
        pub = disco[f"recursos_policiales/{nombre}"].set_index(["departamento", "anio"])
        for r in origen[origen.cuadro == cuadro].itertuples():
            fila = pub.loc[("00" if r.es_total else DEPTOS[r.hoja], r.anio)]
            assert igual(fila.valor, r.valor) and fila.es_total == r.es_total, f"{cuadro} {r.hoja}"
            clases[r.fila] = "c" if r.es_total else "a"
    # 11: avasallamientos. Municipios y meses publicados; departamentos, capitales y totales se suman.
    mun, mes = disco[AVASALLAMIENTO_MUN], disco[AVASALLAMIENTO_MES]
    o11 = origen[origen.cuadro.str.startswith("11.")]
    for r in o11.itertuples():
        if r.cuadro.startswith("11.2."):
            if r.es_total:
                v, k = mun[(mun.cuadro == r.cuadro) & (mun.anio == r.anio)].valor.sum(), "b"
            else:
                cod = _codigo_municipio(dic, pd.Series([r.dep]), pd.Series([r.hoja])).iloc[0]
                v, k = mun[(mun.cuadro == r.cuadro) & (mun.anio == r.anio) & (mun.municipio == cod)].valor.sum(), "a"
        elif r.cuadro == "11.1.1.3":
            sel = mes[mes.anio == r.anio]
            v, k = (sel.valor.sum(), "b") if r.es_total else (sel[sel.mes == MESES[r.hoja]].valor.sum(), "a")
        elif r.cuadro == "11.1.1.1":
            sel = mun[mun.anio == r.anio]
            v = sel.valor.sum() if r.es_total else sel[sel.departamento == DEPTOS[r.hoja]].valor.sum()
            k = "b"
        elif r.cuadro == "11.1.1.2":
            hojas = o11[(o11.cuadro == "11.1.1.2") & (o11.anio == r.anio) & ~o11.es_total].hoja
            codigos = _codigo_capital(dic, hojas if r.es_total else pd.Series([r.hoja]))
            v, k = mun[(mun.anio == r.anio) & mun.municipio.isin(codigos)].valor.sum(), "b"
        else:
            raise AssertionError(f"cuadro del apartado 11 sin regla: {r.cuadro}")
        assert igual(v, r.valor), f"{r.cuadro} {r.hoja} {r.anio}: {v} != {r.valor}"
        clases[r.fila] = k
    return pd.Series(clases)


def test_todas_las_filas_clasificadas(temas, origen, disco, dic) -> None:
    """(c) global: las clases de todos los apartados (01–13) suman las 56.434 filas de origen."""
    assert len(origen) == TOTAL_FILAS
    cls = pd.concat([temas["clasificacion"].set_index("fila").clase, _clases_fuera_de_temas(origen, disco, dic)])
    assert cls.index.is_unique, "fila clasificada dos veces"
    assert set(cls.index) == set(origen.fila), "filas sin clasificar o ajenas al origen"
    conteo = cls.value_counts()
    assert set(conteo.index) <= set("abcd")
    assert int(conteo.sum()) == TOTAL_FILAS
