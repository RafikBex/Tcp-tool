"""Creación de la QApplication y arranque de la ventana principal."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from tcp_tool.ui.main_window import MainWindow


def run_app(argv: list[str] | None = None) -> int:
    """Inicializa Qt, muestra la ventana principal y entra en el bucle de eventos."""
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("TCP Tool")
    app.setOrganizationName("tcp-tool")
    window = MainWindow()
    window.show()
    return app.exec()
