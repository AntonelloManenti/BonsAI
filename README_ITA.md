# BonsAI

**Small Models, Local Power: Your AI Manager**

[🇬🇧 English](README.md) | 🇮🇹 Italiano

Un gestore desktop pulito, leggero e completamente locale pensato per **utenti non addetti ai lavori**, per gestire, capire ed eseguire piccoli modelli AI open-weight / open-source direttamente sul proprio hardware — senza dipendenze cloud a pagamento.

> Evoluzione specialistica della componente di gestione AI locale nata in *Mestolo 2011*.

---

## Obiettivo

Rendere l'AI locale accessibile a tutti permettendo di:
1. **Monitorare memoria, spazio disco libero e motori locali** (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`) da una barra di stato chiara in alto.
2. **Gestire e usare i modelli installati** da un'unica schermata semplice, con avvisi di rimozione sicura e un assistente guidato *"Cosa vuoi fare oggi?"*.
3. **Esplorare un catalogo open-source gratuito** (assistenti chat, modelli di ragionamento, router leggeri, ricerca nei PDF, motori, strumenti per agenti), vedere subito cosa gira sul proprio PC e installare direttamente.

## Architettura Interfaccia (Barra di Stato + 2 Schede)

- **Barra di Stato Persistente:** memoria usata, spazio disco libero, modello attualmente in uso con pausa/scarico in un clic, interruttori dei motori locali (**Acceso / Spento**), **selettore lingua (11 lingue)** e riepilogo hardware **Il mio PC** (dettagli tecnici raccolti in un pannello espandibile opzionale).
- **Scheda 1 — `I miei modelli`:** modelli e motori locali installati, chat locale semplice integrata al clic su **Usa**, rimozione sicura con alert a cascata e raccomandazione deterministica in base all'attività.
- **Scheda 2 — `Esplora`:** catalogo open-source con cache SQLite offline, badge di compatibilità in tempo reale calcolati sull'hardware reale, ricerca/filtri/ordinamento, link ufficiali e download diretto.

## Lingue Supportate (11 Lingue)

`English (en, default)` · `Italiano (it)` · `Español (es)` · `Français (fr)` · `Deutsch (de)` · `Português (pt)` · `العربية (ar, RTL)` · `中文 (zh)` · `日本語 (ja)` · `한국어 (ko)` · `हिन्दी (hi)`

- Al primo avvio l'app legge la lingua scelta durante il setup da `settings.json` (fallback `"en"`).
- L'utente può cambiare lingua in qualsiasi momento dalla barra superiore senza reinstallare.

## Design System — BAI Proposal v2

Estetica calda, editoriale, botanico-svizzera — niente neon startup, niente aspetto da terminale o da programmatore:

| Token | Hex | Ruolo |
| :--- | :--- | :--- |
| **Deep Moss** | `#142E1F` | Brand mark primario, header, stati attivi |
| **Terracotta Clay** | `#D64033` | Accento, pulsanti di azione, avvisi distruttivi |
| **Raw Parchment** | `#F4F0E6` | Sfondo principale chiaro (effetto carta calda) |
| **Aged Sage** | `#93A689` | Superfici secondarie, badge consigliati |
| **Ink Charcoal** | `#181918` | Testo principale, bordi netti, icone |
| **Warm Ochre** | `#D99838` | Avvisi *"Al limite"*, metriche memoria |

## Preview Board / Anteprima App

![BonsAI Preview Board](docs/reference/preview-board.png)

- **Tipografia:** Serif (*Newsreader* / *Fraunces* / Georgia) per il wordmark `BonsAI` e il monogramma `BAI`; sans-serif pulito e umanista (`system-ui, -apple-system, sans-serif`) per tutta la UI. Il monospace è vietato nell'interfaccia generale e ammesso solo dentro i *Dettagli tecnici* opzionali.
- **Loghi (`assets/brand/`):** `bai-monogram.svg`, `bonsai-mark.svg`, `bonsai-seal.svg`, più le icone native `bonsai.ico` e `bonsai-icon-512.png`.

## Download e Requisiti di Sistema

Le release ufficiali sono pubblicate su [`AntonelloManenti/BonsAI`](https://github.com/AntonelloManenti/BonsAI/releases).

### Ultima Versione Stabile (`Latest` — `v0.2.4`)

Consigliata per l'uso quotidiano: [Apri l'ultima release stabile](https://github.com/AntonelloManenti/BonsAI/releases/latest)

| Sistema operativo | Architettura | Pacchetto / File | Requisiti minimi compatibili |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | `x86_64` (64-bit) | **`BonsAI-Setup.exe`** *(installer singolo)* — [Scarica Installer](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-Setup.exe) · *Portatile: `BonsAI-windows-x64.zip`* | Windows 10 21H2+ / 11, **8 GB RAM**, 2 GB liberi (esclusi i modelli), Microsoft WebView2 Runtime (incluso in Win 11), sola CPU (`AVX2` consigliato) |
| **Windows 11** | `ARM64` | *Da sorgente / build ARM64* — [Ultima release](https://github.com/AntonelloManenti/BonsAI/releases/latest) | Windows 11 ARM64, **8 GB RAM**, WebView2 Runtime, sola CPU (`NEON`) |
| **macOS** | `Apple Silicon / Intel` | **`BonsAI-macos.dmg`** — [Scarica Latest](https://github.com/AntonelloManenti/BonsAI/releases/latest) | macOS 12 Monterey+, **8 GB RAM / memoria unificata**, WKWebView integrato, 2 GB liberi |
| **Linux** | `x86_64` | **`BonsAI-linux-x64.tar.gz`** — [Scarica Latest](https://github.com/AntonelloManenti/BonsAI/releases/latest) | Ubuntu 22.04/24.04 LTS (o Linux Mint, Pop!_OS, Debian 12, Fedora 40+), **8 GB RAM**, WebKit2GTK |

### Ultima Versione Beta (`Pre-release` — `v0.2.5-beta.1`)

Versione di sviluppo in anteprima per testare nuove funzioni (non sostituisce il badge verde `Latest` delle versioni stabili): [Vedi tutte le Pre-release su GitHub](https://github.com/AntonelloManenti/BonsAI/releases) · [Tag `v0.2.5-beta.1`](https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.5-beta.1)

| Versione | Sistema operativo | Pacchetto / Stato | Requisiti compatibili |
| :--- | :--- | :--- | :--- |
| **`0.2.5-beta.1`** | **Windows 10 / 11 (`x86_64`)** | **`BonsAI-Setup.exe`** *(installer)* / `BonsAI-windows-x64.zip` • Script: [`installer/bonsai.iss`](installer/bonsai.iss) | Windows 10/11 64-bit, **8 GB RAM**, WebView2, sola CPU o GPU opzionale |
| **`0.2.5-beta.1`** | **macOS (`.dmg` / `.app`)** | **`BonsAI-macos.dmg`** • Script: [`packaging/build.py`](packaging/build.py), [`packaging/macos/build_dmg.sh`](packaging/macos/build_dmg.sh) | macOS 12+, Apple Silicon (`M1–M4`) o Intel `x86_64`, **8 GB RAM** |
| **`0.2.5-beta.1`** | **Linux (`x86_64`)** | **`BonsAI-linux-x64.tar.gz`** • Compilato tramite [GitHub Actions](https://github.com/AntonelloManenti/BonsAI/actions) | Ubuntu 22.04/24.04 LTS, Debian 12, Fedora 40+, **8 GB RAM** |

> **Consiglio memoria:** su PC con **8 GB di RAM**, scegli preferibilmente modelli segnati come **Consigliato per te / Leggero** (es. *Phi-3-mini*, *Qwen2.5-Coder 1.5B*, *SmolLM2 1.7B*, *Gemma 2 2B*).

## Avvio da Sorgente

```bash
python -m venv .venv
# Windows: .venv\Scripts\python.exe app.py
# macOS / Linux: .venv/bin/python app.py
```

## Documentazione

- Specifiche di prodotto: [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- Design system e token: [`docs/DESIGN.md`](docs/DESIGN.md)
- Roadmap e registro sessioni: [`docs/ROADMAP.md`](docs/ROADMAP.md)
- Mappa del progetto: [`PROJECT_MAP.md`](PROJECT_MAP.md)
- Protocollo di rilascio: [`docs/skills/release_protocol.md`](docs/skills/release_protocol.md)
- Changelog: [`CHANGELOG.md`](CHANGELOG.md)
- Regole operative: [`AGENTS.md`](AGENTS.md)

## Stato Attuale

- **Versione corrente:** **`0.2.4`** *(Stabile su `main`)* · Prossima beta: **`0.2.5-beta.1`** *(su `dev`)* — fonte canonica: [`version.json`](version.json).
- **Completato:** Fasi 0–5, supporto i18n in 11 lingue (incluso arabo RTL), app desktop nativa `pywebview`, rilevamento hardware/processi reale (`win32`/`darwin`), adapter runtime, chat locale integrata, catalogo SQLite offline, packaging PyInstaller e CI/CD GitHub Actions multipiattaforma (**Windows, macOS, Linux**).
