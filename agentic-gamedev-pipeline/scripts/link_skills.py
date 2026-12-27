#!/usr/bin/env python3
"""Check user skill links. With --apply, add only missing links to this checkout."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

SOURCE = Path(__file__).resolve().parents[1] / "skills"


def inventory(source, destination):
    skills = sorted(source.glob("gamedev-*"))
    if not skills:
        raise ValueError(f"No skills under {source}")
    for folder in skills:
        if not (folder / "SKILL.md").is_file() or not (folder / "agents/openai.yaml").is_file():
            raise ValueError(f"Incomplete skill: {folder}")
        target = destination / folder.name
        if not os.path.lexists(target):
            state = "missing"
        elif target.is_dir() and target.samefile(folder):
            state = "linked"
        else:
            state = "conflict"
        yield folder, target, state


def link(folder, target):
    if os.name == "nt":
        # Pass paths as data. A local junction needs no symlink privilege.
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "$ErrorActionPreference='Stop'; "
                        "New-Item -ItemType Junction -Path $env:SKILL_LINK -Target $env:SKILL_SOURCE | Out-Null"],
                       env=dict(os.environ, SKILL_LINK=str(target), SKILL_SOURCE=str(folder)), check=True)
    else:
        target.symlink_to(folder, target_is_directory=True)


def sync(source, destination, apply=False):
    source, destination = source.resolve(strict=True), destination.resolve()
    if destination == source or source in destination.parents:
        raise ValueError("Choose a destination outside the source skill tree")
    entries = list(inventory(source, destination))
    if apply and not any(state == "conflict" for _, _, state in entries):
        destination.mkdir(parents=True, exist_ok=True)
        for folder, target, state in entries:
            if state == "missing":
                link(folder, target)
        entries = list(inventory(source, destination))
    return {folder.name: state for folder, _, state in entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills")
    parser.add_argument("--apply", action="store_true", help="create missing links only")
    args = parser.parse_args()
    try:
        states = sync(SOURCE, args.dest, args.apply)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    for name, state in states.items():
        print(state, name)
    return 0 if all(value == "linked" for value in states.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
