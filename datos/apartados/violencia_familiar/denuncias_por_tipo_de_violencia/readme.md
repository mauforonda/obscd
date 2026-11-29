---
type: dataset
title: Número de denuncias de violencia familiar, por tipo de violencia
description: Número de denuncias de violencia familiar, por tipo de violencia, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- violencia-familiar
- tipo-de-violencia
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- tipo_violencia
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

# Número de denuncias de violencia familiar, por tipo de violencia

## Qué es

Número de denuncias de violencia familiar, por tipo de violencia, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 189 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `3.2.1.1.2`, `3.2.2.1.2`, `3.2.3.1.2`, `3.2.4.1.2`, `3.2.5.1.2`, `3.2.6.1.2`, `3.2.7.1.2`, `3.2.8.1.2`, `3.2.9.1.2` |

Definiciones de la fuente:

- (1): Comprende los delitos de Violencia Familiar/Doméstica, Violencia Económica y Violencia Patrimonial.
- (2): Los casos de violencia física, incluyen aquellos en los que se registraron como tipo de violencia física y psicológica.
- (3): Comprende los tipos de violencia contemplados en la Ley N° 348, en su Artículo 7.
- (p): Preliminar

Observaciones:

- El cuadro nacional 3.1.1.2 de la fuente no es la suma exacta de este paquete en todas sus filas. Se publica aparte en `denuncias_por_tipo_de_violencia_nacional`. No sume los dos paquetes.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `tipo_violencia` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `tipo_violencia`

- Otros
- Violencia Física
- Violencia Psicológica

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
SELECT anio, tipo_violencia, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

