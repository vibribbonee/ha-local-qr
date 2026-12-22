"""Constants for Local QR Codes."""
from __future__ import annotations

DOMAIN = "local_qr"

CONF_KIND = "kind"
CONF_CONTENT = "content"
CONF_SSID = "ssid"
CONF_PASSWORD = "password"
CONF_SECURITY = "security"
CONF_HIDDEN = "hidden"

KIND_TEXT = "text"
KIND_WIFI = "wifi"
SECURITY_TYPES = ("wpa", "wep", "nopass")
MAX_PAYLOAD = 2000  # bytes: the most a QR code at this error correction holds
