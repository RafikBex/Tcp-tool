"""Panel terminal compartido: datos recibidos, contadores y filas de envío."""
from __future__ import annotations

import html
from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from tcp_tool.utils import parse_ascii, parse_hex, to_display_text

RX_COLOR = "#00ff00"
TX_COLOR = "#ffd75f"
INFO_COLOR = "#9a9a9a"
ERROR_COLOR = "#ff5f5f"


class _SendRow(QWidget):
    send_clicked = Signal(bytes)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(
            "Texto a enviar (con HEX marcado: p. ej. 48 45 4C 50)"
        )
        self.hex_check = QCheckBox("HEX")
        self.button = QPushButton("Enviar")
        self.button.setFixedWidth(80)
        layout.addWidget(self.edit, 1)
        layout.addWidget(self.hex_check)
        layout.addWidget(self.button)

        self.button.clicked.connect(self._emit_send)
        self.edit.returnPressed.connect(self._emit_send)

    def _emit_send(self) -> None:
        text = self.edit.text()
        if not text:
            return
        try:
            data = parse_hex(text) if self.hex_check.isChecked() else parse_ascii(text)
        except ValueError as exc:
            QMessageBox.warning(self, "Formato de envío inválido", str(exc))
            return
        if data:
            self.send_clicked.emit(data)


class TerminalPanel(QWidget):
    """Área de recepción/envío compartida por todas las pestañas de conexión."""

    send_requested = Signal(bytes)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rx_bytes = 0
        self._tx_bytes = 0
        self._paused_buffer: list[tuple[str, str]] = []

        layout = QVBoxLayout(self)

        self._display = QTextEdit()
        self._display.setReadOnly(True)
        font = QFont("Menlo")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setPointSize(11)
        self._display.setFont(font)
        self._display.setStyleSheet(
            "QTextEdit { background-color: black; color: #00ff00; }"
        )
        self._display.document().setMaximumBlockCount(4000)
        layout.addWidget(self._display, 1)

        options = QHBoxLayout()
        self._hex_check = QCheckBox("HEX")
        self._timestamp_check = QCheckBox("Marcas de tiempo")
        self._pause_check = QCheckBox("Pausa")
        clear_button = QPushButton("Limpiar")
        clear_button.setFixedWidth(80)
        clear_button.clicked.connect(self._display.clear)
        self._pause_check.toggled.connect(self._on_pause_toggled)
        options.addWidget(self._hex_check)
        options.addWidget(self._timestamp_check)
        options.addWidget(self._pause_check)
        options.addWidget(clear_button)
        options.addStretch(1)
        self._counters_label = QLabel("RX: 0 B   TX: 0 B")
        reset_button = QPushButton("Reiniciar contadores")
        reset_button.clicked.connect(self.reset_counters)
        options.addWidget(self._counters_label)
        options.addWidget(reset_button)
        layout.addLayout(options)

        for _ in range(3):
            row = _SendRow()
            row.send_clicked.connect(self.send_requested)
            layout.addWidget(row)

    def append_received(self, data: bytes) -> None:
        """Muestra bytes recibidos y actualiza el contador RX."""
        self._rx_bytes += len(data)
        self._update_counters()
        self._write(RX_COLOR, "RX", data)

    def append_sent(self, data: bytes) -> None:
        """Muestra bytes enviados y actualiza el contador TX."""
        self._tx_bytes += len(data)
        self._update_counters()
        self._write(TX_COLOR, "TX", data)

    def append_info(self, message: str) -> None:
        """Muestra un mensaje informativo del sistema."""
        self._write_plain(INFO_COLOR, f"--- {message}")

    def append_error(self, message: str) -> None:
        """Muestra un mensaje de error."""
        self._write_plain(ERROR_COLOR, f"*** {message}")

    def reset_counters(self) -> None:
        self._rx_bytes = 0
        self._tx_bytes = 0
        self._update_counters()

    def _on_pause_toggled(self, paused: bool) -> None:
        if not paused and self._paused_buffer:
            for color, line in self._paused_buffer:
                self._insert_line(color, line)
            self._paused_buffer.clear()

    def _write(self, color: str, tag: str, data: bytes) -> None:
        text = to_display_text(data, self._hex_check.isChecked())
        escaped = html.escape(text).replace("\r", "").replace("\n", "<br>")
        self._write_plain(color, f"{tag} | {escaped}")

    def _write_plain(self, color: str, line: str) -> None:
        if self._timestamp_check.isChecked():
            stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            line = f'<span style="color:{INFO_COLOR}">[{stamp}]</span> {line}'
        if self._pause_check.isChecked():
            self._paused_buffer.append((color, line))
            return
        self._insert_line(color, line)

    def _insert_line(self, color: str, line: str) -> None:
        cursor = self._display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self._display.setTextCursor(cursor)
        cursor.insertHtml(f'<span style="color:{color}">{line}</span><br>')
        self._display.ensureCursorVisible()

    def _update_counters(self) -> None:
        self._counters_label.setText(
            f"RX: {self._rx_bytes} B   TX: {self._tx_bytes} B"
        )
