# BonsAI — Protocollo Canonico di Versionamento e Rilascio (`release-protocol`)

Repository ufficiale: [AntonelloManenti/BonsAI](https://github.com/AntonelloManenti/BonsAI)

---

## 1. Menu interattivo obbligatorio

Ogni volta che l'utente scrive **`"committa"`**, **`"commit"`**, **`"rilascia"`**, **`"aggiorna"`**, **`"aggiorna github"`** o chiede di fare commit/push/release, avanzare la versione o allineare `dev`/`main`:

1. **Fermati PRIMA di eseguire qualsiasi comando Git** (`git add`, `git commit`, `git merge`, `git push`, `git checkout`).
2. **Non stampare solo un elenco testuale**: poni la domanda **"Cosa vuoi fare?"** usando il **selettore interattivo a scelta singola** (`ask_question` con `is_multi_select: false`, se disponibile) con queste **3 opzioni esatte**:
   1. **Solo Beta** — aggiorna docs + bump `-beta.(N+1)` su `dev` + commit + push `origin/dev` + tag/pre-release beta su GitHub.
   2. **Allinea Main + Rilascia solo Stabile** — aggiorna docs + allinea `main` da `dev` + bump stabile `X.Y.Z` su `main` + commit + push `origin/main` + tag/release stabile + ritorno su `dev`.
   3. **Allinea Main + Rilascia sia Beta che Stabile** — aggiorna docs + allinea `main` da `dev` + bump `-beta.(N+1)` su `dev` e stabile `X.Y.Z` su `main` + commit + push `origin/dev` e `origin/main` + release su GitHub.
3. **Attendi la scelta esplicita dell'utente** prima di modificare file di versione o toccare Git.

---

## 2. Mappa canali e versionamento (`version.json`)

- **Unica fonte di verità della versione:** **`version.json`** nella root del progetto (`version`, `channel`, `min_required_version`, `schema_version`, `updated_at`).
- **Canale `beta`:** branch **`dev`** (`origin/dev`) → tag **`vX.Y.Z-beta.N`** (`"channel": "beta"`, pubblicato su GitHub con `prerelease: true` e `make_latest: false`).
- **Canale `stable`:** branch **`main`** (`origin/main`) → tag **`vX.Y.Z`** (mai `-beta`, `"channel": "stable"`, pubblicato con `prerelease: false` e `make_latest: true`).
- **Allineamento obbligatorio:** prima di ogni bump verifica i tag remoti (`git fetch --tags` oppure `git ls-remote --tags origin`) e `CHANGELOG.md`; aggiorna **`version.json`** e mantieni coerente la versione nei file di build (`bonsai/__init__.py`, `bonsai.spec`, `installer/bonsai.iss`, `packaging/macos/build_dmg.sh`).

---

## 3. Controlli Pre-Rilascio (Bloccanti)

1. **Test e verifiche base:** esegui `.venv\Scripts\python.exe -m unittest discover -s tests -q`. Se fallisce anche un solo test, **fermati subito** e segnalalo senza committare.
2. **Controllo `git status`:** verifica che non vengano aggiunti file locali, cache SQLite/JSON (`data/`, `*.db`, `*.sqlite*`), modelli scaricati, build temporanee (`dist/`, `build/`) o file segreti (`.env`).
3. **Sicurezza Git:** **mai `--force`** su `push`, `tag` o `checkout`.
4. **Installer Windows `BonsAI-Setup.exe` obbligatorio:**
   - Verifica che `installer/bonsai.iss` esista e sia allineato alla versione in `version.json` (mantenendo `PrivilegesRequired=lowest`, `CloseApplications=yes`, multilingua con scrittura in `settings.json`).
   - Verifica che `.github/workflows/release.yml` includa sempre lo step Inno Setup (`iscc`) per produrre e pubblicare **`BonsAI-Setup.exe`** come asset principale (non solo `.zip`), mantenendo `prerelease`/`make_latest` separati.
   - Verifica che `README.md` e `README_ITA.md` puntino al download diretto `/releases/latest/download/BonsAI-Setup.exe`.
5. **Sistema di Auto-Update sempre attivo:**
   - Verifica che `bonsai/updater.py` esista, legga versione e canale da `version.json` (zero versioni hardcodate) e che gli endpoint `/api/update/check`, `/api/update/status`, `/api/update/skip`, `/api/update/download-and-install` siano presenti e funzionanti.
   - Non è consentito disattivare o rimuovere il controllo automatico (avvio + periodico ogni 4 ore), il pulsante manuale **"Controlla aggiornamenti"**, il disclaimer nuova versione, la barra di avanzamento o i pulsanti `Aggiorna ora` / `Ricordamelo dopo` / `Salta questa versione`.
   - Se uno qualsiasi dei controlli 4 o 5 fallisce, **fermati senza committare né rilasciare** e segnalalo immediatamente.

---

## 4. Aggiornamento obbligatorio della documentazione

Ad ogni salvataggio o rilascio aggiorna sempre:
- **`README.md` (inglese) + `README_ITA.md` (italiano) — SEMPRE entrambi in parallelo:** ad ogni `committa` / `rilascia` aggiorna **solo** versione, badge, link diretti `/releases/latest/download/...` (Windows `BonsAI-Setup.exe`, macOS `BonsAI-<versione_stabile>.dmg`, Linux `BonsAI-linux-x64.tar.gz`, **mai** la pagina generica `/releases/latest`), link separato Beta (`Pre-release`) e sezione **`Current Status`**. **Non reintrodurre mai** riferimenti a `Mestolo 2011` né sezioni `Goal`, `Interface Architecture`, `Supported Languages`, `Design System` o `Running From Source`. Mantieni esatte le 7 sezioni e la sezione **Preview Board** (`docs/reference/preview-board.png`).
- **`CHANGELOG.md`:** nuova intestazione `## [<versione>]` con data (`YYYY-MM-DD`), canale (`Beta` / `Stabile`) e riepilogo sintetico delle modifiche (compatibile con l'estrazione automatica delle release notes CI).
- **`docs/ROADMAP.md`:** spunte `[x]` effettivamente completate, stato delle fasi aggiornato e nuova voce in `## Registro stato sessioni` (data, modifiche, eventuali problemi aperti, prossimo step).
- **`PROJECT_MAP.md`:** aggiorna se sono stati aggiunti, spostati o rimossi file/cartelle, mantenendolo **≤ 120 righe**.
- **Lingua & i18n:** codice, commenti, docstring, log tecnici e messaggi di commit sempre in **inglese**; installer/setup e app condividono gli stessi codici lingua BCP-47 (`en` default/fallback) e il passaggio lingua Setup → App tramite `settings.json`.

---

## 5. Esecuzione e Controlli Post-Rilascio

- Esegui `commit`, `merge` (se previsto), `tag` e `push` in base all'opzione scelta, **tornando sempre sul branch `dev`** al termine delle operazioni.
- **Non restare in polling infinito su GitHub Actions.**
- Mostra subito un riepilogo sintetico con:
  - opzione scelta e canale;
  - nuova versione pubblicata;
  - file di documentazione aggiornati;
  - commit / tag / release creati;
  - link diretto cliccabile a [GitHub Actions](https://github.com/AntonelloManenti/BonsAI/actions).
