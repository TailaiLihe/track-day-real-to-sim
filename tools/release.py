#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Audit the curated tree and optionally make a deterministic ZIP. No uploads."""

import argparse
import base64
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

sys.dont_write_bytecode = True
from package_files import MANIFEST, MEDIA, ROOT, SKILLS, local_bytes, plain, read_manifest
from build_demo_data import build
from build_gallery import check_gallery

PROJECT = "track-day-real-to-sim"
SKIP_DIRS = {".venv", "__pycache__", ".pytest_cache"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}
ZIP_HREF = re.compile(rb"data:application/zip;base64,([A-Za-z0-9+/=]+)")
# Fail on common private absolute locations and credentials. The manifest limits files.
# These are examples of detectable text, not a substitute for reviewing every new asset.
FORBIDDEN = re.compile(
    r"(?i)/(?:Users|Volumes|private|home|tmp)/|[A-Z]:[\\/]Users[\\/]|"
    r"file:/{3}|codex[-]clipboard|\b(?:ssh|sftp)://|"
    r"\b(?:ghp|github_pat|sk)[_-][a-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
MD_LINK = re.compile(r"!?\[[^\]\n]*\]\((?:<([^>]+)>|([^\s)]+))(?:\s+\"[^\"]*\")?\)")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" and value:
                self.ids.add(value)
            if key in ("href", "src", "poster") and value:
                self.urls.append(value)


def present(directory=ROOT):
    for path in directory.iterdir():
        name = path.relative_to(ROOT).as_posix()
        if path.name in SKIP_FILES or (path.name == ".git" and directory == ROOT):
            continue
        plain(path)
        if path.is_dir():
            if path.name not in SKIP_DIRS:
                yield from present(path)
        elif name != MANIFEST:
            yield name


def check_embedded(files):
    base = "skills/replay-track-lap/"
    bundles = [(name, blob) for name, data in files.items() if name.endswith(".html")
               for blob in ZIP_HREF.findall(data)]
    expected = {base + "index.html", base + "index.zh-CN.html"}
    if len(bundles) != 2 or {name for name, _ in bundles} != expected:
        raise ValueError("Expected one exercise download in each replay manual.")
    if bundles[0][1] != bundles[1][1]:
        raise ValueError("The two replay manuals must distribute the same exercise.")
    allowed = {"assets/try-shots.json", "assets/clay-map.json", "assets/flight-insert.json", "LICENSE"}
    allowed.update(name[len(base):] for name in files if name.startswith(base + "scripts/") and
                   name.endswith(".py") and not name.endswith("build_guide.py"))
    with ZipFile(io.BytesIO(base64.b64decode(bundles[0][1], validate=True))) as z:
        if sorted(z.namelist()) != sorted("replay-lab/" + name for name in allowed):
            raise ValueError("Exercise ZIP has missing, duplicate or unexpected entries.")
        for name in allowed:
            info = z.getinfo("replay-lab/" + name)
            data = files[base + name]
            if (info.file_size != len(data) or (info.external_attr >> 16) != 0o100644 or
                    z.read(info) != data):
                raise ValueError("Stale or unsafe exercise file: " + name)
    print("OK · embedded ZIP matches", len(allowed), "reviewed files")


def check_content(files):
    linked = []
    ids = {}
    for name, data in files.items():
        if FORBIDDEN.search(name) or FORBIDDEN.search(data.decode("latin-1")):
            raise ValueError("Review private text or metadata in " + name)
        ext = PurePosixPath(name).suffix
        if ext in MEDIA:
            continue
        txt = data.decode("utf-8")
        if ext == ".py":
            compile(txt, name, "exec")
        if ext == ".json":
            json.loads(txt)
        canonical = name.replace(".zh-CN.", ".")
        if ext == ".html" and canonical != "skills/replay-track-lap/assets/guide-source/template.html":
            # Validate link targets in built handbooks, not in the unexpanded template.
            page = Links()
            page.feed(txt)
            ids[name] = page.ids
            if canonical == "skills/refine-blender-vehicle/index.html":
                # The vehicle reader opens article-NAME in a dialog at #doc-NAME.
                ids[name] = page.ids | {"doc-" + n[8:] for n in page.ids if n.startswith("article-")}
            if canonical == "skills/build-blender-circuit/index.html":
                book = json.loads(txt.split('<script type="application/json" id="book">', 1)[1].split("</script>", 1)[0])
                ids[name].update(book["docs"])
                ids[name].update(("home", "gallery", "tools", "contents", "license"))
                linked.extend((name, im[0]) for im in book["images"].values())
            linked.extend((name, url) for url in page.urls)
        if ext == ".md":
            prose = re.sub(r"(?ms)^\x60\x60\x60[^\n]*\n.*?^\x60\x60\x60\s*$", "", txt)
            linked.extend((name, m[1] or m[2]) for m in MD_LINK.finditer(prose))
    bad = []
    for name, url in linked:
        if url.startswith(("https:", "http:", "mailto:", "data:")):
            continue
        frag = urlsplit(url)
        target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(frag.path))) if frag.path else name
        if frag.scheme or frag.netloc or target not in files and not any(k.startswith(target + "/") for k in files):
            bad.append(name + " -> " + url[:100])
        elif frag.fragment and target in ids and unquote(frag.fragment) not in ids[target]:
            bad.append(name + " -> " + url[:100])
    if bad:
        raise ValueError("Broken links:\n" + "\n".join(bad[:32]))
    for skill in SKILLS:
        path = "skills/" + skill
        for suffix in ("", ".zh-CN"):
            instructions = files[path + "/SKILL" + suffix + ".md"].decode("utf-8")
            if "\nname: " + skill + "\n" not in instructions:
                raise ValueError("Skill and folder names differ: " + path)
            prompt = files[path + "/agents/openai" + suffix + ".yaml"].decode("utf-8")
            if "$" + skill not in prompt:
                raise ValueError("Check default prompt for " + skill + suffix)
    if files["web/practice.js"] != build().encode("utf-8"):
        raise ValueError("Run python tools/build_demo_data.py and inspect the new preview.")
    check_gallery(files)
    print("OK · interactive gallery, still list and bilingual contact sheets")
    print("OK · local links, skill names, JSON, Python and 288 synchronized frames")
    check_embedded(files)


def audit(refresh=False):
    table = read_manifest()
    extras = set(present()) - set(table)
    if extras:
        raise ValueError("Not on the reviewed list:\n" + "\n".join(sorted(extras)[:30]))
    files = {name: local_bytes(name, None if refresh else table[name]) for name in sorted(table)}
    manifest = "".join(f"{sha256(data).hexdigest()}  {n}\n" for n, data in files.items()).encode("ascii")
    files[MANIFEST] = manifest
    check_content(files)
    if refresh:
        plain(ROOT / MANIFEST).write_bytes(manifest)
    elif (ROOT / MANIFEST).read_bytes() != manifest:
        raise ValueError("Manifest is not in canonical order.")
    print("OK ·", len(files), "files including manifest,", sum(map(len, files.values())), "bytes")
    return files


def make_zip(files, path):
    path = plain(path.expanduser()).resolve()
    side = path.with_suffix(".zip.sha256")
    if path.is_relative_to(ROOT) or path.suffix != ".zip" or path.exists() or plain(side).exists():
        raise ValueError("Choose a new .zip path outside this checkout. Never overwrite a release.")
    with ZipFile(path, "x") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(PROJECT + "/" + name, (2026, 12, 30, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            media = PurePosixPath(name).suffix in {".mp4", ".jpg", ".png", ".webp"}
            z.writestr(info, data, compress_type=ZIP_STORED if media else ZIP_DEFLATED,
                       compresslevel=None if media else 9)
    with ZipFile(path) as z:
        if z.namelist() != [PROJECT + "/" + name for name in sorted(files)]:
            raise ValueError("ZIP file list mismatch")
        for name, data in files.items():
            if z.read(PROJECT + "/" + name) != data:
                raise ValueError("ZIP content mismatch: " + name)
    digest = sha256(path.read_bytes()).hexdigest()
    with side.open("xb") as f:
        f.write(f"{digest}  {path.name}\n".encode("utf-8"))
    print(path, "\nSHA-256", digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--zip", metavar="OUTPUT", type=Path, help="Verify first. Never include unlisted files.")
    mode.add_argument("--refresh", action="store_true", help="Rehash only listed files after manual review.")
    args = parser.parse_args()
    try:
        files = audit(refresh=args.refresh)
        if args.zip:
            make_zip(files, args.zip)
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
