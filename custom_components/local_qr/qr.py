"""Build QR payloads and draw them, entirely on this machine."""
from __future__ import annotations

import io

import segno

# Characters the Wi-Fi QR format reserves; each is escaped with a backslash.
_WIFI_SPECIAL = ("\\", ";", ",", ":", '"')


def _escape(value: str) -> str:
    for char in _WIFI_SPECIAL:
        value = value.replace(char, "\\" + char)
    return value


def wifi_payload(ssid: str, password: str = "", security: str = "wpa", hidden: bool = False) -> str:
    """The text phones read to join a network (WIFI:T:..;S:..;P:..;H:..;;)."""
    security = str(security).lower()
    if security == "nopass" or not password:
        parts = ["T:nopass", f"S:{_escape(ssid)}"]
    else:
        parts = [f"T:{security.upper()}", f"S:{_escape(ssid)}", f"P:{_escape(password)}"]
    if hidden:
        parts.append("H:true")
    return "WIFI:" + ";".join(parts) + ";;"


def render_png(payload: str, *, scale: int = 12, border: int = 4) -> bytes:
    """A black-on-white PNG; medium error correction survives a scuffed screen."""
    buffer = io.BytesIO()
    segno.make(payload, error="m", micro=False).save(
        buffer, kind="png", scale=scale, border=border, dark="#000000", light="#ffffff"
    )
    return buffer.getvalue()
