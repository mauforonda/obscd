# Conteo y tasa

Un paquete de conteo (`denuncias_por_*`) y un paquete de tasa (`tasa_100k_por_*`) del mismo tema y desglose se unen por la llave y `anio`. El cociente da la población implícita del denominador.

## Población implícita por departamento (delitos de alta connotación social)

```sql
SELECT c.departamento, c.anio, c.denuncias, t.tasa_100k,
       round(c.denuncias / t.tasa_100k * 100000) AS poblacion_implicita
FROM 'datos/apartados/alta_connotacion_social/denuncias_por_departamento/dataset.parquet' c
JOIN 'datos/apartados/alta_connotacion_social/tasa_100k_por_departamento/dataset.parquet' t
  USING (departamento, anio)
ORDER BY c.departamento, c.anio;
```

Observaciones:

- Desde 2024 la tasa usa la población proyectada del INE, REV 2025 (quiebre de serie). La población implícita cambia en 2024 por esa razón.
- La tasa nacional es la fila `es_total = true` (`departamento = '00'`) del paquete de tasa. No es la suma ni el promedio de las tasas departamentales.
- Las densidades (`densidad_100km2_por_*`) se unen de la misma forma. El cociente da la superficie implícita.
