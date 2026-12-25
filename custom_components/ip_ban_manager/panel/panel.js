/*
 * Copyright 2026 Marco Cavallo
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
/*
 * IP Ban Manager - pannello laterale
 * By Marco Cavallo
 *
 * Custom element vanilla: nessuna dipendenza esterna, nessuno step di build.
 * Riceve lo stato dall'integrazione con una sottoscrizione WebSocket e si
 * aggiorna da solo a ogni nuovo tentativo fallito, ban o sblocco.
 *
 * Nomi host, URL e user agent arrivano da chi tenta di entrare: sono dati non
 * fidati e passano sempre da esc() prima di finire nell'HTML.
 */

const DOMAIN = "ip_ban_manager";

// ---------------------------------------------------------------- traduzioni
const I18N = {
  en: {
    title: "IP Ban", openMenu: "Open the sidebar", loading: "Loading…", error: "Error", retry: "Retry", by: "By",
    banOn: "Home Assistant ban active · ban after {n} failed attempts", banOnNoLimit: "Home Assistant ban active · automatic ban disabled (threshold off)",
    banOff: "Home Assistant's IP ban is disabled: enable it in Settings → System → Network to ban.",
    banAll: "Ban all ({n})", banAllConfirm: "Ban {n} IP addresses?\n\n{list}",
    tFailed: "Failed logins", tFailedFoot: "to decide · {n} attempts in total", tBanned: "Banned IPs", tTrusted: "Trusted IPs",
    tTrustedFoot: "kept for {n} days", tLast: "Last attempt", none: "none",
    manualTitle: "Ban an IP", manualSub: "The ban works immediately and stays after a restart.", manualPh: "IP address, e.g. 203.0.113.7", ban: "Ban",
    bannedOk: "{ip} banned", alreadyBanned: "{ip} was already banned", unbannedOk: "{ip} unbanned", notBanned: "{ip} was not banned",
    bannedAllOk: "{n} IP banned", nothingToBan: "Nothing to ban",
    failedTitle: "Failed logins", failedSub: "Every attempt with a wrong password or token, kept even after a restart.",
    fPending: "To decide", fAll: "All", fDismissed: "Ignored", search: "Search…", clear: "Clear list",
    clearConfirm: "Clear the failed login list? Banned IPs are kept.",
    ip: "IP address", attempts: "Attempts", last: "Last", request: "Request", state: "State", actions: "",
    noFailed: "No failed login", noFailedSub: "When someone tries to log in with a wrong password, it shows up here.",
    dismiss: "Ignore", restore: "Restore", unban: "Unban",
    sBanned: "Banned", sOpen: "Not banned", sDismissed: "Ignored",
    p_trusted: "Trusted", p_local: "Home network", p_allowed: "Always allowed", p_supervisor: "Supervisor", p_loopback: "Server",
    protectedHint: "Protected: it is never banned",
    trustedBanConfirm: "{ip} is a trusted IP (a user logged in from it recently).\n\nBan it anyway? It will no longer be trusted.",
    localBanHint: "Home network addresses are protected by the options",
    bannedTitle: "Banned IPs", bannedSub: "Unbanning works immediately, without restarting.", since: "Since", bannedBy: "By",
    noBanned: "No banned IP", unbanConfirm: "Unban {ip}?",
    by_ha: "Automatic (threshold)", by_manual: "Manual", by_ban_all: "Ban all", by_unknown: "—",
    trustedTitle: "Trusted IPs", trustedSub: "IPs your users logged in from: they are never banned.",
    user: "User", lastUsed: "Last login", expires: "Trusted until", forget: "Forget",
    forgetConfirm: "Stop trusting {ip}?", noTrusted: "No trusted IP yet",
    protectedNets: "Also protected: {list}", homeNet: "home network",
    autoOff: "Automatic unban is disabled in the options.",
    logTitle: "Activity", noLog: "Nothing yet",
    a_ban: "Banned", a_unban: "Unbanned", a_trust: "New trusted IP", a_untrust: "No longer trusted", a_import: "Import",
    d_import_legacy: "{n} trusted IPs from the pyscript version", d_import_journal: "{n} failed logins from the system log", d_ban_ha: "too many attempts (Home Assistant automatic ban)", d_ban_manual: "manual", d_ban_ban_all: "ban all", d_unban_manual: "manual", d_unban_trusted: "trusted IP (automatic unban)", d_unban_allowed: "always allowed IP (automatic unban)", d_unban_local: "home network (automatic unban)", d_unban_supervisor: "Supervisor (automatic unban)", d_unban_loopback: "server (automatic unban)", d_trust: "successful login by {user}", d_untrust: "removed from trusted IPs", c_app_ios: "iOS app", c_app_android: "Android app", c_browser: "Browser", c_pyscript: "imported from pyscript",
    e_not_loaded: "IP Ban Manager is not loaded (or it is reloading)", e_ban_disabled: "Home Assistant's IP ban is disabled: enable it in Settings → System → Network", e_invalid_ip: "Invalid IP address: {ip}", e_protected_loopback: "{ip} is the server's own address: it cannot be banned", e_protected_supervisor: "{ip} is the Home Assistant Supervisor: it cannot be banned", e_protected_allowed: "{ip} is one of the always allowed IPs", e_protected_local: "{ip} is a home network address, protected by the options", e_protected_trusted: "{ip} is a trusted IP (recent successful login): it would be unbanned at once", e_automation_exists: "The automation already exists", e_notify_unavailable: "Notification not available: {notify}", e_automations_not_list: "automations.yaml is not a list: create the automation by hand", e_automation_not_loaded: "Automation written but not loaded: check that automations.yaml is included in the configuration",
    attemptsN: "{n} attempts", hostUnknown: "no name",
    autoTitle: "Unban automation", autoSub: "Creates an automation that unbans trusted IPs when Home Assistant bans them (and every 15 minutes), and notifies you. You can then edit it like any other automation.",
    autoNotify: "Notify with", autoNoNotify: "No notification", autoPersistent: "Home Assistant notifications",
    autoCreate: "Create automation", autoCreated: "Automation created", autoOn: "Automation active", autoOff2: "Automation turned off",
    autoOffHint: "While it is off, the integration unbans by itself.", autoOpen: "Open",
  },
  it: {
    title: "Ban IP", openMenu: "Apri la barra laterale", loading: "Caricamento…", error: "Errore", retry: "Riprova", by: "By",
    banOn: "Ban di Home Assistant attivo · ban dopo {n} tentativi falliti", banOnNoLimit: "Ban di Home Assistant attivo · ban automatico spento (soglia disattivata)",
    banOff: "Il ban IP di Home Assistant è disattivato: per bannare attivalo in Impostazioni → Sistema → Rete.",
    banAll: "Banna tutti ({n})", banAllConfirm: "Bannare {n} indirizzi IP?\n\n{list}",
    tFailed: "Accessi falliti", tFailedFoot: "da decidere · {n} tentativi in totale", tBanned: "IP bannati", tTrusted: "IP fidati",
    tTrustedFoot: "tenuti per {n} giorni", tLast: "Ultimo tentativo", none: "nessuno",
    manualTitle: "Banna un IP", manualSub: "Il ban vale subito e resta anche dopo un riavvio.", manualPh: "Indirizzo IP, es. 203.0.113.7", ban: "Banna",
    bannedOk: "{ip} bannato", alreadyBanned: "{ip} era già bannato", unbannedOk: "{ip} sbloccato", notBanned: "{ip} non era bannato",
    bannedAllOk: "{n} IP bannati", nothingToBan: "Niente da bannare",
    failedTitle: "Accessi falliti", failedSub: "Ogni tentativo con password o token sbagliati, conservato anche dopo un riavvio.",
    fPending: "Da decidere", fAll: "Tutti", fDismissed: "Ignorati", search: "Cerca…", clear: "Svuota elenco",
    clearConfirm: "Svuotare l'elenco degli accessi falliti? Gli IP bannati restano.",
    ip: "Indirizzo IP", attempts: "Tentativi", last: "Ultimo", request: "Richiesta", state: "Stato", actions: "",
    noFailed: "Nessun accesso fallito", noFailedSub: "Quando qualcuno prova a entrare con una password sbagliata, compare qui.",
    dismiss: "Ignora", restore: "Ripristina", unban: "Sblocca",
    sBanned: "Bannato", sOpen: "Non bannato", sDismissed: "Ignorato",
    p_trusted: "Fidato", p_local: "Rete di casa", p_allowed: "Sempre consentito", p_supervisor: "Supervisor", p_loopback: "Server",
    protectedHint: "Protetto: non viene mai bannato",
    trustedBanConfirm: "{ip} è un IP fidato (un utente ci si è collegato di recente).\n\nBannarlo lo stesso? Non sarà più fidato.",
    localBanHint: "Gli indirizzi della rete di casa sono protetti dalle opzioni",
    bannedTitle: "IP bannati", bannedSub: "Lo sblocco vale subito, senza riavviare.", since: "Dal", bannedBy: "Da",
    noBanned: "Nessun IP bannato", unbanConfirm: "Sbloccare {ip}?",
    by_ha: "Automatico (soglia)", by_manual: "Manuale", by_ban_all: "Banna tutti", by_unknown: "—",
    trustedTitle: "IP fidati", trustedSub: "Gli IP da cui si sono collegati i vostri utenti: non vengono mai bannati.",
    user: "Utente", lastUsed: "Ultimo accesso", expires: "Fidato fino al", forget: "Dimentica",
    forgetConfirm: "Non fidarsi più di {ip}?", noTrusted: "Ancora nessun IP fidato",
    protectedNets: "Protetti anche: {list}", homeNet: "rete di casa",
    autoOff: "Lo sblocco automatico è disattivato nelle opzioni.",
    logTitle: "Attività", noLog: "Ancora niente",
    a_ban: "Bannato", a_unban: "Sbloccato", a_trust: "Nuovo IP fidato", a_untrust: "Non più fidato", a_import: "Importazione",
    d_import_legacy: "{n} IP fidati dalla versione pyscript", d_import_journal: "{n} tentativi falliti dal log di sistema", d_ban_ha: "troppi tentativi (ban automatico di Home Assistant)", d_ban_manual: "manuale", d_ban_ban_all: "banna tutti", d_unban_manual: "manuale", d_unban_trusted: "IP fidato (sblocco automatico)", d_unban_allowed: "IP sempre consentito (sblocco automatico)", d_unban_local: "rete di casa (sblocco automatico)", d_unban_supervisor: "Supervisor (sblocco automatico)", d_unban_loopback: "server (sblocco automatico)", d_trust: "accesso riuscito di {user}", d_untrust: "tolto dagli IP fidati", c_app_ios: "App iOS", c_app_android: "App Android", c_browser: "Browser", c_pyscript: "importato da pyscript",
    e_not_loaded: "IP Ban Manager non è caricato (o si sta ricaricando)", e_ban_disabled: "Il ban IP di Home Assistant è disattivato: attivalo in Impostazioni → Sistema → Rete", e_invalid_ip: "Indirizzo IP non valido: {ip}", e_protected_loopback: "{ip} è l'indirizzo locale del server: non si può bannare", e_protected_supervisor: "{ip} è il Supervisor di Home Assistant: non si può bannare", e_protected_allowed: "{ip} è tra gli IP sempre consentiti", e_protected_local: "{ip} è un indirizzo della rete di casa, protetto dalle opzioni", e_protected_trusted: "{ip} è un IP fidato (accesso riuscito di recente): verrebbe sbloccato subito", e_automation_exists: "L'automazione esiste già", e_notify_unavailable: "Notifica non disponibile: {notify}", e_automations_not_list: "automations.yaml non è un elenco: crea l'automazione a mano", e_automation_not_loaded: "Automazione scritta ma non caricata: controlla che automations.yaml sia incluso nella configurazione",
    attemptsN: "{n} tentativi", hostUnknown: "senza nome",
    autoTitle: "Automazione di sblocco", autoSub: "Crea un'automazione che sblocca gli IP fidati quando Home Assistant li banna (e ogni 15 minuti) e ti avvisa. Poi la puoi modificare come tutte le altre.",
    autoNotify: "Avvisa con", autoNoNotify: "Nessun avviso", autoPersistent: "Notifiche di Home Assistant",
    autoCreate: "Crea automazione", autoCreated: "Automazione creata", autoOn: "Automazione attiva", autoOff2: "Automazione spenta",
    autoOffHint: "Finché è spenta, lo sblocco lo fa l'integrazione da sola.", autoOpen: "Apri",
  },
  ru: {
    title: "Блокировка IP",
    openMenu: "Открыть боковую панель",
    loading: "Загрузка…",
    error: "Ошибка",
    retry: "Повторить",
    by: "Автор",
    banOn: "Блокировка Home Assistant активна · блокировка после {n} неудачных попыток",
    banOnNoLimit: "Блокировка Home Assistant активна · автоблокировка отключена (порог не задан)",
    banOff: "Блокировка IP в Home Assistant отключена: включите её в Настройки → Система → Сеть, чтобы блокировать.",
    banAll: "Заблокировать все ({n})",
    banAllConfirm: "Заблокировать IP-адреса ({n})?\n\n{list}",
    tFailed: "Неудачные входы",
    tFailedFoot: "требуют решения · всего попыток: {n}",
    tBanned: "Заблокированные IP",
    tTrusted: "Доверенные IP",
    tTrustedFoot: "хранятся {n} дн.",
    tLast: "Последняя попытка",
    none: "нет",
    manualTitle: "Заблокировать IP",
    manualSub: "Блокировка действует сразу и сохраняется после перезапуска.",
    manualPh: "IP-адрес, например 203.0.113.7",
    ban: "Заблокировать",
    bannedOk: "{ip} заблокирован",
    alreadyBanned: "{ip} уже был заблокирован",
    unbannedOk: "{ip} разблокирован",
    notBanned: "{ip} не был заблокирован",
    bannedAllOk: "Заблокировано IP: {n}",
    nothingToBan: "Нечего блокировать",
    failedTitle: "Неудачные входы",
    failedSub: "Все попытки с неверным паролем или токеном; хранятся даже после перезапуска.",
    fPending: "Требуют решения",
    fAll: "Все",
    fDismissed: "Игнорируемые",
    search: "Поиск…",
    clear: "Очистить список",
    clearConfirm: "Очистить список неудачных входов? Заблокированные IP останутся.",
    ip: "IP-адрес",
    attempts: "Попытки",
    last: "Последняя",
    request: "Запрос",
    state: "Статус",
    actions: "",
    noFailed: "Неудачных входов нет",
    noFailedSub: "Когда кто-то пытается войти с неверным паролем, это появится здесь.",
    dismiss: "Игнорировать",
    restore: "Вернуть",
    unban: "Разблокировать",
    sBanned: "Заблокирован",
    sOpen: "Не заблокирован",
    sDismissed: "Игнорируется",
    p_trusted: "Доверенный",
    p_local: "Домашняя сеть",
    p_allowed: "Всегда разрешённый",
    p_supervisor: "Supervisor",
    p_loopback: "Сервер",
    protectedHint: "Защищён: никогда не будет заблокирован",
    trustedBanConfirm: "{ip} — доверенный IP (недавно с него входил пользователь).\n\nВсё равно заблокировать? Он перестанет быть доверенным.",
    localBanHint: "Адреса домашней сети защищены настройками",
    bannedTitle: "Заблокированные IP",
    bannedSub: "Разблокировка действует сразу, без перезапуска.",
    since: "С",
    bannedBy: "Кто заблокировал",
    noBanned: "Заблокированных IP нет",
    unbanConfirm: "Разблокировать {ip}?",
    by_ha: "Автоматически (порог)",
    by_manual: "Вручную",
    by_ban_all: "«Заблокировать все»",
    by_unknown: "—",
    trustedTitle: "Доверенные IP",
    trustedSub: "IP, с которых входили ваши пользователи: они никогда не блокируются.",
    user: "Пользователь",
    lastUsed: "Последний вход",
    expires: "Доверен до",
    forget: "Забыть",
    forgetConfirm: "Больше не доверять {ip}?",
    noTrusted: "Доверенных IP пока нет",
    protectedNets: "Также защищены: {list}",
    homeNet: "домашняя сеть",
    autoOff: "Автоматическая разблокировка отключена в настройках.",
    logTitle: "Журнал активности",
    noLog: "Пока ничего",
    a_ban: "Заблокирован",
    a_unban: "Разблокирован",
    a_trust: "Новый доверенный IP",
    a_untrust: "Больше не доверенный",
    a_import: "Импорт",
    d_import_legacy: "{n} доверенных IP из версии для pyscript",
    d_import_journal: "{n} неудачных входов из системного журнала",
    d_ban_ha: "слишком много попыток (автоблокировка Home Assistant)",
    d_ban_manual: "вручную",
    d_ban_ban_all: "«заблокировать все»",
    d_unban_manual: "вручную",
    d_unban_trusted: "доверенный IP (авторазблокировка)",
    d_unban_allowed: "всегда разрешённый IP (авторазблокировка)",
    d_unban_local: "домашняя сеть (авторазблокировка)",
    d_unban_supervisor: "Supervisor (авторазблокировка)",
    d_unban_loopback: "сервер (авторазблокировка)",
    d_trust: "успешный вход: {user}",
    d_untrust: "удалён из доверенных IP",
    c_app_ios: "Приложение iOS",
    c_app_android: "Приложение Android",
    c_browser: "Браузер",
    c_pyscript: "импорт из pyscript",
    e_not_loaded: "IP Ban Manager не загружен (или перезагружается)",
    e_ban_disabled: "Блокировка IP в Home Assistant отключена: включите её в Настройки → Система → Сеть",
    e_invalid_ip: "Неверный IP-адрес: {ip}",
    e_protected_loopback: "{ip} — адрес самого сервера: его нельзя заблокировать",
    e_protected_supervisor: "{ip} — это Home Assistant Supervisor: его нельзя заблокировать",
    e_protected_allowed: "{ip} входит в список всегда разрешённых IP",
    e_protected_local: "{ip} — адрес домашней сети, защищённый настройками",
    e_protected_trusted: "{ip} — доверенный IP (недавний успешный вход): он сразу будет разблокирован",
    e_automation_exists: "Автоматизация уже существует",
    e_notify_unavailable: "Уведомления недоступны: {notify}",
    e_automations_not_list: "automations.yaml не является списком: создайте автоматизацию вручную",
    e_automation_not_loaded: "Автоматизация записана, но не загружена: проверьте, что automations.yaml подключён в конфигурации",
    attemptsN: "Попыток: {n}",
    hostUnknown: "нет имени",
    autoTitle: "Автоматизация разблокировки",
    autoSub: "Создаёт автоматизацию, которая разблокирует доверенные IP, когда Home Assistant их блокирует (и каждые 15 минут), и уведомляет вас. Затем её можно редактировать как любую другую автоматизацию.",
    autoNotify: "Уведомлять через",
    autoNoNotify: "Без уведомления",
    autoPersistent: "Уведомления Home Assistant",
    autoCreate: "Создать автоматизацию",
    autoCreated: "Автоматизация создана",
    autoOn: "Автоматизация включена",
    autoOff2: "Автоматизация выключена",
    autoOffHint: "Пока она выключена, интеграция разблокирует IP сама.",
    autoOpen: "Открыть",
  },
};

// ---------------------------------------------------------------- icone (mdi)
const P = {
  menu: "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z",
  shield: "M12,1L3,5V11C3,16.55 6.84,21.74 12,23C17.16,21.74 21,16.55 21,11V5L12,1Z",
  lock: "M12,17A2,2 0 0,0 14,15C14,13.89 13.1,13 12,13A2,2 0 0,0 10,15A2,2 0 0,0 12,17M18,8A2,2 0 0,1 20,10V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V10C4,8.89 4.9,8 6,8H7V6A5,5 0 0,1 12,1A5,5 0 0,1 17,6V8H18M12,3A3,3 0 0,0 9,6V8H15V6A3,3 0 0,0 12,3Z",
  unlock: "M18,8A2,2 0 0,1 20,10V20A2,2 0 0,1 18,22H6C4.89,22 4,21.1 4,20V10A2,2 0 0,1 6,8H15V6A3,3 0 0,0 12,3A3,3 0 0,0 9,6H7A5,5 0 0,1 12,1A5,5 0 0,1 17,6V8H18M12,17A2,2 0 0,0 14,15A2,2 0 0,0 12,13A2,2 0 0,0 10,15A2,2 0 0,0 12,17Z",
  robot: "M12,2A2,2 0 0,1 14,4C14,4.74 13.6,5.39 13,5.73V7H14A7,7 0 0,1 21,14H22A1,1 0 0,1 23,15V18A1,1 0 0,1 22,19H21V20A2,2 0 0,1 19,22H5A2,2 0 0,1 3,20V19H2A1,1 0 0,1 1,18V15A1,1 0 0,1 2,14H3A7,7 0 0,1 10,7H11V5.73C10.4,5.39 10,4.74 10,4A2,2 0 0,1 12,2M7.5,13A2.5,2.5 0 0,0 5,15.5A2.5,2.5 0 0,0 7.5,18A2.5,2.5 0 0,0 10,15.5A2.5,2.5 0 0,0 7.5,13M16.5,13A2.5,2.5 0 0,0 14,15.5A2.5,2.5 0 0,0 16.5,18A2.5,2.5 0 0,0 19,15.5A2.5,2.5 0 0,0 16.5,13Z",
  account: "M12,4A4,4 0 0,1 16,8A4,4 0 0,1 12,12A4,4 0 0,1 8,8A4,4 0 0,1 12,4M12,14C16.42,14 20,15.79 20,18V20H4V18C4,15.79 7.58,14 12,14Z",
  alert: "M13,14H11V9H13M13,18H11V16H13M1,21H23L12,2L1,21Z",
  info: "M13,9H11V7H13M13,17H11V11H13M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z",
  check: "M12 2C6.5 2 2 6.5 2 12S6.5 22 12 22 22 17.5 22 12 17.5 2 12 2M10 17L5 12L6.41 10.59L10 14.17L17.59 6.58L19 8L10 17Z",
  clock: "M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z",
  close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
  delete: "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z",
};
const icon = (name, cls = "") => `<svg class="ic ${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${P[name]}"/></svg>`;

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[c]));

// ---------------------------------------------------------------- stile
const STYLE = `
:host {
  --bm-font: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --bm-page: #f4f5f2; --bm-card: #fcfcfb; --bm-ink: #0b0b0b; --bm-ink2: #52514e; --bm-muted: #898781;
  --bm-grid: #e1e0d9; --bm-ring: rgba(11,11,11,.08); --bm-accent: #2a78d6;
  --bm-good: #0ca30c; --bm-warn: #fab219; --bm-crit: #d03b3b; --bm-good-ink: #006300; --bm-crit-ink: #a32424;
  --bm-wash: rgba(42,120,214,.08); --bm-crit-wash: rgba(208,59,59,.09); --bm-good-wash: rgba(12,163,12,.09);
  --bm-shadow: 0 1px 2px rgba(11,11,11,.04), 0 8px 24px rgba(11,11,11,.06);
  --bm-hero: linear-gradient(135deg, #1f2a3d 0%, #2c3e5c 55%, #3b5378 100%);
  --bm-radius: 18px;
  display: block; min-height: 100vh; background: var(--bm-page); color: var(--bm-ink);
  font-family: var(--bm-font); -webkit-font-smoothing: antialiased;
}
:host([dark]) {
  --bm-page: #0d0d0d; --bm-card: #1a1a19; --bm-ink: #f0efec; --bm-ink2: #c3c2b7; --bm-muted: #898781;
  --bm-grid: #2c2c2a; --bm-ring: rgba(255,255,255,.08); --bm-accent: #3987e5;
  --bm-good-ink: #3cc13c; --bm-crit-ink: #ef6b6b;
  --bm-wash: rgba(57,135,229,.14); --bm-crit-wash: rgba(239,107,107,.13); --bm-good-wash: rgba(60,193,60,.12);
  --bm-shadow: 0 1px 2px rgba(0,0,0,.4), 0 8px 24px rgba(0,0,0,.35);
  --bm-hero: linear-gradient(135deg, #10161f 0%, #1a2638 55%, #243552 100%);
}
* { box-sizing: border-box; }
.ic { width: 20px; height: 20px; fill: currentColor; flex: none; }
button, input { font: inherit; color: inherit; }

.hero { background: var(--bm-hero); color: #fff; padding: 14px 24px 64px; position: relative; overflow: hidden; }
.hero::after { content: ""; position: absolute; right: -80px; top: -120px; width: 380px; height: 380px; border-radius: 50%;
  background: radial-gradient(circle, rgba(255,255,255,.12), rgba(255,255,255,0) 70%); pointer-events: none; }
.bar { display: flex; align-items: center; gap: 12px; min-height: 48px; position: relative; z-index: 1; }
.icon-btn { background: none; border: 0; padding: 8px; border-radius: 50%; cursor: pointer; display: inline-flex; color: inherit; }
.icon-btn:hover { background: rgba(255,255,255,.14); }
.hero h1 { font-size: 22px; font-weight: 650; margin: 0; letter-spacing: -.2px; }
.hero .sub { opacity: .85; font-size: 13.5px; margin-top: 2px; display: flex; align-items: center; gap: 6px; }
.hero .sub .ic { width: 16px; height: 16px; }
.spacer { flex: 1; }
.hero-btn { display: inline-flex; align-items: center; gap: 8px; border: 0; cursor: pointer; border-radius: 999px;
  padding: 10px 18px 10px 14px; background: #fff; color: #a32424; font-weight: 650; font-size: 14px;
  box-shadow: 0 6px 18px rgba(0,0,0,.18); transition: transform .15s ease, box-shadow .15s ease; }
.hero-btn:hover { transform: translateY(-1px); box-shadow: 0 10px 24px rgba(0,0,0,.22); }
.hero-btn .ic { width: 18px; height: 18px; }

.wrap { max-width: 1240px; margin: -44px auto 0; padding: 0 20px 40px; position: relative; display: grid; gap: 18px; }
.card { background: var(--bm-card); border-radius: var(--bm-radius); box-shadow: var(--bm-shadow); border: 1px solid var(--bm-ring); min-width: 0; }
.tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.tile { padding: 16px 18px; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.tile .lbl { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: var(--bm-ink2); font-weight: 550; }
.tile .lbl .ic { width: 18px; height: 18px; color: var(--bm-muted); }
.tile .val { font-size: 34px; font-weight: 680; letter-spacing: -.8px; line-height: 1.1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tile .val.small { font-size: 20px; letter-spacing: -.2px; padding: 7px 0 4px; }
.tile .foot { font-size: 12.5px; color: var(--bm-ink2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tile.alert { background: linear-gradient(180deg, var(--bm-crit-wash), transparent 75%), var(--bm-card); }
.tile.alert .lbl .ic { color: var(--bm-crit); }

.section { padding: 18px 20px 16px; }
.section-head { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 12px; flex-wrap: wrap; }
.section-head h3 { margin: 0; font-size: 15.5px; font-weight: 650; }
.section-head p { margin: 3px 0 0; font-size: 12.5px; color: var(--bm-ink2); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }

.manual { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.manual input { flex: 1 1 240px; min-width: 0; border: 1px solid var(--bm-grid); background: var(--bm-page); border-radius: 12px;
  padding: 10px 14px; font-size: 14px; outline: none; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.manual input:focus { border-color: var(--bm-accent); box-shadow: 0 0 0 3px var(--bm-wash); }
.btn { display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--bm-ring); background: var(--bm-card); color: var(--bm-ink);
  border-radius: 999px; padding: 6px 12px; font-size: 12.5px; font-weight: 600; cursor: pointer; white-space: nowrap; }
.btn .ic { width: 16px; height: 16px; }
.btn:hover { background: var(--bm-wash); }
.btn.danger { background: var(--bm-crit); border-color: var(--bm-crit); color: #fff; }
.btn.danger:hover { filter: brightness(1.08); }
.btn.big { padding: 10px 18px; font-size: 14px; }
.btn[disabled] { opacity: .45; cursor: default; filter: none; }
.msg { font-size: 13px; margin-top: 10px; display: flex; align-items: center; gap: 6px; }
.msg .ic { width: 16px; height: 16px; }
.msg.ok { color: var(--bm-good-ink); } .msg.err { color: var(--bm-crit-ink); }

.toolbar { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-left: auto; }
.seg { display: inline-flex; background: var(--bm-page); border-radius: 999px; padding: 3px; border: 1px solid var(--bm-ring); }
.seg button { border: 0; background: none; padding: 5px 12px; border-radius: 999px; cursor: pointer; font-size: 12.5px; font-weight: 550; color: var(--bm-ink2); }
.seg button[aria-pressed="true"] { background: var(--bm-accent); color: #fff; }
.search { border: 1px solid var(--bm-ring); background: var(--bm-page); border-radius: 999px; padding: 6px 12px; font-size: 12.5px; width: 160px; outline: none; }
.search:focus { border-color: var(--bm-accent); }

.table-scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th { text-align: left; font-weight: 600; color: var(--bm-muted); font-size: 11.5px; text-transform: uppercase; letter-spacing: .4px; padding: 6px 8px; border-bottom: 1px solid var(--bm-grid); white-space: nowrap; }
td { padding: 9px 8px; border-bottom: 1px solid var(--bm-grid); vertical-align: middle; }
tr:last-child td { border-bottom: 0; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.act { text-align: right; white-space: nowrap; }
td.act .btn + .btn { margin-left: 6px; }
.ipc { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; font-size: 12.5px; white-space: nowrap; }
.host { font-size: 11.5px; color: var(--bm-muted); max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.url { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11.5px; color: var(--bm-ink2); max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.when { white-space: nowrap; color: var(--bm-ink2); }
tr.dim td { opacity: .6; }

.badge { display: inline-flex; align-items: center; gap: 4px; font-size: 11.5px; font-weight: 650; padding: 2px 9px 2px 6px; border-radius: 999px; white-space: nowrap; }
.badge .ic { width: 13px; height: 13px; }
.badge.banned { background: var(--bm-crit-wash); color: var(--bm-crit-ink); }
.badge.protected { background: var(--bm-good-wash); color: var(--bm-good-ink); }
.badge.open { background: var(--bm-wash); color: var(--bm-ink2); }
.badge.dismissed { background: var(--bm-page); color: var(--bm-muted); border: 1px solid var(--bm-ring); }

.note { font-size: 12.5px; color: var(--bm-ink2); margin-top: 10px; display: flex; gap: 6px; align-items: flex-start; }
.note .ic { width: 16px; height: 16px; color: var(--bm-muted); margin-top: 1px; }
.banner { padding: 14px 18px; display: flex; gap: 10px; align-items: center; color: var(--bm-crit-ink); background: var(--bm-crit-wash); }

.auto { margin-top: 14px; padding: 14px 16px; border-radius: 14px; background: var(--bm-page); border: 1px solid var(--bm-ring); display: grid; gap: 10px; }
.auto h4 { margin: 0; font-size: 14px; font-weight: 650; display: flex; align-items: center; gap: 8px; }
.auto h4 .ic { width: 18px; height: 18px; color: var(--bm-accent); }
.auto p { margin: 0; font-size: 12.5px; color: var(--bm-ink2); }
.auto .row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; font-size: 12.5px; }
.auto select { border: 1px solid var(--bm-grid); background: var(--bm-card); border-radius: 10px; padding: 7px 10px; font: inherit; color: inherit; max-width: 100%; }
.btn.primary { background: var(--bm-accent); border-color: var(--bm-accent); color: #fff; }
.btn.primary:hover { filter: brightness(1.08); }
a.btn { text-decoration: none; }
.log { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; font-size: 13px; }
.log li { display: grid; grid-template-columns: 130px 130px 1fr; gap: 10px; padding: 7px 4px; border-bottom: 1px solid var(--bm-grid); align-items: baseline; }
.log li:last-child { border-bottom: 0; }
.log .what { font-weight: 600; }
.log .det { color: var(--bm-ink2); min-width: 0; overflow-wrap: anywhere; }

.empty { padding: 30px 20px; text-align: center; color: var(--bm-ink2); font-size: 13px; }
.empty .big { width: 52px; height: 52px; margin: 0 auto 10px; border-radius: 16px; display: grid; place-items: center; background: var(--bm-good-wash); color: var(--bm-good); }
.empty .big .ic { width: 28px; height: 28px; }
.empty h4 { color: var(--bm-ink); margin: 0 0 4px; font-size: 15px; }
.footer { text-align: center; font-size: 12px; color: var(--bm-muted); padding-top: 4px; }
.err-box { padding: 20px; color: var(--bm-crit-ink); }

@media (max-width: 1000px) { .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } .two { grid-template-columns: 1fr; } }
@media (max-width: 560px) {
  .hero { padding: 10px 16px 60px; } .wrap { padding: 0 12px 32px; }
  .tile .val { font-size: 28px; } .hero-btn span { display: none; } .hero-btn { padding: 10px; }
  .toolbar { margin-left: 0; width: 100%; } .search { flex: 1; width: auto; }
  .log li { grid-template-columns: 1fr; gap: 2px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
`;

// ---------------------------------------------------------------- utilità
function fmt(str, vars = {}) {
  return str.replace(/\{(\w+)\}/g, (_, k) => (vars[k] ?? ""));
}

function relTime(iso, lang) {
  if (!iso) return "";
  // Orologi di browser e server non sono mai identici: niente "tra 3 secondi".
  const diff = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  const rtf = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
  if (diff < 60) return rtf.format(-Math.round(diff), "second");
  if (diff < 3600) return rtf.format(-Math.round(diff / 60), "minute");
  if (diff < 86400) return rtf.format(-Math.round(diff / 3600), "hour");
  return rtf.format(-Math.round(diff / 86400), "day");
}

function dateTime(iso, lang) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(lang, { day: "2-digit", month: "2-digit", year: "2-digit", hour: "2-digit", minute: "2-digit" });
}

// ---------------------------------------------------------------- pannello
class IpBanManagerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._error = null;
    this._filter = "pending";
    this._search = "";
    this._input = "";
    this._msg = null;
    this._busy = false;
    this._unsub = null;
    this._notify = undefined;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const dark = !!hass.themes?.darkMode;
    if (dark !== this.hasAttribute("dark")) this.toggleAttribute("dark", dark);
    if (first) this._subscribe();
  }

  set narrow(v) {
    const changed = this._narrow !== v;
    this._narrow = v;
    if (changed && this._data) this._render();
  }

  connectedCallback() {
    if (this._hass && !this._unsub) this._subscribe();
    // I tempi relativi ("3 minuti fa") invecchiano: un ridisegno al minuto.
    this._timer = setInterval(() => { if (this._data && !this._typing()) this._render(); }, 60000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._unsub?.then((u) => u()).catch(() => {});
    this._unsub = null;
  }

  get _lang() {
    const l = (this._hass?.locale?.language || this._hass?.language || "en").split("-")[0];
    return I18N[l] ? l : "en";
  }

  t(key, vars) { return fmt(I18N[this._lang][key] ?? I18N.en[key] ?? key, vars); }

  // Traduzione con ripiego: se la chiave non c'è si usa il testo dato.
  _tOr(key, vars, fallback) {
    const s = I18N[this._lang][key] ?? I18N.en[key];
    return s === undefined ? fallback : fmt(s, vars);
  }

  // Gli errori dell'integrazione arrivano con una chiave di traduzione.
  _errText(err) {
    const fallback = err?.message || String(err);
    return err?.translation_key ? this._tOr(`e_${err.translation_key}`, err.translation_placeholders || {}, fallback) : fallback;
  }

  // Le voci vecchie del registro hanno il testo in italiano, le nuove un codice.
  _logDetail(e) {
    return e.code ? this._tOr(`d_${e.code}`, e.params || {}, e.code) : (e.detail || "");
  }

  // Il client è un codice (app, browser) o il nome dato dall'app; le voci vecchie hanno il testo.
  _client(c) {
    const old = { "App iOS": "app_ios", "App Android": "app_android", Browser: "browser" };
    return c ? this._tOr(`c_${old[c] || c}`, {}, c) : c;
  }

  _ws(type, extra = {}) { return this._hass.callWS({ type: `${DOMAIN}/${type}`, ...extra }); }

  _subscribe() {
    this._error = null;
    this._unsub = this._hass.connection.subscribeMessage((data) => {
      this._data = data;
      this._error = null;
      if (!this._typing()) this._render();
    }, { type: `${DOMAIN}/subscribe` });
    this._unsub.catch((err) => {
      this._unsub = null;
      this._error = this._errText(err);
      this._render();
    });
    this._render();
  }

  // Un ridisegno durante la digitazione farebbe perdere il cursore.
  _typing() {
    const a = this.shadowRoot.activeElement;
    return !!a && a.tagName === "INPUT" && !!a.value;
  }

  // ------------------------------------------------------------ azioni

  async _act(type, extra, okKey, noKey) {
    if (this._busy) return;
    this._busy = true;
    try {
      const res = await this._ws(type, extra);
      const done = Object.values(res || {})[0];
      if (Array.isArray(done)) {
        this._msg = { ok: true, text: done.length ? this.t("bannedAllOk", { n: done.length }) : this.t("nothingToBan") };
      } else if (okKey) {
        this._msg = { ok: true, text: this.t(done === false && noKey ? noKey : okKey, extra) };
      }
      return true;
    } catch (err) {
      this._msg = { ok: false, text: this._errText(err) };
      return false;
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _ban(ip, row) {
    let force = false;
    if (row?.protected === "trusted") {
      if (!confirm(this.t("trustedBanConfirm", { ip }))) return;
      force = true;
    }
    await this._act("ban", { ip, force }, "bannedOk", "alreadyBanned");
  }

  async _manualBan() {
    const ip = this._input.trim();
    if (!ip) return;
    const row = this._data.failed.find((f) => f.ip === ip) || this._data.trusted.find((t) => t.ip === ip) && { protected: "trusted" };
    let force = false;
    if (row?.protected === "trusted") {
      if (!confirm(this.t("trustedBanConfirm", { ip }))) return;
      force = true;
    }
    if (await this._act("ban", { ip, force }, "bannedOk", "alreadyBanned")) {
      this._input = "";
      this._render();
    }
  }

  _bannable() {
    return this._data.failed.filter((f) => !f.banned && !f.dismissed && !f.protected);
  }

  async _banAll() {
    const list = this._bannable();
    if (!list.length) return;
    const shown = list.slice(0, 15).map((f) => `• ${f.ip}${f.host ? ` (${f.host})` : ""}`).join("\n") + (list.length > 15 ? "\n…" : "");
    if (!confirm(this.t("banAllConfirm", { n: list.length, list: shown }))) return;
    await this._act("ban_all", {});
  }

  // ------------------------------------------------------------ disegno

  _render() {
    const root = this.shadowRoot;
    if (!this._data) {
      const body = this._error
        ? `<div class="card err-box">${esc(this.t("error"))}: ${esc(this._error)} <p><button class="btn" id="retry">${this.t("retry")}</button></p></div>`
        : `<div class="card empty">${this.t("loading")}</div>`;
      root.innerHTML = `<style>${STYLE}</style>${this._heroHtml()}<div class="wrap">${body}</div>`;
      this._bindHero();
      root.getElementById("retry")?.addEventListener("click", () => this._subscribe());
      return;
    }
    const d = this._data;
    root.innerHTML = `<style>${STYLE}</style>
      ${this._heroHtml()}
      <div class="wrap">
        ${d.ban_enabled ? "" : `<div class="card banner">${icon("alert")}<span>${this.t("banOff")}</span></div>`}
        ${this._tilesHtml()}
        <div class="card section">${this._manualHtml()}</div>
        <div class="card section">${this._failedHtml()}</div>
        <div class="two">
          <div class="card section">${this._bannedHtml()}</div>
          <div class="card section">${this._trustedHtml()}</div>
        </div>
        <div class="card section">${this._logHtml()}</div>
        <div class="footer">${esc(d.integration.name)} ${esc(d.integration.version)} · ${this.t("by")} ${esc(d.integration.author)}</div>
      </div>`;
    this._bindHero();
    this._bind();
  }

  _heroHtml() {
    const d = this._data;
    let sub = "";
    if (d) {
      sub = d.ban_enabled
        ? `${icon("shield")}<span>${d.threshold ? this.t("banOn", { n: d.threshold }) : this.t("banOnNoLimit")}</span>`
        : `${icon("alert")}<span>${this.t("banOff")}</span>`;
    }
    const n = d ? this._bannable().length : 0;
    return `<div class="hero">
      <div class="bar">
        ${this._narrow ? `<button class="icon-btn" id="menu" title="${this.t("openMenu")}" aria-label="${this.t("openMenu")}">${icon("menu")}</button>` : ""}
        <div><h1>${this.t("title")}</h1><div class="sub">${sub}</div></div>
        <div class="spacer"></div>
        ${n && d.ban_enabled ? `<button class="hero-btn" id="ban-all" title="${this.t("banAll", { n })}">${icon("lock")}<span>${this.t("banAll", { n })}</span></button>` : ""}
      </div>
    </div>`;
  }

  _bindHero() {
    const root = this.shadowRoot;
    root.getElementById("menu")?.addEventListener("click", () => {
      this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    });
    root.getElementById("ban-all")?.addEventListener("click", () => this._banAll());
  }

  _tilesHtml() {
    const d = this._data;
    const pending = this._bannable();
    const total = d.failed.reduce((s, f) => s + (f.count || 0), 0);
    const last = d.failed[0];
    return `<div class="tiles">
      <div class="card tile ${pending.length ? "alert" : ""}">
        <div class="lbl">${icon("alert")}${this.t("tFailed")}</div>
        <div class="val">${pending.length}</div>
        <div class="foot">${this.t("tFailedFoot", { n: total })}</div>
      </div>
      <div class="card tile">
        <div class="lbl">${icon("lock")}${this.t("tBanned")}</div>
        <div class="val">${d.banned.length}</div>
        <div class="foot">${d.banned[0] ? `${esc(d.banned[0].ip)} · ${esc(relTime(d.banned[0].banned_at, this._lang))}` : this.t("none")}</div>
      </div>
      <div class="card tile">
        <div class="lbl">${icon("account")}${this.t("tTrusted")}</div>
        <div class="val">${d.trusted.length}</div>
        <div class="foot">${this.t("tTrustedFoot", { n: d.options.trusted_days })}</div>
      </div>
      <div class="card tile">
        <div class="lbl">${icon("clock")}${this.t("tLast")}</div>
        <div class="val small">${last ? esc(relTime(last.last, this._lang)) : this.t("none")}</div>
        <div class="foot" title="${esc(last?.host || "")}">${last ? `${esc(last.ip)}${last.host ? ` · ${esc(last.host)}` : ""}` : ""}</div>
      </div>
    </div>`;
  }

  _manualHtml() {
    const m = this._msg;
    return `<div class="section-head"><div><h3>${this.t("manualTitle")}</h3><p>${this.t("manualSub")}</p></div></div>
      <form class="manual" id="manual">
        <input id="ip-input" type="text" inputmode="decimal" autocomplete="off" spellcheck="false"
          placeholder="${this.t("manualPh")}" value="${esc(this._input)}" aria-label="${this.t("ip")}">
        <button class="btn danger big" type="submit" ${this._data.ban_enabled ? "" : "disabled"}>${icon("lock")}${this.t("ban")}</button>
      </form>
      ${m ? `<div class="msg ${m.ok ? "ok" : "err"}" role="status">${icon(m.ok ? "check" : "alert")}${esc(m.text)}</div>` : ""}`;
  }

  _stateBadge(f) {
    if (f.banned) return `<span class="badge banned">${icon("lock")}${this.t("sBanned")}</span>`;
    if (f.protected) return `<span class="badge protected" title="${this.t("protectedHint")}">${icon("shield")}${this.t(`p_${f.protected}`)}</span>`;
    if (f.dismissed) return `<span class="badge dismissed">${this.t("sDismissed")}</span>`;
    return `<span class="badge open">${icon("unlock")}${this.t("sOpen")}</span>`;
  }

  _failedRows() {
    const q = this._search.trim().toLowerCase();
    return this._data.failed.filter((f) => {
      if (this._filter === "pending" && (f.banned || f.dismissed || f.protected)) return false;
      if (this._filter === "dismissed" && !f.dismissed) return false;
      if (!q) return true;
      return [f.ip, f.host, f.ua, ...(f.urls || [])].some((v) => String(v || "").toLowerCase().includes(q));
    });
  }

  _failedHtml() {
    const d = this._data;
    const rows = this._failedRows();
    const filters = [["pending", "fPending"], ["all", "fAll"], ["dismissed", "fDismissed"]];
    const head = `<div class="section-head">
      <div><h3>${this.t("failedTitle")}</h3><p>${this.t("failedSub")}</p></div>
      <div class="toolbar">
        <div class="seg" role="group">${filters.map(([k, l]) => `<button data-filter="${k}" aria-pressed="${this._filter === k}">${this.t(l)}</button>`).join("")}</div>
        <input class="search" id="search" type="search" placeholder="${this.t("search")}" value="${esc(this._search)}" aria-label="${this.t("search")}">
        ${d.failed.length ? `<button class="btn" id="clear" title="${this.t("clear")}">${icon("delete")}${this.t("clear")}</button>` : ""}
      </div>
    </div>`;
    if (!rows.length) {
      return `${head}<div class="empty"><div class="big">${icon("check")}</div><h4>${this.t("noFailed")}</h4>${d.failed.length ? "" : `<div>${this.t("noFailedSub")}</div>`}</div>`;
    }
    return `${head}<div class="table-scroll"><table>
      <thead><tr><th>${this.t("ip")}</th><th class="num">${this.t("attempts")}</th><th>${this.t("last")}</th><th>${this.t("request")}</th><th>${this.t("state")}</th><th></th></tr></thead>
      <tbody>${rows.map((f) => `<tr class="${f.dismissed && !f.banned ? "dim" : ""}">
        <td><div class="ipc">${esc(f.ip)}</div><div class="host" title="${esc(f.host || "")}">${esc(f.host || this.t("hostUnknown"))}</div></td>
        <td class="num">${f.count}</td>
        <td class="when" title="${esc(dateTime(f.last, this._lang))}">${esc(relTime(f.last, this._lang))}</td>
        <td><div class="url" title="${esc((f.urls || []).join("\n"))}">${esc((f.urls || [])[0] || "—")}</div><div class="host" title="${esc(f.ua || "")}">${esc(f.ua || "")}</div></td>
        <td>${this._stateBadge(f)}</td>
        <td class="act">${this._failedActions(f)}</td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  _failedActions(f) {
    const ip = esc(f.ip);
    if (f.banned) return `<button class="btn" data-unban="${ip}">${icon("unlock")}${this.t("unban")}</button>`;
    const out = [];
    const canBan = this._data.ban_enabled && (!f.protected || f.protected === "trusted");
    if (canBan) out.push(`<button class="btn danger" data-ban="${ip}">${icon("lock")}${this.t("ban")}</button>`);
    if (f.dismissed) out.push(`<button class="btn" data-restore="${ip}">${this.t("restore")}</button>`);
    else if (!f.protected) out.push(`<button class="btn" data-dismiss="${ip}">${icon("close")}${this.t("dismiss")}</button>`);
    return out.join("");
  }

  _bannedHtml() {
    const d = this._data;
    const head = `<div class="section-head"><div><h3>${this.t("bannedTitle")}</h3><p>${this.t("bannedSub")}</p></div></div>`;
    if (!d.banned.length) return `${head}<div class="empty"><div class="big">${icon("check")}</div><h4>${this.t("noBanned")}</h4></div>`;
    return `${head}<div class="table-scroll"><table>
      <thead><tr><th>${this.t("ip")}</th><th>${this.t("since")}</th><th>${this.t("bannedBy")}</th><th></th></tr></thead>
      <tbody>${d.banned.map((b) => `<tr>
        <td><div class="ipc">${esc(b.ip)}</div><div class="host" title="${esc(b.host || "")}">${esc(b.host || "")}${b.count ? `${b.host ? " · " : ""}${this.t("attemptsN", { n: b.count })}` : ""}</div></td>
        <td class="when" title="${esc(relTime(b.banned_at, this._lang))}">${esc(dateTime(b.banned_at, this._lang))}</td>
        <td class="when">${this.t(`by_${b.by || "unknown"}`)}</td>
        <td class="act"><button class="btn" data-unban="${esc(b.ip)}">${icon("unlock")}${this.t("unban")}</button></td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  _trustedHtml() {
    const d = this._data;
    const o = d.options;
    const nets = [...(o.protect_local ? [this.t("homeNet")] : []), ...o.always_allowed];
    const notes = `${nets.length ? `<div class="note">${icon("shield")}<span>${esc(this.t("protectedNets", { list: nets.join(", ") }))}</span></div>` : ""}
      ${o.auto_unban ? "" : `<div class="note">${icon("info")}<span>${this.t("autoOff")}</span></div>`}`;
    const head = `<div class="section-head"><div><h3>${this.t("trustedTitle")}</h3><p>${this.t("trustedSub")}</p></div></div>`;
    const auto = this._automationHtml();
    if (!d.trusted.length) return `${head}<div class="empty"><h4>${this.t("noTrusted")}</h4></div>${notes}${auto}`;
    return `${head}<div class="table-scroll"><table>
      <thead><tr><th>${this.t("ip")}</th><th>${this.t("lastUsed")}</th><th>${this.t("expires")}</th><th></th></tr></thead>
      <tbody>${d.trusted.map((t) => `<tr>
        <td><div class="ipc">${esc(t.ip)}</div><div class="host">${esc([t.user, this._client(t.client)].filter(Boolean).join(" · "))}</div></td>
        <td class="when" title="${esc(dateTime(t.last_used, this._lang))}">${esc(relTime(t.last_used, this._lang))}</td>
        <td class="when">${esc(dateTime(t.expires, this._lang))}</td>
        <td class="act"><button class="btn" data-forget="${esc(t.ip)}" title="${this.t("forget")}">${icon("close")}${this.t("forget")}</button></td>
      </tr>`).join("")}</tbody></table></div>${notes}${auto}`;
  }

  _automationHtml() {
    const d = this._data;
    const a = d.automation;
    if (a) {
      const on = a.state === "on";
      return `<div class="auto">
        <h4>${icon("robot")}${on ? this.t("autoOn") : this.t("autoOff2")}</h4>
        <p>${esc(a.name || a.entity_id)}${on ? "" : ` · ${this.t("autoOffHint")}`}</p>
        <div class="row"><a class="btn" href="/config/automation/edit/${encodeURIComponent(a.id)}" target="_top">${this.t("autoOpen")}</a></div>
      </div>`;
    }
    const targets = d.notify_targets || [];
    // Di default il primo telefono (notify.mobile_app_*), altrimenti le notifiche di HA.
    if (this._notify === undefined) this._notify = targets.find((t) => t.startsWith("notify.mobile_app_")) || "persistent_notification";
    const label = (t) => t === "persistent_notification" ? this.t("autoPersistent") : t.replace(/^notify\./, "");
    return `<div class="auto">
      <h4>${icon("robot")}${this.t("autoTitle")}</h4>
      <p>${this.t("autoSub")}</p>
      <div class="row">
        <label for="auto-notify">${this.t("autoNotify")}</label>
        <select id="auto-notify">
          <option value="" ${this._notify === "" ? "selected" : ""}>${this.t("autoNoNotify")}</option>
          ${targets.map((t) => `<option value="${esc(t)}" ${this._notify === t ? "selected" : ""}>${esc(label(t))}</option>`).join("")}
        </select>
        <button class="btn primary" id="auto-create">${icon("robot")}${this.t("autoCreate")}</button>
      </div>
    </div>`;
  }

  _logHtml() {
    const log = this._data.log || [];
    const head = `<div class="section-head"><div><h3>${this.t("logTitle")}</h3></div></div>`;
    if (!log.length) return `${head}<div class="empty">${this.t("noLog")}</div>`;
    return `${head}<ul class="log">${log.slice(0, 30).map((e) => `<li>
      <span class="when" title="${esc(relTime(e.time, this._lang))}">${esc(dateTime(e.time, this._lang))}</span>
      <span class="what">${this.t(`a_${e.action}`)}${e.ip ? ` <span class="ipc">${esc(e.ip)}</span>` : ""}</span>
      <span class="det">${esc(this._logDetail(e))}</span></li>`).join("")}</ul>`;
  }

  _bind() {
    const root = this.shadowRoot;
    const input = root.getElementById("ip-input");
    input?.addEventListener("input", (e) => { this._input = e.target.value; });
    root.getElementById("manual")?.addEventListener("submit", (e) => { e.preventDefault(); this._manualBan(); });

    const search = root.getElementById("search");
    search?.addEventListener("input", (e) => {
      this._search = e.target.value;
      const pos = e.target.selectionStart;
      this._render();
      const again = this.shadowRoot.getElementById("search");
      again.focus();
      again.setSelectionRange(pos, pos);
    });
    root.querySelectorAll("[data-filter]").forEach((b) => b.addEventListener("click", () => { this._filter = b.dataset.filter; this._render(); }));
    root.getElementById("clear")?.addEventListener("click", () => {
      if (confirm(this.t("clearConfirm"))) this._act("clear", {});
    });

    root.getElementById("auto-notify")?.addEventListener("change", (e) => { this._notify = e.target.value; });
    root.getElementById("auto-create")?.addEventListener("click", async () => {
      if (await this._act("create_automation", { notify: this._notify || null })) {
        this._msg = { ok: true, text: this.t("autoCreated") };
        this._render();
      }
    });

    const find = (ip) => this._data.failed.find((f) => f.ip === ip);
    root.querySelectorAll("[data-ban]").forEach((b) => b.addEventListener("click", () => this._ban(b.dataset.ban, find(b.dataset.ban))));
    root.querySelectorAll("[data-unban]").forEach((b) => b.addEventListener("click", () => {
      const ip = b.dataset.unban;
      if (confirm(this.t("unbanConfirm", { ip }))) this._act("unban", { ip }, "unbannedOk", "notBanned");
    }));
    root.querySelectorAll("[data-dismiss]").forEach((b) => b.addEventListener("click", () => this._act("dismiss", { ip: b.dataset.dismiss, dismissed: true })));
    root.querySelectorAll("[data-restore]").forEach((b) => b.addEventListener("click", () => this._act("dismiss", { ip: b.dataset.restore, dismissed: false })));
    root.querySelectorAll("[data-forget]").forEach((b) => b.addEventListener("click", () => {
      const ip = b.dataset.forget;
      if (confirm(this.t("forgetConfirm", { ip }))) this._act("forget_trusted", { ip });
    }));
  }
}

customElements.define("ip-ban-manager-panel", IpBanManagerPanel);
