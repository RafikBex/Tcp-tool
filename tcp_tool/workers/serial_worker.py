"""Worker de puerto serie basado en pyserial, ejecutado en un QThread."""
from __future__ import annotations

import threading

import serial
from PySide6.QtCore import QThread, Signal


class SerialWorker(QThread):
    """Abre un puerto serie y emite los bytes recibidos mediante señales Qt."""

    data_received = Signal(bytes)
    opened = Signal()
    closed = Signal()
    error_occurred = Signal(str)

    def __init__(
        self,
        port: str,
        baudrate: int,
        bytesize: int = serial.EIGHTBITS,
        parity: str = serial.PARITY_NONE,
        stopbits: float = serial.STOPBITS_ONE,
        xonxoff: bool = False,
        rtscts: bool = False,
        dtr: bool = False,
        rts: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._params = {
            "port": port,
            "baudrate": baudrate,
            "bytesize": bytesize,
            "parity": parity,
            "stopbits": stopbits,
            "xonxoff": xonxoff,
            "rtscts": rtscts,
            "timeout": 0.1,  # timeout corto para poder atender a stop()
        }
        self._dtr = dtr
        self._rts = rts
        self._serial: serial.Serial | None = None
        self._running = False
        self._lock = threading.Lock()

    def run(self) -> None:
        try:
            ser = serial.Serial(**self._params)
            ser.dtr = self._dtr
            ser.rts = self._rts
        except (serial.SerialException, ValueError, OSError) as exc:
            self.error_occurred.emit(f"No se pudo abrir el puerto serie: {exc}")
            return

        with self._lock:
            self._serial = ser
        self._running = True
        self.opened.emit()

        while self._running:
            try:
                data = ser.read(1024)
            except (serial.SerialException, OSError) as exc:
                if self._running:
                    self.error_occurred.emit(f"Error de lectura serie: {exc}")
                break
            if data:
                self.data_received.emit(bytes(data))

        try:
            ser.close()
        except (serial.SerialException, OSError):
            pass
        with self._lock:
            self._serial = None
        self.closed.emit()

    def send(self, data: bytes) -> int:
        """Escribe bytes en el puerto. Devuelve el número de bytes escritos."""
        with self._lock:
            ser = self._serial
        if ser is None or not ser.is_open:
            return 0
        try:
            return ser.write(data)
        except (serial.SerialException, OSError) as exc:
            self.error_occurred.emit(f"Error de escritura serie: {exc}")
            return 0

    def stop(self) -> None:
        self._running = False
