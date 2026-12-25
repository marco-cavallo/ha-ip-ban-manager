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
"""Automazione di sblocco degli IP fidati, creata con un pulsante dal pannello.

Lo sblocco lo fa l'azione `ip_ban_manager.unban_trusted`; l'automazione la
chiama quando Home Assistant banna un IP, ogni 15 minuti e all'avvio, e manda
una notifica con gli IP sbloccati. Essendo un'automazione normale, si vede e
si modifica dalla UI. Quando c'è ed è accesa, l'integrazione non sblocca più
da sola (altrimenti l'automazione non troverebbe mai niente da notificare).

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import yaml as yaml_util

from .const import DOMAIN, EVENT_BANNED

AUTOMATION_ID = f"{DOMAIN}_unban_trusted"
PERSISTENT = "persistent_notification"

_TEXT = {
    "it": {
        "alias": "IP Ban Manager - Sblocco IP fidati",
        "description": (
            "Creata da IP Ban Manager. Sblocca gli IP degli utenti (accessi riusciti negli"
            " ultimi giorni), della rete di casa e quelli sempre consentiti, se finiscono nel ban."
        ),
        "title": "IP sbloccati",
        "message": "sbloccati in automatico",
    },
    "en": {
        "alias": "IP Ban Manager - Unban trusted IPs",
        "description": (
            "Created by IP Ban Manager. Unbans your users' IPs (recent successful logins),"
            " the home network and the always allowed IPs if they end up banned."
        ),
        "title": "IPs unbanned",
        "message": "unbanned automatically",
    },
    "ru": {
        "alias": "IP Ban Manager - Разблокировка доверенных IP",
        "description": (
            "Создано IP Ban Manager. Разблокирует IP ваших пользователей (недавние успешные"
            " входы), домашнюю сеть и всегда разрешённые IP, если они попали в бан."
        ),
        "title": "IP разблокированы",
        "message": "разблокированы автоматически",
    },
}


def automation_entity_id(hass: HomeAssistant) -> str | None:
    return er.async_get(hass).async_get_entity_id("automation", "automation", AUTOMATION_ID)


def automation_status(hass: HomeAssistant) -> dict[str, Any] | None:
    entity_id = automation_entity_id(hass)
    if entity_id is None:
        return None
    state = hass.states.get(entity_id)
    return {
        "entity_id": entity_id,
        "id": AUTOMATION_ID,
        "state": state.state if state else None,
        "name": state.attributes.get("friendly_name") if state else None,
    }


def automation_active(hass: HomeAssistant) -> bool:
    status = automation_status(hass)
    return bool(status and status["state"] == "on")


def notify_targets(hass: HomeAssistant) -> list[str]:
    """Azioni di notifica disponibili (le app del telefono e simili)."""
    services = hass.services.async_services_for_domain("notify")
    targets = sorted(f"notify.{name}" for name in services if name != "send_message")
    return [PERSISTENT, *targets]


def _build(lang: str, notify: str | None) -> dict[str, Any]:
    code = (lang or "en").split("-")[0].lower()
    text = _TEXT.get(code, _TEXT["en"])
    actions: list[dict[str, Any]] = [
        {"action": f"{DOMAIN}.unban_trusted", "response_variable": "risultato"},
    ]
    if notify:
        message = (
            "{% for u in risultato.unbanned %}{{ u.ip }}{% if u.user %} ({{ u.user }}){% endif %}"
            "{% if not loop.last %}, {% endif %}{% endfor %} " + text["message"]
        )
        action = "persistent_notification.create" if notify == PERSISTENT else notify
        actions.append({
            "if": [{
                "condition": "template",
                "value_template": "{{ risultato.unbanned | count > 0 }}",
            }],
            "then": [{"action": action, "data": {"title": text["title"], "message": message}}],
        })
    return {
        "id": AUTOMATION_ID,
        "alias": text["alias"],
        "description": text["description"],
        "mode": "queued",
        "triggers": [
            {"trigger": "event", "event_type": EVENT_BANNED, "id": "ban"},
            {"trigger": "time_pattern", "minutes": "/15", "id": "periodic"},
            {"trigger": "homeassistant", "event": "start", "id": "start"},
        ],
        "conditions": [],
        "actions": actions,
    }


async def async_create_automation(hass: HomeAssistant, notify: str | None) -> str:
    """Scrive l'automazione in automations.yaml (come l'editor della UI) e ricarica."""
    if automation_entity_id(hass):
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="automation_exists",
        )
    if notify and notify not in notify_targets(hass):
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="notify_unavailable",
            translation_placeholders={"notify": notify},
        )
    config = _build(hass.config.language or "en", notify)
    path = hass.config.path("automations.yaml")

    def _write() -> None:
        current: Any = []
        if os.path.exists(path):
            current = yaml_util.load_yaml(path) or []
        if not isinstance(current, list):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="automations_not_list",
            )
        if any(isinstance(a, dict) and a.get("id") == AUTOMATION_ID for a in current):
            return
        current.append(config)
        with open(path, "w", encoding="utf8") as out:
            out.write(yaml_util.dump(current))

    await hass.async_add_executor_job(_write)
    await hass.services.async_call("automation", "reload", blocking=True)
    for _ in range(20):
        if entity_id := automation_entity_id(hass):
            return entity_id
        await asyncio.sleep(0.25)
    raise HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="automation_not_loaded",
    )
