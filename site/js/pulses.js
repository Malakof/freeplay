// C25 cfw/src/jam.c: distribute, mutate and groove_order. One 16-step
// Sample row, rotation 0, no pins or Avoid. A slot stores a 1-based source
// step (0 = rest), including when a mutation moves an existing hit.
const steps = Array.from({ length: 16 }, (_, i) => i);
const corners = [
  [96,12,35,18,83,24,29,5,92,14,53,9,80,31,45,28],
  [18,37,91,13,36,15,88,39,27,38,84,34,11,12,95,14],
  [88,27,15,71,19,34,82,16,43,61,35,29,78,20,33,74],
  [44,71,8,79,10,85,15,47,42,75,35,87,11,64,21,95]
];

// The Filter knob traverses the middle row from right to left.
export const xyPath = [[0,0], [1,0], [2,0], [2,1], [1,1], [0,1], [0,2], [1,2], [2,2]];
const grooves = xyPath.map(([x, y]) => {
  const weights = steps.map(i =>
    (2-y) * ((2-x)*corners[0][i] + x*corners[1][i]) +
        y * ((2-x)*corners[2][i] + x*corners[3][i]));
  return [...steps].sort((a, b) => weights[b] - weights[a] || a - b);
});

// With 16 free slots, the firmware's scaled bit reversal reverses four bits.
const stack = steps.map(i => ((i & 1) << 3) | ((i & 2) << 1) | ((i & 4) >> 1) | (i >> 3));

export function pulseMap(original, density, seed, xy = null) {
  const map = Array(16).fill(0);
  const first = steps.find(i => original.has(i + 1));
  if (first === undefined) return map;
  const order = xy === null ? stack : grooves[xy];
  for (const i of order.slice(0, density)) {
    map[i] = original.has(i + 1) ? i + 1 : first + 1;
  }
  if (xy === null && seed && density > 0 && density < 16) {
    // Enumerate hit/rest pairs in step order, always from a fresh Stack.
    const pick = (seed - 1) * 1031 + 17;
    const src = steps.filter(i => map[i])[pick % density];
    const dst = steps.filter(i => !map[i])[Math.floor(pick / density) % (16 - density)];
    map[dst] = map[src];
    map[src] = 0;
  }
  return map;
}
