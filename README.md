# BonsAI

**Small Models, Local Power: Your AI Manager**

🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)

A clean, lightweight, fully local desktop manager built for **everyday, non-technical users** to manage, understand, and run small open-weight / open-source AI models directly on their own hardware — with zero paid cloud dependencies.

> Evolved from the local AI management component originally born in *Mestolo 2011*.

---

## Goal

Make local AI approachable for everyone by letting users:
1. **Monitor memory, free disk space, and local engines** (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`) from a clear top status bar.
2. **Manage and chat with installed models** from one simple screen, with safe removal alerts and a guided *"What do you want to do today?"* assistant.
3. **Explore a free open-source catalog** (chat assistants, reasoning models, fast routers, PDF search, engines, agent tools), immediately see what fits their PC, and install directly.

## Interface Architecture (Status Bar + 2 Tabs)

- **Persistent Status Bar:** memory usage, free disk space, currently loaded model with one-click pause/unload, local engine switches (**On / Off**), **language selector (11 languages)**, and **My PC** hardware summary (technical details tucked in an optional expandable section).
- **Tab 1 — `My models`:** installed models and local engines, integrated simple local chat on **Use**, safe removal with cascade dependency warnings, and deterministic task-based recommendations.
- **Tab 2 — `Explore`:** open-source catalog with offline SQLite cache, real-time compatibility badges computed against actual PC specs, search/filters/sorting, official links, and direct download.

## Supported Languages (11 Languages)

`English (en, default)` · `Italiano (it)` · `Español (es)` · `Français (fr)` · `Deutsch (de)` · `Português (pt)` · `العربية (ar, RTL)` · `中文 (zh)` · `日本語 (ja)` · `한국어 (ko)` · `हिन्दी (hi)`

- First launch reads the language selected during setup from `settings.json` (falling back to `"en"`).
- Users can switch languages anytime right from the top bar without reinstalling.

## Design System — BAI Proposal v2

Warm, editorial, Swiss-botanical aesthetic — no startup neon, no terminal/developer clutter:

| Token | Hex | Role |
| :--- | :--- | :--- |
| **Deep Moss** | `#142E1F` | Primary brand mark, header, active states |
| **Terracotta Clay** | `#D64033` | Accent, call-to-action buttons, destructive alerts |
| **Raw Parchment** | `#F4F0E6` | Main warm-paper background |
| **Aged Sage** | `#93A689` | Secondary surfaces, recommended badges |
| **Ink Charcoal** | `#181918` | Body ink, crisp borders, icons |
| **Warm Ochre** | `#D99838` | Borderline warnings, memory metrics |

## Preview Board

![BonsAI Preview Board](docs/reference/preview-board.png)

- **Typography:** Serif (*Newsreader* / *Fraunces* / Georgia) for `BonsAI` wordmark and `BAI` monogram; clean humanist sans-serif (`system-ui, -apple-system, sans-serif`) for the entire UI. Monospace is banned from the general UI and allowed only inside optional *Technical details*.
- **Brand marks (`assets/brand/`):** `bai-monogram.svg`, `bonsai-mark.svg`, `bonsai-seal.svg`, plus native app icons `bonsai.ico` and `bonsai-icon-512.png`.

## Downloads & System Requirements

Official releases are published at [`AntonelloManenti/BonsAI`](https://github.com/AntonelloManenti/BonsAI/releases).

### Latest Stable Release (`Latest` — `v0.2.6`)

Recommended for everyday use: [Open Latest Stable Release](https://github.com/AntonelloManenti/BonsAI/releases/latest)

| Operating System | Architecture | Package / File | Minimum Compatible Requirements |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | `x86_64` (64-bit) | **`BonsAI-Setup.exe`** *(single installer)* — [Download Installer](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-Setup.exe) · *Portable: `BonsAI-windows-x64.zip`* | Windows 10 21H2+ / 11, **8 GB RAM**, 2 GB free disk (excluding models), Microsoft WebView2 Runtime (built into Win 11), CPU-only (`AVX2` recommended) |
| **Windows 11** | `ARM64` | *From source / ARM64 build* — [Latest Release](https://github.com/AntonelloManenti/BonsAI/releases/latest) | Windows 11 ARM64, **8 GB RAM**, WebView2 Runtime, CPU-only (`NEON`) |
| **macOS** | `Apple Silicon / Intel` | **`BonsAI-macos.dmg`** — [Download Latest](https://github.com/AntonelloManenti/BonsAI/releases/latest) | macOS 12 Monterey+, **8 GB RAM / unified memory**, built-in WKWebView, 2 GB free disk |
| **Linux** | `x86_64` | **`BonsAI-linux-x64.tar.gz`** — [Download Latest](https://github.com/AntonelloManenti/BonsAI/releases/latest) | Ubuntu 22.04/24.04 LTS (or Linux Mint, Pop!_OS, Debian 12, Fedora 40+), **8 GB RAM**, WebKit2GTK |

### Latest Beta Release (`Pre-release` — `v0.2.7-beta.1`)

Preview development build for testing new features early (never replaces the `Latest` stable badge): [Browse Pre-releases on GitHub](https://github.com/AntonelloManenti/BonsAI/releases) · [Tag `v0.2.7-beta.1`](https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.7-beta.1)

| Version | Operating System | Package / Status | Compatible Requirements |
| :--- | :--- | :--- | :--- |
| **`0.2.7-beta.1`** | **Windows 10 / 11 (`x86_64`)** | **`BonsAI-Setup.exe`** *(installer)* / `BonsAI-windows-x64.zip` • Script: [`installer/bonsai.iss`](installer/bonsai.iss) | Windows 10/11 64-bit, **8 GB RAM**, WebView2, CPU-only or optional GPU |
| **`0.2.7-beta.1`** | **macOS (`.dmg` / `.app`)** | **`BonsAI-macos.dmg`** • Scripts: [`packaging/build.py`](packaging/build.py), [`packaging/macos/build_dmg.sh`](packaging/macos/build_dmg.sh) | macOS 12+, Apple Silicon (`M1–M4`) or Intel `x86_64`, **8 GB RAM** |
| **`0.2.7-beta.1`** | **Linux (`x86_64`)** | **`BonsAI-linux-x64.tar.gz`** • Built via [GitHub Actions](https://github.com/AntonelloManenti/BonsAI/actions) | Ubuntu 22.04/24.04 LTS, Debian 12, Fedora 40+, **8 GB RAM** |

> **Memory tip:** On **8 GB RAM** machines, stick to models marked **Recommended for you / Light** (e.g., *Phi-3-mini*, *Qwen2.5-Coder 1.5B*, *SmolLM2 1.7B*, *Gemma 2 2B*).

## Running From Source

```bash
python -m venv .venv
# Windows: .venv\Scripts\python.exe app.py
# macOS / Linux: .venv/bin/python app.py
```

## Documentation

- Product specifications: [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- Design system & tokens: [`docs/DESIGN.md`](docs/DESIGN.md)
- Roadmap & session log: [`docs/ROADMAP.md`](docs/ROADMAP.md)
- Project map: [`PROJECT_MAP.md`](PROJECT_MAP.md)
- Release protocol: [`docs/skills/release_protocol.md`](docs/skills/release_protocol.md)
- Changelog: [`CHANGELOG.md`](CHANGELOG.md)
- Operational rules: [`AGENTS.md`](AGENTS.md)

## Current Status

- **Current version:** **`0.2.7-beta.1`** *(Beta on `dev`)* · Latest stable: **`0.2.6`** *(on `main`)* — canonical source: [`version.json`](version.json).
- **Completed:** Phases 0–5, 11-language i18n (including Arabic RTL), native `pywebview` desktop shell, real hardware/process detection (`win32`/`darwin`), runtime adapters, local chat modal, offline SQLite catalog, PyInstaller packaging, and multi-platform GitHub Actions CI/CD (**Windows, macOS, Linux**).
