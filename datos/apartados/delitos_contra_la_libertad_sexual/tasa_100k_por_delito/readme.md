---
type: dataset
title: Denuncias por 100 mil habitantes de delitos contra la libertad sexual, por tipo de delito
description: Denuncias por 100 mil habitantes de delitos contra la libertad sexual, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-libertad-sexual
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

# Denuncias por 100 mil habitantes de delitos contra la libertad sexual, por tipo de delito

## Qué es

Denuncias por 100 mil habitantes de delitos contra la libertad sexual, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 42 |
| Frecuencia | Anual |
| Unidad | Denuncias por 100 mil habitantes |
| Años preliminares | 2025 |
| Cuadros de origen | `13.1.4.2` |

Definiciones de la fuente:

- Nota: El cálculo de la tasa se realizó de acuerdo a la población proyectada del INE, REV 2020, para la gestión 2024 se utilizaron los resultados del censo de población y vivienda
- (p): Preliminar

Observaciones:

- Las tasas por categoría usan el mismo denominador. El total de la fuente es la suma de las categorías del mismo año y no se publica como fila.
- Hasta la gestión 2023 la tasa usa la población proyectada del INE, REV 2020. En la gestión 2024 usa los resultados del Censo de Población y Vivienda. Hay quiebre de serie en 2024. La nota de la fuente no dice qué población usa en 2025.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `delito` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `tasa_100k` | number | Denuncias por 100 mil habitantes. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `delito`

- Abuso sexual
- Acoso sexual
- Corrupción de Niña, Niño o Adolescente
- Estupro
- Violación
- Violación de infante, niña, niño o adolescente

Las consultas siguientes se ejecutan desde la carpeta del paquete.

Los valores son tasas o densidades. Entre categorías del mismo año la tasa se suma (mismo denominador). Entre territorios no se suma.

### Valor del conjunto por año

```sql
SELECT anio, sum(tasa_100k) AS tasa_100k FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;
```

### Ranking del último año

```sql
SELECT delito, tasa_100k FROM 'dataset.parquet'
WHERE anio = (SELECT max(anio) FROM 'dataset.parquet')
ORDER BY tasa_100k DESC;
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

