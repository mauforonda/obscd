---
type: Concept
title: Demografía
description: Sexo, grupo de edad, temperancia y relación con el agresor de víctimas y sindicados.
tags:
- demografia
- sexo
- edad
- victima
- sindicado
skos:
- http://www.wikidata.org/entity/Q37732
---

# Demografía

## Sujeto

El sufijo del paquete dice de quién son las características: `_victima` (víctima) o `_sindicado` (sindicado). Sin sufijo, el paquete cuenta hechos denunciados. No sume paquetes de sujetos distintos.

## Sexo y grupo de edad

- `categoria_padre` es el sexo (`Hombres`, `Mujeres`, `Indeterminado`) y `categoria` es el grupo de edad (`0 - 17`, `18 - 29`, …, `70 o más`, `Indeterminado`).
- Algunos cuadros departamentales publican "Indeterminado" sin desglose de edad: `categoria_padre` nulo y `categoria = 'Indeterminado'`. Para la hoja nacional (Indeterminado, Indeterminado), agrupe por `coalesce(categoria_padre, 'Indeterminado')`. El `readme.md` de esos paquetes tiene la consulta.
- `4.3.2.3` (feminicidios) es solo grupo de edad del sindicado: paquete `feminicidios_por_edad_sindicado`.
- Algunos cuadros no consideran el sexo indeterminado (nota de la fuente).

## Temperancia

Estado de la persona en el hecho: `Sobrio`, `Estado de ebriedad`, `Hálito alcohólico`, `Bajo efecto de drogas`, `Sustancias químicas desconocidas`, `Indeterminado`. Paquetes `*_por_temperancia_victima` y `*_por_temperancia_sindicado`.

## Relación con el agresor

Relación de la víctima con el agresor en violencia familiar: paquete `violencia_familiar/denuncias_por_relacion_con_agresor_victima`. Las notas de la fuente definen dos grupos: "Otros familiares" (abuelo, hermano, hijo…) y "Otros" (ahijado, amigo, vecino…). Están en `x-definiciones` del paquete.
