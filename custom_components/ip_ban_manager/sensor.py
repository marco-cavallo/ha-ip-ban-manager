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
"""Sensori: tentativi falliti, IP bannati, IP fidati, ultimo tentativo.

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import BanManagerConfigEntry
from .const import AUTHOR, DOMAIN, INTEGRATION_NAME, SIGNAL_UPDATE, VERSION

# Negli attributi solo i primi N: gli attributi finiscono nel database.
_ATTR_LIMIT = 20


def _pending(snap: dict[str, Any]) -> list[dict[str, Any]]:
    """Tentativi falliti ancora da decidere: non bannati, non ignorati, non protetti."""
    return [
        f for f in snap["failed"]
        if not f["banned"] and not f["dismissed"] and not f["protected"]
    ]


def _last_failed(snap: dict[str, Any]) -> dict[str, Any] | None:
    return snap["failed"][0] if snap["failed"] else None


@dataclass(frozen=True, kw_only=True)
class BanSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any]]


SENSORS: tuple[BanSensorDescription, ...] = (
    BanSensorDescription(
        key="failed",
        translation_key="failed",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: len(_pending(s)),
        attrs_fn=lambda s: {
            "ips": [
                {"ip": f["ip"], "host": f["host"], "count": f["count"], "last": f["last"]}
                for f in _pending(s)[:_ATTR_LIMIT]
            ],
        },
    ),
    BanSensorDescription(
        key="banned",
        translation_key="banned",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: len(s["banned"]),
        attrs_fn=lambda s: {
            "ips": [b["ip"] for b in s["banned"][:_ATTR_LIMIT]],
            "ban_enabled": s["ban_enabled"],
            "threshold": s["threshold"],
        },
    ),
    BanSensorDescription(
        key="trusted",
        translation_key="trusted",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: len(s["trusted"]),
        attrs_fn=lambda s: {
            "ips": [{"ip": t["ip"], "user": t["user"]} for t in s["trusted"][:_ATTR_LIMIT]],
        },
    ),
    BanSensorDescription(
        key="last_failed",
        translation_key="last_failed",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda s: (
            dt_util.parse_datetime(f["last"]) if (f := _last_failed(s)) and f["last"] else None
        ),
        attrs_fn=lambda s: (
            {"ip": f["ip"], "host": f["host"], "count": f["count"],
             "banned": f["banned"], "protected": f["protected"]}
            if (f := _last_failed(s)) else {}
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BanManagerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(BanSensor(entry, description) for description in SENSORS)


class BanSensor(SensorEntity):
    """Un sensore aggiornato dal manager a ogni cambiamento (niente polling)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: BanSensorDescription

    def __init__(self, entry: BanManagerConfigEntry, description: BanSensorDescription) -> None:
        self.entity_description = description
        self._manager = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=INTEGRATION_NAME,
            manufacturer=AUTHOR,
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self._async_refresh)
        )
        self._async_refresh(write=False)

    @callback
    def _async_refresh(self, write: bool = True) -> None:
        snap = self._manager.snapshot()
        self._attr_native_value = self.entity_description.value_fn(snap)
        self._attr_extra_state_attributes = self.entity_description.attrs_fn(snap)
        if write:
            self.async_write_ha_state()
