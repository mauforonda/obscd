---
type: dataset
title: Denuncias por 100 km² de delitos de alta connotación social, por grupo de delitos
description: Denuncias por 100 km² de delitos de alta connotación social, por grupo de delitos, a nivel nacional, en Bolivia (2019–2025).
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

# Denuncias por 100 km² de delitos de alta connotación social, por grupo de delitos

## Qué es

Denuncias por 100 km² de delitos de alta connotación social, por grupo de delitos, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 63 |
| Frecuencia | Anual |
| Unidad | Denuncias por 100 km² |
| Años preliminares | 2025 |
| Cuadros de origen | `13.3.1.1` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- Nota: El cálculo de la tasa se realizó de acuerdo a la superficie en Km2 del Ministerio de la Presidencia - Viceministerio de autonomías.
- (p): Preliminar

Observaciones:

- Las tasas por categoría usan el mismo denominador. El total de la fuente es la suma de las categorías del mismo año y no se publica como fila.
- En la fuente, las tasas de «Delitos contra la vida» y «Trata de personas, delitos conexos y tráfico de personas» están intercambiadas en todos los años (2019–2025): el valor publicado para cada grupo corresponde al otro. Las denuncias de `denuncias_por_grupo_de_delitos` coinciden con los conteos de la fuente. Para el total nacional de esos dos grupos use `delitos_contra_la_vida/densidad_1000km2_por_departamento` y `trata_personas/densidad_1000km2_por_departamento` (fila `departamento = '00'`, por 1.000 km²).



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `grupo_delito` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `densidad_100km2` | number | Denuncias por 100 km². |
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

Los valores son tasas o densidades. Entre categorías del mismo año la tasa se suma (mismo denominador). Entre territorios no se suma.

### Valor del conjunto por año

```sql
SELECT anio, sum(densidad_100km2) AS densidad_100km2 FROM 'dataset.parquet' GROUP BY anio ORDER BY anio;
```

### Ranking del último año

```sql
SELECT grupo_delito, densidad_100km2 FROM 'dataset.parquet'
WHERE anio = (SELECT max(anio) FROM 'dataset.parquet')
ORDER BY densidad_100km2 DESC;
```

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

