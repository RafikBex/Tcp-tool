"""Worker de servidor TCP ejecutado en un QThread (select, múltiples clientes)."""
from __future__ import annotations

import select
import socket
import threading

from PySide6.QtCore import QThread, Signal


class TcpServerWorker(QThread):
    """Escucha conexiones TCP entrantes y emite los datos recibidos de cada cliente."""

    data_received = Signal(str, bytes)  # "ip:puerto" del cliente, datos
    client_connected = Signal(str)
    client_disconnected = Signal(str)
    listening = Signal()  # evita colisión con QThread.started
    stopped = Signal()
    error_occurred = Signal(str)

    def __init__(self, host: str, port: int, parent=None) -> None:
        super().__init__(parent)
        self._host = host
        self._port = port
        self._server: socket.socket | None = None
        self._clients: dict[socket.socket, str] = {}
        self._running = False
        self._lock = threading.Lock()

    def run(self) -> None:
        srv: socket.socket | None = None
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((self._host, self._port))
            srv.listen(8)
            srv.setblocking(False)
        except OSError as exc:
            self.error_occurred.emit(
                f"No se pudo iniciar el servidor en {self._host}:{self._port}: {exc}"
            )
            if srv is not None:
                srv.close()
            return

        self._server = srv
        self._running = True
        self.listening.emit()

        while self._running:
            with self._lock:
                sockets = [srv, *self._clients.keys()]
            try:
                readable, _, _ = select.select(sockets, [], [], 0.2)
            except (OSError, ValueError):
                break
            for sock in readable:
                if sock is srv:
                    self._accept_client(srv)
                else:
                    self._read_client(sock)

        with self._lock:
            clients = list(self._clients)
            self._clients.clear()
        for client in clients:
            try:
                client.close()
            except OSError:
                pass
        srv.close()
        self._server = None
        self.stopped.emit()

    def _accept_client(self, srv: socket.socket) -> None:
        try:
            conn, addr = srv.accept()
            conn.setblocking(False)
        except OSError:
            return
        key = f"{addr[0]}:{addr[1]}"
        with self._lock:
            self._clients[conn] = key
        self.client_connected.emit(key)

    def _read_client(self, sock: socket.socket) -> None:
        try:
            data = sock.recv(4096)
        except OSError:
            data = b""
        if data:
            with self._lock:
                key = self._clients.get(sock, "?")
            self.data_received.emit(key, data)
        else:  # recv vacío o error: el cliente se desconectó
            self._drop_client(sock)

    def _drop_client(self, sock: socket.socket) -> None:
        with self._lock:
            key = self._clients.pop(sock, None)
        try:
            sock.close()
        except OSError:
            pass
        if key is not None:
            self.client_disconnected.emit(key)

    def send(self, data: bytes, target: str | None = None) -> int:
        """Envía bytes a un cliente concreto o a todos (target=None).

        Devuelve el número de clientes a los que se envió correctamente.
        """
        with self._lock:
            items = list(self._clients.items())
        sent = 0
        for sock, key in items:
            if target is not None and key != target:
                continue
            try:
                sock.sendall(data)
                sent += 1
            except OSError:
                self._drop_client(sock)
        return sent

    def disconnect_client(self, key: str) -> None:
        """Cierra la conexión del cliente identificado por ``"ip:puerto"``."""
        with self._lock:
            sock = next((s for s, k in self._clients.items() if k == key), None)
        if sock is not None:
            self._drop_client(sock)

    def stop(self) -> None:
        self._running = False
