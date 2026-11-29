---
type: dataset
title: Número de denuncias de delitos de alta connotación social, por municipio capital de departamento y El Alto
description: Número de denuncias de delitos de alta connotación social, por municipio capital de departamento y El Alto, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- alta-connotacion-social
- capital
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- municipio
- anio
spatial:
  country: BO
  granularity: municipality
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

# Número de denuncias de delitos de alta connotación social, por municipio capital de departamento y El Alto

## Qué es

Número de denuncias de delitos de alta connotación social, por municipio capital de departamento y El Alto, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 70 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Cuadros de origen | `2.1.3` |

Definiciones de la fuente:

- (1): Los delitos de alta connotación social comprenden las denuncias de delitos de violencia familiar, delitos contra la vida, delitos contra la libertad sexual, trata de personas, delitos conexos y tráfico de personas, delitos contra la libertad, delitos contra las personas, delitos contra la propiedad que incluye robo de vehículos y motocicletas y robo agravado de vehículos y motocicletas, delitos de armas de fuego y avasallamiento.
- (p): Preliminar

Observaciones:

- El cuadro 2.1.3 no se deriva de la suma de los temas 03 a 11. 64 de 70 filas son iguales a la suma de `armas_de_fuego/denuncias_por_municipio`, `avasallamientos/denuncias_por_municipio`, `delitos_contra_la_libertad/denuncias_por_municipio`, `delitos_contra_la_libertad_sexual/denuncias_por_municipio`, `delitos_contra_la_propiedad/denuncias_por_capital`, `delitos_contra_la_vida/denuncias_por_municipio`, `delitos_contra_las_personas/denuncias_por_municipio`, `trata_personas/denuncias_por_municipio`, `violencia_familiar/denuncias_por_municipio`. No coinciden (año, municipio: valor de la fuente frente a suma del detalle): 2025, Cochabamba: 6.458 frente a 6.457; 2025, El Alto: 6.350 frente a 6.346; 2025, La Paz: 8.626 frente a 8.617; 2025, Oruro: 1.463 frente a 1.459; 2025, Santa Cruz de la Sierra: 17.104 frente a 17.090; 2025, Tarija: 3.065 frente a 3.064. Por eso se publica el cuadro de la fuente.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `municipio` | string | Código de municipio INE, 6 dígitos. |
| `municipio_nombre` | string | Nombre del municipio según el catálogo INE. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Suma de capitales por departamento

```sql
SELECT departamento, anio, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Valores por municipio capital

```sql
SELECT municipio_nombre, anio, valor FROM 'dataset.parquet' ORDER BY municipio, anio;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

### Cuadros de la fuente que se obtienen de este paquete

`13.2.1.3`. Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican. Los cuadros 13.2 (denuncias por día) son esas sumas divididas por 365, también en años bisiestos.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

