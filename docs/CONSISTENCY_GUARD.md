# BonsAI — Consistency & Prompt Critique Guard (`CONSISTENCY_GUARD.md`)

> Non-negotiable pre-action check that strengthens Rule 0 of [`AGENTS.md`](../AGENTS.md). Applies in full to architectural, multi-file, ambiguous, or rule-touching requests.

## 0. Fast Path (Trivial, Localized Fixes)
You may skip the full Level 1 cross-check and proceed directly **only** when the request is unambiguous and strictly limited to a trivial, single-file fix (e.g., typo, missing import, small 1–2 line bug fix) that does **not** touch:
- Governance files (`AGENTS.md`, `docs/CONSISTENCY_GUARD.md`, `docs/EXCEPTIONS.md`, `docs/DESIGN.md`, `docs/PRODUCT_SPEC.md`, `docs/skills/release_protocol.md`, `.agents/skills/**`)
- `version.json`, Git branch/release state (`dev` vs `main`), or protected brand/README assets
- Cross-module contracts (`bonsai/identity.py`, `bonsai/updater.py`, `bonsai/detection/specialty_router.py`, `installer/bonsai.iss`, `.github/workflows/release.yml`)

In all other cases, run the full two-level cross-check and Prompt Critique Gate below.

## 1. Targeted Two-Level Cross-Check (Token-Efficient)
Never scan the entire repository. Always check in two targeted levels:
1. **Level 1 — Always (Single Sources of Truth):**
   - `docs/PROJECT_SNAPSHOT.md`
   - `version.json`
   - `PROJECT_MAP.md`
   - `docs/EXCEPTIONS.md`
   - Active Git branch (`dev` Beta vs `main` Stable) and `git status`
2. **Level 2 — On Demand (Only Files Touched by the Request):**
   - Using `PROJECT_MAP.md`, inspect only the rule files (`docs/DESIGN.md`, `docs/PRODUCT_SPEC.md`, `docs/ROADMAP.md`, `docs/skills/release_protocol.md`) and source/build/installer/test files directly impacted by the user's prompt.

## 2. What to Verify Before Acting (BonsAI Checklist)
- **Rule compliance:**
  - Hardcoded colors, fonts, spacing, or border styles outside `theme/tokens.css`.
  - Monospace fonts or exposed technical jargon in the general UI (non-technical target audience).
  - Touching, merging into, or tagging `main` while working on `dev` / Beta (or vice versa).
  - Modifying, redrawing, overwriting, or regenerating protected brand/README assets (`assets/brand/bonsai-readme-hero*.jpeg`, `assets/brand/bonsai-site-logo.png`, `docs/reference/preview-board.png`, `docs/reference/preview-home*.jpeg`, `docs/reference/preview-my-pc*.jpeg`).
  - Breaking the canonical 7-section structure of `README.md` / `README_ITA.md`, placing preview images side-by-side instead of stacked vertically, or mentioning `Mestolo` / `Mestolo 2011`.
  - Crossing Beta ↔ Stable channels in `bonsai/updater.py`, `bonsai/identity.py`, or `.github/workflows/release.yml` (`prerelease` / `make_latest`).
  - Inconsistent or missing entries in `bonsai/detection/registry.py` or `USE_CASE_REGISTRY` in `bonsai/detection/specialty_router.py` when adding/changing Home activities.
  - Bypassing `.agents/skills/git-release-workflow/SKILL.md`, pre-commit snapshot generation (`scripts/generate_snapshot.py` → `docs/PROJECT_SNAPSHOT.md`), or `BonsAI-Setup.exe` packaging requirements.
  - Non-English text inside code, comments, internal docs, or `README.md` (unless recorded in `docs/EXCEPTIONS.md`, e.g., `EXC-001`, or `README_ITA.md` / Italian chat replies).
- **Cross-file consistency:**
  - Contradictions, legacy paths (e.g., `packaging/windows/bonsai_installer.iss` vs active `installer/bonsai.iss`), or unpropagated graphic assets listed in `docs/DESIGN.md`.
  - Version or channel mismatches across `version.json`, `bonsai/__init__.py`, `installer/bonsai.iss`, `CHANGELOG.md`, `README.md`, and `README_ITA.md`.
  - Known intentional divergences already logged in `docs/EXCEPTIONS.md` (do not flag them as regressions or auto-revert them).
- **Hidden risks & edge cases:**
  - Cross-platform differences: Windows (`win32`) vs macOS (`darwin`) vs Linux (`linux`), `pathlib.Path` handling, process/service detection quirks.
  - Low-resource hardware constraints: 8 GB RAM, CPU-only PCs, memory leaks, slow startup, or heavy UI polling.
  - Test reliability and speed: running strictly inside `.venv`, mocking I/O/network/OS/SQLite (`:memory:` or `tempfile`) so unit tests remain fast (< 1s).
  - Localization and layout edge cases: 11 supported languages (`en`, `it`, `es`, `fr`, `de`, `pt`, `ar`, `zh`, `ja`, `ko`, `hi`), Arabic RTL (`dir="rtl"`), text overflow/wrapping, Setup → App `settings.json` handoff.

## 3. Prompt Critique Gate
- **If you find ANY inconsistency, rule violation, missing edge case, or hidden risk:**
  - **STOP — do not edit files, write code, or run mutating commands.**
  - Reply concisely using this exact structure:
    1. **Verdetto:** `STOP — Criticità / incoerenze rilevate`
    2. **Violazioni di regole / incoerenze tra file** (citing exact file paths)
    3. **Criticità, rischi o difficoltà non considerate**
    4. **Soluzioni / alternative concrete proposte** (max 3–4 items with brief pros/cons)
    5. **Conferma richiesta:**
       - `1. Procedi comunque come richiesto`
       - `2. Applica la soluzione proposta`
       - `3. Rivedo il prompt`
       - `4. Altro (scrivo io cosa fare)`
- **If the prompt is clear, atomic, conflict-free, and safe:**
  - State briefly **`OK — Nessuna criticità o violazione rilevata, procedo.`** and execute directly.

## 4. Skepticism on Exceptions vs. General Rule Changes
Whenever a prompt explicitly asks to bypass or bend an established rule:
- Do not silently override it.
- Ask clearly whether this is:
  - **A. One-off exception** → record a new row in `docs/EXCEPTIONS.md` and announce `[EXCEPTION RECORDED]` at the top of your reply (never auto-revert it later).
  - **B. General rule change** → update the relevant governance file and announce `[RULE UPDATED]` at the top of your reply.
