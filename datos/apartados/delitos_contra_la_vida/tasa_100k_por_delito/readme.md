---
type: dataset
title: Denuncias por 100 mil habitantes de delitos contra la vida, por tipo de delito
description: Denuncias por 100 mil habitantes de delitos contra la vida, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-vida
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

# Denuncias por 100 mil habitantes de delitos contra la vida, por tipo de delito

## Qué es

Denuncias por 100 mil habitantes de delitos contra la vida, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 42 |
| Frecuencia | Anual |
| Unidad | Denuncias por 100 mil habitantes |
| Años preliminares | 2025 |
| Cuadros de origen | `13.1.3.2` |

Definiciones de la fuente:

- (1): La tasa de feminicidios considera la población de mujeres de acuerdo a la población proyectada del INE, REV 2020.
- (2): La tasa de infanticidios considera la población de niños y niñas desde su nacimiento hasta sus doce (12) años de acuerdo a la población proyectada del INE, REV 2020.
- Nota: A partir de la gestión 2024 el cálculo de la tasa se realizó de acuerdo a la población proyectada del INE, REV 2025.
- (p): Preliminar

Observaciones:

- La fila de total no es la suma de las tasas por delito: la tasa de feminicidio usa la población de mujeres y la tasa de infanticidio usa la población de 0 a 12 años (notas (1) y (2)). Las demás tasas y el total usan la población total. Se conserva el total de la fuente.
- A partir de la gestión 2024 la tasa usa la población proyectada del INE, REV 2025. Hay quiebre de serie respecto de años anteriores.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `delito` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. "Total" en la fila de total. |
| `anio` | integer | Año de la observación. |
| `tasa_100k` | number | Denuncias por 100 mil habitantes. |
| `es_total` | boolean | Verdadero en la fila de total de la fuente. No se suma con las demás filas. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `delito`

- Asesinato
- Feminicidio
- Homicidio
- Infanticidio
- Parricidio
- Total

Las consultas siguientes se ejecutan desde la carpeta del paquete.

Los valores son tasas o densidades. No se suman entre filas. La fila con `es_total = true` es el valor de la fuente para el conjunto (código `00`); se publica porque no se deriva de las demás.

### Valor del conjunto por año

```sql
SELECT anio, tasa_100k FROM 'dataset.parquet' WHERE es_total ORDER BY anio;
```

### Ranking del último año

```sql
SELECT delito, tasa_100k FROM 'dataset.parquet'
WHERE NOT es_total AND anio = (SELECT max(anio) FROM 'dataset.parquet')
ORDER BY tasa_100k DESC;
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

