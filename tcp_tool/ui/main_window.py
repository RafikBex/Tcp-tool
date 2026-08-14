"""Ventana principal: pestañas de conexión arriba, panel terminal abajo."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QMainWindow,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from tcp_tool.ui.tabs import SerialTab, TcpClientTab, TcpServerTab, UdpTab
from tcp_tool.ui.tabs.base_tab import BaseConnectionTab
from tcp_tool.ui.terminal_panel import TerminalPanel


class MainWindow(QMainWindow):
    """Configuración arriba, terminal compartido abajo."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("TCP Tool — Terminal de comunicaciones")
        self.resize(960, 720)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self._tabs = QTabWidget()
        self._tabs.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum
        )
        self._tab_list: list[BaseConnectionTab] = [
            SerialTab(),
            TcpClientTab(),
            TcpServerTab(),
            UdpTab(),
        ]
        for title, tab in zip(
            ("Serial", "TCP Cliente", "TCP Servidor", "UDP"), self._tab_list
        ):
            self._tabs.addTab(tab, title)
        layout.addWidget(self._tabs)

        self._panel = TerminalPanel()
        layout.addWidget(self._panel, 1)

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
