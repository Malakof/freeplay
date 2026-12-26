#!/usr/bin/env python3
"""Host-only silence and release accounting. No MIDI device or firmware input."""
from collections import Counter


class Trial:
    WAIT = 8
    GATE = 3

    def __init__(self):
        self.enabled = False
        self.held = Counter()
        self.pending = self.reply = self.end = None
        self.events = []

    def cancel(self, t):
        self.pending = None
        if self.reply is not None:
            self.events.append((t, 'reply', 'off', self.reply))
            self.reply = self.end = None

    def receive(self, t, kind, pitch, source='person', channel=1):
        if source != 'person' or channel != 1:
            return
        if kind == 'on':
            self.cancel(t)
            self.held[pitch] += 1
        elif kind == 'off':
            if not self.held[pitch]:
                return
            self.held[pitch] -= 1
            if not self.held[pitch]:
                del self.held[pitch]
            if self.enabled and not self.held:
                self.pending = t + self.WAIT, pitch
        else:
            raise ValueError(kind)
        self.events.append((t, source, kind, pitch))

    def advance(self, t):
        """On a tie, process input and Stop before advancing."""
        if self.reply is not None and t >= self.end:
            self.cancel(t)
        if self.enabled and self.pending and not self.held and t >= self.pending[0]:
            self.reply = self.pending[1]
            self.end = t + self.GATE
            self.pending = None
            self.events.append((t, 'reply', 'on', self.reply))

    def stop(self, t):
        self.cancel(t)
        for pitch, count in self.held.items():
            self.events.extend((t, 'person', 'off', pitch) for _ in range(count))
        self.held.clear()
        self.enabled = False

    def check(self):
        held = Counter()
        for t, source, k, pitch in self.events:
            if k == 'on':
                assert not any(n for (origin, _), n in held.items() if origin != source)
            held[source, pitch] += 1 if k == 'on' else -1
            assert held[source, pitch] >= 0
        assert not any(held.values()) and not self.held and self.reply is None and not self.pending


def main():
    trial = Trial()
    trial.receive(0, 'on', 60)
    trial.receive(1, 'off', 60)
    trial.advance(30)
    assert trial.events == [(0, 'person', 'on', 60), (1, 'person', 'off', 60)]
    trial.check()
    # The first pitch played is the last one released.
    trial = Trial()
    trial.enabled = True
    trial.receive(0, 'on', 60)
    trial.receive(1, 'on', 67)
    trial.receive(2, 'off', 67)
    trial.receive(5, 'off', 60)
    for t in range(6, 20):
        trial.advance(t)
    assert [ev for ev in trial.events if ev[1] == 'reply'] == [
        (13, 'reply', 'on', 60), (16, 'reply', 'off', 60)]
    trial.check()
    tested = 0
    for duplicate in (60, 67):
        for interrupt in range(2, 20):
            for cause in ('stop', 'disconnect', 'attack'):
                x = Trial()
                x.enabled = True
                x.receive(0, 'on', 60)
                x.receive(1, 'on', duplicate)
                x.receive(1, 'off', 60)
                for t in range(2, 40):
                    if t == 5:
                        x.receive(t, 'off', duplicate)
                    if t == interrupt:
                        if cause == 'attack':
                            x.receive(t, 'on', duplicate)
                        else:
                            x.stop(t)
                    if cause == 'attack' and t == interrupt + 1:
                        x.receive(t, 'off', duplicate)
                    x.receive(t, 'on', duplicate, source='reply')
                    x.receive(t, 'off', duplicate, source='reply')
                    x.receive(t, 'on', duplicate, channel=2)
                    x.advance(t)
                replies = [(t, k, pitch) for t, src, k, pitch in x.events if src == 'reply']
                expected = []
                if interrupt > 13:
                    expected.extend([(13, 'on', duplicate), (min(16, interrupt), 'off', duplicate)])
                if cause == 'attack':
                    start = max(5, interrupt + 1) + 8
                    expected.extend([(start, 'on', duplicate), (start + 3, 'off', duplicate)])
                assert replies == expected, (interrupt, cause, replies, expected)
                if cause == 'attack' and 13 < interrupt <= 16:
                    assert [(source, k) for t, source, k, _ in x.events if t == interrupt][:2] == [
                        ('reply', 'off'), ('person', 'on')]
                x.check()
                tested += 1
    print('HOST ONLY default off, overlap, same pitch, final Off, interrupted replies, Stop and disconnect', tested,
          'cases using one cancellation method')


if __name__ == '__main__':
    main()
