"""Function coverage for the vdev suites (debug stage step 2, docs/DEBUG_PLAN.md). Put this folder first on PYTHONPATH and
set CFW_COV_DIR: every virtual device a suite makes then records which FreePlay code blocks run (a Unicorn block hook
over FreePlay's address ranges only, from the link maps next to the image) and writes them, at exit, to
CFW_COV_DIR/<pid>.json. The suites and run_all.py are unchanged; any vdev tree works (the instruction model or the
cycle model). cfw/tools/cov/covreport.py turns the files into a list of the functions no suite ran."""
import atexit
import importlib.abc
import importlib.machinery
import json
import os
import sys

OUT = os.environ.get('CFW_COV_DIR')
_hits = {}   # map path -> set of block start addresses
_maps = []


def _ranges(path):
    """FreePlay's code regions from a link map ("0xADDR name"; odd = a Thumb function): clusters of function addresses"""
    fns = sorted(int(l.split()[0], 16) & ~1 for l in open(path) if l.startswith('0x') and int(l.split()[0], 16) & 1)
    out = []
    for a in fns:
        if out and a - out[-1][1] < 0x4000:
            out[-1][1] = a + 0x1000
        else:
            out.append([a, a + 0x1000])
    return out


def _maps_for(vp, ppf_dir):
    name = vp.profile['name']
    want = {'playplus-1.3.0': ('link.map',),
            'play-1.6.0-rt': ('link_rt1062.map', 'link.map', 'link_rt1062_mod.map'),
            'play-1.6.0-k66': ('link_k66.map', 'link_k66_mod.map')}[name]
    got = []
    for n in want:
        p = os.path.join(ppf_dir, n)
        if os.path.exists(p) and not (n == 'link.map' and os.path.exists(os.path.join(ppf_dir, 'link_rt1062.map'))):
            got.append(p)
    return got


def _install(vp, ppf):
    from unicorn import UC_HOOK_BLOCK
    if not ppf:
        return
    for m in _maps_for(vp, os.path.dirname(os.path.abspath(ppf))):
        hits = _hits.setdefault(m, set())
        if m not in _maps:
            _maps.append(m)
        for a, b in _ranges(m):
            vp.mu.hook_add(UC_HOOK_BLOCK, lambda mu, addr, size, _, h=hits: h.add(addr), begin=a, end=b)


def _dump():
    if OUT and _hits:
        os.makedirs(OUT, exist_ok=True)
        rec = {'argv': sys.argv, 'maps': {m: sorted(h) for m, h in _hits.items()}}
        with open(os.path.join(OUT, f'{os.getpid()}.json'), 'w') as f:
            json.dump(rec, f)


class _Finder(importlib.abc.MetaPathFinder):
    """when the vdev's boot module loads: wrap make() (it builds a device and sets its profile) so each gets the hook"""
    def find_spec(self, name, path, target=None):
        if name != 'boot':
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is None or not hasattr(spec.loader, 'exec_module'):
            return None
        real = spec.loader.exec_module

        def exec_module(module):
            real(module)
            make = module.make

            def patched(ppf, *a, **k):
                vp = make(ppf, *a, **k)
                try:
                    _install(vp, ppf)
                except Exception as e:   # (coverage must never break a suite)
                    print(f'coverage: not installed ({e})', file=sys.stderr)
                return vp
            module.make = patched
        spec.loader.exec_module = exec_module
        return spec


if OUT:
    sys.meta_path.insert(0, _Finder())
    atexit.register(_dump)
