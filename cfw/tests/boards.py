"""Per-board facts for the suites, read from the files the images are built from: the board's target.h (and the headers
it includes: play160.h), src/layout.h and the board's symbols.ld. A suite asks for a name instead of copying the value
per board:

    B = boards.of(vp)          # or boards.Board('play-1.6.0-rt'), the virtual device's profile name
    B.APP_PATMGR, B.RD_POS     # a #define (numbers and simple expressions of them)
    B.sym('fw_led_set')        # a symbols.ld address (functions with the Thumb bit; B.code(...) without it)
    B.get('CFW_EXT_BASE')      # None where the board has no such name (the K66 has no ext block)
"""
import os
import re

CFW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_DIR = {  # the virtual device's profile -> the target folder of that image
    'playplus-1.3.0': 'playplus-1.3.0',
    'play-1.6.0-rt': 'play-1.6.0/rt1062',
    'play-1.6.0-k66': 'play-1.6.0/k66',
}
_DEFINE = re.compile(r'#define\s+(\w+)\s+(.+?)\s*(?:/\*.*)?$')
_INCLUDE = re.compile(r'#include\s+"(.+)"')
_SYMBOL = re.compile(r'^\s*(\w+)\s*=\s*(0x[0-9a-fA-F]+|\d+)\s*;')


def _read_defines(path, out):
    for line in open(path):
        m = _INCLUDE.match(line)
        if m:
            _read_defines(os.path.join(os.path.dirname(path), m.group(1)), out)
            continue
        m = _DEFINE.match(line)
        if m and '(' not in m.group(1):
            out.setdefault(m.group(1), m.group(2))


class Board:
    def __init__(self, profile):
        self.profile = profile
        tdir = os.path.join(CFW, 'targets', TARGET_DIR[profile])
        self._raw = {}
        _read_defines(os.path.join(tdir, 'target.h'), self._raw)
        _read_defines(os.path.join(CFW, 'src', 'layout.h'), self._raw)
        self._syms = {}
        for line in open(os.path.join(tdir, 'symbols.ld')):
            m = _SYMBOL.match(line)
            if m:
                self._syms[m.group(1)] = int(m.group(2), 0)
        self._vals = {}

    def get(self, name, default=None):
        """the value of a #define, or default if the board has none (or it is not a number)"""
        if name in self._vals:
            return self._vals[name]
        expr = self._raw.get(name)
        if expr is None:
            return default
        expr = re.sub(r'\b(0x[0-9a-fA-F]+|\d+)[uU]?\b', r'\1', expr)
        expr = re.sub(r'\b([A-Z_][A-Z0-9_]*)\b', lambda m: str(self.get(m.group(1), m.group(1))), expr)
        try:
            v = int(eval(expr, {'__builtins__': {}}))
        except Exception:
            return default
        self._vals[name] = v
        return v

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        v = self.get(name)
        if v is None:
            raise AttributeError(f'{name}: no such number in {self.profile} target.h / layout.h')
        return v

    def sym(self, name):
        return self._syms[name]

    def code(self, name):
        """a function's address without the Thumb bit"""
        return self._syms[name] & ~1


def of(vp):
    """the board of a virtual device (vplay.VPlay)"""
    return Board(vp.profile['name'])
