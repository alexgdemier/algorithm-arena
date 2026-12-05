"""Host installation adapters for Claude, Antigravity, Codex, and Cursor."""

from __future__ import annotations

import shutil
from pathlib import Path

HOST_SKILL_DIRS = {
    "claude": ".claude/skills/arena",
    "antigravity": ".agent/skills/arena",
    "codex": ".agents/skills/arena",
    "cursor": ".cursor/skills/arena",
}


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the repository root containing skills/arena."""
    cur = (start or Path(__file__)).resolve()
    for parent in [cur, *cur.parents]:
        if (parent / "skills" / "arena" / "SKILL.md").exists():
            return parent
    raise FileNotFoundError("Could not locate skills/arena/SKILL.md in repository.")


def install_host(host: str, workspace: str | Path) -> Path:
    """Copy the portable /arena skill into the requested host workspace."""
    key = host.lower().strip()
    if key not in HOST_SKILL_DIRS:
        valid = ", ".join(sorted(HOST_SKILL_DIRS))
        raise ValueError(f"Unsupported host '{host}'. Choose from: {valid}")

    repo_root = find_repo_root()
    src_dir = repo_root / "skills" / "arena"
    pkg_src = repo_root / "src" / "algorithm_arena"
    dest_dir = Path(workspace).resolve() / HOST_SKILL_DIRS[key]
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    shutil.copytree(src_dir, dest_dir)
    shutil.copytree(
        pkg_src,
        dest_dir / "scripts" / "algorithm_arena",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    return dest_dir
