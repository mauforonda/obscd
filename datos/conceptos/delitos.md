---
type: Concept
title: Delitos
description: Delitos, grupos de delitos y tipos de violencia de la fuente, y cómo se normalizan sus etiquetas.
tags:
- delitos
- taxonomia
- codigo-penal
skos:
- http://www.wikidata.org/entity/Q83267
---

# Delitos

Tabla de referencia: [`referencia/delitos`](../referencia/delitos/readme.md).

## Tipos

- **delito**: tipo penal (por ejemplo, Feminicidio, Robo agravado). Paquetes `*_por_delito`.
- **grupo_delito**: grupo de tipos penales (por ejemplo, Delitos contra la propiedad). Paquetes `*_por_grupo_de_delitos`; en `otros_delitos/denuncias_por_delito` es la columna de primer nivel.
- **tipo_violencia**: tipo de violencia de la Ley N° 348 (violencia familiar). Paquete `violencia_familiar/denuncias_por_tipo_de_violencia`.

## Normalización

La etiqueta de la columna del desglose (`delito`, `grupo_delito`) es la de la fuente con estos cambios:

- Se quitan las marcas de nota: `Feminicidio(1)` → `Feminicidio`. La nota está en `x-definiciones` del paquete.
- Se unifican mayúsculas y la forma Unicode: `Robo Agravado` y `Robo agravado` → `Robo agravado`.

`referencia/delitos` tiene una fila por pareja (etiqueta normalizada, nombre de la fuente).

## Qué incluye cada grupo

Las notas de la fuente definen el contenido de cada grupo, por ejemplo: delitos contra la vida = asesinato, homicidio, feminicidio, parricidio e infanticidio. Las notas están en `x-definiciones` de cada paquete. En el apartado 12, el grupo del cuadro `12.1.1` está en `categoria_padre`; los grupos sin desglose tienen `categoria` igual a `categoria_padre`.
