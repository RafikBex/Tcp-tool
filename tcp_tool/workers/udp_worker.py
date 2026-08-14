"""Worker UDP ejecutado en un QThread."""
from __future__ import annotations

import socket
import threading

from PySide6.QtCore import QThread, Signal


class UdpWorker(QThread):
    """Escucha datagramas UDP en un puerto local y permite enviar a un destino."""

    data_received = Signal(str, int, bytes)  # ip origen, puerto origen, datos
    started = Signal()
    stopped = Signal()
    error_occurred = Signal(str)

    def __init__(self, bind_ip: str, local_port: int, parent=None) -> None:
        super().__init__(parent)
        self._bind_ip = bind_ip
        self._local_port = local_port
        self._sock: socket.socket | None = None
        self._running = False
        self._lock = threading.Lock()

    def run(self) -> None:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((self._bind_ip, self._local_port))
            sock.settimeout(0.2)  # permite atender a stop()
        except OSError as exc:
            self.error_occurred.emit(
                f"No se pudo abrir el socket UDP en el puerto {self._local_port}: {exc}"
            )
            return

        with self._lock:
            self._sock = sock
        self._running = True
        self.started.emit()

        while self._running:
            try:
                data, addr = sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            self.data_received.emit(addr[0], addr[1], data)

        try:
            sock.close()
        except OSError:
            pass
        with self._lock:
            self._sock = None
        self.stopped.emit()

    def send(self, data: bytes, host: str, port: int) -> bool:
        """Envía un datagrama a ``host:port``. Devuelve True si se envió."""
        with self._lock:
            sock = self._sock
        if sock is None:
            return False
        try:
            sock.sendto(data, (host, port))
            return True
        except OSError as exc:
            self.error_occurred.emit(f"Error al enviar UDP: {exc}")
            return False

    def stop(self) -> None:
        self._running = False
