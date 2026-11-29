---
type: dataset
title: Número de denuncias de delitos contra la propiedad, por municipio capital de departamento y El Alto
description: Número de denuncias de delitos contra la propiedad, por municipio capital de departamento y El Alto, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-propiedad
- capital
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

# Número de denuncias de delitos contra la propiedad, por municipio capital de departamento y El Alto

## Qué es

Número de denuncias de delitos contra la propiedad, por municipio capital de departamento y El Alto, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 70 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `9.1.1.3` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- (p): Preliminar

Observaciones:

- El cuadro 9.1.1.3 no se deriva de la suma de `delitos_contra_la_propiedad/denuncias_por_municipio`. 63 de 70 filas son iguales a la suma de `delitos_contra_la_propiedad/denuncias_por_municipio`. No coinciden (año, municipio: valor de la fuente frente a suma del detalle): 2019, Sucre: 1.503 (sin detalle publicado); 2020, Sucre: 800 (sin detalle publicado); 2021, Sucre: 1.309 (sin detalle publicado); 2022, Sucre: 2.010 (sin detalle publicado); 2023, Sucre: 1.770 (sin detalle publicado); 2024, Sucre: 1.566 (sin detalle publicado); 2025, Sucre: 1.516 (sin detalle publicado). Por eso se publica el cuadro de la fuente.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `municipio` | string | Código de municipio INE, 6 dígitos. |
| `municipio_nombre` | string | Nombre del municipio según el catálogo INE. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Suma de capitales por departamento

```sql
SELECT departamento, anio, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Valores por municipio capital

```sql
SELECT municipio_nombre, anio, valor FROM 'dataset.parquet' ORDER BY municipio, anio;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

