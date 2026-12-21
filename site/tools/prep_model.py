"""Split the Shapr3D Play GLB (one unnamed mesh per material, Y-up, metres) into named parts.
Usage: python -I prep_model.py in.glb out.glb   (pip: trimesh scipy networkx)
Then:  gltf-transform weld out.glb w.glb && gltf-transform simplify w.glb s.glb --ratio 0 --error 0.003 &&
       gltf-transform meshopt s.glb site/model/play.glb   (261 KB)
Nodes: pad_r{0-7}_c{0-19} (row 0 = top), knob_{0-14} (row-major from top-left), encoder,
key_left_{0,1}, key_soft_{0-2}, key_menu_{0-5}, screen, body, panel. Each moving part's origin
is its own top-centre, so knobs turn about their axis and pads press along Y."""
import sys, numpy as np, trimesh

src, dst = sys.argv[1], sys.argv[2]
s = trimesh.load(src)
out = trimesh.Scene()

def add(name, mesh):
    c = mesh.bounds.mean(0); c[1] = mesh.bounds[1][1]
    mesh = mesh.copy(); mesh.apply_translation(-c)
    out.add_geometry(mesh, node_name=name, geom_name=name,
                     transform=trimesh.transformations.translation_matrix(c))

def groups(mesh, eps=0.0005):
    """Connected components merged when their XZ boxes overlap: one group per physical part."""
    parts = mesh.split(only_watertight=False)
    b = np.array([[p.bounds[0][0], p.bounds[0][2], p.bounds[1][0], p.bounds[1][2]] for p in parts])
    lab = list(range(len(parts)))
    def root(i):
        while lab[i] != i: lab[i] = lab[lab[i]]; i = lab[i]
        return i
    for i in range(len(parts)):
        hit = np.nonzero((b[:, 0] <= b[i, 2] + eps) & (b[:, 2] >= b[i, 0] - eps) &
                         (b[:, 1] <= b[i, 3] + eps) & (b[:, 3] >= b[i, 1] - eps))[0]
        for j in hit: lab[root(j)] = root(i)
    d = {}
    for i, p in enumerate(parts): d.setdefault(root(i), []).append(p)
    return [trimesh.util.concatenate(v) for v in d.values()]

def bins(v, gap=0.004):
    o = np.sort(v); return np.searchsorted(o[1:][np.diff(o) > gap], v, side='right')

kind = {k: [] for k in ('pad', 'knob', 'encoder', 'key')}
for n in s.graph.nodes_geometry:
    T, g = s.graph[n]
    m = s.geometry[g].copy(); m.apply_transform(T)
    rest = []
    for p in groups(m):
        ex, ey, ez = p.extents * 1000
        if 8 < ex < 11 and 8 < ez < 11 and ey < 2: kind['pad'].append(p)
        elif 10 < ex < 12 and ey > 8: kind['knob'].append(p)
        elif 12.5 < ex < 15 and ey > 8: kind['encoder'].append(p)
        elif 13 < ex < 16 and 13 < ez < 16 and ey < 5: kind['key'].append(p)
        else: rest.append(p)
    if rest:
        r = trimesh.util.concatenate(rest); ex, ey, ez = r.extents * 1000
        add('screen' if ex < 80 else 'body' if ey > 10 else 'panel', r)

pads, knobs, keys = kind['pad'], kind['knob'], kind['key']
assert (len(pads), len(knobs), len(kind['encoder']), len(keys)) == (160, 15, 1, 11), \
    (len(pads), len(knobs), len(kind['encoder']), len(keys))
c = np.array([p.bounds.mean(0) for p in pads])
for p, r, k in zip(pads, bins(c[:, 2]), bins(c[:, 0])): add(f'pad_r{r}_c{k}', p)
c = np.array([p.bounds.mean(0) for p in knobs])
for p, r, k in zip(knobs, bins(c[:, 2]), bins(c[:, 0])): add(f'knob_{r * 5 + k}', p)
add('encoder', kind['encoder'][0])
c = np.array([p.bounds.mean(0) for p in keys]) * 1000
for name, sel in [('key_left', c[:, 0] < -110), ('key_soft', (c[:, 0] > -110) & (c[:, 0] < 0)), ('key_menu', c[:, 0] > 80)]:
    idx = sorted(np.nonzero(sel)[0], key=lambda i: (round(c[i, 2] / 5), c[i, 0]))
    for j, i in enumerate(idx): add(f'{name}_{j}', keys[i])
out.export(dst)
print(sorted(n for n in out.graph.nodes_geometry if not n.startswith('pad')))
