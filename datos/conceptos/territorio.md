---
type: Concept
title: Territorio
description: Llaves de departamento, municipio y país; capitales, El Alto y el código dd9999 de Resto de municipios.
tags:
- territorio
- ine
- iso-3166
- municipio
skos:
- http://www.wikidata.org/entity/Q750
---

# Territorio

Tabla de referencia: [`referencia/territorio`](../referencia/territorio/readme.md).

## Llaves

- **`departamento`**: código INE de 2 dígitos, `01` Chuquisaca, `02` La Paz, `03` Cochabamba, `04` Oruro, `05` Potosí, `06` Tarija, `07` Santa Cruz, `08` Beni, `09` Pando. `00` es el valor nacional. El código ISO 3166-2:BO está en `referencia/territorio` y no es columna de los paquetes.
- **`municipio`**: código INE de 6 dígitos. Los dos primeros dígitos son el departamento (`departamento = left(municipio, 2)`).
- **`pais`**: ISO 3166-1 alfa-3, solo en `comparativo_internacional`.

## Resto de municipios (`dd9999`)

Cada cuadro municipal de la fuente publica algunos municipios (de 2 a 8 por departamento) y una fila "Resto de municipios". El código `dd9999` representa esa fila en el departamento `dd`, por ejemplo `019999` en Chuquisaca. No es un código INE. Un municipio que no aparece en el cuadro no tiene valor cero: está dentro de `dd9999`. La lista de municipios con nombre de cada cuadro está en `x-fuente.municipios_por_cuadro`.

## Capitales y El Alto

Los cuadros "municipios capitales de departamento y El Alto" tienen 10 municipios: las 9 capitales (`es_capital` en `referencia/territorio`) y El Alto (`020105`). En los paquetes de capitales con `es_total`, la fila `departamento = '00'` es el conjunto de esos 10 municipios, no el valor nacional.

## Homónimos

Un nombre de municipio puede estar en dos departamentos (por ejemplo, Entre Ríos en Cochabamba y en Tarija). La llave es el código, no el nombre. El diccionario `src/publicacion/insumos/municipios_obscd.csv` resuelve cada par (departamento, nombre en OBSCD) a un código; `referencia/territorio` lo incluye en `municipio_obscd`.
