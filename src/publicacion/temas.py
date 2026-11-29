"""Paquetes por tema: agrupación de cuadros, reglas de derivación y totales.

Tres grupos de paquetes, en este orden de construcción (cada uno lee lo que escribe el anterior):

1. Avasallamientos (apartado 11): `denuncias_por_municipio` y `denuncias_por_mes`.
2. Medidas de un cuadro (`MEDIDAS`): comparativo internacional (apartado 01, llave `pais`) y recursos
   policiales (13.4 a 13.7, llave `departamento`). Una entrada = un tema, una medida, una llave.
3. Temas con derivación (apartados 02 a 10, 12 y cuadros 13.1 a 13.3). Lee el paquete municipal de
   avasallamientos.

Reglas de los temas con derivación:

- Un paquete reúne los cuadros de un tema, un desglose (dimensión), un sujeto y una unidad.
- La unidad de derivación es el cuadro. Un cuadro nacional que es la suma exacta de los cuadros
  departamentales del mismo paquete no se publica (regla 1). Si no coincide en todas sus filas,
  se publica entero en un paquete aparte con sufijo `_nacional` (regla 3).
- Los padres de una jerarquía y los totales de unidades aditivas se derivan del detalle (regla 1).
- Los totales de unidades no aditivas (tasas y densidades) se conservan con `es_total = true` (regla 2).

`construir_temas(escribir=False)` devuelve los paquetes y la clasificación de cada fila de origen,
para las pruebas de reconciliación. Cada fila derivable lleva su fórmula: una lista de términos
`(paquete, filtro)`; el valor es la suma de `valor` de las filas del paquete que cumplen el filtro.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pandas as pd

from publicacion.municipios import (
    RESTO,
    cargar_diccionario,
    codigo_capital,
    filas_municipales,
    municipios_por_cuadro,
)
from publicacion.paquetes import (
    leer_paquete_interno,
    APARTADOS,
    DATOS,
    DEPARTAMENTOS,
    DEPTO_CODIGO,
    DIM,
    MESES,
    PARQUET,
    consulta,
    escribir_paquete,
)

DIM_CUADROS = DIM / "dim_cuadros.parquet"
DIM_TERRITORIOS = DIM / "dim_territorios.parquet"
HERRAMIENTA = str(Path(__file__))
NOTA_ORIGEN = "El hash del parquet, el cuadro de origen y las notas están en `datapackage.json`."

# Apartado de la fuente → (carpeta, nombre del tema en texto).
TEMAS = {
    "02": ("alta_connotacion_social", "delitos de alta connotación social"),
    "03": ("violencia_familiar", "violencia familiar"),
    "04": ("delitos_contra_la_vida", "delitos contra la vida"),
    "05": ("delitos_contra_la_libertad_sexual", "delitos contra la libertad sexual"),
    "06": ("trata_personas", "trata de personas, delitos conexos y tráfico de personas"),
    "07": ("delitos_contra_la_libertad", "delitos contra la libertad"),
    "08": ("delitos_contra_las_personas", "delitos contra las personas"),
    "09": ("delitos_contra_la_propiedad", "delitos contra la propiedad"),
    "10": ("armas_de_fuego", "delitos de armas de fuego"),
    "11": ("avasallamientos", "avasallamiento"),
    "12": ("otros_delitos", "otros delitos del Código Penal y otras leyes"),
}

# Cuadros de indicadores de denuncias (13.1 a 13.3) → apartado del tema. Se verifica contra el título.
TEMA_13 = {
    "13.1.1": "02", "13.1.2": "03", "13.1.3": "04", "13.1.4": "05", "13.1.5": "06", "13.1.6": "07",
    "13.1.7": "08",
    "13.2.1": "02", "13.2.2": "03", "13.2.3": "05", "13.2.4": "08", "13.2.5": "09",
    "13.3.1": "02", "13.3.2": "03", "13.3.3": "04", "13.3.4": "05", "13.3.5": "06", "13.3.6": "07",
    "13.3.7": "08", "13.3.8": "09", "13.3.9": "10", "13.3.10": "11",
}
# Palabras del título que identifican el tema. Debe coincidir exactamente una (07 excluye "LIBERTAD SEXUAL").
PALABRA_TEMA = {
    "02": r"ALTA CONNOTACIÓN", "03": r"VIOLENCIA FAMILIAR", "04": r"CONTRA LA VIDA|FEMINICIDIO",
    "05": r"LIBERTAD SEXUAL", "06": r"TRATA", "07": r"CONTRA LA LIBERTAD(?! SEXUAL)",
    "08": r"CONTRA LAS PERSONAS", "09": r"PROPIEDAD", "10": r"ARMAS DE FUEGO", "11": r"AVASALLAMIENTO",
}

DESGLOSE = {
    "Municipio": "municipio",
    "Departamento": "departamento",
    "Municipios capitales de departamento y El Alto": "capital",
    "Delito": "delito",
    "Grupo de delitos": "grupo_de_delitos",
    "Meses": "mes",
    "Día de la semana y hora que ocurrió el hecho": "dia_semana_y_hora",
    "Tipo de violencia": "tipo_de_violencia",
    "Sexo": "sexo",
    "Sexo y grupo de edad": "sexo_y_edad",
    "Temperancia": "temperancia",
    "Relación con el agresor": "relacion_con_agresor",
}
DESGLOSE_TEXTO = {
    "municipio": "por municipio",
    "departamento": "por departamento",
    "capital": "por municipio capital de departamento y El Alto",
    "delito": "por tipo de delito",
    "grupo_de_delitos": "por grupo de delitos",
    "mes": "por mes",
    "dia_semana_y_hora": "por día de la semana y hora del hecho",
    "edad": "por grupo de edad",
    "tipo_de_violencia": "por tipo de violencia",
    "sexo": "por sexo",
    "sexo_y_edad": "por sexo y grupo de edad",
    "temperancia": "por temperancia",
    "relacion_con_agresor": "por relación de la víctima con el agresor",
}
SUJETO_TEXTO = {"victima": " de la víctima", "sindicado": " del sindicado", "hecho_denunciado": ""}
SUJETO_SUFIJO = {"victima": "_victima", "sindicado": "_sindicado", "hecho_denunciado": ""}

UNIDAD = {
    "En número": "numero",
    "En porcentaje": "numero",  # 4.1.2.2: rótulo de la fuente incorrecto, ver CORRECCION_UNIDAD
    "Por 100 mil habitantes": "tasa_100k",
    "Por 365 días": "por_dia",
    "Por 100 Km2": "densidad_100km2",
    "Por 1000 Km2": "densidad_1000km2",
}
UNIDAD_TEXTO = {
    "numero": "Número de denuncias",
    "tasa_100k": "Denuncias por 100 mil habitantes",
    "por_dia": "Denuncias por día (denuncias del año / 365)",
    "densidad_100km2": "Denuncias por 100 km²",
    "densidad_1000km2": "Denuncias por 1.000 km²",
}
ADITIVA = {"numero", "por_dia"}

# Nombres de salida (sección "Columnas" de cada readme). Un nombre por dimensión, no por caso.
NOMBRE_COLUMNA_CATEGORIA = {
    "delito": "delito",
    "grupo_de_delitos": "grupo_delito",
    "dia_semana_y_hora": "hora",
    "sexo": "sexo",
    "sexo_y_edad": "grupo_edad",
    "tipo_de_violencia": "tipo_violencia",
    "temperancia": "temperancia",
    "relacion_con_agresor": "relacion_agresor",
}
NOMBRE_COLUMNA_PADRE = {"dia_semana_y_hora": "dia_semana", "sexo_y_edad": "sexo"}
NOMBRE_COLUMNA_VALOR = {
    "numero": "denuncias",
    "tasa_100k": "tasa_100k",
    "por_dia": "denuncias_diarias",
    "densidad_100km2": "densidad_100km2",
    "densidad_1000km2": "densidad_1000km2",
}


def renombres_columnas(p) -> dict:
    """Nombres de salida de categoria, categoria_padre y valor según el desglose y la unidad."""
    salida = {"valor": NOMBRE_COLUMNA_VALOR[p.ucod]}
    if p.tema == "12":
        return {**salida, "categoria_padre": "grupo_delito", "categoria": "delito"}
    if p.desglose in NOMBRE_COLUMNA_CATEGORIA:
        salida["categoria"] = NOMBRE_COLUMNA_CATEGORIA[p.desglose]
    if p.desglose in NOMBRE_COLUMNA_PADRE:
        salida["categoria_padre"] = NOMBRE_COLUMNA_PADRE[p.desglose]
    return salida

# Cuadros 13.2.x (denuncias por día): valor = conteo del año / 365 (factor constante; regla 1).
FACTOR_POR_DIA = 1 / 365
CORRECCION_UNIDAD = {
    "4.1.2.2": (
        "La fuente rotula el cuadro 4.1.2.2 como \"En porcentaje\", pero los valores son conteos: "
        "son enteros y su total es igual al total de denuncias de delitos contra la vida del cuadro 4.1.1.1. "
        "Este paquete usa la unidad \"Número de denuncias\"."
    ),
}
NOTA_QUIEBRE = (
    "A partir de la gestión 2024 la tasa usa la población proyectada del INE, REV 2025. "
    "Hay quiebre de serie respecto de años anteriores."
)
# 13.1.4.2: la fuente usa REV 2020 y, para 2024, el censo de población y vivienda.
NOTA_QUIEBRE_CENSO = (
    "Hasta la gestión 2023 la tasa usa la población proyectada del INE, REV 2020. En la gestión 2024 usa los "
    "resultados del Censo de Población y Vivienda. Hay quiebre de serie en 2024. La nota de la fuente no dice "
    "qué población usa en 2025."
)


def es_nota_poblacion(texto: str) -> bool:
    """Nota de la fuente que cambia la población del denominador a partir de una gestión (REV 2025, censo, …)."""
    return "población" in texto and "gestión" in texto


def observaciones_quiebre(definiciones: list[dict]) -> list[dict]:
    """Una observación de quiebre de serie por tipo de cambio de población, con los cuadros a los que aplica."""
    por_texto: dict[str, list] = {}
    for d in definiciones:
        if es_nota_poblacion(d["texto"]):
            texto = NOTA_QUIEBRE_CENSO if "censo" in d["texto"].lower() else NOTA_QUIEBRE
            por_texto.setdefault(texto, []).extend(d["aplica_a"]["cuadros"])
    return [{"texto": t, "aplica_a": {"campo": "valor", "cuadros": sorted(set(c))}} for t, c in por_texto.items()]
NOTA_CAPITAL_TOTAL = ("00 en la fila de total = conjunto de las 9 capitales y El Alto; no es el valor nacional.")
NOTA_INDETERMINADO = (
    "\"Indeterminado\" con `categoria_padre` nulo significa sexo indeterminado sin desglose de edad "
    "(algunos cuadros departamentales no desglosan la edad de ese sexo). Para el total nacional de sexo "
    "indeterminado y edad indeterminada, sume las filas (Indeterminado, Indeterminado) y (nulo, Indeterminado)."
)
# Fuente con filas intercambiadas: la tasa de Vida es la de Trata y viceversa (2019–2025).
NOTA_INTERCAMBIO_VIDA_TRATA = (
    "En la fuente, las tasas de «Delitos contra la vida» y «Trata de personas, delitos conexos y tráfico de personas» "
    "están intercambiadas en todos los años (2019–2025): el valor publicado para cada grupo corresponde al otro. "
    "Las denuncias de `denuncias_por_grupo_de_delitos` coinciden con los conteos de la fuente. Para el total nacional "
    "de esos dos grupos use `delitos_contra_la_vida/densidad_1000km2_por_departamento` y "
    "`trata_personas/densidad_1000km2_por_departamento` (fila `departamento = '00'`, por 1.000 km²)."
)
# 13.1.3.2: el total no es la suma de categorías porque feminicidio e infanticidio usan otra población.
NOTA_TASA_VIDA = (
    "La fila de total no es la suma de las tasas por delito: la tasa de feminicidio usa la población de mujeres y "
    "la tasa de infanticidio usa la población de 0 a 12 años (notas (1) y (2)). Las demás tasas y el total usan la "
    "población total. Se conserva el total de la fuente."
)
NOTA_RESTO = {
    "texto": "El código dd9999 no es un código INE. Significa \"Resto de municipios\" del departamento dd.",
    "aplica_a": {"campo": "municipio"},
}

# Grupo del cuadro 2.1.1 → apartado del tema que lo detalla.
GRUPO_ALTA = {
    "Violencia familiar": "03", "Delitos contra la vida": "04", "Delitos contra la libertad sexual": "05",
    "Trata de personas, delitos conexos y tráfico de personas": "06", "Delitos contra la libertad": "07",
    "Delitos contra las personas": "08", "Delitos contra la propiedad": "09",
    "Delitos de armas de fuego": "10", "Delito de avasallamiento": "11",
}
# Cuadros 12.1.2 a 12.1.13 → grupo del cuadro 12.1.1 que detallan (etiqueta normalizada de 12.1.1).
GRUPO_12 = {
    "12.1.2": "Otros delitos contra la propiedad", "12.1.3": "Otros delitos contra la libertad",
    "12.1.4": "Delitos contra la fe pública", "12.1.5": "Delitos contra la función pública",
    "12.1.6": "Delitos contra la seguridad común", "12.1.7": "Delitos contra la función judicial",
    "12.1.8": "Otros delitos contra la vida",
    "12.1.9": "Delitos contra la economía nacional, la industria y el comercio",
    "12.1.10": "Delitos contra la familia",
    "12.1.11": "Delitos contra la integridad corporal y la dignidad del ser humano",
    "12.1.12": "Delitos contra la seguridad del Estado", "12.1.13": "Otros delitos contra la libertad sexual",
}
AVASALLAMIENTO_MUNICIPIO = "avasallamientos/denuncias_por_municipio"
AVASALLAMIENTO_MES = "avasallamientos/denuncias_por_mes"


# ---------------------------------------------------------------- medidas de un cuadro

# 13.4 y 13.6 (2024): la población es INE REV 2025. 13.5 y 13.7 usan superficie, no población.
# Solo hay 2024; el quiebre se advierte para comparar con tasas de años anteriores (REV 2020).
NOTA_POBLACION_RECURSOS = {
    "texto": "La población usada es INE REV 2025. Hay quiebre de serie respecto de valores de años anteriores "
             "calculados con la población proyectada REV 2020.",
    "aplica_a": {"campo": "valor"},
}
NOTA_UNIDAD_RECURSOS = {
    "texto": "La fuente rotula la unidad como \"En número\", pero los valores son razones (no enteros). La unidad de este paquete es la que describe el cálculo.",
    "aplica_a": {"campo": "valor"},
}


@dataclass(frozen=True)
class Medida:
    """Un tema, una medida, una llave: un cuadro de la fuente publicado entero en un paquete.

    Llave `pais` (ISO 3166-1 alfa-3): el cuadro no tiene total. Llave `departamento` (INE): la fila
    nacional se conserva con `es_total = true`, porque los valores son razones y no se derivan.
    """

    tema: str  # carpeta de datos/
    nombre: str
    cuadro: str
    llave: str  # pais | departamento
    titulo: str
    descripcion: str
    unidad: str
    entero: bool = False  # conteo: valor int64; si no, float64
    observaciones: tuple = ()
    valor_texto: str = ""  # descripción de `valor` (llave departamento)


MEDIDAS: tuple[Medida, ...] = (
    Medida("comparativo_internacional", "homicidio_intencional_numero", "1.1.1", "pais",
           "Homicidio intencional por país (número de casos)",
           "Número de casos de homicidio intencional por país de América Latina y el Caribe.",
           "Número de casos", entero=True),
    Medida("comparativo_internacional", "homicidio_intencional_tasa_100k", "1.1.2", "pais",
           "Tasa de homicidio intencional por país (por 100 mil habitantes)",
           "Tasa de homicidio intencional por 100 mil habitantes, por país de América Latina y el Caribe.",
           "Por 100 mil habitantes"),
    Medida("comparativo_internacional", "violencia_sexual_numero", "1.1.3", "pais",
           "Violencia sexual por país (número de casos)",
           "Número de casos de violencia sexual por país de América Latina y el Caribe.",
           "Número de casos", entero=True),
    Medida("comparativo_internacional", "violencia_sexual_tasa_100k", "1.1.4", "pais",
           "Tasa de violencia sexual por país (por 100 mil habitantes)",
           "Tasa de violencia sexual por 100 mil habitantes, por país de América Latina y el Caribe.",
           "Por 100 mil habitantes"),
    Medida("comparativo_internacional", "trata_personas_numero", "1.1.5", "pais",
           "Trata de personas por país (número de casos)",
           "Número de casos de trata de personas por país de América Latina y el Caribe.",
           "Número de casos", entero=True),
    Medida("recursos_policiales", "servidores_por_habitante", "13.4.1.1", "departamento",
           "Servidores públicos policiales por habitante, por departamento (2024)",
           "Servidores públicos policiales por cada 1.000 habitantes, por departamento. Incluye el valor nacional.",
           "Por 1000 habitantes", observaciones=(NOTA_POBLACION_RECURSOS,),
           valor_texto="Servidores policiales por 1.000 habitantes"),
    Medida("recursos_policiales", "servidores_por_km2", "13.5.1.1", "departamento",
           "Servidores públicos policiales por km², por departamento (2024)",
           "Servidores públicos policiales por cada 100 km², por departamento. Incluye el valor nacional.",
           "Por 100 km2", valor_texto="Servidores policiales por 100 km²"),
    Medida("recursos_policiales", "habitantes_por_infraestructura", "13.6.1.1", "departamento",
           "Habitantes por infraestructura policial, por departamento (2024)",
           "Número de habitantes por cada unidad de infraestructura policial, por departamento. Incluye el valor nacional.",
           "Habitantes por unidad de infraestructura policial",
           observaciones=(NOTA_POBLACION_RECURSOS, NOTA_UNIDAD_RECURSOS),
           valor_texto="Habitantes por unidad de infraestructura policial"),
    Medida("recursos_policiales", "superficie_por_infraestructura", "13.7.1.1", "departamento",
           "Superficie por infraestructura policial, por departamento (2024)",
           "Superficie en km² por cada unidad de infraestructura policial, por departamento. Incluye el valor nacional.",
           "km² por unidad de infraestructura policial", observaciones=(NOTA_UNIDAD_RECURSOS,),
           valor_texto="km² por unidad de infraestructura policial"),
)


def paises_iso3() -> dict[str, str]:
    """Nombre de país de la fuente (categoria_hoja_normalizada) a código ISO 3166-1 alfa-3.

    Viene de `dim_territorios` (filas `nivel_territorial = 'pais'` con código de 3 letras).
    """
    df = pd.read_parquet(DIM_TERRITORIOS, columns=["nivel_territorial", "nombre_canonico", "codigo_estandar"])
    df = df[(df.nivel_territorial == "pais") & (df.codigo_estandar.str.len() == 3)]
    assert df.nombre_canonico.is_unique, "dim_territorios: país repetido"
    return dict(zip(df.nombre_canonico, df.codigo_estandar, strict=True))


ISO3 = paises_iso3()

MARCA = re.compile(r"\s*\((?:\d+|\*|p)\)")


def limpiar(texto: str | None) -> str | None:
    if texto is None or pd.isna(texto):
        return None
    salida = MARCA.sub("", str(texto)).replace("*", "").strip()
    return salida or None


def _apartado(cuadro: str) -> str:
    return cuadro.split(".")[0].zfill(2)


def _tema(cuadro: str) -> str:
    if cuadro.startswith("13."):
        return TEMA_13[".".join(cuadro.split(".")[:3])]
    return _apartado(cuadro)


# ---------------------------------------------------------------- carga


def cargar_filas() -> pd.DataFrame:
    """Filas de origen en alcance: apartados 02–10, 12 y cuadros 13.1, 13.2 y 13.3."""
    df = duckdb.sql(
        f"""
        SELECT file_row_number AS fila, cuadro, dimension, sujeto_estadistico AS sujeto, unidad,
               ambito_ine_depto AS dep, anio, preliminar, categoria, categoria_padre,
               categoria_hoja_normalizada AS hoja, nivel, es_total, valor, titulo
        FROM read_parquet('{PARQUET}', file_row_number = true)
        WHERE regexp_matches(cuadro, '^([2-9]|10|12)\\.') OR regexp_matches(cuadro, '^13\\.[123]\\.')
        """
    ).df()
    df["anio"] = df.anio.astype(int)
    df["llave"] = df.cuadro + "|" + df.anio.astype(str)
    padres = set(zip(df.llave, df.categoria_padre))
    df["es_padre"] = [(k, c) in padres for k, c in zip(df.llave, df.categoria)]
    df["es_hoja"] = ~df.es_total & ~df.es_padre
    df["cat"] = df.hoja.map(limpiar)
    # Etiqueta normalizada del padre: la de la fila padre en el mismo cuadro y año.
    etiqueta_padre = {(k, c): e for k, c, e, p in zip(df.llave, df.categoria, df.cat, df.es_padre) if p}
    # Hijos del total (4.3.2.3: "Total > 18 - 29"): sin padre.
    totales = set(zip(df.llave[df.es_total], df.categoria[df.es_total]))
    hijo_de_total = pd.Series([(k, p) in totales for k, p in zip(df.llave, df.categoria_padre)], index=df.index)
    df["padre"] = [
        None if p in ("", None) or t or h else etiqueta_padre.get((k, p), limpiar(p))
        for k, p, t, h in zip(df.llave, df.categoria_padre, df.es_total, hijo_de_total)
    ]
    df["tema"] = df.cuadro.map(_tema)
    df["fem"] = df.titulo.str.contains("FEMINICIDIO")
    df["desglose"] = df.dimension.map(DESGLOSE)
    # 4.3.2.3: la dimensión dice "Sexo y grupo de edad", pero el título dice "SEGÚN GRUPO DE EDAD" (sin sexo).
    solo_edad = (df.desglose == "sexo_y_edad") & df.titulo.str.contains("SEGÚN GRUPO DE EDAD")
    df.loc[solo_edad, "desglose"] = "edad"
    df["ucod"] = df.unidad.map(UNIDAD)
    assert df.desglose.notna().all() and df.ucod.notna().all()
    for c, t, tit in df[df.cuadro.str.startswith("13.")][["cuadro", "tema", "titulo"]].drop_duplicates().itertuples(index=False):
        temas = [k for k, patron in PALABRA_TEMA.items() if re.search(patron, tit)]
        assert temas == [t], f"{c}: tema {t}, el título coincide con {temas}"
    return df


def notas_fuente(cuadros: list[str], filas: pd.DataFrame) -> list[dict]:
    """x-definiciones desde dim_cuadros.notas. Una entrada por texto, con los cuadros a los que aplica."""
    dim = duckdb.sql(f"SELECT cuadro, notas FROM read_parquet('{DIM_CUADROS}')").df().set_index("cuadro").notas
    salida: dict[str, dict] = {}
    categorias: dict[str, set] = {}
    for c in cuadros:
        texto = dim.get(c) or ""
        for trozo in (t.strip() for t in str(texto).split(" | ")):
            if not trozo:
                continue
            m = re.match(r"^(\((?:\d+|\*|p)\)|Nota)", trozo)
            marca = m.group(1) if m else None
            if trozo not in salida:
                salida[trozo] = {"marca": marca, "texto": trozo, "aplica_a": {"campo": "cuadro", "valores": [], "cuadros": []}}
                categorias[trozo] = set()
            salida[trozo]["aplica_a"]["cuadros"].append(c)
            if marca and marca not in ("(p)", "Nota"):
                crudas = filas[filas.cuadro == c].categoria.dropna().unique()
                categorias[trozo] |= {limpiar(e.split(" > ")[-1]) for e in crudas if marca in e}
    return [aplica_a(e, categorias[t]) for t, e in salida.items()]


def aplica_a(entrada: dict, categorias: set) -> dict:
    """Forma única de `aplica_a` (sección 9): {"campo": "categoria" | "cuadro", "valores": [...], "cuadros": [...]}."""
    cuadros = entrada["aplica_a"]["cuadros"]
    if categorias:
        entrada["aplica_a"] = {"campo": "categoria", "valores": sorted(categorias), "cuadros": cuadros}
    else:
        entrada["aplica_a"] = {"campo": "cuadro", "valores": list(cuadros), "cuadros": cuadros}
    return entrada


# ---------------------------------------------------------------- paquetes


@dataclass
class Paquete:
    tema: str
    nombre: str
    layout: str  # municipio | capital | departamento | mes | categoria
    ucod: str
    desglose: str
    sujeto: str
    fem: bool
    filas: pd.DataFrame  # filas de origen publicadas (hojas y totales no aditivos)
    nacional_aparte: bool = False
    observaciones: list = field(default_factory=list)
    df: pd.DataFrame | None = None
    derivados: list = field(default_factory=list)  # cuadros de la fuente que se obtienen sumando este paquete
    suma_categorias: bool = False  # tasa por categoría con un solo denominador: el total es Σ categorías
    total_es_suma: bool = True  # el total de cada cuadro de la fuente es la suma de sus filas en este paquete

    @property
    def ruta(self) -> str:
        return f"{TEMAS[self.tema][0]}/{self.nombre}"

    @property
    def cuadros(self) -> list[str]:
        return sorted(self.filas.cuadro.unique(), key=lambda c: [int(x) for x in c.split(".")])


def nombre_paquete(ucod: str, desglose: str, sujeto: str, fem: bool) -> str:
    base = "feminicidios" if fem else "denuncias"
    suj = SUJETO_SUFIJO[sujeto]
    if ucod == "numero":
        return f"{base}_por_{desglose}{suj}"
    if ucod == "tasa_100k":
        return f"{'feminicidios_' if fem else ''}tasa_100k_por_{desglose}{suj}"
    if ucod == "por_dia":
        return f"{base}_diarias_por_{desglose}{suj}"
    return f"{'feminicidios_' if fem else ''}{ucod}_por_{desglose}{suj}"


def armar_df(p: Paquete, dic: pd.DataFrame) -> pd.DataFrame:
    """Columnas publicadas del paquete, con la columna interna `fila` (fila de origen)."""
    f = p.filas
    aditiva = p.ucod in ADITIVA
    out = pd.DataFrame({"fila": f.fila.values, "cuadro": f.cuadro.values, "anio": f.anio.astype("int32").values,
                        "preliminar": f.preliminar.astype(bool).values, "es_total": f.es_total.astype(bool).values})
    dep = f.dep.values
    if p.layout == "municipio":
        es_resto = f.hoja.str.lower().str.startswith("resto").values
        base = pd.DataFrame({"departamento": dep, "municipio_obscd": f.hoja.values})
        unidos = base.merge(dic[["departamento", "municipio_obscd", "municipio", "municipio_ine"]],
                            on=["departamento", "municipio_obscd"], how="left", validate="m:1")
        assert len(unidos) == len(base)
        unidos.loc[es_resto, "municipio"] = unidos.departamento[es_resto] + "9999"
        unidos.loc[es_resto, "municipio_ine"] = RESTO
        assert unidos.municipio.notna().all(), f"{p.ruta}: municipio sin código: {unidos.municipio_obscd[unidos.municipio.isna()].unique()}"
        out["departamento"] = unidos.departamento.values
        out["municipio"] = unidos.municipio.values
        out["municipio_nombre"] = unidos.municipio_ine.values
        claves = ["departamento", "municipio", "municipio_nombre"]
    elif p.layout == "capital":
        cod = codigo_capital(dic, f.hoja.where(~f.es_total, "Sucre"))
        out["municipio"] = cod.municipio.where(~f.es_total.values, None).values
        out["municipio_nombre"] = cod.municipio_ine.where(~f.es_total.values, None).values
        out["departamento"] = [m[:2] if m else "00" for m in out.municipio]
        claves = ["departamento", "municipio", "municipio_nombre"]
    elif p.layout == "departamento":
        out["departamento"] = [("00" if t else DEPTO_CODIGO.get(h)) for h, t in zip(f.hoja, f.es_total)]
        assert out.departamento.notna().all(), f"{p.ruta}: departamento sin código"
        claves = ["departamento"]
    elif p.layout == "mes":
        out["departamento"] = dep
        out["mes"] = f.cat.map(MESES).values
        assert out.mes.notna().all(), f"{p.ruta}: mes no reconocido"
        out["mes"] = out.mes.astype("int8")
        claves = ["departamento", "mes"]
    else:
        out["departamento"] = dep
        out["categoria_padre"] = [None if t else v for v, t in zip(f.padre, f.es_total)]
        out["categoria"] = ["Total" if t else v for v, t in zip(f.cat, f.es_total)]
        claves = ["departamento", "categoria_padre", "categoria"]
        if out.categoria_padre.isna().all():
            claves.remove("categoria_padre")
    if p.ucod == "numero":
        assert (f.valor.round() == f.valor).all(), f"{p.ruta}: conteo no entero"
        out["valor"] = f.valor.round().astype("int64").values
    else:
        out["valor"] = f.valor.astype("float64").values
    columnas = ["fila", *claves, "anio", "preliminar", "valor"]
    if not aditiva and out.es_total.any():
        columnas.append("es_total")
    columnas.append("cuadro")
    out = out[columnas]
    llave = ["cuadro", "anio", *[c for c in claves if c not in ("municipio_nombre",)]]
    dup = out[out.duplicated(llave, keep=False)]
    assert dup.empty, f"{p.ruta}: llave repetida: {dup.head().to_dict('records')}"
    orden = [c for c in ["departamento", "municipio", "categoria_padre", "categoria", "mes", "anio", "cuadro"] if c in out]
    return out.sort_values(orden, na_position="first").reset_index(drop=True)


# ---------------------------------------------------------------- fórmulas


class Evaluador:
    """Suma de `valor` en un paquete para un filtro. Agrupa una vez por (paquete, columnas del filtro)."""

    def __init__(self, frames: dict[str, pd.DataFrame]):
        self.frames = frames
        self.cache: dict = {}

    def suma(self, ruta: str, filtro: dict) -> float | None:
        cols = tuple(sorted(filtro))
        if (ruta, cols) not in self.cache:
            df = self.frames[ruta]
            if "grupo" in cols:
                df = df.assign(grupo=df.categoria_padre.where(df.categoria_padre.notna(), df.categoria))
            g = df.groupby(list(cols), dropna=False).valor.sum()
            tabla = {}
            for k, v in g.items():
                k = k if isinstance(k, tuple) else (k,)
                tabla[tuple(None if pd.isna(x) else x for x in k)] = v
            self.cache[(ruta, cols)] = tabla
        return self.cache[(ruta, cols)].get(tuple(filtro[c] for c in cols))

    def valor(self, terminos: list) -> float | None:
        """Σ factor · suma(paquete, filtro). Un término es (paquete, filtro) o (paquete, filtro, factor)."""
        total = 0.0
        for t in terminos:
            v = self.suma(t[0], t[1])
            if v is None:
                return None
            total += v * (t[2] if len(t) > 2 else 1.0)
        return total


def igual(v: float | None, valor: float) -> bool:
    """Igualdad con tolerancia relativa 1e-9 (los conteos son exactos; las tasas y los cocientes, en coma flotante)."""
    return v is not None and abs(v - valor) <= 1e-9 * max(1.0, abs(valor))


def escalar(terminos: list, factor: float) -> list:
    return [(t[0], t[1], (t[2] if len(t) > 2 else 1.0) * factor) for t in terminos]


@dataclass
class Clasificador:
    filas: pd.DataFrame
    frames: dict = field(default_factory=dict)
    paquetes: dict = field(default_factory=dict)
    registro: dict = field(default_factory=dict)  # fila → {clase, paquete?, terminos?, motivo?}

    def __post_init__(self):
        self.ev = Evaluador(self.frames)

    def publicar(self, p: Paquete, dic: pd.DataFrame) -> Paquete:
        p.df = armar_df(p, dic)
        assert p.ruta not in self.paquetes, f"paquete repetido: {p.ruta}"
        self.paquetes[p.ruta] = p
        self.frames[p.ruta] = p.df.drop(columns="fila")
        self.ev.cache = {k: v for k, v in self.ev.cache.items() if k[0] != p.ruta}
        cols = [c for c in ("departamento", "municipio", "categoria_padre", "categoria", "mes") if c in p.df.columns]
        con_total = "es_total" in p.df.columns
        for r in p.df.to_dict("records"):
            filtro = {"cuadro": r["cuadro"], "anio": int(r["anio"])}
            for c in cols:
                v = r[c]
                filtro[c] = None if v is None or (isinstance(v, float) and pd.isna(v)) else (int(v) if c == "mes" else v)
            if con_total:
                filtro["es_total"] = bool(r["es_total"])
            clase = "c" if con_total and r["es_total"] else "a"
            self.registro[int(r["fila"])] = {"clase": clase, "paquete": p.ruta, "terminos": [(p.ruta, filtro)]}
        return p

    def terminos(self, fila: int) -> list:
        return self.registro[fila]["terminos"]

    def derivar(self, fila: int, terminos: list, valor: float) -> bool:
        if not igual(self.ev.valor(terminos), valor):
            return False
        self.registro[fila] = {"clase": "b", "terminos": terminos}
        return True

    def derivar_padres_y_totales(self, cuadro_filas: pd.DataFrame, aditiva: bool, alternativa=None) -> None:
        """Padres = Σ hijos; totales = Σ hojas (unidades aditivas). Los hijos deben estar registrados."""
        for llave, g in cuadro_filas.groupby("llave"):
            hojas = g[g.es_hoja]
            for r in g[g.es_padre & ~g.es_total].itertuples():
                hijos = hojas[hojas.padre == r.cat]
                assert len(hijos), f"{r.cuadro}: padre sin hijos"
                terms = [t for h in hijos.fila for t in self.terminos(int(h))]
                assert self.derivar(int(r.fila), terms, r.valor), f"{r.cuadro} {r.anio}: padre {r.cat} no es Σ hijos"
            if not aditiva:
                continue
            for r in g[g.es_total].itertuples():
                terms = [t for h in hojas.fila for t in self.terminos(int(h))]
                if self.derivar(int(r.fila), terms, r.valor):
                    continue
                if alternativa is not None and self.derivar(int(r.fila), alternativa(r), r.valor):
                    continue
                raise AssertionError(f"{r.cuadro} {r.anio}: total no derivable")

    def intentar(self, cuadro_filas: pd.DataFrame, terminos_hoja) -> bool:
        """Deriva todas las hojas de un cuadro con `terminos_hoja(fila)`. Si una falla, no registra nada."""
        nuevos = {}
        for r in cuadro_filas[cuadro_filas.es_hoja].itertuples():
            terms = terminos_hoja(r)
            if terms is None or not igual(self.ev.valor(terms), r.valor):
                return False
            nuevos[int(r.fila)] = {"clase": "b", "terminos": terms}
        self.registro.update(nuevos)
        return True

    def discrepancias(self, cuadro_filas: pd.DataFrame, terminos_hoja) -> tuple[int, list, set]:
        """Compara cada hoja con su fórmula. Devuelve (hojas, [(anio, categoria, fuente, suma | None)], paquetes que coinciden)."""
        malas, paquetes = [], set()
        hojas = cuadro_filas[cuadro_filas.es_hoja]
        for r in hojas.itertuples():
            terms = terminos_hoja(r)
            v = None if terms is None else self.ev.valor(terms)
            if igual(v, r.valor):
                paquetes |= {t[0] for t in terms}
            else:
                malas.append((int(r.anio), r.cat, r.valor, v))
        return len(hojas), sorted(malas), paquetes


def _num(v: float) -> str:
    if float(v).is_integer():
        return f"{int(v):,}".replace(",", ".")
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


LLAVE_TEXTO = {"departamento": "departamento", "capital": "municipio"}


def texto_discrepancias(cuadro: str, n: int, malas: list, paquetes: set, detalle: str, desglose: str) -> str:
    """Observación generada desde los datos: qué celdas del cuadro no son la suma del detalle publicado."""
    lista = ", ".join(f"`{x}`" for x in sorted(paquetes)) or "ningún paquete"
    celdas = "; ".join(
        f"{a}, {c}: {_num(v)} " + (f"frente a {_num(s)}" if s is not None else "(sin detalle publicado)")
        for a, c, v, s in malas
    )
    llave = LLAVE_TEXTO.get(desglose, "categoría")
    return (
        f"El cuadro {cuadro} no se deriva de {detalle}. {n - len(malas)} de {n} filas son iguales a la suma de {lista}. "
        f"No coinciden (año, {llave}: valor de la fuente frente a suma del detalle): {celdas}. "
        "Por eso se publica el cuadro de la fuente."
    )


# ---------------------------------------------------------------- metadatos y escritura


def _texto_ambito(p: Paquete) -> str:
    deps = sorted(p.df.departamento.unique())
    if p.layout in ("municipio",):
        return "en los municipios que publica la fuente"
    if deps == ["00"]:
        return "a nivel nacional"
    if p.layout in ("departamento", "capital"):
        return ("con el valor del conjunto de capitales" if p.layout == "capital" else "con el valor nacional") if "00" in deps else ""
    return "por departamento"


def meta_paquete(p: Paquete, filas: pd.DataFrame) -> dict:
    anios = sorted(p.df.anio.unique())
    tema_txt = "feminicidio" if p.fem else TEMAS[p.tema][1]
    desg = DESGLOSE_TEXTO[p.desglose] + SUJETO_TEXTO[p.sujeto]
    unidad = UNIDAD_TEXTO[p.ucod]
    if p.fem and p.ucod == "numero":
        unidad = "Número de denuncias de feminicidio"
    ambito = _texto_ambito(p)
    unidad_corta = unidad.split(" (")[0].removesuffix(" de feminicidio")
    titulo = f"{unidad_corta} de {tema_txt}, {desg}"
    if p.nacional_aparte:
        titulo += " (total nacional)"
    descripcion = f"{unidad} de {tema_txt}, {desg}, {ambito}, en Bolivia ({anios[0]}–{anios[-1]})."
    descripcion = descripcion.replace(", ,", ",").replace(",  ", ", ").replace("de feminicidio de feminicidio", "de feminicidio")
    assert ": " not in titulo + descripcion, "dos puntos en título o descripción (YAML)"
    cols = p.df.drop(columns="fila").columns
    total_capital = p.layout == "capital" and "es_total" in cols
    descripciones = {
        "departamento": "Código INE de departamento, 2 dígitos."
        + (" " + NOTA_CAPITAL_TOTAL[0].upper() + NOTA_CAPITAL_TOTAL[1:] if total_capital
           else " 00 = nacional." if "00" in set(p.df.departamento) else ""),
        "municipio": "Código de municipio INE, 6 dígitos."
        + (" Los que terminan en 9999 son \"Resto de municipios\" del departamento (código no estándar)." if p.layout == "municipio" else "")
        + (" Nulo en la fila de total." if p.layout == "capital" and "es_total" in cols else ""),
        "municipio_nombre": "Nombre del municipio según el catálogo INE."
        + (" Nulo en la fila de total." if p.layout == "capital" and "es_total" in cols else ""),
        "categoria_padre": "Categoría de primer nivel (por ejemplo, sexo o día). Nulo si la categoría no tiene nivel superior.",
        "categoria": "Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/."
        + (" \"Total\" en la fila de total." if "es_total" in cols else ""),
        "mes": "Mes del año, de 1 a 12.",
        "anio": "Año de la observación.",
        "preliminar": "Verdadero si el año es preliminar.",
        "valor": f"{unidad}.",
        "es_total": "Verdadero en la fila de total de la fuente. No se suma con las demás filas.",
        "cuadro": "Código del cuadro de origen en la fuente.",
    }
    if p.tema == "12":
        descripciones["categoria_padre"] = "Grupo de delitos (cuadro 12.1.1)."
        descripciones["categoria"] = "Delito. En los grupos sin desglose, igual al grupo. " + descripciones["categoria"]
    observaciones = list(p.observaciones)
    if total_capital:
        observaciones.append({"texto": NOTA_CAPITAL_TOTAL, "aplica_a": {"campo": "departamento", "cuadros": p.cuadros}})
    if p.desglose == "sexo_y_edad" and ((p.df.categoria_padre.isna()) & (p.df.categoria == "Indeterminado")).any():
        observaciones.append({"texto": NOTA_INDETERMINADO, "aplica_a": {"campo": "categoria", "cuadros": p.cuadros}})
    if p.suma_categorias:
        observaciones.append({
            "texto": "Las tasas por categoría usan el mismo denominador. El total de la fuente es la suma de las categorías "
                     "del mismo año y no se publica como fila.",
            "aplica_a": {"campo": "categoria", "cuadros": p.cuadros}})
    if "13.3.1.1" in p.cuadros:
        observaciones.append({"texto": NOTA_INTERCAMBIO_VIDA_TRATA, "aplica_a": {"campo": "cuadro", "cuadros": ["13.3.1.1"]}})
    if any(c in CORRECCION_UNIDAD for c in p.cuadros):
        observaciones += [{"texto": CORRECCION_UNIDAD[c], "aplica_a": {"campo": "valor", "cuadros": [c]}}
                          for c in p.cuadros if c in CORRECCION_UNIDAD]
    definiciones = notas_fuente(p.cuadros, filas)
    observaciones += observaciones_quiebre(definiciones)
    if p.layout == "municipio":
        observaciones.append(NOTA_RESTO)
    meta = {
        "nombre": p.nombre,
        "titulo": titulo,
        "descripcion": descripcion,
        "etiquetas": ["seguridad-ciudadana", "denuncias", TEMAS[p.tema][0].replace("_", "-")]
        + (["feminicidio"] if p.fem else []) + [p.desglose.replace("_", "-")],
        "dimensiones": [c for c in cols if c in ("departamento", "municipio", "categoria_padre", "categoria", "mes", "anio")],
        "granularidad": {"municipio": "municipality", "capital": "municipality"}.get(
            p.layout, "country" if list(p.df.departamento.unique()) == ["00"] else "department"),
        "frecuencia": "monthly" if p.layout == "mes" else "annual",
        "frecuencia_texto": "Mensual" if p.layout == "mes" else "Anual",
        "cuadros": p.cuadros,
        "renombres": renombres_columnas(p),
        "columnas": [{"name": c, "description": descripciones[c]} for c in cols],
        "unidad": unidad,
        "apartado_num": sorted({_apartado(c) for c in p.cuadros})[0],
        "cobertura": p.layout == "municipio",
        "definiciones": definiciones,
        "observaciones": observaciones,
        "como_usar": como_usar(p, cols) + (
            "\n\n### Cuadros de la fuente que se obtienen de este paquete\n\n"
            + ", ".join(f"`{c}`" for c in p.derivados)
            + ". Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican."
            + (" Los cuadros 13.2 (denuncias por día) son esas sumas divididas por 365, también en años bisiestos."
               if any(c.startswith("13.2.") for c in p.derivados) else "")
            if p.derivados else ""),
        "cuadros_derivados": p.derivados,
        "herramienta": HERRAMIENTA,
        "nota_origen": "El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.",
    }
    if p.layout == "municipio":
        meta["municipios_por_cuadro"] = municipios_por_cuadro(p.df)
    return meta


def departamentos_faltantes(p: Paquete) -> list[str]:
    """Nombres de los departamentos sin cuadro en un paquete departamental (por municipio, categoría o mes)."""
    deps = set(p.df.departamento)
    if deps == {"00"} or p.layout in ("departamento", "capital"):
        return []
    return [DEPARTAMENTOS[d] for d in sorted(set(DEPARTAMENTOS) - deps)]


def como_usar(p: Paquete, cols) -> str:
    partes = ["Las consultas siguientes se ejecutan desde la carpeta del paquete."]
    aditiva = p.ucod in ADITIVA
    deps = set(p.df.departamento)
    tiene_padre = "categoria_padre" in cols
    if not aditiva:
        clave = "municipio_nombre" if p.layout == "capital" else ("categoria" if "categoria" in cols else "departamento")
        if p.suma_categorias:
            partes.append(
                "Los valores son tasas o densidades. Entre categorías del mismo año la tasa se suma (mismo denominador). "
                "Entre territorios no se suma."
            )
            partes.append(
                "### Valor del conjunto por año\n\n```sql\n"
                "SELECT anio, sum(valor) AS valor FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;\n```"
            )
            filtro = ""
        else:
            partes.append(
                "Los valores son tasas o densidades. No se suman entre filas. "
                "La fila con `es_total = true` es el valor de la fuente para el conjunto (código `00`); se publica porque no se deriva de las demás."
            )
            partes.append(
                "### Valor del conjunto por año\n\n```sql\n"
                "SELECT anio, valor FROM 'dataset.parquet' WHERE es_total ORDER BY anio;\n```"
            )
            filtro = "NOT es_total AND "
        partes.append(
            f"### Ranking del último año\n\n```sql\n"
            f"SELECT {clave}, valor FROM 'dataset.parquet'\n"
            f"WHERE {filtro}anio = (SELECT max(anio) FROM 'dataset.parquet')\n"
            "ORDER BY valor DESC;\n```"
        )
        return "\n\n".join(partes)
    faltan = departamentos_faltantes(p)
    if faltan:
        nacional = f"Suma de los departamentos publicados (sin {', '.join(faltan)})"
    elif deps == {"00"}:
        nacional = "Valores nacionales"  # paquete nacional: no hay departamentos que sumar
    else:
        nacional = "Total nacional"
    if p.layout == "municipio":
        partes.append(
            "### Total por departamento\n\n"
            "El paquete no publica totales por departamento. Súmelos así. La fila de resto, si existe, entra en la suma.\n\n"
            "```sql\nSELECT departamento, anio, sum(valor) AS denuncias\nFROM 'dataset.parquet'\n"
            "GROUP BY departamento, anio\nORDER BY departamento, anio;\n```"
        )
        partes.append(f"### {nacional}\n\n```sql\nSELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;\n```")
        partes.append("### Municipios capitales\n\nLos cuadros de municipios capitales de la fuente se obtienen filtrando por código de municipio, por ejemplo `WHERE municipio = '020105'` (El Alto).")
        partes.append("### Cobertura de municipios\n\nLa fuente publica solo algunos municipios por cuadro. Un municipio que no está en el paquete no tiene valor cero.")
        return "\n\n".join(partes)
    if deps != {"00"} and p.layout != "departamento":
        titulo = "Suma de capitales por departamento" if p.layout == "capital" else "Total por departamento"
        partes.append(
            f"### {titulo}\n\n```sql\nSELECT departamento, anio, sum(valor) AS denuncias\n"
            "FROM 'dataset.parquet'\nGROUP BY departamento, anio\nORDER BY departamento, anio;\n```"
        )
    if p.layout == "mes":
        partes.append(
            f"### {nacional} por mes\n\n```sql\nSELECT anio, mes, sum(valor) AS denuncias\nFROM 'dataset.parquet'\n"
            "GROUP BY anio, mes\nORDER BY anio, mes;\n```"
        )
    elif p.layout == "categoria":
        if tiene_padre:
            aviso = ("Los grupos sin desglose tienen `categoria` igual a `categoria_padre`." if p.tema == "12" else
                     "Una fila con `categoria_padre` nulo es una categoría de primer nivel sin desglose.")
            partes.append(
                "### Total por categoría de primer nivel\n\n"
                f"{aviso} Para sumar por primer nivel:\n\n"
                "```sql\nSELECT anio, coalesce(categoria_padre, categoria) AS nivel_1, sum(valor) AS denuncias\n"
                "FROM 'dataset.parquet'\nGROUP BY ALL\nORDER BY anio, nivel_1;\n```"
            )
        if p.desglose == "sexo_y_edad" and (p.df.categoria_padre.isna() & (p.df.categoria == "Indeterminado")).any():
            assert (p.df.categoria[p.df.categoria_padre.isna()] == "Indeterminado").all(), p.ruta
            partes.append(
                f"### {nacional} por sexo y grupo de edad\n\n"
                "Las filas (nulo, Indeterminado) son sexo indeterminado sin desglose de edad. Esta consulta las suma "
                "con (Indeterminado, Indeterminado), para obtener la hoja nacional en una sola fila:\n\n"
                "```sql\nSELECT anio, coalesce(categoria_padre, 'Indeterminado') AS sexo, categoria AS edad, "
                "sum(valor) AS denuncias\nFROM 'dataset.parquet'\nGROUP BY ALL\nORDER BY ALL;\n```"
            )
        partes.append(
            f"### {nacional} por categoría\n\n```sql\nSELECT anio, "
            + ("categoria_padre, " if tiene_padre else "")
            + "categoria, sum(valor) AS denuncias\nFROM 'dataset.parquet'\nGROUP BY ALL\nORDER BY ALL;\n```"
        )
    elif p.layout == "departamento":
        partes.append("### Total nacional\n\n```sql\nSELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;\n```")
    elif p.layout == "capital":
        partes.append("### Valores por municipio capital\n\n```sql\nSELECT municipio_nombre, anio, valor FROM 'dataset.parquet' ORDER BY municipio, anio;\n```")
    if p.total_es_suma:
        partes.append("El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.")
    return "\n\n".join(partes)


# ---------------------------------------------------------------- construcción


def formula_nacional(cl: Clasificador, ruta: str, desglose: str):
    """Fórmula de una hoja nacional desde el paquete departamental `ruta` (misma llave, todos los departamentos).

    Sexo y grupo de edad: algunos departamentos publican "Indeterminado" sin desglose de edad (padre nulo).
    La hoja nacional (Indeterminado, Indeterminado) es Σ dep(Indeterminado, Indeterminado) + Σ dep(nulo, Indeterminado).
    """
    if desglose == "mes":
        return lambda h: [(ruta, {"anio": int(h.anio), "mes": MESES[h.cat]})]
    if "categoria_padre" not in cl.frames[ruta].columns:
        return lambda h: [(ruta, {"anio": int(h.anio), "categoria": h.cat})] if h.padre is None else None

    def f(h):
        terms = [(ruta, {"anio": int(h.anio), "categoria_padre": h.padre, "categoria": h.cat})]
        if h.padre == "Indeterminado" and h.cat == "Indeterminado":
            terms.append((ruta, {"anio": int(h.anio), "categoria_padre": None, "categoria": "Indeterminado"}))
            terms = [t for t in terms if cl.ev.suma(*t) is not None] or None
        return terms
    return f


def construir_temas(escribir: bool = True) -> dict:
    filas = cargar_filas()
    dic = cargar_diccionario()
    cl = Clasificador(filas)
    # Paquete municipal de avasallamientos: fuente de derivación para el apartado 02.
    cl.frames[AVASALLAMIENTO_MUNICIPIO] = leer_paquete_interno(AVASALLAMIENTO_MUNICIPIO)
    cuadros = filas.drop_duplicates("cuadro").set_index("cuadro")
    por_cuadro = {c: g for c, g in filas.groupby("cuadro")}
    municipal: dict[str, str] = {"11": AVASALLAMIENTO_MUNICIPIO}

    def nuevo(tema, layout, ucod, desglose, sujeto, fem, sel, nacional=False, obs=None):
        aditiva = ucod in ADITIVA
        obs = list(obs or [])
        # Tasas por categoría: si el total es Σ categorías en todos los años (mismo denominador), el total se deriva.
        suma_cat = False
        if not aditiva and layout == "categoria" and sel.es_total.any():
            hojas = sel[sel.es_hoja].groupby("llave").valor.sum()
            suma_cat = all(igual(hojas.get(k), v) for k, v in sel[sel.es_total].set_index("llave").valor.items())
            if not suma_cat:
                assert set(sel.cuadro) == {"13.1.3.2"}, f"{sorted(set(sel.cuadro))}: total de tasas por categoría no es Σ categorías"
                obs.append({"texto": NOTA_TASA_VIDA, "aplica_a": {"campo": "categoria", "cuadros": ["13.1.3.2"]}})
        p = Paquete(tema, nombre_paquete(ucod, desglose, sujeto, fem) + ("_nacional" if nacional else ""),
                    layout, ucod, desglose, sujeto, fem,
                    sel[sel.es_hoja | (sel.es_total & (not aditiva) & (not suma_cat))], nacional, obs)
        p.suma_categorias = suma_cat
        cl.publicar(p, dic)
        for c in sel.cuadro.unique():
            cl.derivar_padres_y_totales(por_cuadro[c], aditiva or suma_cat)
        return p

    layout_de = {"municipio": "municipio", "capital": "capital", "departamento": "departamento", "mes": "mes"}
    claves = ["tema", "fem", "desglose", "sujeto", "ucod"]
    cat = cuadros.reset_index()[["cuadro", *claves, "dep"]]
    cat["nac"] = cat.dep == "00"
    pendientes_nac = []
    obs_cuadro: dict[str, list] = {}  # observaciones de cuadros que no se derivan (se publican en el paso 5 o 6)
    # 13.2.x (denuncias por día): se derivan al final del conteo del año (paso 7).
    por_dia = sorted(cat[cat.ucod == "por_dia"].cuadro)
    cat_pub = cat[cat.ucod != "por_dia"]

    # 1. Detalle departamental (temas 03–10): un paquete por tema, desglose, sujeto y unidad.
    for key, g in cat_pub[~cat_pub.nac].groupby(claves):
        tema, fem, desglose, sujeto, ucod = key
        sel = filas[filas.cuadro.isin(g.cuadro)]
        p = nuevo(tema, layout_de.get(desglose, "categoria"), ucod, desglose, sujeto, fem, sel)
        if desglose == "municipio":
            municipal[tema] = p.ruta

    # 2. Cuadros nacionales con contraparte departamental: derivables o paquete aparte.
    dep_por_clave = {tuple(k): f"{TEMAS[k[0]][0]}/{nombre_paquete(k[4], k[2], k[3], k[1])}"
                     for k in cat[~cat.nac][claves].drop_duplicates().itertuples(index=False)}
    for r in cat_pub[cat_pub.nac].itertuples(index=False):
        key = (r.tema, r.fem, r.desglose, r.sujeto, r.ucod)
        if key not in dep_por_clave:
            pendientes_nac.append(r.cuadro)
            continue
        ruta = dep_por_clave[key]
        g = por_cuadro[r.cuadro]
        f_hoja = formula_nacional(cl, ruta, r.desglose)
        if cl.intentar(g, f_hoja):
            try:
                cl.derivar_padres_y_totales(g, True)
                continue
            except AssertionError:
                for h in g.fila:
                    cl.registro.pop(int(h), None)
        nombre = ruta.split("/")[-1]
        faltan = [DEPARTAMENTOS[d] for d in sorted(set(DEPARTAMENTOS) - set(cl.frames[ruta].departamento))]
        if faltan:
            texto = (f"La fuente no publica cuadros departamentales de {', '.join(faltan)} en el apartado {_apartado(r.cuadro)}. "
                     f"Por eso el cuadro nacional {r.cuadro} no es la suma de `{nombre}` y se publica aparte. "
                     "No lo sume con el paquete departamental.")
        else:
            n, malas, paquetes = cl.discrepancias(g, f_hoja)
            texto = texto_discrepancias(r.cuadro, n, malas, paquetes, f"la suma departamental (`{nombre}`)", r.desglose) + \
                " No lo sume con el paquete departamental."
        totales_distintos = []
        hojas = g[g.es_hoja].groupby("anio").valor.sum()
        for t in g[g.es_total].itertuples():
            if not igual(hojas.get(t.anio), t.valor):
                dep_suma = cl.ev.valor([(ruta, {"anio": int(t.anio)})])
                ref = por_cuadro.get(f"{int(r.tema)}.1.1.1")
                ref_total = None if ref is None else ref[ref.es_total & (ref.anio == t.anio)].valor
                iguales = ["a la suma departamental" if igual(dep_suma, t.valor) else None,
                           f"al total de {int(r.tema)}.1.1.1" if ref_total is not None and len(ref_total) == 1
                           and igual(ref_total.iloc[0], t.valor) else None]
                iguales = [x for x in iguales if x]
                totales_distintos.append(
                    f"En {t.anio}, el total de la fuente ({_num(t.valor)})"
                    + (f" es igual {' y '.join(iguales)}" if iguales else "")
                    + f"; la suma de las hojas de {r.cuadro} es {_num(hojas.get(t.anio, 0))}.")
        if totales_distintos:
            texto += " " + " ".join(totales_distintos) + " El total no es la suma de las filas de este paquete."
        motivo = {"texto": texto, "aplica_a": {"campo": "cuadro", "cuadros": [r.cuadro]}}
        p = Paquete(r.tema, nombre_paquete(r.ucod, r.desglose, r.sujeto, r.fem) + "_nacional",
                    layout_de.get(r.desglose, "categoria"), r.ucod, r.desglose, r.sujeto, r.fem,
                    g[g.es_hoja], True, [motivo])
        p.total_es_suma = not totales_distintos
        cl.publicar(p, dic)
        cl.derivar_padres_y_totales(g, True, alternativa=lambda t, ruta=ruta: [(ruta, {"anio": int(t.anio)})])

    # 3. Cuadros nacionales sin contraparte departamental.
    def publicar_nacional(cuadros_sel: list[str], obs=None) -> Paquete:
        sel = filas[filas.cuadro.isin(cuadros_sel)]
        r = cat.set_index("cuadro").loc[cuadros_sel[0]]
        obs = list(obs or []) + [o for c in cuadros_sel for o in obs_cuadro.get(c, [])]
        return nuevo(r.tema, layout_de.get(r.desglose, "categoria"), r.ucod, r.desglose, r.sujeto, r.fem, sel, obs=obs)

    def ruta_de(tema, desglose, sujeto, ucod="numero", fem=False) -> list[str]:
        base = f"{TEMAS[tema][0]}/{nombre_paquete(ucod, desglose, sujeto, fem)}"
        return [x for x in (base, base + "_nacional") if x in cl.frames]

    def es_especial(c: str) -> bool:
        r = cat.set_index("cuadro").loc[c]
        return r.ucod == "numero" and r.desglose in ("departamento", "capital", "sexo")

    # 3a. Nacionales sin contraparte y sin derivación especial: paquete propio (un paquete por clave).
    simples = [c for c in pendientes_nac if not c.startswith(("2.", "12.")) and not es_especial(c)]
    for key, g in cat_pub[cat_pub.cuadro.isin(simples)].groupby(claves):
        publicar_nacional(sorted(g.cuadro))

    # 3b. Derivaciones especiales: departamento y capital desde municipios, sexo desde sexo y edad,
    # feminicidios por departamento desde delitos por departamento.
    restantes = [c for c in pendientes_nac if c.startswith(("2.", "12."))]
    for c in [c for c in pendientes_nac if not c.startswith(("2.", "12.")) and es_especial(c)]:
        r = cat.set_index("cuadro").loc[c]
        g = por_cuadro[c]
        hecho = False
        intentos = []  # (detalle, fórmula) probadas, para la observación si ninguna sirve
        if r.tema in municipal and not r.fem and r.desglose in ("departamento", "capital"):
            M = municipal[r.tema]
            if r.desglose == "departamento":
                intentos.append((M, lambda h, M=M: [(M, {"departamento": DEPTO_CODIGO[h.cat], "anio": int(h.anio)})]))
            else:
                codigos = codigo_capital(dic, g[g.es_hoja].hoja).set_index("municipio_obscd").municipio.to_dict()
                intentos.append((M, lambda h, M=M, cod=codigos: [(M, {"municipio": cod[h.hoja], "anio": int(h.anio)})]))
        elif r.desglose == "sexo":
            for S in ruta_de(r.tema, "sexo_y_edad", r.sujeto):
                intentos.append((S, lambda h, S=S: [(S, {"grupo": h.cat, "anio": int(h.anio)})]))
        elif r.fem and r.desglose == "departamento":
            D = ruta_de(r.tema, "delito", "hecho_denunciado")[0]
            intentos.append((D, lambda h, D=D: [(D, {"categoria": "Feminicidio", "departamento": DEPTO_CODIGO[h.cat], "anio": int(h.anio)})]))
        for _, f_hoja in intentos:
            if cl.intentar(g, f_hoja):
                hecho = True
                break
        if hecho:
            cl.derivar_padres_y_totales(g, True)
        else:
            restantes.append(c)
            if intentos:
                M, f_hoja = intentos[0]
                n, malas, paquetes = cl.discrepancias(g, f_hoja)
                obs_cuadro[c] = [{"texto": texto_discrepancias(c, n, malas, paquetes, f"la suma de `{M}`", r.desglose),
                                  "aplica_a": {"campo": "cuadro", "cuadros": [c]}}]

    # 4. Apartado 12: un paquete por delito con el grupo (12.1.1) como categoría de primer nivel.
    doce = [c for c in restantes if c.startswith("12.")]
    restantes = [c for c in restantes if not c.startswith("12.")]
    if doce:
        g121 = por_cuadro["12.1.1"]
        detallados = set(GRUPO_12.values())
        assert detallados <= set(g121.cat), "grupo de 12.x sin fila en 12.1.1"
        sub = filas[filas.cuadro.isin([c for c in doce if c != "12.1.1"])].copy()
        sub["padre"] = sub.cuadro.map(GRUPO_12)
        sin_detalle = g121[g121.es_hoja & ~g121.cat.isin(detallados)].copy()
        sin_detalle["padre"] = sin_detalle.cat
        sel = pd.concat([sub, sin_detalle])
        obs = [{"texto": "Los grupos del cuadro 12.1.1 que la fuente no desglosa por delito se publican con `categoria` igual a `categoria_padre`. "
                         "Las filas de los demás grupos de 12.1.1 se obtienen sumando sus delitos.",
                "aplica_a": {"campo": "categoria", "cuadros": ["12.1.1"]}}]
        p = Paquete("12", "denuncias_por_delito", "categoria", "numero", "delito", "hecho_denunciado", False,
                    sel[sel.es_hoja], False, obs)
        cl.publicar(p, dic)
        for c in sub.cuadro.unique():
            cl.derivar_padres_y_totales(por_cuadro[c], True)
        ok = cl.intentar(g121[g121.cat.isin(detallados) | ~g121.es_hoja],
                         lambda h: [(p.ruta, {"categoria_padre": h.cat, "anio": int(h.anio)})])
        assert ok, "12.1.1: grupo no es la suma de su cuadro"
        cl.derivar_padres_y_totales(g121, True)

    # 5. Especiales no derivables: paquete propio.
    dos = [c for c in restantes if c.startswith("2.")]
    restantes = [c for c in restantes if not c.startswith("2.")]
    resto = cat_pub[cat_pub.cuadro.isin(restantes)]
    for key, g in resto.groupby(claves):
        publicar_nacional(sorted(g.cuadro))

    # 6. Apartado 02: suma de los temas 03–11. Lo no derivable se publica.
    no_derivables_02 = []

    def formula_tema(tema: str, filtro_tipo: str, h) -> list | None:
        if tema == "11":
            if filtro_tipo == "total":
                return [(AVASALLAMIENTO_MUNICIPIO, {"anio": int(h.anio)})]
            if filtro_tipo == "departamento":
                return [(AVASALLAMIENTO_MUNICIPIO, {"departamento": DEPTO_CODIGO[h.cat], "anio": int(h.anio)})]
            cod = codigo_capital(dic, pd.Series([h.hoja])).municipio.iloc[0]
            return [(AVASALLAMIENTO_MUNICIPIO, {"municipio": cod, "anio": int(h.anio)})]
        sufijo = {"total": "1.1.1", "departamento": "1.1.1", "capital": "1.1.3"}[filtro_tipo]
        fuente = por_cuadro[f"{int(tema)}.{sufijo}"]
        fuente = fuente[fuente.anio == h.anio]
        if filtro_tipo == "total":
            fila = fuente[fuente.es_total]
        else:
            fila = fuente[fuente.hoja == h.hoja]
        if len(fila) != 1 or int(fila.fila.iloc[0]) not in cl.registro:
            return None
        return cl.terminos(int(fila.fila.iloc[0]))

    for c in dos:
        g = por_cuadro[c]
        r = cat.set_index("cuadro").loc[c]
        if r.desglose == "grupo_de_delitos":
            f = lambda h: formula_tema(GRUPO_ALTA[h.cat], "total", h) if h.cat in GRUPO_ALTA else None
        else:
            f = lambda h, tipo=r.desglose: (
                None if any(formula_tema(t, tipo, h) is None for t in GRUPO_ALTA.values())
                else [x for t in GRUPO_ALTA.values() for x in formula_tema(t, tipo, h)])
        if cl.intentar(g, f):
            cl.derivar_padres_y_totales(g, True)
        else:
            no_derivables_02.append(c)
            n, malas, paquetes = cl.discrepancias(g, f)
            obs_cuadro[c] = [{"texto": texto_discrepancias(c, n, malas, paquetes, "la suma de los temas 03 a 11", r.desglose),
                              "aplica_a": {"campo": "cuadro", "cuadros": [c]}}]
    resto = cat_pub[cat_pub.cuadro.isin(no_derivables_02)]
    for key, g in resto.groupby(claves):
        publicar_nacional(sorted(g.cuadro))

    # 7. Denuncias por día (13.2.x): valor = conteo del año / 365 (factor constante, regla 1).
    no_derivables_dia = []
    for c in por_dia:
        r = cat.set_index("cuadro").loc[c]
        conteo = cat[(cat.tema == r.tema) & (cat.fem == r.fem) & (cat.desglose == r.desglose) & (cat.sujeto == r.sujeto)
                     & (cat.ucod == "numero") & cat.nac]
        assert len(conteo) == 1, f"{c}: cuadro de conteo no único: {conteo.cuadro.tolist()}"
        fuente = por_cuadro[conteo.cuadro.iloc[0]]
        llave = lambda t: (int(t.anio), None if t.es_total else t.cat)
        filas_conteo = {llave(t): int(t.fila) for t in fuente.itertuples()}
        nuevos, ok = {}, True
        for h in por_cuadro[c].itertuples():
            fc = filas_conteo.get(llave(h))
            terms = None if fc is None else escalar(cl.terminos(fc), FACTOR_POR_DIA)
            if terms is None or not igual(cl.ev.valor(terms), h.valor):
                ok = False
                break
            nuevos[int(h.fila)] = {"clase": "b", "terminos": terms}
        if ok:
            cl.registro.update(nuevos)
        else:
            no_derivables_dia.append(c)
    for key, g in cat[cat.cuadro.isin(no_derivables_dia)].groupby(claves):
        publicar_nacional(sorted(g.cuadro))

    # Control: cada fila de origen está clasificada y cada derivación se verifica.
    faltan = set(filas.fila.astype(int)) - set(cl.registro)
    assert not faltan, f"filas sin clasificar: {len(faltan)}; cuadros {sorted(filas[filas.fila.isin(faltan)].cuadro.unique())[:10]}"
    for f, reg in cl.registro.items():
        if reg["clase"] == "b":
            origen = filas.loc[filas.fila == f, "valor"].iloc[0]
            assert igual(cl.ev.valor(reg["terminos"]), origen), f"fila {f}: derivación no verificada"

    # Cuadros derivados por paquete y aviso del paquete nacional aparte.
    clave_cuadro = lambda c: [int(x) for x in c.split(".")]
    por_fila = filas.set_index("fila").cuadro
    derivados: dict[str, set] = {}
    for f, reg in cl.registro.items():
        if reg["clase"] == "b":
            for ruta in {t[0] for t in reg["terminos"]}:
                derivados.setdefault(ruta, set()).add(por_fila[f])
    publicados = {c for p in cl.paquetes.values() for c in p.cuadros}
    for ruta, p in cl.paquetes.items():
        p.derivados = sorted(derivados.get(ruta, set()) - publicados, key=clave_cuadro)
        faltan = departamentos_faltantes(p)
        if faltan:
            total = [q for q in cl.paquetes.values() if q.tema == p.tema and q.desglose == "departamento"
                     and q.ucod == "numero" and not q.fem]
            assert len(total) == 1, f"{ruta}: sin paquete de total por departamento"
            nacional = cl.paquetes.get(ruta + "_nacional")
            p.observaciones.append({
                "texto": f"La fuente no publica cuadros departamentales de {', '.join(faltan)} en el apartado "
                         f"{_apartado(p.cuadros[0])}. La suma de este paquete no es el total nacional. Use "
                         f"`{total[0].nombre}` ({', '.join(total[0].cuadros)})"
                         + (f" o `{nacional.nombre}` ({', '.join(nacional.cuadros)})" if nacional else "") + ".",
                "aplica_a": {"campo": "departamento", "cuadros": p.cuadros},
            })
        if p.nacional_aparte:
            base = cl.paquetes.get(ruta.removesuffix("_nacional"))
            if base is not None:
                base.observaciones.append({
                    "texto": f"El cuadro nacional {', '.join(p.cuadros)} de la fuente no es la suma exacta de este paquete en todas sus filas. "
                             f"Se publica aparte en `{p.nombre}`. No sume los dos paquetes.",
                    "aplica_a": {"campo": "cuadro", "cuadros": p.cuadros},
                })

    if escribir:
        for p in cl.paquetes.values():
            meta = meta_paquete(p, filas)
            escribir_paquete(APARTADOS / p.ruta, p.df.drop(columns="fila"), meta)
    return {"paquetes": cl.paquetes, "registro": cl.registro, "filas": filas}


def clasificacion(resultado: dict) -> pd.DataFrame:
    filas = resultado["filas"].set_index("fila")
    salida = []
    for f, reg in resultado["registro"].items():
        salida.append({"fila": f, "cuadro": filas.at[f, "cuadro"], "anio": int(filas.at[f, "anio"]),
                       "valor": filas.at[f, "valor"], "clase": reg["clase"], "paquete": reg.get("paquete"),
                       "terminos": reg.get("terminos"), "motivo": reg.get("motivo")})
    return pd.DataFrame(salida)



# ---------------------------------------------------------------- avasallamientos (apartado 11)


def filas_mes() -> pd.DataFrame:
    """Filas mensuales del cuadro 11.1.1.3 (sin total)."""
    crudo = consulta(
        """
        SELECT anio, valor, preliminar, categoria_hoja_normalizada AS nombre, cuadro
        FROM read_parquet('{PARQUET}')
        WHERE cuadro = '11.1.1.3' AND NOT es_total
        """
    )
    crudo["mes"] = crudo.nombre.map(MESES)
    assert crudo.mes.notna().all(), "etiqueta de mes no reconocida"
    assert (crudo.valor.round() == crudo.valor).all(), "valor no entero en un cuadro de conteo"
    crudo["departamento"] = "00"
    crudo["valor"] = crudo.valor.round().astype("int64")
    crudo["mes"] = crudo.mes.astype("int8")
    crudo["anio"] = crudo.anio.astype("int32")
    crudo["preliminar"] = crudo.preliminar.astype(bool)
    crudo = crudo.sort_values(["anio", "mes"]).reset_index(drop=True)
    return crudo[["departamento", "mes", "anio", "preliminar", "valor", "cuadro"]]


def construir_avasallamientos() -> dict:
    """Paquetes `avasallamientos/denuncias_por_municipio` y `avasallamientos/denuncias_por_mes`."""
    municipal = filas_municipales()
    mes = filas_mes()

    columnas_municipal = [
        {"name": "departamento", "description": "Código INE de departamento, 2 dígitos."},
        {"name": "municipio", "description": "Código de municipio, 6 dígitos. Los que terminan en 9999 son \"Resto de municipios\" del departamento (código no estándar)."},
        {"name": "municipio_nombre", "description": "Nombre del municipio según el catálogo INE."},
        {"name": "anio", "description": "Año de la observación."},
        {"name": "preliminar", "description": "Verdadero si el año es preliminar."},
        {"name": "valor", "description": "Número de denuncias."},
        {"name": "cuadro", "description": "Código del cuadro de origen en la fuente."},
    ]
    columnas_mes = [
        {"name": "departamento", "description": "00 = nacional."},
        {"name": "mes", "description": "Mes del año, de 1 a 12."},
        {"name": "anio", "description": "Año de la observación."},
        {"name": "preliminar", "description": "Verdadero si el año es preliminar."},
        {"name": "valor", "description": "Número de denuncias."},
        {"name": "cuadro", "description": "Código del cuadro de origen en la fuente."},
    ]

    def nota_preliminar(cuadros: list[str]) -> dict:
        return {
            "marca": "(p)",
            "texto": "Preliminar: el último año (2025) es preliminar. La columna preliminar lo indica por fila.",
            "aplica_a": {"campo": "cuadro", "valores": cuadros, "cuadros": cuadros},
        }

    municipal_meta = {
        "nombre": "denuncias_por_municipio",
        "titulo": "Denuncias de avasallamiento por municipio",
        "descripcion": "Denuncias de avasallamiento por municipio y año, en Bolivia (2019–2025).",
        "etiquetas": ["avasallamiento", "seguridad-ciudadana", "municipio", "denuncias"],
        "dimensiones": ["departamento", "municipio", "anio"],
        "granularidad": "municipality",
        "frecuencia": "annual",
        "frecuencia_texto": "Anual",
        "cuadros": sorted(municipal.cuadro.unique().tolist()),
        "municipios_por_cuadro": municipios_por_cuadro(municipal),
        "columnas": columnas_municipal,
        "cobertura": True,
        "unidad": "Número de denuncias",
        "apartado_num": "11",
        "definiciones": [nota_preliminar(sorted(municipal.cuadro.unique().tolist()))],
        "observaciones": [NOTA_RESTO],
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la carpeta del paquete.\n\n"
            "### Total por departamento\n\n"
            "El paquete no publica totales por departamento. Súmelos así. La fila de resto, si existe, entra en la suma.\n\n"
            "```sql\n"
            "SELECT departamento, anio, sum(valor) AS denuncias\n"
            "FROM 'dataset.parquet'\n"
            "GROUP BY departamento, anio\n"
            "ORDER BY departamento, anio;\n"
            "```\n\n"
            "### Total nacional\n\n"
            "```sql\n"
            "SELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;\n"
            "```\n\n"
            "### Cobertura de municipios\n\n"
            "La fuente publica solo algunos municipios por cuadro. Un municipio que no está en el paquete no tiene valor cero."
        ),
        "herramienta": HERRAMIENTA,
    }
    mes_meta = {
        "nombre": "denuncias_por_mes",
        "titulo": "Denuncias de avasallamiento por mes",
        "descripcion": "Denuncias de avasallamiento por mes y año, a nivel nacional (2019–2025).",
        "etiquetas": ["avasallamiento", "seguridad-ciudadana", "mes", "denuncias"],
        "dimensiones": ["mes", "anio"],
        "granularidad": "country",
        "frecuencia": "monthly",
        "frecuencia_texto": "Mensual",
        "cuadros": ["11.1.1.3"],
        "columnas": columnas_mes,
        "cobertura": False,
        "unidad": "Número de denuncias",
        "apartado_num": "11",
        "definiciones": [nota_preliminar(["11.1.1.3"])],
        "observaciones": [],
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la carpeta del paquete.\n\n"
            "### Total anual\n\n"
            "```sql\n"
            "SELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;\n"
            "```"
        ),
        "herramienta": HERRAMIENTA,
    }

    escribir_paquete(APARTADOS / AVASALLAMIENTO_MUNICIPIO, municipal, municipal_meta)
    escribir_paquete(APARTADOS / AVASALLAMIENTO_MES, mes, mes_meta)
    return {"filas_municipal": len(municipal), "filas_mes": len(mes)}


# ---------------------------------------------------------------- medidas de un cuadro: escritura


def _cuadro_medida(codigo: str) -> pd.DataFrame:
    return consulta(
        f"""
        SELECT cuadro, anio, valor, preliminar, categoria_hoja_normalizada AS nombre, categoria AS cruda, es_total
        FROM read_parquet('{{PARQUET}}')
        WHERE cuadro = '{codigo}'
        """
    )


def notas_medida(codigo: str, crudo: pd.DataFrame | None = None, llave: dict | None = None) -> list[dict]:
    """x-definiciones de un cuadro con la forma única de `aplica_a`.

    Si la marca de la nota está en etiquetas del cuadro (por ejemplo "Bolivia*" con la nota "(*)"), la nota
    se asigna a esos valores de la llave (`pais`); si no, al cuadro.
    """
    dim = duckdb.sql(f"SELECT notas FROM read_parquet('{DIM_CUADROS}') WHERE cuadro = '{codigo}'").df()
    texto = str(dim.notas.iloc[0]) if len(dim) and dim.notas.iloc[0] else ""
    salida = []
    for trozo in texto.split(" | "):
        trozo = trozo.strip()
        if not trozo:
            continue
        marca = re.match(r"^(\(\d+\)|\(\*\)|\(p\)|Nota:)", trozo)
        marca = marca.group(1) if marca else None
        aplica = {"campo": "cuadro", "valores": [codigo], "cuadros": [codigo]}
        if crudo is not None and marca and marca not in ("Nota:", "(p)"):
            senal = "*" if marca == "(*)" else marca
            marcadas = crudo[crudo.cruda.str.contains(senal, regex=False)]
            if len(marcadas):
                aplica = {"campo": "pais", "valores": sorted({llave[n] for n in marcadas.nombre}), "cuadros": [codigo]}
        salida.append({"marca": marca, "texto": trozo, "aplica_a": aplica})
    return salida


def _meta_medida(m: Medida) -> dict:
    return {
        "nombre": m.nombre,
        "titulo": m.titulo,
        "descripcion": m.descripcion,
        "frecuencia": "annual",
        "frecuencia_texto": "Anual",
        "cuadros": [m.cuadro],
        "unidad": m.unidad,
        "apartado_num": _apartado(m.cuadro),
        "cobertura": False,
        "observaciones": list(m.observaciones),
        "herramienta": HERRAMIENTA,
        "nota_origen": NOTA_ORIGEN,
    }


def _paquete_pais(m: Medida) -> dict:
    crudo = _cuadro_medida(m.cuadro)
    assert not crudo.es_total.any(), f"{m.cuadro}: el cuadro tiene total"
    df = pd.DataFrame(
        {
            "pais": crudo.nombre.map(ISO3),
            "anio": crudo.anio.astype("int32"),
            "preliminar": crudo.preliminar.astype(bool),
            "valor": crudo.valor.round().astype("int64") if m.entero else crudo.valor.astype("float64"),
            "cuadro": crudo.cuadro,
        }
    )
    assert df.pais.notna().all(), f"{m.cuadro}: país sin código ISO: {crudo.nombre[df.pais.isna()].tolist()}"
    df = df.sort_values("valor", ascending=False).reset_index(drop=True)
    meta = _meta_medida(m) | {
        "etiquetas": ["seguridad-ciudadana", "comparativo-internacional", "america-latina"],
        "dimensiones": ["pais", "anio"],
        "granularidad": "country",
        "columnas": [
            {"name": "pais", "description": "Código ISO 3166-1 alfa-3 del país."},
            {"name": "anio", "description": "Año de la observación."},
            {"name": "preliminar", "description": "Verdadero si el año es preliminar."},
            {"name": "valor", "description": "Valor publicado en la unidad del paquete."},
            {"name": "cuadro", "description": "Código del cuadro de origen en la fuente."},
        ],
        "definiciones": notas_medida(m.cuadro, crudo, ISO3),
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la carpeta del paquete.\n\n"
            "### Ranking del último año\n\n"
            "```sql\n"
            "SELECT pais, valor FROM 'dataset.parquet' WHERE anio = (SELECT max(anio) FROM 'dataset.parquet') "
            "ORDER BY valor DESC;\n"
            "```\n\n"
            "### Valor de Bolivia\n\n"
            "```sql\n"
            "SELECT anio, valor FROM 'dataset.parquet' WHERE pais = 'BOL';\n"
            "```"
        ),
    }
    return escribir_paquete(APARTADOS / m.tema / m.nombre, df, meta)


def _paquete_departamento(m: Medida) -> dict:
    crudo = _cuadro_medida(m.cuadro)
    df = pd.DataFrame(
        {
            "departamento": crudo.nombre.map(DEPTO_CODIGO),
            "anio": crudo.anio.astype("int32"),
            "preliminar": crudo.preliminar.astype(bool),
            "valor": crudo.valor.astype("float64"),
            "es_total": crudo.es_total.astype(bool),
            "cuadro": crudo.cuadro,
        }
    )
    assert (df.es_total == (df.departamento == "00")).all(), f"{m.cuadro}: la fila de total no es la nacional"
    assert df.departamento.notna().all(), f"{m.cuadro}: departamento sin código: {crudo.nombre[df.departamento.isna()].tolist()}"
    df = df.sort_values(["departamento", "anio"]).reset_index(drop=True)
    meta = _meta_medida(m) | {
        "etiquetas": ["seguridad-ciudadana", "policia", "recursos-policiales"],
        "dimensiones": ["departamento", "anio"],
        "granularidad": "department",
        "columnas": [
            {"name": "departamento", "description": "Código INE de departamento, 2 dígitos. 00 = nacional."},
            {"name": "anio", "description": "Año de la observación."},
            {"name": "preliminar", "description": "Verdadero si el año es preliminar."},
            {"name": "valor", "description": f"{m.valor_texto}, en la unidad del paquete."},
            {"name": "es_total", "description": "Verdadero en la fila nacional (departamento 00). No se suma con las demás filas."},
            {"name": "cuadro", "description": "Código del cuadro de origen en la fuente."},
        ],
        "definiciones": notas_medida(m.cuadro),
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la carpeta del paquete.\n\n"
            "### Valor nacional\n\n"
            "```sql\n"
            "SELECT anio, valor FROM 'dataset.parquet' WHERE es_total ORDER BY anio;\n"
            "```\n\n"
            "### Ranking departamental\n\n"
            "```sql\n"
            "SELECT departamento, valor FROM 'dataset.parquet' WHERE NOT es_total ORDER BY valor DESC;\n"
            "```\n\n"
            "Estos valores son razones o tasas. No se suman entre departamentos. "
            "El valor nacional (`00`) se publica porque no se deriva de los departamentos."
        ),
    }
    return escribir_paquete(APARTADOS / m.tema / m.nombre, df, meta)


ESCRITOR_POR_LLAVE = {"pais": _paquete_pais, "departamento": _paquete_departamento}


def construir_medidas() -> list[str]:
    """Un paquete por entrada de `MEDIDAS`. Devuelve las rutas `tema/paquete`."""
    for m in MEDIDAS:
        ESCRITOR_POR_LLAVE[m.llave](m)
    return [f"{m.tema}/{m.nombre}" for m in MEDIDAS]


# ---------------------------------------------------------------- construcción completa


def construir() -> dict:
    """Escribe todos los paquetes de temas en orden: avasallamientos, medidas de un cuadro, temas con derivación."""
    avasallamientos = construir_avasallamientos()
    medidas = construir_medidas()
    temas = construir_temas()
    return {"avasallamientos": avasallamientos, "medidas": sorted(medidas), "temas": len(temas["paquetes"])}
