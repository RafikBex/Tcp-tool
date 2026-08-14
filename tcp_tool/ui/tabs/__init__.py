"""Pestañas de conexión de la aplicación."""
from tcp_tool.ui.tabs.serial_tab import SerialTab
from tcp_tool.ui.tabs.tcp_client_tab import TcpClientTab
from tcp_tool.ui.tabs.tcp_server_tab import TcpServerTab
from tcp_tool.ui.tabs.udp_tab import UdpTab

__all__ = ["SerialTab", "TcpClientTab", "TcpServerTab", "UdpTab"]
