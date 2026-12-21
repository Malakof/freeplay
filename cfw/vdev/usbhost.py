"""A virtual USB host for the virtual Play: plugs into a controller model (usbctl.py) and behaves like a computer.

  * detects the pull-up, debounces (100 ms), resets, enumerates the way macOS / Windows do (device descriptor at
    address 0, SET_ADDRESS, full descriptors, strings, qualifier / BOS, SET_CONFIGURATION), re-enumerates after the
    device leaves the bus and comes back
  * validates every descriptor (USB 2.0 ch. 9, IADs, UAC1 / UAC2 audio, USB MIDI 1.0): .problems
  * isochronous streams: IN capture per (micro)frame with timing, OUT playback whose rate follows the device's
    feedback endpoint (as macOS does for async sinks), feedback reads at the endpoint's refresh interval
  * bulk / interrupt polling (USB MIDI event packets both ways)
Time: one call of subtick() per 1/8 ms slice of the emulation (vp.subticks): every slice is a high-speed
microframe; a full-speed device gets a frame every 8 slices. Control transfers are generators advanced a few
transactions per (micro)frame, NAKs retried in the next one, 5 s timeout as the spec allows.
"""
import os
import struct
from collections import Counter

GET_STATUS, CLEAR_FEATURE, SET_FEATURE, SET_ADDRESS, GET_DESCRIPTOR = 0, 1, 3, 5, 6
GET_CONFIGURATION, SET_CONFIGURATION, GET_INTERFACE, SET_INTERFACE = 8, 9, 10, 11
DT_DEVICE, DT_CONFIG, DT_STRING, DT_INTERFACE, DT_ENDPOINT, DT_QUALIFIER, DT_OTHER, DT_IAD, DT_BOS = \
    1, 2, 3, 4, 5, 6, 7, 11, 15
CS_INTERFACE, CS_ENDPOINT = 0x24, 0x25


class Stall(Exception):
    pass


class Timeout(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------
# descriptors
def walk(blob):
    """[(offset, type, bytes)] of a descriptor set; stops (and says so) at a broken length"""
    out, i = [], 0
    while i + 2 <= len(blob):
        ln = blob[i]
        if ln < 2 or i + ln > len(blob):
            out.append((i, None, blob[i:]))
            break
        out.append((i, blob[i + 1], blob[i:i + ln]))
        i += ln
    return out


WARN = ('bulk max packet', 'device qualifier stalls')   # spec deviations macOS / Windows / Linux accept (Linux logs)


def split(problems):
    """(errors, warnings)"""
    w = [p for p in problems if any(k in p for k in WARN)]
    return [p for p in problems if p not in w], w


def parse_config(blob, speed='high'):
    """-> (model, problems). model: {'interfaces': {(num, alt): {...}}, 'iads': [...], 'audio': {...}}"""
    P = []
    m = dict(interfaces={}, iads=[], endpoints={}, audio=dict(entities={}, clocks=set(), as_ifs={}), midi=[])
    if len(blob) < 9 or blob[1] != DT_CONFIG:
        return m, ['config: not a configuration descriptor']
    total, nif, cfgval, _, attr, power = struct.unpack_from('<HBBBBB', blob, 2)
    m.update(total=total, num_interfaces=nif, value=cfgval, attributes=attr, power=power * 2)
    if total != len(blob):
        P.append(f'config: wTotalLength {total} but {len(blob)} bytes came')
    if blob[0] != 9:
        P.append(f'config: bLength {blob[0]}')
    if not attr & 0x80:
        P.append('config: bmAttributes bit 7 (reserved, must be 1) clear')
    cur = None
    ac_hdr = None
    for off, t, d in walk(blob):
        if t is None:
            P.append(f'config +{off}: descriptor length {d[0] if d else 0} runs past the end / below 2')
            break
        if t == DT_INTERFACE:
            if len(d) != 9:
                P.append(f'interface +{off}: bLength {len(d)}')
                continue
            num, alt, neps, cls, sub, proto = d[2], d[3], d[4], d[5], d[6], d[7]
            key = (num, alt)
            if key in m['interfaces']:
                P.append(f'interface {num} alt {alt} twice')
            cur = dict(num=num, alt=alt, neps=neps, cls=cls, sub=sub, proto=proto, eps=[], cs=[], off=off)
            m['interfaces'][key] = cur
        elif t == DT_IAD:
            if len(d) != 8:
                P.append(f'IAD +{off}: bLength {len(d)}')
            else:
                m['iads'].append(dict(first=d[2], count=d[3], cls=d[4], sub=d[5], proto=d[6]))
        elif t == DT_ENDPOINT:
            if cur is None:
                P.append(f'endpoint +{off} before any interface')
                continue
            if len(d) not in (7, 9):
                P.append(f'endpoint +{off}: bLength {len(d)}')
                continue
            addr, at, mps, iv = d[2], d[3], struct.unpack_from('<H', d, 4)[0], d[6]
            ep = dict(addr=addr, type=at & 3, sync=at >> 2 & 3, usage=at >> 4 & 3, mps=mps & 0x7FF,
                      mult=(mps >> 11 & 3) + 1, interval=iv, len=len(d), iface=cur['num'], alt=cur['alt'],
                      refresh=d[7] if len(d) == 9 else None, synch=d[8] if len(d) == 9 else None, cs=[])
            cur['eps'].append(ep)
            _check_ep(ep, speed, P)
        elif t == CS_ENDPOINT:
            if cur and cur['eps']:
                cur['eps'][-1]['cs'].append(d)
            else:
                P.append(f'class endpoint descriptor +{off} without an endpoint')
        elif t == CS_INTERFACE:
            if cur is None:
                P.append(f'class interface descriptor +{off} before any interface')
                continue
            cur['cs'].append(d)
            if cur['cls'] == 1 and cur['sub'] == 1 and len(d) >= 3 and d[2] == 1:
                ac_hdr = (off, d, cur)
    # interfaces: counts, numbering, alternate 0, endpoint counts, endpoint address clashes
    nums = sorted({k[0] for k in m['interfaces']})
    if len(nums) != nif:
        P.append(f'config: bNumInterfaces {nif}, {len(nums)} interfaces present ({nums})')
    if nums and nums != list(range(len(nums))):
        P.append(f'interface numbers not 0..{len(nums) - 1}: {nums}')
    for n in nums:
        if (n, 0) not in m['interfaces']:
            P.append(f'interface {n} has no alternate setting 0')
    for (n, a), it in sorted(m['interfaces'].items()):
        if len(it['eps']) != it['neps']:
            P.append(f'interface {n} alt {a}: bNumEndpoints {it["neps"]}, {len(it["eps"])} endpoint descriptors')
        addrs = [e['addr'] for e in it['eps']]
        if len(set(addrs)) != len(addrs):
            P.append(f'interface {n} alt {a}: endpoint address used twice {addrs}')
    owner = {}
    for (n, a), it in m['interfaces'].items():
        for e in it['eps']:
            o = owner.setdefault(e['addr'], n)
            if o != n:
                P.append(f'endpoint {e["addr"]:#04x} in interfaces {o} and {n}')
            m['endpoints'].setdefault(e['addr'], []).append(e)
    for iad in m['iads']:
        rng = range(iad['first'], iad['first'] + iad['count'])
        if iad['count'] < 1 or any(i not in nums for i in rng):
            P.append(f'IAD {iad["first"]}+{iad["count"]}: interfaces missing')
        else:
            c = m['interfaces'][(iad['first'], 0)]['cls']
            if c != iad['cls']:
                P.append(f'IAD {iad["first"]}: class {iad["cls"]} but the first interface is class {c}')
    _audio(m, ac_hdr, speed, P)
    _midi(m, P)
    return m, P


def _check_ep(ep, speed, P):
    n, t, mps = ep['addr'], ep['type'], ep['mps']
    nm = f'endpoint {n:#04x}'
    if n & 0x70 or n & 0x0F == 0:
        P.append(f'{nm}: bad address')
    if t == 0:
        P.append(f'{nm}: control type in an interface')
    hs = speed == 'high'
    if t == 1:
        lim = 1024 if hs else 1023
        if mps > lim:
            P.append(f'{nm}: iso max packet {mps} > {lim}')
        if not hs and ep['mult'] > 1:
            P.append(f'{nm}: additional transactions on a full-speed endpoint')
        if not 1 <= ep['interval'] <= 16:
            P.append(f'{nm}: iso bInterval {ep["interval"]} (1..16)')
    elif t == 2:
        ok = (512,) if hs else (8, 16, 32, 64)
        if mps not in ok:
            P.append(f'{nm}: bulk max packet {mps} at {speed} speed (allowed {ok})')
    elif t == 3:
        lim = 1024 if hs else 64
        if mps > lim:
            P.append(f'{nm}: interrupt max packet {mps} > {lim}')
        if hs and not 1 <= ep['interval'] <= 16:
            P.append(f'{nm}: interrupt bInterval {ep["interval"]} (1..16 at high speed)')
        if not hs and ep['interval'] == 0:
            P.append(f'{nm}: interrupt bInterval 0')


def _audio(m, ac_hdr, speed, P):
    au = m['audio']
    acs = [it for it in m['interfaces'].values() if it['cls'] == 1 and it['sub'] == 1]
    if not acs:
        return
    if ac_hdr is None:
        P.append('audio: control interface without a header')
        return
    off, h, it = ac_hdr
    v2 = it['proto'] == 0x20
    au['version'] = 2 if v2 else 1
    bcd = struct.unpack_from('<H', h, 3)[0]
    if bcd != (0x200 if v2 else 0x100):
        P.append(f'audio: header bcdADC {bcd:#06x} for UAC{au["version"]}')
    cs_total = sum(len(d) for d in it['cs'])
    hdr_total = struct.unpack_from('<H', h, 6 if v2 else 5)[0]
    if hdr_total != cs_total:
        P.append(f'audio: header wTotalLength {hdr_total}, class descriptors of the control interface {cs_total}')
    if not v2:
        n = h[7]
        listed = list(h[8:8 + n])
        streaming = sorted({k[0] for k, i in m['interfaces'].items() if i['cls'] == 1 and i['sub'] == 2})
        if sorted(listed) != streaming:
            P.append(f'audio: header lists streaming interfaces {listed}, the config has {streaming}')
    ent = au['entities']
    for d in it['cs']:
        st = d[2]
        if v2 and st == 0x0A:                    # clock source
            ent[d[3]] = ('clock', d)
            au['clocks'].add(d[3])
        elif st == 0x02:                         # input terminal
            ent[d[3]] = ('it', d)
        elif st == 0x03:                         # output terminal
            ent[d[3]] = ('ot', d)
        elif st in (0x04, 0x05, 0x06, 0x07, 0x08) or (v2 and st in (0x0B, 0x0C, 0x0D)):
            ent[d[3]] = ('unit', d)
    ids = [d[3] for d in it['cs'] if d[2] != 1]
    if len(ids) != len(set(ids)):
        P.append(f'audio: entity IDs repeat {ids}')
    for eid, (kind, d) in ent.items():
        if kind == 'ot':
            src = d[7]
            if src not in ent:
                P.append(f'audio: output terminal {eid} source {src} missing')
            if v2 and d[8] not in au['clocks']:
                P.append(f'audio: output terminal {eid} clock {d[8]} is not a clock source')
        if kind == 'it' and v2 and d[7] not in au['clocks']:
            P.append(f'audio: input terminal {eid} clock {d[7]} is not a clock source')
        if kind == 'unit' and d[2] == 0x06:      # feature unit: source
            if d[4] not in ent:
                P.append(f'audio: feature unit {eid} source {d[4]} missing')
    # streaming interfaces
    for (n, a), si in sorted(m['interfaces'].items()):
        if si['cls'] != 1 or si['sub'] != 2:
            continue
        if a == 0:
            if si['eps']:
                P.append(f'audio streaming {n}: alternate 0 has endpoints (it must be zero-bandwidth)')
            continue
        gen = [d for d in si['cs'] if d[2] == 1]
        fmt = [d for d in si['cs'] if d[2] == 2]
        if not gen or not fmt:
            P.append(f'audio streaming {n} alt {a}: general / format descriptor missing')
            continue
        g, f = gen[0], fmt[0]
        link = g[3]
        if link not in ent or ent[link][0] not in ('it', 'ot'):
            P.append(f'audio streaming {n} alt {a}: terminal link {link} is not a terminal')
        if v2:
            chans = g[10]
            sub, bits = f[4], f[5]
            rates = None
            if link in ent and ent[link][0] == 'it' and ent[link][1][2] == 2:
                pass
        else:
            chans, sub, bits = f[4], f[5], f[6]
            nf = f[7]
            rates = [int.from_bytes(f[8 + 3 * i:11 + 3 * i], 'little') for i in range(nf)] if nf else \
                [int.from_bytes(f[8:11], 'little'), int.from_bytes(f[11:14], 'little')]
        if bits > 8 * sub:
            P.append(f'audio streaming {n} alt {a}: {bits} bits in a {sub}-byte slot')
        data_eps = [e for e in si['eps'] if e['usage'] in (0, 2) and e['type'] == 1]   # 2: implicit feedback data
        fb_eps = [e for e in si['eps'] if e['usage'] == 1]
        if len(data_eps) != 1:
            P.append(f'audio streaming {n} alt {a}: {len(data_eps)} iso data endpoints')
            continue
        de = data_eps[0]
        tdir = 'in' if de['addr'] & 0x80 else 'out'
        per = 8000 if speed == 'high' and de['interval'] else 1000
        if speed == 'high':
            per = 8000 // (1 << (de['interval'] - 1))
        need = (-(-44100 // per) + 1) * chans * sub
        if de['mps'] * (de['mult'] if speed == 'high' else 1) < need:
            P.append(f'audio streaming {n} alt {a}: endpoint {de["addr"]:#04x} max packet {de["mps"]} < {need} '
                     f'(44.1 kHz + one frame, {chans} x {sub} B)')
        if not de['cs']:
            P.append(f'audio streaming {n} alt {a}: endpoint {de["addr"]:#04x} has no class endpoint descriptor')
        if not v2 and de['len'] != 9:
            P.append(f'audio streaming {n} alt {a}: UAC1 endpoint {de["addr"]:#04x} descriptor is {de["len"]} bytes (9)')
        if de['sync'] == 1 and tdir == 'out':
            if not fb_eps:
                P.append(f'audio streaming {n} alt {a}: async OUT endpoint without a feedback endpoint')
            else:
                fe = fb_eps[0]
                want = 4 if speed == 'high' else 3
                if fe['mps'] < want:
                    P.append(f'audio streaming {n} alt {a}: feedback endpoint max packet {fe["mps"]} < {want}')
                if not fe['addr'] & 0x80 or fe['addr'] & 0xF == de['addr'] & 0xF and False:
                    P.append(f'audio streaming {n} alt {a}: feedback endpoint {fe["addr"]:#04x} is not IN')
                if not v2:
                    if de['synch'] != fe['addr']:
                        P.append(f'audio streaming {n} alt {a}: bSynchAddress {de["synch"]:#04x}, feedback is '
                                 f'{fe["addr"]:#04x}')
                    if fe['len'] != 9 or not 1 <= (fe['refresh'] or 0) <= 9:
                        P.append(f'audio streaming {n} alt {a}: UAC1 feedback endpoint bRefresh {fe["refresh"]}')
        au['as_ifs'][(n, a)] = dict(dir=tdir, ep=de, fb=fb_eps[0] if fb_eps else None, chans=chans, sub=sub,
                                    bits=bits, link=link, rates=rates)


def _midi(m, P):
    for (n, a), it in m['interfaces'].items():
        if it['cls'] == 1 and it['sub'] == 3:
            jacks = {d[4]: d for d in it['cs'] if d[2] in (2, 3)}
            for e in it['eps']:
                cs = [d for d in e['cs'] if d[2] == 1]
                if not cs:
                    P.append(f'MIDI {n}: endpoint {e["addr"]:#04x} without its class descriptor')
                    continue
                for j in cs[0][4:4 + cs[0][3]]:
                    if j not in jacks:
                        P.append(f'MIDI {n}: endpoint {e["addr"]:#04x} names jack {j}, not present')
            m['midi'].append(dict(iface=n, eps=it['eps']))


def check_device(d, speed):
    P = []
    if len(d) != 18 or d[0] != 18 or d[1] != DT_DEVICE:
        return ['device descriptor: not 18 bytes / type 1']
    bcd, cls, sub, proto, mp0, vid, pid, rel, im, ip, isn, ncfg = struct.unpack_from('<HBBBBHHHBBBB', d, 2)
    if mp0 not in (8, 16, 32, 64) or speed == 'high' and mp0 != 64:
        P.append(f'device: bMaxPacketSize0 {mp0} at {speed} speed')
    if ncfg < 1:
        P.append('device: no configuration')
    if speed == 'high' and bcd < 0x200:
        P.append(f'device: bcdUSB {bcd:#06x} at high speed')
    return P


# ---------------------------------------------------------------------------------------------------------------
class UsbHost:
    def __init__(self, vp, ctl, log=None):
        self.vp, self.ctl = vp, ctl
        self.hs = ctl.speed == 'high'
        self.uframe = 0
        self.fcount = 0                 # (micro)frames of this device's speed: stream / poll intervals count these
        self.state = 'detached'
        self.since = 0
        self.jobs = []                  # control transfer generators: (gen, result dict)
        self.streams = []
        self.polls = []                 # bulk / interrupt IN endpoints: (ep, interval, sink)
        self.outq = {}                  # ep -> [bytes] bulk OUT packets to send
        self.events = []                # (ms, text)
        self.problems = []
        self.mp0 = 8
        self.address = 0
        self.next_address = 1
        self.dev = None
        self.config = None
        self.cfg_model = None
        self.strings = {}
        self.enumerations = 0
        self.auto = True               # enumerate on attach
        self.stats = Counter()
        self.log = log
        vp.subticks.append(self.subtick)

    # ---- time --------------------------------------------------------------------------------------------------
    def ms(self):
        return self.uframe / 8

    def note(self, text):
        self.events.append((self.ms(), text))
        if self.log:
            self.log(f'[usb {self.ms():9.3f} ms] {text}')

    def subtick(self, vp, k):
        self.uframe += 1
        if not self.hs and k != self.vp.SLICES - 1:
            return
        self._frame()

    def _frame(self):
        c = self.ctl
        self.fcount += 1
        con = c.connected()
        if self.state == 'detached':
            if con:
                self.state, self.since = 'debounce', self.ms()
                self.note('device connected (pull-up on)')
            return
        if not con:
            self.note(f'device left the bus (state {self.state})')
            self.state = 'detached'
            self.jobs.clear()
            for s in self.streams:
                s.active = False
            self.address = 0
            return
        if self.state == 'debounce':
            if self.ms() - self.since >= 100:
                self.state = 'reset'
                self.note('bus reset')
                c.bus_reset()
                self.state, self.since = 'resetwait', self.ms()
            return
        if self.state == 'resetwait':
            if self.ms() - self.since >= 10:
                self.state = 'default'
                if self.auto:
                    self.submit(self._enumerate())
            return
        c.frame(self.fcount)
        self.vp.service_irqs()
        for s in self.streams:
            if s.active and s.due(self.fcount):
                s.service(self)
                self.vp.service_irqs()
        for ep, iv, sink in self.polls:
            if self.fcount % iv == 0:
                r = c.in_token(ep & 0xF)
                self.vp.service_irqs()
                if isinstance(r, bytes):
                    sink(r)
        for ep, q in self.outq.items():
            if q:
                r = c.out_token(ep, q[0])
                self.vp.service_irqs()
                if r == 'ack':
                    q.pop(0)
                elif r == 'stall':
                    self.note(f'bulk OUT {ep} stalled')
                    q.clear()
        budget = 8 if self.hs else 12
        while self.jobs and budget > 0:
            gen, res = self.jobs[0]
            try:
                used = next(gen)
                budget -= used or 1
                if used == 0:          # NAK: try again next (micro)frame
                    break
            except StopIteration as e:
                res['done'], res['value'] = True, e.value
                self.jobs.pop(0)
            except (Stall, Timeout) as e:
                res['done'], res['error'] = True, e
                self.jobs.pop(0)
                self.note(f'request failed: {e}')
                if self.state != 'configured':
                    self.problems.append(f'enumeration failed: {e}')
        c.end_frame()

    # ---- control transfers --------------------------------------------------------------------------------------
    def submit(self, gen):
        res = dict(done=False)
        self.jobs.append((gen, res))
        return res

    def control(self, rt, rq, val=0, idx=0, ln=0, data=b''):
        """generator: one control transfer; returns the IN data (or b'' for OUT / no data). Yields per
        transaction: 1 = done one, 0 = NAK'd (wait for the next frame)."""
        c, vp = self.ctl, self.vp
        start = self.ms()
        pkt = struct.pack('<BBHHH', rt, rq, val, idx, ln if rt & 0x80 else len(data))

        def timed_out():
            if self.ms() - start > 5000:
                raise Timeout(f'request {rt:#04x} {rq} {val:#06x} {idx:#06x}: no answer in 5 s')
        while True:
            r = c.setup(0, pkt)
            vp.service_irqs()
            if r == 'ack':
                break
            timed_out()
            yield 0
        yield 1
        out = b''
        if rt & 0x80:
            while len(out) < ln:
                r = c.in_token(0)
                vp.service_irqs()
                if r == 'stall':
                    raise Stall(f'request {rt:#04x} {rq} {val:#06x} {idx:#06x} stalled (data)')
                if r in ('nak', None):
                    timed_out()
                    yield 0
                    continue
                out += r
                if len(r) > self.mp0:
                    self.problems.append(f'EP0 IN packet {len(r)} B > bMaxPacketSize0 {self.mp0}')
                if len(r) < self.mp0:
                    break
                yield 1
            if len(out) > ln:
                self.problems.append(f'request {rq} {val:#06x}: {len(out)} B returned for wLength {ln}')
            while True:                        # status: OUT ZLP
                r = c.out_token(0, b'')
                vp.service_irqs()
                if r == 'ack':
                    break
                if r == 'stall':
                    raise Stall(f'request {rq} {val:#06x}: status stalled')
                timed_out()
                yield 0
            return out
        for i in range(0, len(data), self.mp0):
            chunk = data[i:i + self.mp0]
            while True:
                r = c.out_token(0, chunk)
                vp.service_irqs()
                if r == 'ack':
                    break
                if r == 'stall':
                    raise Stall(f'request {rt:#04x} {rq} {val:#06x} {idx:#06x} stalled (data)')
                timed_out()
                yield 0
            yield 1
        while True:                            # status: IN ZLP
            r = c.in_token(0)
            vp.service_irqs()
            if r == 'stall':
                raise Stall(f'request {rt:#04x} {rq} {val:#06x} {idx:#06x} stalled')
            if isinstance(r, bytes):
                if r:
                    self.problems.append(f'request {rq}: status stage carried {len(r)} B')
                break
            timed_out()
            yield 0
        return b''

    def _enumerate(self):
        self.enumerations += 1
        n = self.enumerations
        self.note(f'enumeration {n}')
        self.mp0 = 64                   # Linux / Windows read the first descriptor assuming 64
        d8 = yield from self.control(0x80, GET_DESCRIPTOR, DT_DEVICE << 8, 0, 64)   # Windows: 64 at address 0
        if len(d8) < 8:
            self.problems.append(f'device descriptor at address 0: {len(d8)} B')
            return False
        self.mp0 = d8[7]
        addr = self.next_address
        self.next_address = self.next_address % 127 + 1
        yield from self.control(0x00, SET_ADDRESS, addr)
        t = self.ms()
        while self.ms() - t < 2:
            yield 0
        got = self.ctl.address()
        if got != addr:
            self.problems.append(f'SET_ADDRESS {addr}: the controller has address {got}')
        self.address = addr
        dev = yield from self.control(0x80, GET_DESCRIPTOR, DT_DEVICE << 8, 0, 18)
        self.dev = dev
        self.problems += check_device(dev, self.ctl.speed)
        c9 = yield from self.control(0x80, GET_DESCRIPTOR, DT_CONFIG << 8, 0, 9)
        total = struct.unpack_from('<H', c9, 2)[0] if len(c9) >= 4 else 9
        cfg = yield from self.control(0x80, GET_DESCRIPTOR, DT_CONFIG << 8, 0, total)
        self.config = cfg
        self.cfg_model, P = parse_config(cfg, self.ctl.speed)
        self.problems += P
        for i in (0, dev[14], dev[15], dev[16]) if len(dev) == 18 else (0,):
            if i or not self.strings:
                try:
                    s = yield from self.control(0x80, GET_DESCRIPTOR, DT_STRING << 8 | i, 0x0409 if i else 0, 255)
                    self.strings[i] = s[2:].decode('utf-16-le', 'replace') if i else s
                    if s and s[0] != len(s):
                        self.problems.append(f'string {i}: bLength {s[0]}, {len(s)} B came')
                except Stall:
                    if i:
                        self.problems.append(f'string {i} named by the device descriptor stalls')
        if self.hs or (len(dev) == 18 and struct.unpack_from('<H', dev, 2)[0] >= 0x200):
            try:
                q = yield from self.control(0x80, GET_DESCRIPTOR, DT_QUALIFIER << 8, 0, 10)
                if self.hs and len(q) != 10:
                    self.problems.append(f'device qualifier: {len(q)} B')
            except Stall:
                if self.hs:
                    self.problems.append('device qualifier stalls on a high-speed device')
        yield from self.control(0x00, SET_CONFIGURATION, self.cfg_model.get('value', 1))
        cv = yield from self.control(0x80, GET_CONFIGURATION, 0, 0, 1)
        if cv != bytes([self.cfg_model.get('value', 1)]):
            self.problems.append(f'GET_CONFIGURATION after SET: {cv.hex()}')
        self.state = 'configured'
        self.note(f'configured (address {addr}, {len(cfg)} B config)')
        return True

    # ---- helpers for tests (run the emulation until done) ---------------------------------------------------------
    def wait(self, res, run_ms, limit_ms=8000):
        t = self.ms()
        while not res['done'] and self.ms() - t < limit_ms:
            run_ms(1)
        if not res['done']:
            raise Timeout(f'host job not done in {limit_ms} ms (state {self.state})')
        if 'error' in res:
            raise res['error']
        return res.get('value')

    def request(self, run_ms, *a, **k):
        return self.wait(self.submit(self.control(*a, **k)), run_ms)

    def wait_configured(self, run_ms, limit_ms=8000, count=1):
        t = self.ms()
        while not (self.state == 'configured' and self.enumerations >= count) and self.ms() - t < limit_ms:
            run_ms(1)
        return self.state == 'configured'

    def set_interface(self, run_ms, iface, alt):
        self.request(run_ms, 0x01, SET_INTERFACE, alt, iface)


# ---------------------------------------------------------------------------------------------------------------
class IsoIn:
    """capture an iso IN data endpoint: per service the packet (bytes or None = nothing sent)"""
    def __init__(self, host, ep, interval_uf, frame_bytes):
        self.ep, self.iv, self.fb = ep, interval_uf, frame_bytes
        self.active = True
        self.packets = []               # (uframe, len or None)
        self.data = bytearray()
        self.chunks = []                # each packet's data, as a host decodes it (whole frames, the rest dropped)
        self.odd = 0                    # packets not a whole number of frames

    def due(self, uf):
        return uf % self.iv == 0

    def service(self, host):
        r = host.ctl.in_token(self.ep & 0xF, iso=True)
        n = len(r) if isinstance(r, bytes) else None
        self.packets.append((host.fcount, n))
        if n == 0 and os.environ.get('VPLAY_IRQ_LATE'):   # where the CPU was when it sent an empty packet (diagnostics)
            from collections import Counter
            host.zero_at = getattr(host, 'zero_at', Counter())
            host.zero_at[(hex(host.vp.pc()), host.vp.ipsr, host.vp.irq_masked())] += 1
        if n:
            if n % self.fb:
                self.odd += 1
            self.data += r
            self.chunks.append(r)


class IsoOut:
    """play an iso OUT endpoint: frames per packet from the feedback value (async) or nominal; source(i) -> bytes of
    frame i. fb: the feedback IsoFeedback or None."""
    def __init__(self, host, ep, interval_uf, nominal, source, fb=None, maxpkt=1024, frame_bytes=4):
        self.ep, self.iv, self.nominal, self.source, self.fb = ep, interval_uf, nominal, source, fb
        self.maxpkt, self.frame_bytes = maxpkt, frame_bytes
        self.active = True
        self.acc = 0.0
        self.sent = 0                   # frames offered
        self.taken = 0                  # frames the device accepted (ack)
        self.dropped = []               # (uframe, first frame, n)
        self.sizes = Counter()

    def due(self, uf):
        return uf % self.iv == 0

    def service(self, host):
        rate = self.fb.value if self.fb and self.fb.value else self.nominal
        self.acc += rate
        n = int(self.acc)
        self.acc -= n
        n = min(n, self.maxpkt // self.frame_bytes)
        data = b''.join(self.source(self.sent + i) for i in range(n))
        r = host.ctl.out_token(self.ep & 0xF, data, iso=True)
        if r == 'ack':
            self.taken += n
        else:
            self.dropped.append((host.fcount, self.sent, n))
        self.sizes[n] += 1
        self.sent += n


class IsoFeedback:
    """read the feedback endpoint every interval; value in frames per (micro)frame of the data endpoint"""
    def __init__(self, host, ep, interval_uf, fmt):
        self.ep, self.iv, self.fmt = ep, interval_uf, fmt     # fmt '16.16' (4 B) or '10.14' (3 B)
        self.active = True
        self.value = None
        self.history = []               # (uframe, raw bytes, value)
        self.empty = 0

    def due(self, uf):
        return uf % self.iv == 0

    def service(self, host):
        r = host.ctl.in_token(self.ep & 0xF, iso=True)
        if not isinstance(r, bytes) or not r:
            self.empty += 1
            return
        if len(r) >= 4 and self.fmt == '16.16':
            v = struct.unpack_from('<I', r)[0] / 65536
        elif len(r) >= 3:
            raw = int.from_bytes(r[:3], 'little')
            v = raw / (1 << 14) if self.fmt == '10.14' else raw / 65536
        else:
            self.empty += 1
            return
        self.history.append((host.fcount, bytes(r), v))
        self.value = v
