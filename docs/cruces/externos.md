# Fuentes externas

Claves para unir los paquetes con datos de otras fuentes (INE, censo, encuestas, UNODC).

| Llave del paquete | Código | Equivalencias en `datos/referencia/territorio` |
| --- | --- | --- |
| `departamento` | INE, 2 dígitos (`01`–`09`; `00` nacional) | `departamento_iso` (ISO 3166-2:BO, por ejemplo `BO-H`), `departamento_uri` (Wikidata) |
| `municipio` | INE, 6 dígitos (`dd9999` = "Resto de municipios", no estándar) | `municipio_nombre` |
| `pais` | ISO 3166-1 alfa-3 (`BOL`, `ARG`…) | Solo en `comparativo_internacional` |

Reglas:

- El código INE de municipio de una fuente externa puede tener 5 dígitos (sin el cero inicial). Complete a 6 dígitos con `lpad(codigo, 6, '0')`.
- Las filas `dd9999` no tienen equivalente externo. Para comparar con un total departamental externo, sume todas las filas del departamento.
- Las categorías de sexo son `Hombres`, `Mujeres` e `Indeterminado` (ISO 5218: 1, 2 y 0).

## Tabla de equivalencias de departamento

```sql
SELECT DISTINCT departamento AS ine, departamento_iso AS iso_3166_2, departamento_nombre, departamento_uri AS wikidata
FROM 'datos/referencia/territorio/dataset.parquet'
ORDER BY ine;
```
