---
type: dataset
title: Unidades de medida de los paquetes
description: Unidad de cada paquete publicado, con la unidad que rotula la fuente, el tipo (conteo, tasa, razón o superficie) y si se suma entre filas.
tags:
- referencia
- unidades
- tasas
- qudt
skos:
- http://www.wikidata.org/entity/Q47574
dimensions:
- unidad
- unidad_fuente
spatial:
  country: BO
  granularity: country
contracts:
- type: datapackage
  path: ./datapackage.json
lineage:
  sources:
  - url: https://obscd.mingobierno.gob.bo/node/350
  transformations:
  - tool: src/publicacion/referencia.py
    type: python_script
    hash: sha256:74c9f76dcee5cf26c334c027d16c1ea988fedd974d79bf888a23b5aaf7b0c1b2
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Unidades de medida de los paquetes

## Qué es

Unidad de cada paquete publicado, con la unidad que rotula la fuente, el tipo (conteo, tasa, razón o superficie) y si se suma entre filas.

| | |
| --- | --- |
| Filas | 11 |
| Uso | Tabla de referencia para unir y leer los paquetes de `datos/` |

Observaciones:

- La unidad del paquete puede ser distinta de la de la fuente: 13.6.1.1 y 13.7.1.1 dicen "En número" y "En km2", pero son razones. El cuadro 4.1.2.2 dice "En porcentaje", pero son conteos; no se publica, porque se deriva de otro paquete.
- Las tasas por habitantes tienen quiebre de serie en 2024 (cambio de la población del denominador). Cada paquete lo dice en `x-observaciones`.
- Las denuncias por día (cuadros 13.2, "Por 365 días") no tienen paquete: se derivan del conteo dividido por 365.

## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `unidad` | string | Unidad del paquete (`x-unidad` en su datapackage.json). Es el rótulo que muestra el readme.md. |
| `unidad_fuente` | string | Unidad que rotula la fuente en sus cuadros. |
| `tipo` | string | conteo (número de casos), tasa (por habitantes), superficie (por km²) o razón (por unidad de infraestructura policial). |
| `denominador` | string | Denominador de la unidad. Nulo en los conteos. |
| `aditiva` | boolean | Verdadero si los valores se suman entre filas. Las tasas, superficies y razones no se suman entre territorios. |
| `unidad_fuente_uri` | string | URI de la unidad de la fuente (QUDT o vocabulario del proyecto). |
| `paquetes` | integer | Número de paquetes publicados con esta pareja de unidades. |
| `cuadros` | integer | Número de cuadros de la fuente con esta pareja de unidades. |

Las consultas siguientes se ejecutan desde la raíz del repositorio.

### Unidades que no se suman

```sql
SELECT unidad, tipo, denominador FROM 'datos/referencia/unidades/dataset.parquet'
WHERE NOT aditiva ORDER BY tipo, unidad;
```

### Unidad corregida respecto de la fuente

```sql
SELECT unidad, unidad_fuente FROM 'datos/referencia/unidades/dataset.parquet'
WHERE (tipo = 'conteo') <> (unidad_fuente = 'En número');
```

## De dónde viene

Se genera desde los `datapackage.json` publicados y desde `dim_cuadros` y `dim_unidades` de `mantenimiento/intermedios/dimensiones/`.

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet y los archivos de origen están en `datapackage.json`.

Documentación: [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

