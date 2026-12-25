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
"""Costanti dell'integrazione IP Ban Manager.

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "ip_ban_manager"
INTEGRATION_NAME: Final = "IP Ban Manager"
AUTHOR: Final = "Marco Cavallo"
VERSION: Final = "0.3.1"

# Opzioni
CONF_TRUSTED_DAYS: Final = "trusted_days"
CONF_AUTO_UNBAN: Final = "auto_unban"
CONF_ALWAYS_ALLOWED: Final = "always_allowed"
CONF_PROTECT_LOCAL: Final = "protect_local"
CONF_PANEL: Final = "panel"

# Un IP da cui un utente si è collegato con successo resta fidato per questi giorni.
DEFAULT_TRUSTED_DAYS: Final = 5
DEFAULT_AUTO_UNBAN: Final = True
DEFAULT_PANEL: Final = True
# Gli IP della rete di casa (compreso il router, che con l'hairpin NAT
# rappresenta tutta la casa) non si bannano mai.
DEFAULT_PROTECT_LOCAL: Final = True

# Ogni quanto si leggono gli accessi riusciti e si controllano i ban.
CHECK_INTERVAL_MINUTES: Final = 5

# Limiti di quanto si conserva, per non far crescere il file all'infinito.
MAX_FAILED_IPS: Final = 500
MAX_URLS_PER_IP: Final = 5
MAX_LOG_ENTRIES: Final = 200
# Un tentativo fallito più vecchio di così sparisce dall'elenco (se non bannato).
FAILED_RETENTION_DAYS: Final = 60

STORAGE_VERSION: Final = 1
STORAGE_KEY: Final = f"{DOMAIN}.data"

# File usato dalla vecchia versione in pyscript: importato una volta sola.
LEGACY_TRUSTED_FILE: Final = "pyscript/ip_fidati.json"

# Logger di Home Assistant che scrive i tentativi falliti e i ban.
BAN_LOGGER: Final = "homeassistant.components.http.ban"

SIGNAL_UPDATE: Final = f"{DOMAIN}_update"

EVENT_FAILED_LOGIN: Final = f"{DOMAIN}_failed_login"
EVENT_BANNED: Final = f"{DOMAIN}_banned"
EVENT_UNBANNED: Final = f"{DOMAIN}_unbanned"

PANEL_URL_PATH: Final = "ip-ban-manager"
# Il titolo nella barra laterale segue la lingua di Home Assistant.
PANEL_TITLES: Final = {"it": "Ban IP", "en": "IP Bans", "ru": "Блокировка IP"}
PANEL_ICON: Final = "mdi:shield-lock-outline"
PANEL_COMPONENT: Final = "ip-ban-manager-panel"
PANEL_MODULE_URL: Final = f"/{DOMAIN}_static/panel.js"
PANEL_MODULE_IMPORT_URL: Final = f"{PANEL_MODULE_URL}?v={VERSION}"
