"""Pestaña UDP."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
)

from tcp_tool.ui.tabs.base_tab import BaseConnectionTab
from tcp_tool.workers.udp_worker import UdpWorker


class UdpTab(BaseConnectionTab):
    """Socket UDP: escucha en un puerto local y envía a un destino remoto."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: UdpWorker | None = None

        grid = QGridLayout(self)
        grid.addWidget(QLabel("IP remota:"), 0, 0)
        self._remote_host_edit = QLineEdit("127.0.0.1")
        grid.addWidget(self._remote_host_edit, 0, 1)

        grid.addWidget(QLabel("Puerto remoto:"), 1, 0)
        self._remote_port_spin = QSpinBox()
        self._remote_port_spin.setRange(1, 65535)
        self._remote_port_spin.setValue(5000)
        grid.addWidget(self._remote_port_spin, 1, 1)

        grid.addWidget(QLabel("Puerto local:"), 2, 0)
        self._local_port_spin = QSpinBox()
        self._local_port_spin.setRange(1, 65535)
        self._local_port_spin.setValue(5001)
        grid.addWidget(self._local_port_spin, 2, 1)

        self._listen_button = QPushButton("Escuchar")
        self._listen_button.setFixedWidth(110)
        self._listen_button.clicked.connect(self._toggle)
        grid.addWidget(self._listen_button, 0, 2, 2, 1)

        self._status_label = QLabel("Cerrado")
        grid.addWidget(self._status_label, 0, 3, 2, 1)
        grid.setColumnStretch(4, 1)

    def is_active(self) -> bool:
        return self._worker is not None

    def send_data(self, data: bytes) -> None:
        if self._worker is None:
            self.error_message.emit("El socket UDP no está abierto.")
            return
        host = self._remote_host_edit.text().strip()
        if not host:
            self.error_message.emit("Indica la IP remota de destino.")
            return
        if self._worker.send(data, host, self._remote_port_spin.value()):
            self.data_sent.emit(data)

    def shutdown(self) -> None:
        self._stop_worker()

    def _toggle(self) -> None:
        if self._worker is None:
            self._open()
        else:
            self._stop_worker()

    def _open(self) -> None:
        self._worker = UdpWorker("0.0.0.0", self._local_port_spin.value())
        self._worker.data_received.connect(self._on_data)
        self._worker.started.connect(self._on_started)
        self._worker.stopped.connect(self._on_stopped)
        self._worker.error_occurred.connect(self._on_error)
        self._local_port_spin.setEnabled(False)
        self._status_label.setText("Abriendo…")
        self._worker.start()

    def _stop_worker(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.stop()
            worker.wait(3000)
            worker.deleteLater()
        self._listen_button.setText("Escuchar")
        self._status_label.setText("Cerrado")
        self._local_port_spin.setEnabled(True)

    def _on_started(self) -> None:
        self._listen_button.setText("Cerrar")
        port = self._local_port_spin.value()
        self._status_label.setText(f"Escuchando UDP en puerto {port}")
        self.info_message.emit(f"Socket UDP escuchando en el puerto {port}")

    def _on_stopped(self) -> None:
        self.info_message.emit("Socket UDP cerrado.")
        self._stop_worker()

    def _on_error(self, message: str) -> None:
        self.error_message.emit(message)
        self._stop_worker()

    def _on_data(self, host: str, port: int, data: bytes) -> None:
        self.data_received.emit(data)
