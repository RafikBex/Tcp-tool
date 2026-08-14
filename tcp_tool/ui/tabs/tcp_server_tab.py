"""Pestaña de servidor TCP."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
)

from tcp_tool.ui.tabs.base_tab import BaseConnectionTab
from tcp_tool.workers.tcp_server_worker import TcpServerWorker

_ALL_CLIENTS = "Todos los clientes"


class TcpServerTab(BaseConnectionTab):
    """Servidor TCP con lista de clientes conectados."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: TcpServerWorker | None = None

        grid = QGridLayout(self)
        grid.addWidget(QLabel("IP de escucha:"), 0, 0)
        self._host_edit = QLineEdit("0.0.0.0")
        grid.addWidget(self._host_edit, 0, 1)

        grid.addWidget(QLabel("Puerto:"), 1, 0)
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1, 65535)
        self._port_spin.setValue(5000)
        grid.addWidget(self._port_spin, 1, 1)

        self._listen_button = QPushButton("Escuchar")
        self._listen_button.setFixedWidth(110)
        self._listen_button.clicked.connect(self._toggle)
        grid.addWidget(self._listen_button, 0, 2, 2, 1)

        self._status_label = QLabel("Detenido")
        grid.addWidget(self._status_label, 0, 3, 2, 1)
        grid.setColumnStretch(4, 1)

        grid.addWidget(QLabel("Clientes:"), 2, 0)
        self._clients_list = QListWidget()
        self._clients_list.setMaximumHeight(80)
        grid.addWidget(self._clients_list, 2, 1, 1, 2)

        grid.addWidget(QLabel("Enviar a:"), 3, 0)
        self._target_combo = QComboBox()
        self._target_combo.addItem(_ALL_CLIENTS, None)
        grid.addWidget(self._target_combo, 3, 1)
        self._kick_button = QPushButton("Desconectar cliente")
        self._kick_button.setEnabled(False)
        self._kick_button.clicked.connect(self._kick_selected)
        grid.addWidget(self._kick_button, 3, 2)

    def is_active(self) -> bool:
        return self._worker is not None

    def send_data(self, data: bytes) -> None:
        if self._worker is None:
            self.error_message.emit("El servidor TCP no está en escucha.")
            return
        sent = self._worker.send(data, self._target_combo.currentData())
        if sent > 0:
            self.data_sent.emit(data)
        else:
            self.error_message.emit("No hay clientes conectados a los que enviar.")

    def shutdown(self) -> None:
        self._stop_worker()

    def _toggle(self) -> None:
        if self._worker is None:
            self._start()
        else:
            self._stop_worker()

    def _start(self) -> None:
        host = self._host_edit.text().strip()
        if not host:
            self.error_message.emit("Indica la IP de escucha (0.0.0.0 para todas).")
            return
        self._worker = TcpServerWorker(host, self._port_spin.value())
        self._worker.data_received.connect(self._on_client_data)
        self._worker.client_connected.connect(self._on_client_connected)
        self._worker.client_disconnected.connect(self._on_client_disconnected)
        self._worker.started.connect(self._on_started)
        self._worker.stopped.connect(self._on_stopped)
        self._worker.error_occurred.connect(self._on_error)
        self._set_config_enabled(False)
        self._status_label.setText("Iniciando…")
        self._worker.start()

    def _stop_worker(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.stop()
            worker.wait(3000)
            worker.deleteLater()
        self._clients_list.clear()
        self._target_combo.clear()
        self._target_combo.addItem(_ALL_CLIENTS, None)
        self._kick_button.setEnabled(False)
        self._listen_button.setText("Escuchar")
        self._status_label.setText("Detenido")
        self._set_config_enabled(True)

    def _on_started(self) -> None:
        endpoint = f"{self._host_edit.text().strip()}:{self._port_spin.value()}"
        self._listen_button.setText("Detener")
        self._status_label.setText(f"Escuchando en {endpoint}")
        self.info_message.emit(f"Servidor TCP escuchando en {endpoint}")

    def _on_stopped(self) -> None:
        self.info_message.emit("Servidor TCP detenido.")
        self._stop_worker()

    def _on_error(self, message: str) -> None:
        self.error_message.emit(message)
        self._stop_worker()

    def _on_client_data(self, _client: str, data: bytes) -> None:
        self.data_received.emit(data)

    def _on_client_connected(self, client: str) -> None:
        self._clients_list.addItem(client)
        self._target_combo.addItem(client, client)
        self._kick_button.setEnabled(True)
        self.info_message.emit(f"Cliente conectado: {client}")

    def _on_client_disconnected(self, client: str) -> None:
        for row in range(self._clients_list.count()):
            if self._clients_list.item(row).text() == client:
                self._clients_list.takeItem(row)
                break
        index = self._target_combo.findText(client)
        if index >= 0:
            self._target_combo.removeItem(index)
        if self._target_combo.count() <= 1:
            self._kick_button.setEnabled(False)
        self.info_message.emit(f"Cliente desconectado: {client}")

    def _kick_selected(self) -> None:
        item = self._clients_list.currentItem()
        if item is not None and self._worker is not None:
            self._worker.disconnect_client(item.text())

    def _set_config_enabled(self, enabled: bool) -> None:
        self._host_edit.setEnabled(enabled)
        self._port_spin.setEnabled(enabled)
