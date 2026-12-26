<!-- =============================================================================
SYNWAVE-CORE
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/SYNWAVE_BANNER.svg" alt="SYNWAVE-CORE banner" width="100%">
</p>

# SYNWAVE-CORE

<p align="center">
  <a href="README.md">English</a> |
  <a href="README_spa.md">Español</a> |
  <b>Deutsch</b> |
  <a href="README_fra.md">Français</a> |
  <a href="README_ita.md">Italiano</a> |
  <a href="README_jpn.md">日本語</a> |
  <a href="README_zho.md">简体中文</a> |
  <a href="README_por.md">Português</a>
</p>

**Das gemeinsame Modell von SYNWAVE: die Verträge und Definitionen, auf denen die anderen Repositorys aufbauen.**

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-D90429.svg" alt="GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/Language-Python-5E656E.svg" alt="Language: Python">
  <img src="https://img.shields.io/badge/Version-0.0.8-D90429.svg" alt="Version: 0.0.8">
  <img src="https://img.shields.io/badge/Maturity-functional-0B0B0D.svg" alt="Maturity: functional">
</p>

---

**Ehrlicher Stand:** Dieses Repository ist in einer frühen Phase. Umgesetzt ist nur, was unten aufgeführt ist, und nichts lief auf echter SYNWAVE-Hardware.

---

## 📋 Auf einen Blick

| | |
|---|---|
| Version | `0.0.8` |
| Reifegrad | Funktionsfähig |
| Technik | Python 3.11+, JSON Schema, OpenAPI 3.1 |
| Ziel | Bibliothek für die anderen Repositorys |
| Lizenz | GPL-3.0-or-later |
| Tests | 256 (`unittest`) |

## 📡 Worum es geht

Das gemeinsame Modell von SYNWAVE: die Verträge und Definitionen, auf denen die anderen Repositorys aufbauen.

SYNWAVE ist ein Projekt für einen digitalen FM- (87-108 MHz) und DAB-Sender und -Steuersender (174-230 MHz) mit HF-Kleinsignalausgang für externe Verstärker. Es sind Entwurfsziele, keine Messwerte.

## 🧩 Architektur

<p align="center">
  <img src="images/architecture.svg" alt="Architektur" width="100%">
</p>

Es hängt von keinem anderen Repository ab. Server, Dienste und Clients übernehmen Nachrichtenformen und Zustandsnamen von hier und teilen so ein Modell.

## 🔧 Was heute vorhanden ist

Ein Python-Paket ohne Abhängigkeiten mit dem gemeinsamen Modell: Telemetriequalität, Fehlercodes, Nachrichtenumschlag, Konfigurationstransaktion, Senderzustände und Sendeerlaubnis, Profilprüfung, Alarme und Ereignisse. Dazu gehören JSON-Schemas, Konformitätsdokumente für jede Sprache, der OpenAPI-Vertrag jeder Route des Servers und der AsyncAPI-Vertrag seiner WebSocket- und MQTT-Nachrichten sowie Tests, die beide Verträge lesen. Die Verträge sind ein Entwurf, beschrieben in `docs/CONTRACTS.md`. Sie unterscheiden eine Anforderung zur HF-Stummschaltung (angefordert, bestätigt oder unbestätigt) von einer bestätigten Stummschaltung, die drei übereinstimmende Messwerte braucht. Es beschreibt außerdem den Programmplan des Servers (keine seiner Routen berührt den Sender), die Regeln für Varianten und Leistungstabelle, die Regeln der externen Zeitreferenz und ihres Freilaufs sowie die Verweigerung eines selbsttätigen Wiederanlaufs nach Stromausfall oder einer Übernahme durch eine Reserveeinheit. Alles nur auf einem Rechner erprobt. Dazu kommen die Regeln eines Standorts im Gleichwellennetz, als Rechnermodell.

Die Verträge decken außerdem den RDS-Editor mit seinem Zeitplan ab, das Anwenden eines Multiplex mit Netzwerkein- und -ausgängen auf die DAB-Kette und die Definitionen der Verbindung zum FPGA (ein Rahmenformat mit CRC, in C++, SystemVerilog und Python). Nur auf einem Rechner geprüft.

Die Verträge umfassen auch das im Werk festgelegte Geräteprofil, die Katastrophenwarnung und den Plan der RDS2-Träger.

## 📊 Projektstatus

| Punkt | Stand |
|---|---|
| Struktur, Tests und CI | 🟡 |
| Funktionen | 🟡 |
| Prüfung auf echter Hardware | 🔴 |

🟡 begonnen, 💡 geplant, 🔴 nicht erfolgt.

## 📂 Aufbau des Repositorys

```text
SYNWAVE-CORE/
├── .github/
│       # Workflows und Vorlagen
├── docs/
│       # Dokumentation und Grafikquellen
├── images/
│       # Banner, Symbol und Grafiken
├── openapi/
│       # API-Beschreibung
├── schemas/
│       # JSON-Schemas
├── src/
│       # Quellcode
├── tests/
│       # Tests
├── tools/
│       # Werkzeuge und Prüfskript
├── README.md, README_deu.md, README_fra.md, README_ita.md
│   README_jpn.md, README_por.md, README_spa.md, README_zho.md
│       # Dieses Dokument in acht Sprachen
├── CODE_OF_CONDUCT.md, CONTRIBUTING.md, SECURITY.md
│   SUPPORT.md
│       # Mitarbeit, Verhalten, Sicherheit und Support
├── .gitattributes, .gitignore
│       # Git-Einstellungen
├── pyproject.toml
│       # Build-Konfiguration
├── build-test.bat, build-test.sh, build.bat, build.sh
│   test.bat, test.sh
│       # Startskripte für Bauen, Testen und Ausführen
├── CHANGELOG.md
│       # Änderungsverlauf
├── LICENSE
│       # Lizenztext
└── synwave.project.json
        # Projektmanifest
```

<p align="center">
  <img src="images/repository-structure.svg" alt="Aufbau des Repositorys" width="100%">
</p>

## 🚀 Erste Schritte

Prüfen Sie das Repository, dann bauen und testen Sie es. Builds laufen auch in GitHub Actions.

```bash
python tools/synwave_ci_validate.py
python -m compileall -q tools tests
python -m unittest discover -s tests -v
```

## 🛡️ Sicherheit

Standardmäßig wird nichts gesendet. Scharfschalten ist vom Konfigurieren getrennt, die unabhängige Hardware-HF-Sperre hat das letzte Wort, und ein veralteter oder fehlender Wert ist unbekannt, nie gültig. Senden erfordert in den meisten Ländern eine Lizenz.

## 🔗 Verwandte Repositorys

**SYNWAVE** besteht aus unabhängigen Repositorys. Jedes hat seine eigene Version, eigene Tests und ein eigenes README; das ist die ganze Familie:

* **SYNWAVE-CORE** (dieses Repository) - Das gemeinsame Modell von SYNWAVE: die Verträge und Definitionen, auf denen die anderen Repositorys aufbauen.
* **[SYNWAVE-DOCS](https://github.com/JuanenRac/SYNWAVE-DOCS)** - Die öffentliche Dokumentation von SYNWAVE und die Werkzeuge, die die Marke zeichnen und die README-Dateien aller Repositorys schreiben.
* **[SYNWAVE-SERVER](https://github.com/JuanenRac/SYNWAVE-SERVER)** - Der Server von SYNWAVE: der einzige Ansprechpunkt der Clients für API, Zustand und Orchestrierung.
* **[SYNWAVE-STUDIO](https://github.com/JuanenRac/SYNWAVE-STUDIO)** - Die Webanwendung, um SYNWAVE von einem Computer aus zu konfigurieren und zu bedienen.
* **[SYNWAVE-HMI](https://github.com/JuanenRac/SYNWAVE-HMI)** - Die lokale Bedienkonsole des Geräts auf einem ESP32-P4-Touchdisplay.
* **[SYNWAVE-HMI-NETWORK](https://github.com/JuanenRac/SYNWAVE-HMI-NETWORK)** - Ein eigenständiges Bedienpult für Werkbank oder Wand: ein 10,1-Zoll-Touchbildschirm mit ESP32-P4, der für sich allein arbeitet und den Server über Ethernet oder WLAN erreicht.
* **[SYNWAVE-ANDROID](https://github.com/JuanenRac/SYNWAVE-ANDROID)** - Die Android-App, um SYNWAVE vom Telefon oder Tablet aus zu überwachen und zu steuern.
* **[SYNWAVE-IOS](https://github.com/JuanenRac/SYNWAVE-IOS)** - Die iPhone-App, um SYNWAVE zu überwachen und zu steuern, eine Portierung der Android-App.
* **[SYNWAVE-WATCH-ANDROID](https://github.com/JuanenRac/SYNWAVE-WATCH-ANDROID)** - Die Wear-OS-App für Warnungen und eine kurze Statusübersicht am Handgelenk.
* **[SYNWAVE-MEDIA](https://github.com/JuanenRac/SYNWAVE-MEDIA)** - Medieneingang: Quellen, Puffer, Resampling und Metadaten vor der Codierung.
* **[SYNWAVE-ENCODER](https://github.com/JuanenRac/SYNWAVE-ENCODER)** - Die projekteigenen Codierungs-Engines von SYNWAVE.
* **[SYNWAVE-MUX](https://github.com/JuanenRac/SYNWAVE-MUX)** - Multiplexing je nach Rundfunkstandard, für FM und DAB.
* **[SYNWAVE-BROADCAST](https://github.com/JuanenRac/SYNWAVE-BROADCAST)** - Planung und Koordination der ausgestrahlten Dienste: Profile, Kontinuität und Ausfallumschaltung.
* **[SYNWAVE-CONTROL](https://github.com/JuanenRac/SYNWAVE-CONTROL)** - Die Grenze zwischen Diensten und Hardware: Abstraktion, Treiber und Überwachung.
* **[SYNWAVE-FPGA](https://github.com/JuanenRac/SYNWAVE-FPGA)** - Das FPGA-Design: der Echtzeitteil des Signalwegs und seine Schutzlogik.
* **[SYNWAVE-RF](https://github.com/JuanenRac/SYNWAVE-RF)** - HF-Steuerung: Profile, Sendefreigabe, Kalibrierdaten und Telemetrie.
* **[SYNWAVE-RF-ANALYZER](https://github.com/JuanenRac/SYNWAVE-RF-ANALYZER)** - Erfassung und Messung an einer ausgekoppelten Probe des Ausgangssignals.
* **[SYNWAVE-HARDWARE](https://github.com/JuanenRac/SYNWAVE-HARDWARE)** - Die Entwurfsdateien der Trägerplatine: Wandler, Takte, HF-Kleinsignal und Verriegelung.
* **[SYNWAVE-PA](https://github.com/JuanenRac/SYNWAVE-PA)** - Der Entwurf getrennter FM- und DAB-Endstufen mit Filtern und Kühlung.
* **[SYNWAVE-POWER](https://github.com/JuanenRac/SYNWAVE-POWER)** - Der Entwurf von Stromversorgung, Gleichstromverteilung, Schutz und Einschaltreihenfolge.
* **[SYNWAVE-FIRMWARE](https://github.com/JuanenRac/SYNWAVE-FIRMWARE)** - Die Firmware der Controller in den Modulen: Endstufenpaletten, Netzteile und Hilfsüberwachung.
* **[SYNWAVE-OS](https://github.com/JuanenRac/SYNWAVE-OS)** - Das Linux-Abbild des Rechenmoduls mit Diensten, Aktualisierung und Wiederherstellung.
* **[SYNWAVE-INFRA](https://github.com/JuanenRac/SYNWAVE-INFRA)** - Auslieferung: Paketierung, Signierung, Komponentenlisten, Bereitstellung und Rücknahme.
* **[SYNWAVE-TOOLS](https://github.com/JuanenRac/SYNWAVE-TOOLS)** - Entwicklerwerkzeuge: Prüfer, Diagnose, Protokollanalyse und Laborhilfen.
* **[SYNWAVE-TEST](https://github.com/JuanenRac/SYNWAVE-TEST)** - Simulatoren, Konformitätsvektoren und Prüfstände für das gesamte Ökosystem.
* **[SYNWAVE-SDK](https://github.com/JuanenRac/SYNWAVE-SDK)** - Client-Bibliotheken für Programme, die die öffentliche API von SYNWAVE nutzen.
* **[SYNWAVE-UPDATER](https://github.com/JuanenRac/SYNWAVE-UPDATER)** - Findet, installiert und aktualisiert die SYNWAVE-Repositorys auf einem Rechner, Projekt für Projekt, per Kommandozeile oder in einem Fenster in acht Sprachen.

## 👤 Autor

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📄 Lizenz

Siehe [LICENSE](LICENSE) (GPL-3.0-or-later).
