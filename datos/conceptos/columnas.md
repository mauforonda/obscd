---
type: Concept
title: Columnas de los paquetes
description: Llaves, valores y marcas comunes a los paquetes de datos, con su significado y reglas de suma.
tags:
- columnas
- llaves
- esquema
---

# Columnas de los paquetes

Cada paquete tiene una sola unidad y una sola resolución. Sus columnas están en `datapackage.json` (`resources[0].schema.fields`). Estas son las columnas comunes.

| Columna | Tipo | Significado | Concepto |
| --- | --- | --- | --- |
| `departamento` | string(2) | Código INE de departamento. `00` = nacional (o conjunto de capitales en la fila de total de los paquetes de capitales) | [Territorio](territorio.md) |
| `municipio` | string(6) | Código INE de municipio. `dd9999` = "Resto de municipios" | [Territorio](territorio.md) |
| `municipio_nombre` | string | Nombre del municipio en el catálogo de municipios (`src/publicacion/insumos/municipios.csv`) | [Territorio](territorio.md) |
| `pais` | string(3) | ISO 3166-1 alfa-3 (comparativo internacional) | [Territorio](territorio.md) |
| `sexo`, `dia_semana`, `grupo_delito` | string | Categoría de primer nivel, cuando el paquete tiene dos niveles. Nulo si no hay nivel superior | [Demografía](demografia.md), [Tiempo](tiempo.md), [Delitos](delitos.md) |
| `delito`, `grupo_edad`, `hora`, `sexo`, `temperancia`, `tipo_violencia`, `relacion_agresor` | string | Etiqueta del desglose del paquete (nombre según el desglose). La etiqueta es la normalizada, sin marcas de nota | [Delitos](delitos.md), [Demografía](demografia.md), [Tiempo](tiempo.md) |
| `mes` | int8 | Mes, de 1 a 12 | [Tiempo](tiempo.md) |
| `anio` | int32 | Año | [Tiempo](tiempo.md) |
| `denuncias`, `denuncias_diarias`, `tasa_100k`, `densidad_100km2`, `densidad_1000km2` | int64 o double | Valor en la unidad del paquete (`x-unidad`), con nombre según la unidad. Entero en los conteos | [Unidades](unidades.md) |
| `es_total` | bool | Fila de total de la fuente. Solo en paquetes de unidades no aditivas. No se suma | [Unidades](unidades.md) |
| `cuadro` | string | Código OBSCD del cuadro de origen | — |

Reglas:

- El nivel superior vacío es NULL, nunca cadena vacía.
- El año preliminar está en el metadato `x-preliminar` del `datapackage.json`, no en una columna.
- Los paquetes no tienen columnas de celda de origen (`archivo`, `hoja`, `excel_row`, `excel_col`, `columna_header`). Están en `mantenimiento/trazabilidad.md`.
- Un total que se obtiene sumando filas no es fila del paquete. El `readme.md` tiene la consulta.
