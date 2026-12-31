#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Preview or copy selected skills. Standard library only. No network access."""

import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from package_files import ROOT, SKILLS, local_bytes, plain, read_manifest


def install(args):
    skills = tuple(dict.fromkeys(args.only or SKILLS))
    dest = args.dest.expanduser().resolve()
    if dest.is_relative_to(ROOT):
        raise ValueError("Install in a personal or separate project directory outside this release.")
    paths = [dest / s for s in skills]
    for path in paths:
        if plain(path).exists():
            raise ValueError("Already exists. Nothing was copied: " + str(path))
    table = read_manifest()
    # Verify every requested byte before creating even the first destination directory.
    copies = {}
    for skill in skills:
        prefix = "skills/" + skill + "/"
        files = {name[len(prefix):]: local_bytes(name, h)
                 for name, h in table.items() if name.startswith(prefix)}
        copies[skill] = files
        print(f"{skill} ({len(files)} files) -> {dest / skill}")
    if not args.apply:
        print("Preview only. Add --apply to install.")
        return
    dest.mkdir(parents=True, exist_ok=True)
    for path in paths:
        path.mkdir(exist_ok=False)
    for skill, items in copies.items():
        for name, data in items.items():
            path = dest / skill / name
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as f:
                f.write(data)
            if path.read_bytes() != data:
                raise ValueError("Copied file failed verification: " + str(path))
    print("Installed and verified. Open a new Codex session.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills",
                   help="Skill directory outside this checkout (default: ~/.agents/skills)")
    p.add_argument("--only", choices=SKILLS, action="append", help="Repeat to select multiple skills")
    p.add_argument("--apply", action="store_true", help="Copy files after all preflight checks")
    try:
        install(p.parse_args())
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
