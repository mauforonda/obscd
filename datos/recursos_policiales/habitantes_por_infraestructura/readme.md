---
type: dataset
title: Habitantes por infraestructura policial, por departamento (2024)
description: Número de habitantes por cada unidad de infraestructura policial, por departamento. Incluye el valor nacional.
tags:
- seguridad-ciudadana
- policia
- recursos-policiales
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- anio
spatial:
  country: BO
  granularity: department
temporal:
  start: 2024-01-01T00:00:00Z
  end: 2024-12-31T23:59:59Z
  frequency: annual
contracts:
- type: datapackage
  path: ./datapackage.json
lineage:
  sources:
  - url: https://obscd.mingobierno.gob.bo/node/350
  transformations:
  - tool: src/publicacion/temas.py
    type: python_script
    hash: sha256:a7aed9679c23b5327530ede9b7d588afba1286f838cf021f3a280ee415c9ad89
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Habitantes por infraestructura policial, por departamento (2024)

## Qué es

Número de habitantes por cada unidad de infraestructura policial, por departamento. Incluye el valor nacional.

| | |
| --- | --- |
| Años | 2024–2024 |
| Filas | 10 |
| Frecuencia | Anual |
| Unidad | Habitantes por unidad de infraestructura policial |
| Cuadros de origen | `13.6.1.1` |

Definiciones de la fuente:

- Nota: A partir de la gestión 2024 el cálculo de la tasa se realizó de acuerdo a la población proyectada del INE, REV 2025.

Observaciones:

- La población usada es INE REV 2025. Hay quiebre de serie respecto de valores de años anteriores calculados con la población proyectada REV 2020.
- La fuente rotula la unidad como "En número", pero los valores son razones (no enteros). La unidad de este paquete es la que describe el cálculo.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | number | Habitantes por unidad de infraestructura policial, en la unidad del paquete. |
| `es_total` | boolean | Verdadero en la fila nacional (departamento 00). No se suma con las demás filas. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Valor nacional

```sql
SELECT anio, valor FROM 'dataset.parquet' WHERE es_total ORDER BY anio;
```

### Ranking departamental

```sql
SELECT departamento, valor FROM 'dataset.parquet' WHERE NOT es_total ORDER BY valor DESC;
```

Estos valores son razones o tasas. No se suman entre departamentos. El valor nacional (`00`) se publica porque no se deriva de los departamentos.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, el cuadro de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

