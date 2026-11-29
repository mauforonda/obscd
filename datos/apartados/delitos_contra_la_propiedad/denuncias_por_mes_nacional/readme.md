---
type: dataset
title: Número de denuncias de delitos contra la propiedad, por mes (total nacional)
description: Número de denuncias de delitos contra la propiedad, por mes, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-propiedad
- mes
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- mes
- anio
spatial:
  country: BO
  granularity: country
temporal:
  start: 2019-01-01T00:00:00Z
  end: 2025-12-31T23:59:59Z
  frequency: monthly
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

# Número de denuncias de delitos contra la propiedad, por mes (total nacional)

## Qué es

Número de denuncias de delitos contra la propiedad, por mes, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 84 |
| Frecuencia | Mensual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `9.1.1.4` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- (p): Preliminar

Observaciones:

- La fuente no publica cuadros departamentales de Chuquisaca en el apartado 09. Por eso el cuadro nacional 9.1.1.4 no es la suma de `denuncias_por_mes` y se publica aparte. No lo sume con el paquete departamental.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `mes` | integer | Mes del año, de 1 a 12. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Valores nacionales por mes

```sql
SELECT anio, mes, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY anio, mes
ORDER BY anio, mes;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

