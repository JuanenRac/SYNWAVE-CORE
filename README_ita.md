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
  <a href="README_deu.md">Deutsch</a> |
  <a href="README_fra.md">Français</a> |
  <b>Italiano</b> |
  <a href="README_jpn.md">日本語</a> |
  <a href="README_zho.md">简体中文</a> |
  <a href="README_por.md">Português</a>
</p>

**Il modello comune di SYNWAVE: i contratti e le definizioni su cui si basano gli altri repository.**

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-D90429.svg" alt="GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/Language-Python-5E656E.svg" alt="Language: Python">
  <img src="https://img.shields.io/badge/Version-0.0.8-D90429.svg" alt="Version: 0.0.8">
  <img src="https://img.shields.io/badge/Maturity-functional-0B0B0D.svg" alt="Maturity: functional">
</p>

---

**Stato reale:** Questo repository è in una fase iniziale. È implementato solo quanto elencato sotto e nulla è stato eseguito su hardware SYNWAVE reale.

---

## 📋 In breve

| | |
|---|---|
| Versione | `0.0.8` |
| Maturità | Funzionante |
| Tecnologie | Python 3.11+, JSON Schema, OpenAPI 3.1 |
| Destinazione | Libreria usata dagli altri repository |
| Licenza | GPL-3.0-or-later |
| Test | 256 (`unittest`) |

## 📡 Che cos'è

Il modello comune di SYNWAVE: i contratti e le definizioni su cui si basano gli altri repository.

SYNWAVE è un progetto di trasmettitore ed eccitatore digitale FM (87-108 MHz) e DAB (174-230 MHz) con uscita RF a basso livello per amplificatori esterni. Sono obiettivi di progetto, non valori misurati.

## 🧩 Architettura

<p align="center">
  <img src="images/architecture.svg" alt="Architettura" width="100%">
</p>

Non dipende da altri repository. Server, servizi e client prendono da qui la forma dei messaggi e i nomi di stato, per condividere un solo modello.

## 🔧 Cosa c'è oggi

Un pacchetto Python senza dipendenze con il modello comune: qualità della telemetria, codici di errore, busta dei messaggi, transazione di configurazione, stati del trasmettitore e permesso di trasmissione, validazione dei profili, allarmi ed eventi. Comprende schemi JSON, documenti di conformità per qualsiasi linguaggio, il contratto OpenAPI di ogni percorso del server e il contratto AsyncAPI dei suoi messaggi WebSocket e MQTT, e test che leggono entrambi i contratti. I contratti sono una bozza, descritta in `docs/CONTRACTS.md`. Distinguono una richiesta di silenziamento RF (richiesta, confermata o non confermata) da un silenziamento confermato, che richiede tre letture concordi. Descrive anche il palinsesto del server (nessuna delle sue rotte tocca il trasmettitore), le regole di varianti e tabella di potenza, quelle del riferimento di tempo esterno e del suo mantenimento, e i rifiuti di una ripresa automatica dopo un'interruzione di corrente o del subentro di un'unità di riserva. Tutto provato solo su computer. Ha inoltre le regole di un sito di rete isofrequenza, come modello su computer.

I contratti coprono anche l'editor RDS e il suo palinsesto, l'applicazione di un multiplex con ingressi e uscite di rete alla catena DAB e le definizioni del collegamento con la FPGA (un formato di trama con CRC, in C++, SystemVerilog e Python). Verificato solo su computer.

I contratti coprono anche il profilo dell'apparato fissato in fabbrica, l'allerta di emergenza e il piano delle portanti RDS2.

## 📊 Stato del progetto

| Voce | Stato |
|---|---|
| Struttura, test e CI | 🟡 |
| Funzioni | 🟡 |
| Validazione su hardware reale | 🔴 |

🟡 avviato, 💡 previsto, 🔴 non fatto.

## 📂 Struttura del repository

```text
SYNWAVE-CORE/
├── .github/
│       # Flussi di lavoro e modelli
├── docs/
│       # Documentazione e sorgenti delle figure
├── images/
│       # Banner, icona e figure
├── openapi/
│       # Descrizione dell'API
├── schemas/
│       # Schemi JSON
├── src/
│       # Codice sorgente
├── tests/
│       # Test
├── tools/
│       # Strumenti e validatore
├── README.md, README_deu.md, README_fra.md, README_ita.md
│   README_jpn.md, README_por.md, README_spa.md, README_zho.md
│       # Questo documento in otto lingue
├── CODE_OF_CONDUCT.md, CONTRIBUTING.md, SECURITY.md
│   SUPPORT.md
│       # Contributi, condotta, sicurezza e supporto
├── .gitattributes, .gitignore
│       # Impostazioni Git
├── pyproject.toml
│       # Configurazione di build
├── build-test.bat, build-test.sh, build.bat, build.sh
│   test.bat, test.sh
│       # Avviatori per compilare, provare ed eseguire
├── CHANGELOG.md
│       # Cronologia delle modifiche
├── LICENSE
│       # Testo della licenza
└── synwave.project.json
        # Manifesto del progetto
```

<p align="center">
  <img src="images/repository-structure.svg" alt="Struttura del repository" width="100%">
</p>

## 🚀 Primi passi

Controllate il repository, poi compilate e provate. Le compilazioni vengono eseguite anche su GitHub Actions.

```bash
python tools/synwave_ci_validate.py
python -m compileall -q tools tests
python -m unittest discover -s tests -v
```

## 🛡️ Sicurezza

Nulla trasmette per impostazione predefinita. Armare è distinto dal configurare, l'inibizione RF hardware indipendente ha l'ultima parola e un dato scaduto o mancante è sconosciuto, mai valido. Trasmettere richiede una licenza nella maggior parte dei paesi.

## 🔗 Repository collegati

**SYNWAVE** è formato da repository indipendenti. Ognuno ha la sua versione, i suoi test e il suo README; questa è l'intera famiglia:

* **SYNWAVE-CORE** (questo repository) - Il modello comune di SYNWAVE: i contratti e le definizioni su cui si basano gli altri repository.
* **[SYNWAVE-DOCS](https://github.com/JuanenRac/SYNWAVE-DOCS)** - La documentazione pubblica di SYNWAVE e gli strumenti che disegnano il marchio e scrivono i README di tutti i repository.
* **[SYNWAVE-SERVER](https://github.com/JuanenRac/SYNWAVE-SERVER)** - Il server di SYNWAVE: il punto unico con cui parlano i client per API, stato e orchestrazione.
* **[SYNWAVE-STUDIO](https://github.com/JuanenRac/SYNWAVE-STUDIO)** - L'applicazione web per configurare e usare SYNWAVE da un computer.
* **[SYNWAVE-HMI](https://github.com/JuanenRac/SYNWAVE-HMI)** - La console locale dell'apparato, su un display touch ESP32-P4.
* **[SYNWAVE-HMI-NETWORK](https://github.com/JuanenRac/SYNWAVE-HMI-NETWORK)** - Un pannello autonomo per il banco o la parete: uno schermo touch ESP32-P4 da 10,1 pollici che funziona da solo e raggiunge il server via Ethernet o Wi-Fi.
* **[SYNWAVE-ANDROID](https://github.com/JuanenRac/SYNWAVE-ANDROID)** - L'app Android per supervisionare e controllare SYNWAVE da telefono o tablet.
* **[SYNWAVE-IOS](https://github.com/JuanenRac/SYNWAVE-IOS)** - L'app per iPhone per supervisionare e controllare SYNWAVE, adattamento di quella Android.
* **[SYNWAVE-WATCH-ANDROID](https://github.com/JuanenRac/SYNWAVE-WATCH-ANDROID)** - L'app Wear OS per avvisi e un breve riepilogo dello stato al polso.
* **[SYNWAVE-MEDIA](https://github.com/JuanenRac/SYNWAVE-MEDIA)** - Acquisizione dei contenuti: sorgenti, buffer, ricampionamento e metadati prima della codifica.
* **[SYNWAVE-ENCODER](https://github.com/JuanenRac/SYNWAVE-ENCODER)** - I motori di codifica di SYNWAVE, sviluppati dal progetto.
* **[SYNWAVE-MUX](https://github.com/JuanenRac/SYNWAVE-MUX)** - Multiplazione secondo lo standard di diffusione, per FM e DAB.
* **[SYNWAVE-BROADCAST](https://github.com/JuanenRac/SYNWAVE-BROADCAST)** - Pianificazione e coordinamento dei servizi in onda: profili, continuità e failover.
* **[SYNWAVE-CONTROL](https://github.com/JuanenRac/SYNWAVE-CONTROL)** - Il confine tra i servizi e l'hardware: astrazione, driver e supervisione.
* **[SYNWAVE-FPGA](https://github.com/JuanenRac/SYNWAVE-FPGA)** - Il progetto FPGA: la parte in tempo reale del percorso del segnale e le sue protezioni hardware.
* **[SYNWAVE-RF](https://github.com/JuanenRac/SYNWAVE-RF)** - Controllo RF: profili, permesso di trasmissione, dati di calibrazione e telemetria.
* **[SYNWAVE-RF-ANALYZER](https://github.com/JuanenRac/SYNWAVE-RF-ANALYZER)** - Acquisizione e misura su un campione accoppiato del segnale in uscita.
* **[SYNWAVE-HARDWARE](https://github.com/JuanenRac/SYNWAVE-HARDWARE)** - I file di progetto della scheda carrier: convertitori, clock, RF a basso livello e interblocco.
* **[SYNWAVE-PA](https://github.com/JuanenRac/SYNWAVE-PA)** - Il progetto di stadi di potenza FM e DAB separati, con filtri e raffreddamento.
* **[SYNWAVE-POWER](https://github.com/JuanenRac/SYNWAVE-POWER)** - Il progetto di alimentatori, distribuzione in continua, protezioni e sequenza di accensione.
* **[SYNWAVE-FIRMWARE](https://github.com/JuanenRac/SYNWAVE-FIRMWARE)** - Il firmware dei controllori nei moduli: stadi di potenza, alimentatori e supervisore ausiliario.
* **[SYNWAVE-OS](https://github.com/JuanenRac/SYNWAVE-OS)** - L'immagine Linux del modulo di calcolo, con servizi, aggiornamenti e ripristino.
* **[SYNWAVE-INFRA](https://github.com/JuanenRac/SYNWAVE-INFRA)** - Distribuzione: pacchetti, firma, elenchi dei componenti, installazione e ripristino.
* **[SYNWAVE-TOOLS](https://github.com/JuanenRac/SYNWAVE-TOOLS)** - Strumenti di sviluppo: validatori, diagnostica, analisi dei log e ausili da laboratorio.
* **[SYNWAVE-TEST](https://github.com/JuanenRac/SYNWAVE-TEST)** - Simulatori, vettori di conformità e banchi di prova per tutto l'ecosistema.
* **[SYNWAVE-SDK](https://github.com/JuanenRac/SYNWAVE-SDK)** - Librerie client per i programmi che usano l'API pubblica di SYNWAVE.
* **[SYNWAVE-UPDATER](https://github.com/JuanenRac/SYNWAVE-UPDATER)** - Trova, installa e aggiorna i repository SYNWAVE su un computer, un progetto alla volta, da riga di comando o da una finestra in otto lingue.

## 👤 Autore

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📄 Licenza

Vedi [LICENSE](LICENSE) (GPL-3.0-or-later).
