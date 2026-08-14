"""Utilidades de conversión entre texto introducido por el usuario y bytes."""
from __future__ import annotations

import re

_HEX_CLEAN_RE = re.compile(r"[^0-9a-fA-F]")

_ESCAPES = {
    "r": b"\r",
    "n": b"\n",
    "t": b"\t",
    "0": b"\x00",
    "\\": b"\\",
}


def parse_hex(text: str) -> bytes:
    """Convierte una cadena hexadecimal en bytes.

    Acepta formatos como ``"DE AD BE EF"``, ``"de-ad-be-ef"`` o ``"DEADBEEF"``.
    Lanza ``ValueError`` si el número de dígitos hex no es par.
    """
    cleaned = _HEX_CLEAN_RE.sub("", text)
    if not cleaned:
        raise ValueError("La cadena HEX está vacía.")
    if len(cleaned) % 2 != 0:
        raise ValueError("La cadena HEX debe tener un número par de dígitos.")
    return bytes.fromhex(cleaned)


def parse_ascii(text: str) -> bytes:
    """Convierte texto plano a bytes interpretando escapes: \\r, \\n, \\t, \\0 y \\\\."""
    out = bytearray()
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text) and text[i + 1] in _ESCAPES:
            out += _ESCAPES[text[i + 1]]
            i += 2
        else:
            out += ch.encode("utf-8", errors="replace")
            i += 1
    return bytes(out)


def to_display_text(data: bytes, hex_view: bool) -> str:
    """Formatea bytes para mostrarlos en el terminal.

    En vista ASCII los bytes no imprimibles se sustituyen por '.'.
    """
    if hex_view:
        return " ".join(f"{byte:02X}" for byte in data)
    return "".join(
        chr(byte) if byte in (9, 10, 13) or 32 <= byte < 127 else "."
        for byte in data
    )
