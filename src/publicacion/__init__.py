"""Publicación: construye `datos/`, `docs/` (partes generadas) y `llms.txt` desde `mantenimiento/intermedios/`.

Lee solo `mantenimiento/intermedios/`, `src/publicacion/insumos/` y los archivos escritos a mano de `datos/` y `docs/`.
No depende de la extracción (`obscd`). Punto de entrada: `obscd-etl publicar`.

Módulos, en orden de construcción (cada paso lee lo que escribe el anterior):

- `paquetes`: escritura de paquetes (parquet, datapackage.json, readme.md), fecha de generación, rutas.
- `municipios`: diccionario de municipios OBSCD y filas municipales.
- `temas`: paquetes por tema (avasallamientos, medidas de un cuadro, temas con derivación).
- `referencia`: paquetes de `datos/referencia/` y documentos generados de `docs/`.
- `catalogo`: `index.md` de `datos/`, cabecera de `datos/log.md` y `llms.txt`.
"""

from __future__ import annotations


def publicar() -> dict:
    """Construye todo lo publicado, en orden. Devuelve un resumen."""
    from publicacion import catalogo, referencia, temas

    resumen = temas.construir()
    resumen["referencia"] = referencia.construir()
    resumen["catalogo"] = catalogo.construir()
    return resumen
