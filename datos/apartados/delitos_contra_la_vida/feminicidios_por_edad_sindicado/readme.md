---
type: dataset
title: Número de denuncias de feminicidio, por grupo de edad del sindicado
description: Número de denuncias de feminicidio, por grupo de edad del sindicado, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-vida
- feminicidio
- edad
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- categoria
- anio
spatial:
  country: BO
  granularity: country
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

# Número de denuncias de feminicidio, por grupo de edad del sindicado

## Qué es

Número de denuncias de feminicidio, por grupo de edad del sindicado, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 56 |
| Frecuencia | Anual |
| Unidad | Número de denuncias de feminicidio |
| Años preliminares | 2025 |
| Cuadros de origen | `4.3.2.3` |

Definiciones de la fuente:

- Nota: No se consideran los casos con sexo indeterminado.
- (p): Preliminar



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `categoria` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias de feminicidio. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `categoria`

- 0 - 17
- 18 - 29
- 30 - 39
- 40 - 49
- 50 - 59
- 60 - 69
- 70 o más
- Indeterminado

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Valores nacionales por categoría

```sql
SELECT anio, categoria, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

