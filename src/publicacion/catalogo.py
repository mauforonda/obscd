"""Catálogo de `datos/` y `llms.txt`.

Genera, desde los `datapackage.json` y los conceptos en disco:

- `datos/index.md`: catálogo raíz (temas, referencia, conceptos y documentación).
- `datos/<tema>/index.md`: un listado por tema, con cada paquete.
- `datos/referencia/index.md` y `datos/conceptos/index.md`.
- `datos/log.md`: bitácora, más reciente primero. Las entradas (`## AAAA-MM-DD`) se escriben a mano en
  `datos/log.md`; este módulo solo regenera la cabecera y conserva las entradas tal como están.
- `llms.txt` (raíz del repositorio): catálogo para agentes.

`index.md` y `log.md` son archivos reservados (spec §3): no tienen frontmatter ni lineage.
La salida es determinista: no lleva fechas de generación, hashes ni versiones.
Los otros generadores toman su fecha de `paquetes.fecha_generacion()`
(`SOURCE_DATE_EPOCH` o la entrada más reciente de `datos/log.md`); por eso este módulo
conserva las entradas de `log.md` sin cambios.

Se construye al final, después de `publicacion.temas` y `publicacion.referencia`.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from publicacion.paquetes import APARTADOS, DATOS, FUENTE_URL, ROOT, datapackages_publicados
from publicacion.temas import TEMAS

LLMS = ROOT / "llms.txt"
REFERENCIA = "referencia"
CONCEPTOS = "conceptos"

# Carpeta de tema → (apartado de la fuente, título). Los apartados 02–12 vienen de `temas.TEMAS`.
TITULOS = {
    "01": ("comparativo_internacional", "Comparativo internacional"),
    **{num: (carpeta, texto[0].upper() + texto[1:]) for num, (carpeta, texto) in TEMAS.items()},
    "13": ("recursos_policiales", "Recursos policiales"),
}
TITULOS["11"] = ("avasallamientos", "Avasallamientos")

# Orden de los conceptos en los listados; un concepto nuevo va al final, por nombre.
ORDEN_CONCEPTOS = ["columnas", "territorio", "delitos", "unidades", "demografia", "tiempo"]

DOCUMENTOS = [
    (
        "docs/metodologia.md",
        "Metodología",
        "Regla de derivación, totales, llaves, quiebre de serie y notas de la fuente.",
    ),
    (
        "docs/cruces/index.md",
        "Cruces entre paquetes",
        "Consultas DuckDB que unen paquetes por sus llaves.",
    ),
    (
        "mantenimiento/trazabilidad.md",
        "Trazabilidad",
        "Celda de origen, clase y fórmula de cada fila de la fuente, por cuadro.",
    ),
    (
        "docs/fuentes.md",
        "Fuentes",
        "OBSCD (nodo 350), UNODC, archivos descargados y otras fuentes del proyecto.",
    ),
]


def _celda(texto: str) -> str:
    return " ".join(texto.split()).replace("|", "\\|")


def _linea(texto: str) -> str:
    return " ".join(texto.split())


def paquetes() -> dict[str, list[dict]]:
    """Carpeta (tema o `referencia`) → paquetes, por nombre de carpeta. Cada paquete: name, title, description, unidad."""
    salida: dict[str, list[dict]] = {}
    for dp in datapackages_publicados():
        pkg = json.loads(dp.read_text(encoding="utf-8"))
        carpeta = dp.parent.parent.name
        assert pkg["name"] == dp.parent.name, f"{dp}: name distinto de la carpeta"
        salida.setdefault(carpeta, []).append(
            {
                "carpeta": dp.parent.name,
                "title": _linea(pkg["title"]),
                "description": _linea(pkg["description"]),
                "unidad": _linea(pkg["resources"][0].get("x-unidad") or ""),
            }
        )
    return salida


def temas(por_carpeta: dict[str, list[dict]]) -> list[tuple[str, str, str]]:
    """(apartado, carpeta, título) de cada tema en disco, por apartado."""
    conocidas = {carpeta: (num, titulo) for num, (carpeta, titulo) in TITULOS.items()}
    en_disco = sorted(set(por_carpeta) - {REFERENCIA})
    faltan = [c for c in en_disco if c not in conocidas]
    assert not faltan, f"carpetas de tema sin título: {faltan}"
    return sorted((conocidas[c][0], c, conocidas[c][1]) for c in en_disco)


def conceptos() -> list[dict]:
    """Conceptos de `datos/conceptos/` (sin `index.md`), con título y descripción del frontmatter."""
    salida = []
    for md in (DATOS / CONCEPTOS).glob("*.md"):
        if md.name in ("index.md", "log.md"):
            continue
        texto = md.read_text(encoding="utf-8")
        fm = yaml.safe_load(texto.split("---", 2)[1])
        salida.append(
            {
                "archivo": md.name,
                "title": _linea(fm["title"]),
                "description": _linea(fm["description"]),
            }
        )
    orden = {n: i for i, n in enumerate(ORDEN_CONCEPTOS)}
    return sorted(
        salida, key=lambda c: (orden.get(Path(c["archivo"]).stem, len(orden)), c["archivo"])
    )


def _aviso() -> str:
    return "Este archivo se genera automáticamente. No lo edite a mano.\n"


def _index_tema(titulo: str, apartado: str, lista: list[dict]) -> str:
    filas = "\n".join(
        f"| [{p['carpeta']}]({p['carpeta']}/readme.md) | {_celda(p['description'])} | {_celda(p['unidad'])} |"
        for p in lista
    )
    return (
        f"# {titulo}\n\n"
        f"Apartado {apartado} del E-Dossier OBSCD. {len(lista)} paquetes. Cada paquete tiene `readme.md`, "
        "`datapackage.json` y `dataset.parquet`.\n\n"
        "| Paquete | Qué mide | Unidad |\n| --- | --- | --- |\n"
        f"{filas}\n\n"
        "Volver al [catálogo](../../index.md). Conceptos: [conceptos](../../conceptos/index.md). "
        "Metodología: [docs/metodologia.md](../../../docs/metodologia.md).\n\n"
        + _aviso()
    )


def _index_referencia(lista: list[dict]) -> str:
    filas = "\n".join(
        f"| [{p['carpeta']}]({p['carpeta']}/readme.md) | {_celda(p['description'])} |"
        for p in lista
    )
    return (
        "# Tablas de referencia\n\n"
        "Paquetes pequeños para unir y leer los paquetes de `datos/`: territorio, unidades y delitos.\n\n"
        "| Paquete | Contenido |\n| --- | --- |\n"
        f"{filas}\n\n"
        "Volver al [catálogo](../index.md). Conceptos: [conceptos](../conceptos/index.md).\n\n"
        + _aviso()
    )


def _index_conceptos(lista: list[dict], referencia: list[dict]) -> str:
    items = "\n".join(f"* [{c['title']}]({c['archivo']}) - {c['description']}" for c in lista)
    return (
        "# Conceptos\n\n"
        "Conceptos para leer y unir los paquetes de `datos/`.\n\n"
        f"{items}\n\n"
        f"Tablas de referencia ({len(referencia)}): [referencia](../referencia/index.md). Metodología: "
        "[`docs/metodologia.md`](../../docs/metodologia.md).\n\n" + _aviso()
    )


def _index_raiz(
    lista_temas: list[tuple[str, str, str]],
    por_carpeta: dict[str, list[dict]],
    lista_conceptos: list[dict],
) -> str:
    total = sum(len(por_carpeta[c]) for _, c, _ in lista_temas)
    filas = "\n".join(
        f"| {num} | [{titulo}](apartados/{carpeta}/index.md) | {len(por_carpeta[carpeta])} |"
        for num, carpeta, titulo in lista_temas
    )
    docs = "\n".join(f"* [{t}](../{a}) - {d}" for a, t, d in DOCUMENTOS)
    return (
        "# Datos de seguridad ciudadana (Bolivia)\n\n"
        "Paquetes de datos del E-Dossier de Seguridad Ciudadana del Observatorio Boliviano de Seguridad "
        f"Ciudadana y Lucha Contra las Drogas (OBSCD). Fuente: {FUENTE_URL}\n\n"
        f"Hay {total} paquetes en {len(lista_temas)} temas, y {len(por_carpeta.get(REFERENCIA, []))} tablas "
        "de referencia. Cada paquete tiene `readme.md` (qué es, cómo usar, de dónde viene), "
        "`datapackage.json` (esquema, unidad, notas y procedencia) y `dataset.parquet`.\n\n"
        "## Temas\n\n"
        "| Apartado | Tema | Paquetes |\n| --- | --- | ---: |\n"
        f"{filas}\n\n"
        "## Referencia y conceptos\n\n"
        f"* [Tablas de referencia](referencia/index.md) - Territorio, unidades y delitos.\n"
        f"* [Conceptos](conceptos/index.md) - {len(lista_conceptos)} documentos: llaves, columnas y taxonomías.\n\n"
        "## Documentación\n\n"
        f"{docs}\n\n"
        "Bitácora: [log.md](log.md).\n\n" + _aviso()
    )


def _log() -> str:
    """Cabecera generada + entradas existentes de `datos/log.md` (desde el primer `## `), sin cambios."""
    ruta = DATOS / "log.md"
    previo = ruta.read_text(encoding="utf-8") if ruta.is_file() else ""
    inicio = previo.find("\n## ")
    entradas = previo[inicio + 1 :].rstrip("\n") + "\n" if inicio >= 0 else ""
    cabecera = (
        "# Bitácora de datos/\n\n"
        "Más reciente primero. Las entradas se escriben a mano, arriba.\n"
    )
    return cabecera + ("\n" + entradas if entradas else "")


def _llms(
    lista_temas: list[tuple[str, str, str]],
    por_carpeta: dict[str, list[dict]],
    lista_conceptos: list[dict],
) -> str:
    partes = [
        "# Datos de seguridad ciudadana de Bolivia (OBSCD E-Dossier)",
        "",
        "> Paquetes de datos (Parquet y datapackage.json) de denuncias, tasas e indicadores de seguridad "
        "ciudadana en Bolivia y América Latina, por tema, con tablas de referencia para unirlos.",
        "",
        "Fuente: E-Dossier de Seguridad Ciudadana del Observatorio Boliviano de Seguridad Ciudadana y Lucha "
        f"Contra las Drogas (OBSCD), Ministerio de Gobierno. {FUENTE_URL}",
        "",
        "Catálogo: [datos/index.md](datos/index.md). Cada paquete tiene `readme.md`, `datapackage.json` y "
        "`dataset.parquet`.",
    ]
    for num, carpeta, titulo in lista_temas:
        partes += ["", f"## {titulo} (apartado {num})", ""]
        partes += [
            f"- [{p['carpeta']}](datos/apartados/{carpeta}/{p['carpeta']}/readme.md): {p['description']}"
            for p in por_carpeta[carpeta]
        ]
    partes += ["", "## Tablas de referencia", ""]
    partes += [
        f"- [{p['carpeta']}](datos/{REFERENCIA}/{p['carpeta']}/readme.md): {p['description']}"
        for p in por_carpeta.get(REFERENCIA, [])
    ]
    partes += ["", "## Conceptos", ""]
    partes += [
        f"- [{c['title']}](datos/{CONCEPTOS}/{c['archivo']}): {c['description']}"
        for c in lista_conceptos
    ]
    partes += ["", "## Documentación", ""]
    partes += [f"- [{t}]({a}): {d}" for a, t, d in DOCUMENTOS]
    return "\n".join(partes) + "\n"


def construir() -> dict[str, int]:
    por_carpeta = paquetes()
    lista_temas = temas(por_carpeta)
    lista_conceptos = conceptos()
    for num, carpeta, titulo in lista_temas:
        (APARTADOS / carpeta / "index.md").write_text(
            _index_tema(titulo, num, por_carpeta[carpeta]), encoding="utf-8"
        )
    (DATOS / REFERENCIA / "index.md").write_text(
        _index_referencia(por_carpeta.get(REFERENCIA, [])), encoding="utf-8"
    )
    (DATOS / CONCEPTOS / "index.md").write_text(
        _index_conceptos(lista_conceptos, por_carpeta.get(REFERENCIA, [])), encoding="utf-8"
    )
    (DATOS / "index.md").write_text(
        _index_raiz(lista_temas, por_carpeta, lista_conceptos), encoding="utf-8"
    )
    (DATOS / "log.md").write_text(_log(), encoding="utf-8")
    LLMS.write_text(_llms(lista_temas, por_carpeta, lista_conceptos), encoding="utf-8")
    return {
        "temas": len(lista_temas),
        "paquetes": sum(len(v) for v in por_carpeta.values()),
        "conceptos": len(lista_conceptos),
    }

