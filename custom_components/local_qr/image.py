"""The QR code as an image entity, redrawn whenever its source text changes."""
from __future__ import annotations

import hashlib
import logging

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import TrackTemplate, TrackTemplateResult, async_track_template_result
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CONTENT, CONF_HIDDEN, CONF_KIND, CONF_PASSWORD, CONF_SECURITY, CONF_SSID,
    DOMAIN, KIND_WIFI,
)
from .qr import render_png, wifi_payload

_LOGGER = logging.getLogger(__name__)
_EMPTY = {"", "unknown", "unavailable", "none"}
# Version 40 with medium error correction holds about 2300 bytes.
MAX_PAYLOAD = 2000


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([LocalQrImage(hass, entry)])


class LocalQrImage(ImageEntity):
    """A QR code for a piece of text, a link, or a Wi-Fi network."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_content_type = "image/png"
    _attr_should_poll = False
    _attr_icon = "mdi:qrcode"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass)
        self._config = {**entry.data, **entry.options}
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title,
            manufacturer="Local QR Codes", entry_type=DeviceEntryType.SERVICE,
        )
        self._image: bytes | None = None
        self._payload_hash: str | None = None
        self._problem: str | None = None

    @property
    def available(self) -> bool:
        return self._image is not None

    @property
    def extra_state_attributes(self) -> dict:
        # Never the payload itself: for Wi-Fi it contains the password.
        attributes = {"kind": self._config.get(CONF_KIND)}
        if self._problem:
            attributes["problem"] = self._problem
        return attributes

    async def async_image(self) -> bytes | None:
        return self._image

    def _templates(self) -> dict[str, Template]:
        if self._config.get(CONF_KIND) == KIND_WIFI:
            keys = (CONF_SSID, CONF_PASSWORD)
        else:
            keys = (CONF_CONTENT,)
        return {key: Template(str(self._config.get(key) or ""), self.hass) for key in keys}

    async def async_added_to_hass(self) -> None:
        templates = self._templates()
        results: dict[str, str] = {}

        @callback
        def _updated(event: Event | None, updates: list[TrackTemplateResult]) -> None:
            for update in updates:
                key = next(k for k, t in templates.items() if t is update.template)
                results[key] = "" if isinstance(update.result, Exception) else str(update.result).strip()
            self.hass.async_create_task(self._async_redraw(dict(results)))

        tracker = async_track_template_result(
            self.hass, [TrackTemplate(template, None) for template in templates.values()], _updated
        )
        self.async_on_remove(tracker.async_remove)
        tracker.async_refresh()

    def _payload(self, values: dict[str, str]) -> str | None:
        if self._config.get(CONF_KIND) == KIND_WIFI:
            ssid = values.get(CONF_SSID, "")
            if ssid.lower() in _EMPTY:
                return None
            password = values.get(CONF_PASSWORD, "")
            if password.lower() in _EMPTY:
                password = ""
            security = str(self._config.get(CONF_SECURITY, "wpa")).lower()
            if security != "nopass" and not password:
                return None
            return wifi_payload(ssid, password, security, bool(self._config.get(CONF_HIDDEN)))
        content = values.get(CONF_CONTENT, "")
        return None if content.lower() in _EMPTY else content

    async def _async_redraw(self, values: dict[str, str]) -> None:
        before = self._problem
        await self._async_draw(values)
        if self._problem and self._problem != before:
            # Unavailable entities hide their attributes, so say it in the log too.
            _LOGGER.warning("%s: %s", self.entity_id, self._problem)

    async def _async_draw(self, values: dict[str, str]) -> None:
        payload = self._payload(values)
        if payload is None:
            self._problem = "The source text is empty or unavailable"
            new_hash, image = None, None
        elif len(payload.encode()) > MAX_PAYLOAD:
            self._problem = f"The text is longer than {MAX_PAYLOAD} bytes, too long for a QR code"
            new_hash, image = None, None
        else:
            new_hash = hashlib.sha256(payload.encode()).hexdigest()
            if new_hash == self._payload_hash:
                return
            self._problem = None
            image = await self.hass.async_add_executor_job(render_png, payload)
        changed = new_hash != self._payload_hash or (image is None) != (self._image is None)
        self._payload_hash, self._image = new_hash, image
        if image is not None:
            self._attr_image_last_updated = dt_util.utcnow()
        if changed or image is None:
            self.async_write_ha_state()
