"""Run offline from any directory with python -B check.py."""
import csv
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
HEADERS = {'prompt_log.csv': 'number tool full_prompt purpose output_summary '
                   'problem_found change_made',
 'sources.csv': 'title publisher date url primary authority recency evidence '
                'bias claim_supported'}
PAGES = ['README.md',
 'brief_outline.md',
 'corrections_log.md',
 'peer_review/README.md',
 'presentation/README.md',
 'presentation/outline.md',
 'submission_checklist.md']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.reader(stream, strict=True))
    require(data and data[0] == HEADERS[name].split(), f"Check columns in {name}")
    for i, row in enumerate(data[1:], 2):
        require(len(row) == len(data[0]), f"Check {name} row {i}")
    return data[1:]


def check_files():
    for name in PAGES:
        require((ROOT / name).read_text(encoding="utf-8").strip(), f"Empty page: {name}")
    for name in HEADERS:
        rows(name)
    links = 0
    for p in ROOT.rglob("*"):
        parts = {part.lower() for part in p.relative_to(ROOT).parts}
        if parts & {".git", "__pycache__", ".venv"}:
            continue
        require(not p.is_symlink(), "Check for unexpected symbolic links")
        require(not parts & {"private", "submissions"}, "Move private drafts outside this repository")
        if not p.is_file():
            continue
        require(not p.name.lower().startswith((".env", "a1_", "a2_")) and
                p.suffix.lower() not in {".pem", ".key", ".p12", ".xlsx", ".xlsm"},
                "Remove private files before publication")
        if p.suffix.lower() not in {".md", ".csv", ".py", ".txt", ".yml", ".json", ".yaml"}:
            continue
        content = p.read_text(encoding="utf-8")
        require(not re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|(?:github_pat_|ghp_|sk-)[\w-]{18,}", content),
                f"Check possible private information in {p.name}")
        if p.suffix != ".md":
            continue
        for target in re.findall(r"\]\(([^)]+)\)", content):
            url = urlsplit(target)
            if url.scheme or not url.path:
                continue
            dest = (p.parent / unquote(url.path)).resolve()
            if dest.is_dir():
                dest = dest / "README.md"
            require(dest.is_relative_to(ROOT) and dest.is_file(), f"Broken link in {p.name}")
            links += 1
    print(f"Validated {len(HEADERS)} CSV layouts and {links} local links.")


def check_day():
    prompts = rows("prompt_log.csv")
    ids = [row[0].strip() for row in prompts]
    require(len(ids) == len(set(ids)) and all(ids), "Each prompt needs a unique number")
    sources = rows("sources.csv")
    for i, row in enumerate(sources, 2):
        if row[3].strip():
            url = urlsplit(row[3].strip())
            require(url.scheme == "https" and url.hostname and not url.username and not url.password,
                    f"Check source URL on row {i}")
    print(f"{len(prompts)} prompt rows and {len(sources)} source rows. Check submission criteria manually.")

if __name__ == "__main__":
    check_files()
    check_day()
