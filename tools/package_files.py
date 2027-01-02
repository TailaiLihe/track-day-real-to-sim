# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Shared reader for the explicit release list. No repository discovery or downloads."""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "MANIFEST.sha256"
SKILLS = ("replay-track-lap", "refine-blender-vehicle", "build-blender-circuit")
TEXT = {".py", ".md", ".txt", ".html", ".csv", ".css", ".js", ".json", ".svg",
        ".in", ".yaml", ".sha256"}
MEDIA = {".jpg", ".png", ".webp", ".wav", ".mp4"}
SPECIAL = {"LICENSE", ".gitignore", ".gitattributes", ".nojekyll"}
SAFE = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
GALLERY_STILL = re.compile(r"web/stills/(?:ls|so)-[0-9]{4}-(?:real|(?:front|rig)-(?:clay|render))\.webp")
ALLOWED_MEDIA = {
    "web/cyberbrain-stacked-3-black.png", "web/cyberbrain-stacked-3-white.png",
    "web/motion/vp.mp4", "web/motion/carousel.mp4",
    "web/practice.jpg", "skills/replay-track-lap/assets/practice.mp4"
}


def plain(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise ValueError("Links are not release files: " + str(path))
    return path


def check_name(name):
    rel = PurePosixPath(name)
    if (not SAFE.fullmatch(name) or name == MANIFEST or not rel.parts or
            rel.as_posix() != name or rel.is_absolute() or ".." in rel.parts or
            any(p.startswith(".") and p not in SPECIAL for p in rel.parts) or
            any(p.endswith(".") for p in rel.parts) or "__pycache__" in rel.parts or
            (rel.suffix not in TEXT | MEDIA and rel.name not in SPECIAL)):
        raise ValueError("Unexpected path: " + name)
    if rel.parts[0] == "skills" and (len(rel.parts) < 3 or rel.parts[1] not in SKILLS):
        raise ValueError("Unexpected skill: " + name)
    if rel.suffix in MEDIA and name not in ALLOWED_MEDIA and not GALLERY_STILL.fullmatch(name):
        if rel.suffix == ".mp4" or (rel.suffix == ".wav" and
                not name.startswith("skills/replay-track-lap/assets/ear/")):
            raise ValueError("Unexpected recording: " + name)
        if not any(name.startswith("skills/" + s + "/assets/") for s in SKILLS):
            raise ValueError("Unexpected media path: " + name)
    return rel


def read_manifest():
    path = plain(ROOT / MANIFEST)
    raw = path.read_bytes()
    table = {}
    folded = set()
    for line in raw.decode("ascii").splitlines():
        digest, delim, name = line.partition("  ")
        if not delim or not re.fullmatch("[0-9a-f]{64}", digest) or name.lower() in folded:
            raise ValueError("Invalid or duplicate entry in " + MANIFEST)
        check_name(name)
        folded.add(name.lower())
        table[name] = digest
    for skill in SKILLS:
        for leaf in ("SKILL.md", "agents/openai.yaml", "README.md", "index.html", "LICENSE", "NOTICE.md"):
            if "skills/" + skill + "/" + leaf not in table:
                raise ValueError("Incomplete manifest for " + skill)
    return table


def local_bytes(name, digest=None):
    rel = check_name(name)
    path = ROOT
    for part in rel.parts:
        path = plain(path / part)
    if not path.is_file() or path.resolve() != path:
        raise ValueError("Expected a regular file: " + name)
    data = path.read_bytes()
    if digest and sha256(data).hexdigest() != digest:
        raise ValueError("SHA-256 mismatch: " + name)
    return data
