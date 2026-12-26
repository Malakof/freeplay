#!/usr/bin/env python3
"""Check the English GitHub gallery against a release tag or the current commit, then package the original screens for offline use."""
import argparse
import hashlib
import html
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


class Gallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.link = None
        self.images = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            self.link = attrs['href']
        if tag != 'img':
            return
        path = (self.link or '').removeprefix('../')
        if not re.fullmatch(r'(?:site/)?screens/[a-zA-Z0-9_/-]+[.]png', path) or path in self.images:
            raise ValueError(f'Unexpected image or duplicate: {path}')
        if not attrs['title'].strip() or not attrs['alt'].strip() or not attrs['src'].endswith('/' + path):
            raise ValueError(f'Check title, alternative text and source: {path}')
        self.images[path] = (attrs['alt'], attrs['title'])

    def handle_endtag(self, tag):
        if tag == 'a':
            self.link = None


def read_gallery(rev):
    parser = Gallery()
    parser.feed(git('show', f'{rev}:docs/screenshots.md').decode('utf-8'))
    parser.close()
    return parser.images


def page(names, version):
    cards = []
    for path, (alt, title) in names.items():
        cards.append(f'<a href="{path}"><img width="640" height="480" src="{path}" '
                     f'alt="{html.escape(alt)}" title="{html.escape(title)}"></a>')
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FreePlay Jam · Screenshots · {version}</title>
<style>
body{{margin:0 auto;background:#0d1117;color:#e6edf3;font:1rem system-ui;max-width:1280px}}
header{{padding:1rem}}
h1{{font-size:clamp(1rem,3vw,1.6rem)}}
main{{display:grid;grid-template-columns:repeat(4,1fr)}}img{{display:block;width:100%;height:auto}}
@media(max-width:820px){{main{{grid-template-columns:repeat(2,1fr)}}}}
@media(max-width:480px){{main{{grid-template-columns:1fr}}}}
</style>
<header><h1>FreePlay Jam · Screenshots · {version}</h1></header>
<main>{''.join(cards)}</main></html>
""".encode()


def package(tag, destination):
    if not re.fullmatch(r'[a-zA-Z0-9_.-]+', tag):
        raise ValueError('Use a release tag')
    if tag == 'HEAD':
        rev = git('rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
        tag = f'dev-{rev[:12]}'
    else:
        rev = git('rev-parse', '--verify', f'refs/tags/{tag}^{{commit}}').decode().strip()
    en = read_gallery(rev)
    tracked = git('ls-tree', '-r', '--name-only', rev, 'screens', 'site/screens').decode().splitlines()
    expected = {p for p in tracked if p.endswith('.png') and not p.startswith('site/screens/rec/')}
    if not expected or set(en) != expected:
        raise ValueError(f'Gallery and release differ: {set(en) ^ expected}')
    files = {'index.html': page(en, tag)}
    for path in [*en, 'LICENSE', 'NOTICE.md']:
        data = git('show', f'{rev}:{path}')
        if path in en and (data != (ROOT / path).read_bytes() or not data.startswith(b'\x89PNG\r\n\x1a\n')):
            raise ValueError(f'{path} differs from {tag} or is not a PNG')
        files[path] = data
    files['REVISION'] = (rev + '\n').encode()
    files['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n'
                                  for name, data in files.items()).encode()
    dest = destination / f'FreePlay-{tag}-screenshots.zip'
    with ZipFile(dest, 'x') as out:
        for name, data in files.items():
            entry = ZipInfo(f'{dest.stem}/{name}')
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(dest) as out:
        if out.testzip() or any(out.read(f'{dest.stem}/{name}') != data for name, data in files.items()):
            raise ValueError('Archive verification failed')
    print(f'{len(en)} PNG · {dest.name} · SHA-256 {hashlib.sha256(dest.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag', help='release tag or HEAD for a local development snapshot')
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    package(args.tag, args.destination)
