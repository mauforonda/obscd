---
type: dataset
title: Tasa de homicidio intencional por país (por 100 mil habitantes)
description: Tasa de homicidio intencional por 100 mil habitantes, por país de América Latina y el Caribe.
tags:
- seguridad-ciudadana
- comparativo-internacional
- america-latina
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- pais
- anio
spatial:
  country: BO
  granularity: country
temporal:
  start: 2024-01-01T00:00:00Z
  end: 2024-12-31T23:59:59Z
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

# Tasa de homicidio intencional por país (por 100 mil habitantes)

## Qué es

Tasa de homicidio intencional por 100 mil habitantes, por país de América Latina y el Caribe.

| | |
| --- | --- |
| Años | 2024–2024 |
| Filas | 29 |
| Frecuencia | Anual |
| Unidad | Por 100 mil habitantes |
| Cuadros de origen | `1.1.2` |

Definiciones de la fuente:

- (1): Comprende los delitos de asesinato, asesinato por honor, agresión grave que causa la muerte, muerte como resultado de actividades terroristas, asesinato por motivos de dote, feminicidio, infanticidio, homicidio voluntario, ejecuciones extrajudiciales, muertes causadas por el uso excesivo de la fuerza por funcionarios encargados de hacer cumplir la ley u otros funcionarios estatales.
- (*): Comprende los delitos de asesinato, homicidio, feminicidio, parricidio e infanticidio.
- Nota: La información corresponde a los datos más actualizados disponibles por la UNODC



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `pais` | string | Código ISO 3166-1 alfa-3 del país. |
| `anio` | integer | Año de la observación. |
| `valor` | number | Valor publicado en la unidad del paquete. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `pais`

- ARG
- ATG
- BHS
- BOL
- BRA
- BRB
- CHL
- COL
- CRI
- DMA
- DOM
- ECU
- GTM
- GUY
- HND
- HTI
- JAM
- KNA
- LCA
- MEX
- PAN
- PRI
- PRY
- SLV
- SUR
- TCA
- TTO
- URY
- VCT

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Ranking del último año

```sql
SELECT pais, valor FROM 'dataset.parquet' WHERE anio = (SELECT max(anio) FROM 'dataset.parquet') ORDER BY valor DESC;
```

### Valor de Bolivia

```sql
SELECT anio, valor FROM 'dataset.parquet' WHERE pais = 'BOL';
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, el cuadro de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

