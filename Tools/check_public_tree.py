"""Check that the public tree has no PII and no tracked Bungie-derived art.

Run from the repo root: python Tools/check_public_tree.py

Personal patterns (your real name, email handle, machine name, ...) are NOT kept in
this tracked file -- that would publish the very thing we are scanning for. Put them,
one regex per line, in the gitignored file `Tools/pii_patterns.local.txt`, or pass
them in the `M1_PII_PATTERNS` environment variable (separated by `;`).

Exit codes:
  0 - clean
  1 - PII found
  2 - Bungie-derived art still tracked
  3 - both
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL_PATTERNS_FILE = ROOT / "Tools" / "pii_patterns.local.txt"

# Generic patterns that are safe to publish.
GENERIC_PII_PATTERNS = [
    r"C:\\Users\\(?!<User>|Public|\.\.\.)",  # a real Windows home path
    r"@gmail\.",
    r"@outlook\.",
    r"@hotmail\.",
]

# Text files scanned in the working tree.
TEXT_EXTENSIONS = {".md", ".txt", ".py", ".ps1", ".iss", ".ini", ".json",
                   ".h", ".cpp", ".hpp", ".cs", ".yml", ".yaml"}

# Working-tree directories that are never published (gitignored output / local data).
SKIP_DIRS = {".git", ".venv", "venv", ".vs", ".vscode", "build", "dist", "Build",
             "Binaries", "Intermediate", "Saved", "DerivedDataCache", "Reference",
             "M1SOURCE", "M2SOURCE", "MISOURCE", "__pycache__"}

# Known Bungie-derived paths that should NOT be tracked in a public repo.
BUNGIE_TRACKED_PATHS = [
    "M1UE5/Content/UI/Chapters/T_chapter_00.uasset",
    "M1UE5/Content/UI/Chapters/T_chapter_03.uasset",
    "M1UE5/Content/UI/Chapters/T_chapter_10.uasset",
    "M1UE5/Content/UI/Chapters/T_chapter_12.uasset",
    "M1UE5/Content/UI/Chapters/T_chapter_16.uasset",
    "M1UE5/Content/UI/Chapters/T_chapter_24.uasset",
    "M1UE5/Content/UI/HUD/T_hud_bezel.uasset",
    "M1UE5/Content/UI/Menu/T_menu_main.uasset",
]

# Path fragments that must never appear in the tracked file list.
BUNGIE_PATH_FRAGMENTS = ["M1SOURCE/", "M2SOURCE/", "MISOURCE/", "M1UE5/Reference/",
                         ".shps", ".phys", ".sndz", ".scen"]


def git(*args: str) -> str:
    """Run git in the repo root and return stdout ('' on failure)."""
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", check=False)
        return r.stdout
    except OSError:
        return ""


def personal_patterns() -> list[str]:
    pats = []
    if LOCAL_PATTERNS_FILE.is_file():
        for line in LOCAL_PATTERNS_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                pats.append(line)
    env = os.environ.get("M1_PII_PATTERNS", "")
    pats += [p for p in env.split(";") if p.strip()]
    return pats


def iter_text_files():
    """Tracked files plus untracked-but-not-ignored ones: what a commit could publish."""
    listed = git("ls-files", "--cached", "--others", "--exclude-standard").splitlines()
    for rel in listed:
        f = ROOT / rel
        if any(part in SKIP_DIRS for part in Path(rel).parts[:-1]):
            continue
        if f == LOCAL_PATTERNS_FILE or not f.is_file():
            continue
        if f.suffix.lower() in TEXT_EXTENSIONS:
            yield f


def check_pii():
    """Scan the working tree (and, for personal patterns, git history) for PII."""
    issues = []
    personal = personal_patterns()
    patterns = GENERIC_PII_PATTERNS + personal
    if not personal:
        print("note: no personal patterns configured "
              f"({LOCAL_PATTERNS_FILE.relative_to(ROOT)} / M1_PII_PATTERNS); "
              "only generic patterns are checked.")

    for f in iter_text_files():
        try:
            content = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for pattern in patterns:
            if re.search(pattern, content, re.IGNORECASE):
                issues.append(f"PII pattern '{pattern}' in {f.relative_to(ROOT)}")
                break

    # History: commit metadata/messages and added/removed lines, all refs.
    for pattern in personal:
        if git("log", "--all", "--format=%H", "-i", f"--grep={pattern}").strip():
            issues.append(f"personal pattern '{pattern}' found in commit messages")
        if git("log", "--all", "--format=%H", "-i", f"-G{pattern}").strip():
            issues.append(f"personal pattern '{pattern}' found in committed file history")
    return issues


def check_bungie_art():
    """Check that no Bungie-derived art/data is tracked in git."""
    issues = []
    tracked = git("ls-files").splitlines()
    tracked_set = set(tracked)
    for path in BUNGIE_TRACKED_PATHS:
        if path in tracked_set:
            issues.append(f"Tracked Bungie-derived art: {path}")
    for frag in BUNGIE_PATH_FRAGMENTS:
        hits = [t for t in tracked if frag in t]
        if hits:
            issues.append(f"Tracked path matching '{frag}': {hits[0]}"
                          + (f" (+{len(hits) - 1} more)" if len(hits) > 1 else ""))
    return issues


def main():
    pii_issues = check_pii()
    bungie_issues = check_bungie_art()

    exit_code = 0
    if pii_issues:
        exit_code |= 1
    if bungie_issues:
        exit_code |= 2

    if exit_code == 0:
        print("PASS - no PII or tracked Bungie-derived art found.")
        return 0

    if exit_code & 1:
        print("PII issues found:")
        for issue in pii_issues:
            print(f"  - {issue}")
    if exit_code & 2:
        print("Bungie-derived art issues found:")
        for issue in bungie_issues:
            print(f"  - {issue}")

    print("\nRecommendations:")
    if exit_code & 1:
        print("- Remove PII from file content (use C:\\Users\\<User> in docs)")
        print("- History hits need a history rewrite (git filter-repo) to remove")
    if exit_code & 2:
        print("- Remove Bungie-derived files from git tracking (git rm --cached)")
        print("- Add .gitignore patterns for generated content")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
