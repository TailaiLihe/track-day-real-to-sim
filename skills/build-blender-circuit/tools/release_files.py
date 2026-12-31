# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Explicit release inventory shared by the HTML and ZIP builders."""
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct

ROOT = Path(__file__).resolve().parents[1]
NAME = 'build-blender-circuit'
REFERENCES = ('air asphalt audit buildings capture curbs cycles landscape pose registration '
              'release review route vehicle workshop').split()
SCRIPTS = ('audit_scene circuit corner_lab evidence fit_grid review_board road_check solve_camera').split()
TABLES = ('issues renders review sections_by_id shots sources stations').split()
LAB = 'corner-clay corner-color multi tooth verge-open verge-closed wide'.split()
CASES = (
    'air-new air-old asphalt-new asphalt-old cones-new cones-old cones-ref contact-clay '
    'contact-color crest fork-wide fork grass-new grass-old hill-new hill-old hood-clay '
    'hood-color island-new island-old laguna-clay laguna-color line-taper pit-new pit-old '
    'ridge-after ridge-before ridge-grey ridge-sun roadside sonoma-clay sonoma-color '
    'stand-new stand-old sun-clean sun-front sun-side surface-final surface-weather '
    'teeth-laguna teeth-sonoma track-clay track-new track-old yellow-low yellow-new '
    'yellow-old yellow-ref'
).split()
TESTS = 'circuit evidence fit_grid release review_board road_check solve_camera'.split()
ATTACHMENTS = frozenset(['scripts/'+s+'.py' for s in SCRIPTS] +
                        ['assets/templates/'+s+'.csv' for s in TABLES])
PLATES = frozenset(['assets/lab/'+s+'.webp' for s in LAB] +
                   ['assets/case/'+s+'.webp' for s in CASES])
MANIFEST = 'tools/plates.sha256'
FILES = frozenset({
    'README.md', 'SKILL.md', 'LICENSE', 'NOTICE.md', 'index.html', '.gitignore',
    'agents/openai.yaml', 'assets/case/NOTICE.md', 'assets/review-demo.csv',
    'tools/build_guide.py', 'tools/check_lab.py', 'tools/pack.py', 'tools/reader.css',
    'tools/reader.html.in', 'tools/reader.js', 'tools/release_files.py', MANIFEST,
    *('references/'+s+'.md' for s in REFERENCES), *('tests/test_'+s+'.py' for s in TESTS),
    *ATTACHMENTS, *PLATES,
})

# Only reviewed text sources have localized siblings. Media and code are shared.
LOCALIZED = frozenset(n for n in FILES if
                      (n.endswith(('.md', '.yaml', '.csv')) and not n.endswith('sections_by_id.csv'))
                      or n in ('index.html', 'tools/reader.js', 'tools/reader.html.in'))


def edition(name, zh=False):
    if not zh or name not in LOCALIZED:
        return name
    stem, suffix = name.rsplit('.', 1)
    return f'{stem}.zh-CN.{suffix}'


FILES = FILES | {edition(n, True) for n in LOCALIZED} | {'tools/labels_zh.py'}

# Catch common accidental local references. Inspect the actual content as well.
SUSPECT = re.compile(
    r'/(?:Users|private|Volumes|tmp|home)/|[a-z]:[\\/]Users[\\/]|file[:][/][/]|'
    r'\bIMG[_]\d{4}|codex[-]clipboard|[a-z0-9+/_=-]{260}|'
    r'\b(?:ghp|github_pat|sk)[_-][a-z0-9_-]{20,}|'
    r'(?<![\d.])-?\d{1,2}[.]\d{5,}\s*,\s*-?\d{2,3}[.]\d{5,}(?!\d)|'
    r'[\x00-\x08\x0b\x0c\x0e-\x1f]', re.IGNORECASE,
)


def local(name, root=ROOT):
    if name not in FILES:
        raise ValueError('Not on release list: '+str(name))
    rel = PurePosixPath(name)
    if rel.is_absolute() or '..' in rel.parts or rel.as_posix() != name:
        raise ValueError('Unexpected path: '+name)
    p = root
    for part in rel.parts:
        p = p / part
        if p.is_symlink() or getattr(p, "is_junction", lambda: False)():
            raise ValueError('Refusing links: '+name)
    info = p.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('Need an independent regular file: '+name)
    return p


def read(name, root=ROOT):
    p = local(name, root)
    limit = 8_000_000 if name in PLATES else 1_000_000
    before = p.lstat()
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
    with os.fdopen(os.open(p, flags), 'rb') as f:
        now = os.fstat(f.fileno())
        if not os.path.samestat(before, now) or not 0 < now.st_size <= limit:
            raise ValueError('Check size or concurrent changes: '+name)
        data = f.read(limit+1)
    if len(data) != now.st_size:
        raise ValueError('Changed while reading: '+name)
    return data


def safe_text(name, data):
    if name in PLATES:
        raise ValueError('Unexpected image as text: '+name)
    s = data.decode('utf-8').replace('\r\n', '\n')
    if SUSPECT.search(s):
        raise ValueError('Review possible local path, token, coordinate or binary in '+name)
    return s


def text(name, root=ROOT):
    return safe_text(name, read(name, root))


def webp(data):
    """Only the three pixel encodings in this edition, no metadata/animation or tail."""
    if (len(data) < 20 or data[:4] != b'RIFF' or data[8:12] != b'WEBP'
            or struct.unpack_from('<I', data, 4)[0] + 8 != len(data)):
        raise ValueError('Invalid static WebP envelope')
    i = 12
    kinds = []
    while i < len(data):
        if i+8 > len(data):
            raise ValueError('Short chunk header')
        tag, n = struct.unpack_from('<4sI', data, i)
        end = i+8+n
        if not n or end > len(data) or (n % 2 and data[end:end+1] != b'\0'):
            raise ValueError('Invalid or truncated chunk')
        if tag == b'VP8X' and (n != 10 or data[i+8:i+12] != b'\x10\0\0\0'):
            raise ValueError('Only a static alpha extension is expected')
        kinds.append(tag)
        if len(kinds) > 3:
            raise ValueError('Unexpected chunks')
        i = end+(n % 2)
    if kinds not in ([b'VP8 '], [b'VP8L'], [b'VP8X', b'ALPH', b'VP8 ']):
        raise ValueError('Only static WebP pixels are allowed')


def reviewed_images(root=ROOT):
    """The hashes are written manually only after reviewing the decoded images."""
    rows, payload = [], {}
    for name in sorted(PLATES):
        data = read(name, root)
        webp(data)
        rows.append(sha256(data).hexdigest()+'  '+name)
        payload[name] = data
    if rows != text(MANIFEST, root).splitlines():
        raise ValueError('Image change detected. Review the image, rights and metadata.')
    return payload
