"""Unit tests for semantic normalization and star-schema dimension tables."""

from __future__ import annotations

import pandas as pd

from extraccion.semantics import build_dimension_tables, enrich_dataframe


def test_unicode_variants_and_footnote_normalization() -> None:
    df = pd.DataFrame(
        [
            {
                "valor": 10.0,
                "id": "1",
                "fecha": "2024-01-01",
                "cuadro": "4.1.1.2",
                "apartado": "04 Delitos contra la vida",
                "subapartado": "",
                "ambito": "BOLIVIA",
                "dimension": "Delito",
                "categoria": "Feminicidio(1)",
                "categoria_padre": "",
                "categoria_hoja": "Feminicidio(1)",
                "nivel": 0,
                "es_total": False,
                "anio": 2024,
                "preliminar": False,
                "columna_header": "2024",
                "unidad": "En número",
                "titulo": "BOLIVIA: DENUNCIAS DE DELITOS CONTRA LA VIDA, 2024",
                "fuente": "Policía Boliviana.",
                "elaboracion": "OBSCD.",
                "hoja": "4.1.1.2",
                "archivo": "4.1.1.2.xlsx",
                "excel_row": 6,
                "excel_col": 2,
            },
            {
                "valor": 5.0,
                "id": "2",
                "fecha": "2024-01-01",
                "cuadro": "7.1.1.2",
                "apartado": "07 Delitos contra la libertad",
                "subapartado": "",
                "ambito": "BOLIVIA",
                "dimension": "Delito",
                "categoria": "Privacio\u0301n de libertad",  # NFD decomposed
                "categoria_padre": "",
                "categoria_hoja": "Privacio\u0301n de libertad",
                "nivel": 0,
                "es_total": False,
                "anio": 2024,
                "preliminar": False,
                "columna_header": "2024",
                "unidad": "En número",
                "titulo": "BOLIVIA: DELITOS CONTRA LA LIBERTAD, 2024",
                "fuente": "Policía Boliviana.",
                "elaboracion": "OBSCD.",
                "hoja": "7.1.1.2",
                "archivo": "7.1.1.2.xlsx",
                "excel_row": 7,
                "excel_col": 2,
            },
            {
                "valor": 8.0,
                "id": "3",
                "fecha": "2024-01-01",
                "cuadro": "7.2.1.1",
                "apartado": "07 Delitos contra la libertad",
                "subapartado": "7.2 Estadísticas departamentales",
                "ambito": "LA PAZ",
                "dimension": "Delito",
                "categoria": "Privación de libertad",  # NFC composed
                "categoria_padre": "",
                "categoria_hoja": "Privación de libertad",
                "nivel": 0,
                "es_total": False,
                "anio": 2024,
                "preliminar": False,
                "columna_header": "2024",
                "unidad": "En número",
                "titulo": "LA PAZ: DELITOS CONTRA LA LIBERTAD, 2024",
                "fuente": "Policía Boliviana.",
                "elaboracion": "OBSCD.",
                "hoja": "7.2.1.1",
                "archivo": "7.2.1.1.xlsx",
                "excel_row": 7,
                "excel_col": 2,
            },
        ]
    )
    enriched = enrich_dataframe(df)
    assert enriched.loc[0, "categoria_hoja_normalizada"] == "Feminicidio"
    assert enriched.loc[0, "categoria_concepto_id"] == "DELITO:FEMINICIDIO"
    assert enriched.loc[1, "categoria_concepto_id"] == enriched.loc[2, "categoria_concepto_id"]
    assert enriched.loc[1, "categoria_hoja_normalizada"] == "Privación de libertad"


def test_synonyms_capitals_homonyms_and_countries() -> None:
    base = {
        "valor": 1.0,
        "id": "x",
        "fecha": "2024-01-01",
        "cuadro": "1",
        "apartado": "ap",
        "subapartado": "",
        "nivel": 0,
        "es_total": False,
        "anio": 2024,
        "preliminar": False,
        "columna_header": "2024",
        "unidad": "En número",
        "fuente": "Policía Boliviana.",
        "elaboracion": "OBSCD.",
        "hoja": "1",
        "archivo": "1.xlsx",
        "excel_row": 6,
        "excel_col": 2,
    }
    rows = [
        # Temperancia synonyms
        {
            **base,
            "id": "t1",
            "ambito": "BOLIVIA",
            "dimension": "Temperancia",
            "categoria": "Sobriedad",
            "categoria_padre": "",
            "categoria_hoja": "Sobriedad",
            "titulo": "BOLIVIA: VIOLENCIA, SEGÚN TEMPERANCIA DE LA VÍCTIMA",
        },
        {
            **base,
            "id": "t2",
            "ambito": "LA PAZ",
            "dimension": "Temperancia",
            "categoria": "Sobrio",
            "categoria_padre": "",
            "categoria_hoja": "Sobrio",
            "titulo": "LA PAZ: VIOLENCIA, SEGÚN TEMPERANCIA DEL SINDICADO",
        },
        # Age group synonyms
        {
            **base,
            "id": "a1",
            "ambito": "BOLIVIA",
            "dimension": "Sexo y grupo de edad",
            "categoria": "Mujeres > 0 - 17",
            "categoria_padre": "Mujeres",
            "categoria_hoja": "0 - 17",
            "nivel": 1,
            "titulo": "BOLIVIA: VÍCTIMA",
        },
        {
            **base,
            "id": "a2",
            "ambito": "BOLIVIA",
            "dimension": "Sexo y grupo de edad",
            "categoria": "Mujeres > Menos de 18",
            "categoria_padre": "Mujeres",
            "categoria_hoja": "Menos de 18",
            "nivel": 1,
            "titulo": "BOLIVIA: SINDICADO",
        },
        # Capitales vs departamental municipal alignment
        {
            **base,
            "id": "m1",
            "cuadro": "2.1.3",
            "ambito": "BOLIVIA",
            "dimension": "Municipios capitales de departamento y El Alto",
            "categoria": "Santa Cruz de la Sierra",
            "categoria_padre": "",
            "categoria_hoja": "Santa Cruz de la Sierra",
            "titulo": "BOLIVIA: CAPITALES",
        },
        {
            **base,
            "id": "m2",
            "cuadro": "9.2.7.1.1",
            "ambito": "SANTA CRUZ",
            "dimension": "Municipio",
            "categoria": "Santa Cruz de la Sierra",
            "categoria_padre": "",
            "categoria_hoja": "Santa Cruz de la Sierra",
            "titulo": "SANTA CRUZ: MUNICIPIOS",
        },
        # Homonym municipality disambiguation (Entre Ríos in BO-C vs BO-T)
        {
            **base,
            "id": "h1",
            "ambito": "COCHABAMBA",
            "dimension": "Municipio",
            "categoria": "Entre Ríos",
            "categoria_padre": "",
            "categoria_hoja": "Entre Ríos",
            "titulo": "COCHABAMBA: MUNICIPIOS",
        },
        {
            **base,
            "id": "h2",
            "ambito": "TARIJA",
            "dimension": "Municipio",
            "categoria": "Entre Ríos",
            "categoria_padre": "",
            "categoria_hoja": "Entre Ríos",
            "titulo": "TARIJA: MUNICIPIOS",
        },
        # Country with footnote asterisk
        {
            **base,
            "id": "c1",
            "cuadro": "1.1.1",
            "ambito": "AMÉRICA LATINA Y EL CARIBE",
            "dimension": "País",
            "categoria": "Bolivia*",
            "categoria_padre": "",
            "categoria_hoja": "Bolivia*",
            "titulo": "ALC: HOMICIDIO, 2024",
            "fuente": "UNODC.",
        },
    ]

    enriched = enrich_dataframe(pd.DataFrame(rows))

    # Temperancia + sujeto_estadistico
    assert enriched.loc[0, "categoria_concepto_id"] == "TEMP:SOBRIO"
    assert enriched.loc[1, "categoria_concepto_id"] == "TEMP:SOBRIO"
    assert enriched.loc[0, "sujeto_estadistico"] == "victima"
    assert enriched.loc[1, "sujeto_estadistico"] == "sindicado"

    # Age group unification
    assert enriched.loc[2, "categoria_concepto_id"] == "SEXO:F|EDAD:00_17"
    assert enriched.loc[3, "categoria_concepto_id"] == "SEXO:F|EDAD:00_17"

    # Capitales <-> departamental alignment
    assert enriched.loc[4, "dimension_id"] == "municipio"
    assert enriched.loc[5, "dimension_id"] == "municipio"
    assert enriched.loc[4, "categoria_concepto_id"] == "BO-S:SANTA_CRUZ_DE_LA_SIERRA"
    assert enriched.loc[5, "categoria_concepto_id"] == "BO-S:SANTA_CRUZ_DE_LA_SIERRA"

    # Homonym separation
    assert enriched.loc[6, "categoria_concepto_id"] == "BO-C:ENTRE_RIOS"
    assert enriched.loc[7, "categoria_concepto_id"] == "BO-T:ENTRE_RIOS"

    # Country ISO 3166-1
    assert enriched.loc[8, "categoria_hoja_normalizada"] == "Bolivia"
    assert enriched.loc[8, "categoria_codigo_estandar"] == "BOL"

    # Star-schema dimension tables have unique primary keys
    dims = build_dimension_tables(enriched)
    assert dims["dim_territorios"]["territorio_id"].is_unique
    assert dims["dim_demografia"]["demografia_concepto_id"].is_unique
    assert dims["dim_unidades"]["unidad_id"].is_unique
