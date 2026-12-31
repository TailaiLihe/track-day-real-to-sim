#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Validate or package only reviewed tutorial files. No network or directory glob."""
import argparse
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re
import stat
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from build_guide import MEDIA, PROSE, TEXT, TRANSLATED, local, render, source

NAME = "refine-blender-vehicle"
EXTRA = {
    ".gitignore", "assets/case/NOTICE.md", "assets/guide/guide.css", "assets/guide/guide.js",
    "index.html", "tools/guide.html.in", "tools/build_guide.py", "tools/check_examples.py",
    "tools/release.py", "tools/images.sha256",
}
FILES = sorted(set(TEXT).union(PROSE, MEDIA, EXTRA, (source(p, True) for p in TRANSLATED)))
PLAIN = {".txt", ".md", ".css", ".js", ".html", ".csv", ".py", ".yaml", ".in", ".sha256"}
SUSPICIOUS = re.compile(
    r"/(?:Users|private|Volumes|tmp|home)/|[A-Z]:[\\/]Users[\\/]|file[:][/][/]|"
    r"IMG_\d{4}|codex[-]clipboard|[a-z0-9+/]{256}|data:[a-z0-9.+/;=_-]{1,90};base64,[a-z0-9+/]",
    re.IGNORECASE,
)


def check():
    blobs, hashes = {}, []
    for name in FILES:
        key = PurePosixPath(name)
        if (key.is_absolute() or ".." in key.parts or str(key) != name
                or not re.fullmatch(r"[a-zA-Z0-9_./-]+", name)):
            raise ValueError("Unexpected relative path: " + name)
        entry = local(name)
        image = name in MEDIA
        if not 0 < entry.stat().st_size <= (20_000_000 if image else 1_000_000):
            raise ValueError("Review unexpected file size: " + name)
        payload = entry.read_bytes()
        if image:
            if key.suffix not in (".jpg", ".png", ".webp"):
                raise ValueError("Unexpected illustration: " + name)
            hashes.append(sha256(payload).hexdigest()+"  "+name)
        else:
            if name not in (".gitignore", "LICENSE") and key.suffix not in PLAIN:
                raise ValueError("Unexpected attachment: " + name)
            text = payload.decode("utf-8")
            if "\0" in text or SUSPICIOUS.search(text):
                raise ValueError("Review local path, binary data or personal identifier: " + name)
        blobs[name] = payload
    if hashes != blobs["tools/images.sha256"].decode("ascii").splitlines():
        raise ValueError("An illustration changed. Review content, rights and metadata before release.")
    if render(False) != blobs["index.html"].decode("utf-8").replace("\r\n", "\n"):
        raise ValueError("Stale index.html. Run tools/build_guide.py first.")
    if render(False, True) != blobs["index.zh-CN.html"].decode("utf-8").replace("\r\n", "\n"):
        raise ValueError("Stale Chinese handbook. Run tools/build_guide.py first.")
    for rel in ("SKILL.md", "NOTICE.md", "LICENSE", "assets/case/NOTICE.md", "index.html"):
        if b"Tailai Lihe" not in blobs[rel]:
            raise ValueError("Missing credit: " + rel)
    if not any(row == "name: "+NAME for row in blobs["SKILL.md"].decode().splitlines()):
        raise ValueError("Package root does not match SKILL.md")
    print(f"Checked {len(blobs)} files, including {len(hashes)} approved illustrations.")
    return blobs


def package(out, blobs):
    if out.suffix.lower() != ".zip" or out.is_symlink() or not out.parent.is_dir():
        raise ValueError("Use a new .zip path in an existing directory")
    with ZipFile(out, "x") as archive:
        for rel, data in blobs.items():
            info = ZipInfo(NAME+"/"+rel, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(out, "r") as archive:
        if (archive.namelist() != [NAME+"/"+s for s in blobs]
                or any(archive.read(NAME+"/"+s) != raw for s, raw in blobs.items())):
            raise RuntimeError("Archive verification failed")
    print(f"{out.name}  SHA-256 {sha256(out.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="Validate without writing")
    action.add_argument("--zip", type=Path, help="Create and verify a new ZIP")
    args = parser.parse_args()
    try:
        entries = check()
        if args.zip:
            package(args.zip, entries)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
