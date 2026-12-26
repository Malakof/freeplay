// The 3D Play. Everything on its screen and pads is replayed from the virtual Play running FreePlay (site/screens/rec:
// per scene one sprite sheet, a stopped frame and the playing frames over one 16-step loop, plus all 160 pad LEDs per
// frame). It follows the page: each section has its act (scene or cycle of scenes, camera shot). Touching the
// model switches between recorded scenes the way the device would: knobs open their page, the middle key under the
// screen is Play / Stop, Back, Perform (hold an effect pad), the encoder opens the Menu.
import * as THREE from '../vendor/three.min.js';   // three r187, only the parts used (site/tools/three-entry.js)
const { GLTFLoader, MeshoptDecoder, toCreasedNormals } = THREE;

const STEPS = 8;                                   // 16ths per second at 120 BPM, as recorded
const SW = 320, SH = 240, GUT = 8, COLS = 5;      // sheet frames and their gutter, as site/tools/pack_rec.py writes them
const CW = SW + 2 * GUT, CH = SH + 2 * GUT;
const KEEP = 6;                                    // decoded scenes kept on the GPU

// Acts (one per section): a scene, or a cycle of scenes every `dt` s. `stopped`: the sequence pauses there.
const ACTS = {
  hero:   { scene: 'hero_song' },                // one take: home playing, a tour of pages (the Matrix and the isometric keyboard
                                                 // on the pads), home again; home shows until it has loaded
  slicer: { scene: 'slicer_demo' },               // one take: knob 7 picks the slices, PLACE writes them, Play
  mod:    { scene: 'mod_demo' },                 // one take: LFO 1's shape, then patching on the pad Matrix
  sound:  { scene: 'sound_demo' },               // one take: a slow LFO sways the cutoff; TYPE, then SLOPE, on their keys
  chance: { cycle: ['chance1', 'chance2', 'chance3', 'k9'], dt: 3 },   // the three pairs on one trig, then Randomize
  knobs:  { cycle: ['k7', 'k12', 'k0', 'k3', 'k6'], dt: 2.8 },
  files:  { scene: 'long_demo' },                // one take: a 12 s sample played once through on Start/End
  more:   { cycle: ['arp', 'usb_audio', 'cc_names', 'synth'], dt: 3 },
  colour: { scene: 'colour_demo' },              // one take: Track Colors live on the pads, then Stock and back
  saver:  { scene: 'saver_life', stopped: true },  // the page's switch picks the style (saver())
  outro:  { scene: 'song' },                      // And more: a song played on it, quietly behind the list
};

// Camera shots: look-at point, view direction, radius to fit.
const SHOTS = {
  hero:   { at: [-0.028, 0, -0.005], dir: [-0.12, 0.84, 0.53], r: 0.14 },   // from the front left: the screen near, the 16 step columns
  slicer: { at: [-0.027, 0.002, -0.036], dir: [0.04, 0.88, 0.47], r: 0.1 },   // screen, encoder, knob 7 and the first row of pads
  mod:    { at: [-0.032, 0.002, -0.02], dir: [0.04, 0.88, 0.47], r: 0.108 },     // screen, left keys and the pad Matrix (rows 0-5)
  sound:  { at: [-0.055, 0.003, -0.05], dir: [0.04, 0.88, 0.47], r: 0.085 },  // screen, its keys, the encoder, Filter
  chance: { at: [-0.075, 0.003, -0.058], dir: [0.22, 0.88, 0.42], r: 0.072 },
  knobs:  { at: [-0.025, 0.006, -0.058], dir: [0.12, 0.85, 0.55], r: 0.088 },
  files:  { at: [-0.07, 0.003, -0.05], dir: [0.04, 0.88, 0.47], r: 0.072 },   // the Start/End page and Play
  more:   { at: [-0.075, 0.003, -0.06], dir: [-0.1, 0.9, 0.45], r: 0.075 },
  colour: { at: [-0.025, 0.0, 0.0], dir: [0.04, 0.88, 0.47], r: 0.14 },      // the screen and the whole grid
  saver:  { at: [-0.08, 0.003, -0.0625], dir: [0.05, 0.9, 0.45], r: 0.05 },
  outro:  { at: [0, 0, 0.004], dir: [0.12, 0.86, 0.5], r: 0.2 },
};
for (const k in SHOTS) { const s = SHOTS[k]; s.at = new THREE.Vector3(...s.at); s.dir = new THREE.Vector3(...s.dir).normalize(); }

// critically damped spring, exact for any frame time: x eases to g with no overshoot, its speed carried across goals
const spring = (x, v, g, w, dt) => { const e = Math.exp(-w * dt), d = x - g, c = v + w * d; return [g + (d + c * dt) * e, (v - w * c * dt) * e]; };

export async function createPlay(canvas, { model, screens, mobile }) {
  const base = `${screens}/rec`;
  const REC = await fetch(`${base}/rec.json`).then(r => r.json());
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  r.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1.05;   // product colours stay true
  r.shadowMap.enabled = !mobile; r.shadowMap.type = THREE.VSMShadowMap;   // smooth soft shadows (no per-pixel noise)
  const scene = new THREE.Scene();
  const aniso = Math.min(8, r.capabilities.getMaxAnisotropy());

  // lighting: a dark studio with soft boxes (image-based: a broad, soft sheen on the matte parts, highlights on the glass) and a
  // key light for the shadows
  const studio = new THREE.Scene(), glow = (w, h, c, x, y, z, rx, ry) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(...c), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.rotation.set(rx, ry, 0); studio.add(m);
  };
  const room = new THREE.Mesh(new THREE.BoxGeometry(12, 7, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.018, 0.017, 0.016), side: THREE.BackSide }));
  room.position.y = 2.5; studio.add(room);
  glow(5, 3.2, [5.2, 5.1, 5], -0.6, 5, -2.4, Math.PI / 2, 0);          // overhead soft box, behind: a sheen on tops and the panel
  glow(0.7, 4, [2.6, 2.6, 2.8], -5.5, 2.2, 0.5, 0, Math.PI / 2);       // a strip on the left
  glow(3.5, 1.4, [2.2, 1.75, 1.4], 3.5, 1.8, -5.5, 0, 0);             // warm kicker behind, right
  glow(6, 0.8, [0.9, 0.9, 0.95], 0, 1.2, 5.5, 0, 0);                   // a low fill line in front: the near edges
  const pm = new THREE.PMREMGenerator(r);
  scene.environment = pm.fromScene(studio, 0.02).texture; pm.dispose();
  scene.environmentIntensity = 0.75;
  const cam = new THREE.PerspectiveCamera(30, 1, 0.03, 3);
  const key = new THREE.DirectionalLight('#fff6ee', 1.7); key.position.set(-0.3, 0.75, 0.32);
  const rim = new THREE.DirectionalLight('#ffe3cc', 0.9); rim.position.set(0.45, 0.3, -0.5);
  scene.add(key, rim);
  if (!mobile) {
    key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 10; key.shadow.blurSamples = 16; key.shadow.bias = -0.0004;
    Object.assign(key.shadow.camera, { left: -0.2, right: 0.2, top: 0.2, bottom: -0.2, near: 0.3, far: 1.6 });
  }

  // the model; knobs and keys matte black, the Play key orange. Its meshes carry no normals: smooth ones are made
  // here, kept sharp across real edges; the knobs are turned anew (smooth, a rounded top edge)
  const dev = new THREE.Group(); scene.add(dev);
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(model);
  const M = (c, x) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.5, ...x });
  // colours and finish from photos of the user's Play+: near-black matte panel, soft dark keys, coral Play key,
  // smooth matte black knobs, warm light-grey silicone pads
  const mat = { body: M('#1c1c1e', { roughness: 0.72 }), screen: M('#030303', { roughness: 0.3 }),
    matte: M('#242426', { roughness: 0.8, emissive: '#000' }), knob: M('#19191a', { roughness: 0.82, emissive: '#000' }),
    play: M('#e2685a', { roughness: 0.78, emissive: '#000' }) };   // all hardware is matte: only the screen glass shines
  mat.panel = mat.body;
  const PAD = new THREE.Color('#a29f99'), DARK = new THREE.Color('#121212');
  const pads = [], parts = [];
  let screenMesh, bodyMesh; const shell = [];
  const turned = (R, Hh, f) => {                     // a knob's profile (local units): straight side, rounded top edge, flat top
    const P = [new THREE.Vector2(R, -Hh), new THREE.Vector2(R * 0.995, Hh - f)];
    for (let i = 1; i <= 10; i++) { const a = i / 10 * Math.PI / 2; P.push(new THREE.Vector2(R * 0.995 - f + f * Math.cos(a), Hh - f + f * Math.sin(a))); }
    P.push(new THREE.Vector2(0, Hh));
    return new THREE.LatheGeometry(P, 96);
  };
  const canvasTex = (w, h, draw, alpha) => {
    const c = Object.assign(document.createElement('canvas'), { width: w, height: h });
    draw(c.getContext('2d', { alpha: !!alpha }), w, h);
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; return t;
  };
  const pixTex = (w, f) => canvasTex(w, w, g => {   // a texture from f(x, y) in -1..1 -> [rgb, a] (pixel by pixel: canvas gradients dither)
    const d = g.createImageData(w, w);
    for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) { const [c, a] = f((x + 0.5) / w * 2 - 1, (y + 0.5) / w * 2 - 1), o = (y * w + x) * 4; d.data[o] = d.data[o + 1] = d.data[o + 2] = c; d.data[o + 3] = a; }
    g.putImageData(d, 0, 0);
  }, true);
  // a lit pad is silicone over an LED: brightest in the middle, softer towards its edges and sides
  const diffuser = pixTex(64, (x, y) => [Math.round(255 * (1 - 0.4 * Math.pow(Math.pow(x ** 4 + y ** 4, 0.25), 2.4))), 255]);
  diffuser.wrapS = diffuser.wrapT = THREE.ClampToEdgeWrapping;
  const padUV = gm => {                              // planar uv over the pad's footprint: the top fills the map, the sides take its edge
    gm.computeBoundingBox(); const b = gm.boundingBox, p = gm.attributes.position, uv = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) { uv[2 * i] = (p.getX(i) - b.min.x) / (b.max.x - b.min.x); uv[2 * i + 1] = (p.getZ(i) - b.min.z) / (b.max.z - b.min.z); }
    gm.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  };
  gltf.scene.traverse(m => {
    if (!m.isMesh) return;
    const n = m.name; m.castShadow = true; m.receiveShadow = !mobile;
    const part = (kind, extra) => { m.userData = { kind, y: m.position.y, press: 0, hover: 0, spin: 0, det: 0, rot: 0, rv: 0, ...extra }; parts.push(m); };
    if (n.startsWith('knob_') || n === 'encoder') {
      m.geometry.computeBoundingBox(); const b = m.geometry.boundingBox;
      m.geometry = turned(b.max.x, b.max.y, b.max.y * 0.2);
      m.material = mat.knob.clone(); part(n === 'encoder' ? 'encoder' : 'knob', { k: +n.slice(5) });
      return;
    }
    m.geometry = toCreasedNormals(m.geometry, THREE.MathUtils.degToRad(38));
    if (n.startsWith('pad_')) {
      const [, row, col] = n.match(/r(\d+)_c(\d+)/);
      m.material = M(PAD, { roughness: 0.85, emissive: '#000', emissiveMap: diffuser, toneMapped: false }); padUV(m.geometry);
      part('pad', { r: +row, c: +col }); pads[row * 20 + +col] = m;
    } else if (n.startsWith('key_')) {
      m.material = (n === 'key_soft_1' ? mat.play : mat.matte).clone(); part('key', { key: n.slice(4) });
    } else if (n === 'screen') { m.material = mat.screen; screenMesh = m; }
    else { m.material = mat[n] || mat.body; if (n === 'body') bodyMesh = m; if (m.material === mat.body) shell.push(m); }
  });
  dev.add(gltf.scene); dev.updateMatrixWorld(true);
  const byName = Object.fromEntries(parts.map(p => [p.name, p]));
  const TOUCH = { chance1: 'knob_4', chance2: 'key_left_1', chance3: 'key_left_1',   // Chance pairs 2 / 3: Shift + bottom key
                  arp: 'encoder', usb_audio: 'encoder', cc_names: 'encoder', synth: 'encoder' };   // menu pages: the encoder opens them

  // the top surface: a fine powder-coat grain, and contact shading baked round every pad, knob, key and the screen
  const bb = new THREE.Box3().setFromObject(bodyMesh), BW = bb.max.x - bb.min.x, BD = bb.max.z - bb.min.z;
  const AW = 1024, AH = Math.round(AW * BD / BW), X = x => (x - bb.min.x) / BW * AW, Z = z => (z - bb.min.z) / BD * AH;
  const shade = (g, box, grow, blur, a, round) => {   // a soft dark footprint: the shape drawn off canvas, its blurred shadow on it
    const x0 = X(box.min.x) - grow, z0 = Z(box.min.z) - grow, w = X(box.max.x) - X(box.min.x) + 2 * grow, d = Z(box.max.z) - Z(box.min.z) + 2 * grow;
    g.shadowColor = `rgba(0,0,0,${a})`; g.shadowBlur = blur; g.shadowOffsetX = 4 * AW;
    g.beginPath();
    if (round) g.ellipse(x0 + w / 2 - 4 * AW, z0 + d / 2, w / 2, d / 2, 0, 0, Math.PI * 2);
    else if (g.roundRect) g.roundRect(x0 - 4 * AW, z0, w, d, Math.min(w, d) * 0.18); else g.rect(x0 - 4 * AW, z0, w, d);
    g.fill();
  };
  const ao = canvasTex(AW, AH, g => {
    g.fillStyle = '#fff'; g.fillRect(0, 0, AW, AH); g.fillStyle = '#000';
    for (const p of parts) {
      const box = new THREE.Box3().setFromObject(p), k = p.userData.kind;
      if (k === 'pad') shade(g, box, 1.5, 7, 0.55);
      else if (k === 'key') shade(g, box, 2, 9, 0.6);
      else shade(g, box, 3, 22, 0.75, true);           // knobs: tall, a wider soft ring
    }
    shade(g, new THREE.Box3().setFromObject(screenMesh), 2, 8, 0.5);
  });
  ao.wrapS = ao.wrapT = THREE.ClampToEdgeWrapping;
  const grain = canvasTex(256, 256, (g, w, h) => {
    const d = g.createImageData(w, h);
    for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = 118 + Math.random() * 20; d.data[i + 3] = 255; }
    g.putImageData(d, 0, 0);
  });
  grain.repeat.set(BW * 50, BD * 50);
  for (const m of shell) {
    const p = m.geometry.attributes.position, uv = new Float32Array(p.count * 2), v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); uv[2 * i] = (v.x - bb.min.x) / BW; uv[2 * i + 1] = 1 - (v.z - bb.min.z) / BD; }
    m.geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }
  Object.assign(mat.body, { map: ao, bumpMap: grain, bumpScale: 0.22 });

  // a soft shadow on whatever the Play stands on (all devices), plus the key light's shadow on wide screens
  const dropTex = canvasTex(256, Math.round(256 * BD / BW), (g, w, h) => {
    g.shadowColor = 'rgba(0,0,0,0.85)'; g.shadowBlur = 26; g.shadowOffsetX = 4 * w; g.fillStyle = '#000';
    g.fillRect(w * 0.13 - 4 * w, h * 0.14, w * 0.74, h * 0.72);
  }, true);
  dropTex.wrapS = dropTex.wrapT = THREE.ClampToEdgeWrapping;
  const drop = new THREE.Mesh(new THREE.PlaneGeometry(BW * 1.35, BD * 1.4), new THREE.MeshBasicMaterial({ map: dropTex, transparent: true, depthWrite: false, toneMapped: false }));
  drop.rotation.x = -Math.PI / 2; drop.position.set((bb.min.x + bb.max.x) / 2, bb.min.y - 0.0004, (bb.min.z + bb.max.z) / 2 + 0.006); dev.add(drop);
  if (!mobile) {
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 1.2), new THREE.ShadowMaterial({ opacity: 0.32 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = bb.min.y - 0.0002; floor.receiveShadow = true; dev.add(floor);
  }

  // lit pads: light leaks from under each pad onto the panel, a crisp band that follows the pad's square edge and
  // fades by the middle of the gap (one additive draw for all 160; only bright LEDs throw light, dim ones just tint their pad)
  const SP = 1.3, edge = pixTex(128, (x, y) => {      // 1.5 mm out from the pad's edge: half the 3 mm gap
    const h = 1 / SP, q = Math.min(1, Math.hypot(Math.max(0, Math.abs(x) - h), Math.max(0, Math.abs(y) - h)) / (1 - h));
    return [255, Math.round(255 * Math.pow(1 - q, 2.2))];
  });
  edge.wrapS = edge.wrapT = THREE.ClampToEdgeWrapping;
  const spill = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: edge, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), 160);
  { const o = new THREE.Object3D(), black = new THREE.Color(0, 0, 0);
    for (let j = 0; j < 160; j++) {
      const pd = pads[j]; o.scale.setScalar(0);
      if (pd) { const b = new THREE.Box3().setFromObject(pd), c = b.getCenter(new THREE.Vector3()); o.position.set(c.x, bb.max.y + 0.00012, c.z); o.scale.set((b.max.x - b.min.x) * SP, 1, (b.max.z - b.min.z) * SP); }
      o.updateMatrix(); spill.setMatrixAt(j, o.matrix); spill.setColorAt(j, black);
    }
    spill.renderOrder = 3; spill.frustumCulled = false; spill.userData.gain = 0.9; dev.add(spill); }
  const scrCol = new THREE.Color(), led = new THREE.Color();

  // the printed labels under the knobs, as on the Play+ (two lines, light grey)
  const LABELS = [['Master Volume', 'Limiter'], ['Note', 'Microtune'], ['Sample', 'Folder'], ['Reverb', 'Delay'], ['Chance', 'Action'],
    ['Tempo', 'Swing'], ['Volume', 'Panning'], ['Sample Start', 'Sample End'], ['Overdrive', 'Bit Depth'], ['Randomize', 'Type'],
    ['Track Length', 'Play Mode'], ['Filter Cutoff', 'Resonance'], ['Sample Attack', 'Sample Decay'], ['Repeat Type', 'Grid'], ['Move', 'Micromove']];
  await document.fonts.load('600 58px Inter').catch(() => {});
  parts.filter(p => p.userData.kind === 'knob').forEach(k => {
    const [a, b] = LABELS[k.userData.k] || [], c = new THREE.Box3().setFromObject(k).getCenter(new THREE.Vector3());
    const t = canvasTex(512, 160, (g, w) => {
      g.textAlign = 'center';
      g.fillStyle = '#d6d4cf'; g.font = '600 56px Inter, system-ui, sans-serif'; g.fillText(a || '', w / 2, 60);
      g.fillStyle = '#b9b7b2'; g.font = '500 46px Inter, system-ui, sans-serif'; g.fillText(b || '', w / 2, 126);
    }, true);
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.colorSpace = THREE.SRGBColorSpace;
    const label = new THREE.Mesh(new THREE.PlaneGeometry(0.024, 0.0075),
      new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 0.7, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 }));
    label.rotation.x = -Math.PI / 2; label.position.set(c.x, bb.max.y + 0.00003, c.z + 0.0102); label.renderOrder = 1; dev.add(label);
  });

  // the display: two stacked planes under a glass that catches the studio's light; a cut within a scene, a short
  // cross-fade between scenes. Pixels drawn sharp-bilinear: crisp when the screen is near, no shimmer while it moves.
  const sb = new THREE.Box3().setFromObject(screenMesh), sw = sb.max.x - sb.min.x, sd = sb.max.z - sb.min.z;
  const sharp = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', `#ifdef USE_MAP
    vec2 tsz = vec2(textureSize(map, 0)), px = vMapUv * tsz, sm = floor(px + 0.5);
    px = sm + clamp((px - sm) / max(fwidth(px), vec2(1e-4)), -0.5, 0.5);
    vec4 sampledDiffuseColor = textureGrad(map, px / tsz, dFdx(vMapUv), dFdy(vMapUv));
    #ifdef DECODE_VIDEO_TEXTURE
    sampledDiffuseColor = sRGBTransferEOTF(sampledDiffuseColor);
    #endif
    diffuseColor *= sampledDiffuseColor;
  #endif`); };
  const layer = i => {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(sw, sd),
      new THREE.MeshBasicMaterial({ toneMapped: false, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 - i }));
    p.material.onBeforeCompile = sharp;
    p.rotation.x = -Math.PI / 2; p.position.set((sb.min.x + sb.max.x) / 2, sb.max.y + 0.00005 * (i + 1), (sb.min.z + sb.max.z) / 2);
    p.renderOrder = 2 + i; dev.add(p); return p;
  };
  const scr = [layer(0), layer(1)];
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(sw * 1.04, sd * 1.06),
    new THREE.MeshStandardMaterial({ color: '#000', roughness: 0.1, envMapIntensity: 0.05, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4 }));   // a faint sheen: the page stays readable
  // the screen's own light on the panel round it, in the colour of the page it shows (each frame's average)
  const SX = 1.45, SZ = 1.55, edgeTex = canvasTex(256, 256, (g, w) => {   // nothing over the (recessed) screen, a soft falloff out from its edge
    const d = g.createImageData(w, w);
    for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) {
      const u = Math.abs((x + 0.5) / w - 0.5) * SX, v = Math.abs((y + 0.5) / w - 0.5) * SZ;   // screen half-sizes = 0.5
      const q = Math.min(1, Math.hypot(Math.max(0, u - 0.5) / ((SX - 1) / 2), Math.max(0, v - 0.5) / ((SZ - 1) / 2))), o = (y * w + x) * 4;
      d.data[o] = d.data[o + 1] = d.data[o + 2] = 255; d.data[o + 3] = u < 0.5 && v < 0.5 ? 0 : Math.round(255 * Math.pow(1 - q, 3));
    }
    g.putImageData(d, 0, 0);
  }, true);
  edgeTex.wrapS = edgeTex.wrapT = THREE.ClampToEdgeWrapping;
  const spillS = new THREE.Mesh(new THREE.PlaneGeometry(sw * SX, sd * SZ).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: edgeTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, color: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }));
  spillS.position.set(scr[0].position.x, bb.max.y + 0.00012, scr[0].position.z); spillS.renderOrder = 3; dev.add(spillS);
  const avgOf = (im, cols, rows) => {                 // each cell's mean colour: the sheet drawn down to one pixel per cell
    const c = Object.assign(document.createElement('canvas'), { width: cols, height: rows }), g = c.getContext('2d', { willReadFrequently: true });
    g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, cols, rows); return g.getImageData(0, 0, cols, rows).data;
  };
  glass.material.envMap = scene.environment;          // its own map: only then does envMapIntensity count (three takes the scene's otherwise)
  glass.rotation.x = -Math.PI / 2; glass.position.set(scr[0].position.x, sb.max.y + 0.0002, scr[0].position.z); glass.renderOrder = 5; dev.add(glass);

  // scenes: the sheet and LED rows are fetched small (all of them, early), decoded on demand, a few kept on the GPU
  const pixels = async url => {
    const im = new Image(); im.src = url; await im.decode();
    const c = Object.assign(document.createElement('canvas'), { width: im.width, height: im.height });
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
    return g.getImageData(0, 0, im.width, im.height).data;
  };
  const ledRows = {}, files = {}, opening = {}, got = {}, used = [];
  const fetchScene = k => files[k] ||= Promise.all([
    REC[k].video ? null : fetch(`${base}/${k}/sheet.webp`).then(res => res.ok ? res.blob() : Promise.reject(new Error(res.status))),
    ledRows[REC[k].leds || k] ||= pixels(`${base}/${REC[k].leds || k}/leds.png`),
  ]).catch(e => { delete files[k]; delete ledRows[REC[k].leds || k]; throw e; });
  const open = k => opening[k] ||= fetchScene(k).then(async ([blob, L]) => {
    let t, v = null;
    if (blob) {
      const im = new Image(), url = URL.createObjectURL(blob); im.src = url;
      await im.decode().finally(() => URL.revokeObjectURL(url));
      const n = REC[k].c ?? REC[k].n, cols = Math.min(COLS, n), rows = Math.ceil(n / cols);
      t = new THREE.Texture(im); t.anisotropy = aniso; t.needsUpdate = true;
      t.repeat.set(SW / (cols * CW), SH / (rows * CH)); t.userData = { cols, rows, avg: avgOf(im, cols, rows) };
    } else {                                           // a screensaver: a looping video
      v = Object.assign(document.createElement('video'), { src: `${base}/${k}/${REC[k].video}`, muted: true, loop: true, playsInline: true, preload: 'auto' });
      v.setAttribute('playsinline', ''); v.setAttribute('muted', '');
      t = new THREE.VideoTexture(v); t.generateMipmaps = false; t.minFilter = THREE.LinearFilter;
    }
    t.colorSpace = THREE.SRGBColorSpace;
    r.initTexture(t);                                  // upload now, not on the frame that first shows it
    got[k] = { t, v, L }; keep(k);
  }).catch(() => { delete opening[k]; });
  const evict = k => {
    const S = got[k]; S.t.dispose(); if (S.v) { S.v.pause(); S.v.removeAttribute('src'); S.v.load(); }
    delete got[k]; delete opening[k];
  };
  const keep = k => {                                  // most recently used last; the two on screen never go
    const i = used.indexOf(k); if (i >= 0) used.splice(i, 1); used.push(k);
    for (let j = 0; used.length > KEEP && j < used.length;) {
      const o = used[j]; if (o === shownScene || o === prevScene || o === sceneNow(last)) { j++; continue; }
      used.splice(j, 1); evict(o);
    }
  };
  const setFrame = (S, k, i) => {                      // frame i of scene k: its cell in the sheet
    if (S.v) return;
    const { cols, rows } = S.t.userData, m = REC[k].map ? REC[k].map[i] : i, c = m % cols, rw = Math.floor(m / cols);
    S.t.offset.set((c * CW + GUT) / (cols * CW), 1 - (rw * CH + GUT + SH) / (rows * CH));
    return m;
  };

  // state: the act's scene, or the one the visitor switched to; playing as on the device
  let act = 'hero', actT0 = 0, user = null, playing = true, playT0 = 0, resume = false, visible = true;
  let w = 0, h = 0, last = 0, first = true, intro = true, shownScene = null, prevScene = null, fade = 1, sway = 1;
  const UP = new THREE.Vector3(0, 1, 0);
  const openAct = A => (A.cycle || [A.scene]).filter(k => REC[k]).forEach(open);   // (a scene missing from rec.json: none to load)
  const sceneNow = t => {
    const A = ACTS[act];
    const k = user ?? A.scene ?? A.cycle[Math.floor((t - actT0) / A.dt) % A.cycle.length];
    return REC[k] ? k : 'home';                        // (a scene missing from rec.json: home, never a broken page)
  };
  const frameOf = (k, t) => {                          // frame index = LED row: 0 stopped, 1.. playing
    const R = REC[k], v = got[k]?.v;
    if (v) return Math.floor(v.currentTime * (R.fps || 20)) % R.n;
    return playing && R.n > 1 ? 1 + Math.floor(((t - playT0) * STEPS % 16) / 16 * (R.n - 1)) : 0;
  };

  // camera: each shot is a look-at point, a direction and a distance; between two shots all three blend (the
  // direction on the sphere, the distance by ratio), so a glide arcs round the Play instead of cutting through it;
  // a critically damped spring follows the scroll, so every move starts and ends softly
  const layout = { ox: 0, oy: 0 }, view = { a: SHOTS.hero, b: SHOTS.hero, f: 0 };
  const dist = s => {   // the distance that fits radius s.r in the free part of the viewport
    const tv = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2));
    return s.r / Math.min(tv * (1 - 2 * Math.abs(layout.oy)), tv * (w / h) * (1 - 2 * Math.abs(layout.ox)));
  };
  const goal = { at: new THREE.Vector3(), dir: new THREE.Vector3(), ld: 0 };
  const cur = { x: new Float64Array(7), v: new Float64Array(7) };   // at xyz, dir xyz, log distance
  const tilt = { x: 0, y: 0, tx: 0, ty: 0, dx: 0, dy: 0 };
  const pos = new THREE.Vector3(), at = new THREE.Vector3(), dir = new THREE.Vector3();

  // what can be touched: knobs, the encoder, the three keys under the screen
  const inPerform = () => /^perf/.test(sceneNow(last));
  const live = p => { const u = p.userData; return u.kind === 'knob' || u.kind === 'encoder' || /^soft_/.test(u.key); };
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), tmp = new THREE.Vector3();
  let hovered = null, drag = null;
  const pick = (e, slop = 0) => {                      // slop: a fingertip near a knob or key counts (touch)
    const b = canvas.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    ndc.set(x / b.width * 2 - 1, -y / b.height * 2 + 1);
    ray.setFromCamera(ndc, cam);
    const o = ray.intersectObjects(parts, false)[0]?.object;
    if (o && live(o)) return o;
    let best = null, bd = slop;
    for (const p of parts) if (live(p)) {
      const v = p.getWorldPosition(tmp).project(cam), d = Math.hypot((v.x + 1) / 2 * b.width - x, (1 - v.y) / 2 * b.height - y);
      if (d < bd) { bd = d; best = p; }
    }
    return best;
  };
  let tap = null;
  canvas.addEventListener('pointerdown', e => {
    const p = pick(e, e.pointerType === 'touch' ? 24 : 0);
    if (e.pointerType === 'touch') { tap = { p, x: e.clientX, y: e.clientY }; if (!p) drag = { x: e.clientX, y: e.clientY }; hovered = null; return; }
    if (p) press(p); else drag = { x: e.clientX, y: e.clientY };
  });
  const up = e => {
    if (tap && e.type === 'pointerup' && tap.p && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 12) press(tap.p);
    if (e.pointerType === 'touch') { hovered = null; tilt.tx = tilt.ty = 0; }
    tap = null; drag = null; tilt.dx = tilt.dy = 0; canvas.style.cursor = '';
  };
  addEventListener('pointerup', up); addEventListener('pointercancel', up);
  canvas.addEventListener('pointermove', e => {
    if (drag) {
      tilt.dy = Math.max(-0.6, Math.min(0.6, (e.clientX - drag.x) * 0.006));
      tilt.dx = Math.max(-0.25, Math.min(0.35, (e.clientY - drag.y) * 0.004));
      canvas.style.cursor = 'grabbing'; return;
    }
    if (e.pointerType === 'touch') return;
    hovered = pick(e); canvas.style.cursor = hovered ? 'pointer' : 'grab';
    tilt.tx = -ndc.y * 0.025; tilt.ty = ndc.x * 0.035;
  });
  canvas.addEventListener('pointerleave', () => { hovered = null; tilt.tx = tilt.ty = 0; });

  function press(p) {
    const u = p.userData, now = sceneNow(last);
    u.press = 1;
    if (ACTS[act].stopped && !user) { user = 'home'; return; }   // a screensaver: a key only wakes it
    if (u.kind === 'knob') { u.spin++; user = 'k' + u.k; }
    else if (u.kind === 'encoder') { u.spin++; user = now === 'menu' ? 'home' : 'menu'; }
    else if (u.key === 'soft_1') { playing = !playing; playT0 = last; }
    else if (u.key === 'soft_0') { if (now !== 'home') user = 'home'; }
    else if (u.key === 'soft_2') user = inPerform() ? 'home' : 'perform';
    if (user) open(user);
  }

  function frame(ms) {
    const t = ms / 1000, dt = Math.min(0.05, Math.max(0, t - last)); last = t;
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    if (cw !== w || ch !== h) { w = cw; h = ch; r.setSize(w, h, false); cam.aspect = w / h; }
    if (!w || !h) return;
    cam.setViewOffset(w, h, -layout.ox * w, layout.oy * h, w, h); cam.updateProjectionMatrix();

    // camera: the scroll's blend of two shots, followed by the spring
    const A = view.a, B = view.b, f = view.f;
    goal.at.lerpVectors(A.at, B.at, f); goal.dir.lerpVectors(A.dir, B.dir, f).normalize();
    goal.ld = Math.log(dist(A)) * (1 - f) + Math.log(dist(B)) * f;
    const g = [goal.at.x, goal.at.y, goal.at.z, goal.dir.x, goal.dir.y, goal.dir.z, goal.ld];
    if (intro) {                                       // the first view: from a little further and round to the side, it settles in
      intro = false; first = false; tmp.set(g[3], g[4], g[5]).applyAxisAngle(UP, 0.5);
      cur.x.set([g[0], g[1], g[2], tmp.x, tmp.y + 0.12, tmp.z, g[6] + 0.32]); cur.v.fill(0);
    }
    for (let i = 0; i < 7; i++) {
      if (first) { cur.x[i] = g[i]; cur.v[i] = 0; continue; }
      [cur.x[i], cur.v[i]] = spring(cur.x[i], cur.v[i], g[i], 4.2, dt);
    }
    first = false;
    at.set(cur.x[0], cur.x[1], cur.x[2]); dir.set(cur.x[3], cur.x[4], cur.x[5]).normalize();
    const drift = drag ? 0 : 1, yaw = Math.sin(t * 0.17) * 0.03 * drift, lift = Math.sin(t * 0.11 + 1) * 0.04 * drift;
    pos.copy(dir).applyAxisAngle(UP, yaw); pos.y += lift * 0.1; pos.normalize().multiplyScalar(Math.exp(cur.x[6])).add(at);
    cam.position.copy(pos); cam.lookAt(at);
    const ks = drag ? 1 - Math.exp(-dt * 8) : 1 - Math.exp(-dt * 3);
    tilt.x += (tilt.tx + tilt.dx - tilt.x) * ks; tilt.y += (tilt.ty + tilt.dy - tilt.y) * ks;
    sway += ((act === 'hero' && !user ? 1 : 0) - sway) * (1 - Math.exp(-dt * 1.5));
    dev.rotation.set(tilt.x, tilt.y + Math.sin(t * 0.3) * 0.03 * sway, 0);

    // the recorded scene: screen frame + pad LEDs. A new page shows once it is decoded; until then the old one plays on.
    const want = sceneNow(t); open(want);
    const ready = got[want] && !(got[want].v?.readyState < 2), nxt = ready ? want : shownScene ? null : got.home && 'home';   // (a video: once it has a frame
    if (nxt && nxt !== shownScene) {                   // to show; the first page meanwhile: home)
      prevScene = shownScene; shownScene = nxt; fade = prevScene ? 0 : 1; keep(nxt);
      const m = /^k(\d+)$/.exec(nxt), tp = byName[m ? 'knob_' + m[1] : TOUCH[nxt]];   // a page comes up by itself: its
      if (tp && !user) { tp.userData.press = tp.userData.touch = 1; if (tp.userData.kind === 'knob') tp.userData.spin++; }       // control is touched, as on the device
      const G = got[nxt];                              // a take starts clean, once the camera is there (the header's: at once)
      if (G.v && REC[nxt].ev) { G.v.currentTime = (REC[nxt].k || 0) / REC[nxt].fps; G.wait = act === 'hero' && prevScene === 'home' ? 0 : t + 0.7; G.at = -1; }
      scr[0].material.map = got[prevScene]?.t ?? null; scr[1].material.map = got[nxt].t;
      scr[0].material.needsUpdate = scr[1].material.needsUpdate = true;
    }
    fade = Math.min(1, fade + dt * 3.5);
    scr[1].material.opacity = fade * fade * (3 - 2 * fade); scr[1].visible = !!shownScene; scr[0].visible = fade < 1 && !!scr[0].material.map;
    for (const k in got) { const v = got[k].v; if (v && ((k === shownScene || k === prevScene || k === want) && !(got[k].wait > t)) === v.paused) v.paused ? v.play().catch(() => {}) : v.pause(); }
    if (shownScene) {
      const S = got[shownScene], R = REC[shownScene], i = frameOf(shownScene, t), row = R.leds ? frameOf(R.leds, t) : i;
      if (R.ev && S.v) {                               // the take's cues: knob detents and key presses on the model, in step
        if (S.at > i) S.at = -1;                        // (looped)
        for (const [f, name, det] of R.ev) if (f > S.at && f <= i) { const u = byName[name].userData; if (det) u.det += det; else u.press = 1; u.touch = 1; }
        S.at = i;
      }
      const m = setFrame(S, shownScene, i), A = S.t.userData.avg;
      if (A) scrCol.setRGB(A[m * 4] / 255, A[m * 4 + 1] / 255, A[m * 4 + 2] / 255); else scrCol.setRGB(0.05, 0.06, 0.07);
      spillS.material.color.lerp(scrCol.multiplyScalar(0.07), 1 - Math.exp(-dt * 10));
      if (scr[0].visible && got[prevScene]) setFrame(got[prevScene], prevScene, frameOf(prevScene, t));
      for (let j = 0; j < 160; j++) {
        const pd = pads[j]; if (!pd) continue;
        const o = (row * 160 + j) * 4, cr = S.L[o], cg = S.L[o + 1], cb = S.L[o + 2];
        if (cr | cg | cb) { pd.material.emissive.setRGB(cr / 255, cg / 255, cb / 255); pd.material.color.copy(DARK); }
        else { pd.material.emissive.setScalar(0); pd.material.color.copy(PAD); }
        const v = Math.max(cr, cg, cb) / 255;
        spill.setColorAt(j, led.setRGB(cr / 255, cg / 255, cb / 255).multiplyScalar(spill.userData.gain * v * v));
      }
      spill.instanceColor.needsUpdate = true;
    }

    // physical: press springs, hover lift / glow, knobs turn a quarter per touch (a soft spring, no snap)
    const kt = 1 - Math.exp(-dt * 6);
    for (const p of parts) {
      const u = p.userData;
      u.press *= Math.exp(-dt * 6); u.touch = (u.touch || 0) * Math.exp(-dt * 2.5);   // touch: a control a recording uses, lit briefly as if hovered
      u.hover += ((p === hovered || u.touch > 0.3 ? 1 : 0) - u.hover) * kt;
      const depth = u.kind === 'pad' ? 0.0007 : u.kind === 'key' ? 0.0012 : 0.0016, pr = Math.min(1, u.press * 1.4);
      p.position.y = u.y - depth * pr * pr * (3 - 2 * pr) + (u.kind === 'pad' ? 0 : 0.0005 * u.hover);
      if (u.kind === 'knob' || u.kind === 'encoder') { [u.rot, u.rv] = spring(u.rot, u.rv, u.spin * Math.PI * 0.5 - u.det * Math.PI / 6, 9, dt); p.rotation.y = u.rot; }   // a detent: 30 deg clockwise
      if (u.kind !== 'pad') p.material.emissive.setScalar(0.035 * u.hover + 0.045 * Math.min(1, u.touch));
    }
    r.render(scene, cam);
  }
  const loop = () => r.setAnimationLoop(visible && !document.hidden ? frame : null);   // nothing drawn off screen
  document.addEventListener('visibilitychange', loop);
  await open('home'); loop();
  if (REC.slicer_demo) open('slicer_demo');         // the next section's take (~0.7 MB video) starts loading now
  (async () => { for (const k in REC) if (!REC[k].video) await fetchScene(k).catch(() => {}); })();   // ~0.6 MB in all

  return {
    view(a, b, f) { view.a = SHOTS[a] || view.a; view.b = SHOTS[b] || view.b; view.f = f; },
    peek(s) {                                          // look-dev: a shot of its own, cut to
      const o = SHOTS[s] || { at: new THREE.Vector3(...s.at), dir: new THREE.Vector3(...s.dir).normalize(), r: s.r };
      view.a = view.b = o; view.f = 0; first = true;
    },
    prefetch(name) { if (ACTS[name]) openAct(ACTS[name]); },
    act(name) {
      if (name === act || !ACTS[name]) return;
      if (ACTS[act].stopped && resume) { playing = true; playT0 = last; resume = false; }
      if (ACTS[name].stopped) { resume = playing; playing = false; }
      act = name; actT0 = last; user = null;
      openAct(ACTS[name]);
    },
    saver(k) { if (!REC[k]) return; ACTS.saver.scene = k; if (act === 'saver') user = null; open(k); },
    layout(o) { Object.assign(layout, o); },
    run(on) { visible = on; loop(); },
    snapshot: () => (r.render(scene, cam), canvas),
    where: n => { const v = new THREE.Vector3(); parts.find(p => p.name === n).getWorldPosition(v).project(cam); return [(v.x + 1) / 2 * w, (1 - v.y) / 2 * h]; },
    parts3d: { spill, drop, glass, body: mat.body },   // look-dev
    film: {                                            // the demo film (site/tools/film): run(false), then per frame feed, cue, frame
      feed(img, leds) {                                // a recorded screen (640 x 480) and the 160 pad LEDs (RGBA), shown as a scene
        if (!got.__film) {
          const c = Object.assign(document.createElement('canvas'), { width: 640, height: 480 }), t = new THREE.CanvasTexture(c);
          t.colorSpace = THREE.SRGBColorSpace; t.userData = {};
          REC.__film = { n: 1 }; opening.__film = Promise.resolve();
          got.__film = { t, c, v: { paused: false, currentTime: 0, play() {}, pause() {} } };
        }
        const F = got.__film; F.c.getContext('2d').drawImage(img, 0, 0, 640, 480); F.t.needsUpdate = true; F.L = leds; user = '__film';
      },
      cue(name, det) { const u = byName[name].userData; if (det) u.det += det; else u.press = 1; },   // det: detents, 0: a press
      frame,                                           // frame(ms): one frame drawn at that time
    },
    debug: () => ({ act, user, scene: sceneNow(last), shown: shownScene && `${shownScene}/${frameOf(shownScene, last)}`, playing, gpu: Object.keys(got) }),
  };
}
