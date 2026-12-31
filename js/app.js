// Scripture Atlas v0.4 — interactive 3D globe of biblical places (Codex Hive Labs)
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { createVR } from './vr.js';
import { createEngine } from './engine.js';
import { createDetail } from './detail.js';
import { separateFlatMarkers, labelSlots } from './flatmap.js';

const R = 100, MAX_D = 620, FLY_D = 146, IDLE_MS = 6000, STEM = 3.4;
const HONEY = new THREE.Color('#E8BC65');   // PDF palette: Radiant Gold
const $ = (s) => document.querySelector(s);
const isMobile = () => innerWidth <= 760;
// v0.4.2: the camera may come much closer (about 13 km above the ground on desktop, 19 km on phones: a lower maximum zoom keeps
// phones light) so that Jerusalem, Bethany, the Mount of Olives and Bethlehem separate on screen
const MIN_ALT = isMobile() ? 0.3 : 0.2, MIN_D = R + MIN_ALT;
// the single-file build inlines images as data: URLs; the folder build loads them from assets/
const asset = (p) => (window.__SA_ASSETS && window.__SA_ASSETS[p]) || p;
// headset browsers (Meta Quest, Pico, Wolvic): 4K imagery to fit headset memory, bigger 2D hit targets (v0.4.3 VR)
const XR_DEVICE = /OculusBrowser|Quest|Pico|Wolvic/i.test(navigator.userAgent) || /[?&]quest=1\b/.test(location.search);
if (XR_DEVICE) document.documentElement.classList.add('xr-device');
const LOW_FX = isMobile() || (navigator.deviceMemory && navigator.deviceMemory <= 4) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4);
const ERA_LAYER = { patriarchs: 'patriarchs', exodus: 'exodus', judges: 'judges', kingdoms: 'divided', prophets: 'assyria', between: 'ptolemaic', nt: 'rome' };
const ICONS = {
  all: '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c3 3.2 3 13.8 0 17M12 3.5c-3 3.2-3 13.8 0 17"/>',
  patriarchs: '<path d="M3 19h18M5 19l7-13 7 13M12 6v13M9.5 19l2.5-5 2.5 5"/>',
  exodus: '<path d="M2.5 19l6.5-11 3.5 5.5 2.5-3.5 6.5 9z"/><path d="M8 4.5l1 1.5 1-1.5"/>',
  kingdoms: '<path d="M4 17.5h16M4.5 15.5l-1-8 5 4 3.5-6 3.5 6 5-4-1 8z"/>',
  prophets: '<path d="M7 4h11a2 2 0 0 1 2 2v1.5h-4M7 4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V7.5M8.5 9.5h6M8.5 13h6M8.5 16.5h4"/>',
  nt: '<path d="M12 3v18M6.5 8.5h11"/>',
  judges: '<path d="M12 3.5v17M7 20.5h10M4.5 7.5h15M7 7.5l-3 6.5h6zM17 7.5l-3 6.5h6z"/>',
  between: '<path d="M4 20V9.5M20 20V9.5M3 9.5L12 4l9 5.5M8 20v-7M12 20v-7M16 20v-7M2.5 20.5h19"/>',
};
const icon = (k) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[k] || ''}</svg>`;
const BOOK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5v13"/></svg>';
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ---------- renderer / scene ----------
const stage = $('#stage');
const renderer = new THREE.WebGLRenderer({ antialias: !LOW_FX, alpha: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, LOW_FX ? 1.5 : 2));
renderer.setSize(innerWidth, innerHeight);
renderer.setClearColor(0x000000, 0);
renderer.xr.enabled = true;   // WebXR (VR mode, js/vr.js); has no effect until a session starts
stage.appendChild(renderer.domElement);
const labelRenderer = new CSS2DRenderer();
labelRenderer.setSize(innerWidth, innerHeight);
Object.assign(labelRenderer.domElement.style, { position: 'fixed', inset: '0', pointerEvents: 'none' });
stage.appendChild(labelRenderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 6000);
const controls = new OrbitControls(camera, renderer.domElement);
Object.assign(controls, { enableDamping: true, dampingFactor: 0.07, enablePan: false, enableZoom: false, minDistance: MIN_D, maxDistance: MAX_D, rotateSpeed: 0.55, zoomSpeed: 0.8, autoRotate: true, autoRotateSpeed: 0.4 });
const BIG = !LOW_FX && !XR_DEVICE && renderer.capabilities.maxTextureSize >= 8192;

function fromVec(v) {   // inverse of toVec -> [lat, lng]
  const len = Math.hypot(v.x, v.y, v.z) || 1, nx = v.x / len, ny = v.y / len, nz = v.z / len;
  const lat = 90 - THREE.MathUtils.radToDeg(Math.acos(THREE.MathUtils.clamp(ny, -1, 1)));
  let lng = THREE.MathUtils.radToDeg(Math.atan2(nz, -nx)) - 180; if (lng < -180) lng += 360;
  return [lat, lng];
}
function toVec(lat, lng, r = R) {   // matches THREE.SphereGeometry equirectangular UVs
  const phi = THREE.MathUtils.degToRad(90 - lat), theta = THREE.MathUtils.degToRad(lng + 180);
  return new THREE.Vector3(-r * Math.sin(phi) * Math.cos(theta), r * Math.cos(phi), r * Math.sin(phi) * Math.sin(theta));
}

// ---------- globe: Blue Marble topo-bathy, relief shading from GEBCO elevation, warm sun from upper left ----------
const SUN = new THREE.Vector3(-0.62, 0.55, 0.56).normalize();   // view space
const globeMat = new THREE.ShaderMaterial({
  uniforms: { modelRot: { value: new THREE.Matrix3() }, map: { value: null }, relief: { value: null }, texel: { value: new THREE.Vector2(1 / 8192, 1 / 4096) }, sun: { value: SUN }, bumpK: { value: 7.0 }, mode: { value: 0 }, fade: { value: 1 } },
  transparent: true,
  vertexShader: /* glsl */`
    varying vec2 vUv; varying vec3 vObjN; varying vec3 vV;
    void main(){ vUv = uv; vObjN = normalize(position); vec4 mv = modelViewMatrix * vec4(position,1.0); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
  fragmentShader: /* glsl */`
    uniform sampler2D map; uniform sampler2D relief; uniform vec2 texel; uniform vec3 sun; uniform float bumpK; uniform float mode; uniform float fade; uniform mat3 modelRot;
    varying vec2 vUv; varying vec3 vObjN; varying vec3 vV;
    void main(){
      vec3 tex = texture2D(map, vUv).rgb;
      float water = smoothstep(0.02, 0.10, tex.b - max(tex.r, tex.g * 0.92));
      // relief: perturb the sphere normal by the elevation gradient (east / north)
      vec3 n = normalize(vObjN);
      vec3 east = normalize(vec3(n.z, 0.0, -n.x) + 1e-5);
      vec3 north = cross(n, east);
      float hx = texture2D(relief, vUv + vec2(texel.x, 0.0)).r - texture2D(relief, vUv - vec2(texel.x, 0.0)).r;
      float hy = texture2D(relief, vUv + vec2(0.0, texel.y)).r - texture2D(relief, vUv - vec2(0.0, texel.y)).r;
      vec3 pn = normalize(n - bumpK * (mode > 1.5 && mode < 2.5 ? 1.7 : 1.0) * (1.0 - water) * (hx * east + hy * north));
      vec3 N = normalize(mat3(viewMatrix) * (modelRot * pn)), N0 = normalize(mat3(viewMatrix) * (modelRot * n));   // modelRot: identity, or the VR globe turn
      float ndl = dot(N, sun);
      float diff = smoothstep(-0.25, 1.0, ndl);
      vec3 sunCol = vec3(1.08, 0.94, 0.74);
      vec3 col = pow(tex, vec3(1.05)) * 1.18;
      col = mix(col, col * vec3(0.80, 0.95, 1.12), water * 0.5);
      float lum = dot(tex, vec3(0.299, 0.587, 0.114));
      // map styles: 1 historical (parchment), 2 archaeological (stone, stronger relief), 3 Codex navy-and-gold
      if (mode > 0.5 && mode < 1.5) col = mix(vec3(0.89, 0.80, 0.62) * (0.55 + 0.75 * lum), vec3(0.42, 0.52, 0.55) * (0.7 + 0.6 * lum), water);
      else if (mode > 1.5 && mode < 2.5) col = mix(vec3(0.80, 0.74, 0.64) * (0.45 + 0.9 * lum), vec3(0.22, 0.30, 0.36), water);
      else if (mode > 2.5) col = mix(mix(vec3(0.067, 0.114, 0.161), vec3(0.72, 0.57, 0.27), smoothstep(0.12, 0.65, lum)) * 1.25, vec3(0.027, 0.212, 0.325) * 1.2, water);
      vec3 lit = col * (vec3(0.13, 0.16, 0.24) + sunCol * diff * 1.05);
      vec3 H = normalize(sun + vV);
      lit += vec3(1.0, 0.82, 0.5) * pow(max(dot(N0, H), 0.0), 55.0) * 0.55 * water;   // golden glint on water
      float fres = pow(1.0 - max(dot(N0, vV), 0.0), 2.6);
      lit += (mode > 2.5 ? vec3(0.91, 0.74, 0.40) : vec3(0.25, 0.55, 1.0)) * fres * 0.65;
      gl_FragColor = vec4(lit, fade);
    }`,
});
const globe = new THREE.Mesh(new THREE.SphereGeometry(R, LOW_FX ? 128 : 192, LOW_FX ? 96 : 144), globeMat);
scene.add(globe);

const atmo = new THREE.Mesh(new THREE.SphereGeometry(R * 1.17, 96, 64), new THREE.ShaderMaterial({
  side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  vertexShader: `varying vec3 vN; void main(){ vN = normalize(normalMatrix*normal); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0);} `,
  fragmentShader: `varying vec3 vN; void main(){ float i = pow(max(0.0, 0.68 - dot(vN, vec3(0,0,1.0))), 3.0); gl_FragColor = vec4(0.30,0.56,1.0,1.0)*i*1.6; }`,
}));
scene.add(atmo);

// soft clouds, mostly toward the limb so the lands stay clear
let clouds = null;
if (!LOW_FX) {
  clouds = new THREE.Mesh(new THREE.SphereGeometry(R * 1.011, 96, 64), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { map: { value: null }, sun: { value: SUN } },
    vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){ vUv=uv; vN=normalize(normalMatrix*normal); vec4 mv=modelViewMatrix*vec4(position,1.0); vV=normalize(-mv.xyz); gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform sampler2D map; uniform vec3 sun; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){ float c = texture2D(map, vUv).r; float rim = 1.0 - max(dot(vN, vV), 0.0);
        float a = c * (0.06 + 0.7 * smoothstep(0.25, 0.85, rim)); float d = 0.35 + 0.75 * max(dot(vN, sun), 0.0);
        gl_FragColor = vec4(vec3(1.0, 0.97, 0.92) * d, a * 0.85); }`,
  }));
  scene.add(clouds);
}
let STARS = null;
{ // stars
  const n = 2400, pos = new Float32Array(n * 3), v = new THREE.Vector3();
  for (let i = 0; i < n; i++) { v.randomDirection().multiplyScalar(1700 + Math.random() * 1700); pos.set([v.x, v.y, v.z], i * 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  STARS = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xF5E3B7, size: 1.3, sizeAttenuation: false, transparent: true, opacity: 0.55, depthWrite: false })); scene.add(STARS);
}

// ---------- v0.4.2 close range: things drawn above the ground (routes, labels, the overlay) sink toward it as the camera comes down ----------
const LIFT = { value: 1 }, THICK = { value: 1 };   // shared shader uniforms: height factor and route thickness factor
const floaters = [];
function floatAt(obj, lat, lng, h) { obj.userData.fl = { dir: toVec(lat, lng, 1).normalize(), h }; obj.position.copy(obj.userData.fl.dir).multiplyScalar(R + h * LIFT.value); floaters.push(obj); }
const DETAIL = createDetail({ THREE, scene, R, toVec, mobile: isMobile() || LOW_FX, asset, sun: SUN, getMode: () => ({ geographic: 0, historical: 1, archaeological: 2, codex: 3 }[MODE] || 0),
  loadJson: (p) => fetch(p).then((r) => { if (!r.ok) throw new Error(p + ' ' + r.status); return r.json(); }),
  onCredit: (on) => { const c = $('#eox-credit'); if (c && c.hidden === on) { c.hidden = !on; measureFoot(); } },
  onDetailCredit: (on) => { const c = $('#detail-credit'); if (c && c.hidden === on) { c.hidden = !on; measureFoot(); } } });

// ---------- overlay: rivers + historical territories, painted into a canvas over the region ----------
let GEO = null, overlay = null, ovCanvas = null, ovCtx = null, ovTex = null, showRivers = true, riversDetailed = false;
let activeLayer = null, hlFeature = null;
const terrLabels = [];
function buildOverlay(geo) {
  GEO = geo;
  const [x0, y0, x1, y1] = geo.region;
  ovCanvas = document.createElement('canvas');
  ovCanvas.width = LOW_FX ? 2048 : 4096; ovCanvas.height = Math.round(ovCanvas.width * (y1 - y0) / (x1 - x0));
  ovCtx = ovCanvas.getContext('2d');
  ovTex = new THREE.CanvasTexture(ovCanvas); ovTex.anisotropy = 4;
  const D = THREE.MathUtils.degToRad;
  const geom = new THREE.SphereGeometry(R * 1.0016, 160, 96, D(x0 + 180), D(x1 - x0), D(90 - y1), D(y1 - y0));
  overlay = new THREE.Mesh(geom, new THREE.MeshBasicMaterial({ map: ovTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  overlay.renderOrder = 2; scene.add(overlay);
  paintOverlay();
}
function paintOverlay() {
  const c = ovCtx, W = ovCanvas.width, H = ovCanvas.height, [x0, y0, x1, y1] = GEO.region;
  const px = (lng) => (lng - x0) / (x1 - x0) * W, py = (lat) => (y1 - lat) / (y1 - y0) * H;
  const k = W / 4096;
  c.clearRect(0, 0, W, H);
  c.lineJoin = c.lineCap = 'round';
  // territories: Chaikin-smoothed outlines (organic edges, same shape), a gradient fill that deepens toward the border,
  // a feathered inner edge and a soft outer glow; hand-drawn approximations keep a dashed border
  const path = (polys) => { c.beginPath(); for (const p of polys) for (const ring of p) { ring.forEach(([x, y], i) => (i ? c.lineTo(px(x), py(y)) : c.moveTo(px(x), py(y)))); c.closePath(); } };
  const lay = GEO.layers.find((l) => l.id === activeLayer);
  if (lay) {
    const feats = [...lay.features].sort((a, b) => a.sub - b.sub);   // provinces on top of the empire
    for (const f of feats) {
      const hl = hlFeature === f.name, dim = hlFeature && !hl, sm = smoothPolys(f);
      const [bx0, by0, bx1, by1] = f._bb, cx = px((bx0 + bx1) / 2), cy = py((by0 + by1) / 2);
      const rad = Math.max(8, Math.hypot(px(bx1) - px(bx0), py(by0) - py(by1)) / 2);
      const a0 = hl ? 0.16 : dim ? 0.05 : f.sub ? 0.11 : 0.08, a1 = hl ? 0.32 : dim ? 0.10 : f.sub ? 0.22 : 0.17;
      const g = c.createRadialGradient(cx, cy, rad * 0.1, cx, cy, rad);
      g.addColorStop(0, hexA(f.color, a0)); g.addColorStop(1, hexA(f.color, a1));
      path(sm); c.fillStyle = g; c.fill('evenodd');
      // feathered inner edge: a few wide, faint strokes clipped to the inside of the shape
      c.save(); path(sm); c.clip('evenodd');
      for (const [w, al] of [[34, 0.05], [20, 0.06], [10, 0.08]]) { c.strokeStyle = hexA(f.color, al * (dim ? 0.5 : hl ? 1.6 : 1)); c.lineWidth = w * k; c.stroke(); }
      c.restore();
      // border: soft outer glow, coloured line (dashed when approximate), thin light core
      path(sm);
      c.save(); c.shadowColor = hexA(f.color, 0.9); c.shadowBlur = (hl ? 22 : 14) * k;
      c.strokeStyle = hexA(f.color, hl ? 0.95 : dim ? 0.4 : 0.78); c.lineWidth = (hl ? 4 : f.sub ? 2 : 2.6) * k;
      if (f.source === 'approx') c.setLineDash([12 * k, 7 * k]);
      c.stroke(); c.restore();
      c.save(); if (f.source === 'approx') c.setLineDash([12 * k, 7 * k]);
      c.strokeStyle = hexA('#F5E3B7', hl ? 0.85 : 0.3); c.lineWidth = (hl ? 1.4 : 0.8) * k; c.stroke(); c.restore();
    }
  }
  if (showRivers && !riversDetailed) for (const r of GEO.rivers) {
    for (const pass of [[8, 'rgba(90,180,255,.30)', 10], [2.4, 'rgba(120,205,255,.95)', 0]]) {
      c.save(); c.strokeStyle = pass[1]; c.lineWidth = pass[0] * k; if (pass[2]) { c.shadowColor = '#5ab4ff'; c.shadowBlur = pass[2] * k; }
      for (const l of r.lines) { c.beginPath(); l.forEach(([x, y], i) => (i ? c.lineTo(px(x), py(y)) : c.moveTo(px(x), py(y)))); c.stroke(); }
      c.restore();
    }
  }
  ovTex.needsUpdate = true;
  // territory labels
  for (const t of terrLabels) t.obj.parent && t.obj.parent.remove(t.obj);
  terrLabels.length = 0;
  if (lay) for (const f of lay.features) {
    const el = document.createElement('div'); el.className = 'tlabel'; el.textContent = f.name; el.style.color = f.color;
    const obj = new CSS2DObject(el); floatAt(obj, f.label[1], f.label[0], 0.3); scene.add(obj);
    terrLabels.push({ obj, el, f, w: f.name.length * 8.2 + 20 });
  }
}
// Organic outlines, cached per feature. Long edges are first densified (so corner-cutting only rounds the corners and
// the shape stays faithful), all borders get a gentle deterministic meander (a smooth function of position, so shared
// borders move together; amplitude ~0.04° for hand-drawn estimates, ~0.02° for basemap borders, inside their stated uncertainty), then Chaikin corner-cutting (2 passes).
function densify(ring, step) {
  const o = [];
  for (let i = 0; i < ring.length; i++) {
    const [x0, y0] = ring[i], [x1, y1] = ring[(i + 1) % ring.length], n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / step));
    for (let k = 0; k < n; k++) o.push([x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n]);
  }
  return o;
}
const meander = ([x, y], k = 1) => [x + k * (0.028 * Math.sin(y * 7.3 + x * 2.1) + 0.014 * Math.sin(y * 17.9 - x * 5.3)), y + k * (0.028 * Math.sin(x * 6.7 - y * 1.9) + 0.014 * Math.sin(x * 15.1 + y * 4.7))];
function chaikin(ring, n = 2, approx = false) {
  let r = ring[0][0] === ring[ring.length - 1][0] && ring[0][1] === ring[ring.length - 1][1] ? ring.slice(0, -1) : ring;
  r = densify(r, approx ? 0.12 : 0.2).map((pt) => meander(pt, approx ? 1 : 0.55));   // basemap borders: smaller meander, within the source's own resolution
  for (let it = 0; it < n && r.length > 2; it++) {
    const o = [];
    for (let i = 0; i < r.length; i++) {
      const [x0, y0] = r[i], [x1, y1] = r[(i + 1) % r.length];
      o.push([0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1], [0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1]);
    }
    r = o;
  }
  return r;
}
function smoothPolys(f) {
  if (!f._sm) {
    f._sm = f.polys.map((p) => p.map((ring) => chaikin(ring, 2, f.source === 'approx')));
    let bb = [Infinity, Infinity, -Infinity, -Infinity];
    for (const p of f.polys) for (const [x, y] of p[0]) bb = [Math.min(bb[0], x), Math.min(bb[1], y), Math.max(bb[2], x), Math.max(bb[3], y)];
    f._bb = bb;
  }
  return f._sm;
}
function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; }
function inRing(x, y, ring) { let ins = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const [xi, yi] = ring[i], [xj, yj] = ring[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) ins = !ins; } return ins; }
function territoryOf(loc) {
  const lay = GEO && GEO.layers.find((l) => l.id === loc.layer); if (!lay) return null;
  const hit = (f) => f.polys.some((p) => inRing(loc.lng, loc.lat, p[0]) && !p.slice(1).some((h) => inRing(loc.lng, loc.lat, h)));
  const f = lay.features.find((f) => f.sub && hit(f)) || lay.features.find((f) => !f.sub && hit(f));
  return f ? { lay, f } : null;
}
function territoryAt(loc, lay) {
  const hit = (f) => f.polys.some((p) => inRing(loc.lng, loc.lat, p[0]) && !p.slice(1).some((h) => inRing(loc.lng, loc.lat, h)));
  return lay.features.find((f) => f.sub && hit(f)) || lay.features.find((f) => !f.sub && hit(f)) || null;
}
function setLayer(id, { highlight = null, keepPop = false } = {}) {
  activeLayer = id || null; hlFeature = highlight;
  if (GEO) paintOverlay();
  renderLegend(); if (!keepPop) renderLayersPop();
  document.querySelectorAll('#layers-pop input[name=layer]').forEach((i) => { i.checked = (i.value || null) === activeLayer; });
  if ($('#tl-range')) renderTimelineLabel();
}

// ---------- markers ----------
function canvasTex(draw, size = 256) { const c = document.createElement('canvas'); c.width = c.height = size; draw(c.getContext('2d'), size); return new THREE.CanvasTexture(c); }
const GLOW = canvasTex((g, s) => { const r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.18, 'rgba(255,255,255,.85)'); r.addColorStop(0.45, 'rgba(255,255,255,.22)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, s, s); }, 128);
// selected "target": concentric rings, crosshair and lens-flare rays
const TARGET = canvasTex((g, s) => {
  const c = s / 2; g.translate(c, c);
  const rays = g.createRadialGradient(0, 0, 0, 0, 0, c);
  rays.addColorStop(0, 'rgba(255,230,160,.9)'); rays.addColorStop(1, 'rgba(255,200,80,0)');
  g.fillStyle = rays;
  for (let i = 0; i < 8; i++) { g.save(); g.rotate(i * Math.PI / 4 + Math.PI / 8); g.beginPath(); g.moveTo(0, -3); g.lineTo(c * (i % 2 ? 0.62 : 0.98), 0); g.lineTo(0, 3); g.fill(); g.restore(); }
  g.strokeStyle = 'rgba(255,215,120,.9)'; g.shadowColor = '#E8BC65'; g.shadowBlur = 10;
  [[0.13, 3], [0.22, 2], [0.31, 1.2]].forEach(([r, w]) => { g.lineWidth = w; g.beginPath(); g.arc(0, 0, c * r, 0, Math.PI * 2); g.stroke(); });
  g.lineWidth = 1; g.strokeStyle = 'rgba(255,225,150,.75)';
  [[-0.9, -0.36], [0.36, 0.9]].forEach(([a, b]) => { g.beginPath(); g.moveTo(c * a, 0); g.lineTo(c * b, 0); g.stroke(); g.beginPath(); g.moveTo(0, c * a); g.lineTo(0, c * b); g.stroke(); });
}, 512);
const RING_TEX = canvasTex((g, s) => { g.strokeStyle = '#fff'; g.lineWidth = s * 0.07; g.setLineDash([s * 0.12, s * 0.08]); g.beginPath(); g.arc(s / 2, s / 2, s * 0.4, 0, Math.PI * 2); g.stroke(); }, 64);
const markers = [], hitTargets = [], byId = new Map();
const markerRoot = new THREE.Group(); scene.add(markerRoot);
const selRing = new THREE.Group();
const haloRings = [0, 1, 2].map(() => { const m = new THREE.Mesh(new THREE.RingGeometry(1.0, 1.2, 64), new THREE.MeshBasicMaterial({ color: 0xE8BC65, transparent: true, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); m.position.z = 0.15; selRing.add(m); return m; });
const target = new THREE.Sprite(new THREE.SpriteMaterial({ map: TARGET, color: 0xF5E3B7, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false }));
target.position.z = STEM; target.renderOrder = 5; selRing.add(target);
const haloGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: 0xE8BC65, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
haloGlow.position.z = STEM; selRing.add(haloGlow);
selRing.visible = false;

// shared geometries / materials keep 170+ markers cheap
const SH = {
  stemG: new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, STEM)]),
  stemM: new THREE.LineBasicMaterial({ color: 0xE8BC65, transparent: true, opacity: 0.8 }),
  stemU: new THREE.LineBasicMaterial({ color: 0xcfc4a8, transparent: true, opacity: 0.55 }),
  footG: new THREE.CircleGeometry(0.35, 16), footM: new THREE.MeshBasicMaterial({ color: 0xE8BC65, transparent: true, opacity: 0.6, depthWrite: false }),
  shadeM: new THREE.SpriteMaterial({ map: GLOW, color: 0x03060c, transparent: true, opacity: 0.5, depthWrite: false }),
  coreG: new THREE.SphereGeometry(0.62, 14, 10), coreM: new THREE.MeshBasicMaterial({ color: new THREE.Color('#F5E3B7') }),
  coreU: new THREE.MeshBasicMaterial({ color: new THREE.Color('#d9d0bb') }),
  ringG: new THREE.RingGeometry(0.75, 0.95, 24), ringM: new THREE.MeshBasicMaterial({ color: 0xe8dfc8, transparent: true, opacity: 0.8, side: THREE.DoubleSide, depthWrite: false }),
  hitG: new THREE.SphereGeometry(2.6, 8, 6), hitM: new THREE.MeshBasicMaterial({ visible: false }),
  // a few shared glow materials with different pulse phases (glow toned down ~50% in v0.3)
  glowM: [0, 1, 2, 3].map(() => new THREE.SpriteMaterial({ map: GLOW, color: HONEY, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false })),
  glowU: new THREE.SpriteMaterial({ map: GLOW, color: 0xbfb7a2, transparent: true, opacity: 0.25, blending: THREE.AdditiveBlending, depthWrite: false }),
  coreFlat: new THREE.MeshBasicMaterial({ color: new THREE.Color('#F0C56A') }),
  coreFlatU: new THREE.MeshBasicMaterial({ color: new THREE.Color('#E7D7B0') }),
  coreSel: new THREE.MeshBasicMaterial({ color: new THREE.Color('#FFE7A8') }),
  rimG: new THREE.RingGeometry(0.78, 1.08, 24),
  rimM: new THREE.MeshBasicMaterial({ color: 0x080D14, side: THREE.DoubleSide, depthWrite: false }),
};
function makeMarker(loc) {
  const group = new THREE.Group(), p = toVec(loc.lat, loc.lng, R);
  group.position.copy(p); group.lookAt(p.clone().multiplyScalar(2)); group.userData.dir = p.clone().normalize();
  const unc = loc.conf && loc.conf.level === 'low', minor = loc.tier === 2;
  const parts = [new THREE.Line(SH.stemG, unc ? SH.stemU : SH.stemM)];
  if (!minor) { const foot = new THREE.Mesh(SH.footG, SH.footM); foot.position.z = 0.08; const shade = new THREE.Sprite(SH.shadeM); shade.position.z = STEM - 0.05; shade.scale.setScalar(3.2); parts.push(foot, shade); }
  const core = new THREE.Mesh(SH.coreG, unc ? SH.coreU : SH.coreM); core.position.z = STEM; parts.push(core);
  const rim = new THREE.Mesh(SH.rimG, SH.rimM); rim.position.z = STEM - 0.02; rim.visible = false; parts.push(rim);
  let ring = null;
  if (unc) { ring = new THREE.Sprite(new THREE.SpriteMaterial({ map: RING_TEX, color: 0xe8dfc8, transparent: true, opacity: 0.9, depthWrite: false })); ring.position.z = STEM; ring.scale.setScalar(2.4); parts.push(ring); }
  const gi = Math.floor(Math.random() * 4);
  const glow = new THREE.Sprite(unc ? SH.glowU : SH.glowM[gi]); glow.position.z = STEM; glow.scale.setScalar(minor ? 3.0 : 3.8);
  if (!(LOW_FX && minor)) parts.push(glow);
  const hit = new THREE.Mesh(SH.hitG, SH.hitM); hit.position.z = STEM * 0.75; hit.userData.id = loc.id; parts.push(hit);
  const el = document.createElement('div'); el.className = 'label' + (unc ? ' unc' : '') + (minor ? ' minor' : '') + (loc.kind === 'region' ? ' region' : '');
  el.textContent = loc.name; if (unc) el.title = 'Location uncertain';
  const label = new CSS2DObject(el); label.position.z = STEM + 0.8; parts.push(label);
  group.add(...parts);
  markerRoot.add(group); hitTargets.push(hit);
  return { loc, group, glow, hit, label, el, core, rim, ring, minor, unc, phase: gi * 1.57, shown: true, w: 0, h: 0, home: group.position.clone(), split: null, clLead: null };
}

// ---------- state & UI ----------
let DATA = null, activeEra = 'all', selected = null, hovered = null, panelOpen = false, lastInteraction = 0, flight = null;
const panel = $('#panel'), search = $('#search'), results = $('#results');
const eraLabel = (id) => DATA.eras.find((e) => e.id === id)?.label || id;
const RANK = ['jerusalem','babylon','rome','sinai','nineveh','ur','athens','ephesus','galilee','bethlehem','damascus','antioch','corinth','nazareth','samaria','haran','susa','tarsus','jericho','patmos','hebron','bethel','goshen','carmel','ararat'];

function scribeUrl(ref) {
  const m = /^(.*\S)\s+(\d+):(\d+)/.exec(ref); if (!m) return null;
  const id = DATA.scribe[m[1]]; return id ? `https://scribe.codex-hive.com/#${id}.${m[2]}.${m[3]}` : null;
}
const refLink = (ref, cls) => { const u = scribeUrl(ref); return u ? `<a class="${cls}" href="${u}" target="_blank" rel="noopener" title="Open ${esc(ref)} in Hive Scribe">${esc(ref)}</a>` : `<span class="${cls}">${esc(ref)}</span>`; };

function buildChips() {
  const nav = $('#eras'); nav.innerHTML = '';
  for (const e of [{ id: 'all', label: 'All' }, ...DATA.eras]) {
    const b = document.createElement('button');
    b.className = 'chip'; b.dataset.era = e.id; b.setAttribute('aria-pressed', String(e.id === activeEra));
    b.innerHTML = icon(e.id) + `<span>${e.label}</span>`;
    b.addEventListener('click', () => setEra(e.id, true));
    nav.appendChild(b);
  }
}
function setEra(id, fromChip = false, fromTimeline = false) {
  activeEra = id;
  document.querySelectorAll('.chip').forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.era === id)));
  applyShown(); updateApostleRoutes();
  if (selected && !byId.get(selected.id).shown) closePanel();
  if (fromChip) setLayer(ERA_LAYER[id] || null);
  if (!fromTimeline) syncTimeline(id);
  if (!results.hidden) renderResults();
  poke(); scheduleHash();
}

// ---------- timeline (c. 2100 BC – AD 100), synced with the era chips ----------
const TL = { min: -2100, max: 100, year: null };
// era bands follow a conventional (early-exodus) chronology; every band edge is approximate (see docs/DECISIONS.md)
const ERA_RANGES = [['patriarchs', -2100, -1550], ['exodus', -1550, -1380], ['judges', -1380, -1050], ['kingdoms', -1050, -800], ['prophets', -800, -400], ['between', -400, -5], ['nt', -5, 101]];
const ERA_YEAR = { patriarchs: -1900, exodus: -1400, judges: -1150, kingdoms: -850, prophets: -700, between: -200, nt: 30 };
const yearEra = (y) => (ERA_RANGES.find(([, a, b]) => y >= a && y < b) || ['nt'])[0];
function yearLayer(y) {   // the period map whose [from, to) range contains the year (data/geo.json)
  const l = GEO && GEO.layers.find((x) => x.from != null && y >= x.from && y < x.to);
  return l ? l.id : null;
}
const fmtYear = (y) => (y < 0 ? `c. ${-y} BC` : y === 0 ? 'c. 1 BC' : `AD ${y}`);
function buildTimeline() {
  const pct = (y) => ((y - TL.min) / (TL.max - TL.min)) * 100;
  const ticks = [[-2000, '2000 BC'], [-1500, '1500 BC'], [-1000, '1000 BC'], [-500, '500 BC'], [1, 'AD 1']];
  $('#tl-ticks').innerHTML = ticks.map(([y, t], i) => `<span class="${i % 2 ? 'minor' : ''}" style="left:${pct(y)}%">${t}</span>`).join('');
  const r = $('#tl-range');
  r.addEventListener('input', () => setYear(+r.value));
  $('#tl-reset').addEventListener('click', () => setEra('all', true));
  syncTimeline('all');
}
function setYear(y) {
  TL.year = y; const era = yearEra(y), lay = yearLayer(y);
  setEra(era, false, true); setLayer(lay);
  renderTimelineLabel(); scheduleHash();
}
function renderTimelineLabel() {
  const tl = $('#timeline'), r = $('#tl-range');
  if (TL.year == null) { renameForYear(); $('#tl-info').hidden = true; tl.classList.add('off'); $('#tl-label').innerHTML = 'Timeline · <b>all eras</b> · drag to travel in time'; $('#tl-reset').hidden = true; r.setAttribute('aria-valuetext', 'All eras'); return; }
  const era = yearEra(TL.year), lay = GEO && GEO.layers.find((l) => l.id === activeLayer);
  const eraName = eraLabel(era);
  const txt = `${fmtYear(TL.year)} · ${eraName}` + (lay ? ` · map: ${lay.name}` : '');
  tl.classList.remove('off'); $('#tl-label').innerHTML = `<b>${esc(fmtYear(TL.year))}</b> · ${esc(txt.split(' · ').slice(1).join(' · '))}`;
  $('#tl-reset').hidden = false; $('#tl-info').hidden = !ENG; r.setAttribute('aria-valuetext', txt);
  renameForYear();
}
function syncTimeline(id) {
  const r = $('#tl-range'); if (!r) return;
  if (id === 'all') { TL.year = null; r.value = TL.min; }
  else if (ERA_YEAR[id] != null && (TL.year == null || yearEra(TL.year) !== id)) { TL.year = ERA_YEAR[id]; r.value = TL.year; }
  renderTimelineLabel();
}

// layers popover + legend
function renderLayersPop() {
  if (!GEO) return;
  const pop = $('#layers-pop');
  let h = `<h4>Map style</h4><div class="modes" role="radiogroup" aria-label="Map style">${MODES.map(([k, l, d]) => `<label title="${esc(d)}"><input type="radio" name="mode" value="${k}" ${MODE === k ? 'checked' : ''}> ${l}<small>${esc(d)}</small></label>`).join('')}</div>`;
  h += `<h4>Map layers</h4><label><input type="radio" name="layer" value="" ${!activeLayer ? 'checked' : ''}> None</label>`;
  for (const e of DATA.eras) {
    const ls = GEO.layers.filter((l) => l.era === e.id); if (!ls.length) continue;
    h += `<div class="grp">${e.label}</div>` + ls.map((l) => `<label><input type="radio" name="layer" value="${l.id}" ${activeLayer === l.id ? 'checked' : ''}> ${esc(l.name)}<small>${l.date}</small></label>`).join('');
  }
  h += `<div class="grp">Features</div><label><input type="checkbox" id="rivers-cb" ${showRivers ? 'checked' : ''}> Rivers (Nile, Jordan, Tigris, Euphrates)</label>
        <p class="fine">Boundaries are approximate and simplified. Sources: historical-basemaps by A. Ourednik (GPL-3.0) and hand-drawn approximations (dashed outlines). Rivers: Natural Earth (public domain).</p>`;
  pop.innerHTML = h;
  pop.querySelectorAll('input[name=layer]').forEach((i) => i.addEventListener('change', () => setLayer(i.value || null, { keepPop: true })));
  pop.querySelectorAll('input[name=mode]').forEach((i) => i.addEventListener('change', () => setMode(i.value)));
  $('#rivers-cb').addEventListener('change', (e) => { showRivers = e.target.checked; DETAIL.setRivers(showRivers); paintOverlay(); });
}
function renderLegend() {
  const lg = $('#legend'), lay = GEO && GEO.layers.find((l) => l.id === activeLayer);
  if (!lay) { lg.hidden = true; return; }
  const sibs = GEO.layers.filter((l) => l.era === lay.era);
  lg.innerHTML = `<button class="x" aria-label="Hide map layer">✕</button><h4>${esc(lay.name)}</h4><div class="date">${lay.date}</div>` +
    (sibs.length > 1 ? `<div class="sib">${sibs.map((s) => `<button data-l="${s.id}" aria-pressed="${s.id === lay.id}">${esc(s.name.replace(/ (Empire|Kingdom of Israel)$/, '').replace('Kingdoms of ', '').replace('Persian (Achaemenid)', 'Persian').replace(/^(Empire of |The |Israel in the time of the )/, '').replace(' rule over Judea', '').replace('Ptolemies and Seleucids', 'Ptolemies').replace(/ (revolt|kingdom)$/, ''))}</button>`).join('')}</div>` : '') +
    `<ul>${lay.features.map((f) => `<li style="color:${f.color}"><i></i><span>${esc(f.name)}</span></li>`).join('')}</ul>
     <p class="fine">Approximate boundaries${lay.features.some((f) => f.source === 'approx') ? ' (dashed = hand-drawn estimate)' : ''}. Sources: historical-basemaps (GPL-3.0)${lay.features.some((f) => f.source === 'approx') ? ', Scripture Atlas approximations' : ''}.</p>` +
    (lay.uncertainty ? `<details class="lg-unc"><summary>How certain is this map?</summary><p class="fine">${esc(lay.uncertainty)} Shown for ${esc(fmtYear(lay.from))} – ${esc(fmtYear(lay.to))} on the timeline.</p></details>` : '');
  lg.hidden = false;
  lg.querySelector('.x').addEventListener('click', () => setLayer(null));
  lg.querySelectorAll('.sib button').forEach((b) => b.addEventListener('click', () => setLayer(b.dataset.l)));
}
$('#layers-btn').addEventListener('click', (e) => { e.stopPropagation(); const pop = $('#layers-pop'); pop.hidden = !pop.hidden; $('#layers-btn').setAttribute('aria-expanded', String(!pop.hidden)); if (!pop.hidden) renderLayersPop(); });
document.addEventListener('pointerdown', (e) => {
  if (!e.target.closest('#layers-pop') && !e.target.closest('#layers-btn')) { $('#layers-pop').hidden = true; $('#layers-btn').setAttribute('aria-expanded', 'false'); }
  if (!e.target.closest('.search')) { results.hidden = true; search.setAttribute('aria-expanded', 'false'); }
});
$('#filter-btn').addEventListener('click', () => {
  const nav = $('#eras'), hide = !nav.classList.contains('hidden');
  nav.classList.toggle('hidden', hide); $('#filter-btn').setAttribute('aria-expanded', String(!hide));
});

// search (places, people, events)
function matches(q) {
  q = q.trim().toLowerCase(); if (!q) return [];
  const rx = new RegExp('\\b' + q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  const scored = [];
  for (const m of markers) {
    const n = m.loc.name.toLowerCase();
    const hay = m.hay || (m.hay = [n, m.loc.site, m.loc.id, m.loc.description, ...m.loc.verses, ...(m.loc.quotes || []).map((x) => x.text)].join(' ').toLowerCase());
    let s = n.startsWith(q) ? 0 : n.split(/[\s(]+/).some((w) => w.startsWith(q)) ? 1 : rx.test(hay) ? 2 : -1;
    if (s < 0) continue; if (!m.shown) s += 3; scored.push([s, m]);
  }
  return scored.sort((a, b) => a[0] - b[0] || a[1].loc.name.localeCompare(b[1].loc.name)).map((x) => x[1]);
}
let activeIdx = 0, resultList = [];
function renderResults() {
  const q = search.value;
  resultList = ENG ? engineMatches(q) : matches(q).slice(0, 8); activeIdx = 0;
  if (!q.trim()) { results.hidden = true; search.setAttribute('aria-expanded', 'false'); return; }
  results.innerHTML = resultList.length ? resultList.map(resultHtml).join('') : `<li class="empty">${ENG ? 'Nothing found' : 'No matching place'}</li>`;
  results.hidden = false; search.setAttribute('aria-expanded', 'true');
}
function chooseResult(m) { if (!m) return; if (m.loc) { if (!m.shown) setEra('all'); results.hidden = true; search.setAttribute('aria-expanded', 'false'); search.blur(); closeEntity(); select(m.loc.id); } else openResult(m); }
search.addEventListener('input', renderResults);
search.addEventListener('focus', () => search.value && renderResults());
search.addEventListener('keydown', (e) => {
  const items = [...results.querySelectorAll('li[data-i]')];
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!items.length) return; activeIdx = (activeIdx + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; items.forEach((li, i) => li.setAttribute('aria-selected', String(i === activeIdx))); }
  else if (e.key === 'Enter') { e.preventDefault(); chooseResult(resultList[activeIdx] || resultList[0]); }
  else if (e.key === 'Escape') { search.value = ''; renderResults(); search.blur(); e.stopPropagation(); }
});
results.addEventListener('pointerdown', (e) => { const li = e.target.closest('li[data-i]'); if (!li) return; e.preventDefault(); e.stopPropagation(); chooseResult(resultList[+li.dataset.i]); });

// ---------- panel ----------
const TABS = ['overview', 'history', 'people', 'archaeology', 'geography', 'sources', 'mentions'];
function showTab(which) {
  if (!TABS.includes(which)) which = 'overview';
  for (const t of TABS) { $('#tab-' + t).setAttribute('aria-selected', String(t === which)); $('#view-' + t).hidden = t !== which; }
  const ment = which === 'mentions';
  panel.classList.toggle('wide', ment); panel.classList.toggle('tall', ment); document.body.classList.toggle('panel-wide', ment);
  if (selected) { if (ment) loadMentions(selected); else if (which !== 'overview') renderExtra(which, selected); }
  $('#tab-' + which).scrollIntoView({ block: 'nearest', inline: 'nearest' }); scheduleHash();
  panel.scrollTop = 0;
}
for (const t of TABS) $('#tab-' + t).addEventListener('click', () => showTab(t));

// ---------- History / People / Sources (derived at build time, see tools/build_extras.py) ----------
const shortName = (n) => n.replace(/\s*\(.*\)$/, '');
const clip = (t, n = 200) => (t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t);
const quoteHtml = ([ref, t]) => `<blockquote class="x-q">${refLink(ref, 'v-ref')}<span>“${esc(clip(t))}”</span></blockquote>`;
const fmtCoord = (v, p, n) => `${Math.abs(v).toFixed(3)}° ${v >= 0 ? p : n}`;
async function placeData(id) {
  let d = mentionCache.get(id);
  if (!d) { d = await fetch(`data/mentions/${id}.json`).then((r) => r.json()); mentionCache.set(id, d); }
  return d;
}
async function renderExtra(which, loc) {
  const box = $('#x-' + which); box.innerHTML = '<p class="m-status">Loading…</p>';
  const d = await placeData(loc.id); if (!selected || selected.id !== loc.id) return;
  if ((which === 'people' || which === 'archaeology' || which === 'geography') && !ENG) await loadEngine().catch(() => null);
  if (which === 'geography' || which === 'archaeology') await loadTerrain();
  if (!selected || selected.id !== loc.id) return;
  box.innerHTML = which === 'history' ? historyHtml(loc, d) : which === 'people' ? peopleHtml(loc, d) : which === 'archaeology' ? archaeologyHtml(loc, d) : which === 'geography' ? geographyHtml(loc, d) : sourcesHtml(loc, d);
  wireEntity(box);
  box.querySelectorAll('[data-l]').forEach((b) => b.onclick = () => setLayer(b.dataset.l, { highlight: b.dataset.f }));
  box.querySelectorAll('[data-j]').forEach((b) => b.onclick = () => { const i = +b.dataset.i; startJourney(b.dataset.j); setTimeout(() => goStep(i), 700); });
  box.querySelectorAll('[data-q]').forEach((b) => b.onclick = () => {
    const q = b.dataset.q, id = loc.id; showTab('mentions');
    const go = (n) => { if (M.loc === id && M.data) { $('#m-q').value = q; M.q = q; M.limit = 120; renderMentions(); } else if (n < 60) setTimeout(() => go(n + 1), 50); };
    go(0);
  });
}
function historyHtml(loc, d) {
  const h = d.history, nm = esc(shortName(loc.name)), max = Math.max(1, ...h.sections.map((x) => x[1]));
  let x = `<p class="x-lead">${nm} is named in <b>${h.total}</b> KJV verse${h.total === 1 ? '' : 's'} in ${h.books} book${h.books === 1 ? '' : 's'}` +
    (h.ot && h.nt ? ` (${h.ot} in the Old Testament, ${h.nt} in the New).` : h.nt ? ', all in the New Testament.' : ', all in the Old Testament.') + '</p>';
  x += '<h4 class="x-h">Where it appears</h4><ul class="x-bars">' + h.sections.map(([s, n]) => `<li><span>${s}</span><i><em style="width:${Math.max(3, Math.round((n / max) * 100))}%"></em></i><b>${n}</b></li>`).join('') + '</ul>';
  if (h.first) x += '<h4 class="x-h">First mention</h4>' + quoteHtml(h.first);
  if (h.last) x += '<h4 class="x-h">Last mention</h4>' + quoteHtml(h.last);
  const rows = GEO ? GEO.layers.map((l) => ({ l, f: territoryAt(loc, l) })).filter((r) => r.f) : [];
  if (rows.length) x += '<h4 class="x-h">On the period maps <small>approximate boundaries</small></h4><ul class="x-terr">' +
    rows.map((r) => `<li><button data-l="${r.l.id}" data-f="${esc(r.f.name)}"><b>${esc(r.l.date)}</b><span>${esc(r.f.name)}</span><small>${esc(r.l.name)}</small></button></li>`).join('') + '</ul>';
  const js = (DATA.journeys || []).map((j) => [j, j.stops.findIndex((st) => st.place === loc.id)]).filter(([, i]) => i >= 0);
  if (js.length) x += `<h4 class="x-h">Journeys through ${nm}</h4><ul class="x-terr">` + js.map(([j, i]) => `<li><button data-j="${j.id}" data-i="${i}"><b>Stop ${i + 1}</b><span>${esc(j.name)}</span><small>${esc(j.date)}</small></button></li>`).join('') + '</ul>';
  return x + '<p class="x-fine">Counts come from this place’s KJV concordance (its other spellings included). Period maps are simplified; a place inside a shaded area was not necessarily under that power for the whole period.</p>';
}
function peopleHtml(loc, d) {
  const nm = esc(shortName(loc.name));
  const ctx = ENG && ENG.getPlaceContext(loc.id);
  if (ctx && (ctx.people.length || ctx.rulers.length)) {
    let x = '';
    if (ctx.rulers.length) x += `<h4 class="x-h">Called king of ${nm}</h4><div class="e-chips">${ctx.rulers.map((r) => entLink(r.person)).join('')}</div>`;
    x += `<h4 class="x-h">Named in the same verse <small>most often first</small></h4><ul class="x-people">` + ctx.people.slice(0, 24).map((p) =>
      `<li><div class="x-pn">${entLink(p.person)} <small>${p.n} verse${p.n === 1 ? '' : 's'}</small></div>${p.person.description ? `<div class="x-note">${esc(p.person.description)}</div>` : ''}<div class="x-refs">${p.refs.slice(0, 4).map((v) => vidLink(v)).join('')}<button class="x-more" data-q="${esc((p.person.kjvNames || [p.person.name]).join(' or '))}">${p.n > 4 ? `All ${p.n} →` : 'In context →'}</button></div></li>`).join('') + '</ul>';
    return x + '<p class="x-fine">People are told apart by STEPBible TIPNR (CC BY 4.0) verse by verse, so two people who share a name are listed separately. Being named in the same verse does not mean the person was there.</p>';
  }
  if (!d.people.length) return `<p class="x-lead">No well-known biblical figure is named in the same KJV verse as ${nm}.</p><p class="x-fine">See All mentions for every verse about ${nm}.</p>`;
  return `<p class="x-lead">Biblical figures named in the same KJV verse as ${nm}, most often first.</p><ul class="x-people">` + d.people.map((p) => {
    const q = p.q || p.name.split(' (')[0].split(',')[0];
    return `<li><div class="x-pn">${esc(p.name)} <small>${p.count} verse${p.count === 1 ? '' : 's'}</small></div>${p.note ? `<div class="x-note">${esc(p.note)}</div>` : ''}` +
      `<div class="x-refs">${p.refs.map((r) => refLink(r, 'x-ref')).join('')}<button class="x-more" data-q="${esc(q)}">${p.count > p.refs.length ? `All ${p.count} →` : 'In context →'}</button></div></li>`;
  }).join('') + '</ul><p class="x-fine">Found by matching personal names in the verse text, so it shows who is named alongside the place, not that they were there. People who share a name are only told apart where noted.</p>';
}
// the confidence badge, and the line that credits OpenBible.info with its OWN level and score; where this atlas changed the level
// after review, it says so (Cosmo recheck NEW-S1)
function confHtml(c) {
  const badge = c.level === 'low' ? '<span class="badge">Location uncertain</span>' : c.level === 'medium' ? '<span class="badge medium">Probable location</span>' : '<span class="badge high">Location confident</span>';
  const pct = (sc) => (sc == null ? '' : ` (${Math.round(sc / 10)}%)`);
  if (c.override) {
    const ob = c.obLevel && c.score != null ? `OpenBible.info: ${c.obLevel}${pct(c.score)}` : 'No OpenBible.info score';
    return `${badge}Adjusted for this atlas: ${c.level}. <span class="ob-orig">${ob}.</span>`;
  }
  return `${badge}OpenBible.info confidence: ${c.level}${c.level === 'high' ? '' : pct(c.score)}`;
}
function sourcesHtml(loc, d) {
  const s = d.sources, c = s.conf, link = (u, t, sub) => `<li><a href="${u}" target="_blank" rel="noopener">${esc(t)} <span aria-hidden="true">↗</span></a><small>${esc(sub)}</small></li>`;
  let x = '<h4 class="x-h">Location confidence</h4>';
  x += c ? `<p class="p-conf">${confHtml(loc.conf || c)}</p>`
    : '<p class="x-lead">No OpenBible.info record is matched to this place.</p>';
  x += `<h4 class="x-h">Modern site</h4><p class="x-lead">${esc(s.site)}</p><p class="x-coord">${fmtCoord(s.lat, 'N', 'S')} · ${fmtCoord(s.lng, 'E', 'W')} <small>marker position</small></p>`;
  x += '<h4 class="x-h">Links</h4><ul class="x-links">';
  if (s.ob) x += link(`https://www.openbible.info/geo/ancient/${s.ob}`, `OpenBible.info: ${s.obName}`, 'proposed identifications, scores and their sources');
  if (d.history.first) { const u = scribeUrl(d.history.first[0]); if (u) x += link(u, `Hive Scribe: ${d.history.first[0]}`, 'first mention, KJV'); }
  x += link(`https://www.openstreetmap.org/?mlat=${s.lat}&mlon=${s.lng}#map=11/${s.lat}/${s.lng}`, 'OpenStreetMap', 'the marker position on a modern map');
  x += '</ul><h4 class="x-h">Where this page comes from</h4><ul class="x-how">' +
    '<li>Scripture: King James Version (public domain). Every reference is checked against a local KJV text when the data is built.</li>' +
    `<li>${loc.ob ? 'Coordinates and confidence: OpenBible.info Bible Geocoding Data (CC BY 4.0).' : 'Coordinates: placed by hand for the first 25 places; confidence: OpenBible.info (CC BY 4.0).'}</li>` +
    '<li>All mentions, History and People are generated from the KJV text; nothing is added from outside it.</li>' +
    '<li>Period maps: historical-basemaps (GPL-3.0, modified) and hand-drawn approximations.</li></ul>';
  return x;
}

// ---------- Hive Scribe reader: verses open inside the Atlas, map state untouched ----------
// Scribe (scribe.codex-hive.com) sends no X-Frame-Options or CSP frame-ancestors (checked 2026-11-26),
// so it can be framed. If that ever changes, set SCRIBE_EMBED = false and every verse opens in a new tab.
const SCRIBE_ORIGIN = 'https://scribe.codex-hive.com', SCRIBE_EMBED = true;
let readerN = 0, readerT = 0, readerFrom = null;
function refFromUrl(u) {
  const m = /#([a-z0-9]+)\.(\d+)\.(\d+)/i.exec(u); if (!m) return 'Hive Scribe';
  const book = Object.keys(DATA.scribe).find((k) => DATA.scribe[k] === m[1]); return book ? `${book} ${m[2]}:${m[3]}` : 'Hive Scribe';
}
function openReader(url, label) {
  if (!SCRIBE_EMBED) { window.open(url, '_blank', 'noopener'); return; }
  const r = $('#reader'), f = $('#r-frame'), msg = $('#r-msg');
  readerFrom = document.activeElement;
  $('#r-ref').textContent = label || refFromUrl(url);
  $('#r-open').href = url; msg.hidden = true; clearTimeout(readerT);
  if (navigator.onLine === false) {
    f.removeAttribute('src'); f.hidden = true; msg.hidden = false;
    msg.innerHTML = `Hive Scribe needs an internet connection, and this device looks offline. The map keeps working.<br><a href="${esc(url)}" target="_blank" rel="noopener">Try opening it in a new tab ↗</a>`;
  } else {
    // Scribe reads its #book.chapter.verse route when the page loads, so each verse gets a fresh load
    const u = new URL(url); u.searchParams.set('from', 'atlas'); u.searchParams.set('n', String(++readerN));
    f.hidden = false; f.dataset.loaded = ''; f.src = u.href;
    readerT = setTimeout(() => { if (!f.dataset.loaded) { msg.hidden = false; msg.innerHTML = `Hive Scribe is taking a while to load. <a href="${esc(url)}" target="_blank" rel="noopener">Open it in a new tab ↗</a>`; } }, 15000);
  }
  r.hidden = false; r.setAttribute('aria-hidden', 'false'); requestAnimationFrame(() => r.classList.add('open'));
  document.body.classList.add('reader-open'); $('#r-back').focus({ preventScroll: true });
}
function closeReader() {
  const r = $('#reader'); if (r.hidden) return;
  r.classList.remove('open'); r.setAttribute('aria-hidden', 'true'); document.body.classList.remove('reader-open'); clearTimeout(readerT);
  setTimeout(() => { if (!r.classList.contains('open')) r.hidden = true; }, 300);
  if (readerFrom && readerFrom.focus) readerFrom.focus({ preventScroll: true });
}
const readerOpen = () => !$('#reader').hidden && $('#reader').classList.contains('open');
$('#r-frame').addEventListener('load', (e) => { if (e.target.getAttribute('src')) { e.target.dataset.loaded = '1'; $('#r-msg').hidden = true; } });
$('#r-back').addEventListener('click', closeReader);
// every verse link (overview, all mentions, people, journeys, history…) opens the reader; Ctrl/⌘/Shift/middle-click still opens a real tab
document.addEventListener('click', (e) => {
  const a = e.target.closest && e.target.closest(`a[href^="${SCRIBE_ORIGIN}/#"]`);
  if (!a || a.id === 'r-open' || a.closest('#r-msg')) return;
  if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault(); openReader(a.href, a.dataset.ref || refFromUrl(a.href));
});
// Scribe -> Atlas: if Scribe (framed or in another tab of this window) posts {type:'hive-atlas:open', place|journey}, show it on the map
addEventListener('message', (e) => {
  if (e.origin !== SCRIBE_ORIGIN || !e.data || e.data.type !== 'hive-atlas:open' || !DATA) return;
  closeReader();
  if (e.data.journey && (DATA.journeys || []).some((j) => j.id === e.data.journey)) startJourney(String(e.data.journey));
  else if (e.data.place && byId.has(e.data.place)) { if (!byId.get(e.data.place).shown) setEra('all', true); select(String(e.data.place)); }
});

// ---------- save place (localStorage) + copy place link ----------
const SAVE_KEY = 'scriptureAtlas.saved';
const getSaved = () => { try { const a = JSON.parse(localStorage.getItem(SAVE_KEY) || '[]'); return Array.isArray(a) ? a : []; } catch { return []; } };
function setSaved(a) { try { localStorage.setItem(SAVE_KEY, JSON.stringify(a)); } catch { /* private mode */ } renderSaveBtn(); if (!$('#menu-pop').hidden) renderMenu(); }
function toggleSave(id) { const a = getSaved(), i = a.indexOf(id); if (i >= 0) a.splice(i, 1); else a.unshift(id); setSaved(a); toast(i >= 0 ? 'Removed from saved places' : `Saved ${shortName(byId.get(id).loc.name)}`); }
function renderSaveBtn() { if (!selected) return; const on = getSaved().includes(selected.id); $('#p-save').setAttribute('aria-pressed', String(on)); $('#p-save span').textContent = on ? 'Saved' : 'Save place'; }
const placeLink = (id) => location.href.split('#')[0] + '#place-' + id;
async function copyLink(id) {
  const u = placeLink(id); let ok = false;
  try { await navigator.clipboard.writeText(u); ok = true; } catch {
    const ta = document.createElement('textarea'); ta.value = u; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
    document.body.appendChild(ta); ta.select(); try { ok = document.execCommand('copy'); } catch { ok = false; } ta.remove();
  }
  window.__lastCopied = u; toast(ok ? 'Link copied' : 'Copy this link: ' + u);
}
let toastT = 0;
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.hidden = false; requestAnimationFrame(() => t.classList.add('on')); clearTimeout(toastT); toastT = setTimeout(() => { t.classList.remove('on'); setTimeout(() => { t.hidden = true; }, 300); }, 2400); }
$('#p-save').addEventListener('click', () => selected && toggleSave(selected.id));
$('#p-copy').addEventListener('click', () => selected && copyLink(selected.id));
function renderMenu() {
  const a = getSaved().filter((id) => byId.has(id)), pop = $('#menu-pop');
  pop.innerHTML = `<h4>Saved places <small>${a.length}</small></h4>` + (a.length
    ? `<ul class="saved">${a.map((id) => { const l = byId.get(id).loc; return `<li><button class="s-go" data-id="${id}"><b>${esc(l.name)}</b><small>${esc(l.eras.map(eraLabel).join(' · '))}</small></button><button class="s-del" data-id="${id}" aria-label="Remove ${esc(l.name)} from saved places">✕</button></li>`; }).join('')}</ul>`
    : '<p class="fine">Nothing saved yet. Open a place and choose “Save place”. Saved places stay in this browser only.</p>') +
    `<div class="grp">View</div><button class="m-act" id="menu-reset">Reset view</button>${selected ? `<button class="m-act" id="menu-copy">Copy link to ${esc(shortName(selected.name))}</button>` : ''}` +
    '<p class="fine"><a href="NOTICE.txt" target="_blank" data-notice>Credits &amp; licenses</a></p>';
  pop.querySelectorAll('.s-go').forEach((b) => b.onclick = () => { closePops(); chooseResult(byId.get(b.dataset.id)); });
  pop.querySelectorAll('.s-del').forEach((b) => b.onclick = (e) => { e.stopPropagation(); setSaved(getSaved().filter((x) => x !== b.dataset.id)); });
  $('#menu-reset').onclick = () => { closePops(); resetView(); };
  if ($('#menu-copy')) $('#menu-copy').onclick = () => copyLink(selected.id);
}
function closePops() { for (const [p, b] of [['#menu-pop', '#menu-btn'], ['#journeys-pop', '#journeys-btn'], ['#layers-pop', '#layers-btn']]) { $(p).hidden = true; $(b).setAttribute('aria-expanded', 'false'); } closePlaces(); }
$('#menu-btn').addEventListener('click', (e) => { e.stopPropagation(); const open = $('#menu-pop').hidden; closePops(); if (open) { renderMenu(); $('#menu-pop').hidden = false; $('#menu-btn').setAttribute('aria-expanded', 'true'); } });
document.addEventListener('pointerdown', (e) => { if (!e.target.closest('#menu-pop') && !e.target.closest('#menu-btn')) { $('#menu-pop').hidden = true; $('#menu-btn').setAttribute('aria-expanded', 'false'); } });
$('#p-explore').addEventListener('click', () => showTab('mentions'));

function openPanel(loc) {
  $('#p-name').textContent = loc.name;
  $('#p-eras').innerHTML = loc.eras.map((e) => `<span class="pill">${eraLabel(e)}</span>`).join('');
  $('#p-desc').textContent = loc.description;
  $('#p-site span').textContent = loc.site;
  const pc = $('#p-conf'), c = loc.conf;
  if (c) {
    pc.hidden = false;
    pc.innerHTML = confHtml(c);
  } else pc.hidden = true;
  const t = territoryOf(loc), tb = $('#p-terr');
  if (t) { tb.hidden = false; tb.querySelector('span').textContent = `In ${t.f.sub && t.lay.id === 'rome' ? 'the Roman province of ' + t.f.name : /^(Egypt|Canaan|Elam|Urartu|Assyria|Babylonia|Sumer)/.test(t.f.name) ? t.f.name : 'the ' + t.f.name}, ${t.lay.date} (approximate)`; tb.onclick = () => setLayer(t.lay.id, { highlight: t.f.name }); }
  else tb.hidden = true;
  const qs = loc.quotes || loc.verses.map((v) => ({ ref: v, snippet: '' }));
  $('#p-verses').innerHTML = qs.map((q) => { const u = scribeUrl(q.ref); return `<li>${BOOK}<div>${refLink(q.ref, 'v-ref')}<span class="v-snip">${q.snippet ? '“' + esc(q.snippet) + '”' : ''}</span>${u ? `<a class="v-ch" href="${u}" target="_blank" rel="noopener" data-ref="${esc(q.ref)}">Read full chapter</a>` : ''}</div></li>`; }).join('');
  $('#p-explore-label').textContent = 'Explore ' + loc.name.replace(/\s*\(.*\)$/, '');
  renderPlaceNames(loc);
  $("#tab-count").textContent = loc.mentions;
  showTab('overview'); renderSaveBtn();
  endJourney(true);
  panel.classList.add('open'); panel.setAttribute('aria-hidden', 'false'); document.body.classList.add('panel-open');
  panelOpen = true; $('#help').classList.add('fade');
  if (t) setLayer(t.lay.id, { highlight: t.f.name });
}
function closePanel() {
  endJourney(true); closeEntity();
  panel.classList.remove('open', 'wide', 'tall', 'journey'); panel.setAttribute('aria-hidden', 'true'); document.body.classList.remove('panel-open', 'panel-wide');
  panelOpen = false; selected = null; VR.showPlace(null); selRing.visible = false; if (selRing.parent) selRing.parent.remove(selRing);
  showSites();
  if (hlFeature) setLayer(activeLayer);
  scheduleHash();
  poke();
}
$('#p-close').addEventListener('click', closePanel);
addEventListener('keydown', (e) => {
  if (JR && document.activeElement.tagName !== 'INPUT' && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { goStep(Math.max(0, Math.min(JR.j.stops.length - 1, JR.step + (e.key === 'ArrowRight' ? 1 : -1)))); return; }
  if (e.key === 'Escape' && readerOpen()) { closeReader(); return; }
  if (e.key === 'Escape') { if (!$('#places').hidden) { closePlaces(); return; } if (!$('#menu-pop').hidden) { closePops(); return; } if (!$('#journeys-pop').hidden) { $('#journeys-pop').hidden = true; return; } if (!$('#layers-pop').hidden) { $('#layers-pop').hidden = true; return; } if (panelOpen && document.activeElement !== $('#m-q')) closePanel(); }
  if (e.key === '/' && document.activeElement.tagName !== 'INPUT') { e.preventDefault(); search.focus(); }
});
{ let y0 = null;
  panel.addEventListener('touchstart', (e) => { y0 = panel.scrollTop <= 0 ? e.touches[0].clientY : null; }, { passive: true });
  panel.addEventListener('touchend', (e) => { if (y0 != null && isMobile() && e.changedTouches[0].clientY - y0 > 80) closePanel(); y0 = null; }); }

// ---------- all mentions (lazy-loaded concordance) ----------
const mentionCache = new Map();
const M = { loc: null, data: null, group: 'main', q: '', book: null, limit: 120, closed: new Set() };
async function loadMentions(loc) {
  if (M.loc === loc.id && M.data) return;
  M.loc = loc.id; M.data = null; M.group = 'main'; M.q = ''; M.book = null; M.limit = 120; M.closed = new Set();
  $('#m-q').value = ''; $('#m-list').innerHTML = ''; $('#m-status').textContent = 'Loading verses…';
  const d = await placeData(loc.id);
  if (M.loc !== loc.id) return;
  M.data = d; renderMentions();
}
function termRx(terms) { return new RegExp('(?<![A-Za-zÀ-ÿ\\-])(' + [...terms].sort((a, b) => b.length - a.length).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![A-Za-zÀ-ÿ\\-])', 'g'); }
function renderMentions() {
  const d = M.data, loc = byId.get(M.loc).loc, g = d.groups.find((x) => x.id === M.group) || d.groups[0];
  $('#m-title').textContent = g.id === 'main' ? `Verses that mention ${loc.name.replace(/\s*\(.*\)$/, '')} (${g.count})` : `Verses that mention ${g.label} (${g.count})`;
  $('#m-note').textContent = g.note || '';
  $('#m-groups').innerHTML = d.groups.length > 1 ? d.groups.map((x) => `<button data-g="${x.id}" aria-pressed="${x.id === g.id}">${esc(x.id === 'main' ? loc.name.replace(/\s*\(.*\)$/, '') : x.label)} <small>${x.count}</small></button>`).join('') : '';
  $('#m-groups').querySelectorAll('button').forEach((b) => b.onclick = () => { M.group = b.dataset.g; M.book = null; M.limit = 120; renderMentions(); });
  const bookOf = (ref) => ref.replace(/\s+\d+:\d+$/, '');
  const counts = new Map(); for (const [ref] of g.verses) { const b = bookOf(ref); counts.set(b, (counts.get(b) || 0) + 1); }
  $('#m-books').innerHTML = [...counts].map(([b, n]) => `<button data-b="${esc(b)}" aria-pressed="${M.book === b}">${esc(b)}<b>${n}</b></button>`).join('');
  $('#m-books').querySelectorAll('button').forEach((b) => b.onclick = () => { M.book = M.book === b.dataset.b ? null : b.dataset.b; M.limit = 120; renderMentions(); });
  const q = M.q.trim().toLowerCase(), alts = q.split(/\s+or\s+/).filter(Boolean);   // "Nebuchadnezzar or Nebuchadrezzar"
  const list = g.verses.filter(([ref, t]) => (!M.book || bookOf(ref) === M.book) && (!q || alts.some((a) => ref.toLowerCase().includes(a) || t.toLowerCase().includes(a))));
  const shown = list.slice(0, M.limit), rx = termRx(g.terms);
  let html = '', cur = null;
  for (const [ref, t] of shown) {
    const b = bookOf(ref);
    if (b !== cur) { if (cur) html += '</ul></div>'; cur = b; html += `<div class="m-book${M.closed.has(b) ? ' closed' : ''}" data-b="${esc(b)}"><button aria-expanded="${!M.closed.has(b)}">${esc(b)}<small>${list.filter((x) => bookOf(x[0]) === b).length}</small></button><ul class="m-verses">`; }
    html += `<li>${refLink(ref, 'mv-ref')}${esc(t).replace(rx, '<mark>$1</mark>')}</li>`;
  }
  if (cur) html += '</ul></div>';
  $('#m-list').innerHTML = html;
  $('#m-list').querySelectorAll('.m-book>button').forEach((b) => b.onclick = () => { const box = b.parentElement, k = box.dataset.b; box.classList.toggle('closed'); box.classList.contains('closed') ? M.closed.add(k) : M.closed.delete(k); b.setAttribute('aria-expanded', String(!box.classList.contains('closed'))); });
  $('#m-status').textContent = list.length === g.count ? `${g.count} verse${g.count === 1 ? '' : 's'} in ${counts.size} book${counts.size === 1 ? '' : 's'} (KJV)` : `Showing ${list.length} of ${g.count}`;
  const more = $('#m-more'), rest = list.length - shown.length;
  more.hidden = rest <= 0; more.textContent = `Show more (${rest} remaining)`;
}
$('#m-more').addEventListener('click', () => { M.limit += 150; renderMentions(); });
{ let t; $('#m-q').addEventListener('input', (e) => { clearTimeout(t); t = setTimeout(() => { M.q = e.target.value; M.limit = 120; if (M.data) renderMentions(); }, 120); }); }

function select(id) {
  const m = byId.get(id); if (!m) return;
  if (ENT) closeEntity();
  selected = m.loc;
  m.group.add(selRing); selRing.visible = true;
  openPanel(m.loc); flyTo(m.loc); showSites(); VR.showPlace(m.loc);
  scheduleHash(0);
}


// ---------- journeys: animated routes with a step list ----------
let JR = null;
// one material per drawn leg: u0/u1 place the leg inside the whole route so the reveal animation runs end to end;
// dash: 0 solid (land), 1 long dashes (sea), 2 short dots (uncertain or illustrative)
const routeMat = (color, op, dash, add, u0 = 0, u1 = 1) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending,
  uniforms: { prog: { value: 0 }, dash: { value: dash }, dashN: { value: 60 }, color: { value: new THREE.Color(color) }, op: { value: op }, u0: { value: u0 }, u1: { value: u1 }, lift: LIFT, thick: THICK, RR: { value: R } },
  // v0.4.2: at close range a route sinks toward the ground and thins (it would otherwise float kilometres up and fill the screen)
  vertexShader: `attribute vec3 ctr; uniform float lift; uniform float thick; uniform float RR; varying vec2 vUv;
    void main(){ vUv = uv; float h = length(ctr) - RR; vec3 c = normalize(ctr) * (RR + h * lift); vec3 p = c + (position - ctr) * thick;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
  fragmentShader: `uniform float prog; uniform float dash; uniform float dashN; uniform vec3 color; uniform float op; uniform float u0; uniform float u1; varying vec2 vUv;
    void main(){ float g = mix(u0, u1, vUv.x); if (g > prog) discard;
      float f = fract(vUv.x * dashN);
      if (dash > 0.5 && dash < 1.5 && f > 0.62) discard;
      if (dash > 1.5 && (f > 0.32)) discard;
      float head = smoothstep(prog - 0.03, prog, g) * step(prog, 0.999);
      gl_FragColor = vec4(mix(color, vec3(0.96, 0.89, 0.72), head), op); }`,
});
// per-vertex centre line of a TubeGeometry (TubeGeometry samples the curve at i / segments), used by the route shader
function tube(curve, segs, rad, radial) {
  const g = new THREE.TubeGeometry(curve, segs, rad, radial, false), c = new Float32Array(g.attributes.position.count * 3);
  for (let i = 0; i <= segs; i++) { const p = curve.getPointAt(i / segs); for (let j = 0; j <= radial; j++) c.set([p.x, p.y, p.z], (i * (radial + 1) + j) * 3); }
  g.setAttribute('ctr', new THREE.BufferAttribute(c, 3)); return g;
}
const LEG_STYLE = { land: ['#F5E3B7', '#E8BC65', 0], sea: ['#9fd2f2', '#4f9fd6', 1], uncertain: ['#E4DFD2', '#A99B80', 2] };
function legMode(a, b) {
  if (b.breakBefore) return 'none';
  if (b.via === 'sea') return 'sea';
  const ill = /illustrative/.test((a.caption || '') + (b.caption || ''));
  return a.certainty === 'uncertain' || b.certainty === 'uncertain' || ill ? 'uncertain' : 'land';
}
function renderJourneysPop() {
  const pop = $('#journeys-pop'); if (!DATA.journeys) return;
  const opt = (j) => `<button class="jopt" data-j="${j.id}" aria-pressed="${!!JR && JR.j.id === j.id}"><b>${esc(j.name)}</b><small>${esc(j.date)} · ${j.stops.length} stops</small></button>`;
  // New Testament era: the apostles' journeys (every stop cites Acts) come first and are emphasized (Valentin, v0.4.1)
  const nt = activeEra === 'nt', grp = (k, label, js, cls = '') => (js.length ? `<div class="jgrp${cls}" data-t="${k}"><div class="grp">${label} <small>${js.length}</small></div><div class="jlist">${js.map(opt).join('')}</div></div>` : '');
  const ot = DATA.journeys.filter((j) => (j.testament || 'OT') === 'OT'), ntj = DATA.journeys.filter((j) => j.testament === 'NT');
  const ap = ntj.filter((j) => j.apostles), rest = ntj.filter((j) => !j.apostles);
  const ntHtml = grp('AP', 'The apostles’ journeys <i>Acts</i>', ap, ' apostles' + (nt ? ' emph' : '')) + (nt && ap.length ? '<p class="fine ap-note">In the New Testament era these routes are traced faintly on the globe.</p>' : '') + grp('NT', ap.length ? 'Gospels' : 'New Testament', rest);
  pop.innerHTML = '<h4>Journeys</h4>' + (location.protocol === 'file:' ? '' : '<a href="./origins.html" style="display:block;padding:12px;color:#efc578">Abraham · Fly from Ur to Hebron →</a><a href="./exodus.html?v=mobile2" style="display:block;padding:12px;color:#efc578">Exodus · Egypt to Jericho →</a><a href="./expeditions.html" style="display:block;padding:12px;color:#efc578">Explore terrain &amp; field journals →</a>') + (nt ? ntHtml + grp('OT', 'Old Testament', ot) : grp('OT', 'Old Testament', ot) + ntHtml) +
    '<p class="fine">Routes connect the stopping places named in scripture; paths between them are drawn as simple arcs.</p>';
  pop.querySelectorAll('.jopt').forEach((b) => b.addEventListener('click', () => { pop.hidden = true; $('#journeys-btn').setAttribute('aria-expanded', 'false'); startJourney(b.dataset.j); }));
}
$('#journeys-btn').addEventListener('click', (e) => { e.stopPropagation(); const pop = $('#journeys-pop'); pop.hidden = !pop.hidden; $('#journeys-btn').setAttribute('aria-expanded', String(!pop.hidden)); if (!pop.hidden) { $('#layers-pop').hidden = true; renderJourneysPop(); } });
document.addEventListener('pointerdown', (e) => { if (!e.target.closest('#journeys-pop') && !e.target.closest('#journeys-btn')) { $('#journeys-pop').hidden = true; $('#journeys-btn').setAttribute('aria-expanded', 'false'); } });

let APR = null;   // faint routes of the apostles' journeys, shown in the New Testament era when no journey is running
function updateApostleRoutes() {
  const want = activeEra === 'nt' && !JR && !FOCUS && !ENT;
  if (want && !APR) {
    APR = new THREE.Group();
    for (const j of (DATA.journeys || []).filter((x) => x.apostles)) {
      for (let i = 1; i < j.stops.length; i++) {
        const A = j.stops[i - 1], B = j.stops[i]; if (B.breakBefore) continue;
        const a = toVec(A.lat, A.lng, 1).normalize(), b = toVec(B.lat, B.lng, 1).normalize(), ang = a.angleTo(b); if (ang < 1e-6) continue;
        const pts = [], n = Math.max(6, Math.ceil(ang * 180 / 0.8));
        for (let k = 0; k <= n; k++) { const f = k / n; pts.push(a.clone().multiplyScalar(Math.sin((1 - f) * ang)).add(b.clone().multiplyScalar(Math.sin(f * ang))).divideScalar(Math.sin(ang) || 1).normalize().multiplyScalar(R * 1.0045)); }
        const mat = routeMat(B.via === 'sea' ? 0x9fd2f2 : 0xE8BC65, 0.6, 0, false); mat.uniforms.prog.value = 1;
        const line = new THREE.Mesh(tube(new THREE.CatmullRomCurve3(pts), Math.min(200, pts.length * 2), 0.24, 5), mat);
        line.renderOrder = 4; APR.add(line);
      }
    }
    scene.add(APR);
  }
  if (APR) APR.visible = want;
  document.body.classList.toggle('apostles-era', want);
}
function startJourney(id, step = 0) {
  const j = (DATA.journeys || []).find((x) => x.id === id); if (!j) return;
  endJourney(true); closeEntity();
  if (panelOpen) { selected = null; selRing.visible = false; if (selRing.parent) selRing.parent.remove(selRing); }
  // era, timeline and overlay follow the journey
  setEra(j.era, false, true);
  if (j.year != null) { TL.year = j.year; $('#tl-range').value = j.year; }
  setLayer(j.layer || ERA_LAYER[j.era] || null);
  // route: great-circle arcs between consecutive distinct stops, slightly raised; each leg drawn by how it was travelled
  const uniq = [];
  j.stops.forEach((st) => { if (!uniq.length || uniq[uniq.length - 1].place !== st.place || st.breakBefore) uniq.push(st); });
  const legs = []; let total = 0;
  for (let i = 0; i < uniq.length - 1; i++) {
    const A = uniq[i], B = uniq[i + 1], a = toVec(A.lat, A.lng, 1).normalize(), b = toVec(B.lat, B.lng, 1).normalize();
    const ang = a.angleTo(b), mode = legMode(A, B);
    if (ang < 1e-6) continue;
    legs.push({ a, b, ang, mode, t0: total }); if (mode !== 'none') total += ang;
  }
  const meshes = [], cometPts = [];
  for (const L of legs) {
    if (L.mode === 'none') continue;
    const pts = [], n = Math.max(8, Math.ceil(L.ang * 180 / 0.6));
    for (let k = 0; k <= n; k++) {
      const f = k / n, v = new THREE.Vector3().copy(L.a).multiplyScalar(Math.sin((1 - f) * L.ang)).add(L.b.clone().multiplyScalar(Math.sin(f * L.ang))).divideScalar(Math.sin(L.ang) || 1);
      pts.push(v.normalize().multiplyScalar(R * (1.004 + 0.03 * Math.sin(Math.PI * f) * Math.min(1, L.ang * 5))));
    }
    cometPts.push(...(cometPts.length ? pts.slice(1) : pts));
    const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal'), segs = Math.min(600, pts.length * 3);
    const [c1, c2, dash] = LEG_STYLE[L.mode], u0 = L.t0 / total, u1 = (L.t0 + L.ang) / total;
    const core = new THREE.Mesh(tube(curve, segs, L.mode === 'land' ? 0.17 : 0.15, 6), routeMat(c1, L.mode === 'uncertain' ? 0.85 : 0.95, dash, false, u0, u1));
    const glow = new THREE.Mesh(tube(curve, segs, 0.55, 8), routeMat(c2, L.mode === 'uncertain' ? 0.08 : 0.16, dash, true, u0, u1));
    const dn = Math.max(4, L.ang * (dash === 2 ? 520 : 260)); core.material.uniforms.dashN.value = glow.material.uniforms.dashN.value = dn;
    core.renderOrder = 6; glow.renderOrder = 5; scene.add(core, glow); meshes.push(core, glow);
  }
  const curve = new THREE.CatmullRomCurve3(cometPts.length > 1 ? cometPts : [toVec(j.stops[0].lat, j.stops[0].lng, R * 1.005), toVec(j.stops[0].lat, j.stops[0].lng, R * 1.006)], false, 'centripetal');
  const comet = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: 0xF5E3B7, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false }));
  comet.scale.setScalar(3.2);
  scene.add(comet);
  // numbered stop markers (clickable)
  const stops = [], seen = new Map();
  j.stops.forEach((st, i) => { const k = st.place || `@${st.lat},${st.lng}`; if (!seen.has(k)) seen.set(k, []); seen.get(k).push(i); });
  for (const [place, idx] of seen) {
    const st = j.stops[idx[0]], el = document.createElement('button');
    el.className = 'jstop' + (idx.some((i) => j.stops[i].unc) ? ' unc' : ''); el.textContent = idx.map((i) => i + 1).join('·'); el.title = st.title; el.dataset.idx = idx.join(',');
    el.addEventListener('pointerdown', (e) => e.stopPropagation());
    el.addEventListener('click', (e) => { e.stopPropagation(); const cur = idx.indexOf(JR.step); goStep(idx[(cur + 1) % idx.length]); });
    const obj = new CSS2DObject(el); floatAt(obj, st.lat, st.lng, 1.2); scene.add(obj);
    stops.push({ el, obj, idx });
  }
  JR = { j, step: -1, meshes, comet, curve, stops, t0: performance.now(), dur: 2200 + j.stops.length * 220 }; updateApostleRoutes();
  // panel in journey mode
  $('#p-name').textContent = j.name;
  $('#j-meta').innerHTML = `<span class="pill">${eraLabel(j.era)}</span><span class="pill">${esc(j.date)}</span>`;
  $('#j-note').innerHTML = esc(j.note).replace('One traditional reconstruction', '<em>One traditional reconstruction</em>');
  const used = new Set(legs.map((L) => L.mode)); $('#j-legend').querySelectorAll('li').forEach((li) => { li.hidden = !used.has(li.className.slice(2).replace('gap', 'none').replace('unc', 'uncertain')); });
  const prof = (GEOG && GEOG.profiles[j.id]) || [];
  $('#j-steps').innerHTML = j.stops.map((st, i) => `<li data-i="${i}" class="${st.unc ? 'unc' : ''}${st.breakBefore ? ' brk' : ''}"><button data-n="${i + 1}">${esc(st.title)}${st.certainty === 'uncertain' ? ' <span class="j-unc">uncertain</span>' : st.certainty === 'probable' ? ' <span class="j-unc prob">probable</span>' : ''}</button><div class="j-body">${refLink(st.ref, 'j-ref')}“${esc(st.text)}”` +
    (st.also || []).map((v) => `<p class="j-also">${refLink(v.ref, 'j-ref')}“${esc(v.text)}”</p>`).join('') +
    (st.caption ? `<p class="j-cap">${esc(st.caption)}</p>` : '') + (st.via === 'sea' && st.viaRef ? `<p class="j-cap">By sea: ${refLink(st.viaRef, 'j-ref')}</p>` : '') +
    profileSvg(prof.find((L) => L.to === i)) +
    (st.place && byId.has(st.place) ? `<button class="j-open" data-p="${st.place}">Open ${esc(byId.get(st.place).loc.name)} →</button>` : '') + '</div></li>').join('');
  $('#j-steps').querySelectorAll('li>button').forEach((b) => b.addEventListener('click', () => goStep(+b.parentElement.dataset.i)));
  $('#j-steps').querySelectorAll('.j-open').forEach((b) => b.addEventListener('click', () => { const pid = b.dataset.p; endJourney(); select(pid); }));
  $('#view-journey').hidden = false;
  panel.classList.remove('wide', 'tall'); document.body.classList.remove('panel-wide');
  panel.classList.add('open', 'journey'); panel.setAttribute('aria-hidden', 'false'); document.body.classList.add('panel-open');
  panelOpen = true; $('#help').classList.add('fade'); panel.scrollTop = 0;
  // frame the whole route
  if (!GEOG) loadTerrain().then(() => { if (JR && JR.j.id === j.id) startJourney(j.id); });
  const c = new THREE.Vector3(); uniq.forEach((st) => c.add(toVec(st.lat, st.lng, 1).normalize())); c.normalize();
  let spread = 0; uniq.forEach((st) => { spread = Math.max(spread, c.angleTo(toVec(st.lat, st.lng, 1).normalize())); });
  const lat = 90 - THREE.MathUtils.radToDeg(Math.acos(c.y)), lng = THREE.MathUtils.radToDeg(Math.atan2(c.z, -c.x)) - 180;
  flyTo({ lat, lng }, THREE.MathUtils.clamp(R + 32 + spread * 600, 138, 300) + (isMobile() ? 60 : 0));
  if (parseHash(location.hash.slice(1)).journey !== j.id) history.pushState(null, '', '#journey-' + j.id + (TL.year != null ? '' : '')); scheduleHash();
  renderJourneysPop();
}
function goStep(i) {
  if (!JR) return; const st = JR.j.stops[i]; if (!st) return;
  JR.step = i; scheduleHash();
  $('#j-steps').querySelectorAll('li').forEach((li) => li.classList.toggle('on', +li.dataset.i === i));
  JR.stops.forEach((s) => s.el.classList.toggle('on', s.idx.includes(i)));
  const li = $(`#j-steps li[data-i="${i}"]`); if (li) li.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  flyTo({ lat: st.lat, lng: st.lng }, Math.max(MIN_D + 40, Math.min(camera.position.length(), isMobile() ? 240 : 210)));
}
function endJourney(silent = false) {
  if (!JR) return;
  for (const o of JR.meshes) { scene.remove(o); o.geometry.dispose(); o.material.dispose(); }
  scene.remove(JR.comet); JR.comet.material.dispose();
  for (const s of JR.stops) { scene.remove(s.obj); s.el.remove(); }
  JR = null; $('#view-journey').hidden = true; panel.classList.remove('journey'); updateApostleRoutes();
  if (!silent) { panel.classList.remove('open'); panel.setAttribute('aria-hidden', 'true'); document.body.classList.remove('panel-open', 'panel-wide'); panelOpen = false; }
}
function stepJourney(t) {
  if (!JR) return;
  const p = Math.min(1, (performance.now() - JR.t0) / JR.dur);
  for (const o of JR.meshes) o.material.uniforms.prog.value = p;
  const u = p < 1 ? p : (t * 0.08) % 1;
  { const q = JR.curve.getPointAt(Math.min(u, 0.9999)), h = q.length() - R; JR.comet.position.copy(q.normalize().multiplyScalar(R + h * LIFT.value)); JR.comet.scale.setScalar(3.2 * Math.max(THICK.value, 0.05)); }
  JR.comet.material.opacity = p < 1 ? 0.9 : 0.55;
  for (const s of JR.stops) s.obj.visible = facing(s.obj);
}
$('#j-play').addEventListener('click', () => { if (JR) JR.t0 = performance.now(); });
$('#j-prev').addEventListener('click', () => JR && goStep(Math.max(0, JR.step - 1)));
$('#j-next').addEventListener('click', () => JR && goStep(Math.min(JR.j.stops.length - 1, JR.step + 1)));

// ---------- biblical intelligence engine (js/engine.js + data/engine/): universal search, people, events, periods, passages ----------
let ENG = null, FOCUS = null, ENT = null;   // FOCUS: Set of place ids lit on the globe; ENT: entity shown in the panel
const engineLoad = (p) => fetch('data/engine/' + p).then((r) => { if (!r.ok) throw new Error(p + ' ' + r.status); return r.json(); });
let engineReady = null;
function loadEngine() {
  return engineReady || (engineReady = engineLoad('engine.json').then((d) => {
    ENG = createEngine(d, { load: engineLoad, layers: GEO ? GEO.layers : [] });
    if (TL.year != null) renderTimelineLabel();
    if (search.value.trim() && document.activeElement === search) renderResults();
    return ENG;
  }));
}
const slug = (id) => id.slice(id.indexOf(':') + 1);
const TYPE_LABEL = { place: 'Place', person: 'Person', event: 'Event', journey: 'Journey', period: 'Period', polity: 'Territory', passage: 'Passage', book: 'Book', year: 'Year' };
function applyShown() {
  const all = activeEra === 'all';
  for (const m of markers) { m.shown = FOCUS ? FOCUS.has(m.loc.id) : all || m.loc.eras.includes(activeEra); m.group.visible = m.shown; }
}
function setFocus(ids) {
  FOCUS = ids && ids.length ? new Set(ids.filter((i) => byId.has(i))) : null;
  if (FOCUS && !FOCUS.size) FOCUS = null;
  document.body.classList.toggle('focus', !!FOCUS);
  applyShown(); updateApostleRoutes();
}
function frameFocus() {
  if (!FOCUS) return;
  const pts = [...FOCUS].map((i) => byId.get(i).loc), c = new THREE.Vector3();
  pts.forEach((l) => c.add(toVec(l.lat, l.lng, 1).normalize())); if (c.length() < 1e-6) return; c.normalize();
  let spread = 0; pts.forEach((l) => { spread = Math.max(spread, c.angleTo(toVec(l.lat, l.lng, 1).normalize())); });
  flyTo({ dir: c }, THREE.MathUtils.clamp(R + 40 + spread * 520, 140, 330) + (isMobile() ? 60 : 0));
}
// labels show the name a place had at the timeline year (e.g. Jebus before David), from scripture-sourced name changes
function renameForYear() {
  for (const m of markers) {
    const n = ENG && TL.year != null ? ENG.nameAt(m.loc.id, TL.year) : null, old = n && n !== ENG.get(m.loc.id)?.name;
    const want = old ? n : m.loc.name;
    if (m.el.textContent !== want) { m.el.textContent = want; m.w = 0; }
    m.el.classList.toggle('oldname', !!old);
    if (old) { const rec = (ENG.get(m.loc.id).names || []).find((x) => x.name === n); m.el.title = `${n}: ${rec && rec.note ? rec.note : 'earlier name'} (later ${m.loc.name})`; }
    else if (!m.unc) m.el.removeAttribute('title');
  }
}

// search results from the engine (falls back to place-only search until it has loaded)
function engineMatches(q) {
  return ENG.search(q, { limit: 14 }).filter((r) => r.type !== 'site').map((r) => ({ ...r, ent: true }));
}
function resultHtml(r, i) {
  if (!r.ent) return `<li role="option" data-i="${i}" aria-selected="${i === 0}"><span class="dot"></span>${esc(r.loc.name)}<small>${r.loc.eras.map(eraLabel).join(' · ')}</small></li>`;
  const via = r.hint && r.match !== 'name' ? `<em>${esc(r.match === 'fuzzy' ? 'like ' : r.match + ': ')}${esc(r.hint)}</em>` : '';
  return `<li role="option" data-i="${i}" aria-selected="${i === 0}" class="t-${r.type}"><span class="tbadge">${TYPE_LABEL[r.type] || r.type}</span>${esc(r.name)}${via}<small>${esc(clip(r.sub || (r.ref ? r.ref.bookName : ''), 90))}</small></li>`;
}
function openResult(r) {
  if (!r) return;
  results.hidden = true; search.setAttribute('aria-expanded', 'false'); search.blur();
  if (!r.ent) { if (!r.shown) setEra('all'); select(r.loc.id); return; }
  if (r.type === 'place') { setFocus(null); if (!byId.get(slug(r.id))?.shown) setEra('all'); select(slug(r.id)); return; }
  if (r.type === 'journey') { startJourney(slug(r.id)); return; }
  if (r.type === 'passage' || r.type === 'book') { openEntity('passage', r.ref.id); return; }
  openEntity(r.type, slug(r.id));
}

// entity panel (person / event / period / polity / passage / year)
const entLink = (e, label) => e ? `<button class="e-link t-${e.type}" data-ent="${e.type}:${esc(slug(e.id))}">${esc(label || ENG.displayName(e))}</button>` : '';
const vidLink = (vid) => refLink(ENG.vidLabel(vid), 'x-ref');
const sect = (title, body, sub = '') => body ? `<h4 class="x-h">${title}${sub ? ` <small>${sub}</small>` : ''}</h4>${body}` : '';
const certBadge = (c) => c ? `<span class="badge ${c === 'secure' || c === 'scriptural' ? 'high' : c === 'uncertain' || c === 'disputed' ? '' : 'medium'}">${esc(c)}</span>` : '';
function placeChips(list) {
  return list.length ? `<div class="e-chips">${list.map((x) => { const p = x.place || x; return byId.has(slug(p.id)) ? `<button class="e-place" data-p="${slug(p.id)}">${esc(p.name)}${x.n ? `<small>${x.n}</small>` : ''}${x.viaEvent || x.how === 'event' ? '<small>event</small>' : ''}</button>` : ''; }).join('')}</div>` : '';
}
async function openEntity(type, id, { push = true, keepLayer = false } = {}) {
  await loadEngine().catch(() => null);
  if (!ENG) { toast('The search engine data could not be loaded.'); return; }
  let html = '', title = '', places = [], layer = null, hl = null;
  if (type === 'person') {
    const c = ENG.getPersonContext(id); if (!c) return;
    const p = c.person; title = c.name;
    places = c.places.map((x) => slug(x.place.id)); layer = c.layer;
    html += `<div class="p-eras">${c.periods.map((x) => `<span class="pill">${esc(x.name)}</span>`).join('')}<span class="pill">${c.verseCount} verse${c.verseCount === 1 ? '' : 's'}</span></div>`;
    if (p.description) html += `<p class="x-lead">${esc(p.description)}</p>`;
    if (p.orig && p.orig.length) html += `<p class="e-orig">${p.orig.map((o) => `<span lang="${/^g/.test(o.lang) ? 'grc' : 'he'}" class="orig">${esc(o.text)}</span> <i>${esc(o.translit || '')}</i> <small>${esc(o.strong || '')}</small>`).join(' · ')}</p>`;
    html += sect('Places', placeChips(c.places), 'named in the same verse, or in this person’s events');
    html += sect('Rulers of the time', c.rulers.length ? `<ul class="e-list">${c.rulers.slice(0, 8).map((r) => `<li>${entLink(r.person)}<small>${esc([r.ruled.map((x) => 'king of ' + x.target.name).join(', ') || r.person.description, r.refs.length ? r.refs.length + ' shared verse' + (r.refs.length === 1 ? '' : 's') : '', r.events.length ? 'same event' : ''].filter(Boolean).join(' · '))}</small></li>`).join('')}</ul>` : '');
    if (c.ruled.length) html += sect('Reigned over', `<ul class="e-list">${c.ruled.map((r) => `<li>${esc(r.target.name)} <small>${r.refs.slice(0, 3).map((v) => vidLink(v)).join(' ')}</small></li>`).join('')}</ul>`);
    html += sect('Events', c.events.length ? `<ul class="e-list">${c.events.map((e) => `<li>${entLink(e)}<small>${esc(e.dateLabel || '')}</small></li>`).join('')}</ul>` : '');
    html += sect('Journeys', c.journeys.length ? `<ul class="e-list">${c.journeys.map((j) => `<li><button class="e-link" data-j="${slug(j.id)}">${esc(j.name)}</button><small>${esc(j.date)}</small></li>`).join('')}</ul>` : '');
    html += sect('Territories', c.territories.length ? `<ul class="x-terr">${c.territories.map((t) => `<li><button data-l="${t.layer}" data-f="${esc(t.polity.name)}"><b>${esc(t.polity.name)}</b><span>${esc(t.places.map((x) => ENG.get(x)?.name).join(', '))}</span><small>${esc((GEO.layers.find((l) => l.id === t.layer) || {}).name || t.layer)}</small></button></li>`).join('')}</ul>` : '', 'approximate period maps');
    const fam = [['Parents', c.family.parents], ['Spouses', c.family.spouses], ['Children', c.family.children]].filter(([, a]) => a.length);
    html += sect('Family', fam.length ? `<ul class="e-list">${fam.map(([k, a]) => `<li><b>${k}</b> ${a.slice(0, 12).map((x) => entLink(x)).join(' ')}</li>`).join('')}</ul>` : '', 'STEPBible TIPNR');
    html += sect('Passages', `<ul class="e-pass">${c.passages.map((b) => `<li><b>${esc(b.bookName)}</b> ${b.refs.slice(0, 10).map((v) => `<button class="e-link" data-ent="passage:${v}">${v.split('.').slice(1).join(':')}</button>`).join(' ')}${b.refs.length > 10 ? ` <small>+${b.refs.length - 10}</small>` : ''}</li>`).join('')}</ul>`);
    if (c.associates.length) html += sect('Named alongside', `<div class="e-chips">${c.associates.map((a) => entLink(a.person)).join('')}</div>`);
    html += '<p class="x-fine">People and their verses come from STEPBible TIPNR (CC BY 4.0), which tells apart people who share a name. Places, rulers and events are linked only where a verse names them together; nothing here is generated.</p>';
  } else if (type === 'event') {
    const c = ENG.getEventContext(id); if (!c) return;
    const e = c.event; title = e.name; places = c.places.map((p) => p.id); layer = c.period && c.period.layer;
    html += `<div class="p-eras"><span class="pill">${esc(e.dateLabel || 'undated')}</span>${c.period ? `<span class="pill">${esc(c.period.name)}</span>` : ''}${certBadge(e.certainty)}</div>`;
    if (e.note) html += `<p class="x-lead">${esc(e.note)}</p>`;
    html += sect('Scripture', `<ul class="e-list">${(e.refLabels || []).map((r) => `<li>${refLink(r, 'x-ref')}</li>`).join('')}</ul>`);
    html += sect('Places', placeChips(c.places.map((p) => p.place).filter(Boolean)));
    html += sect('People', c.people.length ? `<div class="e-chips">${c.people.filter(Boolean).map((p) => entLink(p)).join('')}</div>` : '');
    if (e.source) html += `<p class="x-fine">Source: ${esc(e.source)}</p>`;
    html += '<p class="x-fine">Event dates are conventional and often disputed; the date label says so where it matters.</p>';
  } else if (type === 'period') {
    const p = ENG.get('period:' + id); if (!p) return;
    title = p.name; layer = p.layer;
    html += `<div class="p-eras"><span class="pill">${p.start == null ? 'undated' : esc(fmtYear(p.start) + ' – ' + fmtYear(p.end))}</span>${certBadge(p.certainty)}</div><p class="x-lead">${esc(p.note || '')}</p>`;
    if (!p.books.length) html += '<p class="x-note">No book of the Protestant canon narrates this period; what is shown comes from cited historical sources (Wikidata) and the period maps.</p>';
    const evs = ENG.list('event').filter((e) => e.period === p.id);
    places = [...new Set(evs.flatMap((e) => e.places.map((x) => x.id)))];
    html += sect('Events', evs.length ? `<ul class="e-list">${evs.map((e) => `<li>${entLink(e)}<small>${esc(e.dateLabel || '')}</small></li>`).join('')}</ul>` : '');
    if (p.start != null) html += `<button class="e-go" data-year="${Math.round((p.start + p.end) / 2)}">Go to ${esc(fmtYear(Math.round((p.start + p.end) / 2)))} on the timeline →</button>`;
  } else if (type === 'polity') {
    const p = ENG.get('polity:' + id); if (!p) return;
    title = p.name; const snap = p.snapshots[p.snapshots.length - 1]; layer = snap && snap.layer; hl = (p.labels && p.labels[0]) || p.name;
    html += `<p class="x-lead">On the period maps as: ${p.snapshots.map((s) => `<button class="e-link" data-l="${s.layer}" data-f="${esc((p.labels && p.labels[0]) || p.name)}">${esc((GEO.layers.find((l) => l.id === s.layer) || {}).name || s.layer)}</button>`).join(', ')}</p>`;
    const inside = ENG.relations(p.id, { predicate: 'within', dir: 'in' });
    places = [...new Set(inside.map((r) => slug(r.s)))];
    html += sect('Places inside', placeChips(places.map((x) => ENG.get(x)).filter(Boolean)), 'by point-in-polygon on the approximate map');
    const lay = GEO.layers.find((l) => l.id === layer); if (lay && lay.uncertainty) html += `<p class="x-fine">${esc(lay.uncertainty)}</p>`;
  } else if (type === 'passage') {
    const c = await ENG.getPassageContext(id); if (!c) { toast('No such passage'); return; }
    title = c.label; places = c.places.map((p) => slug(p.place.id)); layer = c.layer;
    html += `<div class="p-eras">${c.periods.map((p) => `<span class="pill">${esc(p.name)}</span>`).join('')}</div>`;
    html += `<div class="e-verses">${c.verses.map((v) => `<blockquote class="x-q">${refLink(v.label, 'v-ref')}<span>${esc(v.text || 'no KJV text for this verse')}</span></blockquote>`).join('')}</div>`;
    for (const o of c.original) html += sect(o.lang === 'hebrew' ? 'Hebrew' : 'Greek', `<p class="e-origline" lang="${o.lang === 'hebrew' ? 'he' : 'grc'}" dir="${o.lang === 'hebrew' ? 'rtl' : 'ltr'}">${o.words.map((w) => esc(w.text)).join(' ')}</p><p class="e-translit"><i>${esc(o.translit)}</i></p><ul class="e-words">${o.words.map((w) => `<li><span class="orig" lang="${o.lang === 'hebrew' ? 'he' : 'grc'}">${esc(w.text)}</span><i>${esc(w.translit)}</i><span>${esc(w.gloss)}</span><small>${esc(w.strong)}</small></li>`).join('')}</ul>`, ENG.vidLabel(o.verse) + ' · STEPBible ' + (o.lang === 'hebrew' ? 'TAHOT' : 'TAGNT'));
    html += sect('Places', placeChips(c.places), 'named in the verse, or in its event');
    html += sect('People', c.people.length ? `<div class="e-chips">${c.people.map((p) => entLink(p.person)).join('')}</div>` : '');
    html += sect('Events', c.events.length ? `<ul class="e-list">${c.events.map((e) => `<li>${entLink(e)}<small>${esc(e.dateLabel || '')}</small></li>`).join('')}</ul>` : '');
    html += sect('Journeys', c.journeys.length ? `<ul class="e-list">${c.journeys.map((j) => `<li><button class="e-link" data-j="${slug(j.journey.id)}" data-step="${j.steps[0]}">${esc(j.journey.name)}</button><small>stop ${j.steps.map((s) => s + 1).join(', ')}</small></li>`).join('')}</ul>` : '');
    html += sect('Historical context', c.periods.map((p) => `<p class="x-lead">${entLink(p)} <small>${p.start == null ? '' : esc(fmtYear(p.start) + ' – ' + fmtYear(p.end))} · ${esc(p.certainty)}</small><br>${esc(p.note || '')}</p>`).join(''));
    if (c.polities.length) html += sect('Territories', `<ul class="x-terr">${c.polities.map((t) => `<li><button data-l="${t.layer}" data-f="${esc(t.polity.name)}"><b>${esc(ENG.get(t.place)?.name)}</b><span>${esc(t.polity.name)}</span></button></li>`).join('')}</ul>`, 'approximate period map');
    html += `<div class="e-actions"><button class="e-go" data-export="markdown">Export lesson (Markdown)</button><button class="e-go" data-export="json">Export lesson (JSON)</button><button class="e-go" data-read="${esc(c.verses[0].label)}">Read the chapter in Hive Scribe</button></div>`;
    html += `<p class="x-fine">Sources: ${c.sources.map((s) => `${esc(s.name)} (${esc(s.license)})`).join(' · ')}. Words, transliterations and glosses are STEPBible’s; the lesson export only rearranges this data.</p>`;
  } else if (type === 'year') {
    const y = +id, a = ENG.atYear(y); title = fmtYear(y); layer = a.layer;
    html += `<div class="p-eras">${a.periods.map((p) => `<span class="pill">${esc(p.name)}</span>`).join('')}</div>`;
    if (a.canonGap) html += '<p class="x-note">No book of the Protestant canon narrates this time; context comes from cited historical sources and the period maps.</p>';
    html += sect('Periods', a.periods.map((p) => `<p class="x-lead">${entLink(p)} <small>${esc(p.certainty)}</small><br>${esc(p.note || '')}</p>`).join(''));
    html += sect('Events around this date', a.events.length ? `<ul class="e-list">${a.events.map((e) => `<li>${entLink(e)}<small>${esc(e.dateLabel || '')}${e.certainty && e.certainty !== 'secure' ? ' · ' + esc(e.certainty) : ''}</small></li>`).join('')}</ul>` : '', 'within about 40 years');
    html += sect('Journeys', a.journeys.length ? `<ul class="e-list">${a.journeys.map((j) => `<li><button class="e-link" data-j="${slug(j.id)}">${esc(j.name)}</button><small>${esc(j.date)}</small></li>`).join('')}</ul>` : '');
    html += sect('People of these periods', a.people.length ? `<div class="e-chips">${a.people.map((p) => entLink(p)).join('')}</div>${a.peopleCount > a.people.length ? `<p class="x-fine">and ${a.peopleCount - a.people.length} more</p>` : ''}` : '', 'TIPNR period tags');
    html += sect('Names at this date', a.names.length ? `<ul class="e-list">${a.names.map((n) => `<li><button class="e-place" data-p="${n.place}">${esc(n.name)}</button><small>later ${esc(ENG.get(n.place).name)}${n.note ? ' · ' + esc(n.note) : ''}</small></li>`).join('')}</ul>` : '');
    places = [...new Set([...a.events.flatMap((e) => e.places.map((x) => x.id)), ...a.names.map((n) => n.place)])];
    const lay = GEO.layers.find((l) => l.id === layer); if (lay && lay.uncertainty) html += sect('About this map', `<p class="x-fine">${esc(lay.uncertainty)}</p>`);
    html += '<p class="x-fine">All dates before about 900 BC are approximate and follow one conventional chronology; other chronologies differ by decades or centuries.</p>';
  } else return;
  // panel in entity mode
  endJourney(true);
  selected = null; selRing.visible = false; if (selRing.parent) selRing.parent.remove(selRing);
  ENT = { type, id: String(id) };
  $('#p-name').textContent = title;
  $('#e-body').innerHTML = `<p class="e-type">${TYPE_LABEL[type]}</p>` + html;
  wireEntity($('#e-body'));
  $('#view-entity').hidden = false;
  for (const t of TABS) $('#view-' + t).hidden = true;
  panel.classList.remove('wide', 'tall'); document.body.classList.remove('panel-wide');
  panel.classList.add('open', 'entity'); panel.setAttribute('aria-hidden', 'false'); document.body.classList.add('panel-open');
  panelOpen = true; $('#help').classList.add('fade'); panel.scrollTop = 0;
  if (type !== 'year') setFocus(places);
  if (!keepLayer && layer) setLayer(layer, { highlight: hl });
  if (type !== 'year') frameFocus();
  if (push && !routing) history.pushState(null, '', stateHash());
  scheduleHash(0);
}
function closeEntity() {
  if (!ENT) return; ENT = null; $('#view-entity').hidden = true; panel.classList.remove('entity'); setFocus(null);
}
function wireEntity(box) {
  box.querySelectorAll('[data-ent]').forEach((b) => b.onclick = () => { const [t, ...r] = b.dataset.ent.split(':'); openEntity(t, r.join(':')); });
  box.querySelectorAll('[data-p]').forEach((b) => b.onclick = () => { const id = b.dataset.p; closeEntity(); if (!byId.get(id).shown) setEra('all'); select(id); });
  box.querySelectorAll('[data-l]').forEach((b) => b.onclick = () => setLayer(b.dataset.l, { highlight: b.dataset.f }));
  box.querySelectorAll('[data-j]').forEach((b) => b.onclick = () => { closeEntity(); startJourney(b.dataset.j); if (b.dataset.step) setTimeout(() => goStep(+b.dataset.step), 700); });
  box.querySelectorAll('[data-year]').forEach((b) => b.onclick = () => { const y = +b.dataset.year; closeEntity(); closePanel(); $('#tl-range').value = y; setYear(y); });
  box.querySelectorAll('[data-read]').forEach((b) => b.onclick = () => openReader(b.dataset.read));
  box.querySelectorAll('[data-export]').forEach((b) => b.onclick = async () => {
    const fmt = b.dataset.export, txt = await ENG.exportLesson(ENT.id, fmt); if (!txt) return;
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], { type: fmt === 'json' ? 'application/json' : 'text/markdown' }));
    a.download = `scripture-atlas-lesson-${ENT.id.replace(/\./g, '-')}.${fmt === 'json' ? 'json' : 'md'}`; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000); toast('Lesson outline downloaded');
  });
}
$('#tl-info').addEventListener('click', () => TL.year != null && openEntity('year', TL.year, { keepLayer: true }));

// ---------- Archaeology & Geography tabs (data/archaeology.json, data/geography.json; built by tools/build_geography.py) ----------
let GEOG = null, ARCH = null, terrainReady = null;
function loadTerrain() {
  return terrainReady || (terrainReady = Promise.all([fetch('data/geography.json').then((r) => r.json()), fetch('data/archaeology.json').then((r) => r.json())])
    .then(([g, a]) => { GEOG = g; ARCH = a; }).catch(() => { terrainReady = null; }));
}
const PLEIADES_PERIOD = (s) => s.replace(/-/g, ' ').replace(/\bce\b/, 'century AD').replace(/\bbce\b/, 'century BC');
const extLink = (u, t, sub) => `<li><a href="${u}" target="_blank" rel="noopener">${esc(t)} <span aria-hidden="true">↗</span></a>${sub ? `<small>${esc(sub)}</small>` : ''}</li>`;
function archaeologyHtml(loc) {
  if (!ARCH) loadTerrain().then(() => selected && selected.id === loc.id && renderExtra('archaeology', loc));
  const a = ARCH && ARCH.places[loc.id];
  if (!a) return '<p class="m-status">Loading…</p>';
  let x = '';
  const cands = a.candidates || [];
  x += '<h4 class="x-h">Proposed identifications <small>OpenBible.info</small></h4>';
  if (cands.length && typeof cands[0].pinKm === 'number' && !cands.some((c) => c.onMap)) {
    const top = cands[0];
    x += `<p class="x-fine a-hand">The map pin was placed by hand (see the location note in Overview); OpenBible.info's top candidate, ${esc(top.label)}, is ${Math.round(top.pinKm).toLocaleString('en-US')} km from it.</p>`;
  }
  x += cands.length ? `<ul class="e-list a-cands">${cands.slice(0, 8).map((c, i) => `<li><b>${/^[a-z]/.test(c.label) ? `“${esc(c.label)}”` : esc(c.label)}</b> <span class="badge ${c.level === 'high' ? 'high' : c.level === 'medium' ? 'medium' : ''}">${esc(c.level)}</span>${c.onMap ? ' <small class="a-onmap">shown on the map</small>' : ''}<br>${c.note ? `<small class="a-note">${esc(c.note)}</small><br>` : ''}<small>${esc([c.types && c.types.join(', '), c.score != null ? 'score ' + Math.round(c.score / 10) + '%' : '', c.precision, c.coordSource ? 'coordinates: ' + c.coordSource.type : ''].filter(Boolean).join(' · '))}${typeof c.lat === 'number' ? ` · ${fmtCoord(c.lat, 'N', 'S')}, ${fmtCoord(c.lng, 'E', 'W')}` : ' · no coordinates'}</small></li>`).join('')}</ul>`
    : '<p class="x-lead">No reliable data: OpenBible.info lists no identified site for this name.</p>';
  if (a.pleiades) {
    const p = a.pleiades;
    x += `<h4 class="x-h">Pleiades gazetteer <small>${esc(p.rights)}</small></h4><p class="x-lead"><b>${esc(p.title)}</b>${p.description ? ': ' + esc(p.description) : ''}</p>`;
    if (p.placeTypes.length) x += `<p class="x-fine">Place types: ${esc(p.placeTypes.join(', '))}</p>`;
    x += p.periods.length ? `<p class="x-fine">Periods with attested names or locations: ${esc(p.periods.map(PLEIADES_PERIOD).join(', '))}</p>` : '<p class="x-fine">Pleiades records no attested periods for this place.</p>';
    if (p.names.length) x += `<p class="x-fine">Attested names: ${esc(p.names.join(', '))}</p>`;
  } else x += '<h4 class="x-h">Pleiades gazetteer</h4><p class="x-fine">No Pleiades record is linked to this place in the OpenBible.info data.</p>';
  if (a.wikidata) x += `<h4 class="x-h">Wikidata <small>CC0</small></h4><p class="x-fine">${a.wikidata.instanceOf.length ? 'Classified as: ' + esc(a.wikidata.instanceOf.join(', ')) : 'No classification recorded.'}${a.wikidata.heritage.length ? '<br>Heritage designation: ' + esc(a.wikidata.heritage.join(', ')) : ''}</p>`;
  x += '<h4 class="x-h">Records elsewhere</h4><ul class="x-links">';
  const L = a.links;
  if (L.openbible) x += extLink(`https://www.openbible.info/geo/ancient/${L.openbible}`, 'OpenBible.info', 'identifications and their sources');
  if (L.pleiades) x += extLink(`https://pleiades.stoa.org/places/${L.pleiades}`, 'Pleiades', 'ancient places gazetteer');
  if (L.wikidata) x += extLink(`https://www.wikidata.org/wiki/${L.wikidata}`, 'Wikidata ' + L.wikidata, '');
  if (L.dare) x += extLink(`https://imperium.ahlfeldt.se/places/${L.dare}`, 'Digital Atlas of the Roman Empire', '');
  x += '</ul><p class="x-fine">Excavation findings are not summarised here: no open, licensed source was found that could be quoted reliably for every site. Follow the records above for the evidence.</p>';
  return x;
}
function geographyHtml(loc) {
  const g = GEOG && GEOG.places[loc.id];
  if (!g) return '<p class="x-lead">No reliable data for this place.</p>';
  let x = `<h4 class="x-h">Position</h4><p class="x-coord">${fmtCoord(loc.lat, 'N', 'S')} · ${fmtCoord(loc.lng, 'E', 'W')} <small>marker position</small></p>`;
  x += '<h4 class="x-h">Elevation</h4>';
  if (g.elevation) {
    if (loc.conf && loc.conf.level === 'low') x += '<p class="x-note">The location itself is uncertain, so this figure describes the marker position, not a known site.</p>';
    x += `<p class="x-lead"><b>${g.elevation.m.toLocaleString('en-US')} m</b> ${g.elevation.m < 0 ? 'below' : 'above'} sea level <small>${esc(g.elevation.note)}; AWS Terrain Tiles (SRTM, ETOPO1 and others)</small></p>`;
  } else x += `<p class="x-lead">${esc(g.elevationNote || 'No reliable data.')}</p>`;
  if (g.wikidataElevation) {
    const d = g.elevation ? Math.abs(g.elevation.m - g.wikidataElevation.m) : 0;
    x += `<p class="x-fine">Wikidata gives ${g.wikidataElevation.m.toLocaleString('en-US')} m (${esc(g.wikidataElevation.qid)})${g.wikidataElevation.note ? `: ${esc(g.wikidataElevation.note)}` : ''}.${d > 150 ? ' The two sources disagree; they probably refer to different points (for example a summit or a town centre), so neither should be read as the elevation of the biblical site.' : ''}</p>`;
  }
  x += '<h4 class="x-h">Rivers nearby <small>Natural Earth lines</small></h4>' + (g.rivers.length ? `<ul class="e-list">${g.rivers.map((r) => `<li>${esc(r.name)} <small>${r.km < 1 ? 'under 1' : r.km} km from the marker</small></li>`).join('')}</ul>` : '<p class="x-fine">No major mapped river within 40 km.</p>');
  if (loc.id !== 'jerusalem') x += `<h4 class="x-h">Distance</h4><p class="x-lead">${g.toJerusalemKm.toLocaleString('en-US')} km from Jerusalem <small>straight line</small></p>`;
  const ctx = ENG && ENG.getPlaceContext(loc.id);
  if (ctx && ctx.within.length) x += '<h4 class="x-h">Under whose rule, by period <small>approximate maps</small></h4><ul class="x-terr">' + ctx.within.map((w) => `<li><button data-l="${w.layer}" data-f="${esc((w.polity.labels && w.polity.labels[0]) || w.polity.name)}"><b>${esc(fmtYear(w.from))}–${esc(fmtYear(w.to))}</b><span>${esc(w.polity.name)}</span></button></li>`).join('') + '</ul>';
  return x + '<p class="x-fine">Elevations are point samples from a ~150 m grid and can differ from published spot heights by tens of metres.</p>';
}
// a terrain profile for one journey leg (round 6): straight great-circle line between the two stops, AWS Terrain Tiles at ~600 m
function profileSvg(leg) {
  if (!leg) return '';
  if (leg.mode === 'sea') return `<p class="j-prof"><span class="k-sea"></span>By sea, about ${leg.km} km in a straight line</p>`;
  if (leg.mode === 'none') return '<p class="j-prof"><span class="k-gap"></span>Not one journey: no route drawn from the previous stop</p>';
  if (!leg.profile) return `<p class="j-prof">${leg.km} km · elevation profile: no reliable data</p>`;
  const w = 220, h = 44, n = leg.profile.length - 1, lo = Math.min(0, leg.min), hi = Math.max(leg.max, lo + 50);
  const pts = leg.profile.map((e, i) => `${(i / n * w).toFixed(1)},${(h - (e - lo) / (hi - lo) * (h - 4) - 2).toFixed(1)}`).join(' ');
  const sea = lo < 0 ? `<line x1="0" x2="${w}" y1="${(h - (0 - lo) / (hi - lo) * (h - 4) - 2).toFixed(1)}" y2="${(h - (0 - lo) / (hi - lo) * (h - 4) - 2).toFixed(1)}" class="p0"/>` : '';
  return `<figure class="j-prof${leg.mode === 'uncertain' ? ' unc' : ''}"><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Elevation along a straight line from the previous stop: ${leg.min} to ${leg.max} metres over ${leg.km} km"><polygon points="0,${h} ${pts} ${w},${h}"/><polyline points="${pts}"/>${sea}</svg>` +
    `<figcaption>${leg.km} km straight line · ${leg.min}–${leg.max} m · ↑${leg.ascent} m ↓${leg.descent} m${leg.mode === 'uncertain' ? ' · route uncertain' : ''}</figcaption></figure>`;
}


// ---------- map styles (geographic / historical / archaeological / Codex); immersive is a documented hook only ----------
const MODES = [['geographic', 'Geographic', 'satellite imagery, relief and rivers'], ['historical', 'Historical', 'parchment map, period borders first'],
  ['archaeological', 'Archaeological', 'stone relief; proposed sites of the selected place'], ['codex', 'Codex', 'navy and gold']];
let MODE = 'geographic';
function setMode(m, hash = true) {
  if (!MODES.some((x) => x[0] === m)) m = 'geographic';
  MODE = m; globeMat.uniforms.mode.value = MODES.findIndex((x) => x[0] === m);
  for (const [k] of MODES) document.body.classList.toggle('mode-' + k, k === m);
  try { localStorage.setItem('sa-mode', m); } catch { /* private mode */ }
  if (m === 'historical' && !activeLayer) setLayer(TL.year != null ? yearLayer(TL.year) : ERA_LAYER[activeEra] || 'divided');
  showSites(); renderLayersPop(); if (hash) scheduleHash();
}
// archaeological mode: small markers for every OpenBible identification candidate of the selected place
const siteObjs = [];
function showSites() {
  for (const o of siteObjs) { scene.remove(o); o.element.remove(); } siteObjs.length = 0;
  if (MODE !== 'archaeological' || !selected) return;
  if (!ARCH) { loadTerrain().then(showSites); return; }
  const a = ARCH.places[selected.id]; if (!a) return;
  a.candidates.filter((c) => typeof c.lat === 'number').slice(0, 8).forEach((c, i) => {
    const el = document.createElement('div'); el.className = 'site-pin ' + (c.level || 'low') + (i === 0 ? ' primary' : '');
    el.innerHTML = `<i></i><span>${esc(c.label)} · ${esc(c.level)}</span>`; el.title = `Proposed identification (OpenBible.info): ${c.label}, ${c.level} confidence`;
    const o = new CSS2DObject(el); floatAt(o, c.lat, c.lng, 0.4); scene.add(o); siteObjs.push(o);
  });
}
const hooks = {   // documented extension points (docs/HOOKS.md); nothing is registered by default
  reconstructions: [], comparison: null, academyExport: null,
  registerReconstruction(r) { if (!r || !r.place || !r.url || !r.license) throw new Error('reconstruction needs place, url and a verified license'); hooks.reconstructions.push(r); },
};
window.__atlasHooks = hooks;


// overview extras from the engine: original-language names (TIPNR) and the names a place had over time (verses)
function renderPlaceNames(loc) {
  let box = $('#p-names'); if (!box) { box = document.createElement('div'); box.id = 'p-names'; box.className = 'p-names'; $('#p-desc').after(box); }
  if (!ENG) { box.innerHTML = ''; loadEngine().then(() => selected && selected.id === loc.id && renderPlaceNames(loc)).catch(() => {}); return; }
  const e = ENG.get(loc.id); if (!e) { box.innerHTML = ''; return; }
  let h = '';
  if (e.orig && e.orig.length) h += `<p class="p-orig">${e.orig.slice(0, 3).map((o) => `<span class="orig" lang="${/^g/.test(o.lang) ? 'grc' : 'he'}">${esc(o.text)}</span> <i>${esc(o.translit || '')}</i> <small>${esc(o.strong || '')}</small>`).join(' · ')} <small class="src">STEPBible TIPNR</small></p>`;
  if (e.names && e.names.length) h += `<p class="p-oldnames">Earlier name${e.names.length > 1 ? 's' : ''}: ${e.names.map((n) => `<b>${esc(n.name)}</b> ${refLink(ENG.vidLabel(n.ref), 'v-ref')}`).join(' · ')}</p>`;
  const ctx = ENG.getPlaceContext(loc.id);
  if (ctx && ctx.events.length) h += `<p class="p-evs">Events here: ${ctx.events.slice(0, 5).map((ev) => entLink(ev)).join(' ')}</p>`;
  box.innerHTML = h; wireEntity(box);
}

// ---------- camera flight ----------
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
function flyTo(loc, dist = null) {
  if (renderer.xr.isPresenting) return;   // VR: the app never moves the viewer's head
  const from = camera.position.clone(), d0 = from.length();
  const dirTo = loc.dir ? loc.dir.clone().normalize() : toVec(loc.lat, loc.lng, 1).normalize(), dirFrom = from.clone().normalize();
  const fd = isMobile() ? FLY_D + 25 : FLY_D, d1 = dist != null ? dist : d0 < fd ? Math.max(d0, MIN_D) : fd;   // v0.4.2: a close view stays close
  const ang = dirFrom.angleTo(dirTo);
  flight = { dirFrom, dirTo, d0, d1, ang, t0: performance.now(), dur: loc.dur || 900 + ang * 700 };
  controls.enabled = false; controls.autoRotate = false;
}
const qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), qt = new THREE.Quaternion(), base = new THREE.Vector3(0, 0, 1);
function stepFlight(now) {
  const f = flight, t = Math.min(1, (now - f.t0) / f.dur), e = ease(t);
  qa.setFromUnitVectors(base, f.dirFrom); qb.setFromUnitVectors(base, f.dirTo); qt.slerpQuaternions(qa, qb, e);
  const dir = base.clone().applyQuaternion(qt), lift = Math.sin(Math.PI * e) * Math.min(f.ang, 1.6) * 70;
  camera.position.copy(dir.multiplyScalar(THREE.MathUtils.lerp(f.d0, f.d1, e) + lift)); camera.lookAt(0, 0, 0);
  if (t >= 1) { flight = null; controls.enabled = true; stopSpin(); controls.update(); poke(); scheduleHash(); }
}

// ---------- on-screen zoom + reset ----------
// put the camera straight above a point at a given height, with no leftover spin (links, tests, hooks)
function viewAt(lat, lng, alt = MIN_ALT) {
  flight = null; zoomTo = null; poke(); controls.autoRotate = false;
  camera.position.copy(toVec(lat, lng, 1).normalize().multiplyScalar(R + THREE.MathUtils.clamp(alt, MIN_ALT, MAX_D - R))); camera.lookAt(0, 0, 0);
  stopSpin(); controls.update();
}
// drop any leftover rotation momentum (it would slide a close-up view by kilometres)
function stopSpin() { if (controls._sphericalDelta) controls._sphericalDelta.set(0, 0, 0); }
// zoom works on the height above the ground, so each step means the same near the surface as far out (v0.4.2)
function zoomBy(f) { poke(); zoomTo = null; const a = camera.position.length() - R, d = R + THREE.MathUtils.clamp(a * (f < 1 ? f * 0.75 : f * 1.3), MIN_ALT, MAX_D - R); flyTo({ dir: camera.position.clone(), dur: 420 }, d); }
let zoomTo = null;   // target altitude for wheel / pinch zoom, eased in the frame loop
function zoomAlt(k) { if (flight) return; poke(); const a = zoomTo != null ? zoomTo : camera.position.length() - R; zoomTo = THREE.MathUtils.clamp(a * k, MIN_ALT, MAX_D - R); closeSpread(); }
renderer.domElement.addEventListener('wheel', (e) => { e.preventDefault(); const dy = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaMode === 2 ? e.deltaY * 400 : e.deltaY; zoomAlt(Math.exp(THREE.MathUtils.clamp(dy, -240, 240) * 0.0022)); }, { passive: false });
{ // two-finger pinch: the ratio of finger spacing scales the altitude
  const pts = new Map(); let pd = 0;
  renderer.domElement.addEventListener('pointerdown', (e) => { if (e.pointerType === 'touch') pts.set(e.pointerId, [e.clientX, e.clientY]); if (pts.size === 2) { const [a, b] = [...pts.values()]; pd = Math.hypot(a[0] - b[0], a[1] - b[1]); } });
  renderer.domElement.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pd > 0 && d > 0) zoomAlt(pd / d); pd = d; }
  });
  const up = (e) => { pts.delete(e.pointerId); pd = 0; };
  renderer.domElement.addEventListener('pointerup', up); renderer.domElement.addEventListener('pointercancel', up);
}
function resetView() { poke(); closePlaces(); flyTo({ dir: toVec(31, 38, 1) }, startDistance()); }
$('#zoom-in').addEventListener('click', () => zoomBy(0.72));
$('#zoom-out').addEventListener('click', () => zoomBy(1.38));
$('#zoom-reset').addEventListener('click', resetView);

// ---------- easier navigation: region jumps and a browsable place list ----------
const NAV_REGIONS = [
  { id: 'judea', name: 'Israel & Judea', jump: 'Israel & Judea', lat: 31.72, lng: 35.15, dist: 158 },
  { id: 'galilee', name: 'Galilee & Samaria', jump: 'Galilee', lat: 32.82, lng: 35.52, dist: 150 },
  { id: 'jerusalem', name: 'Jerusalem', jump: 'Jerusalem', lat: 31.7767, lng: 35.2345, dist: 101.15 },
  { id: 'egypt', name: 'Egypt & Sinai', jump: 'Egypt & Sinai', lat: 29.5, lng: 32.7, dist: 188 },
  { id: 'east', name: 'East of the Jordan', jump: null, lat: 31.6, lng: 36.1, dist: 176 },
  { id: 'mesopotamia', name: 'Mesopotamia', jump: 'Mesopotamia', lat: 33.4, lng: 43.8, dist: 210 },
  { id: 'asia', name: 'Asia Minor', jump: null, lat: 38.4, lng: 29.2, dist: 214 },
  { id: 'greece', name: 'Greece & the islands', jump: null, lat: 38.0, lng: 23.8, dist: 206 },
  { id: 'paul', name: 'Asia Minor & Greece', jump: 'Asia Minor & Greece', lat: 38.3, lng: 27.2, dist: 205 },
  { id: 'italy', name: 'Italy & Rome', jump: 'Rome', lat: 41.7, lng: 12.6, dist: 168 },
  { id: 'persia', name: 'Persia', jump: null, lat: 32.2, lng: 48.5, dist: 210 },
  { id: 'far', name: 'Farther lands', jump: null, lat: 28.0, lng: 30.0, dist: 280 },
];
function placeRegion(loc) {
  const lat = loc.lat, lng = loc.lng;
  if (lat >= 27.6 && lat <= 31.70 && lng >= 29.4 && lng <= 35.05) return 'egypt';
  if (lat >= 30.95 && lat <= 32.08 && lng >= 34.40 && lng <= 35.78) return 'judea';
  if (lat > 32.08 && lat <= 33.85 && lng >= 34.85 && lng <= 36.15) return 'galilee';
  if (lat >= 28.1 && lat <= 35.4 && lng >= 34.9 && lng <= 37.4) return 'east';
  if (lat >= 33.8 && lat <= 37.2 && lng >= 35.4 && lng <= 38.2) return 'east';
  if (lat >= 34.4 && lat <= 36.0 && lng >= 32.2 && lng <= 34.6) return 'greece';
  if (lat >= 28.8 && lat <= 37.8 && lng >= 38.2 && lng <= 49.2) return 'mesopotamia';
  if (lat >= 36.0 && lat <= 42.4 && lng >= 26.0 && lng <= 36.8) return 'asia';
  if (lat >= 34.2 && lat <= 41.8 && lng >= 19.2 && lng <= 29.0) return 'greece';
  if (lat >= 35.4 && lat <= 46.0 && lng >= 7.0 && lng <= 19.2) return 'italy';
  if (lat >= 24.0 && lat <= 40.5 && lng >= 44.0 && lng <= 64.0) return 'persia';
  return 'far';
}
function labelReady(m, dist) {
  if (clusterOn()) return false;
  const famous = RANK.indexOf(m.loc.id);
  if (dist > 200) return famous >= 0 && famous < 12;
  if (m.minor) return dist < 138;
  return dist < 190;
}
const PLACES = { tab: 'region', q: '' };
function closePlaces() {
  const box = $('#places'); if (!box || box.hidden) return;
  box.hidden = true; document.body.classList.remove('places-open');
}
function openPlaces(tab) {
  if (tab) PLACES.tab = tab;
  closePops(); closeSpread();
  const box = $('#places'); box.hidden = false; document.body.classList.add('places-open');
  renderPlaces(); $('#places-q').focus({ preventScroll: true });
}
function jumpRegion(id) {
  const r = NAV_REGIONS.find((x) => x.id === id); if (!r) return;
  closePlaces(); if (panelOpen) closePanel(); poke();
  flyTo({ lat: r.lat, lng: r.lng }, isMobile() ? r.dist + 18 : r.dist);
}
function goListedPlace(id) {
  closePlaces();
  if (!byId.get(id)?.shown) setEra('all');
  select(id);
}
function bookOfRef(ref) { return String(ref || '').replace(/\s+\d+:\d+.*$/, ''); }
function placeMatches(loc, q) {
  if (!q) return true;
  const hay = (loc.name + ' ' + loc.id + ' ' + (loc.site || '')).toLowerCase();
  return hay.includes(q);
}
function placeRow(loc) {
  return `<button type="button" class="place-row" data-id="${esc(loc.id)}"><b>${esc(shortName(loc.name))}</b><small>${esc(loc.eras.map(eraLabel).join(' · '))}</small></button>`;
}
function renderPlaces() {
  const body = $('#places-body'); if (!body || !DATA) return;
  const q = PLACES.q.trim().toLowerCase();
  for (const t of ['region', 'book', 'journey']) $('#places-tab-' + t).setAttribute('aria-selected', String(PLACES.tab === t));
  let html = '';
  if (PLACES.tab === 'region') {
    for (const r of NAV_REGIONS) {
      const list = DATA.locations.filter((loc) => placeRegion(loc) === r.id && placeMatches(loc, q)).sort((a, b) => a.name.localeCompare(b.name));
      if (!list.length) continue;
      html += `<h3><button type="button" data-jump="${r.id}">${esc(r.name)} · ${list.length}</button></h3>` + list.map(placeRow).join('');
    }
  } else if (PLACES.tab === 'book') {
    for (const book of DATA.books) {
      const list = DATA.locations.filter((loc) => (loc.verses || []).some((v) => bookOfRef(v) === book) && placeMatches(loc, q)).sort((a, b) => a.name.localeCompare(b.name));
      if (!list.length) continue;
      html += `<h3>${esc(book)} · ${list.length}</h3>` + list.map(placeRow).join('');
    }
  } else {
    for (const j of DATA.journeys || []) {
      const seen = new Set(), list = [];
      for (const st of j.stops) { if (!st.place || seen.has(st.place) || !byId.has(st.place)) continue; seen.add(st.place); const loc = byId.get(st.place).loc; if (placeMatches(loc, q) || j.name.toLowerCase().includes(q)) list.push(loc); }
      if (!list.length) continue;
      html += `<h3>${esc(j.name)} · ${list.length}</h3>` + list.map(placeRow).join('');
    }
  }
  body.innerHTML = html || '<p class="places-empty">No places match that filter.</p>';
  body.querySelectorAll('.place-row').forEach((b) => b.addEventListener('click', () => goListedPlace(b.dataset.id)));
  body.querySelectorAll('[data-jump]').forEach((b) => b.addEventListener('click', () => jumpRegion(b.dataset.jump)));
}
function buildNav() {
  const host = $('#regions'); if (!host) return;
  host.innerHTML = '<button type="button" class="places-open" id="places-btn">Places</button>' +
    NAV_REGIONS.filter((r) => r.jump).map((r) => `<button type="button" data-jump="${r.id}">${esc(r.jump)}</button>`).join('') +
    '<button type="button" data-jump="globe">World</button>';
  host.querySelector('#places-btn').addEventListener('click', () => openPlaces());
  host.querySelectorAll('[data-jump]').forEach((b) => b.addEventListener('click', () => b.dataset.jump === 'globe' ? resetView() : jumpRegion(b.dataset.jump)));
  $('#places-close').addEventListener('click', closePlaces);
  $('#places').addEventListener('pointerdown', (e) => { if (e.target.id === 'places') closePlaces(); });
  $('#places-q').addEventListener('input', () => { PLACES.q = $('#places-q').value; renderPlaces(); });
  document.querySelectorAll('.places-tabs [data-tab]').forEach((b) => b.addEventListener('click', () => { PLACES.tab = b.dataset.tab; renderPlaces(); }));
}

// ---------- clusters: nearby places merge into numbered bubbles when zoomed out ----------
const CL = { t: 0, list: [], els: [], member: new Set() };
const clusterOn = () => !JR && camera.position.length() > (isMobile() ? 235 : 205);
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
function computeClusters() {
  const prev = new Set(CL.member);
  CL.member.clear(); CL.list = [];
  const released = () => { if (REDUCED) return; const now = performance.now(); for (const m of prev) if (!CL.member.has(m) && m.clLead && m.clLead !== m) m.split = { t0: now, from: m.clLead.home.clone() }; };
  if (!clusterOn()) { released(); return; }
  const rad = isMobile() ? 30 : 27, pts = [];
  for (const m of markers) {
    if (!m.shown || (selected && selected.id === m.loc.id) || !facing(m.group)) continue;
    m.group.getWorldPosition(sp).project(camera);
    pts.push({ m, x: (sp.x + 1) / 2 * innerWidth, y: (1 - sp.y) / 2 * innerHeight, p: prio(m) });
  }
  pts.sort((a, b) => b.p - a.p);
  const used = new Set();
  for (const a of pts) {
    if (used.has(a)) continue;
    const mem = pts.filter((b) => !used.has(b) && (b === a || Math.hypot(a.x - b.x, a.y - b.y) < rad));
    if (mem.length < 2) continue;
    mem.forEach((x) => { used.add(x); CL.member.add(x.m); x.m.clLead = a.m; });
    CL.list.push({ lead: a.m, mem: mem.map((x) => x.m) });
  }
  released();
}
function zoomCluster(c) {
  poke(); const v = new THREE.Vector3(); c.mem.forEach((m) => v.add(toVec(m.loc.lat, m.loc.lng, 1).normalize()));
  flyTo({ dir: v }, THREE.MathUtils.clamp(camera.position.length() * 0.52, MIN_D + 22, 180));
}
function drawClusters(placed, free) {
  const host = $('#clusters'); let i = 0;
  for (const c of CL.list) {
    c.lead.group.getWorldPosition(sp).project(camera);
    const x = (sp.x + 1) / 2 * innerWidth, y = (1 - sp.y) / 2 * innerHeight;
    let el = CL.els[i];
    if (!el) { el = document.createElement('button'); el.className = 'cluster'; el.innerHTML = '<b></b><span></span>'; el.addEventListener('click', (e) => { e.stopPropagation(); zoomCluster(el._c); }); host.appendChild(el); CL.els[i] = el; }
    el._c = c; el.hidden = false; el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    const n = String(c.mem.length), nm = shortName(c.lead.loc.name);
    if (el.firstChild.textContent !== n) el.firstChild.textContent = n;
    if (el.lastChild.textContent !== nm) { el.lastChild.textContent = nm; el.setAttribute('aria-label', `${n} places around ${nm}. Zoom in`); }
    const b = [x - 22, y - 22, x + 22, y + 22]; placed.push(b);
    const w = nm.length * 7.6 + 8, cb = [x - w / 2, y + 24, x + w / 2, y + 42], cap = free(cb); if (cap) placed.push(cb);
    el.classList.toggle('cap', cap); i++;
  }
  for (; i < CL.els.length; i++) if (!CL.els[i].hidden) CL.els[i].hidden = true;
}

// keep the selected place centred in the free area beside / above the panel
let offX = 0, offY = 0;
function targetOffset() {
  if (!panelOpen) return [0, 0];
  const eras = $('#eras'), top = Math.max($('.searchwrap').getBoundingClientRect().bottom, eras.classList.contains('hidden') ? 0 : eras.getBoundingClientRect().bottom);
  if (isMobile()) { const sheetTop = innerHeight - Math.min(panel.offsetHeight, innerHeight * 0.56); return [0, innerHeight / 2 - (top + sheetTop) / 2]; }
  const left = innerWidth - panel.offsetWidth - 22;
  return [innerWidth / 2 - left / 2, innerHeight / 2 - (top + innerHeight - 30) / 2];
}
function applyOffset() {
  const [tx, ty] = targetOffset();
  offX += (tx - offX) * 0.12; offY += (ty - offY) * 0.12;
  if (Math.abs(offX) < 0.5 && Math.abs(offY) < 0.5 && tx === 0 && ty === 0) { offX = offY = 0; camera.clearViewOffset(); }
  else camera.setViewOffset(innerWidth, innerHeight, offX, offY, innerWidth, innerHeight);
}

// ---------- picking ----------
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), camDir = new THREE.Vector3(), mp = new THREE.Vector3();
const camW = new THREE.Vector3();
function facing(obj) {
  if (!renderer.xr.isPresenting && FLAT.k > 0.35 && obj.userData.dir) return obj.userData.dir.dot(camera.position) > 0.2;
  obj.getWorldPosition(mp); const vr = renderer.xr.isPresenting; if (vr) VR.toGlobe(mp); camDir.copy(vr ? camW : camera.position).sub(mp).normalize(); return mp.normalize().dot(camDir) > 0.08;
}
function pick(cx, cy) {
  const r = renderer.domElement.getBoundingClientRect();
  ndc.set(((cx - r.left) / r.width) * 2 - 1, -((cy - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hits = ray.intersectObjects(hitTargets.filter((h) => { const m = byId.get(h.userData.id); return m.shown && !CL.member.has(m) && facing(m.group); }), false);
  let best = null, bd = Infinity; const wp = new THREE.Vector3();
  for (const h of hits) { h.object.getWorldPosition(wp); const d = ray.ray.distanceSqToPoint(wp); if (d < bd) { bd = d; best = h.object.userData.id; } }
  return best;
}
let down = null;
renderer.domElement.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; poke(); });
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!down) return; const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y); down = null;
  if (moved > 7) return;
  if (spread) { closeSpread(); return; }
  const near = pickNear(e.clientX, e.clientY);
  if (near.length > 1 && near[1].d - near[0].d < 8) { openSpread(near); return; }   // ambiguous tap among pins packed closer than a fingertip
  const id = near.length ? near[0].m.loc.id : pick(e.clientX, e.clientY); if (id) select(id);
});
// pins within a fingertip of the tap, nearest first (screen distance to the visible dot)
const coreV = new THREE.Vector3();
function screenOf(m) { m.group.updateWorldMatrix(true, false); coreV.set(0, 0, STEM).applyMatrix4(m.group.matrixWorld).project(camera); return { x: (coreV.x + 1) / 2 * innerWidth, y: (1 - coreV.y) / 2 * innerHeight, z: coreV.z }; }
function pickNear(cx, cy) {
  const tap = isMobile() || matchMedia('(pointer: coarse)').matches ? 26 : 18, out = [];
  for (const m of markers) {
    if (!m.shown || CL.member.has(m) || !m.group.visible || !facing(m.group)) continue;
    const p = screenOf(m); if (p.z > 1) continue; const d = Math.hypot(p.x - cx, p.y - cy);
    if (d <= tap) out.push({ m, d, x: p.x, y: p.y });
  }
  return out.sort((a, b) => a.d - b.d).slice(0, 8);
}
// ---------- spread: a tight group of pins fans out into a ring of large, labelled buttons ----------
let spread = null;
function openSpread(list) {
  closeSpread(); poke();
  const box = document.createElement('div'); box.className = 'spread'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', `${list.length} places close together`);
  box.innerHTML = '<svg aria-hidden="true"></svg>';
  const items = list.map(({ m }) => { const b = document.createElement('button'); b.className = 'spread-b' + (m.unc ? ' unc' : ''); b.textContent = shortName(m.loc.name); b.dataset.id = m.loc.id; b.setAttribute('aria-label', `Open ${m.loc.name}`);
    b.addEventListener('click', (ev) => { ev.stopPropagation(); closeSpread(); select(m.loc.id); }); box.appendChild(b); return { m, b }; });
  box.addEventListener('pointerdown', (ev) => { if (ev.target === box) { ev.stopPropagation(); closeSpread(); } });
  document.body.appendChild(box);
  spread = { box, items }; positionSpread(); items[0].b.focus({ preventScroll: true });
}
function positionSpread() {
  const { box, items } = spread, svg = box.firstChild, n = items.length;
  const pts = items.map(({ m }) => screenOf(m)); const cx = pts.reduce((a, p) => a + p.x, 0) / n, cy = pts.reduce((a, p) => a + p.y, 0) / n;
  const r = (isMobile() ? 74 : 66) + Math.max(0, n - 4) * 9; let lines = '';
  items.forEach(({ b }, i) => {
    const ang = -Math.PI / 2 + i * 2 * Math.PI / n, w = b.offsetWidth || 90, h = b.offsetHeight || 44;
    const x = THREE.MathUtils.clamp(cx + Math.cos(ang) * r * 1.25, w / 2 + 8, innerWidth - w / 2 - 8), y = THREE.MathUtils.clamp(cy + Math.sin(ang) * r, h / 2 + 8, innerHeight - h / 2 - 8);
    b.style.transform = `translate(${(x - w / 2).toFixed(1)}px,${(y - h / 2).toFixed(1)}px)`;
    lines += `<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${pts[i].x.toFixed(1)}" y2="${pts[i].y.toFixed(1)}"/><circle cx="${pts[i].x.toFixed(1)}" cy="${pts[i].y.toFixed(1)}" r="4"/>`;
  });
  svg.innerHTML = lines;
}
function closeSpread() { if (!spread) return; spread.box.remove(); spread = null; }
addEventListener('keydown', (e) => { if (e.key === 'Escape' && spread) { e.stopPropagation(); closeSpread(); } }, true);
renderer.domElement.addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'mouse' || e.buttons) return;
  hovered = pick(e.clientX, e.clientY); renderer.domElement.style.cursor = hovered ? 'pointer' : 'grab';
});
controls.addEventListener('start', () => { poke(); $('#help').classList.add('fade'); closeSpread(); });
controls.addEventListener('end', () => { poke(); scheduleHash(); });
renderer.domElement.addEventListener('wheel', poke, { passive: true });
function poke() { lastInteraction = performance.now(); controls.autoRotate = false; }

function startDistance() { const a = innerWidth / innerHeight; return a < 0.8 ? 400 : a < 1.2 ? 340 : 290; }
// longest placeholder that fits the search box (phones get a shorter one instead of a cut-off one)
function fitPlaceholder() {
  const el = $('#search'), cs = getComputedStyle(el), c = fitPlaceholder.c || (fitPlaceholder.c = document.createElement('canvas').getContext('2d'));
  c.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
  const room = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 4;
  el.placeholder = ['Search places, people, events...', 'Search places, people…', 'Search places…', 'Search…'].find((t) => c.measureText(t).width <= room) || 'Search…';
}
fitPlaceholder();
function measureFoot() { fitPlaceholder(); document.documentElement.style.setProperty('--foot-h', $('.foot').offsetHeight + 'px'); }
addEventListener('resize', () => { measureFoot(); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); labelRenderer.setSize(innerWidth, innerHeight); });

// ---------- flat regional map: zooming in eases the globe into a flat map, zooming out returns ----------
const FLAT = { k: 0, lat: 31, lng: 35, applied: '', origin: new THREE.Vector3(), east: new THREE.Vector3(), north: new THREE.Vector3(), normal: new THREE.Vector3() };
const FLAT_START = 7.5, FLAT_FULL = 2.4;
const flatPlane = (() => {
  const seg = 36, g = new THREE.PlaneGeometry(1, 1, seg, seg);
  const mat = new THREE.MeshBasicMaterial({ map: null, transparent: true, opacity: 0, depthWrite: false });
  const mesh = new THREE.Mesh(g, mat); mesh.visible = false; mesh.renderOrder = -3.5; mesh.frustumCulled = false; scene.add(mesh);
  return mesh;
})();
function flatAmount(alt) {
  if (alt >= FLAT_START) return 0;
  if (alt <= FLAT_FULL) return 1;
  const t = (FLAT_START - alt) / (FLAT_START - FLAT_FULL);
  return t * t * (3 - 2 * t);
}
function setFlatFrame() {
  const [lat, lng] = fromVec(camera.position);
  FLAT.lat = lat; FLAT.lng = lng;
  FLAT.normal.copy(toVec(lat, lng, 1)).normalize();
  FLAT.origin.copy(FLAT.normal).multiplyScalar(R);
  const up = Math.abs(FLAT.normal.y) > 0.92 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0);
  FLAT.east.crossVectors(up, FLAT.normal).normalize();
  FLAT.north.crossVectors(FLAT.normal, FLAT.east).normalize();
}
function flatPoint(lat, lng, h = 0) {
  let dlng = lng - FLAT.lng; if (dlng > 180) dlng -= 360; if (dlng < -180) dlng += 360;
  const north = (lat - FLAT.lat) * Math.PI / 180 * R;
  const east = dlng * Math.PI / 180 * R * Math.cos(FLAT.lat * Math.PI / 180);
  return FLAT.origin.clone().addScaledVector(FLAT.east, east).addScaledVector(FLAT.north, north).addScaledVector(FLAT.normal, h);
}
const _sphere = new THREE.Vector3(), _flat = new THREE.Vector3(), _out = new THREE.Vector3();
function flatPointInto(lat, lng, h, out) {
  let dlng = lng - FLAT.lng; if (dlng > 180) dlng -= 360; if (dlng < -180) dlng += 360;
  const north = (lat - FLAT.lat) * Math.PI / 180 * R;
  const east = dlng * Math.PI / 180 * R * Math.cos(FLAT.lat * Math.PI / 180);
  return out.copy(FLAT.origin).addScaledVector(FLAT.east, east).addScaledVector(FLAT.north, north).addScaledVector(FLAT.normal, h);
}
function blendPoint(lat, lng, radius = R) {
  const sphere = toVec(lat, lng, radius);
  if (FLAT.k <= 0.001) return sphere;
  return sphere.lerp(flatPoint(lat, lng, radius - R), FLAT.k);
}
function placeMarker(m) {
  if (FLAT.k <= 0.001) {
    m.group.position.copy(m.home);
    m.group.lookAt(_out.copy(m.home).multiplyScalar(2));
    return;
  }
  _sphere.copy(m.home);
  flatPointInto(m.loc.lat, m.loc.lng, 0, _flat);
  m.group.position.copy(_sphere.lerp(_flat, FLAT.k));
  m.group.lookAt(_out.copy(m.group.position).add(FLAT.normal));
}
function updateFlatPlane() {
  const map = globeMat.uniforms.map.value;
  if (map && flatPlane.material.map !== map) { flatPlane.material.map = map; flatPlane.material.needsUpdate = true; }
  flatPlane.visible = FLAT.k > 0.01;
  flatPlane.material.opacity = FLAT.k;
  const dim = 1 - 0.72 * FLAT.k;
  flatPlane.material.color.setRGB(dim * 0.72, dim * 0.78, dim * 0.86);
  if (FLAT.k <= 0.01) return;
  const alt = Math.max(0.25, camera.position.length() - R);
  const span = THREE.MathUtils.clamp(alt * 2.4, 0.55, 16);
  const pos = flatPlane.geometry.attributes.position, uv = flatPlane.geometry.attributes.uv;
  const seg = 36;
  for (let j = 0; j <= seg; j++) for (let i = 0; i <= seg; i++) {
    const u = i / seg, v = j / seg, idx = j * (seg + 1) + i;
    const lat = FLAT.lat + (v - 0.5) * span * 2, lng = FLAT.lng + (u - 0.5) * span * 2 / Math.max(0.25, Math.cos(FLAT.lat * Math.PI / 180));
    const p = blendPoint(lat, lng, R * 1.0003);
    pos.setXYZ(idx, p.x, p.y, p.z);
    uv.setXY(idx, (lng + 180) / 360, (lat + 90) / 180);
  }
  pos.needsUpdate = true; uv.needsUpdate = true;
  flatPlane.geometry.computeBoundingSphere();
}
function updateFlat() {
  const alt = camera.position.length() - R;
  FLAT.k = flatAmount(alt);
  setFlatFrame();
  globeMat.uniforms.fade.value = 1 - FLAT.k;
  globeMat.depthWrite = FLAT.k < 0.2;
  globe.visible = FLAT.k < 0.995;
  if (atmo) atmo.visible = FLAT.k < 0.55;
  if (clouds && FLAT.k > 0.2) clouds.visible = false;
  if (overlay) overlay.visible = FLAT.k < 0.85;
  updateFlatPlane();
  const key = FLAT.k.toFixed(3) + ':' + FLAT.lat.toFixed(3) + ':' + FLAT.lng.toFixed(3);
  if (key !== FLAT.applied) {
    FLAT.applied = key;
    DETAIL.setFlat(FLAT.k, fromVec, flatPoint);
    for (const m of markers) if (!m.split) placeMarker(m);
  }
  const flatNow = FLAT.k > 0.55;
  if (flatNow !== document.body.classList.contains('flat-map')) for (const m of markers) { m.w = 0; m.h = 0; }
  document.body.classList.toggle('flat-map', flatNow);
}

// ---------- loop ----------
const clock = new THREE.Clock(), sp = new THREE.Vector3();
function prio(m) { if (selected && selected.id === m.loc.id) return 1000; if (hovered === m.loc.id) return 900; const r = RANK.indexOf(m.loc.id); return r >= 0 ? 100 - r : (m.minor ? 0 : 20) + Math.min(9, (m.loc.mentions || 0) / 60); }
function frame() {
  const now = performance.now(), t = clock.getElapsedTime();
  if (renderer.xr.isPresenting) { frameVR(now, t); return; }
  if (flight) stepFlight(now); else { controls.autoRotate = !panelOpen && now - lastInteraction > IDLE_MS && camera.position.length() - R > 15; controls.update(); }   // no idle spin close to the ground
  if (zoomTo != null && !flight) {   // eased wheel / pinch zoom on altitude
    const a = camera.position.length() - R; let na = a + (zoomTo - a) * 0.22;
    if (Math.abs(na - zoomTo) < zoomTo * 0.003) { na = zoomTo; zoomTo = null; scheduleHash(); }
    camera.position.setLength(R + na);
  }
  { const alt = camera.position.length() - R;
    controls.rotateSpeed = THREE.MathUtils.clamp(alt * 0.0029, 0.0005, 0.55);   // the ground follows the finger at every height
    controls.autoRotateSpeed = 0.4 * THREE.MathUtils.clamp(alt / 120, 0, 1);
    const near = THREE.MathUtils.clamp(alt * 0.3, 0.01, 0.1); if (Math.abs(camera.near - near) > 1e-4) { camera.near = near; camera.updateProjectionMatrix(); }
    LIFT.value = THREE.MathUtils.clamp(alt / 30, 0.004, 1); THICK.value = THREE.MathUtils.clamp(alt * 0.01, 0.004, 1);
    if (overlay) {
      overlay.scale.setScalar((R + 0.16 * Math.max(LIFT.value, 0.02)) / (R * 1.0016));
      overlay.material.opacity = THREE.MathUtils.clamp(0.28 + (alt - 1.5) / 14 * 0.72, 0.28, 1);   // period borders soften near the ground (the canvas is ~2.5 km per pixel there)
    }
    for (let i = floaters.length - 1; i >= 0; i--) { const o = floaters[i]; if (!o.parent) { floaters.splice(i, 1); continue; } o.position.copy(o.userData.fl.dir).multiplyScalar(R + o.userData.fl.h * LIFT.value); }
    DETAIL.update(camera, innerHeight);
    updateFlat();
    document.body.classList.toggle('close-zoom', alt < 12);
    document.body.classList.toggle('nav-close', camera.position.length() < 155);
    const rd = DETAIL.riversDetailed; if (rd !== riversDetailed) { riversDetailed = rd; if (GEO) paintOverlay(); }
    if (spread) positionSpread();
  }
  applyOffset();
  if (clouds) { clouds.rotation.y = t * 0.004; clouds.visible = camera.position.length() - R > 4; }   // never look up at the cloud layer from below it
  const dist = camera.position.length();
  // v0.4.2: pins keep their screen size all the way down, and grow a little near the ground so they read against sharp imagery
  const s = THREE.MathUtils.clamp((dist - R) / 125, 0.0012, 1.8) * (1 + 0.6 * THREE.MathUtils.clamp((12 - (dist - R)) / 10, 0, 1));
  const flatOn = FLAT.k > 0.55;
  const placed = [];
  const boxAt = (obj, w, h, dy) => { obj.getWorldPosition(sp).project(camera); const x = (sp.x + 1) / 2 * innerWidth, y = (1 - sp.y) / 2 * innerHeight + dy; return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; };
  const free = (b) => !placed.some((p) => b[0] < p[2] && b[2] > p[0] && b[1] < p[3] && b[3] > p[1]);
  if (flatOn) {
    const fan = [];
    for (const m of markers) {
      if (!m.shown || m.split || CL.member.has(m)) continue;
      placeMarker(m);
      const isSel = selected && selected.id === m.loc.id;
      m.group.scale.setScalar(s * (isSel ? 1.85 * 1.2 : m.minor ? 1.35 : 1.55));
      if (!facing(m.group) && !isSel) continue;
      const p = screenOf(m);
      fan.push({ m, ox: p.x, oy: p.y });
    }
    const onScreen = fan.filter((it) => it.ox > -30 && it.ox < innerWidth + 30 && it.oy > -30 && it.oy < innerHeight + 30);
    separateFlatMarkers(onScreen, isMobile() ? 40 : 32, isMobile() ? 58 : 46);
    fan.length = 0; fan.push(...onScreen);
    const alt = Math.max(0.25, dist - R);
    const pxPer = innerHeight / (2 * Math.tan(camera.fov * Math.PI / 360) * alt);
    const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
    const up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
    for (const it of fan) {
      if (!it.dx && !it.dy) continue;
      it.m.group.position.addScaledVector(right, it.dx / pxPer).addScaledVector(up, -it.dy / pxPer);
    }
  }
  if (flatOn) {
    const top = Math.max($('.searchwrap').getBoundingClientRect().bottom, $('#regions').getBoundingClientRect().bottom, $('#eras').classList.contains('hidden') ? 0 : $('#eras').getBoundingClientRect().bottom);
    placed.push([0, 0, innerWidth, top + 4]);
    const tl = $('#timeline').getBoundingClientRect(); placed.push([tl.left, tl.top, tl.right, innerHeight]);
    const zc = $('.zoomctl').getBoundingClientRect(); placed.push([zc.left - 4, zc.top - 4, zc.right + 4, zc.bottom + 4]);
  }
  if (now - CL.t > 140) { CL.t = now; computeClusters(); }
  drawClusters(placed, free);
  const labelOrder = markers.slice().sort((a, b) => {
    if (flatOn) {
      const ca = screenOf(a), cb = screenOf(b);
      const da = Math.hypot(ca.x - innerWidth / 2, ca.y - innerHeight / 2);
      const db = Math.hypot(cb.x - innerWidth / 2, cb.y - innerHeight / 2);
      const pr = prio(b) - prio(a); if (pr) return pr;
    return da - db;
    }
    return prio(b) - prio(a);
  });
  if (flatOn) {
    for (const m of markers) {
      if (!m.shown || !m.group.visible || CL.member.has(m)) continue;
      const p = screenOf(m);
      if (p.x < -20 || p.x > innerWidth + 20 || p.y < -20 || p.y > innerHeight + 20) continue;
      placed.push([p.x - 16, p.y - 16, p.x + 16, p.y + 16]);
    }
  }
  for (const m of labelOrder) {
    if (!m.shown) { m.label.visible = false; continue; }
    if (CL.member.has(m)) { m.group.visible = false; m.label.visible = false; m.el.classList.remove('on'); continue; }
    if (m.split) { const f = Math.min(1, (now - m.split.t0) / 380); m.group.position.lerpVectors(m.split.from, blendPoint(m.loc.lat, m.loc.lng, R), ease(f)); if (f >= 1) { placeMarker(m); m.split = null; } }
    const isSel = selected && selected.id === m.loc.id;
    const face = facing(m.group); m.label.visible = face; m.group.visible = face || isSel;   // cull the far side (fewer draw calls)
    if (!m.group.visible) continue;
    if (flatOn) {
      const p = screenOf(m);
      const onScreen = p.x > -20 && p.x < innerWidth + 20 && p.y > -20 && p.y < innerHeight + 20;
      if (!onScreen && !isSel) { m.label.visible = false; m.group.visible = false; m.el.classList.remove('on'); continue; }
    }
    // minor places shrink when zoomed out ("decluttered"), and only get labels when close
    const far = m.minor && !isSel ? THREE.MathUtils.clamp((dist - 170) / 160, 0, 1) : 0;
    const flatBoost = flatOn ? (isSel ? 1.85 : m.minor ? 1.35 : 1.55) : 1;
    m.group.scale.setScalar(s * flatBoost * (isSel ? 1.2 : m.minor ? 0.8 - 0.35 * far : 1));
    m.core.material = isSel ? SH.coreSel : flatOn ? (m.unc ? SH.coreFlatU : SH.coreFlat) : (m.unc ? SH.coreU : SH.coreM);
    m.rim.visible = flatOn;
    if (m.ring) { m.ring.material.color.set(flatOn ? 0xF5E3B7 : 0xe8dfc8); m.ring.scale.setScalar(flatOn ? 3.1 : 2.4); m.ring.material.opacity = flatOn ? 1 : 0.9; }
    m.glow.scale.setScalar((m.minor ? 3.0 : 3.8) * (1 + 0.18 * Math.sin(t * 2.2 + m.phase)));
    let on = false;
    m.el.classList.remove('pos-above', 'pos-below', 'pos-left', 'pos-right');
    m.el.style.marginLeft = '';
    if (face) {
      if (!m.w && m.el.offsetWidth) { m.w = m.el.offsetWidth; m.h = m.el.offsetHeight; }      // real rendered size (fixes phone collisions)
      if (flatOn) {
        const w = Math.max(isSel ? 100 : 78, (m.w || 0), m.loc.name.length * 9.4 + (m.unc ? 22 : 16));
        const h = Math.max(26, (m.h || 22) + 8);
        const p = screenOf(m);
        for (const slot of labelSlots(w, h, isSel)) {
          const b = [p.x + slot.dx - slot.bw / 2, p.y + slot.dy - slot.bh / 2, p.x + slot.dx + slot.bw / 2, p.y + slot.dy + slot.bh / 2];
          const inside = b[0] > 8 && b[2] < innerWidth - 8 && b[1] > 8 && b[3] < innerHeight - 8;
          const edgeSafe = slot.cls === 'pos-right' ? p.x > 8 : slot.cls === 'pos-left' ? p.x < innerWidth - 8 : (p.x - w / 2 > 8 && p.x + w / 2 < innerWidth - 8);
          if (isSel || hovered === m.loc.id || m.loc.id === 'jerusalem' || (inside && edgeSafe && free(b))) { on = true; placed.push(b); m.el.classList.add(slot.cls); if (slot.cls === 'pos-left' || slot.cls === 'pos-right') m.el.style.marginLeft = `${slot.dx}px`; break; }
        }
        if (!on && !isSel && hovered !== m.loc.id) { m.group.visible = false; m.label.visible = false; }
      } else {
        const w = (isSel ? (m.w || 120) * 1.3 : (m.w || m.loc.name.length * 8.4)) + 10;
        const b = boxAt(m.label, w, isSel ? 30 : Math.max(22, (m.h || 20) + 4), isSel ? -58 : -20);
        if (isSel || hovered === m.loc.id || (labelReady(m, dist) && free(b))) { on = true; placed.push(b); }
      }
    }
    m.el.classList.toggle('on', on); m.el.classList.toggle('sel', !!isSel);
  }
  for (const tl of terrLabels) {
    const face = facing(tl.obj); tl.obj.visible = face;
    const b = face ? boxAt(tl.obj, tl.w, 18, 0) : null;
    const on = face && free(b) && dist < 420; if (on) placed.push(b);
    tl.el.classList.toggle('on', on); tl.el.classList.toggle('hl', hlFeature === tl.f.name);
  }
  for (const mt of SH.glowM.map((g, i) => [g, i])) mt[0].opacity = 0.32 + 0.1 * Math.sin(t * 2.2 + mt[1] * 1.57);
  stepJourney(t);
  if (selRing.visible) {
    haloRings.forEach((r, i) => { const f = ((t * 0.5 + i / 3) % 1); r.scale.setScalar(0.8 + f * 5); r.material.opacity = 0.45 * (1 - f); });
    target.scale.setScalar(15 + 1.2 * Math.sin(t * 2.4)); target.material.rotation = t * 0.12;
    haloGlow.scale.setScalar(7 + 1.2 * Math.sin(t * 2.6)); haloGlow.material.opacity = 0.4 + 0.1 * Math.sin(t * 2.6);
  }
  renderer.render(scene, camera); labelRenderer.render(scene, camera);
}

// ---------- VR frame (WebXR, js/vr.js): the globe is a tabletop model; no flights, no camera moves, no close-zoom tiles ----------
// The 2D close-zoom flat map is a globe-space layout. VR always shows the sphere, including when Enter VR is used from the flat map.
function restoreGlobeForVR() {
  FLAT.k = 0; FLAT.applied = '';
  globeMat.uniforms.fade.value = 1; globeMat.depthWrite = true; globe.visible = true;
  if (atmo) atmo.visible = true;
  if (overlay) overlay.visible = true;
  flatPlane.visible = false;
  DETAIL.setFlat(0, fromVec, flatPoint);
  document.body.classList.remove('flat-map', 'close-zoom', 'nav-close');
  for (const m of markers) {
    m.split = null; placeMarker(m);
    m.rim.visible = false;
    m.core.material = m.unc ? SH.coreU : SH.coreM;
    if (m.ring) { m.ring.material.color.set(0xe8dfc8); m.ring.scale.setScalar(2.4); m.ring.material.opacity = 0.9; }
    m.w = 0; m.h = 0;
  }
}
function frameVR(now, t) {
  if (flight) { flight = null; controls.enabled = false; }
  if (FLAT.k > 0.001 || flatPlane.visible) restoreGlobeForVR();
  VR.headGlobe(camW);   // the head, in globe space
  LIFT.value = 1; THICK.value = 1;
  if (overlay) { overlay.scale.setScalar((R + 0.16) / (R * 1.0016)); overlay.material.opacity = 1; }
  for (let i = floaters.length - 1; i >= 0; i--) { const o = floaters[i]; if (!o.parent) { floaters.splice(i, 1); continue; } o.position.copy(o.userData.fl.dir).multiplyScalar(R + o.userData.fl.h); }
  if (clouds) { clouds.rotation.y = t * 0.004; clouds.visible = true; }
  // sensible counts for a headset: the 42 main places always, the minor ones only once an era is chosen
  const jPlaces = JR ? new Set(JR.j.stops.map((s) => s.place).filter(Boolean)) : null;
  for (const m of markers) {
    const isSel = selected && selected.id === m.loc.id;
    const onJourney = jPlaces && jPlaces.has(m.loc.id);
    m.label.visible = false;
    const want = (m.shown || onJourney) && (!m.minor || activeEra !== 'all' || isSel || hovered === m.loc.id || onJourney);
    m.group.visible = want && (isSel || facing(m.group));
    if (!m.group.visible) continue;
    m.group.scale.setScalar(VR.pinScale() * (isSel ? 1.35 : m.minor ? 0.75 : 1));   // (hover shows a label instead: a growing pin would move under the ray)
    m.glow.scale.setScalar((m.minor ? 3.0 : 3.8) * (1 + 0.18 * Math.sin(t * 2.2 + m.phase)));
  }
  for (const tl of terrLabels) tl.obj.visible = false;
  for (const mt of SH.glowM.map((g, i) => [g, i])) mt[0].opacity = 0.32 + 0.1 * Math.sin(t * 2.2 + mt[1] * 1.57);
  stepJourney(t);
  if (selRing.visible) {
    haloRings.forEach((r, i) => { const f = ((t * 0.5 + i / 3) % 1); r.scale.setScalar(0.8 + f * 5); r.material.opacity = 0.45 * (1 - f); });
    target.scale.setScalar(15 + 1.2 * Math.sin(t * 2.4)); target.material.rotation = t * 0.12;
    haloGlow.scale.setScalar(7 + 1.2 * Math.sin(t * 2.6)); haloGlow.material.opacity = 0.4 + 0.1 * Math.sin(t * 2.6);
  }
  VR.update(t);
  globeMat.uniforms.modelRot.value.setFromMatrix4(globe.matrixWorld);
  renderer.render(scene, camera);
}
let vrTiles = true;
const VR = createVR({ THREE, renderer, scene, camera, controls, R, STEM, toVec, markers, get stars() { return STARS; },
  api: {
    select: (id) => { if (byId.get(id) && !byId.get(id).shown) setEra('all', true); select(id); },
    closePanel: () => closePanel(),
    journeys: () => (DATA.journeys || []).map((j) => ({ id: j.id, name: j.name, date: j.date, testament: j.testament || 'OT', apostles: !!j.apostles, stops: j.stops.length })),
    journey: () => JR && {
      id: JR.j.id, name: JR.j.name, date: JR.j.date, note: JR.j.note, era: JR.j.era, year: JR.j.year, layer: JR.j.layer,
      step: JR.step, stops: JR.j.stops,
      marks: JR.stops.map((s) => ({ idx: s.idx, lat: JR.j.stops[s.idx[0]].lat, lng: JR.j.stops[s.idx[0]].lng, unc: s.idx.some((i) => JR.j.stops[i].unc), label: s.idx.map((i) => i + 1).join('·') })),
    },
    startJourney: (id, step = 0) => startJourney(id, step),
    goStep: (i) => goStep(i),
    endJourney: () => endJourney(),
    setEra: (id) => setEra(id, true),
    setYear: (y) => { $('#tl-range').value = y; setYear(y); },
    setLayer: (id) => setLayer(id),
    setHover: (id) => { hovered = id; },
    selectedLoc: () => selected,
    eraLabel: (id) => eraLabel(id),
    scribeUrl: (ref) => scribeUrl(ref),
    openReader: (url, label) => openReader(url, label),
    toast: (msg) => toast(msg),
    state: () => { const lay = GEO && GEO.layers.find((l) => l.id === activeLayer); return { era: activeEra, year: TL.year, yearLabel: TL.year == null ? '' : fmtYear(TL.year), layer: activeLayer, layerName: lay ? lay.name : null, layerDate: lay ? lay.date || '' : '', eras: DATA ? DATA.eras : [], layers: GEO ? GEO.layers.filter((l) => l.from != null) : [] }; },
    onEnter: () => { vrTiles = DETAIL.stats().enabled !== false; DETAIL.setEnabled(false); closeSpread(); closePops(); restoreGlobeForVR(); if (JR && JR.step < 0) goStep(0); },
    onExit: () => { DETAIL.setEnabled(vrTiles); controls.enabled = true; globeMat.uniforms.modelRot.value.identity(); FLAT.applied = ''; poke(); },
  } });

// ---------- boot ----------
async function boot() {
  const L = new THREE.TextureLoader();
  const [data, geo, map, relief, cl] = await Promise.all([
    fetch('data/locations.json').then((r) => { if (!r.ok) throw new Error('data ' + r.status); return r.json(); }),
    fetch('data/geo.json').then((r) => r.json()),
    L.loadAsync(asset(BIG ? 'assets/earth-8k.jpg' : 'assets/earth-4k.jpg')),
    L.loadAsync(asset(BIG ? 'assets/relief-8k.jpg' : 'assets/relief-4k.jpg')),
    clouds ? L.loadAsync(asset('assets/clouds-2k.jpg')) : Promise.resolve(null),
  ]);
  map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  globeMat.uniforms.map.value = map; globeMat.uniforms.relief.value = relief;
  globeMat.uniforms.texel.value.set(1 / relief.image.width, 1 / relief.image.height);
  if (clouds && cl) clouds.material.uniforms.map.value = cl;
  DATA = data;
  for (const loc of data.locations) { const m = makeMarker(loc); markers.push(m); byId.set(loc.id, m); }
  buildChips(); buildNav(); buildOverlay(geo); renderLayersPop(); buildTimeline(); measureFoot();
  loadEngine().catch((e) => console.warn('engine not loaded', e)); loadTerrain();
  { let m = null; try { m = localStorage.getItem('sa-mode'); } catch { /* private mode */ } if (m && m !== 'geographic') setMode(m, false); }
  camera.position.copy(toVec(31, 38, 1).normalize().multiplyScalar(startDistance())); camera.lookAt(0, 0, 0); controls.update();
  lastInteraction = performance.now() - IDLE_MS + 2500;
  renderer.setAnimationLoop(frame);   // (WebXR needs the renderer's loop; outside VR it is requestAnimationFrame)
  VR.initButton($('#vr-btn'));
  $('#loader').classList.add('done');
  setTimeout(() => $('#help').classList.add('fade'), 9000);
  setTimeout(routeHash, 400);
  window.__atlas = { openReader, closeReader, get readerOpen() { return readerOpen(); }, stateHash, zoomBy, resetView, get clusters() { return CL.list.map((c) => ({ lead: c.lead.loc.id, n: c.mem.length })); }, getSaved, copyLink, select, setEra, setLayer, setYear, closePanel, showTab, startJourney, goStep, endJourney, markers, camera, controls, get panelOpen() { return panelOpen; }, get selected() { return selected && { id: selected.id }; }, get layer() { return activeLayer; }, get hl() { return hlFeature; },
    get era() { return activeEra; }, get year() { return TL.year; }, get engine() { return ENG; }, loadEngine, openEntity, setMode, get mode() { return MODE; },
    get entity() { return ENT && { ...ENT }; }, get focus() { return FOCUS ? [...FOCUS] : null; }, get geog() { return GEOG; }, get journeyMeshes() { return JR ? JR.meshes.length : 0; }, get detail() { return DETAIL.stats(); }, viewAt, tiles: (on) => DETAIL.setEnabled(on),  minAlt: MIN_ALT, pickNear, screenOf: (id) => { const m = byId.get(id); return m && { ...screenOf(m), shown: m.shown && m.group.visible && !CL.member.has(m) }; }, get spread() { return spread ? spread.items.map((i) => i.m.loc.id) : null; }, openSpreadAt: (x, y) => { const n = pickNear(x, y); if (n.length) openSpread(n); return n.length; }, get apostleRoutes() { return APR && APR.visible ? APR.children.length : 0; }, get journey() { return JR && { id: JR.j.id, step: JR.step, stops: JR.j.stops.length }; }, M, lowFx: LOW_FX, big: BIG, openPlaces, closePlaces, jumpRegion, goListedPlace, placeRegion: (id) => { const m = byId.get(id); return m && placeRegion(m.loc); }, get placesOpen() { return !$('#places').hidden; }, get flat() { return FLAT.k; }, vr: VR, xrDevice: XR_DEVICE };
}
// ---------- URLs carry the full state ----------
// #place-babylon[&tab=people][&era=prophets|&year=-600]   #journey-paul2[&step=3]   #era-kingdoms[&year=-850][&layer=divided][&cam=lat,lng,dist]
// (older #babylon links still work). Back/forward and pasted links are routed the same way as on first load.
function parseHash(h) {
  const o = {};
  for (const tok of decodeURIComponent(h || '').split('&')) {
    if (!tok) continue; const i = tok.indexOf('=');
    if (i > 0) { o[tok.slice(0, i)] = tok.slice(i + 1); continue; }
    const em = /^(person|event|period|polity|passage|year)-(.+)$/.exec(tok);
    if (em) { o.ent = [em[1], em[2]]; continue; }
    if (tok.startsWith('place-')) o.place = tok.slice(6); else if (tok.startsWith('journey-')) o.journey = tok.slice(8);
    else if (tok.startsWith('era-')) o.era = tok.slice(4); else o.place = tok;
  }
  return o;
}
function stateHash() {
  const p = [];
  if (ENT) { p.push(ENT.type + '-' + ENT.id); if (TL.year != null && ENT.type !== 'year') p.push('year=' + TL.year); return '#' + p.join('&'); }
  if (JR) { p.push('journey-' + JR.j.id); if (JR.step >= 0) p.push('step=' + (JR.step + 1)); return '#' + p.join('&'); }
  if (selected) {
    p.push('place-' + selected.id);
    const tab = TABS.find((t) => $('#tab-' + t).getAttribute('aria-selected') === 'true'); if (tab && tab !== 'overview') p.push('tab=' + tab);
    if (TL.year != null) p.push('year=' + TL.year); else if (activeEra !== 'all') p.push('era=' + activeEra);
    return '#' + p.join('&');
  }
  if (activeEra !== 'all') p.push('era-' + activeEra);
  if (TL.year != null) p.push('year=' + TL.year);
  if (activeLayer && activeLayer !== (TL.year != null ? yearLayer(TL.year) : ERA_LAYER[activeEra])) p.push('layer=' + activeLayer);
  if (MODE !== 'geographic') p.push('mode=' + MODE);
  if (!flight) { const [la, ln] = fromVec(camera.position); const d = camera.position.length(); p.push(`cam=${la.toFixed(d < 104 ? 4 : 2)},${ln.toFixed(d < 104 ? 4 : 2)},${d < 110 ? d.toFixed(2) : Math.round(d)}`); }
  return '#' + p.join('&');
}
let hashT = 0, routing = false;
function scheduleHash(ms = 250) {
  if (!DATA || routing) return; clearTimeout(hashT);
  hashT = setTimeout(() => { const h = stateHash(); if (h !== location.hash) history.replaceState(history.state, '', h || location.pathname + location.search); }, ms);
}
function routeHash() {
  if (!DATA) return;
  const o = parseHash(location.hash.slice(1));
  routing = true;
  try {
    if (o.mode && o.mode !== MODE) setMode(o.mode, false);
    if (!o.place && !o.journey && !o.ent && !o.era && o.year == null && !o.cam && !o.layer) { if (JR || panelOpen) closePanel(); return; }
    if (o.ent) {
      const [t, id] = o.ent;
      if (!ENT || ENT.type !== t || ENT.id !== id) {
        if (t === 'year') { const y = Math.max(TL.min, Math.min(TL.max, parseInt(id, 10) || 0)); $('#tl-range').value = y; setYear(y); }
        else if (o.year != null && !isNaN(parseInt(o.year, 10))) { const y = parseInt(o.year, 10); $('#tl-range').value = y; setYear(y); }
        const run = () => openEntity(t, id, { push: false, keepLayer: t === 'year' }).finally(() => scheduleHash());
        routing = false; run(); return;
      }
      return;
    }
    if (o.journey) {
      if ((DATA.journeys || []).some((j) => j.id === o.journey)) {
        if (!JR || JR.j.id !== o.journey) startJourney(o.journey);
        const st = parseInt(o.step, 10); if (st > 0) setTimeout(() => goStep(st - 1), 700);
      }
      return;
    }
    const yr = o.year != null ? parseInt(o.year, 10) : NaN;
    if (!isNaN(yr)) { const y = Math.max(TL.min, Math.min(TL.max, yr)); $('#tl-range').value = y; setYear(y); }
    else if (o.era && (o.era === 'all' || DATA.eras.some((e) => e.id === o.era))) { if (o.era !== activeEra) setEra(o.era, true); }
    else if (o.place && activeEra !== 'all' && !byId.get(o.place)?.shown) setEra('all', true);
    if (o.place && byId.has(o.place)) {
      if (!byId.get(o.place).shown) setEra('all', true);
      if (!selected || selected.id !== o.place) select(o.place);
      if (o.tab && TABS.includes(o.tab)) setTimeout(() => showTab(o.tab), 60);
      return;
    }
    if (JR || panelOpen) closePanel();
    if (o.layer) setLayer(o.layer === 'none' ? null : o.layer);
    if (o.cam) {
      const [la, ln, d] = o.cam.split(',').map(Number);
      if ([la, ln, d].every(Number.isFinite)) { flight = null; camera.position.copy(toVec(la, ln, 1).normalize().multiplyScalar(THREE.MathUtils.clamp(d, MIN_D, MAX_D))); camera.lookAt(0, 0, 0); controls.update(); poke(); }
    }
  } finally { routing = false; scheduleHash(); }
}
addEventListener('hashchange', routeHash);
boot().catch((err) => {
  console.error(err);
  const p = document.createElement('p'); p.className = 'err';
  p.textContent = location.protocol === 'file:' && !window.__SA_INLINE ? 'Please open Scripture Atlas through a local web server (see README), not as a file.' : 'Scripture Atlas could not start: ' + err.message;
  document.body.appendChild(p); $('#loader').classList.add('done');
});
