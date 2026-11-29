---
type: dataset
title: Número de denuncias de violencia familiar, por temperancia del sindicado
description: Número de denuncias de violencia familiar, por temperancia del sindicado, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- violencia-familiar
- temperancia
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- categoria
- anio
spatial:
  country: BO
  granularity: department
temporal:
  start: 2019-01-01T00:00:00Z
  end: 2025-12-31T23:59:59Z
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

# Número de denuncias de violencia familiar, por temperancia del sindicado

## Qué es

Número de denuncias de violencia familiar, por temperancia del sindicado, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 308 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `3.2.1.2.5`, `3.2.2.2.5`, `3.2.3.2.5`, `3.2.4.2.5`, `3.2.5.2.5`, `3.2.6.2.5`, `3.2.7.2.5`, `3.2.8.2.5`, `3.2.9.2.5` |

Definiciones de la fuente:

- (1): Comprende los delitos de Violencia Familiar/Doméstica, Violencia Económica y Violencia Patrimonial.
- (p): Preliminar



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `categoria` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por departamento

```sql
SELECT departamento, anio, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Total nacional por categoría

```sql
SELECT anio, categoria, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

### Cuadros de la fuente que se obtienen de este paquete

`3.1.2.7`. Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

