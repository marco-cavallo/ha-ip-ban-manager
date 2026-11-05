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
"""Configurazione guidata di IP Ban Manager.

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ALWAYS_ALLOWED,
    CONF_AUTO_UNBAN,
    CONF_PANEL,
    CONF_PROTECT_LOCAL,
    CONF_TRUSTED_DAYS,
    DEFAULT_AUTO_UNBAN,
    DEFAULT_PANEL,
    DEFAULT_PROTECT_LOCAL,
    DEFAULT_TRUSTED_DAYS,
    DOMAIN,
    INTEGRATION_NAME,
)
from .manager import parse_allowed


def _options_schema(options: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(
            CONF_AUTO_UNBAN, default=options.get(CONF_AUTO_UNBAN, DEFAULT_AUTO_UNBAN)
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_TRUSTED_DAYS, default=options.get(CONF_TRUSTED_DAYS, DEFAULT_TRUSTED_DAYS)
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1, max=90, step=1, mode=selector.NumberSelectorMode.BOX,
                unit_of_measurement="d",
            )
        ),
        vol.Required(
            CONF_PROTECT_LOCAL, default=options.get(CONF_PROTECT_LOCAL, DEFAULT_PROTECT_LOCAL)
        ): selector.BooleanSelector(),
        vol.Optional(
            CONF_ALWAYS_ALLOWED, default=options.get(CONF_ALWAYS_ALLOWED, [])
        ): selector.TextSelector(selector.TextSelectorConfig(multiple=True)),
        vol.Required(
            CONF_PANEL, default=options.get(CONF_PANEL, DEFAULT_PANEL)
        ): selector.BooleanSelector(),
    })


def _validate(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    allowed = [v.strip() for v in user_input.get(CONF_ALWAYS_ALLOWED, []) if v.strip()]
    if len(parse_allowed(allowed)) != len(allowed):
        return user_input, {CONF_ALWAYS_ALLOWED: "invalid_ip"}
    return {
        **user_input,
        CONF_ALWAYS_ALLOWED: allowed,
        CONF_TRUSTED_DAYS: int(user_input[CONF_TRUSTED_DAYS]),
    }, {}


class IpBanManagerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configurazione iniziale: una sola istanza."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        errors: dict[str, str] = {}
        if user_input is not None:
            options, errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(title=INTEGRATION_NAME, data={}, options=options)
        return self.async_show_form(
            step_id="user", data_schema=_options_schema(user_input or {}), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return IpBanManagerOptionsFlow()


class IpBanManagerOptionsFlow(OptionsFlow):
    """Opzioni modificabili dopo l'installazione."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            options, errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(data=options)
        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(user_input or dict(self.config_entry.options)),
            errors=errors,
        )
