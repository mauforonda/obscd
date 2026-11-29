---
type: dataset
title: Número de denuncias de violencia familiar, por tipo de violencia (total nacional)
description: Número de denuncias de violencia familiar, por tipo de violencia, a nivel nacional, en Bolivia (2019–2025).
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

# Número de denuncias de violencia familiar, por tipo de violencia (total nacional)

## Qué es

Número de denuncias de violencia familiar, por tipo de violencia, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 21 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `3.1.1.2` |

Definiciones de la fuente:

- (1): Comprende los delitos de Violencia Familiar/Doméstica, Violencia Económica y Violencia Patrimonial.
- (2): Los casos de violencia física, incluyen aquellos en los que se registraron como tipo de violencia la física y psicológica.
- (3): Comprende los tipos de violencia contemplados en la Ley N° 348, en su Artículo 7.
- (p): Preliminar

Observaciones:

- El cuadro 3.1.1.2 no se deriva de la suma departamental (`denuncias_por_tipo_de_violencia`). 20 de 21 filas son iguales a la suma de `violencia_familiar/denuncias_por_tipo_de_violencia`. No coinciden (año, categoría: valor de la fuente frente a suma del detalle): 2023, Otros: 300 frente a 301. Por eso se publica el cuadro de la fuente. No lo sume con el paquete departamental. En 2023, el total de la fuente (35.691) es igual a la suma departamental y al total de 3.1.1.1; la suma de las hojas de 3.1.1.2 es 35.690. El total no es la suma de las filas de este paquete.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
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

### Valores nacionales por categoría

```sql
SELECT anio, tipo_violencia, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

