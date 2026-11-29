---
type: dataset
title: Taxonomía de delitos
description: Delitos, grupos de delitos y tipos de violencia de la fuente, con la etiqueta normalizada que usan los paquetes en `categoria` y `categoria_padre`.
tags:
- referencia
- delitos
- taxonomia
- codigo-penal
skos:
- http://www.wikidata.org/entity/Q83267
dimensions:
- delito
- categoria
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

# Taxonomía de delitos

## Qué es

Delitos, grupos de delitos y tipos de violencia de la fuente, con la etiqueta normalizada que usan los paquetes en `categoria` y `categoria_padre`.

| | |
| --- | --- |
| Filas | 113 |
| Uso | Tabla de referencia para unir y leer los paquetes de `datos/` |

Observaciones:

- Una categoría puede tener varios nombres en la fuente (por ejemplo, "Feminicidio" y "Feminicidio(1)"). Hay una fila por pareja (categoría, nombre de la fuente).
- Las filas de total de la fuente no están en la tabla. En los paquetes de tasas, la fila de total tiene `categoria = 'Total'`.

## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `delito` | string | Identificador del concepto (por ejemplo, DELITO:ABIGEATO o GRUPO_DELITO:...). |
| `tipo` | string | delito, grupo_delitos o tipo_violencia. |
| `categoria` | string | Etiqueta normalizada, igual a `categoria` (o `categoria_padre` en `otros_delitos/denuncias_por_delito`) de los paquetes. |
| `nombre_fuente` | string | Etiqueta tal como aparece en el cuadro de la fuente, con marcas de nota y mayúsculas originales. |
| `concepto_uri` | string | URI del concepto (Wikidata o vocabulario del proyecto). |

Las consultas siguientes se ejecutan desde la raíz del repositorio.

### Delitos con más de un nombre en la fuente

```sql
SELECT categoria, list(nombre_fuente) AS nombres
FROM 'datos/referencia/delitos/dataset.parquet'
GROUP BY categoria HAVING count(*) > 1 ORDER BY categoria;
```

### Unir un paquete por delito con la taxonomía

```sql
SELECT DISTINCT p.delito, d.delito AS concepto, d.concepto_uri
FROM 'datos/apartados/delitos_contra_la_vida/denuncias_por_delito/dataset.parquet' p
JOIN 'datos/referencia/delitos/dataset.parquet' d ON d.categoria = p.delito
ORDER BY p.delito;
```

## De dónde viene

Se genera desde `mantenimiento/intermedios/dimensiones/dim_delitos.parquet` y las etiquetas de `mantenimiento/intermedios/obscd_dossier.parquet` (dimensiones Delito, Grupo de delitos y Tipo de violencia). Fuente: OBSCD, E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet y los archivos de origen están en `datapackage.json`.

Documentación: [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

