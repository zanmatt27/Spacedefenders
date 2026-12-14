"""
Builds a downloadable ZIP of the project.

    python tools/make_zip.py

Writes two files into dist/:
    space-defenders-<short git hash>.zip   one per commit, never overwritten
    space-defenders-latest.zip             always the newest build

Only tracked files are packed, so the virtual environment, saved scores and
test output never end up in the download.
"""

import os
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SKIP_DIRS = {"dist", ".git", ".venv", "venv", "__pycache__", "test-results"}


def tracked_files():
    """Ask git for the file list; fall back to walking the folder."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, check=True,
            capture_output=True).stdout.decode()
        files = [f for f in out.split("\0") if f]
        if files:
            return sorted(files)
    except (OSError, subprocess.CalledProcessError):
        pass
    files = []
    for folder, subdirs, names in os.walk(ROOT):
        subdirs[:] = [d for d in subdirs if d not in SKIP_DIRS
                      and not d.startswith(".")]
        for name in names:
            path = os.path.relpath(os.path.join(folder, name), ROOT)
            files.append(path)
    return sorted(files)


def short_hash():
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unversioned"


def build():
    files = tracked_files()
    if not files:
        sys.exit("Nothing to pack - is the project empty?")
    os.makedirs(DIST, exist_ok=True)

    stamp = short_hash()
    targets = [
        os.path.join(DIST, "space-defenders-{}.zip".format(stamp)),
        os.path.join(DIST, "space-defenders-latest.zip"),
    ]
    for target in targets:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                source = os.path.join(ROOT, name)
                if not os.path.isfile(source):
                    continue
                # keep everything inside one top-level folder when unzipped
                archive.write(source, os.path.join("space-defenders", name))

    size = os.path.getsize(targets[1]) / 1024
    print("Packed {} files ({:.0f} KB, commit {})".format(
        len(files), size, stamp))
    for target in targets:
        print("  ", os.path.relpath(target, ROOT))


if __name__ == "__main__":
    build()
