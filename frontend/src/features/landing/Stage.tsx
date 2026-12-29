/**
 * Shared frame for the 3D scenes: lighting, soft shadows, drag or arrow keys to turn, and a gentle idle turn.
 * It stops drawing when off screen or in a hidden tab, limits resolution, and stays still for people who prefer less movement.
 */
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { useCalm, usePrefs } from "@/lib/prefs";
import { cn } from "@/lib/utils";

/** Collects shapes by material and joins them, so a detailed scene still needs few draw calls. */
export class Kit {
  readonly root = new THREE.Group();
  private parts = new Map<THREE.Material, THREE.BufferGeometry[]>();
  add(geo: THREE.BufferGeometry, mat: THREE.Material, x = 0, y = 0, z = 0, turn = 0) {
    const g = geo.index ? geo.toNonIndexed() : geo;
    if (turn) g.rotateY(turn);
    g.translate(x, y, z);
    this.parts.set(mat, [...(this.parts.get(mat) ?? []), g]);
  }
  /** A box whose texture keeps its real size however large the box is. */
  box(w: number, h: number, d: number, mat: THREE.Material, x = 0, y = 0, z = 0, turn = 0) {
    const g = new THREE.BoxGeometry(w, h, d), uv = g.getAttribute("uv"), size = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
    for (let i = 0; i < uv.count; i++) { const [a, b] = size[Math.floor(i / 4)]; uv.setXY(i, uv.getX(i) * a, uv.getY(i) * b); }
    this.add(g, mat, x, y, z, turn);
  }
  done() {
    for (const [mat, list] of this.parts) { const mesh = new THREE.Mesh(mergeGeometries(list), mat); mesh.castShadow = mesh.receiveShadow = true; this.root.add(mesh); list.forEach((g) => g.dispose()); }
    return this.root;
  }
}

/** A small repeating texture drawn in the browser, so no image has to be downloaded. */
export function paint(size: number, repeat: number, draw: (c: CanvasRenderingContext2D, size: number) => void) {
  const el = Object.assign(document.createElement("canvas"), { width: size, height: size });
  draw(el.getContext("2d")!, size);
  const t = new THREE.CanvasTexture(el);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat, repeat); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

export type Built = { root: THREE.Object3D; tick?: (t: number) => void };
export type StageProps = { build: (dark: boolean) => Built; label: string; className?: string; eye: [number, number, number]; look: [number, number, number]; fov?: number; turn?: number; reach?: number };

export default function Stage({ build, label, className, eye, look, fov = 30, turn: first = -0.4, reach = 12 }: StageProps) {
  const host = useRef<HTMLDivElement>(null);
  const calm = useCalm();
  const { dark } = usePrefs();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const el = host.current!;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" }); } catch { setFailed(true); return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = dark ? 0.8 : 1.05;
    el.prepend(renderer.domElement);
    Object.assign(renderer.domElement.style, { display: "block", width: "100%", height: "100%", touchAction: "pan-y" });

    const scene = new THREE.Scene();
    // A plain sky and ground, used only for reflections and fill light.
    const sky = new THREE.Scene();
    sky.add(new THREE.Mesh(new THREE.SphereGeometry(20, 24, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { top: { value: new THREE.Color(dark ? "#1b2c52" : "#8fbdf0") }, mid: { value: new THREE.Color(dark ? "#5a5f86" : "#fdf6ea") }, low: { value: new THREE.Color(dark ? "#0c1424" : "#a7ad98") } },
      vertexShader: "varying float h; void main(){ h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "uniform vec3 top; uniform vec3 mid; uniform vec3 low; varying float h; void main(){ gl_FragColor = vec4(h > 0.0 ? mix(mid, top, pow(h, 0.55)) : mix(mid, low, pow(-h, 0.4)), 1.0); }" })));
    const pmrem = new THREE.PMREMGenerator(renderer), env = pmrem.fromScene(sky, 0.03);
    scene.environment = env.texture; scene.environmentIntensity = dark ? 0.75 : 0.85;
    const sun = new THREE.DirectionalLight(dark ? "#b9cbff" : "#fff1d6", dark ? 1.3 : 3.1);
    sun.position.set(reach * 0.75, reach * 1.05, reach * 0.65);
    sun.castShadow = true;
    sun.shadow.mapSize.setScalar(innerWidth < 768 ? 1024 : 2048);
    Object.assign(sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: reach * 4 });
    sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; sun.shadow.radius = 5;
    scene.add(sun);
    const { root, tick } = build(dark);
    scene.add(root);

    const camera = new THREE.PerspectiveCamera(fov, 1, 0.1, 200), aim = new THREE.Vector3(...look);
    const start = performance.now();
    let frame = 0, visible = true, dragging = false, lastX = 0, turn = first, target = first, lift = 0, far = 1;
    const draw = () => {
      const t = calm ? 0 : (performance.now() - start) / 1000;
      if (!dragging && !calm) target += 0.0011;
      turn += (target - turn) * (calm ? 1 : 0.08);
      root.rotation.y = turn;
      camera.position.set(eye[0] * far, camera.position.y + (eye[1] * far + lift - camera.position.y) * (calm ? 1 : 0.06), eye[2] * far);
      camera.lookAt(aim);
      tick?.(t);
      renderer.render(scene, camera);
    };
    const loop = () => { frame = 0; draw(); if (!calm && visible && !document.hidden) frame = requestAnimationFrame(loop); };
    const wake = () => { if (!frame) frame = requestAnimationFrame(loop); };
    const resize = new ResizeObserver(() => {
      const { clientWidth: w, clientHeight: h } = el;
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w / h; far = Math.max(1, 1.22 / camera.aspect); camera.position.y = eye[1] * far; // step back on narrow screens
      camera.updateProjectionMatrix();
      wake();
    });
    resize.observe(el);
    const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) wake(); });
    seen.observe(el);
    const down = (e: PointerEvent) => { dragging = true; lastX = e.clientX; };
    const move = (e: PointerEvent) => { if (dragging) { target += (e.clientX - lastX) * 0.007; lastX = e.clientX; if (calm) wake(); } else if (!calm) lift = (e.clientY / innerHeight - 0.5) * reach * 0.12; };
    const up = () => { dragging = false; };
    const key = (e: KeyboardEvent) => { const by = { ArrowLeft: -0.25, ArrowRight: 0.25 }[e.key]; if (by) { target += by; e.preventDefault(); wake(); } };
    document.addEventListener("visibilitychange", wake);
    el.addEventListener("pointerdown", down); el.addEventListener("keydown", key);
    addEventListener("pointermove", move, { passive: true }); addEventListener("pointerup", up); addEventListener("pointercancel", up);
    return () => {
      cancelAnimationFrame(frame); resize.disconnect(); seen.disconnect(); document.removeEventListener("visibilitychange", wake);
      el.removeEventListener("pointerdown", down); el.removeEventListener("keydown", key);
      removeEventListener("pointermove", move); removeEventListener("pointerup", up); removeEventListener("pointercancel", up);
      for (const s of [scene, sky]) s.traverse((o) => { const x = o as THREE.Mesh; x.geometry?.dispose(); [x.material].flat().forEach((q) => { (q as THREE.MeshStandardMaterial)?.map?.dispose(); q?.dispose(); }); });
      env.dispose(); pmrem.dispose(); renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  }, [dark, calm, build, eye, look, fov, first, reach]);
  return <div ref={host} tabIndex={0} role="img" aria-label={`${label}. Use the left and right arrow keys to turn it.`} className={cn("cursor-grab rounded-xl outline-none focus-visible:ring-3 focus-visible:ring-ring/60 active:cursor-grabbing", className)}>
    {failed && <div className="grid size-full place-items-center"><img src="/icon.svg" alt="" className="size-28" /></div>}</div>;
}
