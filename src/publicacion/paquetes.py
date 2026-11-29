"""Escritura de paquetes publicados en datos/: dataset.parquet, datapackage.json y readme.md.

El readme.md se genera desde los metadatos del paquete. Este módulo también tiene la fecha de generación
fija, las rutas del repositorio y los helpers de consulta que usan los demás módulos de `publicacion`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARQUET = ROOT / "mantenimiento" / "intermedios" / "obscd_dossier.parquet"
DIM = ROOT / "mantenimiento" / "intermedios" / "dimensiones"
DATOS = ROOT / "datos"
LOG = DATOS / "log.md"

MESES = {
    "Enero": 1, "Febrero": 2, "Marzo": 3, "Abril": 4, "Mayo": 5, "Junio": 6,
    "Julio": 7, "Agosto": 8, "Septiembre": 9, "Octubre": 10, "Noviembre": 11, "Diciembre": 12,
}
FUENTE_URL = "https://obscd.mingobierno.gob.bo/node/350"
POLITICA = "allow_all"
# Enlaces desde cada readme.md de datos/<tema>/<paquete>/ a la documentación.
ENLACES_REFERENCIAS = (
    "Documentación: [conceptos](../../conceptos/index.md), "
    "[metodología](../../../docs/metodologia.md), "
    "[trazabilidad](../../../mantenimiento/trazabilidad.md) y "
    "[cruces entre paquetes](../../../docs/cruces/index.md)."
)
DEPARTAMENTOS = {
    "01": "Chuquisaca", "02": "La Paz", "03": "Cochabamba", "04": "Oruro", "05": "Potosí",
    "06": "Tarija", "07": "Santa Cruz", "08": "Beni", "09": "Pando",
}
# Nombres de departamento de la fuente a código INE; NACIONAL es 00.
DEPTO_CODIGO = {**{n: c for c, n in DEPARTAMENTOS.items()}, "NACIONAL": "00"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fecha_generacion() -> str:
    """Fecha de generación fija, para que dos construcciones den los mismos bytes.

    1. `SOURCE_DATE_EPOCH` (segundos Unix, convención de reproducible-builds.org), si existe.
    2. Si no, la fecha más reciente de las entradas `## AAAA-MM-DD` de `datos/log.md`,
       a las 00:00:00Z.

    Sin ninguna de las dos, la construcción se detiene: no se usa el reloj.
    """
    epoch = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
    if epoch:
        return datetime.fromtimestamp(int(epoch), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    texto = LOG.read_text(encoding="utf-8") if LOG.is_file() else ""
    fechas = re.findall(r"^## (\d{4}-\d{2}-\d{2})\s*$", texto, re.M)
    if not fechas:
        raise RuntimeError(
            f"sin fecha de generación: defina SOURCE_DATE_EPOCH o escriba una entrada "
            f"'## AAAA-MM-DD' en {LOG}"
        )
    return f"{max(fechas)}T00:00:00Z"


def consulta(sql: str) -> pd.DataFrame:
    """Consulta duckdb sobre la tabla de hechos; `{PARQUET}` se reemplaza por su ruta."""
    return duckdb.sql(sql.replace("{PARQUET}", str(PARQUET))).df()


def tipo_frictionless(tipo_pandas: str) -> str:
    if tipo_pandas.startswith("int"):
        return "integer"
    if tipo_pandas == "bool":
        return "boolean"
    if tipo_pandas.startswith("float"):
        return "number"
    return "string"


def escribir_paquete(carpeta: Path, df: pd.DataFrame, meta: dict) -> dict:
    """Escribe dataset.parquet, datapackage.json y readme.md en una carpeta de paquete.

    `meta["herramienta"]` es la ruta del módulo que construye el paquete (lineage del readme.md).
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    parquet = carpeta / "dataset.parquet"
    df.to_parquet(parquet, index=False)

    esquema = [
        {
            "name": c["name"],
            "type": tipo_frictionless(str(df[c["name"]].dtype)),
            "description": c["description"],
        }
        for c in meta["columnas"]
    ]
    paquete = {
        "name": meta["nombre"],
        "title": meta["titulo"],
        "description": meta["descripcion"],
        "version": "1.0.0",
        "x-fuente": {
            "apartado": meta["apartado_num"],
            "url": FUENTE_URL,
            "cuadros": meta["cuadros"],
            **({"municipios_por_cuadro": meta["municipios_por_cuadro"]} if meta.get("municipios_por_cuadro") else {}),
            **({"cuadros_derivados": meta["cuadros_derivados"]} if meta.get("cuadros_derivados") else {}),
        },
        "x-definiciones": meta.get("definiciones", []),
        "x-observaciones": meta.get("observaciones", []),
        "resources": [
            {
                "name": meta["nombre"],
                "path": "dataset.parquet",
                "format": "parquet",
                "mediatype": "application/vnd.apache.parquet",
                "bytes": parquet.stat().st_size,
                "hash": f"sha256:{sha256(parquet)}",
                "x-policy": POLITICA,
                "x-unidad": meta.get("unidad", ""),
                "schema": {"fields": esquema},
            }
        ],
    }
    (carpeta / "datapackage.json").write_text(
        json.dumps(paquete, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    ahora = fecha_generacion()
    herramienta = Path(meta["herramienta"])
    (carpeta / "readme.md").write_text(
        generar_readme(meta, df, paquete, ahora, sha256(herramienta), herramienta.relative_to(ROOT).as_posix()),
        encoding="utf-8",
    )
    return paquete


def _cobertura_resto(df: pd.DataFrame) -> str:
    con_resto = sorted(df.loc[df.municipio.str.endswith("9999"), "departamento"].unique())
    sin_resto = [d for d in sorted(df.departamento.unique()) if d not in con_resto]
    partes = [
        "Tienen una fila de \"Resto de municipios\": "
        + ", ".join(f"{d} ({DEPARTAMENTOS[d]})" for d in con_resto)
        + "."
    ]
    if sin_resto:
        partes.append(
            "No tienen fila de resto, porque la fuente no publica otros municipios: "
            + ", ".join(f"{d} ({DEPARTAMENTOS[d]})" for d in sin_resto)
            + ". Sus totales son la suma de los municipios listados."
        )
    return " ".join(partes)


def generar_readme(meta: dict, df: pd.DataFrame, paquete: dict, actualizado: str, hash_herramienta: str,
                   herramienta: str) -> str:
    """README con tres secciones: qué es, cómo usar, de dónde viene. Se genera desde los metadatos."""
    anios = sorted(df.anio.unique())
    fields = paquete["resources"][0]["schema"]["fields"]
    cabecera = (
        "---\n"
        "type: dataset\n"
        f"title: {meta['titulo']}\n"
        f"description: {meta['descripcion']}\n"
        "tags:\n" + "".join(f"- {t}\n" for t in meta["etiquetas"])
        + "skos:\n"
        "- http://www.wikidata.org/entity/Q750\n"
        "- https://schema.org/GovernmentData\n"
        "dimensions:\n" + "".join(f"- {d}\n" for d in meta["dimensiones"])
        + "spatial:\n"
        "  country: BO\n"
        f"  granularity: {meta['granularidad']}\n"
        "temporal:\n"
        f"  start: {anios[0]}-01-01T00:00:00Z\n"
        f"  end: {anios[-1]}-12-31T23:59:59Z\n"
        f"  frequency: {meta['frecuencia']}\n"
        "contracts:\n"
        "- type: datapackage\n"
        "  path: ./datapackage.json\n"
        "lineage:\n"
        "  sources:\n"
        f"  - url: {FUENTE_URL}\n"
        "  transformations:\n"
        f"  - tool: {herramienta}\n"
        "    type: python_script\n"
        f"    hash: sha256:{hash_herramienta}\n"
        "  version: 1.0.0\n"
        f"  updated_at: '{actualizado}'\n"
        "---\n\n"
    )
    definiciones = "\n".join(f"- {n['texto']}" for n in meta.get("definiciones", []))
    observaciones = "\n".join(f"- {n['texto']}" for n in meta.get("observaciones", []))
    cobertura = f"\n\n{_cobertura_resto(df)}" if meta.get("cobertura") else ""
    filas = "\n".join(f"| `{f['name']}` | {f['type']} | {f['description']} |" for f in fields)
    cuadros = ", ".join(f"`{c}`" for c in meta["cuadros"])
    return (
        cabecera
        + f"# {meta['titulo']}\n\n"
        + "## Qué es\n\n"
        + f"{meta['descripcion']}\n\n"
        + "| | |\n| --- | --- |\n"
        + f"| Años | {anios[0]}–{anios[-1]} |\n"
        + f"| Filas | {len(df):,} |\n"
        + f"| Frecuencia | {meta['frecuencia_texto']} |\n"
        + (f"| Unidad | {meta['unidad']} |\n" if meta.get("unidad") else "")
        + f"| Cuadros de origen | {cuadros} |\n\n"
        + ("Definiciones de la fuente:\n\n" + definiciones + "\n\n" if definiciones else "")
        + ("Observaciones:\n\n" + observaciones + "\n\n" if observaciones else "")
        + cobertura.lstrip("\n")
        + "\n\n## Cómo usar\n\n"
        + "| Columna | Tipo | Descripción |\n| --- | --- | --- |\n"
        + filas
        + "\n\n"
        + meta["como_usar"]
        + "\n\n## De dónde viene\n\n"
        + f"Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. {FUENTE_URL}\n\n"
        + f"Fecha de generación: {actualizado}. "
        + meta.get("nota_origen", "El hash del parquet y la lista de municipios por cuadro están en `datapackage.json`.")
        + "\n\n"
        + ENLACES_REFERENCIAS
        + "\n\n"
    )
