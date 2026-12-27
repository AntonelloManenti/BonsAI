# BonsAI — Project Map

Mappa essenziale di file, cartelle e responsabilità (mantenere ≤ 120 righe).

```text
BonsAI/
├── app.py                    # Entrypoint desktop nativo (pywebview + uvicorn su 127.0.0.1)
├── bonsai.spec               # Spec PyInstaller cross-platform (.exe Windows / .app macOS)
├── version.json              # Unica fonte di verità per versione e canale (SemVer)
├── requirements.txt          # Dipendenze leggere (fastapi, uvicorn, psutil, httpx, pywebview)
├── installer/
│   ├── bonsai.iss            # Script Inno Setup 6 -> BonsAI-Setup.exe (per-user, 11 lingue)
│   └── languages/            # Traduzioni .isl aggiuntive (ChineseSimplified.isl, Hindi.isl)
├── packaging/
│   ├── build.py              # Script build cross-platform con PyInstaller
│   ├── windows/
│   │   └── bonsai_installer.iss  # Script installer legacy (sostituito da installer/bonsai.iss)
│   └── macos/
│       └── build_dmg.sh      # Script creazione .dmg per macOS
├── .github/workflows/
│   └── release.yml           # CI/CD GitHub Actions (Windows, macOS .dmg, Linux)
├── .agents/skills/
│   └── git-release-workflow/
│       └── SKILL.md          # Skill unica per workflow Git, commit, push e rilascio
├── AGENTS.md                 # Regole operative vincolanti per le sessioni di sviluppo
├── CHANGELOG.md              # Registro modifiche e versioni (SemVer)
├── PROJECT_MAP.md            # Questa mappa compatta del repository
├── README.md                 # Scheda sintetica del progetto (Inglese, default GitHub)
├── README_ITA.md             # Traduzione fedele sincronizzata in Italiano
├── index.html                # Shell UI vanilla (Barra di Stato + 2 sezioni + Brand Kit Check)
├── bonsai/
│   ├── __init__.py           # Versione pacchetto
│   ├── server.py             # Backend FastAPI (statici + API hardware, modelli, advisor, catalogo)
│   ├── advisor.py            # Logica deterministica task × quantizzazione × RAM × motore
│   ├── catalog.py            # Catalogo open-source, cache SQLite offline, sync e compatibilità
│   ├── settings.py           # Persistenza settings.json (lingua, skip, cartelle scansione)
│   ├── scanner.py            # Scanner 5 categorie + cache SQLite offline + key check safe
│   ├── i18n_manager.py       # Lingue opzionali (en default, download on-demand da GitHub)
│   ├── updater.py            # Controllo/download aggiornamenti GitHub Releases + SemVer
│   ├── adapters/             # Connettori isolati per Ollama, LM Studio, llama.cpp, colibri
│   │   ├── __init__.py       # Registry adapter + compute_uninstall_impact (alert a cascata)
│   │   ├── base.py           # Interfaccia BaseRuntimeAdapter, InstalledItem, ActionResult
│   │   ├── ollama.py         # Adapter Ollama (/api/tags, /api/generate keep_alive=0, ollama rm)
│   │   ├── lmstudio.py       # Adapter LM Studio (processi + modelli GGUF locali)
│   │   ├── llamacpp.py       # Adapter llama.cpp (eseguibili standalone + GGUF locali)
│   │   └── colibri.py        # Adapter colibri (rilevamento processo e arresto idempotente)
│   ├── hardware/
│   │   ├── __init__.py       # Facade cross-platform (get_hardware_profile, get_status_snapshot)
│   │   ├── models.py         # Dataclass tipizzate hardware/stato/servizi
│   │   ├── common.py         # Helper psutil (RAM, disco, conteggio core)
│   │   ├── win32.py          # Helper Windows (CPU winreg, AVX2/NEON ctypes, GPU CIM + fallback)
│   │   └── darwin.py         # Helper macOS (sysctl CPU/AVX2/NEON, system_profiler GPU + fallback)
│   └── services/
│       ├── __init__.py
│       └── monitor.py        # Monitor processi (match sicuro su nome) + Ollama /api/ps
├── tests/
│   ├── test_hardware.py      # Test unitari layer hardware e fallback GPU
│   ├── test_adapters.py      # Test unitari adapter, alert a cascata e advisor
│   ├── test_catalog.py       # Test unitari catalogo SQLite e compatibilità
│   ├── test_settings.py      # Test unitari settings.json e fallback lingua en
│   ├── test_i18n_manager.py  # Test unitari lingue opzionali e download/fallback en
│   ├── test_scanner.py       # Test unitari scanner 5 categorie, LM Studio e Ollama offline
│   └── test_updater.py       # Test unitari SemVer, canali, skip e endpoint updater
├── docs/
│   ├── PRODUCT_SPEC.md       # Unica fonte di verità: specifiche di prodotto e architettura
│   ├── DESIGN.md             # Design System BAI Proposal v2, token, contrasti e regole loghi
│   ├── ROADMAP.md            # Roadmap modulare (Fasi 0–5) e Registro stato sessioni
│   ├── skills/
│   │   └── release_protocol.md  # Checklist pre-rilascio specifica di BonsAI (senza trigger Git)
│   └── reference/
│       ├── preview-board.png     # Preview Board dell'app mostrata nei due README
│       └── brand-board-v2.jpeg   # Tavola storica di riferimento visivo BAI Proposal v2
├── theme/
│   ├── tokens.css            # Variabili CSS centralizzate (colori, font, spazi, bordi, raggi)
│   ├── app.css               # Stili editoriali UI (usa solo tokens.css)
│   ├── app.js                # Logica UI vanilla collegata alle API reali (+ fallback statico)
│   ├── i18n.js               # Gestore multilingua leggero (11 lingue + RTL arabo)
│   └── i18n/                 # Dizionari JSON: it, en, es, fr, de, pt, ar, zh, ja, ko, hi
└── assets/
    ├── brand/
    │   ├── bai-monogram.svg  # Monogramma tipografico puro BAI (#142E1F)
    │   ├── bonsai-mark.svg   # Silhouette bonsai con chiome nervate e vaso (#142E1F)
    │   └── bonsai-seal.svg   # Sigillo circolare BAI • LOCAL AI • SMALL MODELS
    └── icons/                # 7 icone SVG line-art (scissors, chip-ram, lock-offline, ...)
```

## Output build (non versionato)

- `dist/BonsAI/BonsAI.exe` — Applicazione desktop nativa Windows generata da `PyInstaller` (`32.9 MB` totali).
