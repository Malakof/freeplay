#!/usr/bin/env python3
"""Minimal static linker for CFW patch objects (ARM Thumb-2, ELF32 REL relocations).

Places the allocatable read-only sections of one or more relocatable objects at a fixed
flash address, resolves undefined symbols against a firmware symbol map, applies the
relocations and returns a flat binary. No writable sections are allowed: patch code may
only use RAM it is given explicitly through the symbol map (see cfw/targets/*/symbols.ld).

Supported relocations (AAELF32 names):
  R_ARM_ABS32, R_ARM_TARGET1, R_ARM_REL32, R_ARM_THM_CALL, R_ARM_THM_JUMP24,
  R_ARM_THM_MOVW_ABS_NC, R_ARM_THM_MOVT_ABS, R_ARM_THM_JUMP11, R_ARM_THM_JUMP8,
  R_ARM_NONE, R_ARM_V4BX.  .ARM.exidx* sections (and their PREL31 relocs) are dropped.

Symbol files use the GNU ld assignment syntax that rebuild/export/symbols.ld uses:
    name = 0x600e7995;      /* comments allowed */
Function addresses must carry the Thumb bit (odd); data addresses must not.

usage: link.py --base 0x6018cc00 --syms a.ld [--syms b.ld] -o out.bin x.o [y.o ...]
"""
import argparse
import bisect
import re
import struct
import sys

from elftools.elf.elffile import ELFFile
from elftools.elf.constants import SH_FLAGS

R = {
    'NONE': 0, 'ABS32': 2, 'REL32': 3, 'THM_CALL': 10, 'THM_JUMP24': 30, 'TARGET1': 38,
    'V4BX': 40, 'PREL31': 42, 'THM_MOVW_ABS_NC': 47, 'THM_MOVT_ABS': 48, 'THM_JUMP11': 102,
    'THM_JUMP8': 103,
}
RNAME = {v: k for k, v in R.items()}


class LinkError(Exception):
    pass


def load_symbols(path):
    syms = {}
    rx = re.compile(r'^\s*([A-Za-z_.$][\w.$]*)\s*=\s*(0x[0-9a-fA-F]+|\d+)\s*;')
    with open(path) as f:
        for ln in f:
            ln = re.sub(r'/\*.*?\*/', '', ln)
            m = rx.match(ln)
            if m:
                syms[m.group(1)] = int(m.group(2), 0)
    return syms


# ---- Thumb-2 instruction field helpers ---------------------------------------------------
def _hw(buf, off):
    return struct.unpack_from('<HH', buf, off)


def decode_bl(buf, off):
    h, l = _hw(buf, off)
    s = (h >> 10) & 1
    j1, j2 = (l >> 13) & 1, (l >> 11) & 1
    i1, i2 = 1 - (j1 ^ s), 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    return imm - (1 << 25) if s else imm


def encode_bl(buf, off, value, is_call):
    if value & 1:
        raise LinkError(f'branch offset {value:#x} is odd')
    if not -(1 << 24) <= value < (1 << 24):
        raise LinkError(f'branch offset {value:#x} out of +-16MiB range')
    v = value & 0x1FFFFFF
    s = (v >> 24) & 1
    i1, i2 = (v >> 23) & 1, (v >> 22) & 1
    j1, j2 = (1 - i1) ^ s, (1 - i2) ^ s
    h = 0xF000 | (s << 10) | ((v >> 12) & 0x3FF)
    # BL: 11x1 with bit12=1, bit14=1; B.W (T4): bit12=1, bit14=0
    l = (0xD000 if is_call else 0x9000) | (j1 << 13) | (j2 << 11) | ((v >> 1) & 0x7FF)
    struct.pack_into('<HH', buf, off, h, l)


def decode_movw(buf, off):
    h, l = _hw(buf, off)
    imm = ((h & 0xF) << 12) | (((h >> 10) & 1) << 11) | (((l >> 12) & 7) << 8) | (l & 0xFF)
    return imm - 0x10000 if imm & 0x8000 else imm  # REL addend is signed 16-bit


def encode_movw(buf, off, imm16):
    h, l = _hw(buf, off)
    imm16 &= 0xFFFF
    h = (h & 0xFBF0) | ((imm16 >> 12) & 0xF) | (((imm16 >> 11) & 1) << 10)
    l = (l & 0x8F00) | (((imm16 >> 8) & 7) << 12) | (imm16 & 0xFF)
    struct.pack_into('<HH', buf, off, h, l)


# ---- linker -------------------------------------------------------------------------------
class Obj:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        self.elf = ELFFile(self.f)
        if self.elf['e_machine'] != 'EM_ARM' or self.elf.elfclass != 32:
            raise LinkError(f'{path}: not an ELF32 ARM object')
        if self.elf['e_type'] != 'ET_REL':
            raise LinkError(f'{path}: not a relocatable object')
        self.symtab = self.elf.get_section_by_name('.symtab')
        self.place = {}  # section index -> address
        self.strmap = {}  # merged string section index -> (sorted string starts, their new addresses)


class _Pool:
    """the pooled strings of one region: placed like an input section"""
    name = '.rodata.str (merged)'
    path = '(merged strings)'

    def __init__(self, data):
        self._d = data
        self.addr = None
        self.place = {}

    def data(self):
        return self._d

    def __getitem__(self, k):
        return {'sh_size': len(self._d), 'sh_addralign': 1}[k]


class Linker:
    def __init__(self, base, fw_syms, limit=None, fixed=None, ext=None, roots=None, merge_strings=False, cave2=None,
                 pool=None):
        self.base, self.fw, self.limit = base, dict(fw_syms), limit
        # identical C strings (SHF_MERGE | SHF_STRINGS, 1-byte) of all objects kept once per region, a string that
        # ends another one pointing into it (like ld.lld -O2); not byte-comparable with ld.lld -O0 any more
        self.merge_strings = merge_strings
        self.merged = 0  # bytes saved
        # section garbage collection (like ld --gc-sections): with roots (symbol names: hooks, entry
        # points) only the sections reachable from them, the fixed sections and .ext_hdr are placed
        self.roots = set(roots) if roots is not None else None
        self.dropped = []  # (size, obj path, section name) left out by the collection
        # second region for whole objects (code past the image end): (addr, limit, {obj paths});
        # its section ".ext_hdr" (if any) goes first
        self.ext = ext
        # a second in-place region for whole objects (stock bytes FreePlay freed, e.g. the shortened name lists):
        # (addr, limit, {obj paths}); its bytes come out as fixed_out['__cave2__']. A list of such regions: the next
        # ones (stock bytes FreePlay frees elsewhere, e.g. bitmaps it stops loading) come out as '__cave3__', ...
        self.cave2 = [cave2] if isinstance(cave2, tuple) else list(cave2 or [])
        # whole objects placed section by section, largest first, each in the first of several regions it fits (stock
        # bytes freed in pieces, e.g. the bodies of stock's fonts): ([(addr, limit), ...], {obj paths}); region k's bytes
        # come out as fixed_out['__pool<k>__']
        self.pool = pool
        self.ext_out = None  # (addr, bytearray) after link()
        # sections placed at their own fixed address: {section name: (addr, limit)}
        self.fixed = dict(fixed or {})
        self.fixed_out = {}  # section name -> (addr, bytes) after link()
        self.objs = []
        self.log = []      # applied relocations, for the verification report
        self.symbols = {}  # name -> address (globals and named locals of placed sections)
        self.sections = []  # (addr, size, obj path, section name)

    def add(self, path):
        self.objs.append(Obj(path))

    @staticmethod
    def _wanted(sec):
        if not sec['sh_flags'] & SH_FLAGS.SHF_ALLOC:
            return False
        if sec['sh_type'] == 'SHT_ARM_EXIDX' or sec.name.startswith('.ARM.exidx'):
            return False
        return True

    def _alive(self):
        """(obj index, section index) of every section reachable from the roots, or None without roots."""
        if self.roots is None:
            return None
        defs, edges, work, alive = {}, {}, [], set()
        for k, o in enumerate(self.objs):
            for s in o.symtab.iter_symbols():
                shn = s['st_shndx']
                if s.name and isinstance(shn, int) and s['st_info']['bind'] != 'STB_LOCAL':
                    defs[s.name] = (k, shn)
            for rs in o.elf.iter_sections():
                if rs['sh_type'] != 'SHT_REL':
                    continue
                out = edges.setdefault((k, rs['sh_info']), [])
                for r in rs.iter_relocations():
                    s = o.symtab.get_symbol(r['r_info_sym'])
                    shn = s['st_shndx']
                    out.append((k, shn) if isinstance(shn, int) else s.name if shn == 'SHN_UNDEF' else None)

        def mark(key):
            if key is not None and key not in alive:
                alive.add(key)
                work.append(key)
        for k, o in enumerate(self.objs):
            for i, sec in enumerate(o.elf.iter_sections()):
                if sec.name in self.fixed or sec.name == '.ext_hdr':
                    mark((k, i))
        for name in self.roots:
            if name not in defs:
                raise LinkError(f'root symbol {name} is not defined by the patch code')
            mark(defs[name])
        while work:
            for e in edges.get(work.pop(), []):
                mark(defs.get(e) if isinstance(e, str) else e)
        return alive

    def _layout(self):
        groups = {'text': [], 'rodata': []}
        alive = self._alive()
        for k, o in enumerate(self.objs):
            for i, sec in enumerate(o.elf.iter_sections()):
                if not self._wanted(sec):
                    continue
                if alive is not None and (k, i) not in alive:
                    if sec['sh_size']:
                        self.dropped.append((sec['sh_size'], o.path, sec.name))
                    continue
                if sec['sh_size'] and (sec['sh_flags'] & SH_FLAGS.SHF_WRITE or sec['sh_type'] == 'SHT_NOBITS'):
                    raise LinkError(f'{o.path}: writable/bss section {sec.name} not allowed; '
                                    'use a RAM address from the target symbol map')
                if sec.name in self.fixed:
                    fa, flim = self.fixed[sec.name]
                    if fa % max(sec['sh_addralign'], 1):
                        raise LinkError(f'{sec.name}: fixed address {fa:#x} breaks its alignment')
                    if fa + sec['sh_size'] > flim:
                        raise LinkError(f'{sec.name}: {sec["sh_size"]} bytes do not fit {fa:#x}..{flim:#x}')
                    o.place[i] = fa
                    self._fixed_bufs[sec.name] = (fa, bytearray(sec.data()))
                    self.sections.append((fa, sec['sh_size'], o.path, sec.name))
                    continue
                kind = 'text' if sec['sh_flags'] & SH_FLAGS.SHF_EXECINSTR else 'rodata'
                if self.ext and o.path in self.ext[2]:
                    kind = 'ext_hdr' if sec.name == '.ext_hdr' else 'ext_' + kind
                elif any(o.path in c[2] for c in self.cave2):
                    kind = f'c{2 + next(n for n, c in enumerate(self.cave2) if o.path in c[2])}_' + kind
                elif self.pool and o.path in self.pool[1]:
                    kind = 'pool_' + kind
                groups.setdefault(kind, []).append((o, i, sec))
        if self.merge_strings:
            for kind in list(groups):
                if kind.endswith('rodata'):
                    groups[kind] = self._merge(groups[kind])
        addr = self.base
        image = bytearray()
        for kind in ('text', 'rodata'):
            # like ld.lld: an output section is aligned to its most-aligned input section; the gap
            # before it is zero (objcopy -O binary fills gaps between output sections with 0)
            gal = max([max(sec['sh_addralign'], 1) for _, _, sec in groups[kind]] or [1])
            gpad = (-addr) % gal
            image += b'\0' * gpad
            addr += gpad
            for o, i, sec in groups[kind]:
                al = max(sec['sh_addralign'], 1)
                pad = (-addr) % al
                # same fill as ld.lld so link.py output can be cross-checked byte for byte
                image += (b'\xd4' if kind == 'text' else b'\0') * pad
                addr += pad
                o.place[i] = addr
                if sec['sh_size']:
                    self.sections.append((addr, sec['sh_size'], o.path, sec.name))
                image += sec.data()
                addr += sec['sh_size']
        if self.limit is not None and addr > self.limit:
            raise LinkError(f'image {self.base:#x}..{addr:#x} exceeds limit {self.limit:#x}')
        if self.ext:
            ea, elim, _ = self.ext
            addr, buf = ea, bytearray()
            for kind in ('ext_hdr', 'ext_text', 'ext_rodata'):
                for o, i, sec in groups.get(kind, []):
                    al = max(sec['sh_addralign'], 1)
                    pad = (-addr) % al
                    buf += (b'\xd4' if kind == 'ext_text' else b'\0') * pad
                    addr += pad
                    o.place[i] = addr
                    if sec['sh_size']:
                        self.sections.append((addr, sec['sh_size'], o.path, sec.name))
                    buf += sec.data()
                    addr += sec['sh_size']
            buf += b'\0' * ((-len(buf)) % 4)
            if ea + len(buf) > elim:
                raise LinkError(f'ext region {ea:#x}..{ea + len(buf):#x} exceeds limit {elim:#x}')
            self._fixed_bufs['__ext__'] = (ea, buf)
        for n, (ca, clim, _) in enumerate(self.cave2):
            addr, buf, c = ca, bytearray(), f'c{2 + n}_'
            for kind in (c + 'text', c + 'rodata'):
                for o, i, sec in groups.get(kind, []):
                    al = max(sec['sh_addralign'], 1)
                    pad = (-addr) % al
                    buf += (b'\xd4' if kind.endswith('text') else b'\0') * pad
                    addr += pad
                    o.place[i] = addr
                    if sec['sh_size']:
                        self.sections.append((addr, sec['sh_size'], o.path, sec.name))
                    buf += sec.data()
                    addr += sec['sh_size']
            if ca + len(buf) > clim:
                raise LinkError(f'cave{2 + n} {ca:#x}..{ca + len(buf):#x} exceeds limit {clim:#x}')
            if buf:
                self._fixed_bufs[f'__cave{2 + n}__'] = (ca, buf)
        if self.pool:
            regs = [[ra, ra, rlim, bytearray()] for ra, rlim in self.pool[0]]  # [start, next free, limit, bytes]
            items = [(o, i, sec, kind) for kind in ('pool_text', 'pool_rodata') for o, i, sec in groups.get(kind, [])]
            for o, i, sec, kind in sorted(items, key=lambda x: -x[2]['sh_size']):  # (stable: ties keep their order)
                al, size = max(sec['sh_addralign'], 1), sec['sh_size']
                r = next((r for r in regs if r[1] + (-r[1]) % al + size <= r[2]), None)
                if r is None:
                    raise LinkError(f'pool: {sec.name} ({size} bytes) fits none of its regions '
                                    f'({", ".join(f"{q[2] - q[1]}" for q in regs)} bytes free)')
                pad = (-r[1]) % al
                r[3] += (b'\xd4' if kind == 'pool_text' else b'\0') * pad
                o.place[i] = r[1] + pad
                if size:
                    self.sections.append((o.place[i], size, o.path, sec.name))
                r[3] += sec.data()
                r[1] += pad + size
            for k, (ra, _, _, buf) in enumerate(regs):
                if buf:
                    self._fixed_bufs[f'__pool{k}__'] = (ra, buf)
        for o in self.objs:
            for shn, (_, _, pp) in o.strmap.items():
                o.place[shn] = pp.place[0]
        return image

    @staticmethod
    def _is_str(sec):
        f = sec['sh_flags']
        return f & SH_FLAGS.SHF_MERGE and f & SH_FLAGS.SHF_STRINGS and sec['sh_entsize'] == 1

    def _merge(self, items):
        """The 1-byte string sections of a group as one pooled section (placed where the first was). Each string is
        kept once; one that is the end of a longer one (\"Track\" in \"New Track\") points into it."""
        strs, keep = [], []
        for o, i, sec in items:
            if not self._is_str(sec):
                keep.append((o, i, sec))
                continue
            d, off = sec.data(), 0
            while off < len(d):
                e = d.index(b'\0', off) if b'\0' in d[off:] else len(d)
                strs.append((d[off:e], o, i, off))
                off = e + 1
        if not strs:
            return items
        # longest first, so a string that ends a placed one finds it
        pool, at = bytearray(), {}
        for b, _, _, _ in sorted(strs, key=lambda x: -len(x[0])):
            if b in at:
                continue
            hit = pool.find(b + b'\0')
            if hit >= 0:
                at[b] = hit
            else:
                at[b] = len(pool)
                pool += b + b'\0'
        before = sum(len(b) + 1 for b, _, _, _ in strs)
        self.merged += before - len(pool)
        pseudo = _Pool(bytes(pool))
        for b, o, i, off in strs:
            m = o.strmap.setdefault(i, ([], [], pseudo))
            m[0].append(off)
            m[1].append(at[b])  # pool offset; the pool's address is added once it is placed
        out, done = [], False
        for o, i, sec in items:
            if self._is_str(sec):
                if not done:
                    out.append((pseudo, 0, pseudo))
                    done = True
                continue
            out.append((o, i, sec))
        return out

    @staticmethod
    def _remap(o, shn, off):
        """an address inside a merged string section: its string's new place (+ the offset into it)"""
        starts, pos, _ = o.strmap[shn]
        k = bisect.bisect_right(starts, off) - 1
        return o.place[shn] + pos[k] + (off - starts[k])

    def _collect_globals(self):
        defined = {}
        for o in self.objs:
            for s in o.symtab.iter_symbols():
                if not s.name or s['st_info']['bind'] == 'STB_LOCAL':
                    continue
                shn = s['st_shndx']
                if shn == 'SHN_UNDEF':
                    continue
                if shn == 'SHN_ABS':
                    v = s['st_value']
                elif shn in o.place:
                    v = o.place[shn] + s['st_value']
                else:
                    continue
                if s.name in defined:
                    raise LinkError(f'duplicate symbol {s.name}')
                if s.name in self.fw:
                    raise LinkError(f'{s.name} defined in patch and in firmware map')
                defined[s.name] = v
        return defined

    def _symval(self, o, idx, globs):
        s = o.symtab.get_symbol(idx)
        shn = s['st_shndx']
        name = s.name
        self._mref = (o, shn, s['st_value']) if isinstance(shn, int) and shn in o.strmap else None
        if s['st_info']['type'] == 'STT_SECTION':
            if shn not in o.place:
                raise LinkError(f'{o.path}: reloc against unplaced section {shn}')
            return o.place[shn], f'[{o.elf.get_section(shn).name}]', False
        if shn == 'SHN_UNDEF':
            if name in globs:
                v = globs[name]
            elif name in self.fw:
                v = self.fw[name]
            else:
                raise LinkError(f'undefined symbol {name}')
            return v, name, bool(v & 1)
        if shn == 'SHN_ABS':
            return s['st_value'], name, False
        if shn not in o.place:
            raise LinkError(f'{o.path}: symbol {name} in unplaced section')
        v = o.place[shn] + s['st_value']
        is_thumb_func = s['st_info']['type'] == 'STT_FUNC' and bool(v & 1)
        return v, name, is_thumb_func

    def _buf(self, image, P, n):
        if self.base <= P and P + n <= self.base + len(image):
            return image, P - self.base
        for fa, buf in self._fixed_bufs.values():
            if fa <= P and P + n <= fa + len(buf):
                return buf, P - fa
        raise LinkError(f'relocation place {P:#x} outside every placed section')

    def link(self):
        self._fixed_bufs = {}
        image = self._layout()
        globs = self._collect_globals()
        for o in self.objs:
            for rs in o.elf.iter_sections():
                if rs['sh_type'] == 'SHT_RELA':
                    raise LinkError(f'{o.path}: RELA relocations not supported')
                if rs['sh_type'] != 'SHT_REL':
                    continue
                tgt = rs['sh_info']
                if tgt not in o.place:
                    continue  # relocations for dropped sections (exidx, debug)
                for r in rs.iter_relocations():
                    self._apply(o, image, o.place[tgt], r, globs)
        self.fixed_out = {n: (a, bytes(b)) for n, (a, b) in self._fixed_bufs.items()}
        ext = self.fixed_out.pop('__ext__', None)
        self.ext_out = (ext[0], bytearray(ext[1])) if ext else None
        self.symbols = dict(globs)
        for o in self.objs:
            for s in o.symtab.iter_symbols():
                if s.name and not s.name.startswith('$') and s['st_info']['type'] in ('STT_FUNC', 'STT_OBJECT') \
                        and s['st_shndx'] in o.place:
                    self.symbols.setdefault(s.name, o.place[s['st_shndx']] + s['st_value'])
        return bytes(image)

    def _apply(self, o, image, sec_addr, r, globs):
        typ = r['r_info_type']
        P = sec_addr + r['r_offset']
        if typ in (R['NONE'], R['V4BX']):
            return
        image, off = self._buf(image, P, 2 if typ in (R['THM_JUMP11'], R['THM_JUMP8']) else 4)
        Sv, name, thumb = self._symval(o, r['r_info_sym'], globs)
        T = 1 if thumb else 0
        S = Sv & ~1 if thumb else Sv
        mref = self._mref

        def tgt(A):  # S + A; inside a merged string section: where that string went
            return self._remap(mref[0], mref[1], mref[2] + A) if mref else S + A
        if typ in (R['ABS32'], R['TARGET1']):
            A = struct.unpack_from('<i', image, off)[0]
            val = (tgt(A) | T) & 0xFFFFFFFF
            struct.pack_into('<I', image, off, val)
        elif typ == R['REL32']:
            A = struct.unpack_from('<i', image, off)[0]
            val = ((tgt(A) | T) - P) & 0xFFFFFFFF
            struct.pack_into('<I', image, off, val)
        elif typ in (R['THM_CALL'], R['THM_JUMP24']):
            if not T:
                raise LinkError(f'{name}: Thumb branch to non-Thumb target {Sv:#x} at {P:#x} '
                                '(firmware function symbols must be odd)')
            A = decode_bl(image, off)
            val = (S + A) - P
            encode_bl(image, off, val, typ == R['THM_CALL'])
        elif typ == R['THM_MOVW_ABS_NC']:
            A = decode_movw(image, off)
            val = (tgt(A) | T) & 0xFFFF
            encode_movw(image, off, val)
        elif typ == R['THM_MOVT_ABS']:
            A = decode_movw(image, off)
            val = (tgt(A) >> 16) & 0xFFFF
            encode_movw(image, off, val)
        elif typ == R['THM_JUMP11']:
            h = struct.unpack_from('<H', image, off)[0]
            A = ((h & 0x7FF) << 1)
            A = A - 0x1000 if A & 0x800 else A
            val = (S + A) - P
            if not -2048 <= val < 2048:
                raise LinkError(f'JUMP11 out of range at {P:#x}')
            struct.pack_into('<H', image, off, (h & 0xF800) | ((val >> 1) & 0x7FF))
        elif typ == R['THM_JUMP8']:
            h = struct.unpack_from('<H', image, off)[0]
            A = ((h & 0xFF) << 1)
            A = A - 0x200 if A & 0x100 else A
            val = (S + A) - P
            if not -256 <= val < 256:
                raise LinkError(f'JUMP8 out of range at {P:#x}')
            struct.pack_into('<H', image, off, (h & 0xFF00) | ((val >> 1) & 0xFF))
        else:
            raise LinkError(f'{o.path}: unsupported relocation {RNAME.get(typ, typ)} at {P:#x} ({name})')
        self.log.append(dict(P=P, type=RNAME.get(typ, str(typ)), sym=name, S=Sv, value=val))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', type=lambda s: int(s, 0), required=True)
    ap.add_argument('--limit', type=lambda s: int(s, 0))
    ap.add_argument('--syms', action='append', default=[])
    ap.add_argument('-o', required=True)
    ap.add_argument('--map')
    ap.add_argument('objs', nargs='+')
    a = ap.parse_args(argv)
    fw = {}
    for p in a.syms:
        fw.update(load_symbols(p))
    lk = Linker(a.base, fw, a.limit)
    for p in a.objs:
        lk.add(p)
    img = lk.link()
    with open(a.o, 'wb') as f:
        f.write(img)
    if a.map:
        with open(a.map, 'w') as f:
            for addr, size, path, name in lk.sections:
                f.write(f'{addr:#010x} {size:#7x} {name} ({path})\n')
            for n, v in sorted(lk.symbols.items(), key=lambda kv: kv[1]):
                f.write(f'{v:#010x} {n}\n')
            for e in lk.log:
                f.write(f'reloc {e["P"]:#010x} {e["type"]:<16} {e["sym"]} = {e["S"]:#x} -> {e["value"]:#x}\n')
    print(f'linked {len(img)} bytes at {a.base:#x}, {len(lk.log)} relocations')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
