# BonsAI — Roadmap

Workflow Git: sviluppo modulare su branch `dev` prima di ogni merge su `main`.

## Stack tecnico confermato

- **App desktop nativa:** `pywebview` (WebView2 su Windows / WKWebView su macOS), avvio senza terminale e arresto automatico del server alla chiusura della finestra.
- **Backend locale:** Python 3.11+ con `FastAPI` + `uvicorn` su `127.0.0.1` (porta libera scelta dinamicamente), `psutil`, `httpx`, `sqlite3`.
- **Frontend:** HTML/CSS/JS vanilla (zero Node.js, zero framework pesanti, riuso diretto di `theme/` e `assets/`).
- **Packaging:** `PyInstaller` (`.exe` / `.app`) + installer standard Windows/macOS nella fase finale.

## Fasi

- [x] **Fase 0** — Identità visiva (`BAI Proposal v2`), palette, tipografia, loghi e specifiche di prodotto (`docs/PRODUCT_SPEC.md`, `docs/reference/brand-board-v2.jpeg`).
- [x] **Fase 1** — Setup cartella, documentazione operativa, Design System (`theme/tokens.css`), loghi/icone SVG (`assets/`), shell UI statica (`index.html` + `theme/app.css`) e conferma stack tecnico leggero con **`pywebview`**.
- [x] **Fase 2** — Layer rilevamento hardware/RAM/processi (`win32`/`darwin`), backend FastAPI + launcher desktop nativo `pywebview` (`app.py`) e Barra di Stato persistente reale (`/api/status`, `/api/profile`).
- [x] **Fase 3** — Adapter runtime (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`) e sezione `I miei modelli` (gestione, avvio/arresto servizi, scarico RAM, disinstallazione con alert a cascata, raccomandazione deterministica).
- [x] **Fase 4** — Sezione `Esplora` (tassonomia, cache locale SQLite offline, sync leggero da Ollama Library / Hugging Face / indice JSON, badge compatibilità, installazione diretta).
- [x] **Fase 5** — Packaging & Installer desktop (`PyInstaller` per `.exe` Windows e `.app` macOS, icone native, installer standard per installazione con doppio clic senza Python/terminale).

## Evoluzioni future (fuori MVP)

- Profili d'uso salvati (es. *"Modalità ufficio 8 GB RAM"*, *"Modalità coding"*).
- Confronto rapido tra due modelli sullo stesso prompt locale.
- Benchmark sintetico locale (`tok/s` e picco RAM) su un prompt standard.

---

## Registro stato sessioni

### 2026-12-26 — Sessione 1 (Setup iniziale e Fase 1)
- **Modifiche effettuate:**
  - Copiati e verificati i file di riferimento esterni in `docs/PRODUCT_SPEC.md` e `docs/reference/brand-board-v2.jpeg`.
  - Creata la documentazione base: `README.md`, `docs/DESIGN.md`, `docs/ROADMAP.md`, `PROJECT_MAP.md`, `AGENTS.md`.
  - Creato il Design System centralizzato in `theme/tokens.css` e gli stili UI in `theme/app.css`.
  - Creati i 3 marchi SVG in `assets/brand/` e 7 icone line-art in `assets/icons/`.
  - Creata la shell UI statica `index.html`.
- **Prossimo step:** Conferma stack tecnico leggero.

### 2026-12-26 — Sessione 2 (Conferma stack `pywebview` + Fase 2)
- **Modifiche effettuate:**
  - Confermato stack: Python 3.11+, `FastAPI` + `uvicorn`, `psutil`, `httpx`, `sqlite3`, `pywebview` (app desktop nativa), HTML/CSS/JS vanilla.
  - Aggiunta la **Fase 5 (Packaging & Installer desktop)** in `docs/ROADMAP.md`.
  - Creato `app.py` (launcher nativo `pywebview` che avvia `uvicorn` su porta libera in `127.0.0.1` e lo spegne automaticamente alla chiusura della finestra; supporta `--serve-only` per test).
  - Creato `bonsai/server.py` (endpoint `/api/health`, `/api/profile`, `/api/status` + file statici).
  - Creato il layer hardware/OS isolato: `bonsai/hardware/` (`models.py`, `common.py`, `win32.py`, `darwin.py`, `__init__.py`) con fallback pulito a *"Sola CPU"*.
  - Creato `bonsai/services/monitor.py` (rilevamento processi `Ollama`, `LM Studio`, `llama.cpp`, `colibri` e lettura read-only modelli in RAM su Ollama `/api/ps`).
  - Estratta la logica frontend in `theme/app.js` collegata alle API reali con fallback statico graceful.
  - Aggiunti test unitari in `tests/test_hardware.py` e `requirements.txt`.
- **Prossimo step:** Verifica visiva della finestra desktop nativa (`app.py`) e avvio **Fase 3** (adapter runtime e gestione reale in `I miei modelli`).

### 2026-12-26 — Sessione 3 (Fase 3: Adapter runtime + `I miei modelli` reale)
- **Modifiche effettuate:**
  - Creati 4 adapter isolati in `bonsai/adapters/` (`base.py`, `ollama.py`, `lmstudio.py`, `llamacpp.py`, `colibri.py`, `__init__.py`) con operazioni idempotenti di avvio, arresto, scarico dalla RAM e rimozione sicura.
  - Migliorata la sicurezza di `monitor.py` e `_terminate_matching_processes`: match sul solo nome eseguibile e protezione `self_pid`/`parent_pid` (evita falsi positivi da righe di comando).
  - Creato il motore deterministico `bonsai/advisor.py` (`task × quantizzazione × RAM × motore`).
  - Aggiunti a `bonsai/server.py` gli endpoint `/api/models`, `/api/models/impact`, `/api/services/{id}/start|stop`, `/api/models/unload`, `/api/models/uninstall` (con `confirm=true` obbligatorio) e `/api/advisor`.
  - Collegata la sezione `I miei modelli`, i toggle servizi, il modale di alert a cascata e il widget *"Cosa vuoi fare?"* in `theme/app.js`.
  - Aggiunti 4 test unitari in `tests/test_adapters.py` (totale: 9/9 OK).
- **Prossimo step:** Avvio **Fase 4** (sezione `Esplora` con cache locale SQLite offline, sync leggero, badge compatibilità e installazione diretta).

### 2026-12-26 — Sessione 4 (Restyling UX non-tecnica + Fase 4 `Esplora` reale)
- **Modifiche effettuate:**
  - **Restyling per utenti non tecnici:** introdotto font sans-serif caldo e leggibile (`--font-sans`) al posto del monospace sull'intera UI; riservato `--font-mono` ai soli numeri tabulari.
  - Ripristinati **titolo e sottotitolo ufficiali** esatti (`BonsAI` / `Small Models, Local Power: Your AI Manager`).
  - Resa più ricca e chiara la grafica con sigillo `bonsai-seal.svg` nella hero, `bonsai-mark.svg` nello stato vuoto, icone dedicate su barra superiore, tab, schede attività e card modello.
  - Semplicizzato il linguaggio (*"Memoria"*, *"Spazio libero"*, *"Il mio PC"*, *"Consigliato per te"*, *"Troppo grande"*); spostato il *Brand Kit Check* in un pannello richiudibile in fondo.
  - **Fase 4 (`bonsai/catalog.py`):** catalogo curato di 11 voci open-source su tutte le tipologie (`slm`, `reasoning`, `router`, `utility`, `runtime`, `harness`), cache SQLite offline con fallback automatico se la cartella utente non è scrivibile, chiusura corretta connessioni (`contextlib.closing`), sync leggero opzionale, badge compatibilità reali e download diretto tramite Ollama.
  - Aggiunti endpoint `/api/catalog`, `/api/catalog/sync`, `/api/catalog/install` e test unitari `tests/test_catalog.py` (totale: 12/12 OK).
- **Prossimo step:** Verifica visiva della nuova app nativa e avvio **Fase 5** (packaging `PyInstaller` `.exe`/`.app` e installer desktop).

### 2026-12-26 — Sessione 5 (Regola di sistema UX non-tecnica + rifinitura Home)
- **Modifiche effettuate:**
  - Formalizzata la **regola non negoziabile di Mission & UX** in `AGENTS.md`, `docs/DESIGN.md` e `docs/PRODUCT_SPEC.md`: target non addetti ai lavori, titolo/sottotitolo esatti (`BonsAI` / `Small Models, Local Power: Your AI Manager`), **via il monospace dalla UI generale** (solo in *"Dettagli tecnici"*), loghi e icone ben visibili, linguaggio semplice in home.
  - Aggiornati `theme/tokens.css`, `theme/app.css`, `index.html` e `theme/app.js`: zero monospace visibile in home, resi visibili tutti e 3 i marchi SVG (`bonsai-mark.svg`, `bonsai-seal.svg`, `bai-monogram.svg`), semplificato *"Cosa vuoi fare oggi?"* (4 scelte immediate), interruttori **Acceso / Spento**, badge **Pronto all'uso / In uso / Leggero**, bottoni **Usa / Metti in pausa / Rimuovi**, e pannello opzionale *"Dettagli tecnici"* dentro `Il mio PC`.
- **Prossimo step:** In attesa di conferma dell'utente per avviare la **Fase 5** (packaging `PyInstaller` `.exe`/`.app` e installer desktop).

### 2026-12-26 — Sessione 6 (Fase 5: Packaging & Installer desktop)
- **Modifiche effettuate:**
  - Create le icone native dell'app (`assets/brand/bonsai.ico` multi-risoluzione e `assets/brand/bonsai-icon-512.png`).
  - Creati `bonsai.spec` (cross-platform `win32`/`darwin`, `console=False`, bundling `index.html`, `theme/`, `assets/`), `packaging/build.py`, `packaging/windows/bonsai_installer.iss` (Inno Setup) e `packaging/macos/build_dmg.sh` (`.dmg` macOS).
  - Generato con successo il bundle nativo Windows `dist/BonsAI/BonsAI.exe` (**7.8 MB** exe / **32.9 MB** bundle totale).
- **Prossimo step:** Test con doppio clic su `dist/BonsAI/BonsAI.exe` ed eventuale compilazione dell'installer Windows con Inno Setup (`iscc`).

### 2026-12-26 — Sessione 7 (Supporto multilingua 10 lingue + RTL arabo + README Download)
- **Modifiche effettuate:**
  - Aggiunto sistema i18n leggero senza dipendenze in `theme/i18n.js` e 10 dizionari JSON in `theme/i18n/`: Italiano (`it`), Inglese (`en`), Spagnolo (`es`), Tedesco (`de`), Portoghese (`pt`), Arabo (`ar` con **RTL** `dir="rtl"`), Cinese (`zh`), Giapponese (`ja`), Coreano (`ko`) e Hindi (`hi`).
  - Aggiunto selettore lingua compatto nella barra superiore con nomi nativi, rilevamento automatico lingua sistema e salvataggio in `localStorage`. Titolo **`BonsAI`** e sottotitolo **`Small Models, Local Power: Your AI Manager`** restano invariati in ogni lingua.
  - Aggiornato `README.md` con tabelle di download e requisiti minimi per ultime versioni stabili e beta per Windows (`x64`/`ARM64`), macOS (`Apple Silicon`/`Intel`) e Linux.
- **Prossimo step:** Ricompilare `dist/BonsAI/BonsAI.exe` (`packaging/build.py`) per includere i file `theme/i18n/` e collegare il repository GitHub `https://github.com/AntonelloManenti/BonsAI.git`.

### 2026-12-26 — Sessione 8 (Francese, GitHub, Chat locale integrata, CI/CD e rebuild `.exe`)
- **Modifiche effettuate:**
  - Aggiunto anche il **Francese (`fr`)**: totale **11 lingue** (`it`, `en`, `es`, `fr`, `de`, `pt`, `ar` RTL, `zh`, `ja`, `ko`, `hi`), tutte con 89 chiavi verificate.
  - Inizializzato il repository Git locale, collegato a `https://github.com/AntonelloManenti/BonsAI.git` e sincronizzati i branch `main` e `dev` (attivo su `dev`).
  - Aggiunta la **chat locale integrata** (`POST /api/chat` in `bonsai/server.py` + modale chat semplice in `index.html`, `theme/app.css`, `theme/app.js`).
  - Creato workflow GitHub Actions **`.github/workflows/release.yml`** per build & release automatici su Windows (`.zip`), macOS (`.dmg`) e Linux (`.tar.gz`).
  - Ricompilato `dist/BonsAI/BonsAI.exe` con tutte le 11 lingue e la chat integrata.
- **Prossimo step:** Test utente dell'app (`dist/BonsAI/BonsAI.exe`) e primo tag release `v0.2.0` per pubblicare i binari multipiattaforma su GitHub Releases.

### 2026-12-26 — Sessione 9 (Release stabile `v0.2.1` — canale `dev` + `main`)
- **Modifiche effettuate:**
  - Introdotta la regola operativa obbligatoria per il comando `committa` in `AGENTS.md`.
  - Avanzata la versione a **`0.2.1`** (`bonsai/__init__.py`, `bonsai.spec`, `packaging/windows/bonsai_installer.iss`, `packaging/macos/build_dmg.sh`).
  - Creato `CHANGELOG.md` e aggiornati `README.md`, `docs/ROADMAP.md` e `PROJECT_MAP.md`.
  - Eseguiti test unitari (`12/12 OK`), merge `dev → main`, tag **`v0.2.1`** e push su `origin/main` + `origin/dev`.
- **Prossimo step:** Scaricare e testare i pacchetti pubblicati su GitHub Releases (`v0.2.1`) per Windows, macOS e Linux.

### 2026-12-26 — Sessione 10 (Skill `release-protocol` + `version.json` + rilascio `v0.2.2` / `v0.2.3-beta.1`)
- **Modifiche effettuate:**
  - Creata la skill dedicata `.agents/skills/release-protocol/SKILL.md` e il riferimento canonico `docs/skills/release_protocol.md`.
  - Creato `version.json` come unica fonte di verità per versione e canale SemVer.
  - Alleggerito `AGENTS.md` e aggiornato `PROJECT_MAP.md` (`76` righe).
  - Rilasciata versione stabile **`v0.2.2`** su `main` e aperta beta **`v0.2.3-beta.1`** su `dev`.
- **Prossimo step:** Scaricare e provare i pacchetti multipiattaforma da GitHub Releases (`v0.2.2` / `v0.2.3-beta.1`).

### 2026-12-26 — Sessione 11 (Regola lingua inglese + `README.md` in inglese + handoff lingua Setup → App)
- **Modifiche effettuate:**
  - Formalizzata la regola vincolante su **codice/commenti/commit/`README.md` in inglese**, **installer multilingua (`en` fallback)** e **handoff Setup → App (`settings.json`)** in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md` e `docs/skills/release_protocol.md`.
  - Tradotto integralmente `README.md` in inglese.
  - Aggiunto `bonsai/settings.py` (`GET/POST /api/settings`), aggiornato `theme/i18n.js` e reso multilingua `packaging/windows/bonsai_installer.iss`.
  - Tradotti in inglese commenti, docstring e testi tecnici dei 24 file sorgente (`app.py`, `packaging/build.py`, `bonsai/*`, `theme/*`, `tests/*`).
  - Verificati **15/15 test unitari OK**.
- **Prossimo step:** Pronto per **`committa`** quando vuoi pubblicare le modifiche.

### 2026-12-26 — Sessione 12 (Doppio README sincronizzato EN/IT)
- **Modifiche effettuate:**
  - Aggiunti link di switch reciproco in cima a `README.md` (`🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)`) e creato `README_ITA.md` come traduzione fedele in italiano.
  - Aggiornati `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md` e `docs/skills/release_protocol.md` con il vincolo di aggiornare sempre entrambi i README ad ogni `committa`/`rilascia`.
  - Aggiornato `PROJECT_MAP.md` aggiungendo `README_ITA.md`.
- **Prossimo step:** Pronto per **`committa`** (senza commit/push automatici).

### 2026-12-26 — Sessione 13 (Preview Board dell'app al posto della Brand Board nei README)
- **Modifiche effettuate:**
  - Generata l'immagine **Preview Board** dell'app (`docs/reference/preview-board.png`) con Barra di Stato Persistente, `I miei modelli` e `Esplora`.
  - Aggiornati `README.md` e `README_ITA.md` con la sezione **Preview Board** / **Preview Board / Anteprima App** puntata a `docs/reference/preview-board.png`.
  - Aggiornate le regole in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md`, `docs/skills/release_protocol.md` e `PROJECT_MAP.md`.
- **Prossimo step:** Pronto per **`committa`** (senza commit/push automatici).

### 2026-12-26 — Sessione 14 (Separazione Stabile vs Beta + rilascio `v0.2.3` / `v0.2.4-beta.1`)
- **Modifiche effettuate:**
  - Aggiornato `.github/workflows/release.yml` affinché i tag `-beta` siano sempre pubblicati con `prerelease: true` e `make_latest: false` (e i tag stabili `vX.Y.Z` con `prerelease: false` e `make_latest: true`).
  - Separati chiaramente i blocchi **Stabile (`Latest`)** e **Beta (`Pre-release`)** nella sezione Download di `README.md` e `README_ITA.md`, specificando `BonsAI-windows-x64.zip` (contiene `BonsAI.exe`).
  - Resa permanente e vincolante la regola in `AGENTS.md`, `.agents/skills/release-protocol/SKILL.md` e `docs/skills/release_protocol.md`.
  - Rilasciata versione stabile **`v0.2.3`** su `main` e aperta beta **`v0.2.4-beta.1`** su `dev`.
- **Prossimo step:** Verificare la pubblicazione separata `Latest` (`v0.2.3`) e `Pre-release` (`v0.2.4-beta.1`) su GitHub Releases.

### 2026-12-26 — Sessione 15 (Installer Windows `BonsAI-Setup.exe` + Auto-updater in-app)
- **Modifiche effettuate:**
  - Creato `installer/bonsai.iss` (Inno Setup 6): genera `BonsAI-Setup.exe` per utente (`PrivilegesRequired=lowest`), multilingua con salvataggio BCP-47 in `settings.json`, `CloseApplications=yes` per aggiornamento in-place, scorciatoia Start Menu + Desktop opzionale e riavvio opzionale (incluso `/launch=1` post-update silenzioso).
  - Aggiornato `.github/workflows/release.yml` su `windows-latest` per compilare e pubblicare `BonsAI-Setup.exe` (mantenendo `prerelease`/`make_latest` separati) e aggiornati i link Windows diretti in `README.md` e `README_ITA.md`.
  - Creato `bonsai/updater.py` ed esteso `bonsai/settings.py` (preservazione `skipped_version` e `language`), aggiunti endpoint locali `/api/update/check`, `/api/update/status`, `/api/update/skip`, `/api/update/download-and-install` in `bonsai/server.py` e aggiornato `bonsai.spec` per includere `version.json`.
  - Integrata UI auto-updater (`index.html`, `theme/app.css`, `theme/app.js`, `theme/i18n/it.json`, `theme/i18n/en.json`): controllo automatico non bloccante all'avvio + periodico ogni 4 ore, pulsante manuale *"Controlla aggiornamenti"* in *Il mio PC*, badge discreto nella Barra di Stato e modale amichevole con barra di avanzamento.
  - Aggiunti test unitari in `tests/test_updater.py`.
  - Formalizzata la **regola permanente e vincolante** su `BonsAI-Setup.exe` + auto-updater + controlli bloccanti pre-rilascio in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md` e `docs/skills/release_protocol.md`.
### 2026-12-26 — Sessione 16 (Installer 11 lingue con `.isl` `zh`/`hi` + lingue opzionali on-demand)
- **Modifiche effettuate:**
  - Aggiunti `installer/languages/ChineseSimplified.isl` (`zh`) e `installer/languages/Hindi.isl` (`hi`) e registrate tutte e **11 le lingue** in `installer/bonsai.iss`.
  - Aggiornato `bonsai.spec` per impacchettare solo l'inglese (`theme/i18n/en.json`) come lingua base e `installer/bonsai.iss` per copiare la lingua extra in `{localappdata}\BonsAI\i18n` **solo** se scelta durante il Setup (`Check: IsSelectedLang(...)`).
  - Creato `bonsai/i18n_manager.py`, aggiunti gli endpoint `/api/i18n/languages`, `/api/i18n/{lang}.json` e `/api/i18n/download` in `bonsai/server.py` e aggiornato `theme/i18n.js` per scaricare su richiesta le lingue non ancora installate (indicate con `↓` nel menu lingua).
  - Aggiunti test unitari `tests/test_i18n_manager.py` (totale: **25/25 OK**).
  - Ottimizzato `.github/workflows/release.yml` rimuovendo il trigger duplicato su `branches: [main, dev]` (ora gira solo su tag `v*` o `workflow_dispatch`).
  - Risolto il **404 di `BonsAI-Setup.exe`** nelle release GitHub: artifact dedicato `BonsAI-windows-installer` in root + controllo bloccante `test -f artifacts/BonsAI-Setup.exe` in `publish-release`.
  - Riscritti da zero `README.md` e `README_ITA.md` con struttura pulita a 7 sezioni, link diretti `/releases/latest/download/...` e nessun riferimento a `Mestolo 2011`; aggiornata la skill `release-protocol`.
  - Ridisegnate `assets/brand/bonsai-icon-512.png` e `assets/brand/bonsai.ico` (multi-risoluzione 16–256px) con bonsai stilizzato su sfondo **completamente trasparente** (zero riquadro, zero alone bianco sulla barra delle applicazioni scura).
  - Aggiornato `app.py` per aprire la finestra nativa massimizzata (`maximized=True`, `fullscreen=False`), a tutta pagina rispettando sempre la barra delle applicazioni del sistema.
### 2026-12-26 — Sessione 17 (Riorganizzazione `I miei modelli` a 5 categorie + fix Ollama/LM Studio)
- **Modifiche effettuate:**
  - **Fix falso positivo `LM Studio`:** rimosso il token generico `"lms"` (che collideva con `Intel LMS.exe` su Windows) da `bonsai/services/monitor.py` e aggiunta verifica del percorso reale in `bonsai/adapters/lmstudio.py`.
  - **Ollama sempre visibile anche da spento:** aggiunto `_scan_disk_manifests()` in `bonsai/adapters/ollama.py` (supporta `OLLAMA_MODELS` e `~/.ollama/models/manifests`) e cache SQLite in `bonsai/scanner.py`.
  - **Refresh forzato all'avvio di Ollama:** `OllamaAdapter.start()` fa polling su `http://127.0.0.1:11434/api/tags` ogni `0.5s` (fino a `12s`), quindi la UI aggiorna subito stato e modelli senza ricaricare l'app.
  - **Scanner 5 categorie (`bonsai/scanner.py` + `GET /api/inventory` + `POST /api/inventory/scan` + `POST /api/settings/scan-dirs`):** separa `Modelli di testo e assistenti`, `Altri modelli e strumenti specializzati` (OCR, PII, ONNX, GGUF + cartelle personalizzate), `Motori locali`, `App AI/Harness/Agenti` e `Servizi Cloud / Chiavi API` (sola presenza, mai valori in chiaro).
  - Riorganizzata la UI di `I miei modelli` (`index.html`, `theme/app.css`, `theme/app.js`) e aggiunti test unitari `tests/test_scanner.py`.
  - Corretto parsing cross-platform dei percorsi Windows in `bonsai/services/monitor.py` per far passare `test_lmstudio_rejects_generic_lms_process` anche su Linux e macOS (`30/30 OK`).
- **Prossimo step:** Verificare CI verde su tutte e 3 le piattaforme per `v0.2.9` e `v0.2.10-beta.1`.
