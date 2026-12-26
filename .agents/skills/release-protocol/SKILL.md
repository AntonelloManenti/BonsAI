---
name: release-protocol
description: Si attiva ogni volta che l'utente dice "committa", "commit", "rilascia", "aggiorna", "aggiorna github", chiede di fare commit/push/release, avanzare la versione o allineare i branch dev/main.
---

# Release Protocol — BonsAI

Questa skill disciplina ogni operazione di salvataggio, versionamento, commit, push e rilascio per **BonsAI** (`https://github.com/AntonelloManenti/BonsAI`).

## Documento canonico completo
Leggi e segui integralmente: [`docs/skills/release_protocol.md`](../../../docs/skills/release_protocol.md).

## Riepilogo vincolante rapido
1. **Menu interattivo obbligatorio PRIMA di qualsiasi comando Git** (`git add`, `git commit`, `git merge`, `git push`, `git checkout`):
   - Poni la domanda *"Cosa vuoi fare?"* usando **`ask_question`** (`is_multi_select: false`) con le 3 opzioni:
     1. **Solo Beta** (`dev`, bump `-beta.(N+1)`, tag/pre-release beta)
     2. **Allinea Main + Rilascia solo Stabile** (`main` da `dev`, bump `X.Y.Z`, tag/release stabile, ritorno su `dev`)
     3. **Allinea Main + Rilascia sia Beta che Stabile** (`main` da `dev`, bump `-beta.(N+1)` su `dev` e `X.Y.Z` su `main`, push e release su GitHub)
   - Attendi la scelta esplicita dell'utente prima di toccare Git.
2. **Fonte di verità della versione:** **`version.json`** nella root (confrontato con i tag remoti su GitHub `git ls-remote --tags origin` e `CHANGELOG.md`).
3. **Pre-rilascio (controlli bloccanti):**
   - Esegui i test (`unittest`), verifica `git status` pulito (niente cache SQLite/JSON, modelli, build o `.env`), **mai `--force`**.
   - **Installer Windows & Auto-Updater obbligatori:** verifica che (1) `installer/bonsai.iss` esista e sia allineato alla versione in `version.json`; (2) `.github/workflows/release.yml` compili e pubblichi sempre `BonsAI-Setup.exe` (non solo `.zip`) e che `README.md`/`README_ITA.md` puntino a `/releases/latest/download/BonsAI-Setup.exe`; (3) `bonsai/updater.py` e gli endpoint `/api/update/*` siano presenti e funzionanti (controllo avvio + 4 ore, pulsante manuale, banner/modale `Aggiorna ora` / `Ricordamelo dopo` / `Salta questa versione`). Se uno di questi controlli fallisce, **fermati senza committare né rilasciare**.
4. **Documentazione obbligatoria:** aggiorna sempre **entrambi** `README.md` (**inglese**) e `README_ITA.md` (**italiano**) **solo** nei campi: **versione**, **badge**, **link diretti `/releases/latest/download/...`** (mai `/releases/latest` generico) e **`Current Status`** — **senza mai reintrodurre** `Mestolo 2011`, `Goal`, `Design System` o `Running From Source`. Aggiorna anche `CHANGELOG.md`, `docs/ROADMAP.md` e (se cambiano file/cartelle) `PROJECT_MAP.md` (≤ 120 righe).
5. **Lingua e i18n:** messaggi di commit, codice e commenti sempre in **inglese**; installer e app allineati sulle stesse lingue (`en` fallback) con handoff via `settings.json`.
6. **Post-rilascio:** nessun polling infinito su GitHub Actions; mostra riepilogo sintetico + link cliccabile a [GitHub Actions](https://github.com/AntonelloManenti/BonsAI/actions).
