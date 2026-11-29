---
type: dataset
title: Número de denuncias de delitos contra la libertad sexual, por temperancia de la víctima
description: Número de denuncias de delitos contra la libertad sexual, por temperancia de la víctima, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-libertad-sexual
- temperancia
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- temperancia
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
    hash: sha256:fc586a2bd75a6f90635f97c6022e3952a742b7a8585f7a0a6d1bcddba171bd47
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Número de denuncias de delitos contra la libertad sexual, por temperancia de la víctima

## Qué es

Número de denuncias de delitos contra la libertad sexual, por temperancia de la víctima, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 287 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `5.2.1.2.2`, `5.2.2.2.2`, `5.2.3.2.2`, `5.2.4.2.2`, `5.2.5.2.2`, `5.2.6.2.2`, `5.2.7.2.2`, `5.2.8.2.2`, `5.2.9.2.2` |

Definiciones de la fuente:

- (1): Comprende los delitos de abuso sexual, acoso sexual, estupro, violación, violación de infante, niño, niña o adolescente y corrupción de niña, niño o adolescente.
- (p): Preliminar



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `temperancia` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `temperancia`

- Bajo efecto de drogas
- Estado de ebriedad
- Hálito alcohólico
- Indeterminado
- Sobrio
- Sustancias químicas desconocidas

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por departamento

```sql
SELECT departamento, anio, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Total nacional por categoría

```sql
SELECT anio, temperancia, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

### Cuadros de la fuente que se obtienen de este paquete

`5.1.2.3`. Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

