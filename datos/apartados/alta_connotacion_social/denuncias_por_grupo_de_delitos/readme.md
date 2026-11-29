---
type: dataset
title: Número de denuncias de delitos de alta connotación social, por grupo de delitos
description: Número de denuncias de delitos de alta connotación social, por grupo de delitos, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- alta-connotacion-social
- grupo-de-delitos
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- grupo_delito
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

# Número de denuncias de delitos de alta connotación social, por grupo de delitos

## Qué es

Número de denuncias de delitos de alta connotación social, por grupo de delitos, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 63 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `2.1.1` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- (p): Preliminar

Observaciones:

- El cuadro 2.1.1 no se deriva de la suma de los temas 03 a 11. 62 de 63 filas son iguales a la suma de `armas_de_fuego/denuncias_por_municipio`, `avasallamientos/denuncias_por_municipio`, `delitos_contra_la_libertad/denuncias_por_municipio`, `delitos_contra_la_libertad_sexual/denuncias_por_municipio`, `delitos_contra_la_propiedad/denuncias_por_departamento`, `delitos_contra_la_vida/denuncias_por_municipio`, `delitos_contra_las_personas/denuncias_por_municipio`, `trata_personas/denuncias_por_municipio`, `violencia_familiar/denuncias_por_municipio`. No coinciden (año, categoría: valor de la fuente frente a suma del detalle): 2025, Delitos contra la libertad sexual: 9.238 frente a 9.174. Por eso se publica el cuadro de la fuente.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `grupo_delito` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `grupo_delito`

- Delito de avasallamiento
- Delitos contra la libertad
- Delitos contra la libertad sexual
- Delitos contra la propiedad
- Delitos contra la vida
- Delitos contra las personas
- Delitos de armas de fuego
- Trata de personas, delitos conexos y tráfico de personas
- Violencia familiar

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Valores nacionales por categoría

```sql
SELECT anio, grupo_delito, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

### Cuadros de la fuente que se obtienen de este paquete

`13.2.1.1`. Sus filas son sumas de filas de este paquete (por año y por la llave del cuadro). No se publican. Los cuadros 13.2 (denuncias por día) son esas sumas divididas por 365, también en años bisiestos.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

