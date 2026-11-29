---
type: dataset
title: Número de denuncias de delitos contra la propiedad, por día de la semana y hora del hecho
description: Número de denuncias de delitos contra la propiedad, por día de la semana y hora del hecho, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-propiedad
- dia-semana-y-hora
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

# Número de denuncias de delitos contra la propiedad, por día de la semana y hora del hecho

## Qué es

Número de denuncias de delitos contra la propiedad, por día de la semana y hora del hecho, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 2,240 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `9.2.2.1.4`, `9.2.3.1.4`, `9.2.4.1.4`, `9.2.5.1.4`, `9.2.6.1.4`, `9.2.7.1.4`, `9.2.8.1.4`, `9.2.9.1.4` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- (p): Preliminar

Observaciones:

- La fuente no publica cuadros departamentales de Chuquisaca en el apartado 09. La suma de este paquete no es el total nacional. Use `denuncias_por_departamento` (9.1.1.1) o `denuncias_por_dia_semana_y_hora_nacional` (9.1.1.5).
- El cuadro nacional 9.1.1.5 de la fuente no es la suma exacta de este paquete en todas sus filas. Se publica aparte en `denuncias_por_dia_semana_y_hora_nacional`. No sume los dos paquetes.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `categoria_padre` | string | Categoría de primer nivel (por ejemplo, sexo o día). Nulo si la categoría no tiene nivel superior. |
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

### Total por categoría de primer nivel

Una fila con `categoria_padre` nulo es una categoría de primer nivel sin desglose. Para sumar por primer nivel:

```sql
SELECT anio, coalesce(categoria_padre, categoria) AS nivel_1, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY anio, nivel_1;
```

### Suma de los departamentos publicados (sin Chuquisaca) por categoría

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

