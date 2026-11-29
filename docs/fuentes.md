# Fuentes

Este documento se genera automáticamente. No lo edite a mano. Fecha de generación: 2026-11-28T00:00:00Z.

## Origen

- Publicación: E-Dossier de Seguridad Ciudadana del Observatorio Boliviano de Seguridad Ciudadana y Lucha Contra las Drogas (OBSCD), Ministerio de Gobierno. https://obscd.mingobierno.gob.bo/node/350
- Archivos: 556 libros Excel (`.xlsx`), uno por cuadro. Estado de la descarga: ok = 556. Tamaño total: 85.0 MB.
- Manifest: `src/extraccion/descarga/download_manifest.json` (URL, ruta local, bytes y sha256 de cada archivo). Inventario de enlaces: `src/extraccion/descarga/catalog.csv` y `src/extraccion/descarga/catalog.json`.
- Los Excel (`src/extraccion/descarga/raw/`) no se versionan. El manifest no registra la fecha de descarga; la extracción (`mantenimiento/intermedios/`) es del 2026-11-27.

## Fuente de los datos por cuadro

| Fuente | Elaboración | Cuadros |
| --- | --- | ---: |
| Policía Boliviana. | OBSCD. | 551 |
| UNODC. | OBSCD. | 5 |

Los cuadros 1.1.1 a 1.1.5 (comparativo internacional) vienen de UNODC. Sus notas dicen que son los datos más actualizados disponibles de UNODC.

## Archivos por apartado del portal

| Apartado | Archivos |
| --- | ---: |
| 01 Comparativo Internacional | 5 |
| 02 Alta connotación social | 3 |
| 03 Delitos en Violencia Familiar | 93 |
| 04 Delitos contra la vida | 69 |
| 05 Delitos contra la libertad sexual | 64 |
| 06 Delitos de trata y tráfico de personas | 52 |
| 07 Delitos contra la libertad | 62 |
| 08 Delitos contra las personas | 62 |
| 09 Delitos contra la propiedad | 47 |
| 10 Delitos de armas de fuego | 23 |
| 11 Avasallamientos | 12 |
| 12 Otros delitos contemplados en el código penal y otras leyes | 13 |
| 13 Indicadores | 51 |

## Otras fuentes del proyecto

- Catálogo de municipios (`src/publicacion/insumos/municipios.csv`): códigos de municipio de 6 dígitos. Diccionario de municipios con códigos basados en el censo de población y vivienda 2024 del INE. Se usa en `datos/referencia/territorio`.
- Diccionario de municipios OBSCD: `src/publicacion/insumos/municipios_obscd.csv` (105 pares; 11 códigos confirmados por el usuario).
- Wikidata: entidades de departamentos, países y delitos (`mantenimiento/intermedios/dimensiones/`).
