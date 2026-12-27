# BonsAI

**Small Models, Local Power: Your AI Manager**

🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)

![Version](https://img.shields.io/badge/version-0.2.12--beta.1-142E1F)
![Status](https://img.shields.io/badge/status-active-93A689)
![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-D64033)

<p align="center">
  <img src="assets/brand/bonsai-readme-hero.png" alt="BonsAI — Small Models, Local Power" width="320" />
</p>

A simple, lightweight desktop app that lets anyone discover, manage, and use open-source AI models directly on their own computer — privately, offline, and with no paid cloud subscriptions.

## Preview Board

![BonsAI Preview Board](docs/reference/preview-board.png)

## Downloads

### Stable Release (`Latest`)

Uses the official standard icon (`Deep Moss`) and includes the **Settings** panel (version info, automatic/manual update checks, and repository links).

| Platform | Direct Download |
| :--- | :--- |
| **Windows x64** | [BonsAI-Setup.exe](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-Setup.exe) *(portable `.zip` also available on the release page)* |
| **macOS** | [BonsAI-macos.dmg](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-macos.dmg) |
| **Linux x64** | [BonsAI-linux-x64.tar.gz](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-linux-x64.tar.gz) |

### Beta Release (`Pre-release`)

Can be **installed side-by-side with the Stable version** — separate data directory and `AppId`, distinct Terracotta Clay icon, visible `BETA` badge in the header, and a **Settings** panel configured for the beta update channel (`make_latest: false`).

- [All Releases on GitHub](https://github.com/AntonelloManenti/BonsAI/releases) · [Beta `v0.2.12-beta.1` (`BonsAI-Beta-Setup.exe`)](https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.12-beta.1)

## Documentation

- [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- [`docs/DESIGN.md`](docs/DESIGN.md)
- [`docs/ROADMAP.md`](docs/ROADMAP.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`PROJECT_MAP.md`](PROJECT_MAP.md)

## Current Status

- **Current version (`version.json`):** `0.2.12-beta.1` (`beta` on `dev`)
- **Latest stable release:** `0.2.11` (on `main`)
- **Highlights:** Phases 0–5 completed — native `pywebview` desktop app, real hardware/runtime detection, local chat, offline SQLite catalog, Option 1 Swiss-Botanical tokens and `currentColor` icon system, **automatic and manual in-app updates** (startup + every 4 hours), **side-by-side Stable and Beta installations** with isolated data/icons, and tag-only multi-platform CI/CD (`Windows`, `macOS`, `Linux`).
