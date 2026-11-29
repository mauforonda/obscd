# Referencias

Documentación de los paquetes de `datos/`. No son paquetes. Cada `readme.md` de `datos/` enlaza aquí.

| Documento | Contenido | Origen |
| --- | --- | --- |
| [fuentes.md](fuentes.md) | OBSCD (nodo 350), UNODC, archivos y manifest de descarga | Generado (`obscd-etl publicar`) |
| [metodologia.md](metodologia.md) | Regla de derivación, totales, llaves, quiebre de serie, notas de la fuente | Escrito a mano |
| [trazabilidad.md](../mantenimiento/trazabilidad.md) | Celda de origen (archivo, hoja, excel_row, excel_col, columna_header), clase y fórmula de cada fila | Generado (`obscd-etl publicar`) |
| [clasificacion_filas.parquet](../mantenimiento/clasificacion_filas.parquet) | Una fila por fila de origen (56.434), con su fórmula | Generado |
| [cruces/](cruces/index.md) | Consultas que unen paquetes | Escrito a mano; las pruebas ejecutan las consultas |

Conceptos (llaves, columnas, taxonomías): [`datos/conceptos/`](../datos/conceptos/index.md).
