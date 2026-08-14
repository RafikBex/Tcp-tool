"""Pestaña UDP."""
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
from tcp_tool.workers.udp_worker import UdpWorker


class UdpTab(BaseConnectionTab):
    """Socket UDP: escucha en un puerto local y envía a un destino remoto."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: UdpWorker | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        form = QFormLayout()
        form.setVerticalSpacing(4)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint
        )
        self._remote_host_edit = QLineEdit("127.0.0.1")
        form.addRow("IP remota:", self._remote_host_edit)
        self._remote_port_spin = QSpinBox()
        self._remote_port_spin.setRange(1, 65535)
        self._remote_port_spin.setValue(5000)
        form.addRow("Puerto remoto:", self._remote_port_spin)
        self._local_port_spin = QSpinBox()
        self._local_port_spin.setRange(1, 65535)
        self._local_port_spin.setValue(5001)
        form.addRow("Puerto local:", self._local_port_spin)
        layout.addLayout(form)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self._listen_button = QPushButton("Escuchar")
        self._listen_button.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self._listen_button.clicked.connect(self._toggle)
        layout.addWidget(self._listen_button)

        self._status_label = QLabel("Cerrado")
        layout.addWidget(self._status_label)
        layout.addStretch(1)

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
