"""Tests de las utilidades de conversión texto <-> bytes."""
import pytest

from tcp_tool.utils import parse_ascii, parse_hex, to_display_text


class TestParseHex:
    def test_con_espacios(self):
        assert parse_hex("48 45 4C 50") == b"HELP"

    def test_compacto(self):
        assert parse_hex("DEADBEEF") == b"\xde\xad\xbe\xef"

    def test_separadores_varios_y_minusculas(self):
        assert parse_hex("de-ad,be:ef") == b"\xde\xad\xbe\xef"

    def test_digitos_impares_lanza_error(self):
        with pytest.raises(ValueError):
            parse_hex("ABC")

    def test_vacio_lanza_error(self):
        with pytest.raises(ValueError):
            parse_hex("  --  ")


class TestParseAscii:
    def test_texto_plano(self):
        assert parse_ascii("hola") == b"hola"

    def test_escapes(self):
        assert parse_ascii("AT\\r\\n") == b"AT\r\n"
        assert parse_ascii("a\\tb") == b"a\tb"
        assert parse_ascii("\\0") == b"\x00"

    def test_barra_invertida_escapada(self):
        assert parse_ascii("a\\\\b") == b"a\\b"

    def test_barra_final_solitaria(self):
        assert parse_ascii("fin\\") == b"fin\\"


class TestToDisplayText:
    def test_hex(self):
        assert to_display_text(b"\x01A", hex_view=True) == "01 41"

    def test_ascii_sustituye_no_imprimibles(self):
        assert to_display_text(b"A\x00\x7fB", hex_view=False) == "A..B"

    def test_ascii_conserva_saltos(self):
        assert to_display_text(b"A\r\nB", hex_view=False) == "A\r\nB"
