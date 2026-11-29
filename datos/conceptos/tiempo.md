---
type: Concept
title: Tiempo
description: Año, año preliminar, mes, día de la semana y franja horaria del hecho.
tags:
- tiempo
- anio
- mes
- preliminar
---

# Tiempo

- **`anio`**: año de la observación (int32). Los paquetes no llevan el periodo en el nombre.
- **Año preliminar**: el metadato `x-preliminar` del `datapackage.json` lista los años preliminares. Hoy el último año (2025) es preliminar. Los valores preliminares pueden cambiar en una nueva publicación.
- **`mes`**: mes del año, de 1 (enero) a 12 (diciembre), int8. Viene de un mapeo fijo de los nombres en español de la fuente. El total anual es la suma de los meses.
- **Día de la semana y hora**: en los paquetes `*_por_dia_semana_y_hora`, `dia_semana` es el día (`Lunes` … `Domingo`, `Indeterminado`) y `hora` es la franja horaria (`00:00 - 05:59`, `06:00 - 11:59`, `12:00 - 17:59`, `18:00 - 23:59`, `Indeterminado`).
- **Cobertura**: la mayoría de los cuadros cubre 2019–2025. Los de recursos policiales y el comparativo internacional cubren un año (2024). Ver la tabla "Años" de cada `readme.md`.
