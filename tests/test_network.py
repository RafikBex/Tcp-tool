"""Tests de integración de los workers TCP/UDP sobre loopback (127.0.0.1)."""
import socket

import pytest
from PySide6.QtTest import QSignalSpy

from tcp_tool.workers.tcp_client_worker import TcpClientWorker
from tcp_tool.workers.tcp_server_worker import TcpServerWorker
from tcp_tool.workers.udp_worker import UdpWorker
from tests.conftest import wait_until


def _free_port(socktype: int = socket.SOCK_STREAM) -> int:
    """Devuelve un puerto libre. Hay que sondear con el mismo tipo de socket:
    los espacios de puertos TCP y UDP son independientes."""
    with socket.socket(socket.AF_INET, socktype) as sock:
        sock.bind(("0.0.0.0", 0))
        return sock.getsockname()[1]


@pytest.fixture
def tcp_pair(qapp):
    """Servidor TCP en marcha + cliente conectado; se detienen siempre."""
    port = _free_port()
    server = TcpServerWorker("127.0.0.1", port)
    client = None
    try:
        started = QSignalSpy(server.listening)
        server.start()
        assert wait_until(lambda: started.count() > 0), "el servidor no arrancó"

        client = TcpClientWorker("127.0.0.1", port)
        connected = QSignalSpy(client.connected)
        registered = QSignalSpy(server.client_connected)
        client.start()
        assert wait_until(lambda: connected.count() > 0), "el cliente no conectó"
        # El handshake TCP termina antes de que el servidor registre al cliente;
        # sin esta espera, send() podría ejecutarse con la lista vacía (race).
        assert wait_until(lambda: registered.count() > 0), \
            "el servidor no registró al cliente"

        yield server, client
    finally:
        if client is not None:
            client.stop()
        server.stop()
        if client is not None:
            client.wait(3000)
        server.wait(3000)


def test_tcp_cliente_a_servidor(tcp_pair):
    server, client = tcp_pair
    spy = QSignalSpy(server.data_received)
    assert client.send(b"hola")
    assert wait_until(lambda: spy.count() > 0)
    assert bytes(spy.at(0)[1]) == b"hola"


def test_tcp_servidor_a_cliente(tcp_pair):
    server, client = tcp_pair
    spy = QSignalSpy(client.data_received)
    assert server.send(b"respuesta") == 1
    assert wait_until(lambda: spy.count() > 0)
    assert bytes(spy.at(0)[0]) == b"respuesta"


def test_tcp_desconexion_cliente_notifica(tcp_pair):
    server, client = tcp_pair
    spy = QSignalSpy(server.client_disconnected)
    client.stop()
    client.wait(3000)
    assert wait_until(lambda: spy.count() > 0)


def test_udp_loopback(qapp):
    port = _free_port(socket.SOCK_DGRAM)
    worker = UdpWorker("0.0.0.0", port)
    started = QSignalSpy(worker.started)
    worker.start()
    try:
        assert wait_until(lambda: started.count() > 0), "el socket UDP no arrancó"

        spy = QSignalSpy(worker.data_received)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as ext:
            ext.sendto(b"ping", ("127.0.0.1", port))
        assert wait_until(lambda: spy.count() > 0)
        assert bytes(spy.at(0)[2]) == b"ping"

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as ext:
            ext.bind(("127.0.0.1", 0))
            ext.settimeout(3)
            assert worker.send(b"pong", "127.0.0.1", ext.getsockname()[1])
            data, _ = ext.recvfrom(1024)
        assert data == b"pong"
    finally:
        worker.stop()
        worker.wait(3000)
