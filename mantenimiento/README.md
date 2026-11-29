# Mantenimiento

Esta carpeta sirve para auditar y mejorar los datos. No es necesaria para consultarlos.

| Ruta | Contenido |
| --- | --- |
| `trazabilidad.md` | Celda de origen, clase y fórmula de cada fila de la fuente, por cuadro. |
| `clasificacion_filas.parquet` | Una fila por fila de origen (56.434): clase (publicada, derivable, no aditiva o excluida), paquete y fórmula. |
| `intermedios/` | Tabla de hechos `obscd_dossier` y dimensiones de la extracción. No se publican. |

## Reproducir

Desde la raíz del repositorio, con [uv](https://docs.astral.sh/uv/):

```bash
uv sync --extra dev
uv run obscd-etl crawl          # catálogo de enlaces del portal OBSCD
uv run obscd-etl download       # Excel a src/extraccion/descarga/raw/ (no versionados)
uv run obscd-etl extract        # intermedios en mantenimiento/intermedios/
uv run obscd-etl publicar       # datos/, referencias de docs/, llms.txt
```

Verificación:

```bash
uv run obscd-etl validate-okf --strict --bundle-dir datos
uv run pytest -q
```

## Notas

- Los Excel no se versionan. `src/extraccion/descarga/download_manifest.json` guarda la URL, el tamaño y el sha256 de cada archivo, para comprobar una descarga nueva.
- La fecha de los documentos generados viene de `SOURCE_DATE_EPOCH` si está definida, o de la última entrada de `datos/log.md`. Con eso, dos ejecuciones dan archivos idénticos.
- `unpivotr` está fijado en `uv.lock`.
