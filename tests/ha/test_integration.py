"""Setup form, live redraw, and keeping the Wi-Fi password out of attributes."""
from __future__ import annotations

from http import HTTPStatus

import pytest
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
    hass.states.async_set("sensor.guest_wifi_details", "Guests", {"password": "hunter2-secret"})
    entry = MockConfigEntry(domain=DOMAIN, title="Guest Wi-Fi", data={
        "kind": "wifi", "ssid": "{{ states('sensor.guest_wifi_details') }}",
        "password": "{{ state_attr('sensor.guest_wifi_details', 'password') }}",
        "security": "WPA", "hidden": False,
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
