"""Add and edit QR codes from the UI."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_CONTENT, CONF_HIDDEN, CONF_KIND, CONF_PASSWORD, CONF_SECURITY, CONF_SSID,
    DOMAIN, KIND_TEXT, KIND_WIFI, SECURITY_TYPES,
)

_TEMPLATE = selector.TemplateSelector()


def _fields(kind: str, current: dict, *, with_name: bool) -> vol.Schema:
    fields: dict = {}
    if with_name:
        fields[vol.Required(CONF_NAME, default=current.get(CONF_NAME, ""))] = selector.TextSelector()
    if kind == KIND_WIFI:
        fields[vol.Required(CONF_SSID, default=current.get(CONF_SSID, ""))] = _TEMPLATE
        fields[vol.Optional(CONF_PASSWORD, default=current.get(CONF_PASSWORD, ""))] = _TEMPLATE
        fields[vol.Required(CONF_SECURITY, default=str(current.get(CONF_SECURITY, "wpa")).lower())] = selector.SelectSelector(
            selector.SelectSelectorConfig(options=list(SECURITY_TYPES), translation_key="security")
        )
        fields[vol.Required(CONF_HIDDEN, default=current.get(CONF_HIDDEN, False))] = selector.BooleanSelector()
    else:
        fields[vol.Required(CONF_CONTENT, default=current.get(CONF_CONTENT, ""))] = _TEMPLATE
    return vol.Schema(fields)


class LocalQrConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """One entry per QR code."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(step_id="user", menu_options=[KIND_TEXT, KIND_WIFI])

    async def async_step_text(self, user_input=None):
        return await self._async_step_kind(KIND_TEXT, user_input)

    async def async_step_wifi(self, user_input=None):
        return await self._async_step_kind(KIND_WIFI, user_input)

    async def _async_step_kind(self, kind: str, user_input: dict | None):
        # The template selector itself rejects templates with syntax errors.
        if user_input is not None:
            data = {key: value for key, value in user_input.items() if key != CONF_NAME}
            return self.async_create_entry(
                title=user_input[CONF_NAME].strip() or "QR code", data={CONF_KIND: kind, **data}
            )
        return self.async_show_form(step_id=kind, data_schema=_fields(kind, {}, with_name=True))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return LocalQrOptionsFlow()


class LocalQrOptionsFlow(config_entries.OptionsFlow):
    """Change what an existing QR code contains."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        current = {**self.config_entry.data, **self.config_entry.options}
        kind = current.get(CONF_KIND, KIND_TEXT)
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=_fields(kind, current, with_name=False))
