# BonsAI

**Small Models, Local Power: Your AI Manager**

🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)

![Version](https://img.shields.io/badge/version-0.2.12--beta.9-142E1F)
![Status](https://img.shields.io/badge/status-active-93A689)
![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-D64033)

<p align="center">
  <img src="assets/brand/bonsai-readme-hero-en.jpeg" alt="BonsAI — Small Models, Local Power" width="100%" />
</p>

## Preview Board
<p align="center">
  <img src="docs/reference/preview-home-en.jpeg" alt="BonsAI Home Preview" width="49%" />
  <img src="docs/reference/preview-my-pc-en.jpeg" alt="BonsAI My PC Preview" width="49%" />
</p>

## Downloads

### Stable Release (`Latest` — `v0.2.16`)

Uses the official standard icon (`Deep Moss`) and includes the **Settings** panel (version info, automatic/manual update checks, and repository links).

| Platform | Direct Download |
| :--- | :--- |
| Windows x64 | [BonsAI-Setup.exe](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-Setup.exe) *(portable `.zip` also available on the release page)* |
| macOS | [BonsAI-macos.dmg](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-macos.dmg) |
| Linux x64 | [BonsAI-linux-x64.tar.gz](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-linux-x64.tar.gz) |

### Beta Release (`Pre-release` — `v0.2.12-beta.9`)

Can be **installed side-by-side with the Stable version** — separate data directory and `AppId`, distinct Terracotta Clay icon, visible `BETA` badge in the header, and a **Settings** panel configured for the beta update channel (`make_latest: false`).

| Platform | Direct Download |
| :--- | :--- |
| Windows x64 | [BonsAI-Beta-Setup.exe](https://github.com/AntonelloManenti/BonsAI/releases/download/v0.2.12-beta.9/BonsAI-Beta-Setup.exe) |
| macOS | [BonsAI-Beta-0.2.12-beta.9.dmg](https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.12-beta.9) *(on the `v0.2.12-beta.9` release page)* |
| Linux x64 | [BonsAI-Beta-linux-x64.tar.gz](https://github.com/AntonelloManenti/BonsAI/releases/download/v0.2.12-beta.9/BonsAI-Beta-linux-x64.tar.gz) |

- [All Releases on GitHub](https://github.com/AntonelloManenti/BonsAI/releases)

## Documentation

- [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- [`docs/DESIGN.md`](docs/DESIGN.md)
- [`docs/ROADMAP.md`](docs/ROADMAP.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`PROJECT_MAP.md`](PROJECT_MAP.md)

## Current Status

- **Current version (`version.json`):** `0.2.12-beta.9` (`beta` on `dev`)
- **Latest stable release:** `0.2.16` (on `main`)
- **Highlights:** Modular 4-section sidebar shell (`Home`, `My PC`, `My Models`, `Catalog`), new `Home` hub with 14 dynamically sorted activities persisted locally, strict Stable/Beta channel separation, **automatic and manual in-app updates** (startup + every 4 hours), **side-by-side Stable and Beta installations** with isolated data/icons, and tag-only multi-platform CI/CD (`Windows`, `macOS`, `Linux`).
