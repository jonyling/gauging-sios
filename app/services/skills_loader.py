"""Loader for portable G&A SI-OS Agent Skills under ``skills/*/SKILL.md``."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.core.config import PROJECT_ROOT

logger = logging.getLogger(__name__)


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse lightweight YAML frontmatter from a SKILL.md document."""
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}, text

    meta: dict[str, str] = {}
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
        if ":" in lines[i]:
            k, v = lines[i].split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")

    if end_idx == -1:
        return {}, text
    body = "\n".join(lines[end_idx + 1 :]).strip()
    return meta, body


def list_sios_skills(skills_dir: Path | None = None) -> list[dict[str, Any]]:
    """Discover and return metadata + content of all local SI-OS Agent Skills."""
    root = skills_dir or (PROJECT_ROOT / "skills")
    if not root.exists():
        return []

    skills: list[dict[str, Any]] = []
    for skill_file in sorted(root.glob("*/SKILL.md")):
        try:
            raw = skill_file.read_text(encoding="utf-8")
            meta, body = _parse_frontmatter(raw)
            skills.append(
                {
                    "name": meta.get("name", skill_file.parent.name),
                    "description": meta.get("description", ""),
                    "version": meta.get("version", "1.0.0"),
                    "path": str(skill_file.relative_to(PROJECT_ROOT)),
                    "body": body,
                }
            )
        except OSError as exc:
            logger.warning("Failed reading skill file %s: %s", skill_file, exc)
    return skills
