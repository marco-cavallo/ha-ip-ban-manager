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
"""Integrazione IP Ban Manager.

Raccoglie i tentativi di accesso falliti a Home Assistant e permette di
bannare gli IP uno alla volta o tutti insieme, di bannare un IP a mano e di
sbloccare da soli gli IP degli utenti (e della rete di casa) finiti nel ban.
Tutto senza riavviare Home Assistant.

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

import voluptuous as vol
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from . import websocket_api as ban_ws
from .const import (
    CONF_PANEL,
    DEFAULT_PANEL,
    DOMAIN,
    PANEL_COMPONENT,
    PANEL_ICON,
    PANEL_MODULE_IMPORT_URL,
    PANEL_MODULE_URL,
    PANEL_TITLES,
    PANEL_URL_PATH,
)
from .manager import BanManager

PLATFORMS: list[Platform] = [Platform.SENSOR]

type BanManagerConfigEntry = ConfigEntry[BanManager]

SERVICE_BAN = "ban_ip"
SERVICE_UNBAN = "unban_ip"
SERVICE_BAN_ALL = "ban_all_failed"
SERVICE_DISMISS = "dismiss_failed"
SERVICE_CLEAR = "clear_failed"
SERVICE_UNBAN_TRUSTED = "unban_trusted"

_IP_SCHEMA = vol.Schema({vol.Required("ip"): cv.string})

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Registra le azioni una volta sola.

    Restano registrate anche mentre l'integrazione si ricarica: un'automazione
    che le chiama in quel momento riceve un errore chiaro, non "azione non trovata".
    """
    _async_register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BanManagerConfigEntry) -> bool:
    """Configura l'integrazione."""
    manager = BanManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    manager.async_start()
    entry.async_on_unload(manager.async_stop)

    ban_ws.async_register(hass)
    await _async_setup_panel(hass, entry.options.get(CONF_PANEL, DEFAULT_PANEL))

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


def _manager(hass: HomeAssistant) -> BanManager:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        return entry.runtime_data
    raise HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="not_loaded",
    )


def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_BAN):
        return

    async def _ban(call: ServiceCall):
        done = await _manager(hass).async_ban(
            call.data["ip"], force=call.data.get("force", False)
        )
        return {"ip": call.data["ip"], "banned": done}

    async def _unban(call: ServiceCall):
        done = await _manager(hass).async_unban(call.data["ip"])
        return {"ip": call.data["ip"], "unbanned": done}

    async def _ban_all(call: ServiceCall):
        return {"banned": await _manager(hass).async_ban_all()}

    async def _dismiss(call: ServiceCall) -> None:
        _manager(hass).async_dismiss(call.data["ip"])

    async def _clear(call: ServiceCall):
        return {"removed": _manager(hass).async_clear_failed()}

    hass.services.async_register(
        DOMAIN, SERVICE_BAN, _ban,
        schema=_IP_SCHEMA.extend({vol.Optional("force", default=False): cv.boolean}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_UNBAN, _unban, schema=_IP_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_BAN_ALL, _ban_all, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_DISMISS, _dismiss, schema=_IP_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_CLEAR, _clear, supports_response=SupportsResponse.OPTIONAL
    )

    async def _unban_trusted(call: ServiceCall):
        return {"unbanned": await _manager(hass).async_check(force=True)}

    hass.services.async_register(
        DOMAIN, SERVICE_UNBAN_TRUSTED, _unban_trusted,
        supports_response=SupportsResponse.OPTIONAL,
    )


async def _async_setup_panel(hass: HomeAssistant, enabled: bool) -> None:
    """Registra (o rimuove) il pannello nella barra laterale."""
    registered = PANEL_URL_PATH in hass.data.get("frontend_panels", {})

    if not enabled:
        if registered:
            frontend.async_remove_panel(hass, PANEL_URL_PATH)
        return

    if registered:
        return

    if not hass.data.get(f"{DOMAIN}_static_registered"):
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    PANEL_MODULE_URL,
                    hass.config.path(f"custom_components/{DOMAIN}/panel/panel.js"),
                    False,  # il file cambia con l'integrazione: niente cache lunga
                )
            ]
        )
        hass.data[f"{DOMAIN}_static_registered"] = True

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name=PANEL_COMPONENT,
        frontend_url_path=PANEL_URL_PATH,
        module_url=PANEL_MODULE_IMPORT_URL,
        sidebar_title=PANEL_TITLES.get(
            (hass.config.language or "en").split("-")[0], PANEL_TITLES["en"]
        ),
        sidebar_icon=PANEL_ICON,
        require_admin=True,
        config={},
    )


async def async_unload_entry(hass: HomeAssistant, entry: BanManagerConfigEntry) -> bool:
    """Rimuove l'integrazione."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_flush()
        if PANEL_URL_PATH in hass.data.get("frontend_panels", {}):
            frontend.async_remove_panel(hass, PANEL_URL_PATH)
    return unloaded


async def async_reload_entry(hass: HomeAssistant, entry: BanManagerConfigEntry) -> None:
    """Ricarica quando cambiano le opzioni."""
    await hass.config_entries.async_reload(entry.entry_id)
