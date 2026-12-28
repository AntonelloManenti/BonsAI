# Changelog — BonsAI

All notable changes to this project are documented in this file.

## [0.2.12-beta.13] — 2026-12-28 *(Beta)*
### Fixed
- **Python 3.12 compatibility (`tests/test_updater.py`):** replaced `cmd_path.read_text(encoding="utf-8", newline="")` (added in Python 3.13) with `cmd_path.read_bytes().decode("utf-8").splitlines()` so `test_windows_update_cmd_syntax_with_cmd_exe` passes on GitHub Actions `windows-latest` (Python 3.12.10).

## [0.2.12-beta.12] — 2026-12-28 *(Beta)*
### Fixed
- **Windows CI unit test (`tests/test_updater.py`):** replaced the live `tasklist`/`ping` calls inside `test_windows_update_cmd_syntax_with_cmd_exe` with a deterministic instant dry-run (`< 0.3s`) that still executes the real `if (...)` control flow via `cmd.exe /c` with `stdin=subprocess.DEVNULL` and `timeout=5`.

## [0.2.12-beta.11] — 2026-12-28 *(Beta)*
### Fixed
- **Windows update helper `.cmd` batch syntax & line endings (`bonsai/updater.py`):** removed unescaped parentheses inside the `if %TRIES% GEQ %MAX_TRIES% (...)` block (avoiding premature block close and `cmd.exe` crash right after `Helper started...`) and wrote the `.cmd` script with `write_bytes(...)` so line endings are strictly `\r\n` instead of `\r\r\n`.
- **Unit test coverage (`tests/test_updater.py`):** added assertions for absence of `\r\r\n`, absence of unescaped `(` / `)` inside `echo` lines within `if (...)` blocks, and a dry-run `cmd.exe /c` syntax check.

## [0.2.12-beta.10] — 2026-12-28 *(Beta)*
### Fixed
- **Strict Beta-only updater channel isolation (`bonsai/updater.py`):** enforced `/releases` endpoint only (rejecting `/releases/latest` on `beta`), required **both** `prerelease == True` **and** `"-beta"` in `tag_name`, and blocked any fallback to `BonsAI-Setup.exe` or `html_url` when a Beta release lacks a `Beta`-named asset. Added pre-download defense blocking any non-Beta asset name or URL on the Beta channel.
- **Definitive Windows detached auto-updater and relaunch (`bonsai/updater.py`, `app.py`, `installer/bonsai.iss`):** validated downloaded `.exe` size (`> 0`), extension, and `Beta` filename before launching `%TEMP%\bonsai_beta_update_<pid>.cmd` with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` and `DEVNULL` streams. The script waits up to 18s for the exact old PID, runs Inno Setup synchronously with `start /wait "" ... /LOG="%LOCALAPPDATA%\BonsAI-Beta\inno_update.log"`, logs `%ERRORLEVEL%` to `%LOCALAPPDATA%\BonsAI-Beta\update.log`, explicitly relaunches `"<install_dir>\BonsAI Beta.exe"` if not already running, and self-deletes. Registered clean `pywebview` + `127.0.0.1` server shutdown hook after `subprocess.Popen` returns a valid PID.

## [0.2.12-beta.9] — 2026-12-28 *(Beta)*
### Added
- **Home file attachments across all 14 activities (`ui/sections/home/home.js`, `ui/shell.css`):** added explicit `accepted_inputs` and `file_types` configuration for every Home card, Drag & Drop upload zones (`Allega file`, `Allega immagine o PDF`, `Allega audio`), and removable attachment chips with image thumbnail previews.
- **Direct model resolution without Catalog dead-end (`bonsai/detection/home_router.py`, `bonsai/detection/specialty_router.py`, `ui/sections/home/home.js`):** replaced `Apri Catalogo (...)` in activity workspaces with a linear actionable banner showing the recommended model, **`Usa`** / **`Avvia e usa`** when already installed, and **`Scarica e avvia`** with an in-app progress bar when missing.
- **Local document, OCR & ASR runner (`bonsai/detection/local_runner.py`, `bonsai/server.py`):** added zero-heavy-dependency document extraction (`.txt`, `.md`, `.csv`, `.docx`, `.pdf`), direct local OCR execution for standalone specialists (e.g., `PP-OCRv6 small det` ONNX via `rapidocr_onnxruntime` / `paddleocr` / `tesseract` / Windows WinRT OCR fallback), optional `faster-whisper` ASR support, and base64 JSON `attachments` on `POST /api/home/run`.

## [0.2.12-beta.8] — 2026-12-28 *(Beta)*
### Added
- **Specialist-First auto-extensible Home router (`bonsai/detection/specialty_router.py`, `bonsai/detection/home_router.py`):** declarative `SPECIALTY_REGISTRY` (11 specialties) and `USE_CASE_REGISTRY` (all 14 Home activities) with hard cross-domain exclusions (`coder`/`ocr`/`asr`/`pii`/`vision`), live `psutil` context injection for PC optimization, and `repeat_penalty = 1.15`.
- **Catalog aligned with `specialty_registry` (`bonsai/detection/catalog_manager.py`, `ui/sections/catalog/catalog.js`):** dynamic specialty filter pills, `Consigliati per il tuo PC` highlight section with missing-task badges, live free-RAM compatibility scoring, and Home deep-link filtering.
- **Redesigned sidebar Live Monitor (`bonsai/services/monitor.py`, `theme/tokens.css`, `ui/shell.css`, `ui/shell.js`):** backend-computed traffic-light health verdict (`PC OK` / `Attenzione: RAM bassa` / `CPU sotto sforzo` / `VRAM quasi piena` / `Risorse al limite`), real PC RAM bar (`RAM: X.X / Y.Y GB (Z.Z GB liberi)`), separate `AI in RAM` secondary row, CPU and GPU/VRAM status lines, and concise engine indicator.
### Docs
- Added permanent fast isolated `.venv` testing rule in `AGENTS.md`.
- Updated localized EN/IT README hero banners and side-by-side Preview Board images (`README.md`, `README_ITA.md`) and marked all 6 localized assets as protected.

## [0.2.12-beta.7] — 2026-12-28 *(Beta)*
### Added
- **In-app Uninstall for Beta & Stable (`POST /api/system/uninstall`, `index.html`, `ui/shell.js`):** removed the `channel == "stable"` restriction so **BonsAI Beta** also shows **`Disinstalla BonsAI Beta`** in Settings with an explicit confirmation modal clarifying that only the Beta edition is removed (never touching side-by-side Stable or external/Ollama models).
- **Persistent live AI monitor & alert-only sidebar dots (`bonsai/services/monitor.py`, `index.html`, `ui/shell.js`, `ui/shell.css`):** polls `GET /api/system/monitor` every 2.5s when an engine/model is active, displays live metrics/alerts and **`Spegni modello (Scarica RAM)`**, and removes the static dot from healthy active nav items (amber/red dots only for real warnings/errors).
- **Extended `Il mio PC` view (`bonsai/hardware/`, `bonsai/detection/detector.py`, `ui/sections/my_pc/my_pc.js`):** added OS/architecture/build/RAM-type/GPU-VRAM specs strip, rounded pill box for **`Esempi adatti (indicativi):`**, and redesigned live-synced bottom environment card.
### Fixed
- **Input focus double red border (`theme/tokens.css`, `ui/shell.css`):** replaced inner input focus ring with a single clean Deep Moss `:focus-within` ring on the outer container.
- **Windows updater loop fix (backported from `v0.2.15`):** included in `dev` at commit `1d8f78b`.

## [0.2.12-beta.6] — 2026-12-28 *(Beta)*
### Fixed
- **Strict Beta/Stable updater isolation (`bonsai/updater.py`):** Beta builds now only check and download `-beta` pre-releases (never falling back to Stable installers), preventing the Beta → Stable infinite update loop; also clears cached update state when already up to date.

## [0.2.12-beta.5] — 2026-12-28 *(Beta)*
### Fixed
- **Cross-platform auto-updater relaunch (`bonsai/updater.py`, `installer/bonsai.iss`):** fixed missing `/launch=1` parameter on Windows, switched to detached helper scripts on Windows (`.cmd` with `CREATE_BREAKAWAY_FROM_JOB` fallback), macOS (DMG mount, `.app` replace, `xattr -cr`, `open -n`), and Linux (`.tar.gz` extract, `chmod +x`, `nohup`), and added `update.log` diagnostic logging in the user data folder.

## [0.2.12-beta.4] — 2026-12-28 *(Beta)*
### Fixed
- **Windows CI scanner false positive (`bonsai/detection/detector.py`):** replaced full-path substring matching for `.bin` model hints with word-boundary regex matching against filename and immediate parent folder only, preventing paths like `runneradmin` from matching `"ner"`.

## [0.2.12-beta.3] — 2026-12-28 *(Beta)*
### Added
- **Hybrid 74-entry runtime & harness registry (`bonsai/detection/`):** declarative registry covering 37 external inference engines and 37 agent harnesses, plus strict zero-false-positive detection and offline disk model discovery.
- **Operational `Il mio PC` module (`my_pc`):** honest GPU/RAM/CPU/AVX2 verdict (`GET /api/system/report`) distinguishing integrated vs dedicated GPUs, dynamic low-free-RAM alert, concrete indicative model examples, and essential 3-row live environment summary.
- **Operational `I miei modelli` module (`my_models`):** manage, unload from RAM, open folder, and safely uninstall models (no `Usa`/chat button), with mandatory safety lock blocking single-file deletion of models owned by third-party apps.
- **Operational `Catalogo` module (`catalog`):** offline-first SQLite `catalog_v2` cache with honest compatibility badges (`Consigliato` / `Al limite` / `Non adatto`), installed cross-check, disk validation, and background install progress.
- **Operational `Home` hub (`home`):** zero-noise workspace and local chat with automatic best-model routing (`POST /api/home/run`), transparent Ollama auto-start, contextual task controls, low-RAM hint, and `Ferma / Scarica dalla RAM`.
### Fixed
- Added `Cache-Control: no-store` middleware in `bonsai/server.py` and versioned UI assets in `index.html` to prevent stale browser caching.
- Clarified integrated GPU wording as `fino a X.X GB condivisi con la RAM`.

## [0.2.12] — 2026-12-28 *(Stable)*
### Added
- **Modular 4-section UI architecture (`ui/sections/`):** separated `home`, `my_pc`, `my_models`, and `catalog` behind a lightweight navigation shell (`ui/shell.js`, `ui/shell.css`) powered exclusively by `theme/tokens.css`.
- **New fixed left sidebar (`--color-deep-moss`):** official circular theme-adaptive logo (`bonsai-site-logo.png`), `BonsAI` wordmark, 4 navigation items (`Home`, `Il mio PC`, `I miei modelli`, `Catalogo`), and footer `Impostazioni` button (removed `PC pronto`).
- **Strict Stable vs Beta channel separation:** dynamic title (`BonsAI — vX.Y.Z` vs `BonsAI Beta — vX.Y.Z-beta.N`), icons, and `BETA` badge driven exclusively by `version.json` (zero Beta references on Stable builds).
- **New `Home` hub with 14 activities and persistent dynamic sorting:** clean `Ciao! Cosa facciamo oggi?` header, free-text prompt bar (`Inizia`), 4-column scrollable grid of 14 activities with full-width terracotta CTAs (no arrows), and persistent usage-based ordering saved locally in `settings.json` (`/api/home/activity-stats`, `/api/home/activity-click`).
### Fixed
- Guarded restricted VS Code settings access in `bonsai/scanner.py` against `OSError`/`PermissionError`.

## [0.2.12-beta.2] — 2026-12-28 *(Beta)*
### Changed
- Preview release of the modular 4-section sidebar shell, new `Home` hub with 14 dynamically sorted activities, and strict Stable/Beta channel separation.

## [0.2.12-beta.1] — 2026-12-27 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.11` (includes channel-aware auto-updater and one-click OS updates).

## [0.2.11] — 2026-12-27 *(Stable)*
### Fixed
- **Channel-aware auto-updater (`bonsai/updater.py`):** `_select_asset()` now matches both Stable and Beta release assets across Windows (`BonsAI-Setup.exe` / `BonsAI-Beta-Setup.exe`), macOS (`.dmg`), and Linux (`.tar.gz`).
- **One-click updates on all 3 OS:** Windows runs silent detached Inno Setup (`/SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS`) and restarts cleanly; macOS downloads to `~/Downloads` and opens the `.dmg`; Linux downloads to `~/Downloads` and opens the folder (`xdg-open`).
- **Cleaner update modal (`theme/app.js`):** hides the manual download fallback box unless a real network/permission error occurs, displaying live download progress percentage.

## [0.2.11-beta.1] — 2026-12-27 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.10` (builds side-by-side `BonsAI Beta` with `BonsAI-Beta-Setup.exe` and Terracotta Clay icon).

## [0.2.10] — 2026-12-27 *(Stable)*
### Added
- **Side-by-side Stable/Beta isolation (`bonsai/identity.py`):** separate app name (`BonsAI Beta`), window title, bundle ID, `AppId`, `BonsAI-Beta-Setup.exe` installer, and user data folders (`BonsAI` vs `BonsAI-Beta` / `.bonsai-beta`) across Windows, macOS, and Linux.
- **Terracotta Clay (`#D64033`) Beta icons** (`bonsai-icon-beta-1024.png`, `bonsai-icon-beta-512.png`, `bonsai-icon-beta.ico`, `bonsai-icon-beta.icns`) and official circular Stable app icons.
- **In-app Settings panel & `BETA` header badge:** accessible via gear icon (`settings.svg`), showing version/channel, auto-update toggle, manual check, update/skip actions, and GitHub links.
- **Protected brand assets & theme-adaptive site logo:** `bonsai-readme-hero.png` centered below badges in both READMEs and `bonsai-site-logo.png` rendered via CSS `mask-image`.
- **Option 1 Swiss-Botanical Editorial tokens & `currentColor` icon system:** centralized `theme/tokens.css`, 11 `currentColor` SVGs, `assets/icons/sprite.svg`, and `assets/icons/icons.js`.
- **Workflow & docs:** introduced `git-release-workflow` skill, unified English-only internal docs, and aligned canonical 7-section EN/IT READMEs.

## [0.2.10-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.9`.

## [0.2.9] — 2026-12-26 *(Stable)*
### Fixed
- **Cross-platform compatibility for `LM Studio` test on Linux/macOS:** normalized `\` → `/` separators in `bonsai/services/monitor.py` before extracting the executable's parent directory, so `test_lmstudio_rejects_generic_lms_process` passes on Windows, macOS, and Linux (`30/30 OK`).

## [0.2.9-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.8`.

## [0.2.8] — 2026-12-26 *(Stable)*
### Added
- **New transparent stylized bonsai icon** (`assets/brand/bonsai-icon-512.png`, `assets/brand/bonsai.ico` 16–256 px, no box or white halo on dark taskbars).
- **Maximized window on startup** (`maximized=True`, `fullscreen=False` in `app.py`): full-page while always respecting the OS taskbar.
- **5-category `My Models` reorganization** (`bonsai/scanner.py` + `GET /api/inventory` + `POST /api/inventory/scan` + `POST /api/settings/scan-dirs`): Text models, Other specialized models (OCR/PII/ONNX/GGUF + custom folders), Local engines, AI apps/Agents, and Cloud services / API keys (presence only, never plaintext values).
### Fixed
- **`LM Studio` false positive:** removed generic `"lms"` token (collision with `Intel LMS.exe`) and added parent-folder verification in `monitor.py` / `lmstudio.py`.
- **Ollama models always visible even when stopped:** direct manifest reading from disk (`OLLAMA_MODELS` / `~/.ollama/models/manifests`) + SQLite cache + `/api/tags` polling on startup.
- Unit tests `tests/test_scanner.py` (**30/30 OK**).

## [0.2.8-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.7`.

## [0.2.7] — 2026-12-26 *(Stable)*
### Fixed
- **Publish `BonsAI-Setup.exe` in GitHub Releases:** fixed folder nesting bug in `actions/upload-artifact@v4` (`.github/workflows/release.yml`); `BonsAI-Setup.exe` is now copied to root, uploaded as a dedicated `BonsAI-windows-installer` artifact, and verified with `test -f artifacts/BonsAI-Setup.exe` before publishing.
### Changed
- **Clean synchronized READMEs (`README.md` / `README_ITA.md`):** essential 7-section structure, removed `Mestolo 2011` and redundant sections, direct `/releases/latest/download/...` links, and updated rules in `release-protocol`.

## [0.2.7-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.6`.

## [0.2.6] — 2026-12-26 *(Stable)*
### Changed
- **CI/CD optimization:** removed duplicate `branches: [main, dev]` trigger from `.github/workflows/release.yml` (the workflow now runs only on `v*` tags or `workflow_dispatch`, eliminating redundant builds).

## [0.2.6-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.5`.

## [0.2.5] — 2026-12-26 *(Stable)*
### Added
- **11/11 languages in the Inno Setup wizard:** added `installer/languages/ChineseSimplified.isl` (`zh`) and `installer/languages/Hindi.isl` (`hi`).
- **Optional / on-demand languages (`bonsai/i18n_manager.py`):** the app ships only **English (`en.json`)** by default; Setup installs any extra language selected by the user into `{localappdata}\BonsAI\i18n` (`Check: IsSelectedLang(...)`), and other languages can be downloaded later directly from the app (`/api/i18n/languages`, `/api/i18n/{lang}.json`, `/api/i18n/download`).
- Updated `theme/i18n.js` with `↓` indicator and automatic download on selection.
- Added unit tests `tests/test_i18n_manager.py` (**25/25 OK**).

## [0.2.5-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.4`.

## [0.2.4] — 2026-12-26 *(Stable)*
### Added
- **Single Windows installer `BonsAI-Setup.exe`** (`installer/bonsai.iss`, Inno Setup 6): per-user installation (`PrivilegesRequired=lowest`), multilingual with BCP-47 language saved to `settings.json`, `CloseApplications=yes` for in-place updates, Start Menu / optional Desktop shortcuts, and optional relaunch (including `/launch=1` after silent update).
- **In-app auto-update system** (`bonsai/updater.py` + `/api/update/check`, `/api/update/status`, `/api/update/skip`, `/api/update/download-and-install` endpoints): reads from `version.json`, channel-aware SemVer comparison (`stable` / `beta`), `skipped_version` in `settings.json`, automatic check on startup + every 4 hours, manual **"Check for updates"** button in *My PC*, Status Bar badge, and modal with progress bar.
- **GitHub Actions CI/CD:** mandatory build and publication of `BonsAI-Setup.exe` on `windows-latest` with direct links in `README.md` and `README_ITA.md`.
- **Permanent rule and blocking pre-release checks** in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md`, and `docs/skills/release_protocol.md`.
- Unit tests `tests/test_updater.py` (**22/22 OK**).

## [0.2.4-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.3`.

## [0.2.3] — 2026-12-26 *(Stable)*
### Added
- **App Preview Board** (`docs/reference/preview-board.png`) embedded in both READMEs (`README.md` and `README_ITA.md`).
- **Synchronized dual README (EN/IT)** with mutual top switch links.
- **Setup -> App language handoff** via `settings.json` (`bonsai/settings.py`, `GET/POST /api/settings`, `"en"` fallback) and multilingual Windows installer (`packaging/windows/bonsai_installer.iss`).
- **Stable vs Beta separation** in `.github/workflows/release.yml` (`prerelease: true`, `make_latest: false` for `-beta` tags) and in the Download tables of both READMEs (`BonsAI-windows-x64.zip` contains `BonsAI.exe`).
### Changed
- Translated comments, docstrings, and technical text across 24 source files into English per the binding rule in `AGENTS.md`.

## [0.2.3-beta.1] — 2026-12-26 *(Beta)*
### Changed
- Opened beta cycle on `dev` aligned with stable `v0.2.2`.

## [0.2.2] — 2026-12-26 *(Stable)*
### Added
- Introduced the dedicated **`release-protocol`** skill ([`.agents/skills/release-protocol/SKILL.md`](.agents/skills/release-protocol/SKILL.md) and [`docs/skills/release_protocol.md`](docs/skills/release_protocol.md)) with an interactive 3-option menu on `"committa"` / `"commit"` / `"aggiorna"` / `"aggiorna github"`.
- Added **`version.json`** at root as the single source of truth for version and SemVer channel.
- Streamlined `AGENTS.md` leaving a binding pointer to the `release-protocol` skill.

## [0.2.1] — 2026-12-26 *(Stable)*
### Added
- **`committa` operational rule** in `AGENTS.md`: mandatory channel selection (*Beta only `dev`*, *Stable only `main`*, *Both `dev` + `main`*), test run, SemVer bump, docs and `CHANGELOG.md` update, commit/push, and `vX.Y.Z` tag.
- **Built-in local chat** (`POST /api/chat` + simple chat modal in UI) accessible by clicking **Use** on an Ollama model.
- **Multi-platform GitHub Actions CI/CD** (`.github/workflows/release.yml`): automated build for **Windows**, **macOS**, and **Linux** on every push to `main`/`dev` and GitHub Releases publication on every `v*` tag.
- **Multilingual support (11 languages):** `it`, `en`, `es`, `fr`, `de`, `pt`, `ar` (**RTL** support), `zh`, `ja`, `ko`, `hi`.

## [0.2.0] — 2026-12-26 *(Initial stable)*
### Added
- **`BAI Proposal v2` Design System:** warm palette, readable sans-serif typography for non-technical users (zero monospace in general UI), 3 SVG logos (`assets/brand/`), 7 line-art icons (`assets/icons/`), and native icons (`bonsai.ico`, `bonsai-icon-512.png`).
- **Native desktop app (`pywebview` + `FastAPI`/`uvicorn` on `127.0.0.1`):** terminal-free launch and clean backend shutdown.
- **Isolated hardware/OS layer (`win32`/`darwin`):** CPU, cores/threads, `AVX2`/`NEON`, RAM, disk, and GPU/VRAM with fallback to *"CPU only"*.
- **Runtime adapters & `My Models`:** isolated connectors for `Ollama`, `LM Studio`, `llama.cpp`, `colibri`, cascading alerts before uninstallation, and deterministic *"What do you want to do today?"* advisor.
- **`Explore` section:** open-source catalog with offline SQLite cache, live compatibility badges, and direct download via Ollama.
- **Desktop packaging:** `bonsai.spec` (`PyInstaller`), `packaging/build.py`, Windows Inno Setup installer, and macOS `.dmg` script.
