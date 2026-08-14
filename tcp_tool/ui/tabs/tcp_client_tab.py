"""Pestaña de cliente TCP."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
)

from tcp_tool.ui.tabs.base_tab import BaseConnectionTab
from tcp_tool.workers.tcp_client_worker import TcpClientWorker


class TcpClientTab(BaseConnectionTab):
    """Conexión saliente a un servidor TCP remoto."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: TcpClientWorker | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        form = QFormLayout()
        form.setVerticalSpacing(4)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint
        )
        self._host_edit = QLineEdit("127.0.0.1")
        form.addRow("IP / host:", self._host_edit)
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1, 65535)
        self._port_spin.setValue(5000)
        form.addRow("Puerto:", self._port_spin)
        layout.addLayout(form)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._connect_button = QPushButton("Conectar")
        self._connect_button.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self._connect_button.clicked.connect(self._toggle)
        layout.addWidget(self._connect_button)

        self._status_label = QLabel("Desconectado")
        layout.addWidget(self._status_label)
        layout.addStretch(1)

    def is_active(self) -> bool:
        return self._worker is not None

    def send_data(self, data: bytes) -> None:
        if self._worker is None:
            self.error_message.emit("No hay conexión TCP establecida.")
            return
        if self._worker.send(data):
            self.data_sent.emit(data)

    def shutdown(self) -> None:
        self._stop_worker()

    def _toggle(self) -> None:
        if self._worker is None:
            self._connect()
        else:
            self._stop_worker()

    def _connect(self) -> None:
        host = self._host_edit.text().strip()
        if not host:
            self.error_message.emit("Indica la IP o nombre del host remoto.")
            return
        self._worker = TcpClientWorker(host, self._port_spin.value())
        self._worker.data_received.connect(self.data_received)
        self._worker.connected.connect(self._on_connected)
        self._worker.disconnected.connect(self._on_disconnected)
        self._worker.error_occurred.connect(self._on_error)
        self._set_config_enabled(False)
        self._status_label.setText("Conectando…")
        self._worker.start()

    def _stop_worker(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.stop()
            worker.wait(3000)
            worker.deleteLater()
        self._connect_button.setText("Conectar")
        self._status_label.setText("Desconectado")
        self._set_config_enabled(True)

    def _on_connected(self) -> None:
        self._connect_button.setText("Desconectar")
        endpoint = f"{self._host_edit.text().strip()}:{self._port_spin.value()}"
        self._status_label.setText(f"Conectado a {endpoint}")
        self.info_message.emit(f"Conexión TCP establecida con {endpoint}")

    def _on_disconnected(self) -> None:
        self.info_message.emit("Conexión TCP cerrada.")
        self._stop_worker()

    def _on_error(self, message: str) -> None:
        self.error_message.emit(message)
        self._stop_worker()

    def _set_config_enabled(self, enabled: bool) -> None:
        self._host_edit.setEnabled(enabled)
        self._port_spin.setEnabled(enabled)
