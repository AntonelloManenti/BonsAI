# BonsAI

**Small Models, Local Power: Your AI Manager**

Un gestore desktop/web locale, elegante ed essenziale, dedicato esclusivamente a modelli e strumenti AI **open-weight / open-source** eseguibili in locale — senza dipendenze cloud proprietarie.

> Scorporo ed evoluzione specialistica della componente di gestione AI locale nata in *Mestolo 2011*.

---

## Obiettivo

Permettere di:
1. **Tenere sotto controllo RAM, modelli in memoria e servizi** (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`) da una barra di stato persistente.
2. **Gestire e usare i modelli già installati** da un'unica sezione, con scarico immediato dalla RAM, disinstallazione sicura con alert a cascata e raccomandazione deterministica per obiettivo.
3. **Esplorare il catalogo globale open-source** (modelli, reasoning, router/classificatori, harness/agent framework, runtime, modelli specializzati), verificare subito la compatibilità col proprio PC e installarli direttamente.

## Architettura UI (Barra di Stato + 2 Sezioni)

- **Barra di Stato Persistente (fissa in alto):** RAM attuale/totale, spazio disco libero, chip dei modelli caricati in RAM con pulsante `Scarica`, stato servizi (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`) con toggle `Avvia / Ferma` e pulsante `Profilo PC` (riepilogo diagnostico hardware).
- **Sezione 1 — `I miei modelli`:** unisce *Gestione* e *Usa* per i modelli già installati, con widget deterministico *"Cosa vuoi fare?"* e disinstallazione sicura con alert a cascata.
- **Sezione 2 — `Esplora`:** catalogo open-source con filtri (task, tipologia, compatibilità, runtime, licenza), ordinamento, badge compatibilità (`Consigliato`, `Al limite`, `Non adatto`), cache locale offline e installazione diretta.

## Design System — BAI Proposal v2

Estetica editoriale, botanico-svizzera e tattile: *"Coltivato per l'hardware locale. Potato per la massima efficienza."*

| Token | Hex | Ruolo |
| :--- | :--- | :--- |
| **Deep Moss** | `#142E1F` | Primario, brand mark, header, card attive |
| **Terracotta Clay** | `#D64033` | Accento, call-to-action, bottoni primari, alert |
| **Raw Parchment** | `#F4F0E6` | Sfondo principale (chiaro, carta calda) |
| **Aged Sage** | `#93A689` | Secondario, superfici di supporto, badge |
| **Ink Charcoal** | `#181918` | Testo principale, bordi netti, icone |
| **Warm Ochre** | `#D99838` | Accento secondario, warning *"Al limite"*, metriche |

- **Tipografia:** Serif geometrico umanista (*Newsreader* / fallback Georgia) per wordmark `BonsAI` e monogramma `BAI`; Monospace tecnico (*IBM Plex Mono* / *JetBrains Mono* / fallback monospace) per interfaccia, parametri e metriche.
- **Loghi (`assets/brand/`):** `bai-monogram.svg`, `bonsai-mark.svg`, `bonsai-seal.svg`.
- **Riferimento visivo:** [`docs/reference/brand-board-v2.jpeg`](docs/reference/brand-board-v2.jpeg).

## Target Hardware e Principi

- **Cross-platform:** Windows (`win32`) e macOS (`darwin`), percorsi gestiti con `pathlib.Path`.
- **Risorse limitate:** progettato anche per PC con **8 GB RAM DDR4, sola CPU e nessuna GPU dedicata**.
- **Filosofia:** deterministica prima che "AI", leggera, idempotente, local-first.

## Download e Requisiti di Sistema

> **Nota:** i link alle release puntano al repository ufficiale [`AntonelloManenti/BonsAI`](https://github.com/AntonelloManenti/BonsAI/releases). Finché non vengono pubblicati gli asset binari, l'eseguibile Windows è disponibile anche in locale dopo il build (`dist/BonsAI/BonsAI.exe`).

### Ultime Versioni Stabili

| Sistema operativo | Architettura | Pacchetto / Link | Requisiti minimi compatibili |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | `x86_64` (64-bit) | [Ultima stabile Windows x64](https://github.com/AntonelloManenti/BonsAI/releases/latest) *(in pubblicazione)* | Windows 10 21H2+ / 11, **8 GB RAM**, 2 GB liberi (esclusi i modelli), Microsoft WebView2 Runtime (già incluso in Win 11), sola CPU (`AVX2` consigliato) |
| **Windows 11** | `ARM64` | [Ultima stabile Windows ARM64](https://github.com/AntonelloManenti/BonsAI/releases/latest) *(da compilare su ARM64)* | Windows 11 ARM64, **8 GB RAM**, WebView2 Runtime, sola CPU (`NEON`) |
| **macOS** | `Apple Silicon (M1–M4)` | [Ultima stabile macOS ARM64 (.dmg)](https://github.com/AntonelloManenti/BonsAI/releases/latest) *(da compilare su macOS)* | macOS 12 Monterey+, **8 GB memoria unificata**, WKWebView di sistema (integrato), 2 GB liberi |
| **macOS** | `Intel (x86_64)` | [Ultima stabile macOS Intel (.dmg)](https://github.com/AntonelloManenti/BonsAI/releases/latest) *(da compilare su macOS)* | macOS 12 Monterey+, **8 GB RAM**, WKWebView di sistema, CPU `AVX2` consigliata |
| **Linux** | `x86_64` | *Da sorgente* (`python app.py`) | Python 3.11+, GTK/WebKit2GTK per `pywebview`, **8 GB RAM**, 2 GB liberi |

### Ultime Versioni Beta / Pre-release

| Versione | Sistema operativo | Stato / Link | Requisiti compatibili |
| :--- | :--- | :--- | :--- |
| **`0.2.0-beta`** | **Windows 10 / 11 (`x86_64`)** | Build locale pronta: [`dist/BonsAI/BonsAI.exe`](dist/BonsAI/BonsAI.exe) (7.8 MB exe / 32.9 MB bundle) • [Tutte le beta su GitHub](https://github.com/AntonelloManenti/BonsAI/releases) | Windows 10/11 64-bit, **8 GB RAM**, WebView2, sola CPU o GPU opzionale |
| **`0.2.0-beta`** | **Windows Setup (`.exe`)** | Script pronto: [`packaging/windows/bonsai_installer.iss`](packaging/windows/bonsai_installer.iss) (compilabile con `iscc`) | Windows 10/11 64-bit, **8 GB RAM**, installazione senza permessi amministratore |
| **`0.2.0-beta`** | **macOS (`.dmg` / `.app`)** | Script pronti: [`packaging/build.py`](packaging/build.py) + [`packaging/macos/build_dmg.sh`](packaging/macos/build_dmg.sh) | macOS 12+, Apple Silicon (`M1–M4`) o Intel `x86_64`, **8 GB RAM** |

> **Consiglio memoria per i modelli:** su PC con **8 GB di RAM**, usa preferibilmente modelli segnati in app come **Consigliato per te / Leggero** (es. *Phi-3-mini*, *Qwen2.5-Coder 1.5B*, *SmolLM2 1.7B*, *Gemma 2 2B*).

---

## Documentazione

- Specifiche di prodotto: [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- Design System e token: [`docs/DESIGN.md`](docs/DESIGN.md)
- Roadmap e stato sessioni: [`docs/ROADMAP.md`](docs/ROADMAP.md)
- Mappa del progetto: [`PROJECT_MAP.md`](PROJECT_MAP.md)
- Regole operative per agenti: [`AGENTS.md`](AGENTS.md)

## Stato Attuale

- **Versione corrente:** **`0.2.3-beta.1`** *(Beta su `dev`)* • Ultima stabile: **`0.2.2`** *(su `main`)* — fonte unica: [`version.json`](version.json) e [`CHANGELOG.md`](CHANGELOG.md).
- **Fasi 0–5 completate:** identità visiva, UI semplice per non addetti ai lavori in **11 lingue** (incluso arabo RTL), app desktop nativa `pywebview`, layer hardware/processi reale (`win32`/`darwin`), adapter runtime, chat locale integrata, sezione `Esplora` con cache SQLite offline, packaging desktop e CI/CD GitHub Actions per **Windows, macOS e Linux**.
- **Release automatiche:** ogni tag `v*` su GitHub pubblica i pacchetti multipiattaforma in [GitHub Releases](https://github.com/AntonelloManenti/BonsAI/releases).
