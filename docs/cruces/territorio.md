# Cruce con territorio

`datos/referencia/territorio` tiene una fila por municipio, con las columnas del departamento. Use la llave `municipio` para los paquetes municipales y `departamento` (con `SELECT DISTINCT`) para los departamentales. El código `00` (nacional) no tiene fila en `territorio`.

## Paquete municipal con nombre de departamento y código ISO

```sql
SELECT t.departamento_iso, t.departamento_nombre, p.municipio, t.municipio_nombre, p.anio, p.denuncias
FROM 'datos/apartados/delitos_contra_la_propiedad/denuncias_por_municipio/dataset.parquet' p
JOIN 'datos/referencia/territorio/dataset.parquet' t USING (municipio)
WHERE p.anio = 2024
ORDER BY p.denuncias DESC
LIMIT 10;
```

## Paquete departamental con nombre de departamento

```sql
WITH departamentos AS (
  SELECT DISTINCT departamento, departamento_nombre, departamento_iso
  FROM 'datos/referencia/territorio/dataset.parquet'
)
SELECT d.departamento_nombre, p.anio, p.denuncias
FROM 'datos/apartados/alta_connotacion_social/denuncias_por_departamento/dataset.parquet' p
JOIN departamentos d USING (departamento)
ORDER BY p.anio, d.departamento_nombre;
```

## Municipios que la fuente no nombra

Un municipio sin `municipio_obscd` no aparece en ningún cuadro con nombre. Su valor está dentro de la fila `dd9999` ("Resto de municipios") del departamento, si el cuadro la tiene.

```sql
SELECT departamento_nombre, count(*) AS municipios_sin_nombre_en_la_fuente
FROM 'datos/referencia/territorio/dataset.parquet'
WHERE municipio_obscd IS NULL AND NOT es_resto
GROUP BY ALL
ORDER BY ALL;
```
