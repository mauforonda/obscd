---
type: dataset
title: Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito
description: Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- otros-delitos
- delito
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- categoria_padre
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
    hash: sha256:a7aed9679c23b5327530ede9b7d588afba1286f838cf021f3a280ee415c9ad89
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito

## Qué es

Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 350 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `12.1.1`, `12.1.2`, `12.1.3`, `12.1.4`, `12.1.5`, `12.1.6`, `12.1.7`, `12.1.8`, `12.1.9`, `12.1.10`, `12.1.11`, `12.1.12`, `12.1.13` |

Definiciones de la fuente:

- (p): Preliminar

Observaciones:

- Los grupos del cuadro 12.1.1 que la fuente no desglosa por delito se publican con `categoria` igual a `categoria_padre`. Las filas de los demás grupos de 12.1.1 se obtienen sumando sus delitos.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `categoria_padre` | string | Grupo de delitos (cuadro 12.1.1). |
| `categoria` | string | Delito. En los grupos sin desglose, igual al grupo. Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por categoría de primer nivel

Los grupos sin desglose tienen `categoria` igual a `categoria_padre`. Para sumar por primer nivel:

```sql
SELECT anio, coalesce(categoria_padre, categoria) AS nivel_1, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY anio, nivel_1;
```

### Valores nacionales por categoría

```sql
SELECT anio, categoria_padre, categoria, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

