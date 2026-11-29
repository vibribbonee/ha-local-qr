"""Payloads and drawing, without Home Assistant."""
from __future__ import annotations

import io

import pytest
import segno

from custom_components.local_qr.qr import render_png, wifi_payload


def test_wifi_payload_escapes_reserved_characters() -> None:
    assert wifi_payload('Cafe;1', 'p:a,s"s\\') == r'WIFI:T:WPA;S:Cafe\;1;P:p\:a\,s\"s\\;;'


def test_open_and_hidden_networks() -> None:
    assert wifi_payload("Guest", "", "nopass") == "WIFI:T:nopass;S:Guest;;"
    assert wifi_payload("Guest", "secret", hidden=True) == "WIFI:T:WPA;S:Guest;P:secret;H:true;;"


def test_png_is_exactly_the_qr_matrix() -> None:
    pil = pytest.importorskip("PIL.Image")
    payload = "https://example.com/party?code=abc"
    image = pil.open(io.BytesIO(render_png(payload, scale=1, border=0))).convert("1")
    expected = segno.make(payload, error="m", micro=False).matrix
    assert image.size == (len(expected[0]), len(expected))
    for y, row in enumerate(expected):
        for x, dark in enumerate(row):
            assert (image.getpixel((x, y)) == 0) == bool(dark)


def test_security_is_case_insensitive() -> None:
    assert wifi_payload("Net", "pw", "wpa") == wifi_payload("Net", "pw", "WPA") == "WIFI:T:WPA;S:Net;P:pw;;"
