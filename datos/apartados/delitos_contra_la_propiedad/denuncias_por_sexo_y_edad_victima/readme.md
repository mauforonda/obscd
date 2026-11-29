---
type: dataset
title: Número de denuncias de delitos contra la propiedad, por sexo y grupo de edad de la víctima
description: Número de denuncias de delitos contra la propiedad, por sexo y grupo de edad de la víctima, por departamento, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- delitos-contra-la-propiedad
- sexo-y-edad
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- sexo
- grupo_edad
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
    hash: sha256:fc586a2bd75a6f90635f97c6022e3952a742b7a8585f7a0a6d1bcddba171bd47
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Número de denuncias de delitos contra la propiedad, por sexo y grupo de edad de la víctima

## Qué es

Número de denuncias de delitos contra la propiedad, por sexo y grupo de edad de la víctima, por departamento, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 1,092 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `9.2.2.2.1`, `9.2.3.2.1`, `9.2.4.2.1`, `9.2.5.2.1`, `9.2.6.2.1`, `9.2.7.2.1`, `9.2.8.2.1`, `9.2.9.2.1` |

Definiciones de la fuente:

- (1): Incluye hurto, robo, robo agravado y abigeato, además de robo y robo agravado, de vehículos y motocicletas.
- (p): Preliminar

Observaciones:

- La fuente no publica cuadros departamentales de Chuquisaca en el apartado 09. La suma de este paquete no es el total nacional. Use `denuncias_por_departamento` (9.1.1.1) o `denuncias_por_sexo_y_edad_victima_nacional` (9.1.2.2).
- El cuadro nacional 9.1.2.2 de la fuente no es la suma exacta de este paquete en todas sus filas. Se publica aparte en `denuncias_por_sexo_y_edad_victima_nacional`. No sume los dos paquetes.
- "Indeterminado" con `categoria_padre` nulo significa sexo indeterminado sin desglose de edad (algunos cuadros departamentales no desglosan la edad de ese sexo). Para el total nacional de sexo indeterminado y edad indeterminada, sume las filas (Indeterminado, Indeterminado) y (nulo, Indeterminado).



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. |
| `sexo` | string | Categoría de primer nivel (por ejemplo, sexo o día). Nulo si la categoría no tiene nivel superior. |
| `grupo_edad` | string | Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `sexo`

- Hombres
- Indeterminado
- Mujeres

### Valores de `grupo_edad`

- 0 - 17
- 18 - 29
- 30 - 39
- 40 - 49
- 50 - 59
- 60 - 69
- 70 o más
- Indeterminado

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por departamento

```sql
SELECT departamento, anio, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY departamento, anio
ORDER BY departamento, anio;
```

### Total por categoría de primer nivel

Una fila con `categoria_padre` nulo es una categoría de primer nivel sin desglose. Para sumar por primer nivel:

```sql
SELECT anio, coalesce(sexo, grupo_edad) AS nivel_1, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY anio, nivel_1;
```

### Suma de los departamentos publicados (sin Chuquisaca) por sexo y grupo de edad

Las filas (nulo, Indeterminado) son sexo indeterminado sin desglose de edad. Esta consulta las suma con (Indeterminado, Indeterminado), para obtener la hoja nacional en una sola fila:

```sql
SELECT anio, coalesce(sexo, 'Indeterminado') AS sexo, grupo_edad AS edad, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

### Suma de los departamentos publicados (sin Chuquisaca) por categoría

```sql
SELECT anio, sexo, grupo_edad, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

