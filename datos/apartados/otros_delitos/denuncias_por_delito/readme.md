---
type: dataset
title: Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito
description: Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).
tags:
- seguridad-ciudadana
- denuncias
- otros-delitos
- delito
skos:
- http://www.wikidata.org/entity/Q750
- https://schema.org/GovernmentData
dimensions:
- departamento
- grupo_delito
- delito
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

# Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito

## Qué es

Número de denuncias de otros delitos del Código Penal y otras leyes, por tipo de delito, a nivel nacional, en Bolivia (2019–2025).

| | |
| --- | --- |
| Años | 2019–2025 |
| Filas | 350 |
| Frecuencia | Anual |
| Unidad | Número de denuncias |
| Años preliminares | 2025 |
| Cuadros de origen | `12.1.1`, `12.1.2`, `12.1.3`, `12.1.4`, `12.1.5`, `12.1.6`, `12.1.7`, `12.1.8`, `12.1.9`, `12.1.10`, `12.1.11`, `12.1.12`, `12.1.13` |

Definiciones de la fuente:

- (p): Preliminar

Observaciones:

- Los grupos del cuadro 12.1.1 que la fuente no desglosa por delito se publican con `categoria` igual a `categoria_padre`. Las filas de los demás grupos de 12.1.1 se obtienen sumando sus delitos.



## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. 00 = nacional. |
| `grupo_delito` | string | Grupo de delitos (cuadro 12.1.1). |
| `delito` | string | Delito. En los grupos sin desglose, igual al grupo. Etiqueta normalizada por el proyecto (sin marcas de nota). La etiqueta original está en mantenimiento/intermedios/. |
| `anio` | integer | Año de la observación. |
| `denuncias` | integer | Número de denuncias. |
| `cuadro` | string | Código del cuadro de origen en la fuente. |

## Valores de las columnas

### Valores de `grupo_delito`

- Corrupción, enriquecimiento ilícito e investigación de fortunas
- Delitos contra el honor
- Delitos contra la economía nacional, la industria y el comercio
- Delitos contra la familia
- Delitos contra la fe pública
- Delitos contra la función judicial
- Delitos contra la función pública
- Delitos contra la integridad corporal y la dignidad del ser humano
- Delitos contra la seguridad común
- Delitos contra la seguridad del Estado
- Delitos electorales
- Delitos tributarios
- Otros delitos contra la libertad
- Otros delitos contra la libertad sexual
- Otros delitos contra la propiedad
- Otros delitos contra la vida

### Valores de `delito`

- Abandono de niños o de otras personas incapaces
- Aborto
- Actos Sexuales Abusivos
- Apropiación indebida
- Cheque sin provisión de fondos
- Corrupción, enriquecimiento ilícito e investigación de fortunas
- Daños
- Delitos cometidos por funcionarios públicos
- Delitos cometidos por particulares
- Delitos contra el Derecho Internacional
- Delitos contra el derecho de autor
- Delitos contra el honor
- Delitos contra el matrimonio y el estado civil
- Delitos contra la Seguridad Exterior del Estado
- Delitos contra la Seguridad Interior del Estado
- Delitos contra la Tranquilidad Pública
- Delitos contra la actividad judicial
- Delitos contra la autoridad de las decisiones judiciales
- Delitos contra la dignidad del ser humano
- Delitos contra la economía nacional
- Delitos contra la industria y el comercio
- Delitos contra la integridad corporal y la salud
- Delitos contra la inviolabilidad del domicilio
- Delitos contra la inviolabilidad del secreto
- Delitos contra la libertad de trabajo
- Delitos contra la libertad individual
- Delitos contra la salud pública
- Delitos contra la seguridad de los medios de transporte y comunicación
- Delitos contra los deberes de asistencia familiar
- Delitos electorales
- Delitos financieros
- Delitos informáticos
- Delitos tributarios
- Estafa
- Extorsión
- Falsificación de documentos en general
- Falsificación de moneda, billetes de banco, títulos al portador y documentos de crédito
- Falsificación de sellos, papel sellado, timbres, marcas y contraseñas
- Homicidio no intencional
- Incendios y otros estragos
- Integridad sexual de niñas, niños y adolescentes en entornos digitales
- Otras defraudaciones
- Otros actos de hurto y robo
- Otros delitos de control de armas de fuego, municiones, explosivos y otros relacionados
- Otros delitos relacionados
- Régimen penal y administrativo de la legitimacion de ganancias ilícitas
- Tratos crueles y biocidio
- Ultrajes al pudor público
- Usura
- Usurpación

Las consultas siguientes se ejecutan desde la carpeta del paquete.

### Total por categoría de primer nivel

Los grupos sin desglose tienen `categoria` igual a `categoria_padre`. Para sumar por primer nivel:

```sql
SELECT anio, coalesce(grupo_delito, delito) AS nivel_1, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY anio, nivel_1;
```

### Valores nacionales por categoría

```sql
SELECT anio, grupo_delito, delito, sum(denuncias) AS denuncias
FROM 'dataset.parquet'
GROUP BY ALL
ORDER BY ALL;
```

El total de cada cuadro de la fuente es la suma de sus filas en este paquete; no se publica como fila.

## De dónde viene

Fuente: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet, los cuadros de origen y las notas están en `datapackage.json`.

Documentación: [conceptos](../../../conceptos/index.md), [metodología](../../../../docs/metodologia.md), [trazabilidad](../../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../../docs/cruces/index.md).

