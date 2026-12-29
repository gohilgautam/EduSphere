/** Classroom objects on a wooden desk: books, a graduation cap, pencils and an apple. */
import * as THREE from "three";
import Stage, { Kit, paint, type Built } from "./Stage";

function build(dark: boolean): Built {
  const k = new Kit();
  const mat = (color: string, extra: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, ...extra });
  const wood = mat("#ffffff", { roughness: 0.5, map: paint(256, 0.28, (c, s) => { c.fillStyle = "#b98a5c"; c.fillRect(0, 0, s, s); for (let y = 0; y < s; y += 2) { c.fillStyle = `rgba(96,58,28,${0.05 + 0.12 * Math.abs(Math.sin(y * 0.21) * Math.sin(y * 0.047))})`; c.fillRect(0, y, s, 2); } }) });
  const pages = mat("#ffffff", { roughness: 0.95, map: paint(64, 6, (c, s) => { c.fillStyle = "#f3ecdc"; c.fillRect(0, 0, s, s); c.fillStyle = "#ddd3bd"; for (let y = 0; y < s; y += 4) c.fillRect(0, y, s, 1); }) });
  const gold = mat("#c79a3a", { metalness: 0.6, roughness: 0.35 }), cloth = mat("#18223a", { roughness: 0.9 }), graphite = mat("#33363b");
  const slab = new THREE.CylinderGeometry(3.5, 3.5, 0.18, 72), uv = slab.getAttribute("uv"); for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 7, uv.getY(i) * 7);
  k.add(slab, wood, 0, -0.09, 0);
  const book = (w: number, h: number, d: number, color: string, y: number, turn: number, x = 0, z = 0) => {
    const cover = mat(color, { roughness: 0.55 }), t = 0.035, at = (dx: number) => [x + Math.cos(turn) * dx, z - Math.sin(turn) * dx] as const;
    k.box(w, t, d, cover, x, y + t / 2, z, turn); k.box(w, t, d, cover, x, y + h - t / 2, z, turn);
    const [px, pz] = at(0.02); k.box(w - 0.1, h - t * 2, d - 0.1, pages, px, y + h / 2, pz, turn);
    const [sx, sz] = at(-w / 2 + 0.02); k.add(new THREE.CylinderGeometry(h / 2, h / 2, d, 20, 1, false, Math.PI / 2, Math.PI).rotateX(Math.PI / 2).scale(0.45, 1, 1), cover, sx, y + h / 2, sz, turn);
    for (const e of [-0.3, 0.3]) { const [gx, gz] = at(-w / 2 - 0.02); k.add(new THREE.CylinderGeometry(h / 2 + 0.004, h / 2 + 0.004, 0.03, 20, 1, false, Math.PI / 2, Math.PI).rotateX(Math.PI / 2).scale(0.45, 1, 1).translate(0, 0, e * d), gold, gx + 0.04 * Math.cos(turn), y + h / 2, gz - 0.04 * Math.sin(turn), turn); }
    return y + h;
  };
  let y = book(2.3, 0.36, 1.65, "#1e3f7a", 0, 0.12, -0.5, -0.2); y = book(2.05, 0.28, 1.5, "#7a2e2a", y, -0.1, -0.45, -0.2); y = book(2.15, 0.32, 1.45, "#23604a", y, 0.26, -0.5, -0.22); y = book(1.8, 0.22, 1.3, "#b98a3a", y, 0.02, -0.5, -0.2);
  // Graduation cap resting on the stack
  k.add(new THREE.CylinderGeometry(0.47, 0.52, 0.34, 40), cloth, -0.5, y + 0.17, -0.2); k.box(1.5, 0.045, 1.5, cloth, -0.5, y + 0.37, -0.2, 0.62); k.add(new THREE.SphereGeometry(0.05, 18, 12), cloth, -0.5, y + 0.41, -0.2);
  k.box(0.78, 0.018, 0.022, gold, -0.13, y + 0.4, -0.07, -0.33); k.add(new THREE.CylinderGeometry(0.012, 0.012, 0.42, 8), gold, 0.24, y + 0.19, 0.06); k.add(new THREE.CylinderGeometry(0.026, 0.055, 0.26, 14), gold, 0.24, y - 0.13, 0.06);
  // Pencil cup
  const cup = mat("#e8ecf1", { roughness: 0.25, side: THREE.DoubleSide }); k.add(new THREE.CylinderGeometry(0.36, 0.32, 0.85, 40, 1, true), cup, 1.7, 0.43, -0.75); k.add(new THREE.CylinderGeometry(0.33, 0.33, 0.03, 40), cup, 1.7, 0.02, -0.75); k.add(new THREE.CylinderGeometry(0.362, 0.352, 0.16, 40, 1, true), mat("#1d4ed8"), 1.7, 0.44, -0.75);
  const pencil = (color: string, lean: number, side: number, x: number, h: number, z: number, long = 1.35) => { const parts: [THREE.BufferGeometry, THREE.Material, number][] = [[new THREE.CylinderGeometry(0.045, 0.045, long, 6), mat(color, { roughness: 0.4 }), 0], [new THREE.CylinderGeometry(0.014, 0.045, 0.13, 6), mat("#e2bf8f"), long / 2 + 0.065], [new THREE.CylinderGeometry(0.001, 0.014, 0.045, 6), graphite, long / 2 + 0.15]]; for (const [g, m, up] of parts) k.add(g.translate(0, up, 0).rotateZ(lean).rotateX(side), m, x, h, z); };
  pencil("#d6a31f", 0.16, 0.1, 1.62, 0.76, -0.8); pencil("#1f7a57", -0.2, 0.05, 1.82, 0.72, -0.72); pencil("#b83a30", 0.05, -0.2, 1.7, 0.8, -0.62); pencil("#2456b8", -0.08, 0.22, 1.76, 0.74, -0.88);
  pencil("#d6a31f", Math.PI / 2 - 0.0001, 0, 0.7, 0.05, 1.75, 1.6);
  // Apple
  const outline = [[0, 0.1], [0.12, 0.03], [0.26, 0.03], [0.4, 0.16], [0.48, 0.38], [0.46, 0.6], [0.34, 0.76], [0.18, 0.79], [0.07, 0.72], [0, 0.67]].map(([a, b]) => new THREE.Vector2(a, b));
  k.add(new THREE.LatheGeometry(new THREE.SplineCurve(outline).getPoints(40).map((p) => new THREE.Vector2(Math.max(0, p.x), p.y)), 48), mat("#b3261e", { roughness: 0.28 }), 1.75, -0.02, 0.75); k.add(new THREE.CylinderGeometry(0.022, 0.016, 0.26, 8).rotateZ(-0.25), mat("#5a4030"), 1.78, 0.78, 0.75);
  k.add(new THREE.SphereGeometry(0.17, 18, 10).scale(1, 0.12, 0.5).rotateZ(0.5), mat("#4f7f3a"), 1.95, 0.88, 0.75);
  if (dark) wood.color.set("#c9c3bb");
  const root = k.done(); root.position.y = -0.7;
  return { root };
}

const EYE: [number, number, number] = [0, 3.8, 9.6], LOOK: [number, number, number] = [0, 0.1, 0];

export default function ObjectsScene({ className }: { className?: string }) {
  return <Stage className={className} build={build} eye={EYE} look={LOOK} fov={34} turn={-0.35} reach={5} label="Books, a graduation cap, pencils and an apple on a wooden desk, in 3D" />;
}
