"""Progress of long jobs (builds, test runs, engine scans) for the live viewer's Jobs strip (vdev/viewer.py /jobs):
each job writes one small JSON file into $VPLAY_JOBS (default /tmp/vplay-jobs) and prints the same line to its log.

    job = Job('build playplus-1.3.0', total=4)
    job.step('compile') ... job.step('verify') ... job.done()"""
import json
import os
import time

DIR = os.environ.get('VPLAY_JOBS', '/tmp/vplay-jobs')


class Job:
    def __init__(self, name, total):
        self.name, self.total, self.n, self.t0 = name, max(int(total), 1), 0, time.time()
        self.path = os.path.join(DIR, ''.join(c if c.isalnum() else '_' for c in name) + '.json')
        os.makedirs(DIR, exist_ok=True)
        self.hist = os.path.join(DIR, '_durations.json')  # the last run's length per job name: a better ETA for
        try:                                             # jobs whose steps take very different times (builds)
            self.last = json.load(open(self.hist)).get(name)
        except (OSError, ValueError):
            self.last = None
        self._write('starting')

    def _write(self, label, state='running'):
        el = time.time() - self.t0
        eta = max(self.last - el, 0) if self.last else el / self.n * (self.total - self.n) if self.n else None
        rec = dict(name=self.name, done=self.n, total=self.total, label=label, state=state, elapsed=round(el),
                   eta=None if eta is None else round(eta), updated=time.time(), pid=os.getpid())
        tmp = self.path + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(rec, f)
        os.replace(tmp, self.path)
        bar = '#' * (20 * self.n // self.total)
        print(f'[{bar:<20}] {self.n}/{self.total} {label}' + (f'  ~{round(eta / 60)} min left' if eta else ''), flush=True)

    def step(self, label=''):
        self._write(label)
        self.n += 1

    def done(self, label='done'):
        self.n = self.total
        self._write(label, 'done')
        try:
            h = json.load(open(self.hist))
        except (OSError, ValueError):
            h = {}
        h[self.name] = round(time.time() - self.t0)
        with open(self.hist, 'w') as f:
            json.dump(h, f)


def jobs(max_age=3600):
    """the jobs written in the last hour; a running one whose process is gone shows as stopped"""
    out = []
    if not os.path.isdir(DIR):
        return out
    for fn in sorted(os.listdir(DIR)):
        if not fn.endswith('.json') or fn.startswith('_'):
            continue
        try:
            rec = json.load(open(os.path.join(DIR, fn)))
        except (OSError, ValueError):
            continue
        if time.time() - rec.get('updated', 0) > max_age:
            continue
        if rec.get('state') == 'running':
            try:
                os.kill(rec['pid'], 0)
            except OSError:
                rec['state'] = 'stopped'
        out.append(rec)
    return out
