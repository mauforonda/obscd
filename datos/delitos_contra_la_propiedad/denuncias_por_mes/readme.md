---
type: dataset
title: Número de denuncias de delitos contra la propiedad, por mes
description: Número de denuncias de delitos contra la propiedad, por mes, por departamento, en Bolivia (2019–2025).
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
  granularity: department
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
    hash: sha256:a7aed9679c23b5327530ede9b7d588afba1286f838cf021f3a280ee415c9ad89
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Número de denuncias de delitos contra la propiedad, por mes

## Qué es

Número de denuncias de delitos contra la propiedad, por mes, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 672 |
| Frecuencia | Mensual |
| Unidad | Número de denuncias |
| Cuadros de origen | `9.2.2.1.3`, `9.2.3.1.3`, `9.2.4.1.3`, `9.2.5.1.3`, `9.2.6.1.3`, `9.2.7.1.3`, `9.2.8.1.3`, `9.2.9.1.3` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- (p): Preliminar

Observaciones:

- La fuente no publica cuadros departamentales de Chuquisaca en el apartado 09. La suma de este paquete no es el total nacional. Use `denuncias_por_departamento` (9.1.1.1) o `denuncias_por_mes_nacional` (9.1.1.4).
- El cuadro nacional 9.1.1.4 de la fuente no es la suma exacta de este paquete en todas sus filas. Se publica aparte en `denuncias_por_mes_nacional`. No sume los dos paquetes.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `mes` | integer | Mes del año, de 1 a 12. |
| `anio` | integer | Año de la observación. |
| `preliminar` | boolean | Verdadero si el año es preliminar. |
| `valor` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por departamento

```sql
SELECT departamento, anio, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Suma de los departamentos publicados (sin Chuquisaca) por mes

```sql
SELECT anio, mes, sum(valor) AS denuncias
FROM 'dataset.parquet'
GROUP BY anio, mes
ORDER BY anio, mes;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../conceptos/index.md), [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

