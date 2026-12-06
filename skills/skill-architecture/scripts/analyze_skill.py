#!/usr/bin/env python3
"""Inventory a filesystem-backed agent skill and report structural candidates."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".txt",
    ".ps1",
    ".sh",
    ".js",
    ".ts",
}
IGNORED_PARTS = {".git", "__pycache__", ".pytest_cache"}
MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
LOCAL_PATH = re.compile(
    r"(?<![\w./-])((?:scripts|references|assets|agents)/[A-Za-z0-9_.\-/]+)"
)
INLINE_CODE = re.compile(r"`+.*?`+")


def inside_root(root: Path, path: Path) -> bool:
    """リンクでなく、実体も root の中にあるか（外を指すリンクは辿らない）。"""
    try:
        if path.is_symlink():
            return False
        real, base = path.resolve(), root.resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    return real == base or base in real.parents


def relative_files(root: Path) -> list[Path]:
    return sorted(
        path.relative_to(root)
        for path in root.rglob("*")
        if path.is_file()
        and not any(part in IGNORED_PARTS for part in path.parts)
        and inside_root(root, path)
    )


def read_text(path: Path) -> str | None:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def clean_target(raw: str) -> str | None:
    target = raw.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
    if not target or target.startswith(("http://", "https://", "mailto:", "#")):
        return None
    return target.replace("\\", "/")


def collect_references(
    root: Path, files: list[Path]
) -> tuple[dict[str, list[dict[str, object]]], list[dict[str, object]]]:
    referenced_by: dict[str, list[dict[str, object]]] = defaultdict(list)
    broken: list[dict[str, object]] = []

    for rel in files:
        text = read_text(root / rel)
        if text is None:
            continue
        in_fence = False
        for line_number, line in enumerate(text.splitlines(), 1):
            if re.match(r"^\s*(```+|~~~+)", line):
                in_fence = not in_fence
                continue
            markdown_targets = (
                [] if in_fence else MARKDOWN_LINK.findall(INLINE_CODE.sub("", line))
            )
            seen_targets: set[str] = set()
            for raw_target in markdown_targets:
                target = clean_target(raw_target)
                if target is None or target in seen_targets:
                    continue
                seen_targets.add(target)
                resolved = (root / rel.parent / target).resolve()
                try:
                    target_rel = resolved.relative_to(root.resolve()).as_posix()
                except ValueError:
                    broken.append(
                        {
                            "source": rel.as_posix(),
                            "line": line_number,
                            "target": target,
                            "reason": "outside skill root",
                        }
                    )
                    continue
                occurrence = {"source": rel.as_posix(), "line": line_number}
                if resolved.is_file():
                    referenced_by[target_rel].append(occurrence)
                else:
                    broken.append(
                        {
                            **occurrence,
                            "target": target_rel,
                            "reason": "missing file",
                        }
                    )
            for raw_target in LOCAL_PATH.findall(MARKDOWN_LINK.sub("", line)):
                target = clean_target(raw_target)
                if target is None or target in seen_targets:
                    continue
                seen_targets.add(target)
                resolved = (root / target).resolve()
                try:
                    target_rel = resolved.relative_to(root.resolve()).as_posix()
                except ValueError:
                    continue
                if resolved.is_file():
                    referenced_by[target_rel].append(
                        {"source": rel.as_posix(), "line": line_number}
                    )
    return dict(referenced_by), broken


def collect_duplicate_paragraphs(root: Path, files: list[Path]) -> list[dict[str, object]]:
    occurrences: dict[str, list[dict[str, object]]] = defaultdict(list)
    for rel in files:
        if rel.suffix.lower() != ".md":
            continue
        text = read_text(root / rel)
        if text is None:
            continue
        paragraphs: list[tuple[int, list[str]]] = []
        current: list[str] = []
        start = 1
        for line_number, line in enumerate(text.splitlines() + [""], 1):
            if line.strip():
                if not current:
                    start = line_number
                current.append(line.strip())
            elif current:
                paragraphs.append((start, current))
                current = []
        for line_number, lines in paragraphs:
            normalized = re.sub(r"\s+", " ", " ".join(lines)).strip()
            if len(normalized) >= 40 and not normalized.startswith("---"):
                occurrences[normalized].append(
                    {"file": rel.as_posix(), "line": line_number}
                )

    return [
        {"text": text, "occurrences": found}
        for text, found in sorted(occurrences.items())
        if len(found) > 1
    ]


def analyze(root: Path) -> dict[str, object]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    files = relative_files(root)
    referenced_by, broken = collect_references(root, files)
    unreferenced = [
        rel.as_posix()
        for rel in files
        if rel.as_posix() != "SKILL.md" and rel.as_posix() not in referenced_by
    ]
    return {
        "root": str(root),
        "files": [rel.as_posix() for rel in files],
        "referenced_by": referenced_by,
        "unreferenced_candidates": unreferenced,
        "broken_references": broken,
        "duplicate_paragraph_candidates": collect_duplicate_paragraphs(root, files),
    }


def render_markdown(report: dict[str, object]) -> str:
    lines = [f"# Skill inventory: {report['root']}", "", "## Files", ""]
    files = report["files"]
    lines.extend(f"- `{path}`" for path in files)

    lines.extend(["", "## References", ""])
    referenced_by = report["referenced_by"]
    if referenced_by:
        for target, callers in referenced_by.items():
            sources = ", ".join(
                f"`{item['source']}:{item['line']}`" for item in callers
            )
            lines.append(f"- `{target}` <- {sources}")
    else:
        lines.append("- None")

    sections = [
        ("Unreferenced candidates", "unreferenced_candidates"),
        ("Broken references", "broken_references"),
        ("Duplicate paragraph candidates", "duplicate_paragraph_candidates"),
    ]
    for title, key in sections:
        lines.extend(["", f"## {title}", ""])
        items = report[key]
        if not items:
            lines.append("- None")
        elif key == "unreferenced_candidates":
            lines.extend(f"- `{item}`" for item in items)
        elif key == "broken_references":
            lines.extend(
                f"- `{item['source']}:{item['line']}` -> `{item['target']}` ({item['reason']})"
                for item in items
            )
        else:
            for item in items:
                places = ", ".join(
                    f"`{found['file']}:{found['line']}`"
                    for found in item["occurrences"]
                )
                preview = item["text"][:120]
                lines.append(f"- {places}: {preview}")
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", type=Path, help="path to the skill directory")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()
    try:
        report = analyze(args.skill)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
