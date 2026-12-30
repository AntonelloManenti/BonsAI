# BonsAI — Checklist Pre-Rilascio (`release_protocol.md`)

Repository ufficiale: [AntonelloManenti/BonsAI](https://github.com/AntonelloManenti/BonsAI)

> **Unica fonte di verità per il workflow Git:** [`.agents/skills/git-release-workflow/SKILL.md`](../../.agents/skills/git-release-workflow/SKILL.md).  
> Questo documento definisce **solo** i controlli di qualità, i file di versione e gli artefatti obbligatori specifici di BonsAI prima di una **beta pre-release** o di una **release stabile** (non contiene trigger o menu Git alternativi).

---

## 1. Mappa canali e versionamento (`version.json`)

- **Unica fonte di verità della versione:** **`version.json`** nella root del progetto (`version`, `channel`, `min_required_version`, `schema_version`, `updated_at`).
- **Canale `beta`:** branch **`dev`** (`origin/dev`) → tag **`vX.Y.Z-beta.N`** (`"channel": "beta"`, pubblicato su GitHub con `prerelease: true` e `make_latest: false`).
- **Canale `stable`:** branch **`main`** (`origin/main`) → tag **`vX.Y.Z`** (mai `-beta`, `"channel": "stable"`, pubblicato con `prerelease: false` e `make_latest: true`).
- **Allineamento obbligatorio:** prima di ogni bump verifica i tag remoti (`git fetch --tags` oppure `git ls-remote --tags origin`) e `CHANGELOG.md`; aggiorna **`version.json`** e mantieni coerente la versione nei file di build (`bonsai/__init__.py`, `bonsai.spec`, `installer/bonsai.iss`, `packaging/macos/build_dmg.sh`).

---

## 2. Controlli Pre-Rilascio (Bloccanti)

1. **Test e verifiche base:** esegui `.venv\Scripts\python.exe -m unittest discover -s tests -q`. Se fallisce anche un solo test, **fermati subito** e segnalalo senza rilasciare.
2. **Controllo `git status`:** verifica che non vengano aggiunti file locali, cache SQLite/JSON (`data/`, `*.db`, `*.sqlite*`), modelli scaricati, build temporanee (`dist/`, `build/`) o file segreti (`.env`).
3. **Sicurezza Git:** **mai `--force`** su `push`, `tag` o `checkout`.
4. **Installer Windows `BonsAI-Setup.exe` obbligatorio:**
   - Verifica che `installer/bonsai.iss` esista e sia allineato alla versione in `version.json` (mantenendo `PrivilegesRequired=lowest`, `CloseApplications=yes`, multilingua con scrittura in `settings.json`).
   - Verifica che `.github/workflows/release.yml` includa sempre lo step Inno Setup (`iscc`) per produrre e pubblicare **`BonsAI-Setup.exe`** come asset principale (non solo `.zip`), mantenendo `prerelease`/`make_latest` separati.
   - Verifica che `README.md` e `README_ITA.md` puntino al download diretto `/releases/latest/download/BonsAI-Setup.exe`.
5. **Sistema di Auto-Update sempre attivo:**
   - Verifica che `bonsai/updater.py` esista, legga versione e canale da `version.json` (zero versioni hardcodate) e che gli endpoint `/api/update/check`, `/api/update/status`, `/api/update/skip`, `/api/update/download-and-install` siano presenti e funzionanti.
   - Non è consentito disattivare o rimuovere il controllo automatico (avvio + periodico ogni 4 ore), il pulsante manuale **"Controlla aggiornamenti"**, il disclaimer nuova versione, la barra di avanzamento o i pulsanti `Aggiorna ora` / `Ricordamelo dopo` / `Salta questa versione`.
   - Se uno qualsiasi dei controlli 4 o 5 fallisce, **fermati senza rilasciare** e segnalalo immediatamente.

---

## 3. Documentazione da aggiornare al rilascio

In occasione di ogni **beta pre-release** o **release stabile** (non obbligatorio per ogni singolo commit locale di lavoro su `dev`):
- **`README.md` (inglese) + `README_ITA.md` (italiano) — SEMPRE entrambi sincronizzati con struttura fissa a 7 sezioni:**
  1. Titolo `BonsAI` + sottotitolo `Small Models, Local Power: Your AI Manager` + switch lingua reciproco (`🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)` / inverso).
  2. Badge (versione da `version.json`, stato, piattaforme) + `assets/brand/bonsai-readme-hero.jpeg` centrato (`width="100%"`, **asset protetto: mai modificarlo**).
  3. Introduzione integrata nel banner hero (nessun testo descrittivo duplicato sotto; **vietato** menzionare `Mestolo` o `Mestolo 2011`).
  4. `Preview Board`: le due immagini (`preview-home` e `preview-my-pc`, **asset protetti: mai modificarli**) devono essere **sempre disposte verticalmente una sotto l'altra** (`width="100%"` in due paragrafi `<p align="center">` separati), **mai affiancate** (`width="49%"` vietato).
  5. `Downloads` diviso in due sotto-blocchi con **due tabelle simmetriche** (senza creare sezioni extra), mostrando in chiaro il **numero esatto dell'ultima versione pubblicata** di ciascun canale (letto da `version.json` / dai tag remoti reali su GitHub, zero numeri vecchi o hardcodati a mano): **Stable Release (`Latest — vX.Y.Z`)** con **zero testo descrittivo** sotto l'intestazione (subito la tabella Piattaforma / Download Diretto con link `/releases/latest/download/...` per `BonsAI-Setup.exe` + nota `.zip`, `BonsAI-macos.dmg` e `BonsAI-linux-x64.tar.gz`) e **Beta Release (`Pre-release — vX.Y.Z-beta.N`)** con il **testo fisso e immutabile** (senza `(make_latest: false)` né `Terracotta Clay`; `make_latest: false` resta obbligatorio solo in `.github/workflows/release.yml`): in `README.md` `Can be installed side-by-side with the Stable version — separate data directory and AppId, distinct icon, visible BETA badge in the header, and a Settings panel configured for the beta update channel.`, e in `README_ITA.md` la traduzione fedele `Può essere installata insieme alla versione Stabile — cartella dati e AppId separati, icona dedicata, badge BETA visibile nell'header e pannello Impostazioni configurato per il canale beta.`, seguita subito dalla tabella Piattaforma / Download Diretto con link `/releases/download/vX.Y.Z-beta.N/...` per `BonsAI-Beta-Setup.exe`, `BonsAI-Beta-macos.dmg` / pagina release tag e `BonsAI-Beta-linux-x64.tar.gz`, più link `All Releases on GitHub`.
  - **Aggiornamento obbligatorio e automatico prima di commit/push:** ad ogni creazione o bump di un tag **Stabile** (`vX.Y.Z`) o **Beta** (`vX.Y.Z-beta.N`), aggiorna automaticamente sia `README.md` sia `README_ITA.md` prima del commit/push (allineando `dev` e `main` quando opportuno), lasciando invariate le altre sezioni fisse e **senza mai modificare** le immagini ufficiali protette (`assets/brand/bonsai-readme-hero.jpeg`, `assets/brand/bonsai-readme-hero-{en,it}.jpeg`, `assets/brand/bonsai-site-logo.png`, `docs/reference/preview-board.png`, `docs/reference/preview-home-{en,it}.jpeg`, `docs/reference/preview-my-pc-{en,it}.jpeg`).
  6. `Documentation` (solo link rapidi a `docs/PRODUCT_SPEC.md`, `docs/DESIGN.md`, `docs/ROADMAP.md`, `CHANGELOG.md`, `PROJECT_MAP.md`).
  7. `Current Status` (sintesi da `docs/ROADMAP.md`, inclusa nota su aggiornamenti automatici e uso affiancato Stabile/Beta).
  - **Sezioni vietate:** `Goal`, `Interface Architecture`, `Supported Languages`, `Design System — BAI Proposal v2`, tabella colori Hex.
- **`CHANGELOG.md`:** nuova intestazione `## [<versione>]` con data (`YYYY-MM-DD`), canale (`Beta` / `Stable`) e riepilogo sintetico in **inglese** (compatibile con l'estrazione automatica delle release notes CI).
- **`docs/ROADMAP.md`:** spunte `[x]` effettivamente completate, stato delle fasi aggiornato e nuova voce in `## Session Status Log` (data, modifiche, eventuali problemi aperti, prossimo step).
- **`PROJECT_MAP.md`:** aggiorna se sono stati aggiunti, spostati o rimossi file/cartelle, mantenendolo **≤ 120 righe**.
- **Lingua & i18n:** codice, commenti, docstring, log tecnici, commit, changelog e documentazione interna sempre in **inglese**; installer/setup e app condividono gli stessi codici lingua BCP-47 (`en` default/fallback) e il passaggio lingua Setup → App tramite `settings.json`.

---

## 4. Controlli Post-Rilascio

- **Non restare in polling infinito su GitHub Actions.**
- Includi il link diretto cliccabile a [GitHub Actions](https://github.com/AntonelloManenti/BonsAI/actions) insieme al riepilogo standard di `git-release-workflow`.
