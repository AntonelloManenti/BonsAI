# BonsAI — Project Map

Essential map of files, folders, and responsibilities (keep ≤ 120 lines).

```text
BonsAI/
├── app.py                    # Native desktop entrypoint (pywebview + uvicorn on 127.0.0.1)
├── bonsai.spec               # Cross-platform PyInstaller spec (Windows .exe / macOS .app)
├── version.json              # Single source of truth for version and channel (SemVer)
├── requirements.txt          # Lightweight dependencies (fastapi, uvicorn, psutil, httpx, pywebview)
├── installer/
│   ├── bonsai.iss            # Inno Setup 6 script -> BonsAI-Setup.exe (per-user, 11 languages)
│   └── languages/            # Extra .isl translations (ChineseSimplified.isl, Hindi.isl)
├── packaging/
│   ├── build.py              # Cross-platform build script using PyInstaller
│   ├── windows/
│   │   └── bonsai_installer.iss  # Legacy installer script (replaced by installer/bonsai.iss)
│   └── macos/
│       └── build_dmg.sh      # macOS .dmg packaging script
├── .github/workflows/
│   └── release.yml           # GitHub Actions CI/CD (Windows, macOS .dmg, Linux)
├── .agents/skills/
│   └── git-release-workflow/
│       └── SKILL.md          # Single skill for Git workflow, commits, pushes, and releases
├── AGENTS.md                 # Binding operational rules for development sessions
├── CHANGELOG.md              # Change and version log (SemVer)
├── PROJECT_MAP.md            # This compact repository map
├── README.md                 # Concise project overview (English, GitHub default)
├── README_ITA.md             # Synchronized faithful Italian translation
├── index.html                # Modular UI shell (fixed sidebar + 4 independent sections)
├── ui/
│   ├── shell.css             # Sidebar, live monitor, Home, My PC, modal styles (tokens.css only)
│   ├── shell.js              # Central router, alert dots, live AI monitor poller, Settings, updater
│   └── sections/
│       ├── home/home.js      # Home hub: prompt bar, 14 activities, workspace, dynamic sort
│       ├── my_pc/my_pc.js    # My PC module (live specs, verdict, pill examples, live env card)
│       ├── my_models/my_models.js  # My Models module (manage, unload, safe uninstall, no chat)
│       └── catalog/catalog.js      # Catalog module (specialty pills, missing badges, install)
├── bonsai/
│   ├── __init__.py           # Package version
│   ├── server.py             # FastAPI backend (static files + hardware, models, advisor, catalog APIs)
│   ├── identity.py           # Side-by-side Stable/Beta identity & isolated data dir helper
│   ├── advisor.py            # Deterministic task × quantization × RAM × engine logic
│   ├── catalog.py            # Open-source catalog, offline SQLite cache, sync, and compatibility
│   ├── settings.py           # settings.json persistence (language, skipped_version, scan dirs)
│   ├── scanner.py            # 5-category scanner + offline SQLite cache + safe key check
│   ├── i18n_manager.py       # Optional languages (en default, on-demand download from GitHub)
│   ├── updater.py            # GitHub Releases update check/download + SemVer
│   ├── detection/            # Declarative 74-entry registry + strict offline detector
│   │   ├── __init__.py       # Exports REGISTRY, get_my_pc_snapshot, STANDALONE_EXTENSIONS
│   │   ├── registry.py       # 37 external runtimes + 37 agent harnesses (data-driven)
│   │   ├── detector.py       # Strict binary/process/HTTP detector + orphan model scanner
│   │   ├── models_manager.py # Ownership lock, open-folder, and safe uninstall helpers
│   │   ├── catalog_manager.py # Offline SQLite catalog V2, specialty_registry sync, compat
│   │   ├── home_router.py    # Specialist-first auto model selector & direct runner for Home
│   │   ├── local_runner.py   # Local file extraction (DOCX/PDF/TXT), OCR & ASR runner
│   │   └── specialty_router.py # Declarative SPECIALTY/USE_CASE registries & psutil context
│   ├── adapters/             # Isolated connectors for Ollama, LM Studio, llama.cpp, colibri
│   │   ├── __init__.py       # Adapter registry + compute_uninstall_impact (cascading alerts)
│   │   ├── base.py           # BaseRuntimeAdapter interface, InstalledItem, ActionResult
│   │   ├── ollama.py         # Ollama adapter (/api/tags, /api/generate keep_alive=0, ollama rm)
│   │   ├── lmstudio.py       # LM Studio adapter (processes + local GGUF models)
│   │   ├── llamacpp.py       # llama.cpp adapter (standalone binaries + local GGUFs)
│   │   └── colibri.py        # colibri adapter (process detection and idempotent stop)
│   ├── hardware/
│   │   ├── __init__.py       # Cross-platform facade (get_hardware_profile, get_status_snapshot)
│   │   ├── models.py         # Typed dataclasses for hardware/status/services
│   │   ├── common.py         # psutil helpers (RAM, disk, core count)
│   │   ├── win32.py          # Windows helpers (winreg CPU, ctypes AVX2/NEON, CIM GPU + fallback)
│   │   └── darwin.py         # macOS helpers (sysctl CPU/AVX2/NEON, system_profiler GPU + fallback)
│   └── services/
│       ├── __init__.py
│       └── monitor.py        # Process monitor, Ollama /api/ps, and /api/system/monitor snapshot
├── tests/
│   ├── test_hardware.py      # Unit tests for hardware layer and GPU fallback
│   ├── test_adapters.py      # Unit tests for adapters, cascading alerts, and advisor
│   ├── test_catalog.py       # Unit tests for SQLite catalog and compatibility
│   ├── test_settings.py      # Unit tests for settings.json and en language fallback
│   ├── test_i18n_manager.py  # Unit tests for optional languages and on-demand download
│   ├── test_scanner.py       # Unit tests for 5-category scanner, LM Studio, and offline Ollama
│   ├── test_home_ui.py       # Unit tests for modular Home, Stable/Beta identity, and activity sort
│   ├── test_detection.py     # Unit tests for 74-entry registry, strict detector, and offline scan
│   ├── test_my_models.py     # Unit tests for ownership safety lock and uninstall rules
│   ├── test_catalog_v2.py    # Unit tests for Catalog V2 specialty alignment & compat scoring
│   ├── test_home_router.py   # Unit tests for Home automatic best-model selection & specialty router
│   └── test_updater.py       # Unit tests for SemVer, channels, skip, and updater endpoints
├── docs/
│   ├── PRODUCT_SPEC.md       # Single source of truth: product specification and architecture
│   ├── DESIGN.md             # BAI Proposal v2 Design System, tokens, contrast, and logo rules
│   ├── ROADMAP.md            # Modular roadmap (Phases 0–5) and Session Status Log
│   ├── skills/
│   │   └── release_protocol.md  # BonsAI-specific pre-release checklist (no Git triggers)
│   └── reference/
│       ├── preview-home-{en,it}.jpeg  # Protected EN/IT Preview Board: Home
│       ├── preview-my-pc-{en,it}.jpeg # Protected EN/IT Preview Board: My PC
│       ├── preview-board.png     # Historical App Preview Board (protected)
│       └── brand-board-v2.jpeg   # Historical visual reference board BAI Proposal v2
├── theme/
│   ├── tokens.css            # Centralized CSS variables (colors, fonts, spacing, borders, radii)
│   ├── app.css               # Editorial UI styles (uses tokens.css only)
│   ├── app.js                # Vanilla UI logic wired to live APIs (+ static fallback)
│   ├── i18n.js               # Lightweight multilingual manager (11 languages + Arabic RTL)
│   └── i18n/                 # JSON dictionaries: it, en, es, fr, de, pt, ar, zh, ja, ko, hi
└── assets/
    ├── brand/
    │   ├── bai-monogram.svg     # Pure typographic BAI monogram (#142E1F)
    │   ├── bonsai-mark.svg      # Bonsai silhouette with veined foliage and pot (#142E1F)
    │   ├── bonsai-seal.svg      # Circular seal BAI • LOCAL AI • SMALL MODELS (legacy)
    │   ├── bonsai-readme-hero-{en,it}.jpeg # Protected EN/IT README hero banners
    │   ├── bonsai-site-logo.png   # Protected monochrome site/app logo (CSS-mask adaptive)
    │   ├── bonsai-icon-1024.png # Official app icon (transparent 1024×1024 PNG)
    │   ├── bonsai-icon-512.png  # Official app icon (transparent 512×512 PNG, Linux/favicon)
    │   ├── bonsai-icon.ico      # Official Windows multi-size icon (16–256 px)
    │   ├── bonsai-icon.icns     # Official macOS app/DMG icon
    │   └── bonsai-icon-beta.*   # Terracotta Clay beta icon variants (1024/512/.ico/.icns)
    └── icons/                   # 11 currentColor line-art SVGs + sprite.svg + icons.js registry
```

## Build Output (not versioned)
- `dist/BonsAI/BonsAI.exe` — Native Windows desktop app generated by `PyInstaller` (`32.9 MB` total).
