"""Interfaz común de las pestañas de conexión."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget


class BaseConnectionTab(QWidget):
    """Contrato que cumplen todas las pestañas de conexión.

    La ventana principal enruta los datos del panel terminal a la pestaña
    activa a través de ``send_data`` y escucha estas señales:

    * ``data_received(bytes)``: datos entrantes a mostrar en el terminal.
    * ``data_sent(bytes)``: datos realmente enviados (para eco y contador TX).
    * ``info_message(str)``: mensajes de estado a mostrar en el terminal.
    * ``error_message(str)``: errores a mostrar en el terminal.
    """

    data_received = Signal(bytes)
    data_sent = Signal(bytes)
    info_message = Signal(str)
    error_message = Signal(str)

    def is_active(self) -> bool:
        """True si la pestaña tiene una conexión/escucha operativa."""
        raise NotImplementedError

    def send_data(self, data: bytes) -> None:
        """Envía bytes a través de la conexión de la pestaña."""
        raise NotImplementedError

    def shutdown(self) -> None:
        """Detiene los hilos de la pestaña (al cerrar la aplicación)."""
