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
- **`README.md` (inglese) + `README_ITA.md` (italiano) — SEMPRE entrambi in parallelo:** aggiorna **solo** versione, badge, link diretti `/releases/latest/download/...` (Windows `BonsAI-Setup.exe`, macOS `BonsAI-<versione_stabile>.dmg`, Linux `BonsAI-linux-x64.tar.gz`, **mai** la pagina generica `/releases/latest`), link separato Beta (`Pre-release`) e sezione **`Current Status`**. **Non reintrodurre mai** riferimenti a `Mestolo 2011` né sezioni `Goal`, `Interface Architecture`, `Supported Languages`, `Design System` o `Running From Source`. Mantieni esatte le 7 sezioni e la sezione **Preview Board** (`docs/reference/preview-board.png`).
- **`CHANGELOG.md`:** nuova intestazione `## [<versione>]` con data (`YYYY-MM-DD`), canale (`Beta` / `Stable`) e riepilogo sintetico in **inglese** (compatibile con l'estrazione automatica delle release notes CI).
- **`docs/ROADMAP.md`:** spunte `[x]` effettivamente completate, stato delle fasi aggiornato e nuova voce in `## Registro stato sessioni` (data, modifiche, eventuali problemi aperti, prossimo step).
- **`PROJECT_MAP.md`:** aggiorna se sono stati aggiunti, spostati o rimossi file/cartelle, mantenendolo **≤ 120 righe**.
- **Lingua & i18n:** codice, commenti, docstring, log tecnici, commit e changelog sempre in **inglese**; installer/setup e app condividono gli stessi codici lingua BCP-47 (`en` default/fallback) e il passaggio lingua Setup → App tramite `settings.json`.

---

## 4. Controlli Post-Rilascio

- **Non restare in polling infinito su GitHub Actions.**
- Includi il link diretto cliccabile a [GitHub Actions](https://github.com/AntonelloManenti/BonsAI/actions) insieme al riepilogo standard di `git-release-workflow`.
