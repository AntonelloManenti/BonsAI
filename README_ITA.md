# BonsAI

**Small Models, Local Power: Your AI Manager**

[🇬🇧 English](README.md) | 🇮🇹 Italiano

![Versione](https://img.shields.io/badge/versione-0.2.12--beta.6-142E1F)
![Stato](https://img.shields.io/badge/stato-attivo-93A689)
![Piattaforme](https://img.shields.io/badge/piattaforme-Windows%20%7C%20macOS%20%7C%20Linux-D64033)

<p align="center">
  <img src="assets/brand/bonsai-readme-hero.png" alt="BonsAI — Small Models, Local Power" width="320" />
</p>

Un'app desktop semplice e leggera che permette a chiunque di scoprire, gestire e usare modelli AI open-source direttamente sul proprio computer — in privato, offline e senza abbonamenti cloud a pagamento.

## Preview Board
<p align="center">
  <img src="docs/reference/preview-home.jpeg" alt="Anteprima Home di BonsAI" width="49%" />
  <img src="docs/reference/preview-my-pc.jpeg" alt="Anteprima Il mio PC di BonsAI" width="49%" />
</p>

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

- [Tutte le Release su GitHub](https://github.com/AntonelloManenti/BonsAI/releases) · [Beta `v0.2.12-beta.6` (`BonsAI-Beta-Setup.exe`)](https://github.com/AntonelloManenti/BonsAI/releases/tag/v0.2.12-beta.6)

## Documentation

- [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md)
- [`docs/DESIGN.md`](docs/DESIGN.md)
- [`docs/ROADMAP.md`](docs/ROADMAP.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`PROJECT_MAP.md`](PROJECT_MAP.md)

## Current Status

- **Versione corrente (`version.json`):** `0.2.12-beta.6` (`beta` su `dev`)
- **Ultima versione stabile:** `0.2.13` (su `main`)
- **In evidenza:** Nuova shell modulare a 4 sezioni con sidebar (`Home`, `Il mio PC`, `I miei modelli`, `Catalogo`), nuova `Home` con 14 attività ordinate dinamicamente e salvate in locale, separazione rigorosa tra canale Stabile e Beta, **aggiornamenti automatici e manuali in-app** (avvio + ogni 4 ore), **uso affiancato Stabile/Beta** con dati e icone isolati, e CI/CD multipiattaforma (`Windows`, `macOS`, `Linux`).
