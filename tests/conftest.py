"""Fixtures compartidos. La construcción de los paquetes de temas tarda unos segundos: se hace una vez por sesión."""

from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def temas():
    """Paquetes y clasificación de filas de los apartados 02–12 y 13.1–13.3, calculados desde mantenimiento/intermedios."""
    from publicacion.temas import clasificacion, construir_temas

    resultado = construir_temas(escribir=False)
    resultado["clasificacion"] = clasificacion(resultado)
    return resultado
