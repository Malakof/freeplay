#!/usr/bin/env python3
"""Check both GitHub galleries against a release tag or the current commit, then package the original screens for offline use."""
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
        if not attrs['title'] or attrs['alt'] != attrs['title'] or not attrs['src'].endswith('/' + path):
            raise ValueError(f'Check title, alternative text and source: {path}')
        self.images[path] = attrs['title']

    def handle_endtag(self, tag):
        if tag == 'a':
            self.link = None


def read_gallery(suffix):
    parser = Gallery()
    parser.feed((ROOT / f'docs/screenshots{suffix}.md').read_text(encoding='utf-8'))
    return parser.images


def page(names, lang, version):
    other, label, title = ('index.html', 'English', 'Captures d’écran') if lang == 'fr' else (
        'fr.html', 'Français', 'Screenshots')
    cards = []
    for path, name in names.items():
        tip = html.escape(name)
        cards.append(f'<a href="{path}"><img width="640" height="480" src="{path}" alt="{tip}" title="{tip}"></a>')
    return f"""<!doctype html>
<html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FreePlay Jam · {title} · {version}</title>
<style>
body{{margin:0 auto;background:#0d1117;color:#e6edf3;font:1rem system-ui;max-width:1280px}}
header{{display:flex;align-items:center;justify-content:space-between;padding:1rem}}
h1{{font-size:clamp(1rem,3vw,1.6rem)}}a{{color:#79c0ff}}
main{{display:grid;grid-template-columns:repeat(4,1fr)}}img{{display:block;width:100%;height:auto}}
@media(max-width:820px){{main{{grid-template-columns:repeat(2,1fr)}}}}
</style>
<header><h1>FreePlay Jam · {title} · {version}</h1><a href="{other}">{label}</a></header>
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
    en, fr = read_gallery(''), read_gallery('.fr')
    tracked = git('ls-tree', '-r', '--name-only', rev, 'screens', 'site/screens').decode().splitlines()
    expected = {p for p in tracked if p.endswith('.png') and not p.startswith('site/screens/rec/')}
    if not expected or set(en) != expected or list(en) != list(fr):
        raise ValueError(f'Gallery and release differ: EN {set(en) ^ expected}, FR {set(fr) ^ expected}. Check order.')
    files = {'index.html': page(en, 'en', tag), 'fr.html': page(fr, 'fr', tag)}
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
