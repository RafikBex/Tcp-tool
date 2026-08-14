"""Worker de cliente TCP ejecutado en un QThread."""
from __future__ import annotations

import socket
import threading

from PySide6.QtCore import QThread, Signal


class TcpClientWorker(QThread):
    """Conecta con un servidor TCP y emite los datos recibidos."""

    data_received = Signal(bytes)
    connected = Signal()
    disconnected = Signal()
    error_occurred = Signal(str)

    def __init__(self, host: str, port: int, parent=None) -> None:
        super().__init__(parent)
        self._host = host
        self._port = port
        self._sock: socket.socket | None = None
        self._running = False
        self._lock = threading.Lock()

    def run(self) -> None:
        try:
            sock = socket.create_connection((self._host, self._port), timeout=5.0)
            sock.settimeout(0.2)  # permite atender a stop()
        except OSError as exc:
            self.error_occurred.emit(
                f"No se pudo conectar con {self._host}:{self._port}: {exc}"
            )
            return

        with self._lock:
            self._sock = sock
        self._running = True
        self.connected.emit()

        while self._running:
            try:
                data = sock.recv(4096)
            except socket.timeout:
                continue
            except OSError:
                break
            if not data:  # el servidor cerró la conexión
                break
            self.data_received.emit(data)

        try:
            sock.close()
        except OSError:
            pass
        with self._lock:
            self._sock = None
        self.disconnected.emit()

    def send(self, data: bytes) -> bool:
        """Envía bytes al servidor. Devuelve True si se enviaron correctamente."""
        with self._lock:
            sock = self._sock
        if sock is None:
            return False
        try:
            sock.sendall(data)
            return True
        except OSError as exc:
            self.error_occurred.emit(f"Error al enviar: {exc}")
            return False

    def stop(self) -> None:
        self._running = False
