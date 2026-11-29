---
type: dataset
title: Territorio de Bolivia (departamentos y municipios)
description: Códigos INE de departamento y municipio, código ISO 3166-2 BO del departamento, capitales y nombres de municipio de la fuente OBSCD. Diccionario de municipios con códigos basados en el censo de población y vivienda 2024 del INE.
tags:
- referencia
- territorio
- ine
- iso-3166-2
- municipio
- departamento
skos:
- http://www.wikidata.org/entity/Q750
- http://www.wikidata.org/entity/Q1062710
dimensions:
- departamento
- municipio
spatial:
  country: BO
  granularity: municipality
contracts:
- type: datapackage
  path: ./datapackage.json
lineage:
  sources:
  - url: https://obscd.mingobierno.gob.bo/node/350
  transformations:
  - tool: src/publicacion/referencia.py
    type: python_script
    hash: sha256:74c9f76dcee5cf26c334c027d16c1ea988fedd974d79bf888a23b5aaf7b0c1b2
  version: 1.0.0
  updated_at: '2026-11-28T00:00:00Z'
---

# Territorio de Bolivia (departamentos y municipios)

## Qué es

Códigos INE de departamento y municipio, código ISO 3166-2 BO del departamento, capitales y nombres de municipio de la fuente OBSCD. Diccionario de municipios con códigos basados en el censo de población y vivienda 2024 del INE.

| | |
| --- | --- |
| Filas | 352 |
| Uso | Tabla de referencia para unir y leer los paquetes de `datos/` |

Observaciones:

- Hay una fila por municipio del catálogo y una fila dd9999 por departamento. Las columnas de departamento se repiten en cada fila. Para la lista de departamentos, use SELECT DISTINCT.
- Los cuadros de "municipios capitales de departamento y El Alto" de la fuente tienen las 9 capitales (`es_capital`) y El Alto (020105).
- Los códigos de municipio vienen de `src/publicacion/insumos/municipios.csv`. Diccionario de municipios con códigos basados en el censo de población y vivienda 2024 del INE. Los nombres OBSCD que no coinciden con el catálogo los confirmó el usuario.

## Cómo usar

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `departamento` | string | Código INE de departamento, 2 dígitos. Es la llave `departamento` de los paquetes. El código 00 (nacional) no tiene fila. |
| `departamento_nombre` | string | Nombre del departamento. |
| `departamento_iso` | string | Código ISO 3166-2:BO del departamento (por ejemplo, BO-H). |
| `departamento_uri` | string | Entidad de Wikidata del departamento. |
| `municipio` | string | Código INE de municipio, 6 dígitos. Es la llave `municipio` de los paquetes. Los que terminan en 9999 son "Resto de municipios" del departamento (código no estándar). |
| `municipio_nombre` | string | Nombre del municipio según el catálogo de municipios (`src/publicacion/insumos/municipios.csv`). |
| `es_capital` | boolean | Verdadero en la capital del departamento (9 municipios). El Alto (020105) no es capital. |
| `es_resto` | boolean | Verdadero en las filas dd9999 ("Resto de municipios"). |
| `municipio_obscd` | string | Nombre del municipio tal como aparece en los cuadros OBSCD. Nulo si la fuente no lo nombra. Con `departamento` forma la llave del diccionario de municipios. |
| `verificacion` | string | Cómo se resolvió el código del nombre OBSCD (nombre exacto o confirmación del usuario) y fecha. Nulo si la fuente no nombra el municipio. |

Las consultas siguientes se ejecutan desde la raíz del repositorio.

### Departamentos

```sql
SELECT DISTINCT departamento, departamento_nombre, departamento_iso
FROM 'datos/referencia/territorio/dataset.parquet'
ORDER BY departamento;
```

### Nombre y código ISO para un paquete por departamento

```sql
SELECT d.departamento, t.departamento_nombre, t.departamento_iso, d.anio, d.denuncias
FROM 'datos/apartados/alta_connotacion_social/denuncias_por_departamento/dataset.parquet' d
JOIN (SELECT DISTINCT departamento, departamento_nombre, departamento_iso
      FROM 'datos/referencia/territorio/dataset.parquet') t USING (departamento)
ORDER BY d.anio, d.departamento;
```

### Pares del diccionario de municipios

```sql
SELECT departamento, municipio_obscd, municipio, municipio_nombre
FROM 'datos/referencia/territorio/dataset.parquet'
WHERE municipio_obscd IS NOT NULL
ORDER BY municipio;
```

## De dónde viene

Códigos y nombres de municipio: `src/publicacion/insumos/municipios.csv`. Diccionario de municipios con códigos basados en el censo de población y vivienda 2024 del INE. Nombres OBSCD y verificación: diccionario `src/publicacion/insumos/municipios_obscd.csv`. Wikidata: `mantenimiento/intermedios/dimensiones/dim_territorios.parquet`. Fuente de los nombres OBSCD: Observatorio Boliviano de Seguridad Ciudadana (OBSCD), E-Dossier. https://obscd.mingobierno.gob.bo/node/350

Fecha de generación: 2026-11-28T00:00:00Z. El hash del parquet y los archivos de origen están en `datapackage.json`.

Documentación: [metodología](../../../docs/metodologia.md), [trazabilidad](../../../mantenimiento/trazabilidad.md) y [cruces entre paquetes](../../../docs/cruces/index.md).

