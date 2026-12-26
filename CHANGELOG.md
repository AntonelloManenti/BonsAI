# Changelog — BonsAI

Tutte le modifiche rilevanti del progetto sono documentate in questo file.

## [0.2.10-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.9`.

## [0.2.9] — 2026-12-26 *(Stabile)*
### Risolto
- **Compatibilità cross-platform test `LM Studio` su Linux/macOS:** normalizzati i separatori `\` → `/` in `bonsai/services/monitor.py` prima di estrarre la cartella padre dell'eseguibile, così `test_lmstudio_rejects_generic_lms_process` passa su Windows, macOS e Linux (`30/30 OK`).

## [0.2.9-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.8`.

## [0.2.8] — 2026-12-26 *(Stabile)*
### Aggiunto
- **Nuova icona bonsai stilizzata trasparente** (`assets/brand/bonsai-icon-512.png`, `assets/brand/bonsai.ico` 16–256 px, zero riquadro o alone bianco su taskbar scura).
- **Finestra massimizzata all'avvio** (`maximized=True`, `fullscreen=False` in `app.py`): a tutta pagina rispettando sempre la barra delle applicazioni.
- **Riorganizzazione `I miei modelli` a 5 categorie** (`bonsai/scanner.py` + `GET /api/inventory` + `POST /api/inventory/scan` + `POST /api/settings/scan-dirs`): Modelli di testo, Altri modelli specializzati (OCR/PII/ONNX/GGUF + cartelle personalizzate), Motori locali, App AI/Agenti e Servizi Cloud / Chiavi API (sola presenza, mai valori in chiaro).
### Risolto
- **Falso positivo `LM Studio`:** rimosso il token generico `"lms"` (collisione con `Intel LMS.exe`) e aggiunta verifica cartella padre in `monitor.py` / `lmstudio.py`.
- **Modelli Ollama sempre visibili anche da spento:** lettura diretta manifesti da disco (`OLLAMA_MODELS` / `~/.ollama/models/manifests`) + cache SQLite + polling `/api/tags` all'avvio.
- Test unitari `tests/test_scanner.py` (**30/30 OK**).

## [0.2.8-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.7`.

## [0.2.7] — 2026-12-26 *(Stabile)*
### Risolto
- **Publish `BonsAI-Setup.exe` nelle GitHub Releases:** corretto bug di annidamento cartelle in `actions/upload-artifact@v4` (`.github/workflows/release.yml`), ora `BonsAI-Setup.exe` viene copiato in root, caricato come artifact dedicato `BonsAI-windows-installer` e verificato con `test -f artifacts/BonsAI-Setup.exe` prima della pubblicazione.
### Modificato
- **README puliti e sincronizzati (`README.md` / `README_ITA.md`):** struttura essenziale a 7 sezioni, rimossi `Mestolo 2011` e sezioni ridondanti, link diretti `/releases/latest/download/...` e regole aggiornate in `release-protocol`.

## [0.2.7-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.6`.

## [0.2.6] — 2026-12-26 *(Stabile)*
### Modificato
- **Ottimizzazione CI/CD:** rimosso il trigger duplicato su `branches: [main, dev]` da `.github/workflows/release.yml` (il workflow gira ora solo su tag `v*` o `workflow_dispatch`, eliminando build ridondanti).

## [0.2.6-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.5`.

## [0.2.5] — 2026-12-26 *(Stabile)*
### Aggiunto
- **11/11 lingue nello wizard Inno Setup:** aggiunti `installer/languages/ChineseSimplified.isl` (`zh`) e `installer/languages/Hindi.isl` (`hi`).
- **Lingue opzionali / on-demand (`bonsai/i18n_manager.py`):** l'app include di default solo **Inglese (`en.json`)**; il Setup installa in `{localappdata}\BonsAI\i18n` l'eventuale lingua extra scelta dall'utente (`Check: IsSelectedLang(...)`), e le altre lingue possono essere scaricate in seguito direttamente dall'app (`/api/i18n/languages`, `/api/i18n/{lang}.json`, `/api/i18n/download`).
- Aggiornato `theme/i18n.js` con indicatore `↓` e download automatico su selezione.
- Aggiunti test unitari `tests/test_i18n_manager.py` (**25/25 OK**).

## [0.2.5-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.4`.

## [0.2.4] — 2026-12-26 *(Stabile)*
### Aggiunto
- **Installer Windows singolo `BonsAI-Setup.exe`** (`installer/bonsai.iss`, Inno Setup 6): installazione per utente (`PrivilegesRequired=lowest`), multilingua con salvataggio lingua BCP-47 in `settings.json`, `CloseApplications=yes` per aggiornamento in-place, scorciatoie Start Menu / Desktop opzionale e riavvio opzionale (incluso `/launch=1` post-update silenzioso).
- **Sistema di auto-aggiornamento in-app** (`bonsai/updater.py` + endpoint `/api/update/check`, `/api/update/status`, `/api/update/skip`, `/api/update/download-and-install`): lettura da `version.json`, confronto SemVer per canale (`stable` / `beta`), `skipped_version` in `settings.json`, controllo automatico all'avvio + ogni 4 ore, pulsante manuale **"Controlla aggiornamenti"** in *Il mio PC*, badge nella Barra di Stato e modale con barra di avanzamento.
- **CI/CD GitHub Actions:** compilazione e pubblicazione obbligatoria di `BonsAI-Setup.exe` su `windows-latest` con link diretti in `README.md` e `README_ITA.md`.
- **Regola permanente e controlli bloccanti pre-rilascio** in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md` e `docs/skills/release_protocol.md`.
- Test unitari `tests/test_updater.py` (**22/22 OK**).

## [0.2.4-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.3`.

## [0.2.3] — 2026-12-26 *(Stabile)*
### Aggiunto
- **Preview Board dell'app** (`docs/reference/preview-board.png`) integrata nei due README (`README.md` e `README_ITA.md`).
- **Doppio README sincronizzato (EN/IT)** con link di switch reciproco in cima.
- **Setup -> App language handoff** via `settings.json` (`bonsai/settings.py`, `GET/POST /api/settings`, fallback `"en"`) e installer Windows multilingua (`packaging/windows/bonsai_installer.iss`).
- **Separazione Stabile vs Beta** in `.github/workflows/release.yml` (`prerelease: true`, `make_latest: false` per tag `-beta`) e nelle tabelle Download di entrambi i README (`BonsAI-windows-x64.zip` contiene `BonsAI.exe`).
### Modificato
- Tradotti in inglese commenti, docstring e testi tecnici dei 24 file sorgente secondo la regola vincolante in `AGENTS.md`.

## [0.2.3-beta.1] — 2026-12-26 *(Beta)*
### Modificato
- Apertura ciclo beta su `dev` allineato alla stabile `v0.2.2`.

## [0.2.2] — 2026-12-26 *(Stabile)*
### Aggiunto
- Introdotta la skill dedicata **`release-protocol`** ([`.agents/skills/release-protocol/SKILL.md`](.agents/skills/release-protocol/SKILL.md) e [`docs/skills/release_protocol.md`](docs/skills/release_protocol.md)) con menu interattivo a 3 opzioni su `"committa"` / `"commit"` / `"aggiorna"` / `"aggiorna github"`.
- Aggiunto **`version.json`** nella root come unica fonte di verità per versione e canale SemVer.
- Alleggerito `AGENTS.md` lasciando un rimando vincolante alla skill `release-protocol`.

## [0.2.1] — 2026-12-26 *(Stabile)*
### Aggiunto
- **Regola operativa `committa`** in `AGENTS.md`: richiesta obbligatoria del canale (*Solo Beta `dev`*, *Solo Stabile `main`*, *Entrambi `dev` + `main`*), esecuzione test, bump SemVer, aggiornamento docs e `CHANGELOG.md`, commit/push e tag `vX.Y.Z`.
- **Chat locale integrata** (`POST /api/chat` + modale chat semplice in UI) accessibile cliccando **Usa** su un modello Ollama.
- **CI/CD GitHub Actions multipiattaforma** (`.github/workflows/release.yml`): build automatica per **Windows**, **macOS** e **Linux** su ogni push a `main`/`dev` e pubblicazione su GitHub Releases per ogni tag `v*`.
- **Supporto multilingua (11 lingue):** `it`, `en`, `es`, `fr`, `de`, `pt`, `ar` (con supporto **RTL**), `zh`, `ja`, `ko`, `hi`.

## [0.2.0] — 2026-12-26 *(Stabile iniziale)*
### Aggiunto
- **Design System `BAI Proposal v2`:** palette calda, tipografia sans-serif leggibile per non addetti ai lavori (zero monospace nella UI generale), 3 loghi SVG (`assets/brand/`), 7 icone line-art (`assets/icons/`) e icone native (`bonsai.ico`, `bonsai-icon-512.png`).
- **App desktop nativa (`pywebview` + `FastAPI`/`uvicorn` su `127.0.0.1`):** avvio senza terminale e chiusura pulita del backend.
- **Layer hardware/OS isolato (`win32`/`darwin`):** CPU, core/thread, `AVX2`/`NEON`, RAM, disco e GPU/VRAM con fallback a *"Sola CPU"*.
- **Adapter runtime & `I miei modelli`:** connettori isolati per `Ollama`, `LM Studio`, `llama.cpp`, `colibri`, alert a cascata prima della disinstallazione e advisor deterministico *"Cosa vuoi fare oggi?"*.
- **Sezione `Esplora`:** catalogo open-source con cache SQLite offline, badge di compatibilità reali e download diretto tramite Ollama.
- **Packaging desktop:** `bonsai.spec` (`PyInstaller`), `packaging/build.py`, installer Inno Setup Windows e script `.dmg` macOS.
