# Reef blueprints 🐬
> Teil des [**ReefTech Project Ecosystem**](https://elwinmage.github.io/reeftank/)
>
> <a href="https://elwinmage.github.io/elwintech/de/"><img src="https://raw.githubusercontent.com/Elwinmage/elwintech/main/assets/icones/ha-house-view-component.webp" height="24" align="absmiddle" alt="ElwinTech" /></a> ReefTech ist der Aquarium-Bereich von [**ElwinTech**](https://elwinmage.github.io/elwintech/de/) — das ganze Haus in Home Assistant, mit seiner animierten 3D-Ansicht.
<p align="center">
  <img src="https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/icon.png"  width="50%"/>
</p>

[![GH-release](https://img.shields.io/github/v/release/Elwinmage/ha-reef-blueprints.svg?style=flat-square)](https://github.com/Elwinmage/ha-reef-blueprints/releases)
[![Ruff Status](https://github.com/Elwinmage/ha-reef-blueprints/actions/workflows/main.yml/badge.svg)](https://github.com/Elwinmage/ha-reef-blueprints/actions/workflows/main.yml)
[![Validate blueprints](https://github.com/Elwinmage/ha-reef-blueprints/actions/workflows/validate.yml/badge.svg)](https://github.com/Elwinmage/ha-reef-blueprints/actions/workflows/validate.yml)
[![GH-last-commit](https://img.shields.io/github/last-commit/Elwinmage/ha-reef-blueprints.svg?style=flat-square)](https://github.com/Elwinmage/ha-reef-blueprints/commits/main)
[![GitHub Clones](https://img.shields.io/badge/dynamic/json?color=success&label=Clone&query=count&url=https://gist.githubusercontent.com/Elwinmage/b4d01d48acce8199974b015b9ea23b3b/raw/clone.json&logo=github)](https://github.com/MShawon/github-clone-count-badge)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![BuyMeCoffee](https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?style=flat-square)](https://paypal.me/Elwinmage)

# Verfügbare Sprachen: [<img src="https://flagicons.lipis.dev/flags/4x3/gb.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/README.md) [<img src="https://flagicons.lipis.dev/flags/4x3/fr.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/doc/fr/README.fr.md) <img src="https://flagicons.lipis.dev/flags/4x3/de.svg" width="5%"/> [<img src="https://flagicons.lipis.dev/flags/4x3/es.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/doc/es/README.es.md) [<img src="https://flagicons.lipis.dev/flags/4x3/it.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/doc/it/README.it.md) [<img src="https://flagicons.lipis.dev/flags/4x3/nl.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/doc/nl/README.nl.md) [<img src="https://flagicons.lipis.dev/flags/4x3/pl.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/doc/pl/README.pl.md) [<img src="https://flagicons.lipis.dev/flags/4x3/pt.svg" width="5%"/>](https://github.com/Elwinmage/ha-reef-blueprints/blob/main/doc/pt/README.pt.md)

Home-Assistant-Automatisierungs-Blueprints für das ReefTech-Ökosystem. Sie benachrichtigen Sie auf dem Telefon über **überfällige Wartungen** und **nicht erreichbare Geräte**, unabhängig davon, aus welcher Integration Ihre Technik stammt, **testen Ihre Heizer** einzeln und **überwachen Ihre Relais** auf ein Gerät, das nach dem Ausschalten weiter Strom zieht.

<!-- ecosystem:start -->

## Verwandte Projekte

Die ReefTech-Projekte greifen ineinander: die Integrationen bringen Ihre Geräte in Home Assistant, die Karte zeigt und steuert sie, und das Backup hält sie bei einem Stromausfall am Laufen. Jedes funktioniert auch für sich allein.

<p align="center"><a href="https://elwinmage.github.io/reeftank/"><img src="https://raw.githubusercontent.com/Elwinmage/reeftank/main/assets/flower/ecosystem-flower.png" width="480" alt="ReefTech project ecosystem" /></a></p>

<table>
  <tr>
    <th width="100px"></th>
    <th>Projekt</th>
    <th>Funktion</th>
    <th>Arbeitet mit</th>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-reefbeat-component/main/icon.png" width="64" alt="ha-reefbeat-component" /></td>
    <td>🐠<br /><a href="https://github.com/Elwinmage/ha-reefbeat-component"><b>ha-reefbeat-component</b></a></td>
    <td>Red Sea ReefBeat-Geräte, lokal gesteuert ohne Cloud: ReefATO+, ReefControl, ReefControl-Power, ReefDose, ReefLed, ReefMat, ReefRun und ReefWave.<br />Alarm-Blueprint für abweichende Modi, Kalibrierungen und niedrigen Akkustand. <a href="https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reefbeat-component/refs/heads/main/blueprints/automation/redsea_alerts.en.yaml"><img src="https://my.home-assistant.io/badges/blueprint_import.svg" alt="Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled." /></a></td>
    <td>ha-reef-card</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-aquamedic-component/main/icon.png" width="64" alt="ha-aquamedic-component" /></td>
    <td>🌊<br /><a href="https://github.com/Elwinmage/ha-aquamedic-component"><b>ha-aquamedic-component</b></a></td>
    <td>Aqua Medic-Pumpen über die Gizwits-Cloud-API: EcoDrift- und SmartDrift-Strömungspumpen, DC Runner Rückförder- und Abschäumerpumpen, Reefdoser EVO 1, EVO 3 und EVO 5 Dosierpumpen.</td>
    <td>ha-reef-card</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-vson-component/main/icon.png" width="64" alt="ha-vson-component" /></td>
    <td>🐟<br /><a href="https://github.com/Elwinmage/ha-vson-component"><b>ha-vson-component</b></a></td>
    <td>VSON-Futterautomaten über die VSON-Cloud-API: der WP8621 (Füttern, Akku, Warnung bei wenig Futter) und generische Erkennung jedes anderen VSON-Geräts. Der WP8621 kann auch vollständig lokal mit ESPHome laufen.</td>
    <td>ha-reef-card</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-reef-maintenance-component/main/icon.png" width="64" alt="ha-reef-maintenance-component" /></td>
    <td>🐙<br /><a href="https://github.com/Elwinmage/ha-reef-maintenance-component"><b>ha-reef-maintenance-component</b></a></td>
    <td>Reinigungs- und Verschleißverfolgung für Geräte, die Home Assistant nicht erreicht: Strömungspumpen, Rückförderpumpen, Abschäumer, Reaktoren, alles was von Hand gewartet wird.</td>
    <td>ha-reef-card</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-reef-card/main/icon.png" width="64" alt="ha-reef-card" /></td>
    <td>🪸<br /><a href="https://github.com/Elwinmage/ha-reef-card"><b>ha-reef-card</b></a></td>
    <td>Interaktive grafische Ansicht jedes Geräts auf Ihrem Dashboard und der einzige Weg, erweiterte Zeitpläne zu bearbeiten. Liest die vier Integrationen über den gemeinsamen <code>reef_role</code>-Vertrag, ohne Konfiguration auf Kartenseite. Zeichnet außerdem die Energieflüsse von reefbeatEnergyBackup. Ihre Aquariumkarte erweckt Ihr Becken mit ha-reeftank-component zum Leben.</td>
    <td>alle vier Integrationen und ha-reeftank-component für das Aquarium</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-reeftank-component/main/icon.png" width="64" alt="ha-reeftank-component" /></td>
    <td>🐟<br /><a href="https://github.com/Elwinmage/ha-reeftank-component"><b>ha-reeftank-component</b></a></td>
    <td>Ein lebendiges Bild Ihres Beckens auf dem Dashboard: Ihr Foto, beleuchtet von Ihren echten Lampen, mit animierten Fischen und Korallen und Ihren Geräten und Entitäten darauf. Speichert die Aquarien und ihren Besatz, protokolliert die Fütterungen.</td>
    <td>ha-reef-card</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/reeftank-catalog/main/icon.png" width="64" alt="reeftank-catalog" /></td>
    <td>🐡<br /><a href="https://github.com/Elwinmage/reeftank-catalog"><b>reeftank-catalog</b></a></td>
    <td>Fische, Korallen und Texturen der Aquariumkarte, von ha-reeftank-component heruntergeladen und aktuell gehalten.</td>
    <td>ha-reeftank-component</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/reef-colorimeter/main/icon.png" width="64" alt="reef-colorimeter" /></td>
    <td>🧪<br /><a href="https://github.com/Elwinmage/reef-colorimeter"><b>reef-colorimeter</b></a></td>
    <td>Eine 3D-gedruckte Kammer und eine ESP32-S3-Kamera, die kolorimetrische Wassertests (Nitrat, Nitrit, Iod…) anstelle des Auges lesen, allein oder aus Home Assistant. Die Werte werden in ha-reeftank-component gespeichert, mit ihrer Tendenz und der Dosis, die eine ReefDose oder ein Reefdoser EVO in assistierter Dosierung daraus vorschlägt, angewendet nach Ihrem Ja.</td>
    <td>ha-reeftank-component, und ha-reefbeat-component oder ha-aquamedic-component für die assistierte Dosierung</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/icon.png" width="64" alt="ha-reef-blueprints" /></td>
    <td>🐬<br /><b>ha-reef-blueprints</b><br /><i>(dieses Repository)</i></td>
    <td>Automatisierungs-Blueprints für das gesamte Ökosystem: überfällige Wartungen, über den <code>reef_role</code>-Vertrag gefunden, nicht mehr erreichbare Geräte, ein regelmäßiger Heizertest und eine Relaisüberwachung. Acht Sprachen.</td>
    <td>alle vier Integrationen</td>
  </tr>
  <tr>
    <td><img src="https://raw.githubusercontent.com/Elwinmage/reefbeatEnergyBackup/main/icon.png" width="64" alt="reefbeatEnergyBackup" /></td>
    <td>⚡<br /><a href="https://github.com/Elwinmage/reefbeatEnergyBackup"><b>reefbeatEnergyBackup</b></a></td>
    <td>Batterie-Backup bei Stromausfall. Ein 24V LiFePO₄-Pack, gesteuert von einem Raspberry Pi, mit schrittweiser Reduzierung der Pumpendrehzahl je nach Ladezustand.</td>
    <td>eigenständig oder zusammen mit ha-reefbeat-component und ha-reef-card</td>
  </tr>
</table>

Alle zusammen sind auf der [ReefTech-Projektseite](https://elwinmage.github.io/reeftank/) dokumentiert.

<!-- ecosystem:end -->

## Warum ein eigenes Repository

Wartungsaufgaben werden von drei Integrationen veröffentlicht; ein Blueprint, der sie überwacht, gehört zu keiner davon im Besonderen. Er findet die Aufgaben über das gemeinsame `reef_role`-Attribut, sodass eine künftige Integration mit demselben Vertrag abgedeckt ist, ohne dass hier etwas neu veröffentlicht werden müsste.

Meldungen speziell zu Red-Sea-Technik — abweichende Modi, Kalibrierungen, ReefDose-Köpfe, ReefRun-Sensoren — bleiben in [**ReefBeat watch**](https://github.com/Elwinmage/ha-reefbeat-component/tree/main/blueprints/automation), ausgeliefert mit der Integration, die diese Entitäten erzeugt, und mit ihr versioniert.

## Installation

Nichts mehr zu importieren: Jede Integration installiert ihre Blueprints beim Start von Home Assistant, in der Sprache von Home Assistant, unter `blueprints/automation/<Integration>/` — Heizungstest und Relaisüberwachung mit **redsea**, die Wartungsbenachrichtigung mit **reef_maintenance**. Ein Update der Integration aktualisiert sie; ein Blueprint, den Sie ändern oder löschen, bleibt so, wie Sie ihn gelassen haben. Eine früher von hier importierte Kopie wird ebenfalls aktuell gehalten. Die Schaltflächen unten bleiben für eine Installation ohne diese Integrationen.

Sprache wählen und auf die Schaltfläche drücken. Home Assistant öffnet den Importdialog; der Blueprint erscheint danach unter **Einstellungen → Automatisierungen & Szenen → Blueprints**.

| | |
|---|---|
| **English** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.en.yaml) |
| **Français** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.fr.yaml) |
| **Deutsch** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.de.yaml) |
| **Español** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.es.yaml) |
| **Italiano** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.it.yaml) |
| **Nederlands** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.nl.yaml) |
| **Polski** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.pl.yaml) |
| **Português** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_maintenance_notify.pt.yaml) |

Die Sprachen sind getrennte Blueprints: wer zwei importiert, hat zwei Einträge. Home Assistant hat keinen Übersetzungsmechanismus für Blueprints — auch deshalb wird diese Seite generiert statt achtmal geschrieben.

## Was überwacht wird

- **Überfällige Wartung.** Jede Schaltfläche mit einer `reef_role`, die mit `maint_` beginnt; gemeldet wird, sobald ihr `days_left` negativ wird. Keine Konfiguration: die Aufgaben werden gefunden. Jede Aufgabe hat ihren eigenen Benachrichtigungsschalter, den der Blueprint standardmäßig beachtet, damit Sie eine einzelne Arbeit stummschalten können.
- **Nicht erreichbare Geräte.** Ein Gerät wird gemeldet, wenn alle seine Entitäten nicht verfügbar sind. Dies braucht eine ausdrückliche Geräteliste, und der Grund ist wissenswert: Home Assistant entfernt die Attribute einer nicht verfügbaren Entität, `reef_role` verschwindet also genau dann, wenn das Gerät ausfällt. Automatische Erkennung ist hier unmöglich, also wählen Sie selbst.

## Heizungstest

`reef_heater_test` prüft, ob jede Heizung das Becken allein halten kann. Eine Heizung bleibt eingeschaltet, die anderen werden für die Testdauer abgeschaltet, pro Lauf eine Heizung im Wechsel. Das Ergebnis kommt auf Ihr Telefon. Bei zu starkem Abfall oder unter der Abbruchtemperatur endet der Test vorzeitig und stellt die Heizungen wieder her; greift währenddessen etwas anderes in die Heizungen ein, überlässt er diesem die Entscheidung.

Ein Zähler macht das Ergebnis zum Beweis, denn ein warmer Raum kann eine defekte Heizung verbergen. Jede Heizung hat einen eigenen Abschnitt mit ihrem Schalter und, falls der Zähler an einem anderen Gerät hängt, ihrem eigenen Leistungssensor. Er wird für eine Red-Sea-Steckdose oder eine smarte Steckdose automatisch gefunden: Der Test unterscheidet dann eine defekte von einer zu schwachen Heizung, gibt kein Ergebnis, wenn die Heizung nie verbraucht hat, und prüft, ob die abgeschalteten Heizungen wirklich nichts mehr verbrauchen. Eine Heizung an einer Steckdose, die einem Fühler oder Zeitplan folgt, wird abgelehnt: Stellen Sie die Steckdose zuerst auf manuell. Ein optionaler Text-Helfer behält das letzte Ergebnis, sein Verlauf die früheren.

Im Sommer hat eine Heizung nichts zu tun, sobald der Raum die Beckentemperatur oder den Sollwert erreicht, und ein Test würde nichts beweisen: Geben Sie Raumtemperatur und Sollwert an, dann wird der Test übersprungen und meldet das.

Nach einem Neustart von Home Assistant ausgeschaltet gebliebene Heizungen werden zwei Minuten nach dem Start wieder eingeschaltet. Das Deaktivieren der Automatisierung während eines Tests ist der einzige Fall, von dem sie sich nicht erholen kann: Lassen Sie den Test zuerst enden. Um selbst einen Test zu starten, nutzen Sie die Schaltfläche **Ausführen** der Automatisierung für die nächste Heizung im Wechsel, oder senden Sie das Ereignis `reef_heater_test` mit `heater: switch.ihre_heizung`, um eine auszuwählen.

| | |
|---|---|
| **English** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.en.yaml) |
| **Français** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.fr.yaml) |
| **Deutsch** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.de.yaml) |
| **Español** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.es.yaml) |
| **Italiano** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.it.yaml) |
| **Nederlands** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.nl.yaml) |
| **Polski** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.pl.yaml) |
| **Português** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_heater_test.pt.yaml) |

## Relaisüberwachung

`reef_relay_watch` warnt Sie, wenn ein Relais ausgeschaltet ist, sein Gerät aber weiter verbraucht: verklebter Kontakt oder eine Steckdose, die nicht mehr gehorcht. Alle fünf Minuten prüft es jede Steckdose der gewählten ReefControl-Power und jeden Port der gewählten ReefControl sowie hinzugefügte smarte Steckdosen und erkennt auch einen Kontakt, der lange nach dem Abschalten verklebt. Kein Test, es wird nichts geschaltet.

| | |
|---|---|
| **English** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.en.yaml) |
| **Français** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.fr.yaml) |
| **Deutsch** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.de.yaml) |
| **Español** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.es.yaml) |
| **Italiano** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.it.yaml) |
| **Nederlands** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.nl.yaml) |
| **Polski** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.pl.yaml) |
| **Português** | [![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https://raw.githubusercontent.com/Elwinmage/ha-reef-blueprints/main/blueprints/automation/reef_relay_watch.pt.yaml) |

## Gut zu wissen

- Die Automatisierung läuft alle 5 Minuten. Sie durchsucht nur die `button`-Domäne, der Aufwand wächst also nicht mit der Größe Ihrer Installation.
- Empfänger sind notify-Entitäten: ein Telefon, eine als Helfer angelegte Benachrichtigungsgruppe oder jede andere notify-Entität. Mit Namen eingegebene Notify-Aktionen werden ebenfalls akzeptiert, für eine in `configuration.yaml` definierte Gruppe. Legen Sie Ihre Telefone in eine Gruppe und wählen Sie die Gruppe: beim Telefonwechsel ändern Sie die Gruppe, und alle Automatisierungen folgen.
- Die frühere Geräteauswahl funktioniert weiterhin, damit bestehende Automatisierungen weiter benachrichtigen, ist aber veraltet: wählen Sie Ihre Telefone bei den Empfängern und leeren Sie sie. Sie entfällt in einer späteren Version.
- Ein Telefon wird über seine Aktion `notify.mobile_app_*` erreicht, die Home Assistant beim Start registriert: starten Sie Home Assistant einmal neu, nachdem Sie ein Telefon hinzugefügt oder in der App umbenannt haben. Ein nicht mehr vorhandener Empfänger wird ausgelassen und in einer dauerhaften Benachrichtigung gemeldet.
- Auf einem Telefon wird eine Benachrichtigung nach Gerät und Meldungstyp markiert: eine neue Meldung ersetzt die vorige, statt sich zu stapeln. Die anderen notify-Entitäten erhalten Titel und Nachricht.
- Wartungsmeldungen werden in einem einstellbaren Intervall (1–24 h, Standard 4 h) erneut gesendet. Meldungen nicht erreichbarer Geräte werden nur einmal gesendet (`alert_once`).
- Das Android-Kanal-Feld wird von iOS ignoriert. Lassen Sie es unverändert, wenn Sie nur iPhones nutzen.

## Entwicklung

`scripts/gen_blueprints.py` erzeugt die YAML-Dateien aus einer Vorlage und einer Zeichenketten-Tabelle; `scripts/gen_readme.py` tut dasselbe für diese Seite. Bearbeiten Sie die erzeugten Dateien nie: die CI erzeugt sie neu und schlägt fehl, wenn das Ergebnis abweicht.

`scripts/check_blueprints.py` ersetzt die Testsuite. Es parst jede Datei, vergleicht die Eingaben mit der englischen Referenz, prüft ob jede in eine Variable verdrahtet ist, und kompiliert das Jinja — ein unausgeglichenes Tag zeigt sich sonst nur als Automatisierung, die stillschweigend nicht mehr auslöst.
