"""Check the presentation against the current Jam campaign and Randomize menu."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


class Catalog(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lots = set()
        self.modes = []
        self.randomize = self.title = self.original = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.randomize = attrs.get('id') == 'bank-7'
        if tag == 'dt':
            self.lots.update(attrs.get('data-lots', '').split())
            self.title = self.randomize
        if tag == 'p':
            self.original = 'data-original-modes' in attrs

    def handle_data(self, text):
        if (self.original or self.title) and text.strip():
            self.modes.append(text.strip())

    def handle_endtag(self, tag):
        if tag == 'article':
            self.randomize = False
        if tag == 'dt':
            self.title = False
        if tag == 'p':
            self.original = False


def main():
    site = Catalog()
    site.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
    campaign = (ROOT / 'docs/jam-campagne.en.md').read_text(encoding='utf-8')
    expected = set()
    table = campaign.split('| Lot | Priority | Function | State | Deciding check |', 1)[1]
    for row in table.split('\n\n', 1)[0].splitlines():
        if not re.match(r'^\| J\d+M? \|', row):
            continue
        _, lot, _, _, status, *_ = (cell.strip() for cell in row.split('|'))
        if lot != 'J19' and status not in ('Under study', 'Hardware validation required'):
            expected.add(lot)
    source = (ROOT / 'cfw/src/rnd.c').read_text(encoding='utf-8')
    names = source.split('static const char names[] =', 1)[1].split(';', 1)[0]
    modes = ''.join(re.findall(r'"([^"]+)"', names)).split(r'\0')
    if not expected or expected != site.lots:
        raise SystemExit(f'Check roadmap coverage. Missing {expected - site.lots}, unexpected {site.lots - expected}')
    if Counter(modes) != Counter(site.modes):
        raise SystemExit(f'Check Randomize. Missing {Counter(modes) - Counter(site.modes)}, '
                         f'unexpected {Counter(site.modes) - Counter(modes)}')
    print(f'Found {len(expected)} roadmap items and {len(modes)} Randomize modes.')


if __name__ == '__main__':
    main()
