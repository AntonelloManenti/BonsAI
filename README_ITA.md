# BonsAI

**Small Models, Local Power: Your AI Manager**

[🇬🇧 English](README.md) | 🇮🇹 Italiano

![Versione](https://img.shields.io/badge/versione-0.2.12--beta.1-142E1F)
![Stato](https://img.shields.io/badge/stato-attivo-93A689)
![Piattaforme](https://img.shields.io/badge/piattaforme-Windows%20%7C%20macOS%20%7C%20Linux-D64033)

<p align="center">
  <img src="assets/brand/bonsai-readme-hero.png" alt="BonsAI — Small Models, Local Power" width="320" />
</p>

Un'app desktop semplice e leggera che permette a chiunque di scoprire, gestire e usare modelli AI open-source direttamente sul proprio computer — in privato, offline e senza abbonamenti cloud a pagamento.

## Preview Board

![BonsAI Preview Board](docs/reference/preview-board.png)

## Downloads

### Release Stabile (`Latest`)

Usa l'icona ufficiale standard (`Deep Moss`) e include il pannello **Impostazioni** (versione, controllo aggiornamenti automatico/manuale e link al repository).

| Piattaforma | Download Diretto |
| :--- | :--- |
| **Windows x64** | [BonsAI-Setup.exe](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-Setup.exe) *(è disponibile anche il pacchetto `.zip` portatile nella pagina release)* |
| **macOS** | [BonsAI-macos.dmg](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-macos.dmg) |
| **Linux x64** | [BonsAI-linux-x64.tar.gz](https://github.com/AntonelloManenti/BonsAI/releases/latest/download/BonsAI-linux-x64.tar.gz) |

### Release Beta (`Pre-release`)

Può essere **installata insieme alla versione Stabile** — cartella dati e `AppId` separati, icona dedicata `Terracotta Clay`, badge `BETA` visibile nell'header e pannello **Impostazioni** collegato al canale beta (`make_latest: false`).

- [Tutte le Release su GitHub](https://github.com/AntonelloManenti/BonsAI/releases) · [Beta `v0.2.12-beta.1` (`BonsAI-Beta-Setup.exe`)](https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.12-beta.1)

## Documentation

- [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- [`docs/DESIGN.md`](docs/DESIGN.md)
- [`docs/ROADMAP.md`](docs/ROADMAP.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`PROJECT_MAP.md`](PROJECT_MAP.md)

## Current Status

- **Versione corrente (`version.json`):** `0.2.12-beta.1` (`beta` su `dev`)
- **Ultima versione stabile:** `0.2.11` (su `main`)
- **In evidenza:** Fasi 0–5 completate — app desktop nativa `pywebview`, rilevamento reale hardware/runtime, chat locale, catalogo SQLite offline, design token Option 1 Swiss-Botanical e sistema icone `currentColor`, **aggiornamenti automatici e manuali in-app** (avvio + ogni 4 ore), **uso affiancato Stabile/Beta** con dati e icone isolati, e CI/CD multipiattaforma (`Windows`, `macOS`, `Linux`).
