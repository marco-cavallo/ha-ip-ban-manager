# Copyright 2026 Marco Cavallo
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Comandi WebSocket che alimentano il pannello.

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .automation import async_create_automation
from .const import AUTHOR, DOMAIN, INTEGRATION_NAME, SIGNAL_UPDATE, VERSION
from .manager import BanManager


def _manager(hass: HomeAssistant) -> BanManager | None:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        return entry.runtime_data
    return None


def _payload(manager: BanManager) -> dict[str, Any]:
    return {
        "integration": {"name": INTEGRATION_NAME, "version": VERSION, "author": AUTHOR},
        **manager.snapshot(),
    }


@callback
def async_register(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_ws_registered"):
        return
    for handler in (ws_subscribe, ws_ban, ws_unban, ws_ban_all, ws_dismiss, ws_clear,
                    ws_forget_trusted, ws_check, ws_create_automation):
        websocket_api.async_register_command(hass, handler)
    hass.data[f"{DOMAIN}_ws_registered"] = True


def _require(hass: HomeAssistant, connection, msg) -> BanManager | None:
    manager = _manager(hass)
    if manager is None:
        connection.send_error(
            msg["id"], "not_loaded", "IP Ban Manager is not loaded",
            translation_key="not_loaded", translation_domain=DOMAIN,
        )
    return manager


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@websocket_api.require_admin
@callback
def ws_subscribe(hass: HomeAssistant, connection, msg) -> None:
    """Manda lo stato subito e a ogni cambiamento."""
    if (manager := _require(hass, connection, msg)) is None:
        return

    @callback
    def _send() -> None:
        current = _manager(hass)
        if current is not None:
            connection.send_message(websocket_api.event_message(msg["id"], _payload(current)))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_UPDATE, _send)
    connection.send_result(msg["id"])
    connection.send_message(websocket_api.event_message(msg["id"], _payload(manager)))


async def _run(hass, connection, msg, action) -> None:
    if (manager := _require(hass, connection, msg)) is None:
        return
    try:
        result = await action(manager)
    except HomeAssistantError as err:
        # Il pannello traduce l'errore dalla chiave, nella lingua dell'utente.
        connection.send_error(
            msg["id"], "failed", str(err),
            translation_key=err.translation_key,
            translation_domain=err.translation_domain,
            translation_placeholders=err.translation_placeholders,
        )
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/ban",
    vol.Required("ip"): str,
    vol.Optional("force", default=False): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_ban(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        return {"banned": await m.async_ban(msg["ip"], force=msg["force"])}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/unban", vol.Required("ip"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_unban(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        return {"unbanned": await m.async_unban(msg["ip"])}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/ban_all"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_ban_all(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        return {"banned": await m.async_ban_all()}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/dismiss",
    vol.Required("ip"): str,
    vol.Optional("dismissed", default=True): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_dismiss(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        m.async_dismiss(msg["ip"], msg["dismissed"])
        return {}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/clear"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_clear(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        return {"removed": m.async_clear_failed()}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/forget_trusted", vol.Required("ip"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_forget_trusted(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        m.async_forget_trusted(msg["ip"])
        return {}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/check"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_check(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        await m.async_check()
        return {}
    await _run(hass, connection, msg, _do)


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/create_automation",
    vol.Optional("notify"): vol.Any(None, str),
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_create_automation(hass, connection, msg) -> None:
    async def _do(m: BanManager):
        entity_id = await async_create_automation(hass, msg.get("notify"))
        m.async_notify_changed()
        return {"entity_id": entity_id}
    await _run(hass, connection, msg, _do)
