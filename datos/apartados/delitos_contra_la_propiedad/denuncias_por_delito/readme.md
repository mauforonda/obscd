---
type: dataset
title: Número de denuncias de delitos contra la propiedad, por tipo de delito
description: Número de denuncias de delitos contra la propiedad, por tipo de delito, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-propiedad
- delito
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- delito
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

# Número de denuncias de delitos contra la propiedad, por tipo de delito

## Qué es

Número de denuncias de delitos contra la propiedad, por tipo de delito, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 224 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `9.2.2.1.2`, `9.2.3.1.2`, `9.2.4.1.2`, `9.2.5.1.2`, `9.2.6.1.2`, `9.2.7.1.2`, `9.2.8.1.2`, `9.2.9.1.2` |

Definiciones de la fuente:

- (p): Preliminar

Observaciones:

- La fuente no publica cuadros departamentales de Chuquisaca en el apartado 09. La suma de este paquete no es el total nacional. Use `denuncias_por_departamento` (9.1.1.1) o `denuncias_por_delito_nacional` (9.1.1.2).
- El cuadro nacional 9.1.1.2 de la fuente no es la suma exacta de este paquete en todas sus filas. Se publica aparte en `denuncias_por_delito_nacional`. No sume los dos paquetes.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `delito` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `delito`

- Abigeato
- Hurto
- Robo
- Robo agravado

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por departamento

```sql
SELECT departamento, anio, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Suma de los departamentos publicados (sin Chuquisaca) por categoría

```sql
SELECT anio, delito, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

