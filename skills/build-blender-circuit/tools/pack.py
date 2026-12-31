#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Check an offline teaching kit or build a new, deterministic ZIP. No uploads."""
import argparse
import ast
import base64
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED, BadZipFile

sys.dont_write_bytecode = True
from release_files import (ATTACHMENTS, FILES, NAME, PLATES, REFERENCES, ROOT, read,
                           reviewed_images, safe_text, edition)


def inventory(root=ROOT):
    """Catch stray assets even though none can enter the file allowlist."""
    folders = {str(parent.as_posix()) for name in FILES for parent in Path(name).parents}
    def walk(path):
        for item in path.iterdir():
            name = item.relative_to(root).as_posix()
            if item.is_symlink() or getattr(item, 'is_junction', lambda: False)():
                raise ValueError('Link not allowed: '+name)
            if name == '.git' or item.name in ('.DS_Store', 'Thumbs.db', '__pycache__'):
                continue  # Never added to FILES.
            if item.is_dir() and name in folders:
                yield from walk(item)
            elif name in FILES and item.is_file():
                yield name
            else:
                raise ValueError('Move private/extra entries out of the release copy: '+name)
    found = set(walk(root))
    if found != FILES:
        raise ValueError('Missing files: '+str(sorted(FILES-found)))
    return found


def check_text(name, data):
    s = safe_text(name, data)
    if name.endswith('.py'):
        ast.parse(s, filename=name, feature_version=(3, 10))
    if name.endswith('.csv'):
        rows = list(csv.reader(io.StringIO(s), strict=True))
        if not rows or len(rows) < 2 or not all(len(row) == len(rows[0]) for row in rows):
            raise ValueError('Review table shape: '+name)
        if any(cell.lstrip().startswith(('=', '+', '@')) for row in rows for cell in row):
            raise ValueError('Review formula-like content: '+name)
    canonical = name.replace('.zh-CN.', '.')
    if canonical in ('NOTICE.md','assets/case/NOTICE.md','LICENSE','README.md','index.html'):
        if 'Tailai Lihe' not in s:
            raise ValueError('Missing credit: '+name)
    if name.endswith('.md'):
        for target in re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)', s):
            if target.startswith('https://'):
                continue
            dest = (ROOT/name).parent / target
            if not dest.is_file() or dest.resolve().relative_to(ROOT).as_posix() not in FILES:
                raise ValueError(f'Bad link in {name}: {target}')
    if canonical == 'SKILL.md':
        if not s.startswith('---\nname: '+NAME+'\ndescription: "') or '\n---\n' not in s[4:]:
            raise ValueError('Check Skill name and frontmatter')
        if any(edition('references/'+ref+'.md', canonical != name) not in s for ref in REFERENCES):
            raise ValueError('A chapter is not reachable from SKILL.md')
    if canonical == 'agents/openai.yaml' and '$'+NAME not in s:
        raise ValueError('Check Skill default prompt')


def inspect_book(page, blobs, inline=False, zh=False):
    marker = '<script type="application/json" id="book">'
    if page.count(marker) != 1:
        raise ValueError('Missing or duplicate lesson data')
    book = json.loads(page.split(marker, 1)[1].split('</script>', 1)[0])
    if (book['inline'] != inline or len(book['plates']) != 26 or
            {ch[0] for ch in book['chapters']} != set(REFERENCES) or
            book['license'] != blobs['LICENSE'].decode().replace('\r\n', '\n')):
        raise ValueError('Unrecognized reader edition')
    keys = {item[0] for plate in book['plates'] for item in plate['frames']}
    if keys != set(book['images']) or len(keys) != len(PLATES):
        raise ValueError('Unexpected figures')
    used = set()
    for key, (src, w, h, alt, folder) in book['images'].items():
        name = 'assets/'+folder+'/'+key+'.webp'
        if name not in PLATES or min(w, h) < 1 or not alt:
            raise ValueError('Check image: '+name)
        used.add(name)
        if inline:
            label, payload = src.split(',', 1)
            if label != 'data:image/webp;base64' or base64.b64decode(payload, validate=True) != blobs[name]:
                raise ValueError('Embedded image differs from reviewed copy: '+name)
        elif src != name:
            raise ValueError('Check picture path: '+name)
    if used != PLATES:
        raise ValueError('Image manifest differs')
    expected = {n:blobs[n].decode().replace('\r\n', '\n') for n in (edition(k, zh) for k in ATTACHMENTS)} if inline else {}
    if book['files'] != expected:
        raise ValueError('Check reader downloads')


def check(standalone=None):
    inventory()
    blobs = reviewed_images()
    for name in sorted(FILES-PLATES):
        data = read(name)
        check_text(name, data)
        blobs[name] = data
    from build_guide import render
    for zh in (False, True):
        name = edition('index.html', zh)
        folder = blobs[name].decode().replace('\r\n', '\n')
        if render(False, zh) != folder:
            raise ValueError(f'Stale {name}. Run tools/build_guide.py first.')
        inspect_book(folder, blobs, zh=zh)
    if standalone is not None:
        if standalone.is_symlink() or not standalone.is_file() or standalone.stat().st_size > 32_000_000:
            raise ValueError('Use a regular standalone HTML file.')
        page = standalone.read_text(encoding='utf-8')
        zh = '<html lang="zh-CN">' in page
        if render(True, zh) != page:
            raise ValueError('Standalone HTML differs from sources')
        inspect_book(page, blobs, True, zh)
        print('Verified all embedded figures and downloads in the standalone HTML.')
    print(f'Checked {len(blobs)} files. {len(PLATES)} reviewed stills, '
          f'{len(REFERENCES)} chapters, {len(ATTACHMENTS)} source downloads.')
    return blobs


def archive(dest, blobs, root=ROOT):
    if (dest.suffix.lower() != '.zip' or dest.is_symlink() or root.resolve() in dest.resolve().parents
            or set(blobs) != FILES):
        raise ValueError('Use a new ZIP outside the skill, with the exact approved inventory.')
    # Build and inspect in memory before writing to a new file.
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as z:
        for path, data in sorted(blobs.items()):
            info = ZipInfo(NAME+'/'+path, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_STORED if path in PLATES else ZIP_DEFLATED
            z.writestr(info, data, compresslevel=9)
    payload = buf.getvalue()
    with ZipFile(io.BytesIO(payload)) as z:
        if z.testzip() or z.namelist() != [NAME+'/'+p for p in sorted(FILES)]:
            raise ValueError('Archive integrity check failed')
        for path, data in blobs.items():
            if z.read(NAME+'/'+path) != data:
                raise ValueError('Archive mismatch: '+path)
    with dest.open('xb') as f:
        f.write(payload)
    digest = sha256(payload).hexdigest()
    if sha256(dest.read_bytes()).hexdigest() != digest:
        raise ValueError('Saved ZIP checksum mismatch')
    return digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    for op in ('check', 'zip'):
        sp = sub.add_parser(op)
        sp.add_argument('--standalone', type=Path, help='Also verify this standalone reader')
        if op == 'zip':
            sp.add_argument('path', type=Path)
    a = p.parse_args()
    try:
        blobs = check(a.standalone)
        if a.command == 'zip':
            print(archive(a.path, blobs), ' ', a.path.name, sep='')
    except (ImportError, OSError, ValueError, SyntaxError, BadZipFile, csv.Error) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
