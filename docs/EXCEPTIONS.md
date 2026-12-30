# Approved Exceptions (`EXCEPTIONS.md`)

> Log of explicit, approved exceptions to established project rules. Exceptions recorded here must **never** be reverted automatically by AI agents.

| ID | Date | Scope | Rule Bypassed | Reason | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EXC-001 | 2026-12-31 | `docs/PROJECT_SNAPSHOT.md` | `AGENTS.md` ("All internal/technical repository documentation must be in English") | `docs/PROJECT_SNAPSHOT.md` is intentionally kept in Italian as a human-readable snapshot for the project's NotebookLM workspace. | Active |
| EXC-002 | 2026-12-31 | `dev` (Beta) vs `main` (Stable `v0.2.18`) | Feature parity expectation across active branches | `Home`, `My Models`, and `Catalog` are unlocked and active on `dev` (`v0.2.12-beta.13`), while intentionally kept locked with a blurred preview and padlock on `main` (verified `main:version.json` = `0.2.18`, latest tag `v0.2.18`) until the next stable merge. | Active |
| EXC-003 | 2026-12-31 | `packaging/windows/bonsai_installer.iss` | Single active installer script (`installer/bonsai.iss`) | Legacy installer script temporarily retained in the repository for reference after migration to `installer/bonsai.iss`. Do not use it in CI/CD releases or treat it as the active script. | Temporary |
| EXC-004 | 2026-12-31 | `docs/reference/design-board-v1.jpg` | Referenced asset existence check in `docs/DESIGN.md` | Marked as *pending attachment* in `docs/DESIGN.md`. Do not auto-generate or silently remove the reference until the user attaches or retires it. | Pending |
