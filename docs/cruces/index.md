# Cruces entre paquetes

Consultas DuckDB que unen paquetes de `datos/` por sus llaves (`departamento`, `municipio`, `pais`, `anio`, `categoria`). Ejecútelas desde la raíz del repositorio. Las pruebas (`tests/test_referencia.py`) ejecutan cada consulta.

Reglas comunes:

- Una por código, no por nombre. Los nombres están en `datos/referencia/territorio` y `datos/referencia/delitos`.
- No sume paquetes con unidades distintas. La unidad de cada paquete está en `x-unidad` y en `datos/referencia/unidades`.
- No sume filas con `es_total = true` con las demás filas.
- No sume un paquete `_nacional` con su paquete departamental.

| Cruce | Paquetes |
| --- | --- |
| [Territorio](territorio.md) | Cualquier paquete con `departamento` o `municipio`, con `referencia/territorio` |
| [Capitales y municipios](capitales_y_municipios.md) | `*/denuncias_por_capital` con `*/denuncias_por_municipio` |
| [Víctima y sindicado](victima_sindicado.md) | `*_victima` con `*_sindicado` del mismo tema y desglose |
| [Conteo y tasa](conteo_y_tasa.md) | Paquete de conteo con el paquete de tasa del mismo tema y desglose |
| [Fuentes externas](externos.md) | Códigos INE, ISO 3166-2:BO, ISO 3166-1 y Wikidata |
