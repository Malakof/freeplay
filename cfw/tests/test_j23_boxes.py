#!/usr/bin/env python3
"""Measure the ARM six-cell renderer with the image's Inter metrics."""
from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, A


def check(root, profile):
    pr = Probe(root, profile)
    e = pr.e
    e.write(pr.call('ui_state') + 12, b'\x01')
    drawn = []

    def draw(cpu, x, y, font, colour):
        sp = cpu.mu.reg_read(A.UC_ARM_REG_SP)
        drawn.append((x, y, font, cpu.cstr(cpu.r32(sp + 4))))
        return 0

    e.stub(pr.sym['ui_rect'], lambda *_: 0)
    e.stub(pr.sym['ui_text'], draw)
    def strings(values):
        out = e.alloc(24)
        for i, value in enumerate(values):
            ptr = e.alloc(16)
            e.write(ptr, value.encode() + b'\0')
            e.w32(out + i * 4, ptr if value else 0)
        return out

    lab = strings(['RATE', 'SHAPE', 'DEPTH', 'SYNC', 'RETRG', 'POL'])
    unit = strings(['', '', '%', '', '', ''])
    for rate in ('1.60', '1/16 T', '8 bars'):
        drawn.clear()
        val = strings([rate, 'Drift', '100', 'Free', 'Play', 'Uni'])
        pr.call('cfw_v3_boxes', lab, val, unit, 5, 0, 6)
        texts = [s for _, _, _, s in drawn]
        assert '100' in texts and '%' in texts and rate in texts and 'Uni' in texts, texts
        for x, y, f, text in drawn:
            ptr = e.alloc(16)
            e.write(ptr, text.encode() + b'\0')
            right = x + pr.call('ui_text_w', f, ptr)
            assert right <= 24 + ((x - 24) // 49) * 49 + 46, (x, right, text)
    print('PASS', profile, 'six full labels, 100%, slow and triplet divisions')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        check(Path(sys.argv[1]), target)
