# Víctima y sindicado

Los paquetes con sufijo `_victima` y `_sindicado` del mismo tema y desglose tienen las mismas llaves. No los sume: cuentan personas distintas de las mismas denuncias.

## Sexo y grupo de edad en violencia familiar, nacional

La fila (nulo, Indeterminado) es sexo indeterminado sin desglose de edad. `coalesce(sexo, 'Indeterminado')` la junta con (Indeterminado, Indeterminado).

```sql
WITH v AS (
  SELECT anio, coalesce(sexo, 'Indeterminado') AS sexo, grupo_edad AS edad, sum(denuncias) AS victimas
  FROM 'datos/apartados/violencia_familiar/denuncias_por_sexo_y_edad_victima/dataset.parquet'
  GROUP BY ALL
),
s AS (
  SELECT anio, coalesce(sexo, 'Indeterminado') AS sexo, grupo_edad AS edad, sum(denuncias) AS sindicados
  FROM 'datos/apartados/violencia_familiar/denuncias_por_sexo_y_edad_sindicado/dataset.parquet'
  GROUP BY ALL
)
SELECT anio, sexo, edad, victimas, sindicados
FROM v FULL JOIN s USING (anio, sexo, edad)
WHERE anio = 2024
ORDER BY sexo, edad;
```

## Temperancia de la víctima y del sindicado

```sql
SELECT anio, temperancia, v.denuncias AS victimas, s.denuncias AS sindicados
FROM (SELECT anio, temperancia, sum(denuncias) AS denuncias
      FROM 'datos/apartados/violencia_familiar/denuncias_por_temperancia_victima/dataset.parquet' GROUP BY ALL) v
JOIN (SELECT anio, temperancia, sum(denuncias) AS denuncias
      FROM 'datos/apartados/violencia_familiar/denuncias_por_temperancia_sindicado/dataset.parquet' GROUP BY ALL) s
USING (anio, temperancia)
ORDER BY anio, temperancia;
```
