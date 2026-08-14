# TCP Tool — Terminal de comunicaciones

Aplicación de escritorio en Python con PySide6 para depurar comunicaciones
**serie, TCP (cliente y servidor) y UDP** desde una única ventana.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Qt](https://img.shields.io/badge/GUI-PySide6-green)

## Características

- **Pestaña Serial**: selección de puerto (con actualización), baudios, bits de
  datos, paridad, bits de parada, control de flujo y señales DTR/RTS.
- **Pestaña TCP Cliente**: conexión a cualquier host:puerto.
- **Pestaña TCP Servidor**: escucha con múltiples clientes simultáneos, lista de
  clientes conectados, envío a todos o a uno concreto y desconexión manual.
- **Pestaña UDP**: escucha en puerto local y envío a destino remoto.
- **Terminal compartido** (verde sobre negro):
  - Vista **HEX** o ASCII (los no imprimibles se muestran como `.`).
  - **Marcas de tiempo** opcionales por evento.
  - **Pausa** de la visualización sin perder datos.
  - Contadores de bytes **RX/TX**.
  - Tres campos de envío con casilla **HEX** individual; en modo texto se
    admiten escapes `\r`, `\n`, `\t`, `\0` y `\\`.
- Los datos recibidos en **cualquier** pestaña se muestran en el terminal; los
  envíos se dirigen a la pestaña visible.

## Requisitos

- [Miniconda](https://docs.conda.io/en/latest/miniconda.html) o Anaconda
  (alternativamente, Python 3.11+ con pip).
- Dependencias: **PySide6** (interfaz Qt) y **pyserial** (puerto serie).

## Instalación con conda

```bash
conda env create -f environment.yml
conda activate tcp-tool
```

### Alternativa con pip

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bash
python main.py
# o bien:
python -m tcp_tool
```

1. Elige la pestaña del medio de comunicación y configúrala.
2. Pulsa **Abrir / Conectar / Escuchar** según corresponda.
3. Escribe en cualquiera de los campos de envío y pulsa **Enviar** (o Enter).
   Marca **HEX** para enviar bytes en hexadecimal (p. ej. `48 45 4C 50`).

> **Prueba rápida sin hardware**: abre dos instancias de la aplicación. En una,
> pestaña *TCP Servidor* → **Escuchar** en el puerto 5000. En la otra, pestaña
> *TCP Cliente* → **Conectar** a `127.0.0.1:5000`. Lo que envíes en una aparece
> en el terminal de la otra.

## Tests

```bash
python -m pytest        # desde la raíz del proyecto
```

Incluye tests unitarios de conversión, tests de integración TCP/UDP sobre
loopback y un test de humo de la interfaz (Qt en modo *offscreen*).

## Estructura del proyecto

```
tcp-tool/
├── environment.yml          # Entorno conda
├── requirements.txt         # Alternativa pip
├── main.py                  # Punto de entrada
├── tcp_tool/
│   ├── app.py               # QApplication y arranque
│   ├── utils.py             # Conversión texto <-> bytes
│   ├── workers/             # Hilos de comunicación (QThread + señales)
│   │   ├── serial_worker.py
│   │   ├── tcp_client_worker.py
│   │   ├── tcp_server_worker.py
│   │   └── udp_worker.py
│   └── ui/
│       ├── main_window.py   # Ventana principal
│       ├── terminal_panel.py# Terminal compartido (RX/TX, envíos)
│       └── tabs/            # Pestañas Serial / TCP Cliente / Servidor / UDP
└── tests/                   # pytest
```

## Licencia

MIT
