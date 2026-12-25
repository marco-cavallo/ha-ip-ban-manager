<p align="center"><img src="https://raw.githubusercontent.com/marco-cavallo/ha-ip-ban-manager/main/images/banner.png" alt="IP Ban Manager" width="100%"></p>

[English](README.md) · **Italiano** · [Русский](README.ru.md)

*Integrazione per Home Assistant che registra gli accessi falliti e permette di bannare e sbloccare gli indirizzi IP senza riavviare.*

*By Marco Cavallo*

[![GitHub release](https://img.shields.io/github/v/release/marco-cavallo/ha-ip-ban-manager?style=for-the-badge)](https://github.com/marco-cavallo/ha-ip-ban-manager/releases) [![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=for-the-badge)](https://hacs.xyz/docs/faq/custom_repositories/) [![License](https://img.shields.io/github/license/marco-cavallo/ha-ip-ban-manager?style=for-the-badge)](LICENSE)

---

## Cos'è

Home Assistant sa bannare un IP dopo troppi accessi falliti, ma non conserva lo storico dei tentativi, e per togliere un ban bisogna modificare `ip_bans.yaml` e riavviare. IP Ban Manager aggiunge quello che manca:

- l'elenco di tutti gli accessi falliti: IP, quando, quante volte, quale indirizzo è stato chiesto;
- bannare un IP, tutti insieme, o un IP scritto a mano;
- sbloccare con un clic, con effetto immediato, senza riavvio;
- i tuoi utenti non restano mai chiusi fuori: gli IP usati per un accesso riuscito negli ultimi giorni, la rete di casa e gli IP sempre consentiti non vengono bannati, e se finiscono comunque nel ban vengono sbloccati subito.

Nessun servizio cloud, nessuna dipendenza Python.

## Schermate

<p align="center"><img src="https://raw.githubusercontent.com/marco-cavallo/ha-ip-ban-manager/main/images/ipban-panel.png" alt="Il pannello Ban IP: accessi falliti da decidere, IP bannati e IP fidati dei tuoi utenti." width="100%"></p>
<p align="center"><em>Il pannello Ban IP: accessi falliti da decidere, IP bannati e IP fidati dei tuoi utenti.</em></p>

<sub>Schermate fatte con dati di esempio.</sub>

## Requisiti

Il ban IP di Home Assistant deve essere attivo con una soglia di tentativi (Impostazioni → Sistema → Rete → Ban IP, oppure `ip_ban_enabled: true` e `login_attempts_threshold` sotto `http:`).

## Come funziona

- Gli accessi falliti vengono letti dai messaggi di ban di Home Assistant e salvati in un file locale. Su Home Assistant OS e Supervised all'avvio viene riletto il log di sistema, così i tentativi fatti durante un riavvio (o prima dell'installazione) non vanno persi.
- I ban vengono aggiunti e tolti in memoria e in `ip_bans.yaml`: valgono subito e restano dopo un riavvio.
- Gli IP protetti (fidati, rete di casa, sempre consentiti, Supervisor) non arrivano mai al ban: il loro contatore viene azzerato a ogni tentativo.
- Ogni 5 minuti, e pochi secondi dopo ogni ban automatico, i ban vengono controllati e gli IP protetti sbloccati.

## Pannello

Una pagina **Ban IP** nella barra laterale (solo amministratori) con gli accessi falliti, gli IP bannati, gli IP fidati e un registro delle attività. Dal pannello si può anche creare un'automazione che sblocca gli IP fidati e manda una notifica quando lo fa.

## Entità

| Entità | Descrizione |
|---|---|
| Accessi falliti | IP con accessi falliti |
| IP bannati | IP bannati in questo momento |
| IP fidati | IP dei tuoi utenti |
| Ultimo accesso fallito | Ora dell'ultimo accesso fallito, con IP, host e numero di tentativi |

## Azioni

| Azione | Descrizione |
|---|---|
| `ip_ban_manager.ban_ip` | Banna un IP (`force` banna anche un IP fidato) |
| `ip_ban_manager.unban_ip` | Sblocca un IP |
| `ip_ban_manager.ban_all_failed` | Banna tutti gli IP con accessi falliti non protetti |
| `ip_ban_manager.dismiss_failed` | Nasconde un IP dagli accessi falliti |
| `ip_ban_manager.clear_failed` | Svuota l'elenco degli accessi falliti |
| `ip_ban_manager.unban_trusted` | Sblocca gli IP protetti e restituisce l'elenco degli IP sbloccati |

Eventi: `ip_ban_manager_failed_login`, `ip_ban_manager_banned`, `ip_ban_manager_unbanned`.

## Lingue

Italiano, inglese e russo; le altre lingue usano l'inglese.

## Installazione

**Con un clic:**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=marco-cavallo&repository=ha-ip-ban-manager&category=integration)

dopo l'installazione e il riavvio:

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ip_ban_manager)

**A mano:** HACS → Integrazioni → ⋮ → Repository personalizzati → `https://github.com/marco-cavallo/ha-ip-ban-manager` (categoria: Integrazione). Installa, riavvia Home Assistant, poi Impostazioni → Dispositivi e servizi → Aggiungi integrazione → **IP Ban Manager**.

---

Apache License 2.0 · Copyright 2026 Marco Cavallo. Vedi [NOTICE](NOTICE): l'attribuzione non va rimossa dalle redistribuzioni o dalle opere derivate.
