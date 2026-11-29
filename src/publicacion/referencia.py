"""Paquetes de referencia (datos/referencia/) y documentos generados de docs/.

Paquetes (misma convención que los demás: readme.md, datapackage.json, dataset.parquet):

- `referencia/territorio`: departamentos (INE, ISO 3166-2:BO, Wikidata) y municipios (INE, 6 dígitos), con
  `es_capital`, los códigos `dd9999` de "Resto de municipios" y la llave de los pares del diccionario.
- `referencia/unidades`: las unidades de los paquetes publicados, con la unidad de la fuente y su tipo.
- `referencia/delitos`: la taxonomía de delitos, con el nombre de la fuente y la etiqueta normalizada.

Documentos generados:

- `mantenimiento/trazabilidad.md` y `mantenimiento/clasificacion_filas.parquet`: celda de origen (archivo, hoja,
  excel_row, excel_col, columna_header) y clase de cada una de las 56.434 filas, con la fórmula de derivación.
- `docs/fuentes.md`: fuentes, cuadros y descarga.

Se construye después de `publicacion.temas`: lee los paquetes en disco.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import duckdb
import pandas as pd

from publicacion.municipios import DICCIONARIO, RESTO, cargar_diccionario, codigo_capital
from publicacion.paquetes import (
    leer_paquete_interno,
    DATOS,
    dir_paquete,
    datapackages_publicados,
    DEPARTAMENTOS,
    DEPTO_CODIGO,
    DIM,
    FUENTE_URL,
    MESES,
    PARQUET,
    POLITICA,
    ROOT,
    fecha_generacion,
    sha256,
    tipo_frictionless,
)
from publicacion.temas import (
    AVASALLAMIENTO_MES,
    AVASALLAMIENTO_MUNICIPIO,
    ISO3,
    MEDIDAS,
    Evaluador,
    clasificacion,
    construir_temas,
    igual,
    limpiar,
)

CATALOGO_MUNICIPIOS = ROOT / "src" / "publicacion" / "insumos" / "municipios.csv"
CITA_MUNICIPIOS = (
    "Diccionario de municipios con códigos basados en el censo de población y vivienda 2024 del INE."
)
REFERENCIA = DATOS / "referencia"
DOCS = ROOT / "docs"
MANTENIMIENTO = ROOT / "mantenimiento"
HERRAMIENTA = Path(__file__)
TOTAL_FILAS = 56_434

ISO_3166_2 = {
    "01": "BO-H", "02": "BO-L", "03": "BO-C", "04": "BO-O", "05": "BO-P",
    "06": "BO-T", "07": "BO-S", "08": "BO-B", "09": "BO-N",
}
# Capitales de departamento (código INE). Los cuadros de capitales de la fuente agregan El Alto (020105).
CAPITALES = {"010101", "020101", "030101", "040101", "050101", "060101", "070101", "080101", "090101"}
EL_ALTO = "020105"
ENLACES = (
    "Documentación: [metodología](../../../docs/metodologia.md), "
    "[trazabilidad](../../../mantenimiento/trazabilidad.md) y "
    "[cruces entre paquetes](../../../docs/cruces/index.md)."
)


def _clave_cuadro(c: str) -> list[int]:
    return [int(x) for x in c.split(".")]


def paquetes_publicados() -> dict[str, dict]:
    """datapackage.json de cada paquete de datos (sin los de referencia), por ruta `tema/paquete`."""
    salida = {}
    for dp in datapackages_publicados():
        if dp.parent.parent.name == "referencia":
            continue
        salida[f"{dp.parent.parent.name}/{dp.parent.name}"] = json.loads(dp.read_text(encoding="utf-8"))
    return salida


def frames_publicados() -> dict[str, pd.DataFrame]:
    return {r: leer_paquete_interno(r) for r in paquetes_publicados()}


# ---------------------------------------------------------------- territorio


def tabla_territorio() -> pd.DataFrame:
    # municipios.csv: columnas codigo (sin ceros a la izquierda), municipio (nombre), departamento (nombre).
    cat = pd.read_csv(CATALOGO_MUNICIPIOS, dtype=str).rename(columns={"municipio": "municipio_nombre"})
    cat["municipio"] = cat.codigo.str.zfill(6)
    cat["departamento"] = cat.departamento.map(DEPTO_CODIGO)
    assert cat.departamento.notna().all(), "departamento del catálogo sin código"
    assert (cat.municipio.str[:2] == cat.departamento).all(), "prefijo del catálogo distinto del departamento"
    assert cat.municipio.is_unique, "código repetido en el catálogo"

    dic = cargar_diccionario()
    nombres = cat.set_index("municipio").municipio_nombre
    falta = dic[~dic.municipio.isin(nombres.index)]
    assert falta.empty, f"código del diccionario fuera del catálogo: {falta.municipio.tolist()}"
    distinto = dic[dic.municipio_ine.values != nombres.loc[dic.municipio].values]
    assert distinto.empty, f"nombre del diccionario distinto del catálogo: {distinto.municipio.tolist()}"

    wikidata = duckdb.sql(
        f"SELECT nombre_canonico, concepto_uri FROM read_parquet('{DIM / 'dim_territorios.parquet'}') "
        "WHERE nivel_territorial = 'departamento'"
    ).df().set_index("nombre_canonico").concepto_uri

    base = cat[["departamento", "municipio", "municipio_nombre"]]
    resto = pd.DataFrame({"departamento": sorted(DEPARTAMENTOS), "municipio": [d + "9999" for d in sorted(DEPARTAMENTOS)],
                          "municipio_nombre": RESTO})
    df = pd.concat([base, resto], ignore_index=True)
    df["departamento_nombre"] = df.departamento.map(DEPARTAMENTOS)
    df["departamento_iso"] = df.departamento.map(ISO_3166_2)
    df["departamento_uri"] = df.departamento_nombre.map(wikidata)
    assert df.departamento_uri.notna().all(), "departamento sin URI de Wikidata"
    df["es_capital"] = df.municipio.isin(CAPITALES)
    df["es_resto"] = df.municipio.str.endswith("9999")
    df = df.merge(dic[["municipio", "municipio_obscd", "verificacion"]], on="municipio", how="left", validate="1:1")
    df = df.sort_values("municipio").reset_index(drop=True)
    df["municipio_obscd"] = df.municipio_obscd.astype(object).where(df.municipio_obscd.notna(), None)
    df["verificacion"] = df.verificacion.astype(object).where(df.verificacion.notna(), None)
    return df[["departamento", "departamento_nombre", "departamento_iso", "departamento_uri", "municipio",
               "municipio_nombre", "es_capital", "es_resto", "municipio_obscd", "verificacion"]]


def control_capitales(df: pd.DataFrame) -> None:
    """Los municipios de los paquetes de capitales son las 9 capitales y El Alto."""
    publicados = set()
    for r in paquetes_publicados():
        if r.endswith("_por_capital"):
            m = pd.read_parquet(dir_paquete(r) / "dataset.parquet").municipio.dropna()
            publicados |= set(m)
    assert publicados == CAPITALES | {EL_ALTO}, f"capitales publicadas: {sorted(publicados)}"
    assert df.es_capital.sum() == 9 and df[df.es_capital].departamento.is_unique


# ---------------------------------------------------------------- unidades


def _tipo_unidad(unidad: str) -> tuple[str, str | None, bool]:
    """(tipo, denominador, aditiva) desde la unidad rotulada del paquete."""
    u = unidad.lower()
    if u.startswith("número"):
        return "conteo", None, True
    if "infraestructura" in u:
        return "razón", "unidad de infraestructura policial", False
    if "habitantes" in u:
        return "tasa", ("100.000 habitantes" if "100 mil" in u else "1.000 habitantes"), False
    if "km" in u:
        return "superficie", ("1.000 km²" if "1.000 km" in u or "1000 km" in u else "100 km²"), False
    raise AssertionError(f"unidad sin tipo: {unidad}")


def tabla_unidades() -> pd.DataFrame:
    dim = duckdb.sql(f"SELECT cuadro, unidad FROM read_parquet('{DIM / 'dim_cuadros.parquet'}')").df().set_index("cuadro").unidad
    uri = duckdb.sql(f"SELECT unidad, unidad_uri FROM read_parquet('{DIM / 'dim_unidades.parquet'}')").df().set_index("unidad").unidad_uri
    filas: dict[tuple, dict] = {}
    for ruta, pkg in paquetes_publicados().items():
        rotulo = pkg["resources"][0]["x-unidad"]
        assert rotulo, f"{ruta}: paquete sin unidad"
        for c in pkg["x-fuente"]["cuadros"]:
            k = (rotulo, dim[c])
            e = filas.setdefault(k, {"paquetes": set(), "cuadros": set()})
            e["paquetes"].add(ruta)
            e["cuadros"].add(c)
    salida = []
    for (rotulo, fuente), e in sorted(filas.items()):
        tipo, denominador, aditiva = _tipo_unidad(rotulo)
        salida.append({"unidad": rotulo, "unidad_fuente": fuente, "tipo": tipo, "denominador": denominador,
                       "aditiva": aditiva, "unidad_fuente_uri": uri[fuente],
                       "paquetes": len(e["paquetes"]), "cuadros": len(e["cuadros"])})
    df = pd.DataFrame(salida)
    df["paquetes"] = df.paquetes.astype("int32")
    df["cuadros"] = df.cuadros.astype("int32")
    return df


# ---------------------------------------------------------------- delitos


def tabla_delitos() -> pd.DataFrame:
    crudo = duckdb.sql(
        f"""
        SELECT DISTINCT o.categoria_concepto_id AS delito, d.tipo_taxonomia AS tipo,
               o.categoria_hoja_normalizada AS normalizada, o.categoria_hoja AS nombre_fuente,
               d.concepto_uri
        FROM read_parquet('{PARQUET}') o
        JOIN read_parquet('{DIM / 'dim_delitos.parquet'}') d ON d.delito_concepto_id = o.categoria_concepto_id
        WHERE o.dimension IN ('Delito', 'Grupo de delitos', 'Tipo de violencia') AND NOT o.es_total
        """
    ).df()
    crudo["categoria"] = crudo.normalizada.map(limpiar)
    df = crudo[["delito", "tipo", "categoria", "nombre_fuente", "concepto_uri"]].drop_duplicates()
    df = df.sort_values(["tipo", "categoria", "nombre_fuente"]).reset_index(drop=True)
    assert df.groupby("categoria").delito.nunique().max() == 1, "categoría con dos conceptos"
    assert df.groupby("delito").categoria.nunique().max() == 1, "concepto con dos categorías"
    assert not df.duplicated(["categoria", "nombre_fuente"]).any()
    return df


# ---------------------------------------------------------------- escritura de paquetes


def _readme(meta: dict, df: pd.DataFrame, paquete: dict, actualizado: str) -> str:
    fields = paquete["resources"][0]["schema"]["fields"]
    cabecera = (
        "---\n"
        "type: dataset\n"
        f"title: {meta['titulo']}\n"
        f"description: {meta['descripcion']}\n"
        "tags:\n" + "".join(f"- {t}\n" for t in meta["etiquetas"])
        + "skos:\n" + "".join(f"- {s}\n" for s in meta["skos"])
        + "dimensions:\n" + "".join(f"- {d}\n" for d in meta["dimensiones"])
        + "spatial:\n"
        "  country: BO\n"
        f"  granularity: {meta['granularidad']}\n"
        "contracts:\n"
        "- type: datapackage\n"
        "  path: ./datapackage.json\n"
        "lineage:\n"
        "  sources:\n" + "".join(f"  - url: {u}\n" for u in meta["fuentes"])
        + "  transformations:\n"
        f"  - tool: {HERRAMIENTA.relative_to(ROOT).as_posix()}\n"
        "    type: python_script\n"
        f"    hash: sha256:{sha256(HERRAMIENTA)}\n"
        "  version: 1.0.0\n"
        f"  updated_at: '{actualizado}'\n"
        "---\n\n"
    )
    filas = "\n".join(f"| `{f['name']}` | {f['type']} | {f['description']} |" for f in fields)
    observaciones = "\n".join(f"- {o['texto']}" for o in meta["observaciones"])
    return (
        cabecera
        + f"# {meta['titulo']}\n\n## Qué es\n\n{meta['descripcion']}\n\n"
        + f"| | |\n| --- | --- |\n| Filas | {len(df):,} |\n| Uso | Tabla de referencia para unir y leer los paquetes de `datos/` |\n\n"
        + ("Observaciones:\n\n" + observaciones + "\n\n" if observaciones else "")
        + "## Cómo usar\n\n| Columna | Tipo | Descripción |\n| --- | --- | --- |\n" + filas + "\n\n"
        + meta["como_usar"]
        + "\n\n## De dónde viene\n\n"
        + meta["origen"] + "\n\n"
        + f"Fecha de generación: {actualizado}. El hash del parquet y los archivos de origen están en `datapackage.json`.\n\n"
        + ENLACES + "\n\n"
    )


def escribir_referencia(nombre: str, df: pd.DataFrame, meta: dict) -> dict:
    carpeta = REFERENCIA / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    parquet = carpeta / "dataset.parquet"
    df.to_parquet(parquet, index=False)
    columnas = {c["name"]: c["description"] for c in meta["columnas"]}
    assert list(columnas) == list(df.columns), f"{nombre}: columnas sin descripción"
    paquete = {
        "name": nombre,
        "title": meta["titulo"],
        "description": meta["descripcion"],
        "version": "1.0.0",
        "x-fuente": {"url": FUENTE_URL, "archivos": meta["archivos"]},
        "x-definiciones": [],
        "x-observaciones": meta["observaciones"],
        "resources": [{
            "name": nombre,
            "path": "dataset.parquet",
            "format": "parquet",
            "mediatype": "application/vnd.apache.parquet",
            "bytes": parquet.stat().st_size,
            "hash": f"sha256:{sha256(parquet)}",
            "x-policy": POLITICA,
            "x-unidad": "",
            "schema": {
                "fields": [{"name": c, "type": tipo_frictionless(str(df[c].dtype)), "description": d}
                           for c, d in columnas.items()],
                "primaryKey": meta["llave"],
            },
        }],
    }
    (carpeta / "datapackage.json").write_text(json.dumps(paquete, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ahora = fecha_generacion()
    (carpeta / "readme.md").write_text(_readme(meta, df, paquete, ahora), encoding="utf-8")
    return paquete


def _archivo(path: Path) -> dict:
    try:
        ruta = path.relative_to(ROOT).as_posix()
    except ValueError:
        ruta = str(path)
    return {"path": ruta, "sha256": sha256(path)}


def construir_paquetes() -> dict[str, int]:
    territorio = tabla_territorio()
    control_capitales(territorio)
    escribir_referencia("territorio", territorio, {
        "titulo": "Territorio de Bolivia (departamentos y municipios)",
        "descripcion": "Códigos INE de departamento y municipio, código ISO 3166-2 BO del departamento, "
                       "capitales y nombres de municipio de la fuente OBSCD. " + CITA_MUNICIPIOS,
        "etiquetas": ["referencia", "territorio", "ine", "iso-3166-2", "municipio", "departamento"],
        "skos": ["http://www.wikidata.org/entity/Q750", "http://www.wikidata.org/entity/Q1062710"],
        "dimensiones": ["departamento", "municipio"],
        "granularidad": "municipality",
        "fuentes": [FUENTE_URL],
        "archivos": [_archivo(CATALOGO_MUNICIPIOS), _archivo(DICCIONARIO)],
        "llave": ["municipio"],
        "columnas": [
            {"name": "departamento", "description": "Código INE de departamento, 2 dígitos. Es la llave `departamento` de los paquetes. El código 00 (nacional) no tiene fila."},
            {"name": "departamento_nombre", "description": "Nombre del departamento."},
            {"name": "departamento_iso", "description": "Código ISO 3166-2:BO del departamento (por ejemplo, BO-H)."},
            {"name": "departamento_uri", "description": "Entidad de Wikidata del departamento."},
            {"name": "municipio", "description": "Código INE de municipio, 6 dígitos. Es la llave `municipio` de los paquetes. Los que terminan en 9999 son \"Resto de municipios\" del departamento (código no estándar)."},
            {"name": "municipio_nombre", "description": "Nombre del municipio según el catálogo de municipios (`src/publicacion/insumos/municipios.csv`)."},
            {"name": "es_capital", "description": "Verdadero en la capital del departamento (9 municipios). El Alto (020105) no es capital."},
            {"name": "es_resto", "description": "Verdadero en las filas dd9999 (\"Resto de municipios\")."},
            {"name": "municipio_obscd", "description": "Nombre del municipio tal como aparece en los cuadros OBSCD. Nulo si la fuente no lo nombra. Con `departamento` forma la llave del diccionario de municipios."},
            {"name": "verificacion", "description": "Cómo se resolvió el código del nombre OBSCD (nombre exacto o confirmación del usuario) y fecha. Nulo si la fuente no nombra el municipio."},
        ],
        "observaciones": [
            {"texto": "Hay una fila por municipio del catálogo y una fila dd9999 por departamento. Las columnas de departamento se repiten en cada fila. Para la lista de departamentos, use SELECT DISTINCT."},
            {"texto": "Los cuadros de \"municipios capitales de departamento y El Alto\" de la fuente tienen las 9 capitales (`es_capital`) y El Alto (020105)."},
            {"texto": "Los códigos de municipio vienen de `src/publicacion/insumos/municipios.csv`. " + CITA_MUNICIPIOS + " Los nombres OBSCD que no coinciden con el catálogo los confirmó el usuario."},
        ],
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la raíz del repositorio.\n\n"
            "### Departamentos\n\n```sql\n"
            "SELECT DISTINCT departamento, departamento_nombre, departamento_iso\n"
            "FROM 'datos/referencia/territorio/dataset.parquet'\nORDER BY departamento;\n```\n\n"
            "### Nombre y código ISO para un paquete por departamento\n\n```sql\n"
            "SELECT d.departamento, t.departamento_nombre, t.departamento_iso, d.anio, d.denuncias\n"
            "FROM 'datos/apartados/alta_connotacion_social/denuncias_por_departamento/dataset.parquet' d\n"
            "JOIN (SELECT DISTINCT departamento, departamento_nombre, departamento_iso\n"
            "      FROM 'datos/referencia/territorio/dataset.parquet') t USING (departamento)\n"
            "ORDER BY d.anio, d.departamento;\n```\n\n"
            "### Pares del diccionario de municipios\n\n```sql\n"
            "SELECT departamento, municipio_obscd, municipio, municipio_nombre\n"
            "FROM 'datos/referencia/territorio/dataset.parquet'\nWHERE municipio_obscd IS NOT NULL\nORDER BY municipio;\n```"
        ),
        "origen": (
            f"Códigos y nombres de municipio: `src/publicacion/insumos/municipios.csv`. {CITA_MUNICIPIOS} Nombres OBSCD y "
            "verificación: diccionario `src/publicacion/insumos/municipios_obscd.csv`. Wikidata: "
            "`mantenimiento/intermedios/dimensiones/dim_territorios.parquet`. Fuente de los nombres OBSCD: "
            f"Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. {FUENTE_URL}"
        ),
    })

    unidades = tabla_unidades()
    escribir_referencia("unidades", unidades, {
        "titulo": "Unidades de medida de los paquetes",
        "descripcion": "Unidad de cada paquete publicado, con la unidad que rotula la fuente, el tipo (conteo, tasa, "
                       "razón o superficie) y si se suma entre filas.",
        "etiquetas": ["referencia", "unidades", "tasas", "qudt"],
        "skos": ["http://www.wikidata.org/entity/Q47574"],
        "dimensiones": ["unidad", "unidad_fuente"],
        "granularidad": "country",
        "fuentes": [FUENTE_URL],
        "archivos": [{"path": "datos/apartados/*/*/datapackage.json (x-unidad, x-fuente.cuadros)"},
                     _archivo(DIM / "dim_cuadros.parquet"), _archivo(DIM / "dim_unidades.parquet")],
        "llave": ["unidad", "unidad_fuente"],
        "columnas": [
            {"name": "unidad", "description": "Unidad del paquete (`x-unidad` en su datapackage.json). Es el rótulo que muestra el readme.md."},
            {"name": "unidad_fuente", "description": "Unidad que rotula la fuente en sus cuadros."},
            {"name": "tipo", "description": "conteo (número de casos), tasa (por habitantes), superficie (por km²) o razón (por unidad de infraestructura policial)."},
            {"name": "denominador", "description": "Denominador de la unidad. Nulo en los conteos."},
            {"name": "aditiva", "description": "Verdadero si los valores se suman entre filas. Las tasas, superficies y razones no se suman entre territorios."},
            {"name": "unidad_fuente_uri", "description": "URI de la unidad de la fuente (QUDT o vocabulario del proyecto)."},
            {"name": "paquetes", "description": "Número de paquetes publicados con esta pareja de unidades."},
            {"name": "cuadros", "description": "Número de cuadros de la fuente con esta pareja de unidades."},
        ],
        "observaciones": [
            {"texto": "La unidad del paquete puede ser distinta de la de la fuente: 13.6.1.1 y 13.7.1.1 dicen \"En número\" y \"En km2\", pero son razones. El cuadro 4.1.2.2 dice \"En porcentaje\", pero son conteos; no se publica, porque se deriva de otro paquete."},
            {"texto": "Las tasas por habitantes tienen quiebre de serie en 2024 (cambio de la población del denominador). Cada paquete lo dice en `x-observaciones`."},
            {"texto": "Las denuncias por día (cuadros 13.2, \"Por 365 días\") no tienen paquete: se derivan del conteo dividido por 365."},
        ],
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la raíz del repositorio.\n\n"
            "### Unidades que no se suman\n\n```sql\n"
            "SELECT unidad, tipo, denominador FROM 'datos/referencia/unidades/dataset.parquet'\n"
            "WHERE NOT aditiva ORDER BY tipo, unidad;\n```\n\n"
            "### Unidad corregida respecto de la fuente\n\n```sql\n"
            "SELECT unidad, unidad_fuente FROM 'datos/referencia/unidades/dataset.parquet'\n"
            "WHERE (tipo = 'conteo') <> (unidad_fuente = 'En número');\n```"
        ),
        "origen": "Se genera desde los `datapackage.json` publicados y desde `dim_cuadros` y `dim_unidades` de `mantenimiento/intermedios/dimensiones/`.",
    })

    delitos = tabla_delitos()
    escribir_referencia("delitos", delitos, {
        "titulo": "Taxonomía de delitos",
        "descripcion": "Delitos, grupos de delitos y tipos de violencia de la fuente, con la etiqueta normalizada "
                       "que usan los paquetes en `categoria` y `categoria_padre`.",
        "etiquetas": ["referencia", "delitos", "taxonomia", "codigo-penal"],
        "skos": ["http://www.wikidata.org/entity/Q83267"],
        "dimensiones": ["delito", "categoria"],
        "granularidad": "country",
        "fuentes": [FUENTE_URL],
        "archivos": [_archivo(DIM / "dim_delitos.parquet"), _archivo(PARQUET)],
        "llave": ["categoria", "nombre_fuente"],
        "columnas": [
            {"name": "delito", "description": "Identificador del concepto (por ejemplo, DELITO:ABIGEATO o GRUPO_DELITO:...)."},
            {"name": "tipo", "description": "delito, grupo_delitos o tipo_violencia."},
            {"name": "categoria", "description": "Etiqueta normalizada, igual a `categoria` (o `categoria_padre` en `otros_delitos/denuncias_por_delito`) de los paquetes."},
            {"name": "nombre_fuente", "description": "Etiqueta tal como aparece en el cuadro de la fuente, con marcas de nota y mayúsculas originales."},
            {"name": "concepto_uri", "description": "URI del concepto (Wikidata o vocabulario del proyecto)."},
        ],
        "observaciones": [
            {"texto": "Una categoría puede tener varios nombres en la fuente (por ejemplo, \"Feminicidio\" y \"Feminicidio(1)\"). Hay una fila por pareja (categoría, nombre de la fuente)."},
            {"texto": "Las filas de total de la fuente no están en la tabla. En los paquetes de tasas, la fila de total tiene `categoria = 'Total'`."},
        ],
        "como_usar": (
            "Las consultas siguientes se ejecutan desde la raíz del repositorio.\n\n"
            "### Delitos con más de un nombre en la fuente\n\n```sql\n"
            "SELECT categoria, list(nombre_fuente) AS nombres\nFROM 'datos/referencia/delitos/dataset.parquet'\n"
            "GROUP BY categoria HAVING count(*) > 1 ORDER BY categoria;\n```\n\n"
            "### Unir un paquete por delito con la taxonomía\n\n```sql\n"
            "SELECT DISTINCT p.delito, d.delito AS concepto, d.concepto_uri\n"
            "FROM 'datos/apartados/delitos_contra_la_vida/denuncias_por_delito/dataset.parquet' p\n"
            "JOIN 'datos/referencia/delitos/dataset.parquet' d ON d.categoria = p.delito\nORDER BY p.delito;\n```"
        ),
        "origen": "Se genera desde `mantenimiento/intermedios/dimensiones/dim_delitos.parquet` y las etiquetas de `mantenimiento/intermedios/obscd_dossier.parquet` "
                  f"(dimensiones Delito, Grupo de delitos y Tipo de violencia). Fuente: OBSCD, E-Dossier. {FUENTE_URL}",
    })
    return {"territorio": len(territorio), "unidades": len(unidades), "delitos": len(delitos)}


# ---------------------------------------------------------------- clasificación de filas (trazabilidad)


def _origen() -> pd.DataFrame:
    df = duckdb.sql(
        f"""
        SELECT file_row_number AS fila, cuadro, anio, valor, es_total, categoria_hoja_normalizada AS hoja,
               ambito_ine_depto AS dep, archivo, hoja AS hoja_excel, excel_row, excel_col, columna_header
        FROM read_parquet('{PARQUET}', file_row_number = true)
        """
    ).df()
    df["anio"] = df.anio.astype(int)
    df["fila"] = df.fila.astype(int)
    return df


def _clases_fuera_de_temas(o: pd.DataFrame, dic: pd.DataFrame) -> dict[int, dict]:
    """Avasallamientos (11) y medidas de un cuadro (01 y 13.4–13.7), con la misma forma de fórmula que los temas."""
    registro: dict[int, dict] = {}

    def poner(fila, clase, terminos, paquete=None):
        registro[int(fila)] = {"clase": clase, "paquete": paquete, "terminos": terminos}

    for m in MEDIDAS:
        ruta = f"{m.tema}/{m.nombre}"
        for r in o[o.cuadro == m.cuadro].itertuples():
            if m.llave == "pais":
                poner(r.fila, "a", [(ruta, {"pais": ISO3[r.hoja], "anio": r.anio})], ruta)
            else:
                dep = "00" if r.es_total else DEPTO_CODIGO[r.hoja]
                poner(r.fila, "c" if r.es_total else "a", [(ruta, {"departamento": dep, "anio": r.anio})], ruta)

    codigo = dict(zip(zip(dic.departamento, dic.municipio_obscd), dic.municipio))
    o11 = o[o.cuadro.str.startswith("11.")]
    for r in o11.itertuples():
        if r.cuadro.startswith("11.2."):
            if r.es_total:
                poner(r.fila, "b", [(AVASALLAMIENTO_MUNICIPIO, {"cuadro": r.cuadro, "anio": r.anio})])
            else:
                cod = r.dep + "9999" if r.hoja.lower().startswith("resto") else codigo[(r.dep, r.hoja)]
                poner(r.fila, "a", [(AVASALLAMIENTO_MUNICIPIO, {"cuadro": r.cuadro, "anio": r.anio, "municipio": cod})], AVASALLAMIENTO_MUNICIPIO)
        elif r.cuadro == "11.1.1.3":
            if r.es_total:
                poner(r.fila, "b", [(AVASALLAMIENTO_MES, {"anio": r.anio})])
            else:
                poner(r.fila, "a", [(AVASALLAMIENTO_MES, {"anio": r.anio, "mes": MESES[r.hoja]})], AVASALLAMIENTO_MES)
        elif r.cuadro == "11.1.1.1":
            filtro = {"anio": r.anio} if r.es_total else {"departamento": DEPTO_CODIGO[r.hoja], "anio": r.anio}
            poner(r.fila, "b", [(AVASALLAMIENTO_MUNICIPIO, filtro)])
        elif r.cuadro == "11.1.1.2":
            hojas = o11[(o11.cuadro == r.cuadro) & (o11.anio == r.anio) & ~o11.es_total].hoja if r.es_total else pd.Series([r.hoja])
            codigos = codigo_capital(dic, hojas).municipio
            poner(r.fila, "b", [(AVASALLAMIENTO_MUNICIPIO, {"municipio": c, "anio": r.anio}) for c in codigos])
        else:
            raise AssertionError(f"cuadro del apartado 11 sin regla: {r.cuadro}")
    return registro


def _json_terminos(terminos: list) -> str:
    return json.dumps(
        [{"paquete": t[0], "filtro": t[1], "factor": t[2] if len(t) > 2 else 1.0} for t in terminos],
        ensure_ascii=False, sort_keys=False,
        default=lambda v: v.item() if hasattr(v, "item") else str(v),
    )


def clasificar() -> pd.DataFrame:
    """Clase y fórmula de cada fila de origen (56.434). Cada fórmula se evalúa sobre los paquetes en disco."""
    o = _origen()
    temas = clasificacion(construir_temas(escribir=False)).set_index("fila")
    registro = {int(f): {"clase": r.clase, "paquete": r.paquete, "terminos": r.terminos} for f, r in temas.iterrows()}
    otros = _clases_fuera_de_temas(o, cargar_diccionario())
    assert not set(otros) & set(registro), "fila clasificada dos veces"
    registro.update(otros)
    assert set(registro) == set(o.fila) and len(registro) == TOTAL_FILAS, "filas sin clasificar"

    ev = Evaluador(frames_publicados())
    valor = o.set_index("fila").valor
    for f, reg in registro.items():
        assert igual(ev.valor(reg["terminos"]), valor[f]), f"fila {f}: la fórmula no da el valor de origen"

    df = o.drop(columns=["hoja", "dep"]).rename(columns={"hoja_excel": "hoja"})
    df["clase"] = df.fila.map(lambda f: registro[f]["clase"])
    df["paquete"] = df.fila.map(lambda f: registro[f]["paquete"])
    df["paquete"] = df.paquete.astype(object).where(df.paquete.notna(), None)
    df["formula"] = df.fila.map(lambda f: _json_terminos(registro[f]["terminos"]))
    df["anio"] = df.anio.astype("int32")
    df["excel_row"] = df.excel_row.astype("int32")
    df["excel_col"] = df.excel_col.astype("int32")
    df = df.sort_values("fila").reset_index(drop=True)
    return df[["fila", "cuadro", "anio", "archivo", "hoja", "excel_row", "excel_col", "columna_header",
               "es_total", "valor", "clase", "paquete", "formula"]]


# ---------------------------------------------------------------- documentos generados


def _regla(formulas: pd.Series) -> str:
    """Resumen de las fórmulas de un cuadro: paquetes, columnas del filtro y factor."""
    partes = Counter()
    for js in formulas:
        for t in json.loads(js):
            factor = "" if t["factor"] == 1 else f" × 1/{round(1 / t['factor'])}"
            partes[f"`{t['paquete']}` [{', '.join(sorted(t['filtro']))}]{factor}"] += 1
    return "; ".join(sorted(partes))


def escribir_trazabilidad(cls: pd.DataFrame) -> None:
    MANTENIMIENTO.mkdir(exist_ok=True)
    destino = MANTENIMIENTO / "clasificacion_filas.parquet"
    cls.to_parquet(destino, index=False)
    dim = duckdb.sql(f"SELECT cuadro, archivo, hoja FROM read_parquet('{DIM / 'dim_cuadros.parquet'}')").df().set_index("cuadro")
    conteo = cls.clase.value_counts().reindex(list("abcd"), fill_value=0)
    cls = cls.assign(apartado=cls.cuadro.str.split(".").str[0].str.zfill(2))
    por_apartado = cls.pivot_table(index="apartado", columns="clase", values="fila", aggfunc="count", fill_value=0)
    por_apartado = por_apartado.reindex(columns=list("abcd"), fill_value=0)
    lineas_ap = "\n".join(
        f"| {a} | {r.a:,} | {r.b:,} | {r.c:,} | {r.d:,} | {r.sum():,} |".replace(",", ".") for a, r in por_apartado.iterrows()
    )
    filas_cuadro = []
    for cuadro in sorted(cls.cuadro.unique(), key=_clave_cuadro):
        g = cls[cls.cuadro == cuadro]
        n = g.clase.value_counts()
        publicados = ", ".join(f"`{p}`" for p in sorted(g.paquete.dropna().unique())) or "—"
        regla = _regla(g[g.clase == "b"].formula) or "—"
        filas_cuadro.append(
            f"| {cuadro} | {dim.at[cuadro, 'archivo']} | {dim.at[cuadro, 'hoja']} | {len(g)} | "
            f"{n.get('a', 0)} | {n.get('b', 0)} | {n.get('c', 0)} | {publicados} | {regla} |"
        )
    ahora = fecha_generacion()
    n = lambda v: f"{int(v):,}".replace(",", ".")  # noqa: E731
    texto = f"""# Trazabilidad

Este documento se genera automáticamente. No lo edite a mano. Fecha de generación: {ahora}.

## Celda de origen

Cada fila de `mantenimiento/intermedios/obscd_dossier.parquet` guarda la celda del Excel de origen. Los paquetes de `datos/` solo guardan `cuadro`; las demás columnas están aquí y en `mantenimiento/intermedios/`.

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `archivo` | string | Nombre del archivo `.xlsx` descargado del portal OBSCD. La URL y el sha256 están en `src/extraccion/descarga/download_manifest.json`. |
| `hoja` | string | Nombre de la hoja del libro Excel. |
| `excel_row` | integer | Fila de la celda en la hoja (base 1). |
| `excel_col` | integer | Columna de la celda en la hoja (base 1). |
| `columna_header` | string | Texto del encabezado de la columna, por ejemplo `2025(p)`. |

Los valores crudos de las etiquetas (`categoria`, `categoria_padre`, `categoria_hoja`) también están en `mantenimiento/intermedios/obscd_dossier.parquet`. Las etiquetas de los paquetes quitan las marcas de nota (`(1)`, `(*)`, `(p)`).

## Clasificación de las filas de origen

El archivo [`clasificacion_filas.parquet`](clasificacion_filas.parquet) tiene una fila por fila de origen ({n(TOTAL_FILAS)} filas). Columnas: `fila` (número de fila en `obscd_dossier.parquet`, base 0), `cuadro`, `anio`, las cinco columnas de la celda de origen, `es_total`, `valor`, `clase`, `paquete` y `formula`.

| Clase | Significado | Filas |
| --- | --- | ---: |
| a | Publicada en un paquete (`paquete`) | {n(conteo["a"])} |
| b | Derivable: suma de filas de paquetes publicados | {n(conteo["b"])} |
| c | Total no aditivo conservado en un paquete (`es_total = true`) | {n(conteo["c"])} |
| d | Excluida | {n(conteo["d"])} |
| | Total | {n(conteo.sum())} |

Por apartado:

| Apartado | a | b | c | d | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
{lineas_ap}

## Fórmulas de derivación

`formula` es una lista JSON de términos `{{"paquete", "filtro", "factor"}}`. El valor de la fila es Σ factor × Σ `valor` de las filas del paquete que cumplen el filtro. En las filas (a) y (c) la fórmula tiene un término: la fila del paquete. El constructor evalúa cada fórmula sobre los paquetes en disco; la prueba de reconciliación lo repite.

El filtro `grupo` significa `coalesce(categoria_padre, categoria)`. El factor 1/365 está en los cuadros 13.2 (denuncias por día).

Ejemplo: valor de una fila derivable, desde la raíz del repositorio.

```sql
SELECT cuadro, anio, valor, formula
FROM 'mantenimiento/clasificacion_filas.parquet'
WHERE clase = 'b' AND cuadro = '11.1.1.1'
ORDER BY anio
LIMIT 3;
```

Celdas de origen de un paquete:

```sql
SELECT cuadro, anio, archivo, hoja, excel_row, excel_col, columna_header
FROM 'mantenimiento/clasificacion_filas.parquet'
WHERE paquete = 'avasallamientos/denuncias_por_mes'
ORDER BY anio, excel_row;
```

## Cuadros

Por cuadro: archivo y hoja de origen, filas por clase, paquetes donde se publica y regla de derivación de las filas (b): paquete y columnas del filtro.

| Cuadro | Archivo | Hoja | Filas | a | b | c | Publicado en | Derivación (b) |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- | --- |
""" + "\n".join(filas_cuadro) + "\n"
    (MANTENIMIENTO / "trazabilidad.md").write_text(texto, encoding="utf-8")


def escribir_fuentes() -> None:
    manifest = json.loads((ROOT / "src" / "extraccion" / "descarga" / "download_manifest.json").read_text(encoding="utf-8"))
    catalogo = pd.read_csv(ROOT / "src" / "extraccion" / "descarga" / "catalog.csv", dtype=str)
    por_fuente = duckdb.sql(
        f"SELECT fuente, elaboracion, count(*) AS cuadros FROM read_parquet('{DIM / 'dim_cuadros.parquet'}') GROUP BY ALL ORDER BY cuadros DESC"
    ).df()
    por_apartado = catalogo.groupby("apartado_title").size()
    estados = Counter(m["status"] for m in manifest)
    mb = sum(m["bytes"] or 0 for m in manifest) / 1e6
    ahora = fecha_generacion()
    lineas_f = "\n".join(f"| {r.fuente} | {r.elaboracion} | {r.cuadros} |" for r in por_fuente.itertuples())
    lineas_a = "\n".join(f"| {a} | {c} |" for a, c in por_apartado.items())
    texto = f"""# Fuentes

Este documento se genera automáticamente. No lo edite a mano. Fecha de generación: {ahora}.

## Origen

- Publicación: E-Dossier de Seguridad Ciudadana del Observatorio Boliviano de Seguridad Ciudadana y Lucha Contra las Drogas (OBSCD), Ministerio de Gobierno. {FUENTE_URL}
- Archivos: {len(manifest)} libros Excel (`.xlsx`), uno por cuadro. Estado de la descarga: {", ".join(f"{k} = {v}" for k, v in sorted(estados.items()))}. Tamaño total: {mb:.1f} MB.
- Manifest: `src/extraccion/descarga/download_manifest.json` (URL, ruta local, bytes y sha256 de cada archivo). Inventario de enlaces: `src/extraccion/descarga/catalog.csv` y `src/extraccion/descarga/catalog.json`.
- Los Excel (`src/extraccion/descarga/raw/`) no se versionan. El manifest no registra la fecha de descarga; la extracción (`mantenimiento/intermedios/`) es del 2026-11-27.

## Fuente de los datos por cuadro

| Fuente | Elaboración | Cuadros |
| --- | --- | ---: |
{lineas_f}

Los cuadros 1.1.1 a 1.1.5 (comparativo internacional) vienen de UNODC. Sus notas dicen que son los datos más actualizados disponibles de UNODC.

## Archivos por apartado del portal

| Apartado | Archivos |
| --- | ---: |
{lineas_a}

## Otras fuentes del proyecto

- Catálogo de municipios (`src/publicacion/insumos/municipios.csv`): códigos de municipio de 6 dígitos. {CITA_MUNICIPIOS} Se usa en `datos/referencia/territorio`.
- Diccionario de municipios OBSCD: `src/publicacion/insumos/municipios_obscd.csv` (105 pares; 11 códigos confirmados por el usuario).
- Wikidata: entidades de departamentos, países y delitos (`mantenimiento/intermedios/dimensiones/`).
"""
    (DOCS / "fuentes.md").write_text(texto, encoding="utf-8")


def construir() -> dict:
    filas = construir_paquetes()
    cls = clasificar()
    escribir_trazabilidad(cls)
    escribir_fuentes()
    return {"paquetes": filas, "clases": cls.clase.value_counts().to_dict()}

