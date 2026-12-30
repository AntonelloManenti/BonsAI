#!/usr/bin/env python3
"""Generate or refresh the live Git snapshot block in docs/PROJECT_SNAPSHOT.md.

Computes the exact local vs GitHub status for both branches (`dev` Beta and
`main` Stable): active HEAD, working tree state, local version.json, last
committed hash/message, push alignment against origin/*, latest released tag,
and pending commits not yet pushed or tagged.

Usage:
    python scripts/generate_snapshot.py           # Updates docs/PROJECT_SNAPSHOT.md in place
    python scripts/generate_snapshot.py --dry-run # Prints the computed section without writing
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = REPO_ROOT / "docs" / "PROJECT_SNAPSHOT.md"

START_MARKER = "<!-- SNAPSHOT_GIT_START -->"
END_MARKER = "<!-- SNAPSHOT_GIT_END -->"


def _run_git(args: List[str], check: bool = False) -> Tuple[int, str]:
    """Run a read-only git command inside the repository root."""
    proc = subprocess.run(
        ["git", *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = (proc.stdout or "").strip()
    if check and proc.returncode != 0:
        err = (proc.stderr or "").strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {err or output}")
    return proc.returncode, output


def _read_branch_version(branch: str) -> str:
    """Return `vX.Y.Z` (or `vX.Y.Z-beta.N`) from `<branch>:version.json`."""
    rc, raw = _run_git(["show", f"{branch}:version.json"])
    if rc != 0 or not raw:
        return "n/d"
    try:
        data = json.loads(raw)
        version = str(data.get("version", "")).strip()
        if not version:
            return "n/d"
        return version if version.startswith("v") else f"v{version}"
    except json.JSONDecodeError:
        return "n/d"


def _branch_exists(ref: str) -> bool:
    rc, _ = _run_git(["rev-parse", "--verify", ref])
    return rc == 0


def _last_commit(branch: str) -> str:
    """Return `<short_hash> <subject>` for the latest commit on branch."""
    rc, out = _run_git(["log", "-1", "--format=%h %s", branch])
    if rc != 0 or not out:
        return "n/d"
    # Keep markdown table compact and escape pipes.
    clean = out.replace("|", "\\|").strip()
    return f"`{clean.split(' ', 1)[0]}` {clean.split(' ', 1)[1]}" if " " in clean else f"`{clean}`"


def _unpushed_commits(branch: str) -> List[str]:
    remote = f"origin/{branch}"
    if not _branch_exists(remote):
        return [f"Remote `{remote}` assente localmente"]
    rc, out = _run_git(["log", f"{remote}..{branch}", "--oneline"])
    if rc != 0 or not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def _latest_tag(branch: str, beta: bool) -> Optional[str]:
    """Return the latest merged tag matching the channel (`-beta` vs stable)."""
    rc, out = _run_git(["tag", "--merged", branch, "--sort=-creatordate"])
    if rc != 0 or not out:
        return None
    for tag in (line.strip() for line in out.splitlines() if line.strip()):
        is_beta = "-beta" in tag
        if beta and is_beta:
            return tag
        if not beta and not is_beta:
            return tag
    return None


def _commits_since_tag(branch: str, tag: Optional[str]) -> List[str]:
    if not tag:
        return []
    rc, out = _run_git(["log", f"{tag}..{branch}", "--oneline"])
    if rc != 0 or not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def _summarize_pending(unpushed: List[str], untagged: List[str]) -> str:
    parts: List[str] = []
    if unpushed:
        if len(unpushed) == 1:
            parts.append(f"Da pushare: `{unpushed[0]}`")
        else:
            parts.append(f"Da pushare: {len(unpushed)} commit (`{unpushed[0]}` …)")
    if untagged:
        if len(untagged) == 1:
            parts.append(f"Post-tag: `{untagged[0]}`")
        else:
            parts.append(f"Post-tag: {len(untagged)} commit (ultimo: `{untagged[0]}`)")
    if not parts:
        return "Nessuno (allineato e rilasciato)"
    return "; ".join(parts).replace("|", "\\|")


def _branch_row(label: str, branch: str, beta: bool) -> Dict[str, str]:
    release_kind = "Pre-release" if beta else "Latest"
    if not _branch_exists(branch):
        return {
            "label": label,
            "version": "n/d",
            "committed": "branch assente",
            "pushed": "n/d",
            "released": "n/d",
            "pending": "n/d",
        }

    version = _read_branch_version(branch)
    committed = _last_commit(branch)
    unpushed = _unpushed_commits(branch)
    pushed = (
        f"Allineato (`origin/{branch}`)"
        if not unpushed
        else f"{len(unpushed)} commit solo locali"
    )
    tag = _latest_tag(branch, beta=beta)
    released = f"`tag {tag}` (`{release_kind}`)" if tag else "Nessun tag"
    untagged = _commits_since_tag(branch, tag)
    pending = _summarize_pending(unpushed, untagged)

    return {
        "label": label,
        "version": f"`{version}`",
        "committed": committed,
        "pushed": pushed,
        "released": released,
        "pending": pending,
    }


def _working_tree_summary() -> str:
    rc, status = _run_git(["status", "--short"])
    if rc != 0:
        return "Impossibile leggere `git status`"
    lines = [line.rstrip() for line in status.splitlines() if line.strip()]
    if not lines:
        return "Working tree pulito"
    shown = lines[:10]
    items = ", ".join(f"`{line.strip()}`" for line in shown)
    if len(lines) > 10:
        items += f" … (+{len(lines) - 10} altri)"
    return f"{len(lines)} modifiche non ancora committate: {items}"


def build_snapshot_block() -> str:
    """Build the markdown block for Section 1 (Foto del Momento)."""
    now_str = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    _, current_branch = _run_git(["branch", "--show-current"])
    if not current_branch:
        _, head_sha = _run_git(["rev-parse", "--short", "HEAD"])
        current_label = f"detached HEAD (`{head_sha}`)"
    elif current_branch == "dev":
        current_label = "`dev` (Beta)"
    elif current_branch == "main":
        current_label = "`main` (Stabile)"
    else:
        current_label = f"`{current_branch}`"

    wt_summary = _working_tree_summary()
    beta_row = _branch_row("**Beta (`dev`)**", "dev", beta=True)
    stable_row = _branch_row("**Stabile (`main`)**", "main", beta=False)

    lines = [
        START_MARKER,
        f"- **Generato il:** `{now_str}`",
        f"- **Branch attualmente attivo sul PC (`HEAD`):** {current_label}",
        f"- **Modifiche non ancora committate sul PC (`git status`):** {wt_summary}",
        "",
        "| Canale / Branch | Versione locale (`version.json`) | **Committato** sul PC (ultimo commit) | **Pushato** su GitHub (`origin/...`) | **Rilasciato** (ultimo tag / Release) | In sospeso (non ancora pushato o rilasciato) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        (
            f"| {beta_row['label']} | {beta_row['version']} | {beta_row['committed']} "
            f"| {beta_row['pushed']} | {beta_row['released']} | {beta_row['pending']} |"
        ),
        (
            f"| {stable_row['label']} | {stable_row['version']} | {stable_row['committed']} "
            f"| {stable_row['pushed']} | {stable_row['released']} | {stable_row['pending']} |"
        ),
        END_MARKER,
    ]
    return "\n".join(lines)


def update_snapshot_file(target: Path, dry_run: bool = False) -> int:
    """Replace the marker block inside `target` with the fresh Git snapshot."""
    block = build_snapshot_block()
    if dry_run:
        print(block)
        return 0

    if not target.exists():
        print(f"ERROR: {target} not found. Create it first with marker tags.", file=sys.stderr)
        return 1

    content = target.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        print(
            f"ERROR: Markers {START_MARKER} / {END_MARKER} not found in {target}.",
            file=sys.stderr,
        )
        return 1

    updated = pattern.sub(lambda _m: block, content, count=1)
    target.write_text(updated, encoding="utf-8", newline="\n")
    print(f"Updated Git snapshot block in {target.relative_to(REPO_ROOT)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Refresh the live Git snapshot table in docs/PROJECT_SNAPSHOT.md."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the generated markdown block to stdout without modifying the file.",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=SNAPSHOT_PATH,
        help="Path to PROJECT_SNAPSHOT.md (default: docs/PROJECT_SNAPSHOT.md).",
    )
    args = parser.parse_args()
    return update_snapshot_file(args.file, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
