"""
Read-only start-of-session check for CivSync.

Usage (from the project root):  python tools/context_check.py

It never changes files, never fetches or pushes, and never runs other commands
than read-only git queries. It prints:
  - the current branch and commit
  - uncommitted changes (code and docs separately)
  - whether docs/STATE.md is older than the develop branch
  - which setup commands the new commits need (migrate, pip, npm, seed_demo)
Run "git fetch" yourself first if you want it to see the newest GitHub state.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "docs" / "STATE.md"


def git(*args):
    try:
        out = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        )
        return out.stdout.rstrip()  # keep leading spaces, git status uses them
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def recorded_commit():
    if not STATE.exists():
        return None
    match = re.search(r"Recorded develop commit\s*\|\s*([0-9a-f]{7,40})", STATE.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def hints(paths):
    found = []
    if any("/migrations/" in p for p in paths):
        found.append("python manage.py migrate        (new or changed migrations)")
    if any(p.endswith("requirements.txt") for p in paths):
        found.append("pip install -r requirements.txt (backend packages changed)")
    if any(p.endswith(("package.json", "package-lock.json")) for p in paths):
        found.append("npm install                     (frontend packages changed)")
    if any(p.endswith("demo_data.json") for p in paths):
        found.append("python manage.py seed_demo      (demo data changed)")
    return found


def main():
    if git("rev-parse", "--is-inside-work-tree") != "true":
        print("Not inside the CivSync Git folder. Open the project root and try again.")
        return 1

    branch = git("branch", "--show-current") or "(detached)"
    head = git("rev-parse", "--short", "HEAD")
    develop = git("rev-parse", "--short", "origin/develop") or git("rev-parse", "--short", "develop")
    print(f"Branch: {branch}   Commit: {head}   develop: {develop or 'unknown'}")

    status = git("status", "--porcelain") or ""
    changed = [line[3:] for line in status.splitlines() if line.strip()]
    code = [p for p in changed if not p.startswith("docs/")]
    docs = [p for p in changed if p.startswith("docs/")]
    print(f"\nUncommitted code changes: {len(code)}")
    for p in code[:30]:
        print(f"  {p}")
    print(f"Uncommitted doc changes: {len(docs)}")
    for p in docs[:15]:
        print(f"  {p}")
    if code:
        print("  -> Keep these. Never discard uncommitted work without the owner's OK.")

    rec = recorded_commit()
    print(f"\ndocs/STATE.md records develop at: {rec or 'not found'}")
    if rec and develop and not develop.startswith(rec[:7]) and not rec.startswith(develop[:7]):
        new = git("log", "--oneline", f"{rec}..{develop}")
        files = (git("diff", "--name-only", rec, develop) or "").splitlines()
        if new is None:
            print("  The recorded commit is not in this clone. Run: git fetch")
        elif new and all(p.startswith(("docs/", "tools/")) for p in files):
            print("  STATE.md matches develop (only docs or tools changed since then).")
        else:
            lines = new.splitlines()
            print(f"  STATE.md is OUT OF DATE: develop has {len(lines)} newer commit(s):")
            for line in lines[:15]:
                print(f"    {line}")
            needed = hints(files)
            if needed:
                print("  After pulling develop, run:")
                for h in needed:
                    print(f"    {h}")
            print("  Update docs/STATE.md and docs/TASKS.md to match.")
    elif rec:
        print("  STATE.md matches develop.")

    print("\nNext: read docs/STATE.md, your docs/team/<name>.md and docs/TASKS.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
