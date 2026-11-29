# Datos de seguridad ciudadana (Bolivia)

Paquetes de datos del E-Dossier de Seguridad Ciudadana del Observatorio Boliviano de Seguridad Ciudadana y Lucha Contra las Drogas (OBSCD). Fuente: https://obscd.mingobierno.gob.bo/node/350

Hay 116 paquetes en 13 temas, y 3 tablas de referencia. Cada paquete tiene `readme.md` (qué es, cómo usar, de dónde viene), `datapackage.json` (esquema, unidad, notas y procedencia) y `dataset.parquet`.

## Temas

| Apartado | Tema | Paquetes |
| --- | --- | ---: |
| 01 | [Comparativo internacional](apartados/comparativo_internacional/index.md) | 5 |
| 02 | [Delitos de alta connotación social](apartados/alta_connotacion_social/index.md) | 9 |
| 03 | [Violencia familiar](apartados/violencia_familiar/index.md) | 14 |
| 04 | [Delitos contra la vida](apartados/delitos_contra_la_vida/index.md) | 18 |
| 05 | [Delitos contra la libertad sexual](apartados/delitos_contra_la_libertad_sexual/index.md) | 12 |
| 06 | [Trata de personas, delitos conexos y tráfico de personas](apartados/trata_personas/index.md) | 10 |
| 07 | [Delitos contra la libertad](apartados/delitos_contra_la_libertad/index.md) | 11 |
| 08 | [Delitos contra las personas](apartados/delitos_contra_las_personas/index.md) | 10 |
| 09 | [Delitos contra la propiedad](apartados/delitos_contra_la_propiedad/index.md) | 13 |
| 10 | [Delitos de armas de fuego](apartados/armas_de_fuego/index.md) | 6 |
| 11 | [Avasallamientos](apartados/avasallamientos/index.md) | 3 |
| 12 | [Otros delitos del Código Penal y otras leyes](apartados/otros_delitos/index.md) | 1 |
| 13 | [Recursos policiales](apartados/recursos_policiales/index.md) | 4 |

## Referencia y conceptos

* [Tablas de referencia](referencia/index.md) - Territorio, unidades y delitos.
* [Conceptos](conceptos/index.md) - 6 documentos: llaves, columnas y taxonomías.

## Documentación

* [Metodología](../docs/metodologia.md) - Regla de derivación, totales, llaves, quiebre de serie y notas de la fuente.
* [Cruces entre paquetes](../docs/cruces/index.md) - Consultas DuckDB que unen paquetes por sus llaves.
* [Trazabilidad](../mantenimiento/trazabilidad.md) - Celda de origen, clase y fórmula de cada fila de la fuente, por cuadro.
* [Fuentes](../docs/fuentes.md) - OBSCD (nodo 350), UNODC, archivos descargados y otras fuentes del proyecto.

Bitácora: [log.md](log.md).

Este archivo se genera automáticamente. No lo edite a mano.
