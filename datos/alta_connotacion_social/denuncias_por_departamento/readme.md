---
type: dataset
title: Número de denuncias de delitos de alta connotación social, por departamento
description: Número de denuncias de delitos de alta connotación social, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- alta-connotacion-social
- departamento
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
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

# Número de denuncias de delitos de alta connotación social, por departamento

## Qué es

Número de denuncias de delitos de alta connotación social, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 63 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `2.1.2` |

Definiciones de la fuente:

- (1): Los delitos de alta connotación social comprenden las denuncias de delitos de violencia familiar, delitos contra la vida, delitos contra la libertad sexual, trata de personas, delitos conexos y tráfico de personas, delitos contra la libertad, delitos contra las personas, delitos contra la propiedad que incluye robo de vehículos y motocicletas y robo agravado de vehículos y motocicletas, delitos de armas de fuego y avasallamiento.
- (p): Preliminar

Observaciones:

- El cuadro 2.1.2 no se deriva de la suma de los temas 03 a 11. 57 de 63 filas son iguales a la suma de `armas_de_fuego/denuncias_por_municipio`, `avasallamientos/denuncias_por_municipio`, `delitos_contra_la_libertad/denuncias_por_municipio`, `delitos_contra_la_libertad_sexual/denuncias_por_municipio`, `delitos_contra_la_propiedad/denuncias_por_departamento`, `delitos_contra_la_vida/denuncias_por_municipio`, `delitos_contra_las_personas/denuncias_por_municipio`, `trata_personas/denuncias_por_municipio`, `violencia_familiar/denuncias_por_municipio`. No coinciden (año, departamento: valor de la fuente frente a suma del detalle): 2025, Cochabamba: 12.483 frente a 12.478; 2025, La Paz: 17.192 frente a 17.179; 2025, Oruro: 1.640 frente a 1.636; 2025, Potosí: 3.786 frente a 3.784; 2025, Santa Cruz: 28.150 frente a 28.112; 2025, Tarija: 5.141 frente a 5.139. Por eso se publica el cuadro de la fuente.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total nacional

```sql
SELECT anio, sum(valor) AS denuncias FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

### Cuadros de la fuente que se obtienen de este paquete

`13.2.1.2`. Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican. Los cuadros 13.2 (denuncias por día) son esas sumas divididas por 365, también en años bisiestos.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

