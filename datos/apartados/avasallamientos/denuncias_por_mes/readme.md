---
type: dataset
title: Denuncias de avasallamiento por mes
description: Denuncias de avasallamiento por mes y año, a nivel nacional (2019–2025).
tags:
- avasallamiento
- seguridad-ciudadana
- mes
- denuncias
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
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

# Denuncias de avasallamiento por mes

## Qué es

Denuncias de avasallamiento por mes y año, a nivel nacional (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 84 |
| Frecuencia | Mensual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `11.1.1.3` |

Definiciones de la fuente:

- Preliminar: el último año (2025) es preliminar. La columna preliminar lo indica por fila.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | 00 = nacional. |
| `mes` | integer | Mes del año, de 1 a 12. |
| `anio` | integer | Año de la observación. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total anual

```sql
SELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet y la lista de municipios por cuadro están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

