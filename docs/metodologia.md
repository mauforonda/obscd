# Metodología

Este documento explica cómo se construyen los paquetes de `datos/` desde `mantenimiento/intermedios/obscd_dossier.parquet`.

## Paquetes

- Un paquete tiene una resolución y una unidad. Reúne los cuadros de un tema, un desglose, un sujeto (hecho, víctima o sindicado) y una unidad. Por ejemplo, `denuncias_por_municipio` reúne los cuadros municipales de los nueve departamentos.
- Cada fila conserva `cuadro`, el código OBSCD de origen.
- La unidad no es columna. Está en `x-unidad` de `datapackage.json`.
- `x-definiciones` tiene las notas al pie de la fuente. `x-observaciones` tiene lo que dice el proyecto (correcciones, quiebres, cobertura).

## Regla de derivación

Para cada agregado de la fuente:

1. **Unidad aditiva y suma exacta del detalle publicado** (con o sin factor constante): no se publica. El `readme.md` dice cómo obtenerlo. Ejemplo: los cuadros 13.2 (denuncias por día) son el conteo del año dividido por 365, también en años bisiestos.
2. **Unidad no aditiva** (tasas, densidades, razones): el total se conserva en el mismo paquete con la llave de nivel superior (`00`) y `es_total = true`. No se suma. Excepción: las tasas por categoría del mismo año y territorio tienen un solo denominador; si el total es la suma de las categorías en todos los años, el total se deriva. En `13.1.3.2` el total se conserva: feminicidio e infanticidio usan otra población.
3. **Agregado que no se deriva del detalle**: se publica en un paquete aparte, con sufijo `_nacional` si es un cuadro nacional. No lo sume con el paquete departamental.

La unidad de derivación es el cuadro. Un cuadro nacional que no es la suma exacta del detalle en todas sus filas se publica entero. Cada fila de origen tiene una clase (publicada, derivable, total no aditivo, excluida) y una fórmula. Ver [trazabilidad.md](../mantenimiento/trazabilidad.md).

## Llaves

| Llave | Valores | Notas |
| --- | --- | --- |
| `departamento` | Código INE de 2 dígitos, `01`–`09`; `00` nacional | En los paquetes de capitales, `00` en la fila de total es el conjunto de las 9 capitales y El Alto, no el valor nacional |
| `municipio` | Código INE de 6 dígitos | `dd9999` = "Resto de municipios" del departamento `dd` (código no estándar). Ejemplo: Chuquisaca, `019999` |
| `pais` | ISO 3166-1 alfa-3 | Solo en el comparativo internacional |

- Los códigos son la llave. El pipeline une por código y no compara nombres.
- Los códigos de municipio vienen del catálogo `src/publicacion/insumos/municipios.csv` y del diccionario `src/publicacion/insumos/municipios_obscd.csv` (105 pares, revisión humana). Los homónimos se separan por departamento.
- Un municipio que no aparece en un cuadro municipal no tiene valor cero: está en "Resto de municipios".

## Notas y quiebres de serie

- **Preliminar.** El último año (2025) es preliminar. El metadato `x-preliminar` del `datapackage.json` lista los años preliminares.
- **Población.** Desde la gestión 2024 las tasas por habitantes usan la población proyectada del INE, REV 2025. Antes usaban REV 2020. Hay quiebre de serie en 2024. En `13.1.4.2` la fuente usa REV 2020 y, en 2024, los resultados del censo. Cada paquete por habitantes lo dice en `x-observaciones`.
- **Superficie.** Las densidades usan la superficie en km² del Ministerio de la Presidencia, Viceministerio de Autonomías.
- **Unidad corregida.** `4.1.2.2` dice "En porcentaje", pero son conteos. `13.6.1.1` y `13.7.1.1` dicen "En número" y "En km2", pero son razones. Ver `datos/referencia/unidades`.
- **Sexo indeterminado.** Algunos cuadros departamentales publican "Indeterminado" sin desglose de edad (`sexo` nulo). La hoja nacional (Indeterminado, Indeterminado) es la suma de las dos filas. Algunos cuadros no consideran el sexo indeterminado (nota de la fuente en `3.1.2.6`, `4.1.2.2`, `4.3.2.3`, `5.1.2.5`).
- **Trata de personas.** Las denuncias pueden incluir personas desaparecidas registradas en la Policía Boliviana (nota de la fuente).
- **Comparativo internacional.** UNODC define el homicidio intencional con más delitos que la fuente boliviana. Ver `x-definiciones` de cada paquete.

## Sin doble conteo

- No sume paquetes de sujetos distintos (`_victima`, `_sindicado` y hecho denunciado).
- No sume filas con `es_total = true`.
- No sume un paquete `_nacional` con su paquete departamental.
- No sume valores con unidades distintas.
- En paquetes con dos niveles (`sexo`, `dia_semana`, `grupo_delito`), cada fila es una hoja. Sume por la columna de primer nivel para obtener ese nivel.

## Métricas

- Conteo: suma de la columna de valor (`denuncias`, `tasa_100k`, etc.) de las filas que cumplen el filtro.
- Tasa por 100.000 habitantes: denuncias / población proyectada del INE × 100.000.
- Densidad: denuncias / superficie en km² × k (k = 100 o 1.000).
- Denuncias por día: denuncias del año / 365.
