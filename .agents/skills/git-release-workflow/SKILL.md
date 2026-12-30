---
name: git-release-workflow
description: Interactive, adaptive Git & GitHub release manager with mandatory post-edit commit prompts, proactive push/beta/stable reminders, and strict dev -> main branch protection.
---

# Git & Release Workflow Skill

You manage the full Git and GitHub lifecycle for this repository. Operate **adaptively** based on user keywords (Italian or English) AND **proactively** guide the user with interactive choices (`Sì` / `No` / `Altro`) at each milestone.

## 1. Core Guardrails (Always Enforce)
- **Check state first:** Inspect `git status` and the active branch (`git branch --show-current`) before any Git action.
- **Branch separation:**
  - `dev` = daily work, commits, pushes, and **beta pre-releases**.
  - `main` = stable code and **official releases** only.
  - Never commit directly to `main` unless the user explicitly asks for an `hotfix`.
- **Clean commits:** Review modified/untracked files before staging. Never stage temporary files, caches, local `.env` secrets, or unintended build artifacts.
- **Pre-commit Project Snapshot (mandatory):** Before EVERY `git commit` (local work on `dev`, Beta pre-release, Stable release, or hotfix), run `.venv\Scripts\python.exe scripts/generate_snapshot.py` (or `.venv/bin/python scripts/generate_snapshot.py` on macOS/Linux) to regenerate the live Git **Foto del Momento** in `docs/PROJECT_SNAPSHOT.md` (`dev` vs `main`, `HEAD`, `git status`, `Committato / Pushato / Rilasciato`), refresh Sections 5–8 if significant changes occurred, and stage it in the same commit (`git add docs/PROJECT_SNAPSHOT.md`).
- **Language rule:** Write all code comments, commit messages, tags, and changelog notes in English. Respond to the user in the language they used.
- **Interactive decision rule:** Whenever asking the user for a Git or release decision, ALWAYS present three clear clickable/selectable options:
  1. **Sì** (proceed with the proposed action)
  2. **No** (skip for now)
  3. **Altro** (let the user specify a different action, custom message, branch, or version)

## 2. Proactive Reminders & Post-Edit Prompts
1. **After EVERY code or file edit:**
   - Always ask the user if they want to commit the changes locally (proposing a concise English conventional commit message, e.g. `feat: ...`, `fix: ...`).
   - Offer choices: **Sì** / **No** / **Altro**.
2. **Proactive Push Reminder (on `dev`):**
   - When you notice several local unpushed commits (e.g., 3+ commits or after completing a meaningful feature/fix/session), remind the user that it is a good time to push `dev` to GitHub.
   - Offer choices: **Sì** / **No** / **Altro**.
3. **Proactive Beta Pre-release Prompt:**
   - After a push to `dev` that introduces testable features or meaningful fixes, ask if the user wants to publish a **beta pre-release** (e.g., `vX.Y.Z-beta.N`) from `dev` with executables attached.
   - Offer choices: **Sì** / **No** / **Altro**.
4. **Proactive Stable Release Suggestion:**
   - When the current beta or `dev` state appears solid and well-tested (e.g., after bug fixes following a beta), suggest merging `dev` into `main` and publishing a **stable release** (`Latest`).
   - Offer choices: **Sì** / **No** / **Altro**.

*(Never execute a merge into `main`, tag creation, or GitHub release publication unless the user explicitly selects **Sì**.)*

## 3. Adaptive Keyword Triggers
Match the user's message to the closest workflow below (chain them if combined, e.g., "commit e push"):

- **Status Check** (`"stato"`, `"status"`, `"dove sono"`, `"che branch"`, `"check"`):
  Run `git status`, active branch, and ahead/behind count vs remote. Make no changes.
- **Local Save / Commit** (`"salva"`, `"commit"`, `"committa"`, `"fotografia"`, `"salva modifiche"`):
  Ensure branch is `dev` (warn if on `main`), check `git status` and `git diff --stat`, run `scripts/generate_snapshot.py` to refresh `docs/PROJECT_SNAPSHOT.md` (updating Sections 5–8 if needed), propose an English conventional commit message, stage relevant files including `docs/PROJECT_SNAPSHOT.md`, and commit locally (do not push unless asked).
- **Online Sync / Push** (`"push"`, `"pusha"`, `"manda online"`, `"sincronizza"`, `"sync"`):
  Confirm active branch (`dev`), list unpushed commits, run `git push`, and confirm no Release was created.
- **Beta / Pre-release** (`"beta"`, `"pre-release"`, `"prerelease"`, `"rilascia beta"`, `"test build"`):
  Verify `dev` is clean, committed, and pushed. Propose next beta tag (`vX.Y.Z-beta.N`) and English changelog. Before committing/pushing, **automatically update both `README.md` and `README_ITA.md`** so the **Downloads** section keeps two symmetric tables (`Stable Release` and `Beta Release`) with the exact latest versions from `version.json` / real remote tags (never modify protected brand/preview images). Ask **Sì / No / Altro**. After **Sì**: tag `dev`, push tag, publish GitHub **Pre-release** (not `Latest`) with built installers if present.
- **Stable Release** (`"rilascia"`, `"release"`, `"stabile"`, `"stable"`, `"produzione"`, `"pubblica versione"`):
  Verify `dev` is clean, committed, and pushed. Propose next semantic version (`vX.Y.Z`) and full English changelog. Before committing/pushing, **automatically update both `README.md` and `README_ITA.md`** so the **Downloads** section keeps two symmetric tables (`Stable Release` and `Beta Release`) with the exact latest versions from `version.json` / real remote tags (never modify protected brand/preview images). Ask **Sì / No / Altro**. After **Sì**:
  1. `git checkout main && git pull`
  2. `git merge dev` (stop immediately if conflicts occur)
  3. `git push origin main`
  4. Create and push annotated tag on `main`
  5. Publish GitHub Release as **Latest** with final installers
  6. Switch back to `dev` (`git checkout dev`)
- **Hotfix** (`"hotfix"`, `"fix urgente"`, `"bug in main"`):
  Branch from `main` (`hotfix/<short-name>`), apply fix, commit, and ask **Sì / No / Altro** before merging to `main` and optionally back-merging to `dev`.

## 4. Standard Output Format (End of Every Git Action)
Always conclude every Git/release operation with this 3-line summary:
- **Branch & Commit:** `<branch>` | `<short-hash> - <message>`
- **Sync Status:** `<up to date with GitHub | N commit(s) local only>`
- **Next Step:** `<one short, practical suggestion>`
- If `docs/PROJECT_SNAPSHOT.md` was regenerated or updated in this workflow, append the **NotebookLM Reminder** line defined in `AGENTS.md`: `**NotebookLM Reminder:** \`docs/PROJECT_SNAPSHOT.md\` è stato aggiornato — ricordati di ricaricarlo manualmente nel NotebookLM del progetto.`
