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
"""Il cuore dell'integrazione: tentativi falliti, ban, IP fidati.

Home Assistant di suo non conserva i tentativi di accesso falliti: tiene solo
un contatore in memoria per IP, che si azzera a ogni riavvio, e scrive una riga
nel log. Qui ascoltiamo quel log (logger `homeassistant.components.http.ban`) e
teniamo un registro permanente, da cui si può bannare un IP alla volta o tutti.

Per bannare usiamo lo stesso gestore dei ban di Home Assistant (memoria +
`ip_bans.yaml`), quindi il ban vale subito e resta dopo un riavvio. Home
Assistant non ha un comando per sbloccare: lo facciamo togliendo l'IP dalla
memoria del gestore e dal file, sempre senza riavvio.

Gli IP "fidati" sono quelli da cui un utente vero si è collegato con successo
negli ultimi giorni (Home Assistant ricorda solo l'ultimo IP di ogni sessione,
per questo li archiviamo). Un IP fidato o protetto non viene mai bannato: il
suo contatore viene azzerato a ogni tentativo fallito, e se finisce comunque
nel ban (per esempio messo a mano nel file) viene sbloccato.

IP Ban Manager - By Marco Cavallo.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from datetime import datetime, timedelta
from ipaddress import IPv4Address, IPv6Address, ip_address, ip_network
import json
import logging
import os
import re
from typing import Any

from homeassistant.components.http.ban import (
    KEY_BAN_MANAGER,
    KEY_FAILED_LOGIN_ATTEMPTS,
    KEY_LOGIN_THRESHOLD,
    IpBanManager,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.hassio import get_supervisor_ip, is_hassio
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, yaml as yaml_util

from .automation import automation_active, automation_status, notify_targets
from .const import (
    BAN_LOGGER,
    CHECK_INTERVAL_MINUTES,
    CONF_ALWAYS_ALLOWED,
    CONF_AUTO_UNBAN,
    CONF_PROTECT_LOCAL,
    CONF_TRUSTED_DAYS,
    DEFAULT_AUTO_UNBAN,
    DEFAULT_PROTECT_LOCAL,
    DEFAULT_TRUSTED_DAYS,
    DOMAIN,
    EVENT_BANNED,
    EVENT_FAILED_LOGIN,
    EVENT_UNBANNED,
    FAILED_RETENTION_DAYS,
    LEGACY_TRUSTED_FILE,
    MAX_FAILED_IPS,
    MAX_LOG_ENTRIES,
    MAX_URLS_PER_IP,
    SIGNAL_UPDATE,
    STORAGE_KEY,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)

type IPAddress = IPv4Address | IPv6Address

# Le due righe che scrive homeassistant/components/http/ban.py.
_FAILED_RE = re.compile(
    r"^Login attempt or request with invalid authentication from "
    r"(?P<host>.*?) \((?P<ip>[0-9A-Fa-f:.]+)\)\."
    r"(?: Requested URL: '(?P<url>.*?)'\. \((?P<ua>.*)\))?"
)
_BANNED_RE = re.compile(r"^Banned IP (?P<ip>\S+) for too many login attempts")
# Una riga del log di sistema (journal) letta dal Supervisor.
_JOURNAL_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+(?:[+-]\d{2}:?\d{2}|Z)?) WARNING \([^)]*\) "
    r"\[homeassistant\.components\.http\.ban\] (?P<msg>.*)$"
)
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
# Quante righe del log di sistema rileggere all'avvio.
_JOURNAL_LINES = 50000

# Dopo un ban automatico di HA aspettiamo che abbia finito di scrivere il file,
# altrimenti la sua riga arriverebbe dopo il nostro sblocco.
_AFTER_BAN_DELAY = 3


def normalize_ip(value: str) -> str:
    """IP in forma canonica (accetta anche IPv4 mappati in IPv6)."""
    addr = ip_address(str(value).strip())
    if isinstance(addr, IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return str(addr)


def parse_allowed(values: Iterable[str]) -> list:
    """Indirizzi e reti (CIDR) sempre consentiti; le voci non valide si scartano."""
    networks = []
    for value in values:
        value = str(value).strip()
        if not value:
            continue
        try:
            networks.append(ip_network(value, strict=False))
        except ValueError:
            _LOGGER.warning("Voce non valida tra gli IP sempre consentiti: %s", value)
    return networks


class _BanLogHandler(logging.Handler):
    """Riceve le righe del logger dei ban e le passa al manager nel loop."""

    def __init__(self, manager: BanManager) -> None:
        super().__init__(logging.WARNING)
        self._manager = manager

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - un messaggio rotto non deve fermare nulla
            return
        self._manager.hass.loop.call_soon_threadsafe(
            self._manager.async_handle_log, message, record.created
        )


class BanManager:
    """Registro dei tentativi falliti, ban e IP fidati."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        # ip -> {host, count, first, last, urls, ua, dismissed}
        self.failed: dict[str, dict[str, Any]] = {}
        # ip -> {user, client, last_used}
        self.trusted: dict[str, dict[str, Any]] = {}
        # ip -> {by, reason, host}: chi ha bannato e perché (HA non lo ricorda)
        self.ban_info: dict[str, dict[str, Any]] = {}
        self.log: list[dict[str, Any]] = []
        self._legacy_imported = False
        # Ultimo tentativo già registrato: il log di sistema si rilegge da lì.
        self._seen_until = 0.0
        self._handler: _BanLogHandler | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._check_lock = asyncio.Lock()

    # ------------------------------------------------------------ opzioni

    @property
    def trusted_days(self) -> int:
        return int(self.entry.options.get(CONF_TRUSTED_DAYS, DEFAULT_TRUSTED_DAYS))

    @property
    def auto_unban(self) -> bool:
        return bool(self.entry.options.get(CONF_AUTO_UNBAN, DEFAULT_AUTO_UNBAN))

    @property
    def protect_local(self) -> bool:
        return bool(self.entry.options.get(CONF_PROTECT_LOCAL, DEFAULT_PROTECT_LOCAL))

    @property
    def always_allowed(self) -> list:
        return parse_allowed(self.entry.options.get(CONF_ALWAYS_ALLOWED, []))

    def _auto_unban_now(self) -> bool:
        """Sblocco interno: spento se lo fa l'automazione creata dal pannello."""
        return self.auto_unban and not automation_active(self.hass)

    # ------------------------------------------------------------ gestore di HA

    @property
    def _app(self):
        return self.hass.http.app

    @property
    def ban_enabled(self) -> bool:
        """Il ban IP di Home Assistant è attivo (impostazioni HTTP)."""
        return KEY_BAN_MANAGER in self._app

    @property
    def threshold(self) -> int | None:
        value = self._app.get(KEY_LOGIN_THRESHOLD)
        return value if value and value > 0 else None

    def _ip_manager(self) -> IpBanManager:
        manager = self._app.get(KEY_BAN_MANAGER)
        if manager is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="ban_disabled",
            )
        return manager

    def banned_lookup(self) -> dict:
        manager = self._app.get(KEY_BAN_MANAGER)
        return manager.ip_bans_lookup if manager is not None else {}

    def is_banned(self, ip: str) -> bool:
        return ip_address(ip) in self.banned_lookup()

    def ha_counter(self, ip: str) -> int:
        """Tentativi falliti che HA conta per l'IP (si azzerano al riavvio)."""
        counters = self._app.get(KEY_FAILED_LOGIN_ATTEMPTS)
        return counters.get(ip_address(ip), 0) if counters is not None else 0

    def protection(self, ip: str) -> str | None:
        """Perché un IP non va bannato: None se si può."""
        addr = ip_address(ip)
        if addr.is_loopback:
            return "loopback"
        if is_hassio(self.hass) and ip == get_supervisor_ip():
            return "supervisor"
        if any(addr in net for net in self.always_allowed):
            return "allowed"
        if self.protect_local and (addr.is_private or addr.is_link_local):
            return "local"
        if ip in self.trusted:
            return "trusted"
        return None

    # ------------------------------------------------------------ avvio e arresto

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.failed = data.get("failed", {})
        self.trusted = data.get("trusted", {})
        self.ban_info = data.get("ban_info", {})
        self.log = [_migrate_log(e) for e in data.get("log", [])]
        self._legacy_imported = data.get("legacy_imported", False)
        self._seen_until = data.get("seen_until", 0.0)
        if not self._legacy_imported:
            await self._async_import_legacy()
        await self._async_import_journal()
        self._seed_from_memory()

    def _data_to_save(self) -> dict[str, Any]:
        return {
            "failed": self.failed,
            "trusted": self.trusted,
            "ban_info": self.ban_info,
            "log": self.log,
            "legacy_imported": self._legacy_imported,
            "seen_until": self._seen_until,
        }

    async def _async_import_legacy(self) -> None:
        """Importa gli IP fidati della vecchia versione in pyscript, se c'era."""
        path = self.hass.config.path(LEGACY_TRUSTED_FILE)

        def _read() -> dict[str, str]:
            if not os.path.exists(path):
                return {}
            with open(path, encoding="utf8") as file:
                return json.load(file)

        try:
            legacy = await self.hass.async_add_executor_job(_read)
        except (OSError, ValueError) as err:
            _LOGGER.warning("Impossibile leggere %s: %s", path, err)
            legacy = {}
        for ip, last_used in legacy.items():
            try:
                ip = normalize_ip(ip)
            except ValueError:
                continue
            self.trusted.setdefault(ip, {"user": None, "client": "pyscript", "last_used": last_used})
        self._legacy_imported = True
        if legacy:
            self._add_log("import", None, "import_legacy", n=len(legacy))

    async def _async_import_journal(self) -> None:
        """Recupera dal log di sistema i tentativi che non abbiamo visto.

        Sono quelli di prima dell'installazione e quelli durante un riavvio.
        Solo su Home Assistant OS / Supervised, dove il log sta nel journal.
        """
        if not is_hassio(self.hass):
            return
        # Una volta per avvio di HA: dopo, i tentativi li vede il gestore del log.
        # Rileggere tutto il log a ogni ricarica delle opzioni la rallenterebbe.
        flag = f"{DOMAIN}_journal_imported"
        if self.hass.data.get(flag):
            return
        self.hass.data[flag] = True
        # Passa dal client ufficiale dell'integrazione Supervisor (socket Unix):
        # usare il token del Supervisor via HTTP è deprecato e smette di
        # funzionare con Home Assistant 2027.6.
        try:
            from aiohasupervisor import SupervisorError
            from aiohasupervisor.models import LogsOptions
            from homeassistant.components.hassio import get_supervisor_client
        except ImportError as err:
            _LOGGER.debug("Client del Supervisor non disponibile: %s", err)
            return
        try:
            client = get_supervisor_client(self.hass)
            lines: list[str] = []
            async with asyncio.timeout(60):
                iterator = await client.homeassistant.logs(
                    LogsOptions(range=f"entries=:-{_JOURNAL_LINES}:", no_colors=True),
                    read_timeout=30,
                )
                try:
                    async for line in iterator:
                        lines.append(line)
                finally:
                    iterator.close()
        except (KeyError, AttributeError, TypeError, SupervisorError, TimeoutError) as err:
            # AttributeError/TypeError: aiohasupervisor troppo vecchio (HA meno recente).
            _LOGGER.debug("Log di sistema non leggibile: %s", err)
            return
        text = "\n".join(lines)

        found = banned = 0
        for line in text.splitlines():
            if "homeassistant.components.http.ban" not in line:
                continue
            match = _JOURNAL_RE.match(_ANSI_RE.sub("", line).strip())
            if not match:
                continue
            local = dt_util.parse_datetime(match["ts"])
            if local is None:
                continue
            # Le versioni recenti scrivono il fuso orario; quelle vecchie no,
            # e allora l'orario è nell'ora locale di Home Assistant.
            if local.tzinfo is None:
                local = local.replace(tzinfo=dt_util.get_default_time_zone())
            created = local.timestamp()
            if created <= self._seen_until:
                continue
            message = match["msg"]
            if failed := _FAILED_RE.match(message):
                self._record_failed(failed, created, seen_before=True)
                found += 1
            elif ban := _BANNED_RE.match(message):
                try:
                    ip = normalize_ip(ban["ip"])
                except ValueError:
                    continue
                self.ban_info.setdefault(ip, {"by": "ha", "reason": "threshold", "host": None})
                banned += 1
            self._seen_until = max(self._seen_until, created)
        if found or banned:
            self._add_log("import", None, "import_journal", n=found)

    def _seed_from_memory(self) -> None:
        """Recupera i tentativi avvenuti prima che l'integrazione partisse.

        Sono i contatori di HA (dall'ultimo riavvio) e le ultime righe che il
        registro di sistema tiene in memoria.
        """
        system_log = self.hass.data.get("system_log")
        records = getattr(system_log, "records", None)
        if records:
            for entry in list(records.values()):
                if getattr(entry, "name", None) != BAN_LOGGER:
                    continue
                for message in list(entry.message):
                    match = _FAILED_RE.match(message)
                    if match and normalize_ip(match["ip"]) not in self.failed:
                        self._record_failed(match, entry.timestamp, seen_before=True)

        counters = self._app.get(KEY_FAILED_LOGIN_ATTEMPTS) or {}
        now = dt_util.utcnow().isoformat()
        for addr, count in list(counters.items()):
            ip = normalize_ip(str(addr))
            record = self.failed.setdefault(ip, self._new_record(None, now))
            record["count"] = max(record["count"], count)

    @callback
    def async_start(self) -> None:
        """Inizia ad ascoltare il log e a controllare periodicamente."""
        self._handler = _BanLogHandler(self)
        logging.getLogger(BAN_LOGGER).addHandler(self._handler)
        self._unsubs.append(
            async_track_time_interval(
                self.hass, self._async_periodic, timedelta(minutes=CHECK_INTERVAL_MINUTES)
            )
        )
        self.hass.async_create_task(self.async_check(), eager_start=False)

    @callback
    def async_stop(self) -> None:
        if self._handler is not None:
            logging.getLogger(BAN_LOGGER).removeHandler(self._handler)
            self._handler = None
        while self._unsubs:
            self._unsubs.pop()()

    async def async_flush(self) -> None:
        await self._store.async_save(self._data_to_save())

    async def _async_periodic(self, _now: datetime) -> None:
        await self.async_check()

    # ------------------------------------------------------------ eventi dal log

    @callback
    def async_handle_log(self, message: str, created: float) -> None:
        self._seen_until = max(self._seen_until, created)
        if match := _FAILED_RE.match(message):
            ip = self._record_failed(match, created)
            # Il contatore di HA è appena stato incrementato: per un IP protetto
            # lo azzeriamo subito, così non arriva mai alla soglia del ban.
            if self.auto_unban and self.protection(ip):
                counters = self._app.get(KEY_FAILED_LOGIN_ATTEMPTS)
                if counters is not None:
                    counters.pop(ip_address(ip), None)
            record = self.failed[ip]
            self.hass.bus.async_fire(
                EVENT_FAILED_LOGIN,
                {
                    "ip": ip,
                    "host": record["host"],
                    "count": record["count"],
                    "url": match["url"],
                    "protected": self.protection(ip),
                },
            )
            self._changed()
        elif match := _BANNED_RE.match(message):
            try:
                ip = normalize_ip(match["ip"])
            except ValueError:
                return
            host = self.failed.get(ip, {}).get("host")
            self.ban_info[ip] = {"by": "ha", "reason": "threshold", "host": host}
            self._add_log("ban", ip, "ban_ha")
            self.hass.bus.async_fire(EVENT_BANNED, {"ip": ip, "by": "ha"})
            self._changed()
            if self._auto_unban_now() and self.protection(ip):
                async_call_later(self.hass, _AFTER_BAN_DELAY, self._async_check_later)

    async def _async_check_later(self, _now: datetime) -> None:
        await self.async_check()

    @staticmethod
    def _new_record(host: str | None, when: str) -> dict[str, Any]:
        return {
            "host": host, "count": 0, "first": when, "last": when,
            "urls": [], "ua": None, "dismissed": False,
        }

    def _record_failed(self, match: re.Match, created: float, seen_before: bool = False) -> str:
        ip = normalize_ip(match["ip"])
        when = dt_util.utc_from_timestamp(created).isoformat()
        host = match["host"] if match["host"] and match["host"] != match["ip"] else None
        record = self.failed.get(ip)
        if record is None:
            record = self.failed[ip] = self._new_record(host, when)
        record["count"] += 1
        record["last"] = max(record["last"] or when, when)
        record["first"] = min(record["first"] or when, when)
        if host:
            record["host"] = host
        if match["url"]:
            urls = [u for u in record["urls"] if u != match["url"]]
            record["urls"] = [match["url"], *urls][:MAX_URLS_PER_IP]
        if match["ua"]:
            record["ua"] = match["ua"][:300]
        # Un IP ignorato che riprova torna in evidenza.
        if not seen_before:
            record["dismissed"] = False
        return ip

    # ------------------------------------------------------------ azioni

    async def async_ban(self, ip: str, by: str = "manual", force: bool = False) -> bool:
        """Banna un IP. False se era già bannato."""
        try:
            ip = normalize_ip(ip)
        except ValueError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="invalid_ip",
                translation_placeholders={"ip": ip},
            ) from err
        manager = self._ip_manager()
        reason = self.protection(ip)
        if reason == "trusted" and force:
            # Bannare un IP fidato vuol dire smettere di fidarsi.
            self.trusted.pop(ip, None)
            reason = None
        if reason:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key=f"protected_{reason}",
                translation_placeholders={"ip": ip},
            )
        addr = ip_address(ip)
        if addr in manager.ip_bans_lookup:
            return False
        await manager.async_add_ban(addr)
        host = self.failed.get(ip, {}).get("host")
        self.ban_info[ip] = {"by": by, "reason": None, "host": host}
        self._add_log("ban", ip, f"ban_{by}")
        self.hass.bus.async_fire(EVENT_BANNED, {"ip": ip, "by": by})
        self._changed()
        return True

    async def async_ban_all(self) -> list[str]:
        """Banna tutti gli IP dei tentativi falliti (non ignorati, non protetti)."""
        banned = []
        for ip, record in list(self.failed.items()):
            if record.get("dismissed") or self.protection(ip) or self.is_banned(ip):
                continue
            if await self.async_ban(ip, by="ban_all"):
                banned.append(ip)
        return banned

    async def async_unban(self, ip: str, reason: str = "manual") -> bool:
        """Sblocca un IP senza riavviare. False se non era bannato."""
        try:
            ip = normalize_ip(ip)
        except ValueError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="invalid_ip",
                translation_placeholders={"ip": ip},
            ) from err
        addr = ip_address(ip)
        manager = self._app.get(KEY_BAN_MANAGER)
        in_memory = manager is not None and manager.ip_bans_lookup.pop(addr, None) is not None
        counters = self._app.get(KEY_FAILED_LOGIN_ATTEMPTS)
        if counters is not None:
            counters.pop(addr, None)
        path = manager.path if manager is not None else self.hass.config.path("ip_bans.yaml")
        in_file = await self.hass.async_add_executor_job(_remove_from_file, path, ip)

        async def _cleanup_again(_now: datetime) -> None:
            # Se HA stava ancora scrivendo il ban nel file, la riga arriva dopo.
            if addr not in self.banned_lookup():
                await self.hass.async_add_executor_job(_remove_from_file, path, ip)

        async_call_later(self.hass, _AFTER_BAN_DELAY + 2, _cleanup_again)
        if not (in_memory or in_file):
            return False
        self.ban_info.pop(ip, None)
        self._add_log("unban", ip, f"unban_{reason}")
        self.hass.bus.async_fire(EVENT_UNBANNED, {"ip": ip, "reason": reason})
        self._changed()
        return True

    @callback
    def async_dismiss(self, ip: str, dismissed: bool = True) -> None:
        ip = normalize_ip(ip)
        if ip in self.failed:
            self.failed[ip]["dismissed"] = dismissed
            self._changed()

    @callback
    def async_clear_failed(self) -> int:
        """Svuota l'elenco dei tentativi falliti, tenendo quelli degli IP bannati."""
        keep = {ip: r for ip, r in self.failed.items() if self.is_banned(ip)}
        removed = len(self.failed) - len(keep)
        self.failed = keep
        self._changed()
        return removed

    @callback
    def async_forget_trusted(self, ip: str) -> None:
        ip = normalize_ip(ip)
        if self.trusted.pop(ip, None) is not None:
            self._add_log("untrust", ip, "untrust")
            self._changed()

    # ------------------------------------------------------------ controllo periodico

    async def async_check(self, force: bool = False) -> list[dict[str, str]]:
        """Aggiorna gli IP fidati e sblocca quelli protetti finiti nel ban.

        Con force sblocca anche se lo sblocco automatico è spento nelle opzioni
        (è il caso dell'azione chiamata da un'automazione).
        Restituisce gli IP sbloccati con il motivo.
        """
        unbanned: list[dict[str, str]] = []
        async with self._check_lock:
            await self._async_update_trusted()
            self._prune()
            if force or self._auto_unban_now():
                for addr in list(self.banned_lookup()):
                    ip = normalize_ip(str(addr))
                    if (reason := self.protection(ip)) and await self.async_unban(ip, reason=reason):
                        info = self.trusted.get(ip, {})
                        unbanned.append({"ip": ip, "reason": reason, "user": info.get("user")})
                counters = self._app.get(KEY_FAILED_LOGIN_ATTEMPTS) or {}
                for addr in list(counters):
                    if self.protection(normalize_ip(str(addr))):
                        counters.pop(addr, None)
            self._changed()
        return unbanned

    async def _async_update_trusted(self) -> None:
        # Le sessioni restano valide per mesi: conta solo l'uso recente.
        cutoff = dt_util.utcnow() - timedelta(days=self.trusted_days)
        for user in await self.hass.auth.async_get_users():
            if user.system_generated or not user.is_active:
                continue
            for token in list(user.refresh_tokens.values()):
                if not token.last_used_ip or token.last_used_at is None:
                    continue
                if token.last_used_at < cutoff:
                    continue
                try:
                    ip = normalize_ip(token.last_used_ip)
                except ValueError:
                    continue
                last_used = token.last_used_at.isoformat()
                current = self.trusted.get(ip)
                entry = {
                    "user": user.name,
                    "client": token.client_name or _client_label(token.client_id),
                    "last_used": last_used,
                }
                if current is None:
                    self._add_log("trust", ip, "trust", user=user.name)
                    self.trusted[ip] = entry
                elif (current.get("last_used") or "") <= last_used:
                    self.trusted[ip] = entry
                elif not current.get("user"):
                    # Le voci importate da pyscript non hanno l'utente: lo si completa.
                    current["user"], current["client"] = entry["user"], entry["client"]

    def _prune(self) -> None:
        now = dt_util.utcnow()
        trusted_cutoff = (now - timedelta(days=self.trusted_days)).isoformat()
        self.trusted = {
            ip: t for ip, t in self.trusted.items()
            if (t.get("last_used") or "") >= trusted_cutoff
        }
        failed_cutoff = (now - timedelta(days=FAILED_RETENTION_DAYS)).isoformat()
        banned = {normalize_ip(str(a)) for a in self.banned_lookup()}
        self.failed = {
            ip: r for ip, r in self.failed.items()
            if ip in banned or (r.get("last") or "") >= failed_cutoff
        }
        if len(self.failed) > MAX_FAILED_IPS:
            ordered = sorted(
                self.failed.items(),
                key=lambda kv: (kv[0] in banned, kv[1].get("last") or ""),
                reverse=True,
            )
            self.failed = dict(ordered[:MAX_FAILED_IPS])
        self.ban_info = {ip: i for ip, i in self.ban_info.items() if ip in banned}

    # ------------------------------------------------------------ utilità

    def _add_log(self, action: str, ip: str | None, code: str, **params: Any) -> None:
        # Si salva un codice, non il testo: il pannello lo traduce nella lingua di chi guarda.
        self.log.insert(0, {
            "time": dt_util.utcnow().isoformat(), "action": action, "ip": ip,
            "code": code, "params": params,
        })
        del self.log[MAX_LOG_ENTRIES:]

    @callback
    def async_notify_changed(self) -> None:
        """Avvisa pannello e sensori (per cambiamenti esterni, es. l'automazione)."""
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    @callback
    def _changed(self) -> None:
        self._store.async_delay_save(self._data_to_save, 5)
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    def snapshot(self) -> dict[str, Any]:
        """Tutto lo stato, nella forma usata da pannello e sensori."""
        lookup = self.banned_lookup()
        banned = []
        for addr, ban in lookup.items():
            ip = normalize_ip(str(addr))
            info = self.ban_info.get(ip, {})
            record = self.failed.get(ip, {})
            banned.append({
                "ip": ip,
                "banned_at": ban.banned_at.isoformat() if ban.banned_at else None,
                "host": info.get("host") or record.get("host"),
                "by": info.get("by"),
                "count": record.get("count"),
                "protected": self.protection(ip),
            })
        banned.sort(key=lambda b: b["banned_at"] or "", reverse=True)
        banned_ips = {b["ip"] for b in banned}

        failed = []
        for ip, record in self.failed.items():
            failed.append({
                "ip": ip, **record,
                "banned": ip in banned_ips,
                "protected": self.protection(ip),
                "ha_count": self.ha_counter(ip),
            })
        failed.sort(key=lambda f: f["last"] or "", reverse=True)

        expires = timedelta(days=self.trusted_days)
        trusted = []
        for ip, info in self.trusted.items():
            last = dt_util.parse_datetime(info.get("last_used") or "")
            trusted.append({
                "ip": ip, **info,
                "expires": (last + expires).isoformat() if last else None,
            })
        trusted.sort(key=lambda t: t["last_used"] or "", reverse=True)

        return {
            "ban_enabled": self.ban_enabled,
            "threshold": self.threshold,
            "options": {
                "trusted_days": self.trusted_days,
                "auto_unban": self.auto_unban,
                "protect_local": self.protect_local,
                "always_allowed": [str(n) for n in self.always_allowed],
            },
            "failed": failed,
            "banned": banned,
            "trusted": trusted,
            "log": self.log[:100],
            "automation": automation_status(self.hass),
            "notify_targets": notify_targets(self.hass),
        }



# Testi delle voci di registro della 0.2 (in italiano), ricondotti ai codici.
_OLD_LOG_TEXT = {
    ("ban", "manuale"): "ban_manual",
    ("ban", "ban_all"): "ban_ban_all",
    ("ban", "troppi tentativi (ban automatico di Home Assistant)"): "ban_ha",
    ("unban", "manuale"): "unban_manual",
    ("unban", "IP fidato (sblocco automatico)"): "unban_trusted",
    ("unban", "IP sempre consentito (sblocco automatico)"): "unban_allowed",
    ("unban", "rete di casa (sblocco automatico)"): "unban_local",
    ("unban", "Supervisor (sblocco automatico)"): "unban_supervisor",
    ("unban", "server (sblocco automatico)"): "unban_loopback",
    ("untrust", "tolto dagli IP fidati"): "untrust",
}
_OLD_LOG_RE = (
    (re.compile(r"(?P<n>\d+) IP fidati dalla versione pyscript$"), "import_legacy"),
    (re.compile(r"(?P<n>\d+) tentativi falliti dal log di sistema$"), "import_journal"),
    (re.compile(r"accesso riuscito di (?P<user>.+)$"), "trust"),
)


def _migrate_log(entry: dict[str, Any]) -> dict[str, Any]:
    """Converte una voce col testo fisso in una col codice; le sconosciute restano."""
    if "code" in entry or "detail" not in entry:
        return entry
    detail = entry["detail"]
    if code := _OLD_LOG_TEXT.get((entry.get("action"), detail)):
        params: dict[str, Any] = {}
    else:
        for regex, code in _OLD_LOG_RE:
            if match := regex.match(detail or ""):
                params = match.groupdict()
                break
        else:
            return entry
    rest = {k: v for k, v in entry.items() if k != "detail"}
    return {**rest, "code": code, "params": params}

def _client_label(client_id: str | None) -> str | None:
    """Tipo di client (codice tradotto dal pannello): l'app ha un URL, il browser l'indirizzo."""
    if not client_id:
        return None
    if "home-assistant.io/iOS" in client_id:
        return "app_ios"
    if "home-assistant.io/android" in client_id:
        return "app_android"
    return "browser"


def _remove_from_file(path: str, ip: str) -> bool:
    """Toglie l'IP da ip_bans.yaml lasciando le altre voci. True se c'era."""
    if not os.path.exists(path):
        return False
    try:
        bans = yaml_util.load_yaml(path) or {}
    except HomeAssistantError as err:
        _LOGGER.error("Impossibile leggere %s: %s", path, err)
        return False
    found = False
    kept = {}
    for key, value in bans.items():
        try:
            same = normalize_ip(str(key)) == ip
        except ValueError:
            same = False
        if same:
            found = True
        else:
            kept[str(key)] = value
    if not found:
        return False
    if kept:
        with open(path, "w", encoding="utf8") as out:
            out.write(yaml_util.dump(kept))
    else:
        # Un file vuoto HA lo segnalerebbe come errore all'avvio; se manca lo ignora.
        os.remove(path)
    return True
