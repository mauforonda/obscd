# Capitales y municipios

Los paquetes `*/denuncias_por_capital` tienen las 9 capitales de departamento y El Alto, con el código INE de municipio. Los paquetes `*/denuncias_por_municipio` usan el mismo código. Por eso se unen por `municipio` y `anio`.

## Proporción de delitos contra la propiedad en los delitos de alta connotación social, por capital

```sql
WITH alta AS (
  SELECT municipio, municipio_nombre, anio, denuncias AS alta_connotacion
  FROM 'datos/apartados/alta_connotacion_social/denuncias_por_capital/dataset.parquet'
),
propiedad AS (
  SELECT municipio, anio, denuncias AS propiedad
  FROM 'datos/apartados/delitos_contra_la_propiedad/denuncias_por_municipio/dataset.parquet'
)
SELECT alta.municipio_nombre, alta.anio, alta.alta_connotacion, propiedad.propiedad,
       round(100.0 * propiedad.propiedad / nullif(alta.alta_connotacion, 0), 1) AS pct_propiedad
FROM alta JOIN propiedad USING (municipio, anio)
ORDER BY alta.anio, alta.municipio_nombre;
```

Observaciones:

- El apartado 09 no publica municipios de Chuquisaca. Sucre (010101) no está en el resultado.
- El cuadro de capitales `2.1.3` no es la suma de los temas 03 a 11 en 6 capitales en 2025. Lo dice `x-observaciones` del paquete.
- Para marcar las capitales, use `es_capital` de `datos/referencia/territorio`. El Alto (020105) no es capital.
