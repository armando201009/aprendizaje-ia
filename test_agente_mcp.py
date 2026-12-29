import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))

from agente_mcp import requiere_autorizacion


@pytest.mark.parametrize(
    "nombre",
    ["consultar_existencias", "productos_por_agotarse", "ventas_por_sucursal", "leer_notas"],
)
def test_lectura_no_pide_autorizacion(nombre):
    assert requiere_autorizacion(nombre) is False


@pytest.mark.parametrize(
    "nombre",
    [
        "registrar_nota",        # escritura conocida
        "borrar_todo",           # herramienta desconocida: fail-closed
        "",                      # nombre vacío: fail-closed
        "VENTAS_POR_SUCURSAL",   # mayúsculas no cuentan como lectura
    ],
)
def test_escritura_y_desconocidas_piden_autorizacion(nombre):
    assert requiere_autorizacion(nombre) is True


def test_generar_reporte_requiere_autorizacion():
    assert requiere_autorizacion("generar_reporte") is True
