---
type: Concept
title: Unidades
description: Conteos, tasas por habitantes, densidades por superficie y razones; qué valores se suman y cuáles no.
tags:
- unidades
- tasas
- densidad
skos:
- http://www.wikidata.org/entity/Q47574
---

# Unidades

Tabla de referencia: [`referencia/unidades`](../referencia/unidades/readme.md). La unidad de cada paquete está en `x-unidad` de su `datapackage.json`.

| Tipo | Ejemplo | Se suma |
| --- | --- | --- |
| conteo | Número de denuncias | Sí, entre filas del mismo paquete |
| tasa | Denuncias por 100 mil habitantes | No entre territorios. Sí entre categorías del mismo año y territorio cuando el `readme.md` lo dice (un solo denominador) |
| superficie | Denuncias por 100 km² | No entre territorios |
| razón | Habitantes por unidad de infraestructura policial | No |

Reglas:

- No compare ni sume valores con unidades distintas.
- En las unidades no aditivas, el valor del conjunto es la fila `es_total = true` (`departamento = '00'`). No es la suma ni el promedio de las demás filas.
- Las denuncias por día (cuadros 13.2) no son paquete: son el conteo del año dividido por 365.
- Las tasas por habitantes tienen quiebre de serie en 2024 (cambio de población del denominador). Cada paquete lo dice en `x-observaciones`.
