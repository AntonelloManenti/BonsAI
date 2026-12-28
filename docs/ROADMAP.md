# BonsAI — Roadmap

Git workflow: modular development on branch `dev` before every merge into `main`.

## Confirmed Tech Stack

- **Native desktop app:** `pywebview` (WebView2 on Windows / WKWebView on macOS), terminal-free launch and automatic server shutdown when the window closes.
- **Local backend:** Python 3.11+ with `FastAPI` + `uvicorn` on `127.0.0.1` (dynamically chosen free port), `psutil`, `httpx`, `sqlite3`.
- **Frontend:** Vanilla HTML/CSS/JS (zero Node.js, zero heavy frameworks, direct reuse of `theme/` and `assets/`).
- **Packaging:** `PyInstaller` (`.exe` / `.app`) + standard Windows/macOS installers in the final phase.

## Phases

- [x] **Phase 0** — Visual identity (`BAI Proposal v2`), palette, typography, logos, and product specs (`docs/PRODUCT_SPEC.md`, `docs/reference/brand-board-v2.jpeg`).
- [x] **Phase 1** — Folder setup, operating docs, Design System (`theme/tokens.css`), SVG logos/icons (`assets/`), static UI shell (`index.html` + `theme/app.css`), and lightweight tech stack confirmation with **`pywebview`**.
- [x] **Phase 2** — Hardware/RAM/process detection layer (`win32`/`darwin`), FastAPI backend + native `pywebview` desktop launcher (`app.py`), and real persistent Status Bar (`/api/status`, `/api/profile`).
- [x] **Phase 3** — Runtime adapters (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`) and `My Models` section (management, service start/stop, RAM unload, uninstall with cascading alert, deterministic recommendations).
- [x] **Phase 4** — `Explore` section (taxonomy, offline SQLite local cache, lightweight sync from Ollama Library / Hugging Face / JSON index, compatibility badges, direct install).
- [x] **Phase 5** — Desktop Packaging & Installers (`PyInstaller` for Windows `.exe` and macOS `.app`, native icons, standard double-click installer without Python/terminal).

## Future Evolution Ideas (Out of MVP Scope)

- Saved usage profiles (e.g., *"8 GB RAM office mode"*, *"Coding mode"*).
- Quick side-by-side comparison of two models on the same local prompt.
- Synthetic local benchmark (`tok/s` and peak RAM) on a standard prompt.

---

## Session Status Log

### 2026-12-26 — Session 1 (Initial Setup & Phase 1)
- **Changes made:**
  - Copied and verified external reference files into `docs/PRODUCT_SPEC.md` and `docs/reference/brand-board-v2.jpeg`.
  - Created base documentation: `README.md`, `docs/DESIGN.md`, `docs/ROADMAP.md`, `PROJECT_MAP.md`, `AGENTS.md`.
  - Created centralized Design System in `theme/tokens.css` and UI styles in `theme/app.css`.
  - Created 3 SVG brand marks in `assets/brand/` and 7 line-art icons in `assets/icons/`.
  - Created static UI shell `index.html`.
- **Next step:** Confirm lightweight tech stack.

### 2026-12-26 — Session 2 (`pywebview` Stack Confirmation + Phase 2)
- **Changes made:**
  - Confirmed stack: Python 3.11+, `FastAPI` + `uvicorn`, `psutil`, `httpx`, `sqlite3`, `pywebview` (native desktop app), vanilla HTML/CSS/JS.
  - Added **Phase 5 (Desktop Packaging & Installers)** to `docs/ROADMAP.md`.
  - Created `app.py` (native `pywebview` launcher starting `uvicorn` on a free port on `127.0.0.1` and shutting it down cleanly on window close; supports `--serve-only` for tests).
  - Created `bonsai/server.py` (`/api/health`, `/api/profile`, `/api/status` endpoints + static files).
  - Created isolated hardware/OS layer: `bonsai/hardware/` (`models.py`, `common.py`, `win32.py`, `darwin.py`, `__init__.py`) with clean fallback to *"CPU only"*.
  - Created `bonsai/services/monitor.py` (process detection for `Ollama`, `LM Studio`, `llama.cpp`, `colibri` and read-only Ollama `/api/ps` RAM models check).
  - Extracted frontend logic into `theme/app.js` wired to live APIs with graceful static fallback.
  - Added unit tests in `tests/test_hardware.py` and `requirements.txt`.
- **Next step:** Visual verification of the native desktop window (`app.py`) and start **Phase 3** (runtime adapters and live `My Models` management).

### 2026-12-26 — Session 3 (Phase 3: Runtime Adapters + Live `My Models`)
- **Changes made:**
  - Created 4 isolated adapters in `bonsai/adapters/` (`base.py`, `ollama.py`, `lmstudio.py`, `llamacpp.py`, `colibri.py`, `__init__.py`) with idempotent start, stop, RAM unload, and safe removal operations.
  - Hardened `monitor.py` and `_terminate_matching_processes`: executable-name-only matching and `self_pid`/`parent_pid` protection (avoids command-line false positives).
  - Created deterministic engine `bonsai/advisor.py` (`task × quantization × RAM × engine`).
  - Added endpoints `/api/models`, `/api/models/impact`, `/api/services/{id}/start|stop`, `/api/models/unload`, `/api/models/uninstall` (requiring `confirm=true`), and `/api/advisor` in `bonsai/server.py`.
  - Wired `My Models`, service toggles, cascading-impact modal, and *"What do you want to do?"* widget in `theme/app.js`.
  - Added 4 unit tests in `tests/test_adapters.py` (total: 9/9 OK).
- **Next step:** Start **Phase 4** (`Explore` section with offline SQLite local cache, lightweight sync, compatibility badges, and direct install).

### 2026-12-26 — Session 4 (Non-Technical UX Restyling + Phase 4 Live `Explore`)
- **Changes made:**
  - **Restyling for non-technical users:** introduced warm, readable sans-serif font (`--font-sans`) replacing monospace across the entire UI; reserved `--font-mono` for tabular numerals only.
  - Restored exact **official title and subtitle** (`BonsAI` / `Small Models, Local Power: Your AI Manager`).
  - Enriched visual hierarchy with `bonsai-seal.svg` in the hero, `bonsai-mark.svg` in empty state, and dedicated icons on top bar, tabs, task cards, and model cards.
  - Simplified language (*"Memory"*, *"Free space"*, *"My PC"*, *"Recommended for you"*, *"Too large"*); moved *Brand Kit Check* into a collapsible bottom panel.
  - **Phase 4 (`bonsai/catalog.py`):** curated 11-entry open-source catalog covering all types (`slm`, `reasoning`, `router`, `utility`, `runtime`, `harness`), offline SQLite cache with automatic fallback when user dir is unwritable, clean connection closing (`contextlib.closing`), optional lightweight sync, real compatibility badges, and direct download via Ollama.
  - Added `/api/catalog`, `/api/catalog/sync`, `/api/catalog/install` endpoints and unit tests in `tests/test_catalog.py` (total: 12/12 OK).
- **Next step:** Visual check of the updated native app and start **Phase 5** (`PyInstaller` `.exe`/`.app` packaging and desktop installer).

### 2026-12-26 — Session 5 (Non-Technical UX System Rule + Home Polish)
- **Changes made:**
  - Formalized the **non-negotiable Mission & UX rule** in `AGENTS.md`, `docs/DESIGN.md`, and `docs/PRODUCT_SPEC.md`: non-technical target audience, exact title/subtitle (`BonsAI` / `Small Models, Local Power: Your AI Manager`), **no monospace in general UI** (only inside *"Technical details"*), clearly visible logos and icons, plain language on home.
  - Updated `theme/tokens.css`, `theme/app.css`, `index.html`, and `theme/app.js`: zero visible monospace on home, all 3 SVG marks shown (`bonsai-mark.svg`, `bonsai-seal.svg`, `bai-monogram.svg`), simplified *"What do you want to do today?"* (4 instant choices), **On / Off** switches, **Ready to use / In use / Lightweight** badges, **Use / Pause / Remove** buttons, and optional *"Technical details"* panel inside `My PC`.
- **Next step:** Awaiting user confirmation to start **Phase 5** (`PyInstaller` `.exe`/`.app` packaging and desktop installer).

### 2026-12-26 — Session 6 (Phase 5: Desktop Packaging & Installer)
- **Changes made:**
  - Created native app icons (multi-resolution `assets/brand/bonsai.ico` and `assets/brand/bonsai-icon-512.png`).
  - Created `bonsai.spec` (cross-platform `win32`/`darwin`, `console=False`, bundling `index.html`, `theme/`, `assets/`), `packaging/build.py`, `packaging/windows/bonsai_installer.iss` (Inno Setup), and `packaging/macos/build_dmg.sh` (macOS `.dmg`).
  - Successfully built native Windows bundle `dist/BonsAI/BonsAI.exe` (**7.8 MB** exe / **32.9 MB** total bundle).
- **Next step:** Double-click test of `dist/BonsAI/BonsAI.exe` and optional Windows installer build with Inno Setup (`iscc`).

### 2026-12-26 — Session 7 (10-Language Support + Arabic RTL + README Downloads)
- **Changes made:**
  - Added dependency-free lightweight i18n system in `theme/i18n.js` and 10 JSON dictionaries in `theme/i18n/`: Italian (`it`), English (`en`), Spanish (`es`), German (`de`), Portuguese (`pt`), Arabic (`ar` with **RTL** `dir="rtl"`), Chinese (`zh`), Japanese (`ja`), Korean (`ko`), and Hindi (`hi`).
  - Added compact language switcher in the top bar with native names, automatic system-language detection, and `localStorage` persistence. Title **`BonsAI`** and subtitle **`Small Models, Local Power: Your AI Manager`** remain unchanged in every language.
  - Updated `README.md` with download tables and minimum requirements for latest stable and beta releases on Windows (`x64`/`ARM64`), macOS (`Apple Silicon`/`Intel`), and Linux.
- **Next step:** Rebuild `dist/BonsAI/BonsAI.exe` (`packaging/build.py`) to include `theme/i18n/` files and connect the GitHub repository `https://github.com/AntonelloManenti/BonsAI.git`.

### 2026-12-26 — Session 8 (French, GitHub, Built-in Local Chat, CI/CD & `.exe` Rebuild)
- **Changes made:**
  - Added **French (`fr`)**: total **11 languages** (`it`, `en`, `es`, `fr`, `de`, `pt`, `ar` RTL, `zh`, `ja`, `ko`, `hi`), all verified with 89 keys.
  - Initialized local Git repository, connected to `https://github.com/AntonelloManenti/BonsAI.git`, and synced `main` and `dev` branches (active on `dev`).
  - Added **built-in local chat** (`POST /api/chat` in `bonsai/server.py` + simple chat modal in `index.html`, `theme/app.css`, `theme/app.js`).
  - Created GitHub Actions workflow **`.github/workflows/release.yml`** for automated cross-platform builds & releases on Windows (`.zip`), macOS (`.dmg`), and Linux (`.tar.gz`).
  - Rebuilt `dist/BonsAI/BonsAI.exe` with all 11 languages and built-in chat.
- **Next step:** User test of the app (`dist/BonsAI/BonsAI.exe`) and first release tag `v0.2.0` to publish multi-platform binaries on GitHub Releases.

### 2026-12-26 — Session 9 (Stable Release `v0.2.1` — `dev` + `main`)
- **Changes made:**
  - Introduced the mandatory `committa` operational rule in `AGENTS.md`.
  - Bumped version to **`0.2.1`** (`bonsai/__init__.py`, `bonsai.spec`, `packaging/windows/bonsai_installer.iss`, `packaging/macos/build_dmg.sh`).
  - Created `CHANGELOG.md` and updated `README.md`, `docs/ROADMAP.md`, and `PROJECT_MAP.md`.
  - Ran unit tests (`12/12 OK`), merged `dev → main`, tagged **`v0.2.1`**, and pushed `origin/main` + `origin/dev`.
- **Next step:** Download and test the published packages on GitHub Releases (`v0.2.1`) for Windows, macOS, and Linux.

### 2026-12-26 — Session 10 (`release-protocol` Skill + `version.json` + `v0.2.2` / `v0.2.3-beta.1`)
- **Changes made:**
  - Created dedicated skill `.agents/skills/release-protocol/SKILL.md` and canonical reference `docs/skills/release_protocol.md`.
  - Created `version.json` as the single source of truth for version and SemVer channel.
  - Streamlined `AGENTS.md` and updated `PROJECT_MAP.md` (`76` lines).
  - Released stable **`v0.2.2`** on `main` and opened beta **`v0.2.3-beta.1`** on `dev`.
- **Next step:** Download and test multi-platform packages from GitHub Releases (`v0.2.2` / `v0.2.3-beta.1`).

### 2026-12-26 — Session 11 (English Language Rule + English `README.md` + Setup → App Language Handoff)
- **Changes made:**
  - Formalized the binding rule for **English code/comments/commits/`README.md`**, **multilingual installer (`en` fallback)**, and **Setup → App handoff (`settings.json`)** in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md`, and `docs/skills/release_protocol.md`.
  - Fully translated `README.md` into English.
  - Added `bonsai/settings.py` (`GET/POST /api/settings`), updated `theme/i18n.js`, and made `packaging/windows/bonsai_installer.iss` multilingual.
  - Translated comments, docstrings, and technical text across 24 source files (`app.py`, `packaging/build.py`, `bonsai/*`, `theme/*`, `tests/*`) into English.
  - Verified **15/15 unit tests OK**.
- **Next step:** Ready to commit changes when publishing updates.

### 2026-12-26 — Session 12 (Synchronized Dual EN/IT README)
- **Changes made:**
  - Added mutual top switch links to `README.md` (`🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)`) and created `README_ITA.md` as a faithful Italian translation.
  - Updated `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md`, and `docs/skills/release_protocol.md` to require updating both READMEs on releases.
  - Updated `PROJECT_MAP.md` adding `README_ITA.md`.
- **Next step:** Ready for manual commit (no automatic commit/push).

### 2026-12-26 — Session 13 (App Preview Board Replacing Brand Board in READMEs)
- **Changes made:**
  - Generated the app **Preview Board** image (`docs/reference/preview-board.png`) showing Persistent Status Bar, `My Models`, and `Explore`.
  - Updated `README.md` and `README_ITA.md` with the **Preview Board** / **Preview Board / Anteprima App** section pointing to `docs/reference/preview-board.png`.
  - Updated rules in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md`, `docs/skills/release_protocol.md`, and `PROJECT_MAP.md`.
- **Next step:** Ready for manual commit (no automatic commit/push).

### 2026-12-26 — Session 14 (Stable vs Beta Separation + `v0.2.3` / `v0.2.4-beta.1`)
- **Changes made:**
  - Updated `.github/workflows/release.yml` so `-beta` tags always publish with `prerelease: true` and `make_latest: false` (and stable `vX.Y.Z` tags with `prerelease: false` and `make_latest: true`).
  - Clearly separated **Stable (`Latest`)** and **Beta (`Pre-release`)** blocks in the Download section of `README.md` and `README_ITA.md`, noting `BonsAI-windows-x64.zip` (contains `BonsAI.exe`).
  - Made the rule permanent and binding in `AGENTS.md`, `.agents/skills/release-protocol/SKILL.md`, and `docs/skills/release_protocol.md`.
  - Released stable **`v0.2.3`** on `main` and opened beta **`v0.2.4-beta.1`** on `dev`.
- **Next step:** Verify separate `Latest` (`v0.2.3`) and `Pre-release` (`v0.2.4-beta.1`) publications on GitHub Releases.

### 2026-12-26 — Session 15 (Windows `BonsAI-Setup.exe` Installer + In-App Auto-Updater)
- **Changes made:**
  - Created `installer/bonsai.iss` (Inno Setup 6): builds per-user `BonsAI-Setup.exe` (`PrivilegesRequired=lowest`), multilingual with BCP-47 saving to `settings.json`, `CloseApplications=yes` for in-place updates, Start Menu + optional Desktop shortcut, and optional relaunch (including `/launch=1` post-silent-update).
  - Updated `.github/workflows/release.yml` on `windows-latest` to compile and publish `BonsAI-Setup.exe` (keeping `prerelease`/`make_latest` separated) and updated direct Windows links in `README.md` and `README_ITA.md`.
  - Created `bonsai/updater.py` and extended `bonsai/settings.py` (preserving `skipped_version` and `language`), added local endpoints `/api/update/check`, `/api/update/status`, `/api/update/skip`, `/api/update/download-and-install` in `bonsai/server.py`, and updated `bonsai.spec` to bundle `version.json`.
  - Integrated auto-updater UI (`index.html`, `theme/app.css`, `theme/app.js`, `theme/i18n/it.json`, `theme/i18n/en.json`): non-blocking automatic check on startup + every 4 hours, manual *"Check for updates"* button in *My PC*, subtle Status Bar badge, and friendly modal with progress bar.
  - Added unit tests in `tests/test_updater.py`.
  - Formalized the **permanent binding rule** for `BonsAI-Setup.exe` + auto-updater + blocking pre-release checks in `AGENTS.md`, `docs/PRODUCT_SPEC.md`, `.agents/skills/release-protocol/SKILL.md`, and `docs/skills/release_protocol.md`.

### 2026-12-26 — Session 16 (11-Language Installer with `zh`/`hi` `.isl` + On-Demand Optional Languages)
- **Changes made:**
  - Added `installer/languages/ChineseSimplified.isl` (`zh`) and `installer/languages/Hindi.isl` (`hi`) and registered all **11 languages** in `installer/bonsai.iss`.
  - Updated `bonsai.spec` to bundle only English (`theme/i18n/en.json`) by default and `installer/bonsai.iss` to copy the extra language into `{localappdata}\BonsAI\i18n` **only** if selected during Setup (`Check: IsSelectedLang(...)`).
  - Created `bonsai/i18n_manager.py`, added `/api/i18n/languages`, `/api/i18n/{lang}.json`, and `/api/i18n/download` endpoints in `bonsai/server.py`, and updated `theme/i18n.js` to download missing languages on demand (marked with `↓` in the language menu).
  - Added unit tests in `tests/test_i18n_manager.py` (total: **25/25 OK**).
  - Optimized `.github/workflows/release.yml` by removing duplicate `branches: [main, dev]` trigger (now runs only on `v*` tags or `workflow_dispatch`).
  - Fixed **`BonsAI-Setup.exe` 404** in GitHub Releases: dedicated `BonsAI-windows-installer` artifact at root + blocking `test -f artifacts/BonsAI-Setup.exe` check in `publish-release`.
  - Rewrote `README.md` and `README_ITA.md` from scratch with a clean 7-section structure, direct `/releases/latest/download/...` links, and zero references to `Mestolo 2011`; updated `release-protocol` skill.
  - Redesigned `assets/brand/bonsai-icon-512.png` and `assets/brand/bonsai.ico` (multi-res 16–256px) with a stylized bonsai on a **fully transparent** background (no box or white halo on dark taskbars).
  - Updated `app.py` to launch the native window maximized (`maximized=True`, `fullscreen=False`), full-page while always respecting the OS taskbar.

### 2026-12-26 — Session 17 (5-Category `My Models` Reorganization + Ollama/LM Studio Fixes)
- **Changes made:**
  - **Fixed `LM Studio` false positive:** removed generic `"lms"` token (which collided with `Intel LMS.exe` on Windows) from `bonsai/services/monitor.py` and added real path validation in `bonsai/adapters/lmstudio.py`.
  - **Ollama always visible even when stopped:** added `_scan_disk_manifests()` in `bonsai/adapters/ollama.py` (supports `OLLAMA_MODELS` and `~/.ollama/models/manifests`) and SQLite caching in `bonsai/scanner.py`.
  - **Forced refresh on Ollama start:** `OllamaAdapter.start()` polls `http://127.0.0.1:11434/api/tags` every `0.5s` (up to `12s`), so the UI updates status and models immediately without reloading the app.
  - **5-category scanner (`bonsai/scanner.py` + `GET /api/inventory` + `POST /api/inventory/scan` + `POST /api/settings/scan-dirs`):** separates `Text & assistant models`, `Other specialized models & tools` (OCR, PII, ONNX, GGUF + custom folders), `Local engines`, `AI apps / Harnesses / Agents`, and `Cloud services / API keys` (presence only, never plaintext values).
  - Reorganized `My Models` UI (`index.html`, `theme/app.css`, `theme/app.js`) and added unit tests in `tests/test_scanner.py`.
  - Fixed cross-platform Windows path parsing in `bonsai/services/monitor.py` so `test_lmstudio_rejects_generic_lms_process` passes on Linux and macOS as well (`30/30 OK`).
- **Next step:** Verify green CI across all 3 platforms for `v0.2.9` and `v0.2.10-beta.1`.

### 2026-12-27 — Session 18 (Official Circular App Icon for Windows, macOS & Linux)
- **Changes made:**
  - Generated transparent circular app icons from the approved artwork in `assets/brand/`: `bonsai-icon-1024.png` (1024×1024 RGBA, antialiased alpha edge), `bonsai-icon-512.png` (512×512 RGBA), `bonsai-icon.ico` (16/24/32/48/64/128/256 px), and `bonsai-icon.icns`.
  - Wired icon references across `bonsai.spec` (Windows `.exe`, macOS `.app`, Linux), `installer/bonsai.iss` (`SetupIconFile`, `UninstallDisplayIcon`, Start Menu & Desktop shortcuts), `app.py` (`pywebview.start(..., icon=...)`), `index.html` (favicon + apple-touch-icon), `packaging/macos/build_dmg.sh` (auto-generation fallback via `sips`/`iconutil`), and `.github/workflows/release.yml` (Linux `BonsAI.desktop` + `bonsai-icon.png`).
  - Updated `PROJECT_MAP.md` and `docs/ROADMAP.md`.
- **Next step:** Commit changes on `dev` and rebuild desktop bundles/installers when ready.

### 2026-12-27 — Session 19 (Protected Brand Assets & Theme-Adaptive Site Logo)
- **Changes made:**
  - Copied untouched official transparent brand assets into `assets/brand/`: `bonsai-readme-hero.png` (2000×2000 RGBA) and `bonsai-site-logo.png` (2000×2000 RGBA).
  - Embedded `bonsai-readme-hero.png` centered below the badges in both `README.md` and `README_ITA.md` without modifying any other README sections.
  - Replaced header, hero, and Brand Kit Check logos in `index.html` with `bonsai-site-logo.png` rendered via CSS `mask-image` / `-webkit-mask-image` in `theme/app.css` so its foreground color adapts automatically to theme CSS tokens (`--color-raw-parchment` on dark header, `--color-deep-moss` on light surfaces) with a transparent background.
  - Added permanent brand asset protection and automatic palette-adaptation rules to `AGENTS.md` and `docs/DESIGN.md`; updated `PROJECT_MAP.md`.
- **Next step:** Review changes and commit locally on `dev` (no automatic commit/push performed).

### 2026-12-27 — Session 20 (Option 1 Swiss-Botanical Editorial Token & Icon System)
- **Changes made:**
  - Reorganized `theme/tokens.css` as the single source of truth with Option 1 semantic tokens (`--bg-app`, `--bg-surface`, `--bg-surface-muted`, `--text-primary`, `--text-secondary`, `--border-color`, `--btn-primary-bg`, `--btn-secondary-bg`, `--badge-ok-bg`, `--badge-warn-bg`, `--badge-danger-bg`, `--font-display`, `--font-ui`, `--font-mono`, `--border-hairline`, `--radius-card/button/pill/window`, `--shadow-none/soft`, `--focus-ring`) plus backward-compatible aliases.
  - Updated all 7 existing SVG icons in `assets/icons/` to `stroke="currentColor"` (`fill="none"`), added `leaf.svg`, `database.svg`, and `monitor.svg` (10 icons total), and created unified `assets/icons/sprite.svg` + `assets/icons/icons.js` registry.
  - Updated `docs/DESIGN.md` (token reference, quick restyle guide, brand protection rules), `PROJECT_MAP.md`, and `docs/ROADMAP.md`.
- **Open item:** User did not attach `design-board-v1.jpg` in this turn — awaiting file attachment to save at `docs/reference/design-board-v1.jpg`.
- **Next step:** Review changes and confirm local commit on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-27 — Session 21 (Side-by-Side Stable/Beta Builds, Terracotta Beta Icons & Settings Panel)
- **Changes made:**
  - Generated **Terracotta Clay (`#D64033`)** beta icon variants in `assets/brand/` (`bonsai-icon-beta-1024.png`, `bonsai-icon-beta-512.png`, `bonsai-icon-beta.ico`, `bonsai-icon-beta.icns`) preserving exact shape, parchment center, and transparent outer alpha without touching any of the 3 protected official brand images.
  - Added `bonsai/identity.py` reading `version.json` to isolate Stable (`BonsAI`) vs Beta (`BonsAI Beta`) app names, window titles, bundle IDs, icon stems, and user data directories across `settings.py`, `catalog.py`, `i18n_manager.py`, and `scanner.py`.
  - Updated `app.py`, `bonsai.spec`, `installer/bonsai.iss` (`AppId`, `BonsAI-Beta-Setup.exe`, `BonsAI Beta` shortcuts, `{localappdata}\BonsAI-Beta`), `packaging/macos/build_dmg.sh` (`BonsAI Beta.app` / `.dmg`), and `.github/workflows/release.yml` (Windows/macOS/Linux beta assets & `.desktop` entry).
  - Exposed `GET /api/app-info` and `auto_check_updates` persistence in `bonsai/server.py`; added dynamic favicon, header **`BETA • vX.Y.Z-beta.N`** badge pill, `settings.svg` icon, and **`Impostazioni`** modal (version/channel, auto-update toggle, manual check, update/skip actions, GitHub repo/releases links).
  - Updated `PROJECT_MAP.md` and `docs/ROADMAP.md`.
- **Next step:** Review changes and confirm local commit on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-27 — Session 22 (Canonical 7-Section README Rules & EN/IT Sync)
- **Changes made:**
  - Unified the canonical 7-section README composition rules in `AGENTS.md` and `docs/skills/release_protocol.md` (no changes to `git-release-workflow` triggers).
  - Aligned `README.md` (English) and `README_ITA.md` (Italian) strictly to the 7 sections, including protected hero/preview images, split Stable/Beta download blocks (side-by-side install notes), zero `Mestolo` mentions, and updated `Current Status`.
- **Next step:** Review changes and confirm local commit on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-27 — Session 23 (Channel-Aware Auto-Updater & One-Click OS Updates)
- **Changes made:**
  - Fixed root cause in `bonsai/updater.py`: `_select_asset()` now accepts `channel` and matches beta assets (`BonsAI-Beta-Setup.exe`, `BonsAI-Beta-*.dmg`, `BonsAI-Beta-*.tar.gz`) with clean fallbacks instead of only looking for stable names.
  - Upgraded `start_download_and_install()` to stream-download with real progress on **all 3 OS**: Windows launches detached Inno Setup (`/SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS`) and exits cleanly; macOS saves to `~/Downloads` and opens the `.dmg` (`open`); Linux saves to `~/Downloads` and opens the folder (`xdg-open`).
  - Updated `theme/app.js` to show real progress (`Scaricamento aggiornamento… X%`) and OS-specific completion messages, hiding the yellow manual download fallback unless an actual network/permission error occurs.
- **Next step:** Commit and release `v0.2.11-beta.2` (and/or `v0.2.11`) after user confirmation.

### 2026-12-28 — Session 24 (Modular 4-Section Shell, New Sidebar & Dynamic Home Hub)
- **Changes made:**
  - Reorganized the frontend into 4 independent modules under `ui/sections/`: `home` (`home.js`), `my_pc` (`my_pc.js`), `my_models` (`my_models.js`), and `catalog` (`catalog.js`), routed by `ui/shell.js` and styled exclusively via `theme/tokens.css` (`ui/shell.css`, zero hardcoded hex colors).
  - Built the fixed `--color-deep-moss` left sidebar with the official theme-adaptive circular logo (`bonsai-site-logo.png`), `BonsAI` wordmark, `Small Models, Local Power` subtitle, strict dynamic Stable vs Beta distinction (`BETA • vX.Y.Z-beta.N` badge and beta title/icons only on `channel == "beta"`, zero beta references on `stable`), 4 nav items (`Home`, `Il mio PC`, `I miei modelli`, `Catalogo`), and footer `Impostazioni` button.
  - Built the new `Home` screen (`Ciao! Cosa facciamo oggi?`, free-text prompt bar with `Inizia` CTA and in-development modal, 4-column scrollable grid of 14 activities with full-width terracotta CTAs without arrows, and persistent dynamic sorting via `home_activity_stats` in `settings.json` + `/api/home/activity-stats` / `/api/home/activity-click`).
  - Hardened `bonsai/scanner.py` against `OSError` when reading restricted VS Code settings paths on Windows.
  - Added unit tests in `tests/test_home_ui.py`; updated `bonsai.spec` to bundle `ui/` and updated `bonsai/server.py` to mount `/ui`.
- **Next step:** Release `v0.2.12-beta.2` (`dev`) and `v0.2.12` (`main`).

### 2026-12-28 — Session 25 (Hybrid Engine Model, 74-Entry Registry & Operational `Il mio PC` Module on `dev`)
- **Changes made:**
  - Documented the official hybrid engine strategy (**built-in BonsAI `llama.cpp` engine** + optional external engine/harness detection) in `docs/PRODUCT_SPEC.md` and exported `RuntimeAdapter` alias in `bonsai/adapters/base.py`.
  - Created declarative data-driven registry `bonsai/detection/registry.py` covering **74 entries** (37 external inference engines + 37 agent harnesses) with zero scattered `if/else` detection logic.
  - Created strict cross-platform detector & offline model scanner `bonsai/detection/detector.py` (exact binary/app/package/extension checks, exact process/HTTP health checks, offline disk model discovery for stopped runtimes, standalone orphan model scanner for `.gguf`, `.onnx`, `.pdmodel`, `.safetensors`, `.bin`, `.pt`, `.pth`, `.mlmodel`, `.exl2`, built-in engine status, SQLite cache).
  - Exposed `/api/my-pc`, `/api/my-pc/scan`, `/api/my-pc/runtime/{id}/start`, and `/api/my-pc/runtime/{id}/stop` in `bonsai/server.py` and bundled `bonsai.detection` in `bonsai.spec`.
  - Unlocked and built the beginner-friendly `Il mio PC` module (`ui/sections/my_pc/my_pc.js`, styled via `theme/tokens.css` only in `ui/shell.css`) while keeping `I miei modelli`, `Catalogo`, and `Home` actions locked.
  - Added `tests/test_detection.py` and updated `tests/test_home_ui.py`, `PROJECT_MAP.md`, and `docs/ROADMAP.md`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 26 (`Il mio PC` Deterministic Can/Cannot Verdict & `/api/system/report` on `dev`)
- **Changes made:**
  - Upgraded `build_pc_summary()` in `bonsai/detection/detector.py` to deterministically compute plain-language verdict tier (`light`/`medium`/`advanced`), `can_do` strengths, and honest `cannot_do` limits (RAM tier, missing/low VRAM, low live free RAM, low free disk).
  - Exposed `GET /api/system/report` (with `?refresh=1`) in `bonsai/server.py`.
  - Updated `ui/sections/my_pc/my_pc.js` and `ui/shell.css` (tokens only, zero hardcoded hex) with the side-by-side **`Cosa può fare questo PC`** / **`Cosa non può fare (o farà con fatica)`** cards and **`Aggiorna analisi`** CTA.
  - Added `test_build_pc_summary_tiers_and_warnings` in `tests/test_detection.py` and updated `tests/test_home_ui.py`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 27 (Focus Fix, Alert-Only Sidebar Dots, Live AI Monitor & `Il mio PC` Polish on `dev`)
- **Changes made:**
  - Fixed double red focus outline on inputs by moving focus styling exclusively to `:focus-within` with Deep Moss (`--focus-ring-soft`) in `theme/tokens.css` and `ui/shell.css`.
  - Replaced static active nav dot with alert-only sidebar dots (`nav-item__dots`): no dot when healthy, amber (`--color-warm-ochre`) for warnings, red (`--color-terracotta-clay`) for critical issues, shown side-by-side with tooltips when both coexist.
  - Added `GET /api/system/monitor` (`get_live_monitor_snapshot()` in `bonsai/services/monitor.py`) and the persistent sidebar **Monitoraggio AI live** box (`index.html`, `ui/shell.js`, `ui/shell.css`) polling every 2.5s, hidden when idle, with live metrics, alerts, and working **`Spegni modello (Scarica RAM)`** button.
  - Extended cross-platform OS, architecture, build, RAM type, and GPU/VRAM detection in `bonsai/hardware/` (`models.py`, `common.py`, `win32.py`, `darwin.py`, `__init__.py`) and `bonsai/detection/detector.py`.
  - Upgraded `ui/sections/my_pc/my_pc.js`: extended specs strip under the 4 hardware cards, dedicated `Esempi adatti (indicativi):` pill box below `Punti di forza`, and refined bottom `Ambiente AI locale` card synced live via `bonsai:monitor-update`.
  - Updated `tests/test_detection.py` and `tests/test_home_ui.py`.
- **Next step:** Verify test suite and await user confirmation for local commit on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 28 (Beta & Stable In-App Uninstall + Release `v0.2.12-beta.7` on `dev`)
- **Changes made:**
  - Removed the `channel == "stable"` restriction from `POST /api/system/uninstall` (`bonsai/server.py`) and the Settings UI (`index.html`, `ui/shell.js`), with dynamic **`Disinstalla BonsAI Beta`** / **`Disinstalla BonsAI`** labels and confirmation modal preserving external/Ollama models and any side-by-side edition.
  - Bumped version to **`0.2.12-beta.7`** (`channel: "beta"`) in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`; updated `CHANGELOG.md` and `docs/ROADMAP.md`.
- **Next step:** Run tests, commit, push `dev`, and push annotated tag **`v0.2.12-beta.7`**.

### 2026-12-28 — Session 27 (Focused `Il mio PC` Cleanup, Traffic-Light Status & Noisy Scanner Filters on `dev`)
- **Changes made:**
  - Tightened `bonsai/detection/detector.py` scanner exclusions (`CCleaner Browser`, `OnDeviceHeadSuggestModel`, `GameDVR`, `Microsoft`, generic non-AI `.bin` files) and enriched `build_pc_summary()` with traffic-light `ram_status`, `disk_status`, `cpu_summary`, `gpu_summary`, and `models_summary`.
  - Refined `ui/sections/my_pc/my_pc.js` and `ui/shell.css` (tokens only): removed individual model cards, orphan model list, custom folder input, and the 72-entry unsupported list from `Il mio PC`; kept the clean verdict, real-time RAM/disk bars with advice, side-by-side strengths/limits, compact local AI environment, **`Gestisci modelli`** link directly to `my_models` (still locked), and collapsed **`Dettagli tecnici`**.
  - Updated `tests/test_home_ui.py` and `tests/test_detection.py`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 28 (Honest GPU/RAM/CPU Verdict & Visible Hardware-for-AI Card on `dev`)
- **Changes made:**
  - Updated `build_pc_summary()` in `bonsai/detection/detector.py` to detect integrated vs dedicated GPUs (`_is_dedicated_gpu`), cross-check RAM/VRAM/free RAM/AVX2-NEON, generate exact honest verdict tiers (`1B–2B` on 8 GB CPU-only, `fino a ~4B` on 16 GB integrated/CPU-only, `leggeri e medi` on 16 GB with dedicated GPU, `medi e avanzati` on 32+ GB or 12+ GB VRAM), and emit prominent `low_ram_warning` when free RAM < 3.5 GB.
  - Updated `ui/sections/my_pc/my_pc.js` and `ui/shell.css` (tokens only) to show the **low free RAM alert banner**, visible **Hardware per l'AI** card (`GPU` dedicated yes/no + integrated note, `CPU` exact model/core/thread/arch + `AVX2/NEON` badge, RAM bar, Disk bar), honest strengths/limits, compact local AI environment + `Gestisci modelli` CTA, and collapsed `Dettagli tecnici`.
  - Expanded `test_build_pc_summary_tiers_and_warnings` in `tests/test_detection.py` for all 4 hardware profiles.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 29 (Remove Duplicated `Dettagli tecnici` Panel from `Il mio PC` on `dev`)
- **Changes made:**
  - Removed the entire `Dettagli tecnici` accordion and all disk/executable paths from `ui/sections/my_pc/my_pc.js`.
  - Integrated the only missing non-path details directly into **`Hardware per l'AI`** (`bonsai/detection/detector.py` + `my_pc.js` + `shell.css`): integrated GPU VRAM (`VRAM condivisa`), full CPU instructions list (`AVX2, ... presenti — velocizzano i modelli su CPU`), and a subtle `Sistema operativo` footer line.
  - Updated `tests/test_home_ui.py` to verify zero `Dettagli tecnici` / `detected_paths` inside `my_pc.js`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 30 (Indicative Model Examples & 3-Row Essential Bottom Card in `Il mio PC` on `dev`)
- **Changes made:**
  - Enriched `build_pc_summary()` in `bonsai/detection/detector.py` with tier-specific indicative model examples in `can_do` and explicit *slow* vs *do NOT use* examples in `cannot_do`.
  - Added `_build_simple_environment()` (refreshed live on every `/api/system/report` call) returning the 3 essential rows: installed engines/agents names, installed models count + preview, and live RAM/active-engine status.
  - Replaced the bottom cards in `ui/sections/my_pc/my_pc.js` with a single clean 3-row summary card (`Motori già installati trovati`, `Modelli già installati trovati` + `Gestisci modelli`, `Attivo ora in RAM`).
  - Updated `ui/shell.css`, `tests/test_home_ui.py`, and `tests/test_detection.py`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 31 (Unlock Operational `I miei modelli` Module with App-Owned Safety Lock on `dev`)
- **Changes made:**
  - Created `bonsai/detection/models_manager.py` and exposed `GET /api/my-models`, `POST /api/my-models/open-folder`, and `POST /api/my-models/uninstall` in `bonsai/server.py` (bundled in `bonsai.spec`).
  - Enforced the binding safety rule: standalone files inside another app's folder (`PaddleOCR`, `AppData`, `.local/share`, Hugging Face cache, etc.) cannot be uninstalled individually and return an explicit warning.
  - Unlocked and built `ui/sections/my_models/my_models.js` + `.mymodels-*` styles in `ui/shell.css` (tokens only): strictly NO `Usa` button or chat; shows runtime-managed models (always visible even when engine is stopped), `Altri modelli sul PC` with ochre/terracotta lock alert + `Apri cartella`, quick engine control (`Avvia`/`Ferma` with cascade alert), and compact custom folders row. `Catalogo` and `Home` actions remain locked.
  - Added `tests/test_my_models.py` and updated `tests/test_home_ui.py`, `PROJECT_MAP.md`, and `docs/ROADMAP.md`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 32 (Unlock Operational `Catalogo` Module with Honest Compatibility on `dev`)
- **Changes made:**
  - Created `bonsai/detection/catalog_manager.py` (offline-first SQLite `catalog_v2` cache, curated 17-entry open-source catalog, honest compatibility scoring reusing `Il mio PC`'s hardware/GPU profile, installed cross-check, disk-space validation, background download progress, default `Motore BonsAI integrato` destination + optional `Ollama`).
  - Exposed `GET /api/catalog-v2`, `POST /api/catalog-v2/sync`, `POST /api/catalog-v2/install`, and `GET /api/catalog-v2/install-status` in `bonsai/server.py` and bundled `bonsai.detection.catalog_manager` in `bonsai.spec`.
  - Unlocked and built `ui/sections/catalog/catalog.js` + `.catalog-*` styles in `ui/shell.css` (tokens only, zero chat/prompt/`Usa` button); bumped `?v=3` in `index.html` to prevent stale browser caching. `Home` actions remain locked.
  - Added `tests/test_catalog_v2.py` and updated `tests/test_home_ui.py`, `PROJECT_MAP.md`, and `docs/ROADMAP.md`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 33 (Unlock Operational `Home` Hub — All 4 Modules Live on `dev`)
- **Changes made:**
  - Created `bonsai/detection/home_router.py` (deterministic best-model selection per task, transparent Ollama auto-start + polling, low-RAM hint, zero-stacktrace friendly errors, and `needs_catalog` fallback).
  - Exposed `GET /api/home/status` and `POST /api/home/run` in `bonsai/server.py` and bundled `bonsai.detection.home_router` in `bonsai.spec`.
  - Unlocked all 14 activity cards and the free-text prompt bar in `ui/sections/home/home.js` with a clean zero-noise operational workspace (task-specific language/text area, model label, **`Ferma / Scarica dalla RAM`**, calm low-RAM notice, **`Apri Catalogo`** empty state, **`Riprova`** on error). Styled via `theme/tokens.css` only in `ui/shell.css`; bumped `?v=4` in `index.html`.
  - Added `tests/test_home_router.py` and updated `tests/test_home_ui.py`, `PROJECT_MAP.md`, and `docs/ROADMAP.md`.
- **Next step:** Await user confirmation to commit locally on `dev` (`Sì` / `No` / `Altro`).

### 2026-12-28 — Session 34 (README Preview Board Update & Protected Preview Assets on `dev`)
- **Changes made:**
  - Saved untouched user-supplied screenshots in `docs/reference/`: `preview-home.jpeg` (Home) and `preview-my-pc.jpeg` (Il mio PC), verified byte-for-byte via SHA256.
  - Updated only the `## Preview Board` section in `README.md` and `README_ITA.md` to display both images side-by-side (`width="49%"`), leaving all other 6 sections, badges, hero logo, and download links unchanged.
  - Added the permanent protection rule for `docs/reference/preview-home.jpeg` and `docs/reference/preview-my-pc.jpeg` in `AGENTS.md` and `docs/DESIGN.md`; updated `PROJECT_MAP.md` (119 lines).
- **Next step:** Commit and push changes to `origin/dev`.

### 2026-12-28 — Session 35 (README Hero Banner Replacement with `Readme_03.jpeg` on `dev`)
- **Changes made:**
  - Saved untouched user-supplied `Readme_03.jpeg` as `assets/brand/bonsai-readme-hero.jpeg` (verified byte-for-byte via SHA256) and removed the superseded `assets/brand/bonsai-readme-hero.png`.
  - Updated `README.md` and `README_ITA.md` to display `assets/brand/bonsai-readme-hero.jpeg` centered at `width="100%"` below the badges and removed the duplicate intro paragraph before `## Preview Board`, leaving `## Preview Board`, preview images, and all other sections untouched.
  - Confirmed permanent protection of `assets/brand/bonsai-readme-hero.jpeg` in `AGENTS.md` and `docs/DESIGN.md`; updated `PROJECT_MAP.md` (119 lines).
- **Next step:** Commit and push changes to `origin/dev`.

### 2026-12-28 — Session 36 (Specialist-First Auto-Extensible Router on `dev` / Beta)
- **Changes made:**
  - Created `bonsai/detection/specialty_router.py` with two declarative registries: `SPECIALTY_REGISTRY` (11 specialties with model classification, catalog recommendations, allowed fallbacks, and hard cross-domain exclusions for `coder`/`ocr`/`asr`/`pii`/`vision`) and `USE_CASE_REGISTRY` (all 14 real Home activities from `ui/sections/home/home.js`).
  - Updated `bonsai/detection/home_router.py` to delegate to `specialty_router`, inject real deterministic `psutil` context for `optimize_pc` (forbidding direct disk actions), and pass `options.repeat_penalty = 1.15` to Ollama `/api/chat`.
  - Updated `bonsai/detection/catalog_manager.py`, `bonsai/server.py`, and `bonsai.spec` to support `specialty` filtering and future auto-resolved use cases.
  - Updated `ui/shell.js`, `ui/sections/home/home.js`, `ui/sections/catalog/catalog.js`, and `ui/shell.css` (tokens only) for transparent specialist labeling, missing-specialist Catalog deep-link filtering, and tooltips.
  - Added the permanent `USE_CASE_REGISTRY` registration rule to `AGENTS.md` and `docs/PRODUCT_SPEC.md`.
  - Added `tests/test_specialty_router.py` covering all 14 real Home activities, hard exclusions, real `psutil` context injection, OCR/vision/ASR isolation, future auto-resolution, low RAM (`< 1.5 GB`), and `repeat_penalty`.
- **Next step:** Review summary and confirm commit on `dev` (Beta only, no merge to `main`).

### 2026-12-28 — Session 37 (Catalog Aligned with `specialty_registry` on `dev` / Beta)
- **Changes made:**
  - Updated `bonsai/detection/catalog_manager.py` so every catalog entry carries `specialty` (aligned 1:1 with `SPECIALTY_REGISTRY` / `general`) and a 1-line `role_summary`, auto-refreshes stale SQLite `catalog_v2` rows, adds `moondream2` (`vision`) and `faster-whisper-small` (`asr`), evaluates compatibility deterministically using live free RAM alongside total RAM/disk/dedicated GPU, exposes dynamic `specialty_options`, and marks uncovered Home activities via `missing_for_titles` / `is_recommended_missing`.
  - Updated `bonsai/detection/specialty_router.py` to link `vision` → `moondream2`, `asr` → `faster-whisper-small`, and include `compat: "recommended"` in missing-specialist `catalog_filter`.
  - Updated `ui/sections/catalog/catalog.js`, `ui/shell.css` (tokens only, zero hardcoded hex), and bumped cache-busting query strings to `?v=7` in `index.html`: dynamic specialty filter pills from `SPECIALTY_REGISTRY`, **`Consigliati per il tuo PC`** highlight section with **`Ti manca per: [nome attività]`** badge on manual open, automatic `specialty` + `recommended` filtering when deep-linked from Home (with graceful fallback to `all`), and no chat/`Usa` buttons.
  - Expanded `tests/test_catalog_v2.py` to verify `specialty`/`role_summary` completeness, full `USE_CASE_REGISTRY` filterability, and live free-RAM sorting for missing-task specialists.
- **Next step:** Review modified files and test results; await confirmation to commit on `dev` (Beta only).

### 2026-12-28 — Session 38 (Clear Traffic-Light Sidebar Live Monitor on `dev` / Beta)
- **Changes made:**
  - Added deterministic `compute_live_monitor_health()` in `bonsai/services/monitor.py` with centralized thresholds (`RAM` free `< 3.5 GB` warn / `< 1.5 GB` danger, `CPU` `> 75%` warn / `> 90%` danger, dedicated `VRAM` `>= 75%` warn / `>= 92%` danger), overall traffic-light header verdict (`PC OK` / `Attenzione: RAM bassa` / `CPU sotto sforzo` / `VRAM quasi piena` / `Risorse al limite`), dedicated vs integrated GPU formatting, `ai_ram_text`, and concise `attivo` engine label while preserving all existing API fields.
  - Added semantic `--status-ok`, `--status-warn`, and `--status-danger` token aliases in `theme/tokens.css` (zero hardcoded hex colors in `ui/shell.css`).
  - Redesigned the sidebar monitor box in `index.html`, `ui/shell.css`, and `ui/shell.js` (bumped cache-busting query strings to `?v=8`): traffic-light header verdict, real PC RAM (`RAM: X.X / Y.Y GB (Z.Z GB liberi)`) with dynamic bar color, separate `AI in RAM` secondary row, CPU and GPU/VRAM health lines, and concise `Motore:` line.
  - Added `test_live_monitor_health_verdicts_and_gpu_modes` and live monitor markup assertions in `tests/test_home_ui.py`.
- **Next step:** Review modified files and test results; await confirmation to commit on `dev` (Beta only).

### 2026-12-28 — Session 39 (Localized EN/IT README Hero & Preview Board Images on `dev` & `main`)
- **Changes made:**
  - Saved 6 untouched localized official images byte-for-byte: `assets/brand/bonsai-readme-hero-en.jpeg`, `assets/brand/bonsai-readme-hero-it.jpeg`, `docs/reference/preview-home-en.jpeg`, `docs/reference/preview-my-pc-en.jpeg`, `docs/reference/preview-home-it.jpeg`, and `docs/reference/preview-my-pc-it.jpeg`.
  - Updated `README.md` (EN) and `README_ITA.md` (IT) hero banners (`width="100%"`, centered) and side-by-side `## Preview Board` images (`width="49%"`) without altering any other sections.
  - Marked all 6 localized `*-en.jpeg` and `*-it.jpeg` images as protected official assets in `AGENTS.md` and `docs/DESIGN.md`, and updated `PROJECT_MAP.md`.
- **Next step:** Verify rendered READMEs on GitHub (`dev` and `main`).

### 2026-12-28 — Session 40 (Beta Pre-release `v0.2.12-beta.8` on `dev`)
- **Changes made:**
  - Bumped beta version to **`0.2.12-beta.8`** (`channel: "beta"`) in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`.
  - Updated `CHANGELOG.md`, `README.md`, and `README_ITA.md` (badges, beta download link, current status — all 6 protected localized images untouched) and `docs/ROADMAP.md`.
- **Next step:** Commit, push `dev`, and push annotated tag **`v0.2.12-beta.8`** to trigger GitHub Actions pre-release build (`prerelease: true`, `make_latest: false`).

### 2026-12-28 — Session 41 (Symmetric README Download Tables & Auto-Sync Release Rule on `dev` & `main`)
- **Changes made:**
  - Rewrote the `## Downloads` section in `README.md` (EN) and `README_ITA.md` (IT) with two symmetric platform tables showing exact latest published versions: **Stable (`Latest` — `v0.2.15`)** and **Beta (`Pre-release` — `v0.2.12-beta.8`)**.
  - Added the permanent mandatory README auto-sync rule to `AGENTS.md`, `docs/skills/release_protocol.md`, and `.agents/skills/git-release-workflow/SKILL.md` (all protected brand/preview images untouched).
- **Next step:** Commit and push docs-only updates to both `origin/dev` and `origin/main`, then return to `dev`.

### 2026-12-28 — Session 42 (Home File Attachments, Direct Model Resolution & Local OCR Runner on `dev`)
- **Changes made:**
  - Added explicit `accepted_inputs` and `file_types` to all 14 Home activities in `ui/sections/home/home.js`, plus Drag & Drop upload zones (`Allega file`, `Allega immagine o PDF`, `Allega audio`) and removable attachment chips with image thumbnails.
  - Replaced the `Apri Catalogo (...)` dead-end in `ui/sections/home/home.js` with an actionable linear resolver banner (`Usa` / `Avvia e usa` for installed models, `Scarica e avvia` with in-app progress bar for missing models).
  - Created `bonsai/detection/local_runner.py` for zero-heavy-dep document extraction (`.txt`, `.md`, `.csv`, `.docx`, `.pdf`), direct local OCR (`rapidocr_onnxruntime`, `paddleocr`, `tesseract`, Windows WinRT OCR fallback) and optional `faster-whisper` ASR.
  - Updated `bonsai/detection/specialty_router.py`, `bonsai/detection/home_router.py`, `bonsai/server.py`, and `ui/shell.css` (`tokens.css` only, zero hardcoded hex).
  - Updated `tests/test_home_router.py`, `tests/test_home_ui.py`, and `PROJECT_MAP.md` (≤ 120 lines).
- **Next step:** User review and optional commit/push on `dev` (Beta channel).

### 2026-12-28 — Session 43 (Beta Pre-release `v0.2.12-beta.9` on `dev`)
- **Changes made:**
  - Bumped beta version to **`0.2.12-beta.9`** (`channel: "beta"`) in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`.
  - Updated `CHANGELOG.md`, `README.md`, and `README_ITA.md` (symmetric download tables synced to Stable `v0.2.16` and Beta `v0.2.12-beta.9`; protected brand/preview images untouched).
- **Next step:** Push `dev` and annotated tag **`v0.2.12-beta.9`** to trigger GitHub Actions pre-release build (`prerelease: true`, `make_latest: false`).

### 2026-12-28 — Session 44 (Canonical README Rules Update on `dev` & `main`)
- **Changes made:**
  - Updated canonical README rules in `AGENTS.md` and `docs/skills/release_protocol.md`: vertical stacked `Preview Board` (`width="100%"`, never side-by-side), zero descriptive text under `Stable Release`, and fixed immutable `Beta Release` copy without `(make_latest: false)` or `Terracotta Clay` (CI `make_latest: false` remains unchanged).
  - Applied updates to `README.md` and `README_ITA.md` on both `dev` (Beta) and `main` (Stable), keeping all protected brand/preview images untouched and updating `main`'s Beta link to `v0.2.12-beta.9`.
- **Next step:** Continue development on `dev`.

### 2026-12-28 — Session 45 (Urgent Beta-Only Updater Hardening & Windows Relaunch `v0.2.12-beta.10` on `dev`)
- **Changes made:**
  - Hardened `bonsai/updater.py` for strict Beta channel isolation: enforced `/releases` endpoint only (rejects `/releases/latest`), required both `prerelease == True` and `"-beta"` in `tag_name`, blocked any fallback to `BonsAI-Setup.exe` or `html_url`, and blocked non-Beta asset downloads pre-flight.
  - Fixed Windows detached auto-updater (`bonsai/updater.py`, `app.py`, `installer/bonsai.iss`): validated downloaded `.exe` (exists, size `> 0`, ends with `.exe`, contains `Beta`), wrote `%TEMP%\bonsai_beta_update_<pid>.cmd` with exact PID wait (max 18s), synchronous `start /wait "" ... /LOG="%LOCALAPPDATA%\BonsAI-Beta\inno_update.log"`, `%ERRORLEVEL%` logging to `%LOCALAPPDATA%\BonsAI-Beta\update.log`, explicit relaunch of `"<install_dir>\BonsAI Beta.exe"` if not already running, and self-deletion; spawned with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` and `DEVNULL` streams; wired clean `pywebview` + `127.0.0.1` server shutdown hook after valid PID return.
  - Added mocked unit tests in `tests/test_updater.py` (14/14 passing in `.venv`).
  - Bumped beta version to `0.2.12-beta.10` in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`; updated `CHANGELOG.md`, `README.md`, `README_ITA.md`, and `docs/ROADMAP.md` (protected images and `main` untouched).
- **Next step:** Commit on `dev`, push `origin dev`, and push annotated tag `v0.2.12-beta.10` (`prerelease: true`, `make_latest: false`).

### 2026-12-28 — Session 46 (Beta Windows Update Helper Syntax & CRLF Fix `v0.2.12-beta.11` on `dev`)
- **Changes made:**
  - Fixed `bonsai/updater.py` on `dev`: removed unescaped parentheses inside `if %TRIES% GEQ %MAX_TRIES% (...)` (`Max wait reached after %MAX_TRIES%s for PID %OLDPID% - proceeding with installer`) and switched `.cmd` writing to `write_bytes(...)` for exact `\r\n` line endings (zero `\r\r\n`).
  - Added CRLF, unescaped-parentheses, and `cmd.exe /c` dry-run syntax assertions to `tests/test_updater.py`.
  - Bumped beta version to `0.2.12-beta.11` in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`; updated `CHANGELOG.md`, `README.md`, `README_ITA.md`, and `docs/ROADMAP.md`.
- **Next step:** Commit on `dev`, push `origin dev`, and push annotated tag `v0.2.12-beta.11` (`prerelease: true`, `make_latest: false`).

### 2026-12-28 — Session 47 (Fix Windows CI Unit Test & Re-release Beta `v0.2.12-beta.12` on `dev`)
- **Changes made:**
  - Fixed `test_windows_update_cmd_syntax_with_cmd_exe` in `tests/test_updater.py` to skip live `tasklist`/`ping` calls while still executing the real `if (...)` control flow via `cmd.exe /c` (`stdin=subprocess.DEVNULL`, `timeout=5`); all **15/15** tests pass in `0.271s`.
  - Bumped beta version to `0.2.12-beta.12` in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`; updated `CHANGELOG.md`, `README.md`, `README_ITA.md` (Stable `v0.2.18`, Beta `v0.2.12-beta.12`), and `docs/ROADMAP.md`.
- **Next step:** Commit, push `origin dev`, and push annotated tag `v0.2.12-beta.12` (`prerelease: true`, `make_latest: false`).

### 2026-12-28 — Session 48 (Fix Python 3.12 `Path.read_text(newline=...)` in `test_updater.py` & Release Beta `v0.2.12-beta.13` on `dev`)
- **Changes made:**
  - Fixed `test_windows_update_cmd_syntax_with_cmd_exe` in `tests/test_updater.py` (line 352): replaced `cmd_path.read_text(encoding="utf-8", newline="")` (Python 3.13-only kwarg that failed on CI Python 3.12.10) with `cmd_path.read_bytes().decode("utf-8").splitlines()`.
  - Bumped beta version to `0.2.12-beta.13` in `version.json`, `bonsai/__init__.py`, and `installer/bonsai.iss`; updated `CHANGELOG.md`, `README.md`, `README_ITA.md` (Stable `v0.2.18`, Beta `v0.2.12-beta.13`), and `docs/ROADMAP.md`.
- **Next step:** Commit, push `origin dev`, and push annotated tag `v0.2.12-beta.13` (`prerelease: true`, `make_latest: false`).
