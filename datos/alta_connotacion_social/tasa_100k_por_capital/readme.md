---
type: dataset
title: Denuncias por 100 mil habitantes de delitos de alta connotación social, por municipio capital de departamento y El Alto
description: Denuncias por 100 mil habitantes de delitos de alta connotación social, por municipio capital de departamento y El Alto, con el valor del conjunto de capitales, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- alta-connotacion-social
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

# Denuncias por 100 mil habitantes de delitos de alta connotación social, por municipio capital de departamento y El Alto

## Qué es

Denuncias por 100 mil habitantes de delitos de alta connotación social, por municipio capital de departamento y El Alto, con el valor del conjunto de capitales, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 77 |
| Frecuencia | Anual |
| Unidad | Denuncias por 100 mil habitantes |
| Cuadros de origen | `13.1.1.3` |

Definiciones de la fuente:

- (1): Los delitos de alta connotación social comprenden las denuncias de delitos de violencia familiar, delitos contra la vida, delitos contra la libertad sexual, trata de personas, delitos conexos y tráfico de personas, delitos contra la libertad, delitos contra las personas, delitos contra la propiedad que incluye robo de vehículos y motocicletas y robo agravado de vehículos y motocicletas, delitos de armas de fuego y avasallamiento.
- Nota: A partir de la gestión 2024 el cálculo de la tasa se realizó de acuerdo a la población proyectada del INE, REV 2025.
- (p): Preliminar

Observaciones:

- 00 en la fila de total = conjunto de las 9 capitales y El Alto; no es el valor nacional.
- A partir de la gestión 2024 la tasa usa la población proyectada del INE, REV 2025. Hay quiebre de serie respecto de años anteriores.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 en la fila de total = conjunto de las 9 capitales y El Alto; no es el valor nacional. |
| `municipio` | string | Código de municipio INE, 6 dígitos. Nulo en la fila de total. |
| `municipio_nombre` | string | Nombre del municipio según el catálogo INE. Nulo en la fila de total. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | number | Denuncias por 100 mil habitantes. |
| `es_total` | boolean | Verdadero en la fila de total de la fuente. No se suma con las demás filas. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

Los valores son tasas o densidades. No se suman entre filas. La fila con `es_total = true` es el valor de la fuente para el conjunto (código `00`); se publica porque no se deriva de las demás.

### Valor del conjunto por año

```sql
SELECT anio, valor FROM 'dataset.parquet' WHERE es_total ORDER BY anio;
```

### Ranking del último año

```sql
SELECT municipio_nombre, valor FROM 'dataset.parquet'
WHERE NOT es_total AND anio = (SELECT max(anio) FROM 'dataset.parquet')
ORDER BY valor DESC;
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

