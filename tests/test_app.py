"""Test de humo: la ventana principal se construye con sus cuatro pestañas."""


def test_main_window_se_construye(qapp):
    from tcp_tool.ui.main_window import MainWindow

    window = MainWindow()
    titulos = [
        window._tabs.tabText(i) for i in range(window._tabs.count())
    ]
    assert titulos == ["TCP Cliente", "TCP Servidor", "UDP", "Serial"]
    window.close()


def test_envio_sin_conexion_muestra_error(qapp):
    from tcp_tool.ui.main_window import MainWindow

    window = MainWindow()
    window._route_send(b"hola")
    assert "No hay conexión activa" in window._panel._display.toPlainText()
    window.close()
