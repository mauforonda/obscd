---
type: dataset
title: Número de denuncias de delitos contra la libertad sexual, por municipio
description: Número de denuncias de delitos contra la libertad sexual, por municipio, en los municipios que publica la fuente, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-libertad-sexual
- municipio
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- municipio
- anio
spatial:
  country: BO
  granularity: municipality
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

# Número de denuncias de delitos contra la libertad sexual, por municipio

## Qué es

Número de denuncias de delitos contra la libertad sexual, por municipio, en los municipios que publica la fuente, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 462 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `5.2.1.1.1`, `5.2.2.1.1`, `5.2.3.1.1`, `5.2.4.1.1`, `5.2.5.1.1`, `5.2.6.1.1`, `5.2.7.1.1`, `5.2.8.1.1`, `5.2.9.1.1` |

Definiciones de la fuente:

- (1): Comprende los delitos de abuso sexual, acoso sexual, estupro, violación, violación de infante, niño, niña o adolescente y corrupción de niña, niño o adolescente.
- (p): Preliminar

Observaciones:

- El código dd9999 no es un código INE. Significa "Resto de municipios" del departamento dd.

Tienen una fila de "Resto de municipios": 01 (Chuquisaca), 02 (La Paz), 03 (Cochabamba), 04 (Oruro), 05 (Potosí), 06 (Tarija), 07 (Santa Cruz), 08 (Beni), 09 (Pando).

## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `municipio` | string | Código de municipio INE, 6 dígitos. Los que terminan en 9999 son "Resto de municipios" del departamento (código no estándar). |
| `municipio_nombre` | string | Nombre del municipio según el catálogo INE. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por departamento

El paquete no publica totales por departamento. Súmelos así. La fila de resto, si existe, entra en la suma.

```sql
SELECT departamento, anio, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Total nacional

```sql
SELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;
```

### Municipios capitales

Los cuadros de municipios capitales de la fuente se obtienen filtrando por código de municipio, por ejemplo `WHERE municipio = '020105'` (El Alto).

### Cobertura de municipios

La fuente publica solo algunos municipios por cuadro. Un municipio que no está en el paquete no tiene valor cero.

### Cuadros de la fuente que se obtienen de este paquete

`5.1.1.1`, `5.1.1.3`, `13.2.3.1`. Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican. Los cuadros 13.2 (denuncias por día) son esas sumas divididas por 365, también en años bisiestos.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

