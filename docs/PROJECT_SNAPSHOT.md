# BonsAI — Snapshot Unificato del Progetto (`PROJECT_SNAPSHOT.md`)

> Documento sintetico **"foto del momento"** pensato per NotebookLM. Riporta solo fatti verificati dal repository locale e dallo stato Git reale (`dev` Beta vs `main` Stabile).  
> La sezione **1. Foto del Momento** viene rigenerata automaticamente con `scripts/generate_snapshot.py` prima di ogni `git commit`.

---

## 1. Foto del Momento: Stato sul PC e su GitHub

<!-- SNAPSHOT_GIT_START -->
- **Generato il:** `2026-12-31 00:57`
- **Branch attualmente attivo sul PC (`HEAD`):** `dev` (Beta)
- **Modifiche non ancora committate sul PC (`git status`):** 8 modifiche non ancora committate: `M .agents/skills/git-release-workflow/SKILL.md`, `M AGENTS.md`, `M PROJECT_MAP.md`, `M docs/DESIGN.md`, `M docs/PROJECT_SNAPSHOT.md`, `M docs/skills/release_protocol.md`, `?? docs/CONSISTENCY_GUARD.md`, `?? docs/EXCEPTIONS.md`

| Canale / Branch | Versione locale (`version.json`) | **Committato** sul PC (ultimo commit) | **Pushato** su GitHub (`origin/...`) | **Rilasciato** (ultimo tag / Release) | In sospeso (non ancora pushato o rilasciato) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Beta (`dev`)** | `v0.2.12-beta.13` | `25689d1` docs: add PROJECT_SNAPSHOT.md, generator script, and pre-commit auto-update rule | Allineato (`origin/dev`) | `tag v0.2.12-beta.13` (`Pre-release`) | Post-tag: `25689d1 docs: add PROJECT_SNAPSHOT.md, generator script, and pre-commit auto-update rule` |
| **Stabile (`main`)** | `v0.2.18` | `a435e7f` docs: sync Beta download links to v0.2.12-beta.13 | Allineato (`origin/main`) | `tag v0.2.18` (`Latest`) | Post-tag: `a435e7f docs: sync Beta download links to v0.2.12-beta.13` |
<!-- SNAPSHOT_GIT_END -->

> **Legenda stati:**  
> - **Committato:** salvato nella cronologia locale Git del PC.  
> - **Pushato:** caricato nel branch corrispondente su GitHub (`origin/dev` o `origin/main`).  
> - **Rilasciato:** taggato e pubblicato come GitHub Release con pacchetti buildati dalla CI (`BonsAI-Setup.exe` / `BonsAI-Beta-Setup.exe`, `.dmg`, `.tar.gz`).

---

## 2. Architettura e Stato dei 4 Moduli (`dev` Beta vs `main` Stabile)

| Modulo | File principali | Stato in Beta (`dev`) | Stato in Stabile (`main`) | Note essenziali |
| :--- | :--- | :--- | :--- | :--- |
| **Home** | `ui/sections/home/home.js`, `bonsai/detection/home_router.py`, `bonsai/detection/specialty_router.py`, `bonsai/detection/local_runner.py` | **Sbloccata e operativa** (14 attività, ordinamento dinamico, allegati file/Drag&Drop, resolver lineare modello, OCR/ASR locale, router specialist-first) | **Bloccata** (anteprima sfocata + lucchetto; sezione default `Il mio PC`) | `specialty_router.py` e `local_runner.py` sono presenti **solo su `dev`**. |
| **Il mio PC** | `ui/sections/my_pc/my_pc.js`, `bonsai/hardware/`, `bonsai/detection/detector.py` | **Sbloccata e operativa** (specifiche live CPU/AVX2/GPU dedicata vs integrata/RAM/disco, verdetto onesto `cosa può / non può fare`, banner RAM bassa, card 3 righe ambiente AI) | **Attiva di default** (sezione principale visibile all'avvio su `main`) | Zero pannello `Dettagli tecnici` duplicato con percorsi disco su `dev`. |
| **I miei modelli** | `ui/sections/my_models/my_models.js`, `bonsai/detection/models_manager.py`, `bonsai/adapters/` | **Sbloccata e operativa** (lista modelli anche a motore spento, avvia/ferma con alert a cascata, scarica RAM, apri cartella, blocco sicurezza disinstallazione file di app terze) | **Bloccata** (anteprima sfocata + lucchetto) | Nessun pulsante `Usa` o chat dentro `I miei modelli`. |
| **Catalogo** | `ui/sections/catalog/catalog.js`, `bonsai/catalog.py`, `bonsai/detection/catalog_manager.py` | **Sbloccata e operativa** (SQLite offline `catalog_v2`, pill per `specialty`, sezione `Consigliati per il tuo PC`, badge `Ti manca per`, deep-link da Home, compatibilità con RAM libera reale) | **Bloccata** (anteprima sfocata + lucchetto) | Include `moondream2` (`vision`) e `faster-whisper-small` (`asr`) su `dev`. |
| **Componenti trasversali** | `ui/shell.js`, `ui/shell.css`, `bonsai/services/monitor.py`, `bonsai/updater.py`, `bonsai/identity.py`, `bonsai/i18n_manager.py`, `theme/i18n/*.json` | **Operativi** (monitor AI live con semaforo `PC OK` / alert RAM/CPU/VRAM, pallini sidebar solo su alert, disinstallazione in-app anche per Beta, isolamento updater Beta stretto + helper `.cmd` CRLF) | **Operativi** (shell 4 sezioni con lucchetti, updater Windows con script staccato e log Inno, badge/identità separati Stabile/Beta) | 11 lingue (`en` default + download on-demand); arabo RTL. |

---

## 3. Design System e Vincoli Grafici

- **Centralizzazione token:** tutti i colori, font, spaziature, bordi e raggi risiedono esclusivamente in `theme/tokens.css` (**zero hardcoding** hex/font/bordi nei componenti JS/CSS).
- **Estetica `Option 1: Swiss-Botanical Editorial` (`BAI Proposal v2`):**
  - `--color-deep-moss`: `#142E1F` (primario, sidebar, wordmark, accenti)
  - `--color-terracotta-clay`: `#D64033` (CTA primari, azioni critiche, badge errore/non adatto)
  - `--color-raw-parchment`: `#F4F0E6` (sfondo carta calda)
  - `--color-aged-sage`: `#93A689` (stato consigliato/ok, superfici secondarie)
  - `--color-ink-charcoal`: `#181918` (testo principale, bordi netti hairline `1px`)
  - `--color-warm-ochre`: `#D99838` (stato al limite, avvisi RAM)
- **Tipografia:** serif editoriale (`Newsreader` / `Fraunces` / `Georgia`) per wordmark `BonsAI` e monogramma `BAI`; sans-serif pulito (`Inter` / `Plus Jakarta Sans` / `DM Sans`) per tutta la UI. **Monospace vietato** nella UI generale (ammesso solo in micro-dettagli tecnici nascosti).
- **Logo del sito (`assets/brand/bonsai-site-logo.png`):** sfondo trasparente, adattamento cromatico automatico tramite CSS `mask-image` / `background-color: var(--color-...)`.
- **Icone desktop distinte Stabile vs Beta:**
  - Stabile: `assets/brand/bonsai-icon.{ico,icns}` e `bonsai-icon-{512,1024}.png`
  - Beta: `assets/brand/bonsai-icon-beta.{ico,icns}` e `bonsai-icon-beta-{512,1024}.png`
- **Asset ufficiali protetti (mai modificare/rigenerare automaticamente):**
  - `assets/brand/bonsai-readme-hero.jpeg`, `assets/brand/bonsai-readme-hero-en.jpeg`, `assets/brand/bonsai-readme-hero-it.jpeg`
  - `assets/brand/bonsai-site-logo.png`
  - `docs/reference/preview-board.png`, `docs/reference/preview-home.jpeg`, `docs/reference/preview-my-pc.jpeg`, `docs/reference/preview-home-en.jpeg`, `docs/reference/preview-my-pc-en.jpeg`, `docs/reference/preview-home-it.jpeg`, `docs/reference/preview-my-pc-it.jpeg`
- **Regole UI vigenti:**
  - Titolo e sottotitolo immutabili: **`BonsAI`** / **`Small Models, Local Power: Your AI Manager`**.
  - Sidebar fissa a sinistra con badge **`BETA • vX.Y.Z-beta.N`** visibile solo quando `channel == "beta"`.
  - Pallini nella navigazione sidebar mostrati **solo per alert reali** (ambra warning, rosso critico).
  - Sezioni non ancora pubblicate su `main` bloccate con anteprima sfocata e icona lucchetto.
  - Focus input gestito solo su `:focus-within` (nessun doppio bordo rosso).

---

## 4. Decisioni Architetturali e Regole Vincolanti Attive

- **Workflow Git `dev` → `main`:** `dev` per lavoro quotidiano e pre-release Beta (`vX.Y.Z-beta.N`, `prerelease: true`, `make_latest: false`); `main` solo per rilasci Stabili (`vX.Y.Z`, `prerelease: false`, `make_latest: true`). Gestito esclusivamente dalla skill `.agents/skills/git-release-workflow/SKILL.md`.
- **Snapshot pre-commit obbligatorio:** prima di ogni `git commit` (locale o rilascio), eseguire `scripts/generate_snapshot.py` e includere `docs/PROJECT_SNAPSHOT.md` nello staging nello stesso commit.
- **Lingua repository e README:** codice, commenti, docstring, commit, changelog, `README.md` e documentazione tecnica interna in **inglese**; uniche eccezioni in italiano: `README_ITA.md` (sincronizzato con `README.md`), questo `docs/PROJECT_SNAPSHOT.md` (per NotebookLM) e le risposte in chat.
- **Composizione canonica README (7 sezioni fisse):** immagini `Preview Board` **sempre verticali** (`width="100%"`, mai affiancate), zero testo introduttivo sotto `Stable Release`, testo fisso sotto `Beta Release`, due tabelle download simmetriche sempre sincronizzate ai tag reali, zero citazioni a `Mestolo`.
- **Installer e Auto-Updater obbligatori:** ogni rilascio pubblica sempre **`BonsAI-Setup.exe`** / **`BonsAI-Beta-Setup.exe`** via Inno Setup (`installer/bonsai.iss`) insieme a `.dmg` (macOS) e `.tar.gz` (Linux). `bonsai/updater.py` legge versione/canale solo da `version.json`, controlla all'avvio e ogni 4 ore, mantiene azioni manuali e isolamento stretto Beta vs Stabile.
- **Modello ibrido runtime:** motore integrato `llama.cpp` + rilevamento rigoroso di **74 voci** (37 runtime esterni + 37 agent harness) via `bonsai/detection/registry.py` e `detector.py`, con contratto uniforme `RuntimeAdapter` in `bonsai/adapters/`.
- **Router Specialist-First (`specialty_router.py`):** ogni nuova attività aggiunta a `Home` va registrata in `USE_CASE_REGISTRY` con `preferred_specialty` rispettando esclusioni rigide cross-dominio (`coder`, `ocr`, `asr`, `pii`, `vision`).
- **Regola test rapidi e isolati:** sempre dentro `.venv` (`.venv\Scripts\python.exe`), test mirati e istantanei (< 1s) con mock completi di rete, disco, hardware e SQLite `:memory:` / `tempfile`.

---

## 5. Ultime Modifiche Rilevanti

- **[Committata su PC / In push su `dev`]** Creazione di `docs/PROJECT_SNAPSHOT.md`, script `scripts/generate_snapshot.py` e integrazione della regola di aggiornamento automatico pre-commit in `.agents/skills/git-release-workflow/SKILL.md` e `AGENTS.md` (nessun tag/rilascio Beta necessario per questo aggiornamento).
- **[Rilasciata in `v0.2.12-beta.13` (`dev`) — 2026-12-28]** Compatibilità Python 3.12 in `tests/test_updater.py`: rimosso `Path.read_text(newline=...)` (solo Python 3.13) a favore di `read_bytes().decode("utf-8").splitlines()`.
- **[Rilasciata in `v0.2.12-beta.12` (`dev`) — 2026-12-28]** Fix test CI Windows `test_windows_update_cmd_syntax_with_cmd_exe` reso istantaneo e deterministico (`< 0.3s`, zero `tasklist`/`ping` reali).
- **[Rilasciata in `v0.2.12-beta.11` (`dev`) — 2026-12-28]** Fix sintassi batch `.cmd` (parentesi non escapate in `if (...)`) e fine riga `\r\n` pulito (`write_bytes`) in `bonsai/updater.py`.
- **[Rilasciata in `v0.2.12-beta.10` (`dev`) — 2026-12-28]** Isolamento stretto canale Beta nell'updater (`/releases` only, `prerelease == True` e `"-beta"` obbligatori, blocco fallback verso `BonsAI-Setup.exe`) + helper Windows staccato con attesa PID, log Inno e relaunch esplicito.
- **[Rilasciata in `v0.2.12-beta.9` (`dev`) — 2026-12-28]** Allegati file/Drag&Drop su tutte le 14 attività di `Home`, resolver lineare modello (`Usa` / `Avvia e usa` / `Scarica e avvia`), runner locale OCR/ASR/DOCX/PDF (`bonsai/detection/local_runner.py`).
- **[Rilasciata in `v0.2.12-beta.8` (`dev`) — 2026-12-28]** Router specialist-first (`specialty_router.py`), Catalogo V2 allineato a `specialty_registry` e Monitor AI live con semaforo in sidebar.
- **[Pushata su GitHub (`main`) — `a435e7f`]** Aggiornati link download Beta nei README su `main` a `v0.2.12-beta.13` (ultimo tag stabile rilasciato: **`v0.2.18`**).

---

## 6. Problemi Aperti, Debito Tecnico e Prossimo Step

- **Riferimento visivo pendente:** `docs/reference/design-board-v1.jpg` citato in `docs/DESIGN.md` è marcato *pending attachment* (non ancora allegato).
- **Divergenza `dev` vs `main`:** su `main` (Stabile `v0.2.18`) `Home`, `I miei modelli` e `Catalogo` sono ancora bloccati con anteprima sfocata e lucchetto; le versioni sbloccate (`specialty_router`, `local_runner`, allegati Home, Catalogo V2, monitor semaforo) vivono su `dev` (`v0.2.12-beta.13`).
- **Script installer legacy:** `packaging/windows/bonsai_installer.iss` è ancora presente nel repo ma sostituito da `installer/bonsai.iss` (potenziale pulizia futura).
- **Idee evolutive fuori MVP (`docs/ROADMAP.md`):** profili salvati (*modalità ufficio 8 GB*), confronto rapido side-by-side fra due modelli, benchmark sintetico locale (`tok/s` e picco RAM).
- **Prossima azione prevista:** revisione dell'utente sulle modifiche locali appena create (`docs/PROJECT_SNAPSHOT.md`, `scripts/generate_snapshot.py`, `SKILL.md`, `AGENTS.md`) prima di procedere con commit su `dev`; successivamente test sul PC della build Beta `v0.2.12-beta.13` (aggiornamento in-app e 4 moduli operativi) per valutare il futuro merge in `main`.

---

## 7. Mappa Essenziale File

- **Root & CI:** `app.py`, `bonsai.spec`, `version.json`, `requirements.txt`, `index.html`, `AGENTS.md`, `PROJECT_MAP.md`, `CHANGELOG.md`, `README.md`, `README_ITA.md`, `.github/workflows/release.yml`
- **Packaging & Installer:** `installer/bonsai.iss`, `installer/languages/`, `packaging/build.py`, `packaging/macos/build_dmg.sh`
- **Backend (`bonsai/`):** `server.py`, `identity.py`, `advisor.py`, `catalog.py`, `settings.py`, `scanner.py`, `i18n_manager.py`, `updater.py`
  - `bonsai/detection/`: `registry.py`, `detector.py`, `models_manager.py`, `catalog_manager.py`, `home_router.py`, `specialty_router.py`, `local_runner.py`
  - `bonsai/adapters/`: `base.py`, `ollama.py`, `lmstudio.py`, `llamacpp.py`, `colibri.py`
  - `bonsai/hardware/`: `models.py`, `common.py`, `win32.py`, `darwin.py`
  - `bonsai/services/`: `monitor.py`
- **Frontend (`ui/`, `theme/`, `assets/`):** `ui/shell.js`, `ui/shell.css`, `ui/sections/{home,my_pc,my_models,catalog}/*.js`, `theme/tokens.css`, `theme/app.css`, `theme/app.js`, `theme/i18n.js`, `theme/i18n/*.json`, `assets/brand/*`, `assets/icons/*`
- **Script & Skill:** `scripts/generate_snapshot.py`, `.agents/skills/git-release-workflow/SKILL.md`, `docs/skills/release_protocol.md`
- **Documentazione (`docs/`):** `PRODUCT_SPEC.md`, `DESIGN.md`, `ROADMAP.md`, `PROJECT_SNAPSHOT.md`, `docs/reference/*`
- **Test (`tests/`):** `test_hardware.py`, `test_adapters.py`, `test_catalog.py`, `test_catalog_v2.py`, `test_detection.py`, `test_home_router.py`, `test_home_ui.py`, `test_i18n_manager.py`, `test_my_models.py`, `test_scanner.py`, `test_settings.py`, `test_specialty_router.py`, `test_updater.py`

---

## 8. Ultimi Prompt / Istruzioni Operative

1. **`2026-12-28` | `dev` (Beta)** — Fix test CI Windows `test_windows_update_cmd_syntax_with_cmd_exe` (rimozione `tasklist`/`ping` reali) e rilascio Beta `v0.2.12-beta.12`. **[Fatto]**
2. **`2026-12-28 / 2026-12-29 00:01` | `dev` (Beta)** — Fix compatibilità Python 3.12 (`Path.read_text(newline=...)`) in `tests/test_updater.py`, bump e tag `v0.2.12-beta.13`. **[Fatto]**
3. **`2026-12-29 00:07` | `main` (Stabile)** — Sincronizzazione link download Beta nei README su `main` a `v0.2.12-beta.13` (`a435e7f`). **[Fatto]**
4. **`2026-12-30 02:46` | `dev` (Beta)** — Verifica in sola lettura di `git branch --show-current` ed elenco completo file con `git ls-tree -r --name-only HEAD` (124 file). **[Fatto]**
5. **`2026-12-30 02:51–03:02` | `dev` (Beta)** — Creazione `docs/PROJECT_SNAPSHOT.md`, script `scripts/generate_snapshot.py` e regola automatica pre-commit in `SKILL.md` e `AGENTS.md`; commit e push su `origin/dev` (nessun tag/rilascio). **[Fatto]**
