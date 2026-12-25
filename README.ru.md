<p align="center"><img src="https://raw.githubusercontent.com/marco-cavallo/ha-ip-ban-manager/main/images/banner.png" alt="IP Ban Manager" width="100%"></p>

[English](README.md) · [Italiano](README.it.md) · **Русский**

*Интеграция Home Assistant, которая запоминает неудачные попытки входа и позволяет блокировать и разблокировать IP-адреса без перезапуска.*

*Автор: Marco Cavallo*

[![GitHub release](https://img.shields.io/github/v/release/marco-cavallo/ha-ip-ban-manager?style=for-the-badge)](https://github.com/marco-cavallo/ha-ip-ban-manager/releases) [![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=for-the-badge)](https://hacs.xyz/docs/faq/custom_repositories/) [![License](https://img.shields.io/github/license/marco-cavallo/ha-ip-ban-manager?style=for-the-badge)](LICENSE)

---

## Что это

Home Assistant умеет блокировать IP после слишком большого числа неудачных попыток входа, но не хранит историю попыток, а чтобы снять блокировку, нужно править `ip_bans.yaml` и перезапускать Home Assistant. IP Ban Manager добавляет то, чего не хватает:

- список всех неудачных входов: IP, время, сколько раз, какой адрес запрашивался;
- блокировка одного IP, всех сразу или вручную;
- разблокировка в один клик; изменения применяются сразу, без перезапуска;
- ваши пользователи никогда не окажутся заблокированы: IP, с которых был успешный вход за последние дни, домашняя сеть и всегда разрешённые IP не блокируются, а если всё же попали в бан — сразу разблокируются.

Без облачных сервисов и без зависимостей Python.

## Скриншоты

<p align="center"><img src="https://raw.githubusercontent.com/marco-cavallo/ha-ip-ban-manager/main/images/ipban-panel.png" alt="Панель «Блокировка IP»: неудачные входы, требующие решения, заблокированные IP и доверенные IP ваших пользователей." width="100%"></p>
<p align="center"><em>Панель «Блокировка IP»: неудачные входы, требующие решения, заблокированные IP и доверенные IP ваших пользователей.</em></p>

<sub>Скриншоты сделаны на демо-данных.</sub>

## Требования

Встроенная блокировка IP в Home Assistant должна быть включена с порогом числа попыток входа (Настройки → Система → Сеть → Блокировка IP, или `ip_ban_enabled: true` и `login_attempts_threshold` в разделе `http:`).

## Как это работает

- Неудачные входы считываются из собственных сообщений Home Assistant о блокировке и сохраняются в локальном файле. В Home Assistant OS и Supervised при запуске системный журнал читается заново, поэтому попытки, сделанные во время перезапуска Home Assistant (или до установки интеграции), не теряются.
- Блокировки добавляются и удаляются в памяти и в `ip_bans.yaml`, поэтому применяются сразу и сохраняются после перезапуска.
- Защищённые IP (доверенные, домашняя сеть, всегда разрешённые, Supervisor) никогда не попадают в бан: их счётчик сбрасывается при каждой попытке.
- Каждые 5 минут и через несколько секунд после каждой автоматической блокировки выполняется проверка, и защищённые IP разблокируются.

## Панель

Страница **«Блокировка IP»** в боковом меню (только для администраторов) с неудачными входами, заблокированными и доверенными IP и журналом активности. Из панели также можно создать автоматизацию, которая разблокирует доверенные IP и присылает уведомление, когда это делает.

## Сущности

| Сущность | Описание |
|---|---|
| Неудачные входы | IP с неудачными входами |
| Заблокированные IP | IP, которые сейчас заблокированы |
| Доверенные IP | IP ваших пользователей |
| Последний неудачный вход | Время последнего неудачного входа, IP, хост и число попыток |

## Действия

| Действие | Описание |
|---|---|
| `ip_ban_manager.ban_ip` | Заблокировать IP (`force` — даже доверенный) |
| `ip_ban_manager.unban_ip` | Разблокировать IP |
| `ip_ban_manager.ban_all_failed` | Заблокировать все IP с неудачными входами, кроме защищённых |
| `ip_ban_manager.dismiss_failed` | Скрыть IP из списка неудачных входов |
| `ip_ban_manager.clear_failed` | Очистить список неудачных входов |
| `ip_ban_manager.unban_trusted` | Разблокировать защищённые IP; возвращает список разблокированных IP |

События: `ip_ban_manager_failed_login`, `ip_ban_manager_banned`, `ip_ban_manager_unbanned`.

## Языки

Английский, итальянский и русский; для остальных языков используется английский.

## Установка

**В один клик:**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=marco-cavallo&repository=ha-ip-ban-manager&category=integration)

после установки и перезапуска:

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ip_ban_manager)

**Вручную:** HACS → Integrations → ⋮ → Custom repositories → `https://github.com/marco-cavallo/ha-ip-ban-manager` (категория: Integration). Установить, перезапустить Home Assistant, затем Настройки → Устройства и службы → Добавить интеграцию → **IP Ban Manager**.

---

Лицензия Apache 2.0 · Copyright 2026 Marco Cavallo. См. [NOTICE](NOTICE): указание авторства нельзя удалять из перераспределённых копий и производных работ.
