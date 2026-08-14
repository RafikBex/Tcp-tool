"""Pestaña de puerto serie."""
from __future__ import annotations

import serial
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)
from serial.tools import list_ports

from tcp_tool.ui.tabs.base_tab import BaseConnectionTab
from tcp_tool.workers.serial_worker import SerialWorker

_BAUDRATES = [
    "1200", "2400", "4800", "9600", "19200", "38400",
    "57600", "115200", "230400", "460800", "921600",
]
_PARITIES = {
    "Ninguna": serial.PARITY_NONE,
    "Par": serial.PARITY_EVEN,
    "Impar": serial.PARITY_ODD,
    "Marca": serial.PARITY_MARK,
    "Espacio": serial.PARITY_SPACE,
}
_DATA_BITS = {"8": serial.EIGHTBITS, "7": serial.SEVENBITS,
              "6": serial.SIXBITS, "5": serial.FIVEBITS}
_STOP_BITS = {"1": serial.STOPBITS_ONE, "1.5": serial.STOPBITS_ONE_POINT_FIVE,
              "2": serial.STOPBITS_TWO}
_FLOW = {"Ninguno": (False, False), "RTS/CTS": (True, False),
         "XON/XOFF": (False, True)}


class SerialTab(BaseConnectionTab):
    """Configuración y apertura de un puerto serie."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: SerialWorker | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        form = QFormLayout()
        form.setVerticalSpacing(4)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint
        )

        port_row = QHBoxLayout()
        port_row.setSpacing(4)
        self._port_combo = QComboBox()
        port_row.addWidget(self._port_combo)
        self._refresh_button = QPushButton("Actualizar")
        self._refresh_button.clicked.connect(self._refresh_ports)
        port_row.addWidget(self._refresh_button)
        form.addRow("Puerto:", port_row)

        self._baud_combo = QComboBox()
        self._baud_combo.setEditable(True)
        self._baud_combo.addItems(_BAUDRATES)
        self._baud_combo.setCurrentText("9600")
        form.addRow("Baudios:", self._baud_combo)

        self._data_bits_combo = QComboBox()
        self._data_bits_combo.addItems(_DATA_BITS.keys())
        form.addRow("Bits de datos:", self._data_bits_combo)

        self._parity_combo = QComboBox()
        self._parity_combo.addItems(_PARITIES.keys())
        form.addRow("Paridad:", self._parity_combo)

        self._stop_bits_combo = QComboBox()
        self._stop_bits_combo.addItems(_STOP_BITS.keys())
        form.addRow("Bits de parada:", self._stop_bits_combo)

        self._flow_combo = QComboBox()
        self._flow_combo.addItems(_FLOW.keys())
        form.addRow("Control de flujo:", self._flow_combo)
        layout.addLayout(form)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        signals = QHBoxLayout()
        signals.setSpacing(4)
        self._dtr_check = QCheckBox("DTR")
        self._rts_check = QCheckBox("RTS")
        signals.addWidget(self._dtr_check)
        signals.addWidget(self._rts_check)
        layout.addLayout(signals)

        self._open_button = QPushButton("Abrir")
        self._open_button.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self._open_button.clicked.connect(self._toggle)
        layout.addWidget(self._open_button)

        self._status_label = QLabel("Cerrado")
        layout.addWidget(self._status_label)
        layout.addStretch(1)

        self._refresh_ports()

    def is_active(self) -> bool:
        return self._worker is not None

    def send_data(self, data: bytes) -> None:
        if self._worker is None:
            self.error_message.emit("El puerto serie no está abierto.")
            return
        written = self._worker.send(data)
        if written > 0:
            self.data_sent.emit(data)
        else:
            self.error_message.emit("No se pudieron enviar los datos por el puerto serie.")

    def shutdown(self) -> None:
        self._stop_worker()

    def _refresh_ports(self) -> None:
        self._port_combo.clear()
        ports = list_ports.comports()
        for port in ports:
            self._port_combo.addItem(f"{port.device} — {port.description}", port.device)
        if not ports:
            self._port_combo.addItem("(sin puertos disponibles)", None)

    def _toggle(self) -> None:
        if self._worker is None:
            self._open()
        else:
            self._stop_worker()

    def _open(self) -> None:
        device = self._port_combo.currentData()
        if not device:
            self.error_message.emit("No hay ningún puerto serie seleccionado.")
            return
        try:
            baudrate = int(self._baud_combo.currentText())
        except ValueError:
            self.error_message.emit("La velocidad en baudios no es válida.")
            return
        rtscts, xonxoff = _FLOW[self._flow_combo.currentText()]
        self._worker = SerialWorker(
            port=device,
            baudrate=baudrate,
            bytesize=_DATA_BITS[self._data_bits_combo.currentText()],
            parity=_PARITIES[self._parity_combo.currentText()],
            stopbits=_STOP_BITS[self._stop_bits_combo.currentText()],
            xonxoff=xonxoff,
            rtscts=rtscts,
            dtr=self._dtr_check.isChecked(),
            rts=self._rts_check.isChecked(),
        )
        self._worker.data_received.connect(self.data_received)
        self._worker.opened.connect(self._on_opened)
        self._worker.closed.connect(self._on_closed)
        self._worker.error_occurred.connect(self.error_message)
        self._set_config_enabled(False)
        self._status_label.setText("Abriendo…")
        self._worker.start()

    def _stop_worker(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.stop()
            worker.wait(3000)
            worker.deleteLater()
        self._open_button.setText("Abrir")
        self._status_label.setText("Cerrado")
        self._set_config_enabled(True)

    def _on_opened(self) -> None:
        self._open_button.setText("Cerrar")
        self._status_label.setText(
            f"Abierto: {self._port_combo.currentData()} @ {self._baud_combo.currentText()}"
        )
        self.info_message.emit(f"Puerto serie abierto: {self._port_combo.currentData()}")

    def _on_closed(self) -> None:
        self.info_message.emit("Puerto serie cerrado.")
        self._stop_worker()

    def _set_config_enabled(self, enabled: bool) -> None:
        for widget in (
            self._port_combo, self._refresh_button, self._baud_combo,
            self._data_bits_combo, self._parity_combo, self._stop_bits_combo,
            self._flow_combo, self._dtr_check, self._rts_check,
        ):
            widget.setEnabled(enabled)
