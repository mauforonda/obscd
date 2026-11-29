# Seguridad ciudadana en Bolivia

## Qué es

Este repositorio publica datos de seguridad ciudadana de Bolivia en formatos abiertos y fáciles de consultar. Los datos vienen del E-Dossier del Observatorio Boliviano de Seguridad Ciudadana y Lucha Contra las Drogas (OBSCD), con cifras de denuncias, tasas, densidades y recursos policiales entre 2019 y 2025. Cada tabla de la fuente se convierte en un paquete con sus datos, su esquema y su documentación. Así, una persona o un agente puede encontrar el dato que necesita, saber cómo sumarlo y verificar de dónde viene.

## Cómo usarlo

Empiece por el catálogo, [`datos/index.md`](datos/index.md), o por [`llms.txt`](llms.txt), que lista los mismos paquetes en una línea cada uno. Cada paquete está en `datos/<tema>/<paquete>/` y contiene un `readme.md` con su descripción y uso, un `datapackage.json` con su esquema y un `dataset.parquet` con los datos.

Consulte estos documentos según su necesidad:

| Necesidad | Documento |
| --- | --- |
| Encontrar un paquete por tema | [`datos/index.md`](datos/index.md) |
| Entender el significado de una columna o de una llave | [`datos/conceptos/`](datos/conceptos/index.md) |
| Unir paquetes o cruzar territorios | [`datos/referencia/`](datos/referencia/index.md) y [`docs/cruces/`](docs/cruces/index.md) |
| Saber qué se puede sumar y por qué | [`docs/metodologia.md`](docs/metodologia.md) |
| Conocer la fuente y sus notas | [`docs/fuentes.md`](docs/fuentes.md) |
| Ver los cambios publicados | [`datos/log.md`](datos/log.md) |

## De dónde viene

Los datos provienen del portal del OBSCD, en la sección E-Dossier de Seguridad Ciudadana. El proyecto descarga los archivos Excel del portal, extrae cada hoja con una lectura que conserva la estructura de las celdas y normaliza sus etiquetas. Después construye los paquetes publicados y verifica que las cifras coincidan con la fuente.

- La extracción está en [`src/extraccion/`](src/extraccion/). Su catálogo de descarga y su manifiesto, con los sha256 de cada archivo, están en `src/extraccion/descarga/`.
- La construcción de los paquetes está en [`src/publicacion/`](src/publicacion/).
- Para auditar la procedencia de cada fila, vea [`mantenimiento/trazabilidad.md`](mantenimiento/trazabilidad.md).
- Para reproducir el proceso o revisar los intermedios, vea [`mantenimiento/README.md`](mantenimiento/README.md).
