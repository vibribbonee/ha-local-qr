"""Setup form, live redraw, and keeping the Wi-Fi password out of attributes."""
from __future__ import annotations

from http import HTTPStatus

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.local_qr.const import DOMAIN

PNG = b"\x89PNG\r\n\x1a\n"


async def _image_bytes(hass, hass_client, entity_id):
    client = await hass_client()
    response = await client.get(f"/api/image_proxy/{entity_id}")
    return response.status, await response.read()


async def test_add_a_link_from_the_ui(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "text"})
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(result["flow_id"], {
            "name": "Party link", "content": "{{ states('sensor.party_url') ",
        })
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {
        "name": "Party link", "content": "{{ states('sensor.party_url') }}",
    })
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Party link"
    assert result["data"] == {"kind": "text", "content": "{{ states('sensor.party_url') }}"}


async def test_link_redraws_when_its_source_changes(hass, hass_client):
    hass.states.async_set("sensor.party_url", "unknown")
    entry = MockConfigEntry(domain=DOMAIN, title="Party link",
                            data={"kind": "text", "content": "{{ states('sensor.party_url') }}"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = "image.party_link"
    assert hass.states.get(entity_id).state == "unavailable", "nothing to draw yet"

    hass.states.async_set("sensor.party_url", "http://party.local/join/1")
    await hass.async_block_till_done()
    first = hass.states.get(entity_id)
    assert first.state != "unavailable"
    status, body = await _image_bytes(hass, hass_client, entity_id)
    assert status == HTTPStatus.OK and body.startswith(PNG)

    hass.states.async_set("sensor.party_url", "http://party.local/join/2")
    await hass.async_block_till_done()
    second = hass.states.get(entity_id)
    assert second.state != first.state, "a new link is a new image"
    _, body2 = await _image_bytes(hass, hass_client, entity_id)
    assert body2 != body


async def test_wifi_password_never_appears_in_state(hass, hass_client):
    hass.states.async_set("sensor.guest_network", "Guests", {"password": "hunter2-secret"})
    entry = MockConfigEntry(domain=DOMAIN, title="Guest Wi-Fi", data={
        "kind": "wifi", "ssid": "{{ states('sensor.guest_network') }}",
        "password": "{{ state_attr('sensor.guest_network', 'password') }}",
        "security": "wpa", "hidden": False,
    })
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("image.guest_wi_fi")
    assert state.state != "unavailable"
    assert "hunter2" not in str(state.attributes) and "Guests" not in str(state.attributes)
    status, body = await _image_bytes(hass, hass_client, "image.guest_wi_fi")
    assert status == HTTPStatus.OK and body.startswith(PNG)


async def test_edit_an_existing_code(hass):
    entry = MockConfigEntry(domain=DOMAIN, title="Note", data={"kind": "text", "content": "hello"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"content": "hello again"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["content"] == "hello again"
    assert hass.states.get("image.note").state != "unavailable"


async def test_unloads_cleanly_and_stops_following_its_source(hass):
    hass.states.async_set("sensor.party_url", "http://party.local/join/1")
    entry = MockConfigEntry(domain=DOMAIN, title="Party link",
                            data={"kind": "text", "content": "{{ states('sensor.party_url') }}"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("image.party_link").state != "unavailable"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get("image.party_link").state == "unavailable"
    # A change after unloading reaches nobody (a leftover listener would redraw or raise).
    hass.states.async_set("sensor.party_url", "http://party.local/join/2")
    await hass.async_block_till_done()
    assert hass.states.get("image.party_link").state == "unavailable"
    assert await hass.config_entries.async_setup(entry.entry_id), "and can be set up again"
    await hass.async_block_till_done()


async def _form(hass, kind):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    return await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": kind})


async def test_an_empty_code_is_refused_and_keeps_what_was_typed(hass):
    result = await _form(hass, "text")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Note", "content": "  "})
    assert result["type"] is FlowResultType.FORM and result["errors"] == {"content": "empty"}
    assert next(k for k in result["data_schema"].schema if k == "name").default() == "Note"


async def test_text_too_long_for_a_code_is_refused_but_a_template_is_not(hass):
    result = await _form(hass, "text")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "", "content": "x" * 2001})
    assert result["errors"] == {"content": "too_long"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "", "content": "{{ 'x' * 10 }}"})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_a_wifi_code_without_a_name_is_named_after_the_network(hass):
    result = await _form(hass, "wifi")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "", "ssid": "Garden", "password": "", "security": "wpa", "hidden": False})
    assert result["type"] is FlowResultType.CREATE_ENTRY and result["title"] == "Garden"


async def test_a_wifi_password_can_be_emptied(hass):
    entry = MockConfigEntry(domain=DOMAIN, title="Garden", data={
        "kind": "wifi", "ssid": "Garden", "password": "secret", "security": "wpa", "hidden": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"ssid": "Garden", "security": "wpa", "hidden": False})  # emptied: not sent
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["password"] == ""
