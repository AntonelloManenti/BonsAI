# Changelog — BonsAI

Tutte le modifiche rilevanti del progetto sono documentate in questo file.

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
