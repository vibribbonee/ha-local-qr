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
    DOMAIN, KIND_TEXT, KIND_WIFI, MAX_PAYLOAD, SECURITY_TYPES,
)

_TEMPLATE = selector.TemplateSelector()


def _literal(value: str) -> bool:
    return "{{" not in value and "{%" not in value


def _check(kind: str, data: dict) -> dict:
    """Refuse what can only give an empty or impossible code (templates are checked when drawn)."""
    field = CONF_SSID if kind == KIND_WIFI else CONF_CONTENT
    value = str(data.get(field, "")).strip()
    if not value:
        return {field: "empty"}
    if kind == KIND_TEXT and _literal(value) and len(value.encode()) > MAX_PAYLOAD:
        return {field: "too_long"}
    return {}


def _fields(kind: str, current: dict, *, with_name: bool) -> vol.Schema:
    fields: dict = {}
    if with_name:
        fields[vol.Required(CONF_NAME, default=current.get(CONF_NAME, ""))] = selector.TextSelector()
    if kind == KIND_WIFI:
        fields[vol.Required(CONF_SSID, default=current.get(CONF_SSID, ""))] = _TEMPLATE
        # Suggested, not a default: a default would come back when the field is emptied.
        fields[vol.Optional(CONF_PASSWORD, description={"suggested_value": current.get(CONF_PASSWORD, "")})] = _TEMPLATE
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
        errors = _check(kind, user_input) if user_input is not None else {}
        if user_input is not None and not errors:
            data = {key: value for key, value in user_input.items() if key != CONF_NAME}
            ssid = str(data.get(CONF_SSID, "")).strip()
            fallback = ssid if kind == KIND_WIFI and _literal(ssid) else "QR code"
            return self.async_create_entry(
                title=user_input[CONF_NAME].strip() or fallback, data={CONF_KIND: kind, **data}
            )
        return self.async_show_form(
            step_id=kind, data_schema=_fields(kind, user_input or {}, with_name=True), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return LocalQrOptionsFlow()


class LocalQrOptionsFlow(config_entries.OptionsFlow):
    """Change what an existing QR code contains."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        current = {**self.config_entry.data, **self.config_entry.options}
        kind = current.get(CONF_KIND, KIND_TEXT)
        errors = _check(kind, user_input) if user_input is not None else {}
        if user_input is not None and not errors:
            cleared = {CONF_PASSWORD: ""} if kind == KIND_WIFI else {}
            return self.async_create_entry(title="", data={**cleared, **user_input})
        return self.async_show_form(
            step_id="init", data_schema=_fields(kind, user_input or current, with_name=False), errors=errors
        )
