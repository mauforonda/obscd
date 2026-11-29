"""Semantic normalization, external standard alignment, and star-schema dimensions for OBSCD."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

import pandas as pd
from unpivotr import to_slug

CONCEPT_BASE_URI = "https://datosbolivia.org/concept/obscd"

_FOOTNOTE_SUFFIX_RE = re.compile(r"(?:\(\d+\)|\(\*\)|\*)+$")

AMBITO_CATALOG: dict[str, tuple[str, str, str, str]] = {
    "BOLIVIA": ("BOLIVIA", "BO", "00", "http://www.wikidata.org/entity/Q750"),
    "CHUQUISACA": ("CHUQUISACA", "BO-H", "01", "http://www.wikidata.org/entity/Q235110"),
    "LA_PAZ": ("LA_PAZ", "BO-L", "02", "http://www.wikidata.org/entity/Q272784"),
    "COCHABAMBA": ("COCHABAMBA", "BO-C", "03", "http://www.wikidata.org/entity/Q233917"),
    "ORURO": ("ORURO", "BO-O", "04", "http://www.wikidata.org/entity/Q1061368"),
    "POTOSI": ("POTOSI", "BO-P", "05", "http://www.wikidata.org/entity/Q238079"),
    "TARIJA": ("TARIJA", "BO-T", "06", "http://www.wikidata.org/entity/Q233933"),
    "SANTA_CRUZ": ("SANTA_CRUZ", "BO-S", "07", "http://www.wikidata.org/entity/Q235106"),
    "BENI": ("BENI", "BO-B", "08", "http://www.wikidata.org/entity/Q233169"),
    "PANDO": ("PANDO", "BO-N", "09", "http://www.wikidata.org/entity/Q235362"),
    "AMERICA_LATINA_Y_EL_CARIBE": (
        "AMERICA_LATINA_Y_EL_CARIBE",
        "ALC",
        "",
        "http://www.wikidata.org/entity/Q12585",
    ),
}

DIMENSION_MAP: dict[str, str] = {
    "SEXO_Y_GRUPO_DE_EDAD": "sexo_y_grupo_edad",
    "MUNICIPIO": "municipio",
    "MUNICIPIOS_CAPITALES_DE_DEPARTAMENTO_Y_EL_ALTO": "municipio",
    "DELITO": "delito",
    "MESES": "mes",
    "DIA_DE_LA_SEMANA_Y_HORA_QUE_OCURRIO_EL_HECHO": "dia_y_hora",
    "TEMPERANCIA": "temperancia",
    "DEPARTAMENTO": "departamento",
    "GRUPO_DE_DELITOS": "grupo_delitos",
    "TIPO_DE_VIOLENCIA": "tipo_violencia",
    "RELACION_CON_EL_AGRESOR": "relacion_agresor",
    "SEXO": "sexo",
    "PAIS": "pais",
}

UNIDAD_CATALOG: dict[str, tuple[str, str, str]] = {
    "EN_NUMERO": (
        "numero",
        "http://qudt.org/vocab/unit/NUM",
        "Conteo absoluto de eventos o unidades.",
    ),
    "POR_100_MIL_HABITANTES": (
        "tasa_100k_hab",
        f"{CONCEPT_BASE_URI}/unit/tasa_100k_hab",
        "Tasa por cada 100.000 habitantes.",
    ),
    "POR_100_KM2": (
        "tasa_100_km2",
        f"{CONCEPT_BASE_URI}/unit/tasa_100_km2",
        "Densidad territorial por cada 100 kilómetros cuadrados.",
    ),
    "POR_365_DIAS": (
        "promedio_diario_anual",
        f"{CONCEPT_BASE_URI}/unit/promedio_diario_anual",
        "Promedio diario anualizado (total anual dividido entre 365 días).",
    ),
    "POR_1000_KM2": (
        "tasa_1000_km2",
        f"{CONCEPT_BASE_URI}/unit/tasa_1000_km2",
        "Densidad territorial por cada 1.000 kilómetros cuadrados.",
    ),
    "POR_1000_HABITANTES": (
        "tasa_1000_hab",
        f"{CONCEPT_BASE_URI}/unit/tasa_1000_hab",
        "Tasa por cada 1.000 habitantes.",
    ),
    "EN_KM2": (
        "km2",
        "http://qudt.org/vocab/unit/KiloM2",
        "Superficie en kilómetros cuadrados por infraestructura policial.",
    ),
    "EN_PORCENTAJE": (
        "porcentaje",
        "http://qudt.org/vocab/unit/PERCENT",
        "Proporción expresada en porcentaje (%).",
    ),
}

CAPITAL_MUNICIPIO_DEPTO: dict[str, tuple[str, str, str]] = {
    "SUCRE": ("BO-H", "Sucre", "http://www.wikidata.org/entity/Q2907"),
    "LA_PAZ": ("BO-L", "La Paz", "http://www.wikidata.org/entity/Q1491"),
    "EL_ALTO": ("BO-L", "El Alto", "http://www.wikidata.org/entity/Q182491"),
    "COCHABAMBA": ("BO-C", "Cochabamba", "http://www.wikidata.org/entity/Q183124"),
    "ORURO": ("BO-O", "Oruro", "http://www.wikidata.org/entity/Q214552"),
    "POTOSI": ("BO-P", "Potosí", "http://www.wikidata.org/entity/Q35045"),
    "TARIJA": ("BO-T", "Tarija", "http://www.wikidata.org/entity/Q38511"),
    "SANTA_CRUZ_DE_LA_SIERRA": (
        "BO-S",
        "Santa Cruz de la Sierra",
        "http://www.wikidata.org/entity/Q170688",
    ),
    "TRINIDAD": ("BO-B", "Trinidad", "http://www.wikidata.org/entity/Q33524"),
    "COBIJA": ("BO-N", "Cobija", "http://www.wikidata.org/entity/Q271190"),
}

MUNICIPIO_LABEL_FIXES: dict[str, str] = {
    "PUERTO_SUAREZ": "Puerto Suárez",
    "SALINAS_DE_GARCIA_MENDOZA": "Salinas de García Mendoza",
    "PUERTO_GONZALES_MORENO": "Puerto Gonzalo Moreno",
}

COUNTRY_CATALOG: dict[str, tuple[str, str, str]] = {
    "ANTIGUA_Y_BARBUDA": ("ATG", "Antigua y Barbuda", "http://www.wikidata.org/entity/Q781"),
    "ARGENTINA": ("ARG", "Argentina", "http://www.wikidata.org/entity/Q414"),
    "BAHAMAS": ("BHS", "Bahamas", "http://www.wikidata.org/entity/Q778"),
    "BARBADOS": ("BRB", "Barbados", "http://www.wikidata.org/entity/Q244"),
    "BOLIVIA": ("BOL", "Bolivia", "http://www.wikidata.org/entity/Q750"),
    "BRASIL": ("BRA", "Brasil", "http://www.wikidata.org/entity/Q155"),
    "CHILE": ("CHL", "Chile", "http://www.wikidata.org/entity/Q298"),
    "COLOMBIA": ("COL", "Colombia", "http://www.wikidata.org/entity/Q739"),
    "COSTA_RICA": ("CRI", "Costa Rica", "http://www.wikidata.org/entity/Q800"),
    "DOMINICA": ("DMA", "Dominica", "http://www.wikidata.org/entity/Q784"),
    "ECUADOR": ("ECU", "Ecuador", "http://www.wikidata.org/entity/Q736"),
    "EL_SALVADOR": ("SLV", "El Salvador", "http://www.wikidata.org/entity/Q792"),
    "GUATEMALA": ("GTM", "Guatemala", "http://www.wikidata.org/entity/Q774"),
    "GUYANA": ("GUY", "Guyana", "http://www.wikidata.org/entity/Q734"),
    "HAITI": ("HTI", "Haití", "http://www.wikidata.org/entity/Q790"),
    "HONDURAS": ("HND", "Honduras", "http://www.wikidata.org/entity/Q783"),
    "ISLAS_TURCAS_Y_CAICOS": (
        "TCA",
        "Islas Turcas y Caicos",
        "http://www.wikidata.org/entity/Q18221",
    ),
    "JAMAICA": ("JAM", "Jamaica", "http://www.wikidata.org/entity/Q766"),
    "MEXICO": ("MEX", "México", "http://www.wikidata.org/entity/Q96"),
    "PANAMA": ("PAN", "Panamá", "http://www.wikidata.org/entity/Q804"),
    "PARAGUAY": ("PRY", "Paraguay", "http://www.wikidata.org/entity/Q733"),
    "PERU": ("PER", "Perú", "http://www.wikidata.org/entity/Q419"),
    "PUERTO_RICO": ("PRI", "Puerto Rico", "http://www.wikidata.org/entity/Q1183"),
    "REPUBLICA_DOMINICANA": ("DOM", "República Dominicana", "http://www.wikidata.org/entity/Q786"),
    "SAN_CRISTOBAL_Y_NIEVES": (
        "KNA",
        "San Cristóbal y Nieves",
        "http://www.wikidata.org/entity/Q763",
    ),
    "SAN_VICENTE_Y_LAS_GRANADINAS": (
        "VCT",
        "San Vicente y Las Granadinas",
        "http://www.wikidata.org/entity/Q757",
    ),
    "SANTA_LUCIA": ("LCA", "Santa Lucía", "http://www.wikidata.org/entity/Q760"),
    "SURINAM": ("SUR", "Surinam", "http://www.wikidata.org/entity/Q730"),
    "TRINIDAD_Y_TOBAGO": ("TTO", "Trinidad y Tobago", "http://www.wikidata.org/entity/Q754"),
    "URUGUAY": ("URY", "Uruguay", "http://www.wikidata.org/entity/Q77"),
}

MONTH_MAP: dict[str, tuple[str, str, str]] = {
    "ENERO": ("MES:01", "01", "Enero"),
    "FEBRERO": ("MES:02", "02", "Febrero"),
    "MARZO": ("MES:03", "03", "Marzo"),
    "ABRIL": ("MES:04", "04", "Abril"),
    "MAYO": ("MES:05", "05", "Mayo"),
    "JUNIO": ("MES:06", "06", "Junio"),
    "JULIO": ("MES:07", "07", "Julio"),
    "AGOSTO": ("MES:08", "08", "Agosto"),
    "SEPTIEMBRE": ("MES:09", "09", "Septiembre"),
    "OCTUBRE": ("MES:10", "10", "Octubre"),
    "NOVIEMBRE": ("MES:11", "11", "Noviembre"),
    "DICIEMBRE": ("MES:12", "12", "Diciembre"),
}

WEEKDAY_MAP: dict[str, tuple[str, str, str]] = {
    "LUNES": ("DIA:1_LUN", "1", "Lunes"),
    "MARTES": ("DIA:2_MAR", "2", "Martes"),
    "MIERCOLES": ("DIA:3_MIE", "3", "Miércoles"),
    "JUEVES": ("DIA:4_JUE", "4", "Jueves"),
    "VIERNES": ("DIA:5_VIE", "5", "Viernes"),
    "SABADO": ("DIA:6_SAB", "6", "Sábado"),
    "DOMINGO": ("DIA:7_DOM", "7", "Domingo"),
    "INDETERMINADO": ("DIA:INDETERMINADO", "9", "Indeterminado"),
}

TIME_SLOT_MAP: dict[str, tuple[str, str]] = {
    "00000559": ("FRANJA:00_05", "00:00 - 05:59"),
    "06001159": ("FRANJA:06_11", "06:00 - 11:59"),
    "12001759": ("FRANJA:12_17", "12:00 - 17:59"),
    "18002359": ("FRANJA:18_23", "18:00 - 23:59"),
    "INDETERMINADO": ("FRANJA:INDETERMINADO", "Indeterminado"),
}

SEX_MAP: dict[str, tuple[str, str, str, str]] = {
    "HOMBRES": ("SEXO:M", "M", "Hombres", "http://www.wikidata.org/entity/Q6581097"),
    "MUJERES": ("SEXO:F", "F", "Mujeres", "http://www.wikidata.org/entity/Q6581072"),
    "INDETERMINADO": ("SEXO:U", "U", "Indeterminado", f"{CONCEPT_BASE_URI}/sexo/indeterminado"),
}

AGE_MAP: dict[str, tuple[str, str]] = {
    "0_17": ("EDAD:00_17", "0 - 17"),
    "MENOS_DE_18": ("EDAD:00_17", "0 - 17"),
    "18_29": ("EDAD:18_29", "18 - 29"),
    "30_39": ("EDAD:30_39", "30 - 39"),
    "40_49": ("EDAD:40_49", "40 - 49"),
    "50_59": ("EDAD:50_59", "50 - 59"),
    "60_69": ("EDAD:60_69", "60 - 69"),
    "70_O_MAS": ("EDAD:70_MAS", "70 o más"),
    "INDETERMINADO": ("EDAD:INDETERMINADO", "Indeterminado"),
}

TEMPERANCIA_MAP: dict[str, tuple[str, str, str]] = {
    "SOBRIEDAD": ("TEMP:SOBRIO", "Sobrio", f"{CONCEPT_BASE_URI}/temperancia/sobrio"),
    "SOBRIO": ("TEMP:SOBRIO", "Sobrio", f"{CONCEPT_BASE_URI}/temperancia/sobrio"),
    "HALITO_ALCOHOLICO": (
        "TEMP:HALITO_ALCOHOLICO",
        "Hálito alcohólico",
        f"{CONCEPT_BASE_URI}/temperancia/halito_alcoholico",
    ),
    "ESTADO_DE_EBRIEDAD": (
        "TEMP:ESTADO_EBRIEDAD",
        "Estado de ebriedad",
        f"{CONCEPT_BASE_URI}/temperancia/estado_ebriedad",
    ),
    "BAJO_EFECTO_DE_DROGAS": (
        "TEMP:BAJO_EFECTO_DROGAS",
        "Bajo efecto de drogas",
        f"{CONCEPT_BASE_URI}/temperancia/bajo_efecto_drogas",
    ),
    "SUSTANCIAS_QUIMICAS_DESCONOCIDAS": (
        "TEMP:SUSTANCIAS_QUIMICAS_DESCONOCIDAS",
        "Sustancias químicas desconocidas",
        f"{CONCEPT_BASE_URI}/temperancia/sustancias_quimicas_desconocidas",
    ),
    "INDETERMINADO": (
        "TEMP:INDETERMINADO",
        "Indeterminado",
        f"{CONCEPT_BASE_URI}/temperancia/indeterminado",
    ),
}

VIOLENCE_TYPE_MAP: dict[str, tuple[str, str]] = {
    "VIOLENCIA_FISICA": ("VIOL:FISICA", "Violencia Física"),
    "VIOLENCIA_PSICOLOGICA": ("VIOL:PSICOLOGICA", "Violencia Psicológica"),
    "OTROS": ("VIOL:OTROS", "Otros"),
}

CRIME_CANONICAL_LABELS: dict[str, tuple[str, str]] = {
    "FEMINICIDIO": ("Feminicidio", "http://www.wikidata.org/entity/Q1342425"),
    "HOMICIDIO": ("Homicidio", "http://www.wikidata.org/entity/Q149086"),
    "ASESINATO": ("Asesinato", "http://www.wikidata.org/entity/Q132821"),
    "INFANTICIDIO": ("Infanticidio", "http://www.wikidata.org/entity/Q916412"),
    "PARRICIDIO": ("Parricidio", "http://www.wikidata.org/entity/Q2054116"),
    "VIOLACION": ("Violación", "http://www.wikidata.org/entity/Q47092"),
    "VIOLACION_DE_INFANTE_NINA_NINO_O_ADOLESCENTE": (
        "Violación de infante, niña, niño o adolescente",
        f"{CONCEPT_BASE_URI}/delito/violacion_nna",
    ),
    "ABUSO_SEXUAL": ("Abuso sexual", "http://www.wikidata.org/entity/Q43414"),
    "ACOSO_SEXUAL": ("Acoso sexual", "http://www.wikidata.org/entity/Q75274"),
    "ESTUPRO": ("Estupro", "http://www.wikidata.org/entity/Q1138661"),
    "ROBO": ("Robo", "http://www.wikidata.org/entity/Q53706"),
    "ROBO_AGRAVADO": ("Robo agravado", f"{CONCEPT_BASE_URI}/delito/robo_agravado"),
    "HURTO": ("Hurto", "http://www.wikidata.org/entity/Q2727213"),
    "ABIGEATO": ("Abigeato", "http://www.wikidata.org/entity/Q1054851"),
    "SECUESTRO": ("Secuestro", "http://www.wikidata.org/entity/Q318296"),
    "TRATA_DE_PERSONAS": ("Trata de personas", "http://www.wikidata.org/entity/Q181784"),
    "TRAFICO_DE_PERSONAS": ("Tráfico de personas", "http://www.wikidata.org/entity/Q847950"),
    "VIOLENCIA_FAMILIAR": ("Violencia familiar", "http://www.wikidata.org/entity/Q156537"),
    "LESIONES_GRAVES_Y_LEVES": (
        "Lesiones graves y leves",
        f"{CONCEPT_BASE_URI}/delito/lesiones_graves_y_leves",
    ),
    "LESIONES_GRAVISIMAS": (
        "Lesiones gravísimas",
        f"{CONCEPT_BASE_URI}/delito/lesiones_gravisimas",
    ),
    "PRIVACION_DE_LIBERTAD": (
        "Privación de libertad",
        f"{CONCEPT_BASE_URI}/delito/privacion_de_libertad",
    ),
    "VIOLENCIA_SEXUAL_COMERCIAL": (
        "Violencia sexual comercial",
        f"{CONCEPT_BASE_URI}/delito/violencia_sexual_comercial",
    ),
    "TENENCIA_Y_PORTE_O_PORTACION_ILICITA": (
        "Tenencia y porte o portación ilícita",
        f"{CONCEPT_BASE_URI}/delito/tenencia_porte_ilicito",
    ),
    "TENENCIA_PORTE_O_PORTACION_Y_USO_DE_ARMAS_NO_CONVENCIONALES": (
        "Tenencia, porte o portación y uso de armas no convencionales",
        f"{CONCEPT_BASE_URI}/delito/armas_no_convencionales",
    ),
    "DELITO_DE_AVASALLAMIENTO": (
        "Delito de avasallamiento",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delito_de_avasallamiento",
    ),
    "DELITOS_CONTRA_LA_PROPIEDAD": (
        "Delitos contra la propiedad",
        "http://www.wikidata.org/entity/Q1414135",
    ),
    "DELITOS_CONTRA_LA_VIDA": (
        "Delitos contra la vida",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_vida",
    ),
    "DELITOS_CONTRA_LAS_PERSONAS": (
        "Delitos contra las personas",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_las_personas",
    ),
    "DELITOS_CONTRA_LA_LIBERTAD_SEXUAL": (
        "Delitos contra la libertad sexual",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_libertad_sexual",
    ),
    "DELITOS_CONTRA_LA_LIBERTAD": (
        "Delitos contra la libertad",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_libertad",
    ),
    "DELITOS_DE_ARMAS_DE_FUEGO": (
        "Delitos de armas de fuego",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_de_armas_de_fuego",
    ),
    "TRATA_DE_PERSONAS_DELITOS_CONEXOS_Y_TRAFICO_DE_PERSONAS": (
        "Trata de personas, delitos conexos y tráfico de personas",
        f"{CONCEPT_BASE_URI}/grupo_delitos/trata_y_trafico",
    ),
    "DELITOS_CONTRA_LA_FUNCION_PUBLICA": (
        "Delitos contra la función pública",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_funcion_publica",
    ),
    "DELITOS_CONTRA_LA_FUNCION_JUDICIAL": (
        "Delitos contra la función judicial",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_funcion_judicial",
    ),
    "DELITOS_CONTRA_LA_SEGURIDAD_DEL_ESTADO": (
        "Delitos contra la seguridad del Estado",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_seguridad_del_estado",
    ),
    "DELITOS_CONTRA_LA_FE_PUBLICA": (
        "Delitos contra la fe pública",
        f"{CONCEPT_BASE_URI}/grupo_delitos/delitos_contra_la_fe_publica",
    ),
    "OTROS_DELITOS_CONTRA_LA_LIBERTAD": (
        "Otros delitos contra la libertad",
        f"{CONCEPT_BASE_URI}/grupo_delitos/otros_delitos_contra_la_libertad",
    ),
}


def strip_label(raw: Any) -> str:
    """Normalize Unicode to NFC, collapse whitespace, and remove trailing footnote markers."""
    s = unicodedata.normalize("NFC", str(raw or "")).strip()
    s = re.sub(r"\s+", " ", s)
    s = _FOOTNOTE_SUFFIX_RE.sub("", s).strip()
    return s


def normalize_ambito(ambito: str) -> tuple[str, str, str, str]:
    """Return (ambito_id, ambito_iso, ambito_ine_depto, ambito_uri)."""
    slug = to_slug(strip_label(ambito))
    if slug in AMBITO_CATALOG:
        return AMBITO_CATALOG[slug]
    return (slug or "DESCONOCIDO", "", "", f"{CONCEPT_BASE_URI}/ambito/{slug.lower()}")


def normalize_dimension(dimension: str) -> str:
    """Map raw column A header to a canonical analytical dimension_id."""
    slug = to_slug(strip_label(dimension))
    return DIMENSION_MAP.get(slug, slug.lower())


def normalize_unidad(unidad: str) -> tuple[str, str, str]:
    """Return (unidad_id, unidad_uri, unidad_descripcion)."""
    slug = to_slug(strip_label(unidad))
    if slug in UNIDAD_CATALOG:
        return UNIDAD_CATALOG[slug]
    return (slug.lower(), f"{CONCEPT_BASE_URI}/unit/{slug.lower()}", strip_label(unidad))


def derive_sujeto_estadistico(titulo: str) -> str:
    """Classify statistical observation subject from table title."""
    low = unicodedata.normalize("NFC", str(titulo or "")).lower()
    if "víctima" in low or "victima" in low:
        return "victima"
    if "sindicado" in low:
        return "sindicado"
    if "servidores públicos policiales" in low or "servidores publicos policiales" in low:
        return "servidor_policial"
    if "infraestructura policial" in low:
        return "infraestructura_policial"
    return "hecho_denunciado"


def _clean_crime_label(raw_clean: str, slug: str, prefix: str) -> tuple[str, str, str]:
    if slug in CRIME_CANONICAL_LABELS:
        label, uri = CRIME_CANONICAL_LABELS[slug]
    else:
        label = raw_clean
        uri = f"{CONCEPT_BASE_URI}/{prefix.lower()}/{slug.lower()}"
    return label, f"{prefix}:{slug}", uri


def normalize_category(
    dimension_id: str,
    ambito_iso: str,
    categoria_padre: str,
    categoria_hoja: str,
    es_total: bool,
) -> dict[str, str]:
    """Harmonize raw row category values into canonical joinable OKF concept identifiers."""
    leaf_clean = strip_label(categoria_hoja)
    parent_clean = strip_label(categoria_padre)
    leaf_slug = to_slug(leaf_clean)
    parent_slug = to_slug(parent_clean)

    if es_total or leaf_slug in {"TOTAL", "NACIONAL", "TOTAL_GENERAL"}:
        total_label = "NACIONAL" if leaf_slug == "NACIONAL" else "TOTAL"
        std_code = "BO" if leaf_slug == "NACIONAL" else ""
        uri = (
            "http://www.wikidata.org/entity/Q750"
            if leaf_slug == "NACIONAL"
            else f"{CONCEPT_BASE_URI}/agg/total"
        )
        return {
            "categoria_normalizada": total_label,
            "categoria_hoja_normalizada": total_label,
            "categoria_concepto_id": "AGG:NACIONAL" if leaf_slug == "NACIONAL" else "AGG:TOTAL",
            "categoria_codigo_estandar": std_code,
            "categoria_concepto_uri": uri,
        }

    if dimension_id == "pais":
        if leaf_slug in COUNTRY_CATALOG:
            iso3, label, uri = COUNTRY_CATALOG[leaf_slug]
            return {
                "categoria_normalizada": label,
                "categoria_hoja_normalizada": label,
                "categoria_concepto_id": f"PAIS:{iso3}",
                "categoria_codigo_estandar": iso3,
                "categoria_concepto_uri": uri,
            }

    if dimension_id == "departamento":
        if leaf_slug in AMBITO_CATALOG:
            _, iso_code, ine_code, uri = AMBITO_CATALOG[leaf_slug]
            return {
                "categoria_normalizada": leaf_clean,
                "categoria_hoja_normalizada": leaf_clean,
                "categoria_concepto_id": iso_code,
                "categoria_codigo_estandar": iso_code or ine_code,
                "categoria_concepto_uri": uri,
            }

    if dimension_id == "municipio":
        if leaf_slug in CAPITAL_MUNICIPIO_DEPTO:
            depto_iso, canon_name, uri = CAPITAL_MUNICIPIO_DEPTO[leaf_slug]
            return {
                "categoria_normalizada": canon_name,
                "categoria_hoja_normalizada": canon_name,
                "categoria_concepto_id": f"{depto_iso}:{leaf_slug}",
                "categoria_codigo_estandar": depto_iso,
                "categoria_concepto_uri": uri,
            }
        canon_name = MUNICIPIO_LABEL_FIXES.get(leaf_slug, leaf_clean)
        depto_prefix = ambito_iso or "BO"
        muni_uri = f"{CONCEPT_BASE_URI}/municipio/{depto_prefix.lower()}/{leaf_slug.lower()}"
        return {
            "categoria_normalizada": canon_name,
            "categoria_hoja_normalizada": canon_name,
            "categoria_concepto_id": f"{depto_prefix}:{leaf_slug}",
            "categoria_codigo_estandar": depto_prefix,
            "categoria_concepto_uri": muni_uri,
        }

    if dimension_id == "mes":
        if leaf_slug in MONTH_MAP:
            cid, code, label = MONTH_MAP[leaf_slug]
            return {
                "categoria_normalizada": label,
                "categoria_hoja_normalizada": label,
                "categoria_concepto_id": cid,
                "categoria_codigo_estandar": code,
                "categoria_concepto_uri": f"{CONCEPT_BASE_URI}/mes/{code}",
            }

    if dimension_id == "dia_y_hora":
        if parent_slug and parent_slug in WEEKDAY_MAP:
            d_cid, d_code, d_label = WEEKDAY_MAP[parent_slug]
            if leaf_slug == "INDETERMINADO":
                s_cid, s_label = TIME_SLOT_MAP["INDETERMINADO"]
            else:
                compact = re.sub(r"\D", "", leaf_clean)
                s_cid, s_label = TIME_SLOT_MAP.get(compact, (f"FRANJA:{leaf_slug}", leaf_clean))
            slot_slug = s_cid.split(":")[1].lower()
            return {
                "categoria_normalizada": f"{d_label} > {s_label}",
                "categoria_hoja_normalizada": s_label,
                "categoria_concepto_id": f"{d_cid}|{s_cid}",
                "categoria_codigo_estandar": d_code,
                "categoria_concepto_uri": f"{CONCEPT_BASE_URI}/dia_y_hora/{d_code}/{slot_slug}",
            }

    if dimension_id == "sexo":
        if leaf_slug in SEX_MAP:
            cid, code, label, uri = SEX_MAP[leaf_slug]
            return {
                "categoria_normalizada": label,
                "categoria_hoja_normalizada": label,
                "categoria_concepto_id": cid,
                "categoria_codigo_estandar": code,
                "categoria_concepto_uri": uri,
            }

    if dimension_id == "sexo_y_grupo_edad":
        if parent_slug and parent_slug in SEX_MAP:
            s_cid, s_code, s_label, _ = SEX_MAP[parent_slug]
            a_cid, a_label = AGE_MAP.get(leaf_slug, (f"EDAD:{leaf_slug}", leaf_clean))
            age_slug = a_cid.split(":")[1].lower()
            demo_uri = f"{CONCEPT_BASE_URI}/demografia/{s_code.lower()}/{age_slug}"
            return {
                "categoria_normalizada": f"{s_label} > {a_label}",
                "categoria_hoja_normalizada": a_label,
                "categoria_concepto_id": f"{s_cid}|{a_cid}",
                "categoria_codigo_estandar": s_code,
                "categoria_concepto_uri": demo_uri,
            }
        if leaf_slug in SEX_MAP:
            cid, code, label, uri = SEX_MAP[leaf_slug]
            return {
                "categoria_normalizada": label,
                "categoria_hoja_normalizada": label,
                "categoria_concepto_id": cid,
                "categoria_codigo_estandar": code,
                "categoria_concepto_uri": uri,
            }
        if leaf_slug in AGE_MAP:
            a_cid, a_label = AGE_MAP[leaf_slug]
            return {
                "categoria_normalizada": a_label,
                "categoria_hoja_normalizada": a_label,
                "categoria_concepto_id": a_cid,
                "categoria_codigo_estandar": "",
                "categoria_concepto_uri": f"{CONCEPT_BASE_URI}/edad/{a_cid.split(':')[1].lower()}",
            }

    if dimension_id == "temperancia":
        if leaf_slug in TEMPERANCIA_MAP:
            cid, label, uri = TEMPERANCIA_MAP[leaf_slug]
            return {
                "categoria_normalizada": label,
                "categoria_hoja_normalizada": label,
                "categoria_concepto_id": cid,
                "categoria_codigo_estandar": "",
                "categoria_concepto_uri": uri,
            }

    if dimension_id == "tipo_violencia":
        if leaf_slug in VIOLENCE_TYPE_MAP:
            cid, label = VIOLENCE_TYPE_MAP[leaf_slug]
            v_slug = cid.split(":")[1].lower()
            return {
                "categoria_normalizada": label,
                "categoria_hoja_normalizada": label,
                "categoria_concepto_id": cid,
                "categoria_codigo_estandar": "",
                "categoria_concepto_uri": f"{CONCEPT_BASE_URI}/tipo_violencia/{v_slug}",
            }

    if dimension_id == "relacion_agresor":
        return {
            "categoria_normalizada": leaf_clean,
            "categoria_hoja_normalizada": leaf_clean,
            "categoria_concepto_id": f"REL:{leaf_slug}",
            "categoria_codigo_estandar": "",
            "categoria_concepto_uri": f"{CONCEPT_BASE_URI}/relacion_agresor/{leaf_slug.lower()}",
        }

    if dimension_id in ("delito", "grupo_delitos"):
        prefix = "DELITO" if dimension_id == "delito" else "GRUPO_DELITO"
        label, cid, uri = _clean_crime_label(leaf_clean, leaf_slug, prefix)
        return {
            "categoria_normalizada": label,
            "categoria_hoja_normalizada": label,
            "categoria_concepto_id": cid,
            "categoria_codigo_estandar": "",
            "categoria_concepto_uri": uri,
        }

    return {
        "categoria_normalizada": f"{parent_clean} > {leaf_clean}" if parent_clean else leaf_clean,
        "categoria_hoja_normalizada": leaf_clean,
        "categoria_concepto_id": f"{dimension_id.upper()}:{leaf_slug}",
        "categoria_codigo_estandar": "",
        "categoria_concepto_uri": f"{CONCEPT_BASE_URI}/{dimension_id}/{leaf_slug.lower()}",
    }


def enrich_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Append canonical OKF semantic keys and normalized categorical columns to tidy DataFrame."""
    if df.empty:
        return df.copy()

    out = df.copy()

    apartado_ids: list[str] = []
    dimension_ids: list[str] = []
    sujetos: list[str] = []
    ambito_ids: list[str] = []
    ambito_isos: list[str] = []
    ambito_ines: list[str] = []
    ambito_uris: list[str] = []
    unidad_ids: list[str] = []
    unidad_uris: list[str] = []
    cat_norms: list[str] = []
    cat_hoja_norms: list[str] = []
    cat_cids: list[str] = []
    cat_std_codes: list[str] = []
    cat_uris: list[str] = []
    periodos: list[str] = []

    cache_ambito: dict[str, tuple[str, str, str, str]] = {}
    cache_dim: dict[str, str] = {}
    cache_unit: dict[str, tuple[str, str, str]] = {}
    cache_sujeto: dict[str, str] = {}
    cache_cat: dict[tuple[str, str, str, str, bool], dict[str, str]] = {}

    for row in out.itertuples(index=False):
        ap = str(getattr(row, "apartado", "") or "")
        dim = str(getattr(row, "dimension", "") or "")
        tit = str(getattr(row, "titulo", "") or "")
        amb = str(getattr(row, "ambito", "") or "")
        uni = str(getattr(row, "unidad", "") or "")
        padre = str(getattr(row, "categoria_padre", "") or "")
        hoja = str(getattr(row, "categoria_hoja", "") or "")
        es_tot = bool(getattr(row, "es_total", False))
        anio = int(getattr(row, "anio", 0))

        apartado_ids.append(to_slug(ap).lower())

        if dim not in cache_dim:
            cache_dim[dim] = normalize_dimension(dim)
        dim_id = cache_dim[dim]
        dimension_ids.append(dim_id)

        if tit not in cache_sujeto:
            cache_sujeto[tit] = derive_sujeto_estadistico(tit)
        sujetos.append(cache_sujeto[tit])

        if amb not in cache_ambito:
            cache_ambito[amb] = normalize_ambito(amb)
        a_id, a_iso, a_ine, a_uri = cache_ambito[amb]
        ambito_ids.append(a_id)
        ambito_isos.append(a_iso)
        ambito_ines.append(a_ine)
        ambito_uris.append(a_uri)

        if uni not in cache_unit:
            cache_unit[uni] = normalize_unidad(uni)
        u_id, u_uri, _ = cache_unit[uni]
        unidad_ids.append(u_id)
        unidad_uris.append(u_uri)

        ckey = (dim_id, a_iso, padre, hoja, es_tot)
        if ckey not in cache_cat:
            cache_cat[ckey] = normalize_category(dim_id, a_iso, padre, hoja, es_tot)
        cinfo = cache_cat[ckey]
        cat_norms.append(cinfo["categoria_normalizada"])
        cat_hoja_norms.append(cinfo["categoria_hoja_normalizada"])
        cat_cids.append(cinfo["categoria_concepto_id"])
        cat_std_codes.append(cinfo["categoria_codigo_estandar"])
        cat_uris.append(cinfo["categoria_concepto_uri"])

        periodos.append(f"{anio:04d}")

    out["apartado_id"] = apartado_ids
    out["dimension_id"] = dimension_ids
    out["sujeto_estadistico"] = sujetos
    out["ambito_id"] = ambito_ids
    out["ambito_iso"] = ambito_isos
    out["ambito_ine_depto"] = ambito_ines
    out["ambito_uri"] = ambito_uris
    out["unidad_id"] = unidad_ids
    out["unidad_uri"] = unidad_uris
    out["categoria_normalizada"] = cat_norms
    out["categoria_hoja_normalizada"] = cat_hoja_norms
    out["categoria_concepto_id"] = cat_cids
    out["categoria_codigo_estandar"] = cat_std_codes
    out["categoria_concepto_uri"] = cat_uris
    out["periodo"] = periodos
    return out


def build_dimension_tables(
    df: pd.DataFrame,
    catalog_entries: list[dict[str, Any]] | None = None,
    cuadro_notes: dict[str, str] | None = None,
) -> dict[str, pd.DataFrame]:
    """Derive normalized star-schema dimension lookup tables from enriched observations."""
    if df.empty:
        return {}

    notes_map = cuadro_notes or {}
    cat_by_file: dict[str, dict[str, Any]] = {}
    for entry in catalog_entries or []:
        fname = str(entry.get("filename") or "")
        if fname:
            cat_by_file[fname] = entry

    # 1. dim_cuadros
    cuadros_df = (
        df.groupby("cuadro", as_index=False)
        .agg(
            apartado=("apartado", "first"),
            apartado_id=("apartado_id", "first"),
            subapartado=("subapartado", "first"),
            ambito=("ambito", "first"),
            ambito_id=("ambito_id", "first"),
            ambito_iso=("ambito_iso", "first"),
            dimension=("dimension", "first"),
            dimension_id=("dimension_id", "first"),
            sujeto_estadistico=("sujeto_estadistico", "first"),
            unidad=("unidad", "first"),
            unidad_id=("unidad_id", "first"),
            titulo=("titulo", "first"),
            fuente=("fuente", "first"),
            elaboracion=("elaboracion", "first"),
            archivo=("archivo", "first"),
            hoja=("hoja", "first"),
            observaciones=("valor", "size"),
            anio_min=("anio", "min"),
            anio_max=("anio", "max"),
            tiene_preliminar=("preliminar", "any"),
        )
        .sort_values("cuadro")
        .reset_index(drop=True)
    )
    cuadros_df["notas"] = cuadros_df["cuadro"].map(lambda c: notes_map.get(str(c), ""))
    cuadros_df["url_fuente"] = cuadros_df["archivo"].map(
        lambda a: str(cat_by_file.get(str(a), {}).get("url", ""))
    )

    # 2. dim_territorios (ambitos, departamentos, municipios, paises)
    terr_mask = df["dimension_id"].isin(["departamento", "municipio", "pais"]) & (~df["es_total"])
    terr_rows: list[dict[str, Any]] = []
    seen_terr: set[str] = set()

    for _, r in (
        df[terr_mask][
            [
                "dimension_id",
                "categoria_concepto_id",
                "categoria_hoja_normalizada",
                "categoria_codigo_estandar",
                "categoria_concepto_uri",
                "ambito_iso",
            ]
        ]
        .drop_duplicates(subset=["categoria_concepto_id"])
        .iterrows()
    ):
        cid = str(r["categoria_concepto_id"])
        seen_terr.add(cid)
        terr_rows.append(
            {
                "territorio_id": cid,
                "nivel_territorial": str(r["dimension_id"]),
                "nombre_canonico": str(r["categoria_hoja_normalizada"]),
                "codigo_estandar": str(r["categoria_codigo_estandar"]),
                "departamento_iso": str(r["categoria_codigo_estandar"])
                if r["dimension_id"] == "municipio"
                else (cid if r["dimension_id"] == "departamento" else ""),
                "concepto_uri": str(r["categoria_concepto_uri"]),
            }
        )

    for amb_id, a_iso, a_ine, a_uri in sorted(set(AMBITO_CATALOG.values())):
        tid = a_iso or amb_id
        if tid not in seen_terr:
            seen_terr.add(tid)
            terr_rows.append(
                {
                    "territorio_id": tid,
                    "nivel_territorial": "pais" if tid == "BO" else "region_o_depto",
                    "nombre_canonico": amb_id.replace("_", " ").title(),
                    "codigo_estandar": a_iso or a_ine,
                    "departamento_iso": a_iso if a_iso.startswith("BO-") else "",
                    "concepto_uri": a_uri,
                }
            )
    dim_territorios = (
        pd.DataFrame(terr_rows)
        .sort_values(["nivel_territorial", "territorio_id"])
        .reset_index(drop=True)
    )

    # 3. dim_delitos
    del_mask = df["dimension_id"].isin(["delito", "grupo_delitos", "tipo_violencia"]) & (
        ~df["es_total"]
    )
    dim_delitos = (
        df[del_mask]
        .groupby("categoria_concepto_id", as_index=False)
        .agg(
            tipo_taxonomia=("dimension_id", "first"),
            nombre_canonico=("categoria_hoja_normalizada", "first"),
            concepto_uri=("categoria_concepto_uri", "first"),
            cuadros=("cuadro", "nunique"),
            observaciones=("valor", "size"),
            variantes_crudas=("categoria_hoja", lambda s: " | ".join(sorted(set(map(str, s))))),
        )
        .rename(columns={"categoria_concepto_id": "delito_concepto_id"})
        .sort_values("delito_concepto_id")
        .reset_index(drop=True)
    )

    # 4. dim_demografia (sexo, edad, temperancia, relacion_agresor)
    demo_mask = df["dimension_id"].isin(
        ["sexo", "sexo_y_grupo_edad", "temperancia", "relacion_agresor"]
    ) & (~df["es_total"])
    dim_demografia = (
        df[demo_mask]
        .groupby("categoria_concepto_id", as_index=False)
        .agg(
            dimension_id=("dimension_id", "first"),
            nombre_canonico=("categoria_normalizada", "first"),
            categoria_hoja=("categoria_hoja_normalizada", "first"),
            codigo_estandar=("categoria_codigo_estandar", "first"),
            concepto_uri=("categoria_concepto_uri", "first"),
            observaciones=("valor", "size"),
        )
        .rename(columns={"categoria_concepto_id": "demografia_concepto_id"})
        .sort_values("demografia_concepto_id")
        .reset_index(drop=True)
    )

    # 5. dim_tiempo (años + meses + días y franjas horarias)
    time_mask = df["dimension_id"].isin(["mes", "dia_y_hora"]) & (~df["es_total"])
    dim_tiempo = (
        df[time_mask]
        .groupby("categoria_concepto_id", as_index=False)
        .agg(
            tipo_tiempo=("dimension_id", "first"),
            nombre_canonico=("categoria_normalizada", "first"),
            codigo_estandar=("categoria_codigo_estandar", "first"),
            concepto_uri=("categoria_concepto_uri", "first"),
            observaciones=("valor", "size"),
        )
        .rename(columns={"categoria_concepto_id": "tiempo_concepto_id"})
        .sort_values("tiempo_concepto_id")
        .reset_index(drop=True)
    )

    # 6. dim_unidades
    dim_unidades = (
        df.groupby("unidad_id", as_index=False)
        .agg(
            unidad=("unidad", "first"),
            unidad_uri=("unidad_uri", "first"),
            cuadros=("cuadro", "nunique"),
            observaciones=("valor", "size"),
        )
        .sort_values("unidad_id")
        .reset_index(drop=True)
    )
    dim_unidades["descripcion"] = dim_unidades["unidad"].map(lambda u: normalize_unidad(str(u))[2])

    return {
        "dim_cuadros": cuadros_df,
        "dim_territorios": dim_territorios,
        "dim_delitos": dim_delitos,
        "dim_demografia": dim_demografia,
        "dim_tiempo": dim_tiempo,
        "dim_unidades": dim_unidades,
    }
