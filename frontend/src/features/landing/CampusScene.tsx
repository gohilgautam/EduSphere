/** A school campus: brick buildings around a courtyard, sports ground, road, bus and trees. */
import * as THREE from "three";
import Stage, { Kit, paint, type Built } from "./Stage";

let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const speckle = (base: string, spots: [string, number][], size = 128) => (c: CanvasRenderingContext2D) => { c.fillStyle = base; c.fillRect(0, 0, size, size); for (const [color, n] of spots) { c.fillStyle = color; for (let i = 0; i < n; i++) c.fillRect(rnd() * size, rnd() * size, 1 + rnd() * 2, 1 + rnd() * 2); } };

function build(dark: boolean): Built {
  seed = 7;
  const k = new Kit();
  const mat = (color: string, extra: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.85, ...extra });
  const brick = mat("#ffffff", { map: paint(256, 1.25, (c, s) => { c.fillStyle = "#cfc0b1"; c.fillRect(0, 0, s, s); const h = s / 16, w = s / 6; for (let y = 0; y < 16; y++) for (let x = -1; x < 6; x++) { c.fillStyle = ["#a9583f", "#b1634a", "#9f4f38", "#b86c52"][Math.floor(rnd() * 4)]; c.fillRect(x * w + (y % 2 ? w / 2 : 0) + 1, y * h + 1, w - 2, h - 2); } }) });
  const stone = mat("#ebe5d9"), slate = mat("#4b5563", { roughness: 0.7 }), roofTop = mat("#b9bcbd"), paving = mat("#ffffff", { map: paint(128, 1.6, (c, s) => { c.fillStyle = "#b8afa1"; c.fillRect(0, 0, s, s); for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { c.fillStyle = ["#d5cdbf", "#cfc6b7", "#dbd3c6"][Math.floor(rnd() * 3)]; c.fillRect(x * 32 + 1, y * 32 + 1, 30, 30); } }) });
  const grass = mat("#ffffff", { roughness: 1, map: paint(128, 0.5, speckle("#6f9a4c", [["#7ba655", 900], ["#648d44", 900], ["#86ae60", 300]])) });
  const pitch = mat("#ffffff", { roughness: 1, map: paint(128, 0.42, (c, s) => { c.fillStyle = "#5f9447"; c.fillRect(0, 0, s, s); c.fillStyle = "#6aa04f"; c.fillRect(0, 0, s / 2, s); }) });
  const track = mat("#a8523c", { roughness: 1 }), asphalt = mat("#ffffff", { roughness: 1, map: paint(128, 0.8, speckle("#5b6067", [["#666b72", 700], ["#50555b", 700]])) }), white = mat("#f8f8f5"), soil = mat("#8a745c");
  const glass = mat(dark ? "#ffd98a" : "#38536b", { roughness: 0.08, metalness: dark ? 0 : 0.75, emissive: dark ? "#ffb84d" : "#000000", emissiveIntensity: 0.75 }), door = mat("#5b3a26", { roughness: 0.5 }), metal = mat("#8b949e", { metalness: 0.7, roughness: 0.35 }), dim = mat("#2f3b47", { roughness: 0.5 });
  const wood = mat("#8c623f"), bark = mat("#6d5240"), yellow = mat("#efb01e", { roughness: 0.4 }), rubber = mat("#1f2328"), water = mat("#6fa9c4", { roughness: 0.05, metalness: 0.3 });
  const { box } = { box: k.box.bind(k) }, tube = (r: number, h: number, m: THREE.Material, x: number, y: number, z: number, r2 = r, n = 16) => k.add(new THREE.CylinderGeometry(r2, r, h, n), m, x, y, z);

  // Ground, road and paths
  box(25, 0.5, 18, soil, 0, -0.31, 0); box(24.9, 0.1, 17.9, grass, 0, -0.04, 0);
  box(24.9, 0.04, 2.2, asphalt, 0, 0.03, 7.6); for (let x = -12; x < 12.4; x += 1.2) box(0.6, 0.01, 0.07, white, x, 0.056, 7.6);
  box(24.9, 0.07, 0.5, paving, 0, 0.035, 6.25); box(2.2, 0.05, 5.4, paving, -2.6, 0.03, 3.4); box(8, 0.05, 3, paving, -2.6, 0.032, 1.6);

  // Buildings
  type Side = "front" | "left" | "right" | "back";
  const panes: THREE.Matrix4[] = [], frames: THREE.Matrix4[] = [], sills: THREE.Matrix4[] = [];
  const windows = (cx: number, cz: number, w: number, d: number, floors: number, sides: Side[], skip = (_: number) => false) => {
    for (const side of sides) { const along = side === "front" || side === "back" ? w : d, n = Math.floor(along / 0.62), turn = { front: 0, right: Math.PI / 2, back: Math.PI, left: -Math.PI / 2 }[side];
      for (let f = 0; f < floors; f++) for (let i = 0; i < n; i++) { const a = (i - (n - 1) / 2) * 0.62; if (side === "front" && skip(cx + a)) continue;
        const out = (side === "front" || side === "back" ? d : w) / 2, m = new THREE.Matrix4().makeRotationY(turn).setPosition(cx, 0, cz), y = 0.62 + f * 0.86;
        frames.push(m.clone().multiply(new THREE.Matrix4().makeTranslation(a, y, out))); panes.push(m.clone().multiply(new THREE.Matrix4().makeTranslation(a, y, out + 0.012))); sills.push(m.clone().multiply(new THREE.Matrix4().makeTranslation(a, y - 0.29, out + 0.03))); } }
  };
  const block = (cx: number, cz: number, w: number, d: number, floors: number, sides: Side[], skip?: (x: number) => boolean) => {
    const h = floors * 0.86 + 0.25;
    box(w, h, d, brick, cx, h / 2, cz); box(w + 0.08, 0.22, d + 0.08, stone, cx, 0.13, cz);
    for (let f = 1; f < floors; f++) box(w + 0.05, 0.05, d + 0.05, stone, cx, f * 0.86 + 0.17, cz);
    box(w + 0.16, 0.13, d + 0.16, stone, cx, h + 0.02, cz); box(w - 0.16, 0.1, d - 0.16, roofTop, cx, h + 0.06, cz);
    windows(cx, cz, w, d, floors, sides, skip); return h;
  };
  const main = block(-2.6, -2.1, 9.4, 2.3, 3, ["front", "back", "left", "right"], (x) => Math.abs(x + 2.6) < 1.35);
  block(-6.5, 0.9, 1.9, 3.8, 2, ["front", "left", "right"]); block(1.3, 0.9, 1.9, 3.8, 2, ["front", "left", "right"]);
  for (const [x, z] of [[-6, -2.4], [-4.6, -1.8], [0.4, -2.3], [-6.5, 1.8], [1.3, 0.4]]) { box(0.5, 0.26, 0.38, metal, x, (z < -1 ? main : 1.97) + 0.22, z); }
  // Entrance: portico, steps, pediment and clock tower
  box(2.6, main + 0.35, 0.5, brick, -2.6, (main + 0.35) / 2, -1); box(2.7, 0.14, 0.62, stone, -2.6, main + 0.4, -1);
  const gable = new THREE.Shape([new THREE.Vector2(-1.45, 0), new THREE.Vector2(1.45, 0), new THREE.Vector2(0, 0.62)]);
  k.add(new THREE.ExtrudeGeometry(gable, { depth: 1.15, bevelEnabled: false }), stone, -2.6, 2.2, -0.95);
  box(2.9, 0.16, 1.2, stone, -2.6, 2.13, -0.35);
  for (const x of [-1.2, -0.42, 0.42, 1.2]) { tube(0.115, 1.85, stone, -2.6 + x, 1.15, 0.08, 0.095, 20); box(0.3, 0.09, 0.3, stone, -2.6 + x, 0.25, 0.08); box(0.28, 0.08, 0.28, stone, -2.6 + x, 2.05, 0.08); }
  for (let i = 0; i < 4; i++) box(3.1 - i * 0.1, 0.055, 1.6 - i * 0.2, stone, -2.6, 0.06 + i * 0.05, 0.1 - i * 0.1);
  box(0.9, 1.25, 0.05, door, -2.6, 0.87, -0.74); box(0.03, 1.2, 0.07, stone, -2.6, 0.87, -0.73); box(1.05, 0.3, 0.05, glass, -2.6, 1.66, -0.74);
  for (const x of [-0.78, 0.78]) { box(0.36, 0.95, 0.04, glass, -2.6 + x, 0.95, -0.74); }
  const T = main + 0.1; box(1.15, 1.25, 1.15, brick, -2.6, T + 0.62, -2.1); box(1.27, 0.12, 1.27, stone, -2.6, T + 1.28, -2.1);
  k.add(new THREE.CylinderGeometry(0.33, 0.33, 0.05, 36).rotateX(Math.PI / 2), white, -2.6, T + 0.78, -1.51); box(0.035, 0.22, 0.02, dim, -2.6, T + 0.87, -1.48); box(0.16, 0.035, 0.02, dim, -2.53, T + 0.78, -1.48);
  for (const x of [-0.36, 0.36]) for (const z of [-0.36, 0.36]) tube(0.05, 0.62, stone, -2.6 + x, T + 1.65, -2.1 + z);
  box(1, 0.08, 1, stone, -2.6, T + 1.99, -2.1); k.add(new THREE.SphereGeometry(0.46, 28, 14, 0, Math.PI * 2, 0, Math.PI / 2), slate, -2.6, T + 2.03, -2.1); tube(0.02, 0.5, metal, -2.6, T + 2.7, -2.1);
  // Sports hall
  box(3.5, 1.75, 2.5, brick, 6.9, 0.87, -4.9); box(3.6, 0.2, 2.6, stone, 6.9, 0.12, -4.9); box(3.56, 0.42, 2.54, glass, 6.9, 1.35, -4.9);
  const arc = new THREE.Shape(); arc.moveTo(-1.38, 0); arc.quadraticCurveTo(0, 1, 1.38, 0); arc.lineTo(-1.38, 0); k.add(new THREE.ExtrudeGeometry(arc, { depth: 3.8, bevelEnabled: false, curveSegments: 18 }).rotateY(Math.PI / 2), slate, 5, 1.74, -4.9);

  // Sports ground: track, pitch, lines and goals
  const oval = (w: number, h: number, m: THREE.Material, y: number) => { const r = h / 2, s = new THREE.Shape(); s.absarc(w / 2 - r, 0, r, -Math.PI / 2, Math.PI / 2); s.absarc(-(w / 2 - r), 0, r, Math.PI / 2, Math.PI * 1.5); k.add(new THREE.ShapeGeometry(s, 24).rotateX(-Math.PI / 2), m, 7.5, y, 1.2); };
  oval(8, 6, track, 0.025); for (const i of [0.35, 0.7]) { oval(8 - i * 2 + 0.03, 6 - i * 2 + 0.03, white, 0.027 + i * 0.004); oval(8 - i * 2 - 0.03, 6 - i * 2 - 0.03, track, 0.029 + i * 0.004); } oval(5.9, 3.9, pitch, 0.036);
  const line = (w: number, d: number, x: number, z: number) => box(w, 0.005, d, white, 7.5 + x, 0.042, 1.2 + z);
  line(4.4, 0.04, 0, -1.4); line(4.4, 0.04, 0, 1.4); line(0.04, 2.84, -2.2, 0); line(0.04, 2.84, 2.2, 0); line(0.04, 2.8, 0, 0); k.add(new THREE.RingGeometry(0.46, 0.5, 40).rotateX(-Math.PI / 2), white, 7.5, 0.045, 1.2);
  for (const s of [-1, 1]) { line(0.5, 0.03, s * 1.95, 0.62); line(0.5, 0.03, s * 1.95, -0.62); line(0.03, 1.27, s * 1.7, 0); for (const z of [-0.36, 0.36]) tube(0.018, 0.4, white, 7.5 + s * 2.2, 0.24, 1.2 + z); box(0.035, 0.035, 0.75, white, 7.5 + s * 2.2, 0.44, 1.2); }

  // Courtyard: fountain, planters, benches, lamps and flag
  tube(0.8, 0.22, stone, -2.6, 0.15, 2.3, 0.8, 40); tube(0.69, 0.03, water, -2.6, 0.255, 2.3, 0.69, 40); tube(0.1, 0.5, stone, -2.6, 0.45, 2.3, 0.07); tube(0.12, 0.07, stone, -2.6, 0.71, 2.3, 0.3, 28);
  const hedge = mat("#4d7438", { roughness: 1 }); for (const s of [-1, 1]) { box(0.3, 0.32, 2.3, hedge, -2.6 + s * 1.4, 0.2, 4.7); box(1.5, 0.3, 0.3, hedge, -2.6 + s * 2.5, 0.19, 0.4); }
  for (const [x, z, r] of [[-4.6, 2.4, 1], [-0.6, 2.4, -1], [-4, 5.75, 0], [-1.2, 5.75, 0]]) { const a = (r * Math.PI) / 2; box(0.7, 0.04, 0.22, wood, x, 0.24, z, a); box(0.7, 0.18, 0.03, wood, x - 0.1 * r, 0.38, z - (r ? 0 : 0.1), a); for (const e of [-0.27, 0.27]) box(0.04, 0.22, 0.2, dim, x + (r ? 0 : e), 0.12, z + (r ? e : 0), a); }
  for (const x of [-9.5, -5.8, 0.6, 4.2, 9.6]) { tube(0.025, 1.4, dim, x, 0.72, 6.1); k.add(new THREE.SphereGeometry(0.09, 14, 10), dark ? glass : white, x, 1.47, 6.1); }
  tube(0.028, 3.4, metal, 0.05, 1.7, 4.9);
  const flag = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.55, 14, 4).translate(0.48, 0, 0), new THREE.MeshStandardMaterial({ color: "#1d4ed8", side: THREE.DoubleSide, roughness: 0.8 })); flag.position.set(0.07, 3.1, 4.9); flag.castShadow = true;

  // School bus and parked cars
  const wheels = (x: number, z: number, gap: number, r: number, half: number) => { for (const a of [-gap, gap]) for (const b of [-half, half]) k.add(new THREE.CylinderGeometry(r, r, 0.09, 20).rotateX(Math.PI / 2), rubber, x + a, r + 0.05, z + b); };
  box(2.3, 0.62, 0.74, yellow, -7.6, 0.6, 7.1); box(0.45, 0.4, 0.68, yellow, -6.25, 0.46, 7.1); box(2.2, 0.06, 0.68, white, -7.6, 0.94, 7.1); box(1.95, 0.22, 0.755, dim, -7.66, 0.72, 7.1); box(2.32, 0.03, 0.76, rubber, -7.6, 0.5, 7.1); box(0.03, 0.27, 0.6, dim, -6.44, 0.75, 7.1); wheels(-7.35, 7.1, 0.85, 0.16, 0.34);
  for (const [x, z, color] of [[4.2, 8.1, "#7b8794"], [6.4, 8.1, "#1f4e8c"], [9.7, 7.1, "#c9ced4"]] as const) { const paintwork = mat(color, { metalness: 0.5, roughness: 0.3 }); box(1.05, 0.2, 0.46, paintwork, x, 0.25, z); box(0.56, 0.19, 0.4, dim, x - 0.03, 0.43, z); box(0.5, 0.03, 0.4, paintwork, x - 0.03, 0.53, z); wheels(x, z, 0.32, 0.1, 0.21); }

  const root = k.done();
  root.add(flag);
  const many = (geo: THREE.BufferGeometry, m: THREE.Material, list: THREE.Matrix4[]) => { const mesh = new THREE.InstancedMesh(geo, m, list.length); list.forEach((x, i) => mesh.setMatrixAt(i, x)); mesh.castShadow = mesh.receiveShadow = true; root.add(mesh); return mesh; };
  many(new THREE.BoxGeometry(0.38, 0.54, 0.05), stone, frames); many(new THREE.BoxGeometry(0.46, 0.05, 0.1), stone, sills);
  many(new THREE.BoxGeometry(0.135, 0.46, 0.04), glass, panes.flatMap((p) => [-0.082, 0.082].map((x) => p.clone().multiply(new THREE.Matrix4().makeTranslation(x, 0, 0)))));

  // Trees: a trunk and several uneven clumps of leaves, each a slightly different green
  const leaf = new THREE.IcosahedronGeometry(1, 2), pos = leaf.getAttribute("position");
  for (let i = 0; i < pos.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(pos, i), bump = 1 + Math.sin(v.x * 7.1 + v.y * 3) * 0.08 + Math.sin(v.z * 8.3 + v.x * 4) * 0.08; pos.setXYZ(i, v.x * bump, v.y * bump, v.z * bump); }
  leaf.computeVertexNormals();
  const spots: [number, number, number][] = [[-9.2, 4.9, 1.15], [-7.4, 4.6, 0.85], [-4.7, 4.2, 0.8], [-0.5, 4.2, 0.8], [2.4, 4.7, 1], [-9.8, 2, 1], [-9.4, -0.6, 1.2], [-10.6, -3.2, 1.05], [-9, -5.4, 1.25], [-6.6, -6.2, 1], [-4.2, -5.8, 1.2], [-1.8, -6.5, 0.95], [0.8, -5.9, 1.15], [3.2, -6.4, 1], [3.6, -3.6, 0.9], [10.8, -6.6, 1.1], [11.3, -3.6, 1], [11.5, 4.9, 0.9], [4, 5, 0.75], [-11.3, 5.2, 0.8], [10, -7.7, 0.8], [-11.2, -7, 0.9]];
  const clumps: THREE.Matrix4[] = [], trunks: THREE.Matrix4[] = [];
  for (const [x, z, s] of spots) { trunks.push(new THREE.Matrix4().compose(new THREE.Vector3(x, 0.45 * s, z), new THREE.Quaternion(), new THREE.Vector3(s, s, s)));
    for (let i = 0; i < 7; i++) { const a = (i / 6) * Math.PI * 2 + rnd(), r = i === 6 ? 0 : 0.34 + rnd() * 0.14, size = (i === 6 ? 0.52 : 0.36 + rnd() * 0.14) * s; clumps.push(new THREE.Matrix4().compose(new THREE.Vector3(x + Math.cos(a) * r * s, (i === 6 ? 1.65 : 1.12 + rnd() * 0.42) * s, z + Math.sin(a) * r * s), new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd() * 3, rnd() * 3, 0)), new THREE.Vector3(size, size * 0.88, size))); } }
  many(new THREE.CylinderGeometry(0.05, 0.09, 0.95, 10), bark, trunks);
  const crown = many(leaf, mat("#ffffff", { roughness: 1 }), clumps), greens = ["#4f7a36", "#5c8a3f", "#456f33", "#6a9648", "#557f3a"];
  clumps.forEach((_, i) => crown.setColorAt(i, new THREE.Color(greens[Math.floor(rnd() * greens.length)])));

  root.position.y = -0.6;
  const wave = flag.geometry.getAttribute("position") as THREE.BufferAttribute;
  return { root, tick: (t) => { for (let i = 0; i < wave.count; i++) { const x = wave.getX(i); wave.setZ(i, Math.sin(x * 6 - t * 4) * 0.07 * x); } wave.needsUpdate = true; flag.geometry.computeVertexNormals(); } };
}

const EYE: [number, number, number] = [0, 11, 26], LOOK: [number, number, number] = [0, -0.1, 0.6];

export default function CampusScene({ className }: { className?: string }) {
  return <Stage className={`${className ?? ""} mask-x-from-88% mask-b-from-86%`} build={build} eye={EYE} look={LOOK} fov={31} turn={-0.42} reach={15} label="A 3D school campus with brick buildings, a courtyard, a sports ground and a school bus" />;
}
