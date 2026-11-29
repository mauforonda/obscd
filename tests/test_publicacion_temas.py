"""Pruebas de esquema y documentación de los paquetes de temas (apartados 02–12 y tasas 13.1–13.3)."""

from __future__ import annotations

import json
import re

import duckdb
import pandas as pd
import pytest

from publicacion.temas import NOMBRE_COLUMNA_CATEGORIA, NOMBRE_COLUMNA_PADRE, NOMBRE_COLUMNA_VALOR
from publicacion.paquetes import APARTADOS, leer_archivo_interno, DATOS, PARQUET
from publicacion.temas import DIM_CUADROS, MEDIDAS, NOTA_QUIEBRE_CENSO, TEMAS, es_nota_poblacion

PROHIBIDAS = {"archivo", "hoja", "excel_row", "excel_col", "columna_header"}
TIPO = {"integer": "int", "number": "float", "boolean": "bool", "string": "object"}
AVASALLAMIENTOS = {"avasallamientos/denuncias_por_municipio", "avasallamientos/denuncias_por_mes"}


@pytest.fixture(scope="module")
def paquetes(temas) -> dict[str, tuple[dict, pd.DataFrame]]:
    salida = {}
    for ruta in temas["paquetes"]:
        carpeta = APARTADOS / ruta
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        salida[ruta] = (pkg, pd.read_parquet(carpeta / "dataset.parquet"))
    return salida


def test_carpetas_sin_paquetes_sobrantes(temas) -> None:
    esperados = set(temas["paquetes"]) | AVASALLAMIENTOS | {f"{m.tema}/{m.nombre}" for m in MEDIDAS}
    for carpeta in {c for c, _ in TEMAS.values()} | {m.tema for m in MEDIDAS}:
        for sub in (APARTADOS / carpeta).iterdir():
            if sub.is_dir():
                assert f"{carpeta}/{sub.name}" in esperados, f"paquete sin constructor: {sub}"


def test_tipos_coinciden_con_el_esquema(paquetes) -> None:
    for ruta, (pkg, df) in paquetes.items():
        campos = {f["name"]: f["type"] for f in pkg["resources"][0]["schema"]["fields"]}
        assert list(campos) == list(df.columns), ruta
        for nombre, tipo in campos.items():
            dtype = str(df[nombre].dtype)
            assert dtype.startswith(TIPO[tipo]) or (tipo == "string" and dtype.startswith("str")), f"{ruta}.{nombre}: {dtype} vs {tipo}"


def test_conteos_enteros_y_razones_number(paquetes) -> None:
    for ruta, (pkg, df) in paquetes.items():
        unidad = pkg["resources"][0]["x-unidad"]
        campos = {f["name"]: f["type"] for f in pkg["resources"][0]["schema"]["fields"]}
        valor = next(n for n in campos if n in set(NOMBRE_COLUMNA_VALOR.values()))
        if unidad.startswith("Número"):
            assert campos[valor] == "integer", ruta
        else:
            assert campos[valor] == "number", ruta


def test_una_unidad_por_paquete(paquetes) -> None:
    dim = duckdb.sql(f"SELECT cuadro, unidad FROM read_parquet('{DIM_CUADROS}')").df().set_index("cuadro").unidad
    for ruta, (pkg, df) in paquetes.items():
        assert pkg["resources"][0]["x-unidad"], ruta
        # 4.1.2.2: la fuente dice "En porcentaje" pero son conteos (corrección documentada).
        unidades = {"En número" if c == "4.1.2.2" else dim[c] for c in pkg["x-fuente"]["cuadros"]}
        assert len(unidades) == 1, f"{ruta}: {unidades}"
        assert set(df.cuadro) == set(pkg["x-fuente"]["cuadros"]), ruta


def test_sin_trazabilidad(paquetes) -> None:
    for ruta, (_, df) in paquetes.items():
        assert not (set(df.columns) & PROHIBIDAS), ruta
        assert "cuadro" in df.columns, ruta


def test_sin_nulos_salvo_permitidos(paquetes) -> None:
    for ruta, (_, df) in paquetes.items():
        for c in df.columns:
            nulos = df[c].isna()
            if c in {"dia_semana", "sexo", "grupo_delito"}:
                assert not (df[c] == "").any(), f"{ruta}: {c} vacío en vez de nulo"
                continue
            if c in ("municipio", "municipio_nombre") and "es_total" in df:
                assert (~nulos | df.es_total).all(), f"{ruta}.{c}: nulo fuera de la fila de total"
                continue
            assert not nulos.any(), f"{ruta}.{c}: nulos"


def test_llaves_de_territorio(paquetes) -> None:
    for ruta, (_, df) in paquetes.items():
        assert df.departamento.str.fullmatch(r"0\d").all(), ruta
        if "municipio" in df:
            m = df[df.municipio.notna()]
            assert m.municipio.str.fullmatch(r"\d{6}").all(), ruta
            assert (m.municipio.str[:2] == m.departamento).all(), f"{ruta}: departamento distinto del prefijo"
        if "es_total" in df:
            assert (df[df.es_total].departamento == "00").all(), ruta


def test_categorias_sin_marcas(paquetes) -> None:
    for ruta, (_, df) in paquetes.items():
        for c in ("categoria", "categoria_padre"):
            if c in df:
                assert not df[c].dropna().str.contains(r"\((?:\d+|\*|p)\)").any(), f"{ruta}.{c}"


def test_notas_y_observaciones(paquetes) -> None:
    dim = duckdb.sql(f"SELECT cuadro, notas FROM read_parquet('{DIM_CUADROS}')").df().set_index("cuadro").notas
    for ruta, (pkg, _) in paquetes.items():
        textos = {d["texto"] for d in pkg["x-definiciones"]}
        for c in pkg["x-fuente"]["cuadros"]:
            for trozo in filter(None, (t.strip() for t in str(dim[c] or "").split(" | "))):
                assert trozo in textos, f"{ruta}: nota de {c} ausente"
        cambio = any(es_nota_poblacion(t) for t in textos)
        quiebre = any("quiebre de serie" in o["texto"] for o in pkg["x-observaciones"])
        assert cambio == quiebre, f"{ruta}: observación de quiebre de serie"
        if "4.1.2.2" in pkg["x-fuente"]["cuadros"]:
            assert any("En porcentaje" in o["texto"] for o in pkg["x-observaciones"]), ruta


def _bloques_sql(texto: str) -> list[str]:
    return re.findall(r"```sql\n(.*?)```", texto, flags=re.S)


def test_readme_tres_secciones_y_consultas_que_funcionan(paquetes, monkeypatch) -> None:
    for ruta in paquetes:
        carpeta = APARTADOS / ruta
        texto = (carpeta / "readme.md").read_text(encoding="utf-8")
        for seccion in ("## Qué es", "## Cómo usar", "## De dónde viene"):
            assert seccion in texto, f"{ruta}: falta {seccion}"
        bloques = _bloques_sql(texto)
        assert bloques, f"{ruta}: sin consulta duckdb"
        monkeypatch.chdir(carpeta)
        con = duckdb.connect()
        for sql in bloques:
            assert con.execute(sql).fetchall(), f"{ruta}: consulta sin filas"
        con.close()
        df = paquetes[ruta][1]
        hay_desglose_bajo_departamento = bool({"municipio", "categoria", "mes"} & set(df.columns))
        if df.departamento.nunique() > 1 and "es_total" not in df and hay_desglose_bajo_departamento:
            assert any("GROUP BY departamento" in b for b in bloques), f"{ruta}: falta agregación por departamento"


def test_paquetes_nacionales_aparte_documentados(paquetes) -> None:
    for ruta, (pkg, df) in paquetes.items():
        if ruta.endswith("_nacional"):
            assert set(df.departamento) == {"00"}, ruta
            base = ruta.removesuffix("_nacional")
            if base in paquetes:
                obs = " ".join(o["texto"] for o in paquetes[base][0]["x-observaciones"])
                assert ruta.split("/")[-1] in obs, f"{base}: no menciona {ruta}"


def _todos_los_paquetes() -> list:
    """Paquetes de datos (sin los paquetes de referencia de datos/referencia/)."""
    return sorted(p.parent for p in DATOS.rglob("datapackage.json") if p.parent.parent.name != "referencia")


def test_total_nacional_del_readme_igual_al_de_la_fuente(monkeypatch) -> None:
    """Cada consulta "Total nacional" de un readme da, por año, el total del cuadro nacional de la fuente.

    El cuadro de referencia es el cuadro nacional (ámbito 00) del mismo apartado, feminicidio o no, sujeto y
    dimensión; si no existe, el cuadro nacional por departamento del apartado.
    """
    origen = duckdb.sql(
        f"""
        SELECT cuadro, split_part(cuadro, '.', 1) AS apartado, dimension, sujeto_estadistico AS sujeto,
               titulo LIKE '%FEMINICIDIO%' AS fem, ambito_ine_depto AS dep, unidad, anio, valor, es_total
        FROM read_parquet('{PARQUET}')
        """
    ).df()
    meta = origen.drop_duplicates("cuadro").set_index("cuadro")
    totales = origen[origen.es_total & (origen.dep == "00") & origen.unidad.isin(["En número", "En porcentaje"])]
    revisados = 0
    for carpeta in _todos_los_paquetes():
        texto = (carpeta / "readme.md").read_text(encoding="utf-8")
        bloques = re.findall(r"### Total nacional[^\n]*\n\n(?:[^\n]*\n\n)?```sql\n(.*?)```", texto, flags=re.S)
        if not bloques:
            continue
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        m = meta.loc[pkg["x-fuente"]["cuadros"][0]]
        base = totales[(totales.apartado == m.apartado) & (totales.fem == m.fem)]
        ref = base[(base.dimension == m.dimension) & (base.sujeto == m.sujeto)]
        if ref.empty:
            ref = base[base.dimension == "Departamento"]
        assert ref.cuadro.nunique() == 1, f"{carpeta}: cuadro nacional de referencia no único: {sorted(set(ref.cuadro))}"
        esperado = ref.set_index("anio").valor
        monkeypatch.chdir(carpeta)
        for sql in bloques:
            res = duckdb.sql(sql).df()
            obtenido = res.groupby("anio")[res.columns[-1]].sum()
            assert sorted(obtenido.index) == sorted(esperado.index), f"{carpeta.name}: años distintos"
            dif = (obtenido - esperado.reindex(obtenido.index)).abs()
            assert (dif < 1e-6).all(), (
                f"{carpeta.relative_to(DATOS)}: el total nacional del readme no es el de {ref.cuadro.iloc[0]}: "
                f"{dif[dif >= 1e-6].to_dict()}")
        revisados += 1
    assert revisados >= 30, f"solo {revisados} readme con total nacional"


CAMPOS_NOTA = {"pais", "cuadro", "delito", "grupo_delito", *NOMBRE_COLUMNA_CATEGORIA.values(), *NOMBRE_COLUMNA_PADRE.values()}


def test_forma_de_definiciones_y_fuente() -> None:
    """x-definiciones: aplica_a = {campo: categoria | pais | cuadro, valores, cuadros}. Sin listas vacías en x-fuente."""
    for carpeta in _todos_los_paquetes():
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        for d in pkg["x-definiciones"]:
            a = d["aplica_a"]
            assert set(a) == {"campo", "valores", "cuadros"}, f"{carpeta}: {a}"
            assert a["campo"] in CAMPOS_NOTA and a["valores"] and a["cuadros"], f"{carpeta}: {a}"
            assert set(a["cuadros"]) <= set(pkg["x-fuente"]["cuadros"]), carpeta
        if "municipios_por_cuadro" in pkg["x-fuente"]:
            assert pkg["x-fuente"]["municipios_por_cuadro"], f"{carpeta}: municipios_por_cuadro vacío"


def test_violencia_sexual_bolivia_con_marca() -> None:
    pkg = json.loads((APARTADOS / "comparativo_internacional" / "violencia_sexual_numero" / "datapackage.json").read_text(encoding="utf-8"))
    marca = [d["aplica_a"] for d in pkg["x-definiciones"] if d["marca"] == "(*)"]
    assert marca == [{"campo": "pais", "valores": ["BOL"], "cuadros": ["1.1.3"]}]


def test_mes_int8_y_total_de_capitales_documentado() -> None:
    for carpeta in _todos_los_paquetes():
        df = leer_archivo_interno(carpeta / "dataset.parquet")
        if "mes" in df:
            assert str(df.mes.dtype) == "int8", carpeta
            assert df.mes.between(1, 12).all(), carpeta
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        if "municipio" in df and "es_total" in df:
            campos = {f["name"]: f["description"] for f in pkg["resources"][0]["schema"]["fields"]}
            frase = "conjunto de las 9 capitales y El Alto; no es el valor nacional"
            assert frase in campos["departamento"], carpeta
            assert any(frase in o["texto"] for o in pkg["x-observaciones"]), carpeta


def test_paquetes_departamentales_incompletos_documentados() -> None:
    """Un paquete departamental sin algún departamento lo dice y no afirma un total nacional."""
    for carpeta in _todos_los_paquetes():
        df = leer_archivo_interno(carpeta / "dataset.parquet")
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        municipal = "municipios_por_cuadro" in pkg["x-fuente"]
        por_departamento = municipal or ("municipio" not in df and {"categoria", "mes"} & set(df.columns))
        if not por_departamento or "es_total" in df or set(df.departamento) == {"00"} or df.departamento.nunique() == 9:
            continue
        texto = (carpeta / "readme.md").read_text(encoding="utf-8")
        assert any("La suma de este paquete no es el total nacional" in o["texto"] for o in pkg["x-observaciones"]), carpeta
        assert "### Total nacional" not in texto, carpeta


def test_quiebre_en_paquetes_por_habitantes() -> None:
    """Todo paquete con unidad por habitantes (fuera del apartado 01) tiene observación de quiebre de serie."""
    revisados = 0
    for carpeta in _todos_los_paquetes():
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        if pkg["x-fuente"]["apartado"] == "01" or "habitantes" not in pkg["resources"][0]["x-unidad"]:
            continue
        assert any("quiebre de serie" in o["texto"] for o in pkg["x-observaciones"]), carpeta
        revisados += 1
    assert revisados >= 20, revisados


def test_quiebre_censo_13_1_4_2() -> None:
    pkg = json.loads((APARTADOS / "delitos_contra_la_libertad_sexual" / "tasa_100k_por_delito" / "datapackage.json").read_text(encoding="utf-8"))
    obs = [o for o in pkg["x-observaciones"] if o["texto"] == NOTA_QUIEBRE_CENSO]
    assert obs and "13.1.4.2" in obs[0]["aplica_a"]["cuadros"]


def test_consulta_sexo_y_edad_da_la_hoja_nacional(monkeypatch) -> None:
    """La consulta con coalesce(categoria_padre, 'Indeterminado') da (Indeterminado, Indeterminado) en una fila."""
    revisados = 0
    for carpeta in _todos_los_paquetes():
        texto = (carpeta / "readme.md").read_text(encoding="utf-8")
        m = re.search(r"### [^\n]*por sexo y grupo de edad\n\n[^\n]*\n\n```sql\n(.*?)```", texto, flags=re.S)
        df = leer_archivo_interno(carpeta / "dataset.parquet")
        tiene_nulo = "categoria_padre" in df and (df.categoria_padre.isna() & (df.categoria == "Indeterminado")).any()
        assert bool(m) == bool(tiene_nulo and "sexo_y_edad" in carpeta.name), carpeta
        if not m:
            continue
        monkeypatch.chdir(carpeta)
        res = duckdb.sql(m.group(1)).df()
        assert not res.duplicated(["anio", "sexo", "edad"]).any(), carpeta
        assert res.denuncias.sum() == df.valor.sum(), carpeta
        assert res.sexo.notna().all(), carpeta
        revisados += 1
    assert revisados >= 8, revisados


def test_capitales_y_discrepancias() -> None:
    for carpeta in _todos_los_paquetes():
        pkg = json.loads((carpeta / "datapackage.json").read_text(encoding="utf-8"))
        df = leer_archivo_interno(carpeta / "dataset.parquet")
        campos = {f["name"]: f["description"] for f in pkg["resources"][0]["schema"]["fields"]}
        if "departamento" in campos and "00" not in set(df.departamento):
            assert "00 = nacional" not in campos["departamento"], carpeta
        texto = (carpeta / "readme.md").read_text(encoding="utf-8")
        if carpeta.name == "denuncias_por_capital":
            assert "### Suma de capitales por departamento" in texto and "### Total por departamento" not in texto, carpeta
        for o in pkg["x-observaciones"]:
            assert "frente a sin detalle" not in o["texto"], carpeta
            if "No coinciden" in o["texto"]:
                assert re.search(r"No coinciden \(año, (departamento|municipio|categoría):", o["texto"]), carpeta
