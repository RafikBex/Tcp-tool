"""Ventana principal: terminal a la izquierda, pestañas de configuración a la derecha."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from tcp_tool.ui.tabs import SerialTab, TcpClientTab, TcpServerTab, UdpTab
from tcp_tool.ui.tabs.base_tab import BaseConnectionTab
from tcp_tool.ui.terminal_panel import TerminalPanel


class MainWindow(QMainWindow):
    """Terminal compartido a la izquierda, panel de configuración a la derecha."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("TCP Tool — Terminal de comunicaciones")
        self.resize(1100, 720)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self._tabs = QTabWidget()
        self._tabs.setMaximumWidth(336)
        self._tab_list: list[BaseConnectionTab] = [
            TcpClientTab(),
            TcpServerTab(),
            UdpTab(),
            SerialTab(),
        ]
        for title, tab in zip(
            ("TCP Cliente", "TCP Servidor", "UDP", "Serial"), self._tab_list
        ):
            self._tabs.addTab(tab, title)

        self._panel = TerminalPanel()

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.addWidget(self._panel)
        self._splitter.addWidget(self._tabs)
        self._splitter.setStretchFactor(0, 1)
        self._splitter.setStretchFactor(1, 0)
        self._splitter.setSizes([760, 272])
        layout.addWidget(self._splitter)

        for tab in self._tab_list:
            tab.data_received.connect(self._panel.append_received)
            tab.data_sent.connect(self._panel.append_sent)
            tab.info_message.connect(self._panel.append_info)
            tab.error_message.connect(self._panel.append_error)
        self._panel.send_requested.connect(self._route_send)
        self._tabs.currentChanged.connect(self._on_tab_changed)

        self.statusBar().showMessage("Listo")

    def _route_send(self, data: bytes) -> None:
        tab = self._tab_list[self._tabs.currentIndex()]
        if tab.is_active():
            tab.send_data(data)
        else:
            message = "No hay conexión activa en la pestaña actual."
            self._panel.append_error(message)
            self.statusBar().showMessage(message, 5000)

    def _on_tab_changed(self, index: int) -> None:
        name = self._tabs.tabText(index)
        self.statusBar().showMessage(f"Los envíos del terminal se dirigen a: {name}")

    def closeEvent(self, event) -> None:
        for tab in self._tab_list:
            tab.shutdown()
        super().closeEvent(event)
