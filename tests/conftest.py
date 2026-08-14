"""Configuración de pytest: Qt en modo offscreen para tests sin pantalla."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import time

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qapp():
    """QApplication de sesión, necesaria para usar señales y widgets."""
    app = QApplication.instance() or QApplication([])
    yield app


def wait_until(predicate, timeout: float = 3.0) -> bool:
    """Espera a que ``predicate()`` sea True procesando eventos de Qt.

    Se usa en lugar de ``QSignalSpy.wait()`` porque ese método no libera el
    GIL en PySide6 y los hilos de los workers no pueden emitir señales.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        QCoreApplication.processEvents()
        if predicate():
            return True
        time.sleep(0.01)  # cede el GIL a los hilos de los workers
    return predicate()
