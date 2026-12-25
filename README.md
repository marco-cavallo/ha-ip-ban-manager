<p align="center"><img src="https://raw.githubusercontent.com/marco-cavallo/ha-ip-ban-manager/main/images/banner.png" alt="IP Ban Manager" width="100%"></p>

**English** · [Italiano](README.it.md) · [Русский](README.ru.md)

*Home Assistant integration that records failed logins and lets you ban and unban IP addresses without restarting.*

*By Marco Cavallo*

[![GitHub release](https://img.shields.io/github/v/release/marco-cavallo/ha-ip-ban-manager?style=for-the-badge)](https://github.com/marco-cavallo/ha-ip-ban-manager/releases) [![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=for-the-badge)](https://hacs.xyz/docs/faq/custom_repositories/) [![License](https://img.shields.io/github/license/marco-cavallo/ha-ip-ban-manager?style=for-the-badge)](LICENSE)

---

## What it is

Home Assistant can ban an IP after too many failed logins, but it keeps no history of the attempts, and removing a ban means editing `ip_bans.yaml` and restarting. IP Ban Manager adds what is missing:

- a list of every failed login: IP, when, how many times, which address was requested;
- ban one IP, ban all of them at once, or ban an IP by hand;
- unban with one click; the change applies at once, no restart needed;
- your own users are never locked out: IPs used for a successful login in the last days, the home network and the always-allowed IPs are not banned, and are unbanned at once if they end up banned anyway.

No cloud service, no Python dependencies.

## Screenshots

<p align="center"><img src="https://raw.githubusercontent.com/marco-cavallo/ha-ip-ban-manager/main/images/ipban-panel.png" alt="The IP Bans panel: failed logins to decide on, banned IPs and your users' trusted IPs." width="100%"></p>
<p align="center"><em>The IP Bans panel: failed logins to decide on, banned IPs and your users' trusted IPs.</em></p>

<sub>Screenshots taken with demo data.</sub>

## Requirements

Home Assistant's own IP ban must be enabled with a login attempts threshold (Settings → System → Network → IP ban, or `ip_ban_enabled: true` and `login_attempts_threshold` under `http:`).

## How it works

- Failed logins are read from Home Assistant's own ban messages and kept in a local file. On Home Assistant OS and Supervised, at startup the system log is read again, so attempts made while Home Assistant was restarting (or before the integration was installed) are not lost.
- Bans are added and removed in memory and in `ip_bans.yaml`, so they apply immediately and survive restarts.
- Protected IPs (trusted, home network, always allowed, Supervisor) never reach the ban: their counter is reset at every attempt.
- Every 5 minutes, and a few seconds after each automatic ban, the bans are checked and protected IPs are unbanned.

## Panel

An **IP Bans** page in the sidebar (admin users only) with the failed logins, the banned IPs, the trusted IPs and an activity log. From the panel you can also create an automation that unbans trusted IPs and sends you a notification when it does.

## Entities

| Entity | Description |
|---|---|
| Failed logins | IPs with failed logins |
| Banned IPs | IPs currently banned |
| Trusted IPs | IPs of your users |
| Last failed login | Time of the last failed login, with IP, host and number of attempts |

## Actions

| Action | Description |
|---|---|
| `ip_ban_manager.ban_ip` | Ban an IP (`force` also bans a trusted IP) |
| `ip_ban_manager.unban_ip` | Unban an IP |
| `ip_ban_manager.ban_all_failed` | Ban every IP with failed logins that is not protected |
| `ip_ban_manager.dismiss_failed` | Hide an IP from the failed logins |
| `ip_ban_manager.clear_failed` | Empty the failed login list |
| `ip_ban_manager.unban_trusted` | Unban the protected IPs; returns the list of unbanned IPs |

Events: `ip_ban_manager_failed_login`, `ip_ban_manager_banned`, `ip_ban_manager_unbanned`.

## Languages

English, Italian and Russian; other languages fall back to English.

## Installation

**With one click:**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=marco-cavallo&repository=ha-ip-ban-manager&category=integration)

after installing and restarting:

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ip_ban_manager)

**By hand:** HACS → Integrations → ⋮ → Custom repositories → `https://github.com/marco-cavallo/ha-ip-ban-manager` (category: Integration). Install, restart Home Assistant, then Settings → Devices & services → Add integration → **IP Ban Manager**.

---

Apache License 2.0 · Copyright 2026 Marco Cavallo. See [NOTICE](NOTICE): attribution must not be removed from redistributions or derivative works.
