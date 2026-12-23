#!/usr/bin/env python3
"""
Scaffold, version-bump (V1 -> V6), and validate Antigravity Blender Skills.

Subcommands:
  init      Create a new Antigravity skill skeleton with valid frontmatter & provenance.json
  bump      Promote an existing skill to the next version (V1 -> V2 -> ... -> V6) with changelog
  validate  Check all skills in a directory for valid YAML frontmatter, links, and conciseness
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\((\./[^)#]+)\)")


def utc_today() -> str:
    return datetime.date.today().isoformat()


def parse_frontmatter(md_text: str) -> Tuple[Optional[Dict[str, str]], str]:
    """Minimal YAML frontmatter parser (standard library only, supports folded `>-` descriptions)."""
    if not md_text.startswith("---\n"):
        return None, md_text
    end_idx = md_text.find("\n---\n", 4)
    if end_idx == -1:
        return None, md_text

    fm_block = md_text[4:end_idx]
    body = md_text[end_idx + 5 :]
    data: Dict[str, str] = {}
    current_key: Optional[str] = None
    buffer: List[str] = []

    def _flush() -> None:
        nonlocal current_key, buffer
        if current_key is not None:
            data[current_key] = " ".join(s.strip() for s in buffer if s.strip()).strip()
            current_key = None
            buffer = []

    for line in fm_block.splitlines():
        if not line.strip():
            continue
        if not line.startswith((" ", "\t")) and ":" in line:
            _flush()
            key, val = line.split(":", 1)
            current_key = key.strip()
            val = val.strip()
            if val not in {">-", ">", "|", "|-"}:
                buffer.append(val.strip('"').strip("'"))
        elif current_key is not None:
            buffer.append(line.strip())
    _flush()
    return data, body


def cmd_init(args: argparse.Namespace) -> int:
    name = args.name.strip()
    if not SKILL_NAME_RE.match(name):
        print(f"Error: skill name '{name}' must be lowercase hyphenated (e.g. blender-gadget-casing).", file=sys.stderr)
        return 2

    skill_dir = Path(args.skills_dir).resolve() / name
    if skill_dir.exists() and not args.force:
        print(f"Error: skill already exists at {skill_dir} (use --force to overwrite).", file=sys.stderr)
        return 2

    (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    (skill_dir / "scripts").mkdir(parents=True, exist_ok=True)

    title = " ".join(part.capitalize() for part in name.split("-"))
    skill_md = f"""---
name: {name}
description: >-
  {args.description.strip()}
---

# {title} (V1)

> Version: `V1` | Last Updated: `{utc_today()}` | Sources tracked in [provenance.json](./provenance.json)

## When to Use
- Triggered automatically when modeling assets matching this workflow in Blender via MCP.

## Workflow
1. **Spec & Proportions:** Define exact real-world metric dimensions (`W × D × H`) and detail tiers (Primary → Secondary → Tertiary).
2. **Geometry Build (`bpy` / `bmesh`):** Apply the verified techniques in [techniques.md](./references/techniques.md). Always apply scale before `Bevel` / `Solidify` / `Boolean`.
3. **Finishing Stack:** Use `Bevel` (clamped, angle-limited) + `WeightedNormal` (`keep_sharp=True`) for artifact-free flat reflections.
4. **Verification Gate:** Run `audit_scene()` and capture 4 views (`Front`, `Right`, `Back`, `Hero 3/4`) before finalizing.

## Known Anti-Patterns (Grows from V1 → V6)
- *V1 baseline:* Never rely on viewport mouse selection (`bpy.ops.mesh.*`) inside loops; use `bmesh` or explicit object references.
"""
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")

    tech_md = f"""# Extracted Techniques & `bpy` Recipes — {title}

Source: `{args.source or 'manual'}`

## 1. Key Numeric Parameters (Verified from Video)
- Primary edge bevel: `... mm` (`...` segments)
- Panel gap / reveal depth: `... mm`
- Wall / shell thickness: `... mm`

## 2. Timestamped Workflow & `bpy` Translation
| Timestamp | Tutorial Action | Deterministic `bpy` / `bmesh` Implementation |
| :--- | :--- | :--- |
| `[00:00]` | Blockout massing | `create_metric_box(...)` |
"""
    (skill_dir / "references" / "techniques.md").write_text(tech_md, encoding="utf-8")

    provenance = {
        "name": name,
        "version": 1,
        "version_tag": "V1",
        "created_at": utc_today(),
        "updated_at": utc_today(),
        "sources": [args.source] if args.source else [],
        "history": [
            {
                "version": "V1",
                "date": utc_today(),
                "note": "Initial skill scaffold created via video-to-skill.",
            }
        ],
    }
    (skill_dir / "provenance.json").write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Scaffolded skill V1 at: {skill_dir}")
    return 0


def cmd_bump(args: argparse.Namespace) -> int:
    skill_dir = Path(args.skills_dir).resolve() / args.name
    prov_path = skill_dir / "provenance.json"
    skill_md_path = skill_dir / "SKILL.md"
    if not skill_md_path.exists():
        print(f"Error: SKILL.md not found at {skill_md_path}", file=sys.stderr)
        return 2

    if prov_path.exists():
        prov = json.loads(prov_path.read_text(encoding="utf-8"))
    else:
        prov = {"name": args.name, "version": 1, "version_tag": "V1", "sources": [], "history": []}

    new_ver = int(prov.get("version", 1)) + 1
    new_tag = f"V{new_ver}"
    prov["version"] = new_ver
    prov["version_tag"] = new_tag
    prov["updated_at"] = utc_today()
    if args.source and args.source not in prov.get("sources", []):
        prov.setdefault("sources", []).append(args.source)
    prov.setdefault("history", []).append(
        {
            "version": new_tag,
            "date": utc_today(),
            "note": args.note.strip(),
        }
    )
    prov_path.write_text(json.dumps(prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Update version header inside SKILL.md if present
    text = skill_md_path.read_text(encoding="utf-8")
    text = re.sub(r"\(V\d+\)", f"({new_tag})", text, count=1)
    text = re.sub(r"Version: `V\d+`", f"Version: `{new_tag}`", text, count=1)
    text = re.sub(r"Last Updated: `\d{4}-\d{2}-\d{2}`", f"Last Updated: `{utc_today()}`", text, count=1)
    if args.anti_pattern:
        text = text.rstrip() + f"\n- *{new_tag} upgrade:* {args.anti_pattern.strip()}\n"
    skill_md_path.write_text(text, encoding="utf-8")

    print(f"Promoted skill '{args.name}' to {new_tag}")
    return 0


def validate_skill_dir(skill_dir: Path, max_lines: int = 300) -> List[str]:
    errors: List[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"{skill_dir.name}: missing SKILL.md"]

    content = skill_md.read_text(encoding="utf-8")
    fm, _ = parse_frontmatter(content)
    if not fm:
        errors.append(f"{skill_dir.name}: missing or malformed YAML frontmatter")
    else:
        fm_name = fm.get("name", "")
        fm_desc = fm.get("description", "")
        if not SKILL_NAME_RE.match(fm_name):
            errors.append(f"{skill_dir.name}: invalid frontmatter name '{fm_name}'")
        if fm_name and fm_name != skill_dir.name:
            errors.append(f"{skill_dir.name}: folder name does not match frontmatter name '{fm_name}'")
        if len(fm_desc) < 20:
            errors.append(f"{skill_dir.name}: frontmatter description is too short (<20 chars)")

    line_count = len(content.splitlines())
    if line_count > max_lines:
        errors.append(
            f"{skill_dir.name}: SKILL.md has {line_count} lines (exceeds progressive disclosure limit of {max_lines})"
        )

    for rel_link in MD_LINK_RE.findall(content):
        target = (skill_dir / rel_link).resolve()
        if not target.exists():
            errors.append(f"{skill_dir.name}: broken relative link '{rel_link}'")

    return errors


def cmd_validate(args: argparse.Namespace) -> int:
    skills_root = Path(args.skills_dir).resolve()
    if not skills_root.exists():
        print(f"Error: skills directory not found: {skills_root}", file=sys.stderr)
        return 2

    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir())
    all_errors: List[str] = []
    for sdir in skill_dirs:
        errs = validate_skill_dir(sdir, max_lines=args.max_lines)
        if errs:
            all_errors.extend(errs)
        else:
            print(f"[OK] {sdir.name}")

    if all_errors:
        print("\nValidation failed:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"\nAll {len(skill_dirs)} skills passed validation.")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold, version-bump, and validate Antigravity Blender skills.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new V1 Antigravity skill skeleton")
    p_init.add_argument("--name", required=True, help="Lowercase hyphenated skill name")
    p_init.add_argument("--description", required=True, help="Third-person trigger description")
    p_init.add_argument("--source", default="", help="Source YouTube URL or video path")
    p_init.add_argument("--skills-dir", default=".agents/skills", help="Target skills root directory")
    p_init.add_argument("--force", action="store_true", help="Overwrite if directory already exists")
    p_init.set_defaults(func=cmd_init)

    p_bump = sub.add_parser("bump", help="Bump skill version (V1 -> V2 -> ... -> V6)")
    p_bump.add_argument("--name", required=True, help="Existing skill folder name")
    p_bump.add_argument("--note", required=True, help="Summary of benchmark improvement / fixes")
    p_bump.add_argument("--source", default="", help="Optional new tutorial source URL added in this version")
    p_bump.add_argument("--anti-pattern", default="", help="Optional anti-pattern rule to append to SKILL.md")
    p_bump.add_argument("--skills-dir", default=".agents/skills", help="Target skills root directory")
    p_bump.set_defaults(func=cmd_bump)

    p_val = sub.add_parser("validate", help="Validate all skills in a skills directory")
    p_val.add_argument("--skills-dir", default=".agents/skills", help="Target skills root directory")
    p_val.add_argument("--max-lines", type=int, default=300, help="Max allowed SKILL.md lines")
    p_val.set_defaults(func=cmd_validate)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
