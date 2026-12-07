#!/usr/bin/env python3
"""Validate the minecraft-mod-ship skill repository.

Checks, with the Python standard library only:
  * required repository files exist
  * SKILL.md has valid frontmatter (`name`, `description`)
  * `name` matches the repository directory
  * every relative Markdown link resolves
  * every Markdown file has balanced code fences
  * no merge-conflict markers
  * no obvious secrets (GitHub/Slack/AWS tokens, private keys)
  * every file in references/ is mentioned by SKILL.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCES = ROOT / "references"
REQUIRED = ["SKILL.md", "README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md"]

errors: list[str] = []


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Parse the small YAML subset used by SKILL.md (scalars + block scalars)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None

    data: dict[str, str] = {}
    index = 1
    while index < end:
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            return None
        key, value = match.group(1), match.group(2).strip()
        if value in {">-", ">", "|", "|-", "|+"}:
            block: list[str] = []
            index += 1
            while index < end and (lines[index].startswith((" ", "\t")) or not lines[index].strip()):
                block.append(lines[index].strip())
                index += 1
            data[key] = " ".join(part for part in block if part)
        else:
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            data[key] = value
            index += 1
    return data


def check_links(markdown: Path) -> None:
    text = read(markdown)
    for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", text):
        target = match.group(1).strip()
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = target.split("#", 1)[0].strip()
        if not target:
            continue
        if not (markdown.parent / target).exists():
            errors.append(f"{markdown.relative_to(ROOT)}: broken link -> {target}")


def check_fences(markdown: Path) -> None:
    text = read(markdown)
    fences = len(re.findall(r"^```", text, re.MULTILINE))
    if fences % 2:
        errors.append(f"{markdown.relative_to(ROOT)}: unbalanced code fences ({fences})")


def check_conflicts_and_secrets(markdown: Path) -> None:
    text = read(markdown)
    for marker in ("<<<<<<<", "=======", ">>>>>>>"):
        if any(line.startswith(marker) for line in text.splitlines()):
            errors.append(f"{markdown.relative_to(ROOT)}: merge-conflict marker {marker}")

    secret_patterns = {
        "GitHub PAT": r"ghp_[A-Za-z0-9]{20,}",
        "GitHub fine-grained PAT": r"github_pat_[A-Za-z0-9_]{20,}",
        "AWS access key": r"AKIA[0-9A-Z]{16}",
        "Slack token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
        "private key": r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----",
    }
    for label, pattern in secret_patterns.items():
        if re.search(pattern, text):
            errors.append(f"{markdown.relative_to(ROOT)}: possible {label}")


def check_content_policy(markdown: Path) -> None:
    """Enforce the repository's current scope: English text, mod publishing only."""
    text = read(markdown)
    forbidden = {
        "CJK text": r"[\u4e00-\u9fff]",
        "project-specific reference (AlloyForge)": r"alloyforge",
        "removed media/tutorial stage": r"\b(?:video|tutorial)\b|_pdf_build|\bpdf\b|ffmpeg|ffprobe|tapnow",
        "obsolete P13 stage": r"\bP13\b",
    }
    for label, pattern in forbidden.items():
        if re.search(pattern, text, re.IGNORECASE):
            errors.append(f"{markdown.relative_to(ROOT)}: content policy: {label}")


def main() -> int:
    for name in REQUIRED:
        if not (ROOT / name).is_file():
            errors.append(f"missing required file: {name}")
    if not REFERENCES.is_dir():
        errors.append("missing required directory: references/")

    skill = ROOT / "SKILL.md"
    if skill.is_file():
        frontmatter = parse_frontmatter(read(skill))
        if frontmatter is None:
            errors.append("SKILL.md: missing or invalid frontmatter")
        else:
            name = frontmatter.get("name", "")
            description = frontmatter.get("description", "")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
                errors.append(f"SKILL.md: invalid name {name!r}")
            if name != ROOT.name:
                errors.append(f"SKILL.md: name {name!r} != directory {ROOT.name!r}")
            if not 1 <= len(description) <= 1024:
                errors.append(f"SKILL.md: description length {len(description)} not in 1..1024")

    markdown_files = [
        ROOT / "SKILL.md",
        ROOT / "README.md",
        ROOT / "CHANGELOG.md",
        ROOT / "CONTRIBUTING.md",
    ]
    if REFERENCES.is_dir():
        markdown_files.extend(sorted(REFERENCES.glob("*.md")))

    for markdown in markdown_files:
        if not markdown.is_file():
            continue
        check_links(markdown)
        check_fences(markdown)
        check_conflicts_and_secrets(markdown)
        check_content_policy(markdown)

    if skill.is_file() and REFERENCES.is_dir():
        skill_text = read(skill)
        for reference in sorted(REFERENCES.glob("*.md")):
            if reference.name not in skill_text:
                errors.append(f"SKILL.md does not mention references/{reference.name}")

    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"  - {error}")
        return 1

    reference_count = len(list(REFERENCES.glob("*.md"))) if REFERENCES.is_dir() else 0
    print(f"OK: {len(markdown_files)} markdown files, {reference_count} references, 0 issues")
    return 0


if __name__ == "__main__":
    sys.exit(main())
