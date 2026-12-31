// Scripture Atlas v0.4.2: close-zoom detail (docs/DECISIONS.md "v0.4.2 zoom detail").
// 1. Sharper imagery: EOxCloudless 2016 Sentinel-2 tiles (CC BY 4.0, no key, no cookies), loaded on demand for the visible area
//    only when the camera is low, and only when the browser is online. Without them the globe keeps its own Blue Marble texture.
// 2. Terrain shading: build-time hillshades (AWS Terrain Tiles) multiplied over the surface at close range; shipped with the app.
// 3. Vector detail: Natural Earth 1:10m coast, rivers and lakes for the region; OpenStreetMap (ODbL) coastline, Sea of Galilee,
//    Dead Sea and Jordan for the Levant (data/detail.json). Works offline.
export function createDetail({ THREE, scene, R, toVec, mobile, asset, getMode, sun, loadJson, onCredit, onDetailCredit }) {
  const TILE_HOST = 'https://tiles.maps.eox.at';
  const tileUrl = (z, x, y) => `${TILE_HOST}/wmts/1.0.0/s2cloudless_3857/default/g/${z}/${y}/${x}.jpg`;
  // phones: one zoom level coarser, fewer tiles, fewer parallel requests, a smaller cache
  const CFG = mobile ? { maxZ: 12, maxTiles: 16, conc: 3, cache: 40, bias: -1 } : { maxZ: 14, maxTiles: 48, conc: 6, cache: 140, bias: 0 };   // z14 is Sentinel-2's native 10 m
  const TILE_ALT = 26, DETAIL_ALT = 30, CORE_ALT = 7;   // altitudes (globe units; R = 100 = 6371 km) where each layer begins
  const st = { enabled: true, requested: 0, loaded: 0, failed: 0, visible: 0, z: 0, pauseUntil: 0, fails: 0, lastKey: '', detail: null, detailP: null, hs: [], hsP: null, fade: 0, flat: 0 };
  const merc = (lat) => { const s = Math.sin(Math.max(-85.05, Math.min(85.05, lat)) * Math.PI / 180); return 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI); };
  const lat2 = (my) => 90 - 360 * Math.atan(Math.exp((my - 0.5) * 2 * Math.PI)) / Math.PI;
  const colorFrag = /* glsl */`
    uniform float mode; uniform vec3 sun; uniform float op;
    vec3 styled(vec3 tex){
      float water = smoothstep(0.02, 0.10, tex.b - max(tex.r, tex.g * 0.92));
      vec3 col = pow(tex, vec3(1.05)) * 1.18;
      col = mix(col, col * vec3(0.80, 0.95, 1.12), water * 0.5);
      float lum = dot(tex, vec3(0.299, 0.587, 0.114));
      if (mode > 0.5 && mode < 1.5) col = mix(vec3(0.89, 0.80, 0.62) * (0.55 + 0.75 * lum), vec3(0.42, 0.52, 0.55) * (0.7 + 0.6 * lum), water);
      else if (mode > 1.5 && mode < 2.5) col = mix(vec3(0.80, 0.74, 0.64) * (0.45 + 0.9 * lum), vec3(0.22, 0.30, 0.36), water);
      else if (mode > 2.5) col = mix(mix(vec3(0.067, 0.114, 0.161), vec3(0.72, 0.57, 0.27), smoothstep(0.12, 0.65, lum)) * 1.25, vec3(0.027, 0.212, 0.325) * 1.2, water);
      return col;
    }`;
  const vert = 'varying vec2 vUv; varying vec3 vN; void main(){ vUv = uv; vN = normalize(normalMatrix * normalize(position)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
  // same colour treatment and sun as the globe shader (js/app.js), without its coarse relief bump
  const tileMat = (tex) => new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, mode: { value: 0 }, sun: { value: sun }, op: { value: 0 }, flatK: { value: st.flat } },
    vertexShader: vert, transparent: true, depthWrite: false,   // depth-tested: pins and labels above the ground stay on top
    fragmentShader: colorFrag + `uniform sampler2D map; uniform float flatK; varying vec2 vUv; varying vec3 vN;
      void main(){ vec3 tex = texture2D(map, vUv).rgb * vec3(0.84, 0.86, 0.92);   // Sentinel-2 colours are warmer than Blue Marble
        float diff = smoothstep(-0.25, 1.0, dot(normalize(vN), sun));
        vec3 lit = styled(tex) * (vec3(0.13, 0.16, 0.24) + vec3(1.08, 0.94, 0.74) * diff * 1.05);
        if (flatK > 0.001) {
          float lum = dot(lit, vec3(0.299, 0.587, 0.114));
          float water = smoothstep(0.02, 0.10, tex.b - max(tex.r, tex.g * 0.92));
          vec3 shade = mix(vec3(0.045, 0.062, 0.086), vec3(0.27, 0.30, 0.28), smoothstep(0.10, 0.78, lum));
          shade = mix(shade, vec3(0.035, 0.09, 0.15), water);
          lit = mix(lit, shade, flatK);
        }
        gl_FragColor = vec4(lit, op); }`,
  });
  // a curved patch between two longitudes and two Mercator rows; v runs linearly in Mercator y (as the image does)
  function patchGeo(lon0, lon1, my0, my1, seg, r) {
    const pos = [], uv = [], idx = [];
    for (let j = 0; j <= seg; j++) {
      const my = my0 + (my1 - my0) * j / seg, la = lat2(my);
      for (let i = 0; i <= seg; i++) { const v = toVec(la, lon0 + (lon1 - lon0) * i / seg, r); pos.push(v.x, v.y, v.z); uv.push(i / seg, j / seg); }
    }
    for (let j = 0; j < seg; j++) for (let i = 0; i < seg; i++) { const a = j * (seg + 1) + i, b = a + 1, c = a + seg + 1, d = c + 1; idx.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    return g;
  }
  // ---------- imagery tiles ----------
  const group = new THREE.Group(); scene.add(group);
  const tiles = new Map(), queue = [], inflight = new Map();
  let want = new Set();
  function makeTile(z, x, y, bitmap) {
    const tex = new THREE.Texture(bitmap); tex.flipY = false; tex.anisotropy = mobile ? 2 : 4; tex.needsUpdate = true;
    tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true;
    const n = 2 ** z, seg = z >= 11 ? 3 : z >= 9 ? 6 : 10;
    const mesh = new THREE.Mesh(patchGeo(x / n * 360 - 180, (x + 1) / n * 360 - 180, y / n, (y + 1) / n, seg, R * 1.00002), tileMat(tex));
    mesh.renderOrder = -3 + z / 100; mesh.frustumCulled = true;   // first among the see-through layers
    return mesh;
  }
  function online() { return st.enabled && (typeof navigator === 'undefined' || navigator.onLine !== false) && performance.now() > st.pauseUntil; }
  function pump() {
    while (inflight.size < CFG.conc && queue.length) {
      const t = queue.shift(); if (!want.has(t.k) || tiles.has(t.k) || inflight.has(t.k)) continue;
      const ac = new AbortController(); inflight.set(t.k, ac); st.requested++;
      fetch(tileUrl(t.z, t.x, t.y), { mode: 'cors', credentials: 'omit', referrerPolicy: 'no-referrer', signal: ac.signal, cache: 'force-cache' })
        .then((r) => { if (!r.ok) throw new Error('tile ' + r.status); return r.blob(); })
        .then((b) => createImageBitmap(b))
        .then((bm) => { const mesh = makeTile(t.z, t.x, t.y, bm); tiles.set(t.k, { mesh, z: t.z, used: performance.now() }); group.add(mesh); st.loaded++; st.fails = 0; evict(); })
        .catch((e) => { if (e.name === 'AbortError') return; st.failed++; if (++st.fails >= 4) { st.pauseUntil = performance.now() + 60000; st.fails = 0; } })
        .finally(() => { inflight.delete(t.k); pump(); });
    }
  }
  function evict() {
    if (tiles.size <= CFG.cache) return;
    const old = [...tiles.entries()].filter(([k]) => !want.has(k)).sort((a, b) => a[1].used - b[1].used);
    for (const [k, t] of old.slice(0, tiles.size - CFG.cache)) { group.remove(t.mesh); t.mesh.geometry.dispose(); t.mesh.material.uniforms.map.value.dispose(); t.mesh.material.dispose(); tiles.delete(k); }
  }
  function tileRange(z, lat0, lat1, lon0, lon1) {
    const n = 2 ** z, xa = Math.floor((lon0 + 180) / 360 * n), xb = Math.floor((lon1 + 180) / 360 * n), ya = Math.floor(merc(lat1) * n), yb = Math.floor(merc(lat0) * n);
    return { xa: Math.max(0, xa), xb: Math.min(n - 1, xb), ya: Math.max(0, ya), yb: Math.min(n - 1, yb), count: (Math.min(n - 1, xb) - Math.max(0, xa) + 1) * (Math.min(n - 1, yb) - Math.max(0, ya) + 1) };
  }
  // ---------- hillshade + vector detail (lazy, local files) ----------
  const hsGroup = new THREE.Group(); scene.add(hsGroup);
  const vecGroup = new THREE.Group(); scene.add(vecGroup);
  const hsMat = (tex) => new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, k: { value: 0 } }, transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.SrcColorFactor,   // 2 x src x dst
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform sampler2D map; uniform float k; varying vec2 vUv;
      void main(){ float e = smoothstep(0.0, 0.04, vUv.x) * smoothstep(1.0, 0.96, vUv.x) * smoothstep(0.0, 0.04, vUv.y) * smoothstep(1.0, 0.96, vUv.y);
        float h = texture2D(map, vUv).r; gl_FragColor = vec4(vec3(mix(0.5, h, k * e)), 1.0); }`,
  });
  function loadDetail() {
    if (st.detailP) return st.detailP;
    st.detailP = loadJson('data/detail.json').then((d) => {
      st.detail = d; const L = new THREE.TextureLoader();
      st.hs = d.hillshade.map((h, i) => {
        const [lo0, la0, lo1, la1] = h.bounds, seg = i ? 28 : 64;
        const mesh = new THREE.Mesh(patchGeo(lo0, lo1, merc(la1), merc(la0), seg, R * 1.00004), hsMat(null)); mesh.renderOrder = -1.5 + i / 100; mesh.visible = false; hsGroup.add(mesh);
        return { ...h, mesh, tex: null, loading: false, core: i > 0, load() { if (this.loading) return; this.loading = true; L.load(asset(h.file), (t) => { t.minFilter = THREE.LinearMipmapLinearFilter; this.tex = t; this.mesh.material.uniforms.map.value = t; }); } };
      });
      buildVectors(d);
    }).catch((e) => { console.warn('detail not loaded', e); });
    return st.detailP;
  }
  const dec = (p) => { const o = []; let x = 0, y = 0; for (let i = 0; i < p.length; i += 2) { x += p[i]; y += p[i + 1]; o.push([x / 1e4, y / 1e4]); } return o; };
  const VEC = {};
  function lineObj(lines, color, op, r, order) {
    const pos = [];
    for (const l of lines) for (let i = 1; i < l.length; i++) { const a = toVec(l[i - 1][1], l[i - 1][0], r), b = toVec(l[i][1], l[i][0], r); pos.push(a.x, a.y, a.z, b.x, b.y, b.z); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    const o = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color, transparent: true, opacity: op, depthWrite: false })); o.renderOrder = order; o.userData.op = op; return o;
  }
  function buildVectors(d) {
    const rr = R * 1.00012;
    VEC.coast = lineObj(d.coast.map(dec), 0xF5E3B7, 0.55, rr, 3.1);
    VEC.rivers = lineObj(d.rivers.map((r) => dec(r.p)), 0x8fd3ff, 0.95, rr, 3.3);
    VEC.lakeLines = lineObj(d.lakes.map((l) => dec(l.p)), 0x8fd3ff, 0.8, rr, 3.2);
    // filled lakes (shown where no sharp imagery is on screen, e.g. offline or in the parchment and Codex styles)
    const pos = [];
    for (const l of d.lakes) {
      const ring = dec(l.p); if (ring.length > 2 && ring[0][0] === ring[ring.length - 1][0] && ring[0][1] === ring[ring.length - 1][1]) ring.pop();
      const tri = THREE.ShapeUtils.triangulateShape(ring.map(([x, y]) => new THREE.Vector2(x, y)), []);
      for (const t of tri) for (const k of t) { const v = toVec(ring[k][1], ring[k][0], R * 1.00008); pos.push(v.x, v.y, v.z); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    VEC.lakeFill = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x2f6f9f, transparent: true, opacity: 0.6, depthWrite: false, side: THREE.DoubleSide })); VEC.lakeFill.renderOrder = 3; VEC.lakeFill.userData.op = 0.6;
    vecGroup.add(VEC.lakeFill, VEC.lakeLines, VEC.rivers, VEC.coast); vecGroup.visible = false;
  }
  // ---------- per frame ----------
  let showRivers = true;
  function update(camera, viewH) {
    const dist = camera.position.length(), alt = dist - R, mode = getMode();
    const c = camera.position.clone().normalize(), clat = 90 - Math.acos(Math.max(-1, Math.min(1, c.y))) * 180 / Math.PI;
    let clon = Math.atan2(c.z, -c.x) * 180 / Math.PI - 180; if (clon < -180) clon += 360;
    // visible ground: angle from the sub-camera point to the farthest screen corner, capped at the horizon (+15% margin)
    const half = Math.atan(Math.tan(camera.fov * Math.PI / 360) * Math.hypot(1, camera.aspect)) * 1.15;
    const s = Math.min(1, dist / R * Math.sin(half)), gam = Math.min(Math.acos(R / dist), Math.asin(s) - half + (s >= 1 ? Math.PI / 2 : 0));
    const gdeg = gam * 180 / Math.PI, coslat = Math.max(0.15, Math.cos(clat * Math.PI / 180));
    let lat0 = Math.max(-85, clat - gdeg), lat1 = Math.min(85, clat + gdeg), lon0 = clon - gdeg / coslat, lon1 = clon + gdeg / coslat;
    // exact footprint when the whole screen sees ground: cast a 5 x 5 grid of rays from the camera onto the sphere
    { const o = camera.position, v = new THREE.Vector3(); let la0 = 90, la1 = -90, lo0 = 999, lo1 = -999, miss = false;
      for (let i = 0; i <= 4 && !miss; i++) for (let j = 0; j <= 4; j++) {
        v.set(i / 2 - 1, j / 2 - 1, 0.5).unproject(camera).sub(o).normalize();
        const b = o.dot(v), cc = o.lengthSq() - R * R, disc = b * b - cc; if (disc < 0) { miss = true; break; }
        const p = o.clone().addScaledVector(v, -b - Math.sqrt(disc)).normalize();
        const la = 90 - Math.acos(Math.max(-1, Math.min(1, p.y))) * 180 / Math.PI; let lo = Math.atan2(p.z, -p.x) * 180 / Math.PI - 180; if (lo < -180) lo += 360;
        if (lo - clon > 180) lo -= 360; else if (clon - lo > 180) lo += 360;
        la0 = Math.min(la0, la); la1 = Math.max(la1, la); lo0 = Math.min(lo0, lo); lo1 = Math.max(lo1, lo);
      }
      if (!miss) { const mla = (la1 - la0) * 0.08, mlo = (lo1 - lo0) * 0.08; lat0 = la0 - mla; lat1 = la1 + mla; lon0 = lo0 - mlo; lon1 = lo1 + mlo; }
    }
    // ---- tiles
    const tf = THREE.MathUtils.clamp((TILE_ALT - alt) / (TILE_ALT * 0.3), 0, 1);
    st.fade += (tf - st.fade) * 0.15;
    group.visible = st.enabled && st.fade > 0.01 && tiles.size > 0;
    let visible = 0;
    if (tf > 0 && online()) {
      const pxPerUnit = viewH / (2 * Math.tan(camera.fov * Math.PI / 360) * alt);
      let z = Math.ceil(Math.log2(2 * Math.PI * R * coslat * pxPerUnit / 256)) + CFG.bias;
      z = Math.min(CFG.maxZ, Math.max(6, z));
      let rng = tileRange(z, lat0, lat1, lon0, lon1);
      while (rng.count > CFG.maxTiles && z > 6) { z--; rng = tileRange(z, lat0, lat1, lon0, lon1); }
      const zc = Math.max(5, z - 3), rc = tileRange(zc, lat0, lat1, lon0, lon1);
      const key = `${z}:${rng.xa},${rng.ya},${rng.xb},${rng.yb}|${zc}`;
      if (key !== st.lastKey) {
        st.lastKey = key; st.z = z; want = new Set(); queue.length = 0;
        const add = (zz, r, pri) => { const n = 2 ** zz; for (let x = r.xa; x <= r.xb; x++) for (let y = r.ya; y <= r.yb; y++) {
          const k = `${zz}/${x}/${y}`; want.add(k);
          if (!tiles.has(k)) { const lo = (x + 0.5) / n * 360 - 180, la = lat2((y + 0.5) / n); queue.push({ k, z: zz, x, y, d: pri + Math.hypot((lo - clon) * coslat, la - clat) }); } } };
        add(zc, rc, 0); add(z, rng, 1000);   // coarse first (fills the screen fast), then the sharp level, centre outwards
        queue.sort((a, b) => a.d - b.d);
        for (const [k, ac] of inflight) if (!want.has(k)) { ac.abort(); inflight.delete(k); }
      }
      pump();
    }
    const now = performance.now();
    for (const [k, t] of tiles) {
      const on = want.has(k) && tf > 0; t.mesh.visible = on; if (on) { t.used = now; visible++; }
      t.mesh.material.uniforms.op.value = st.fade; t.mesh.material.uniforms.mode.value = mode;
      t.mesh.material.uniforms.flatK.value = st.flat;
    }
    st.visible = group.visible ? visible : 0;
    onCredit(st.visible > 0);
    // ---- hillshade and vectors
    const df = THREE.MathUtils.clamp((DETAIL_ALT - alt) / (DETAIL_ALT * 0.35), 0, 1);
    if (df > 0) loadDetail();
    if (onDetailCredit) onDetailCredit(df > 0.01);
    const imgCover = st.visible > 0 ? st.fade : 0;
    for (const h of st.hs) {
      const f = h.core ? THREE.MathUtils.clamp((CORE_ALT - alt) / (CORE_ALT * 0.4), 0, 1) : df * (1 - 0.6 * THREE.MathUtils.clamp((CORE_ALT - alt) / CORE_ALT, 0, 1));
      if (f > 0) h.load();
      h.mesh.visible = f > 0.01 && !!h.tex;
      h.mesh.material.uniforms.k.value = f * (mode > 1.5 && mode < 2.5 ? 1.0 : imgCover > 0.5 ? 0.55 : 0.8);
    }
    if (VEC.coast) {
      vecGroup.visible = df > 0.01;
      const vf = df;
      VEC.coast.material.opacity = VEC.coast.userData.op * vf * (1 - 0.7 * imgCover * (mode < 0.5 ? 1 : 0));
      VEC.rivers.visible = VEC.lakeLines.visible = showRivers;
      VEC.rivers.material.opacity = VEC.rivers.userData.op * vf; VEC.lakeLines.material.opacity = VEC.lakeLines.userData.op * vf * 0.8;
      VEC.lakeFill.material.opacity = VEC.lakeFill.userData.op * vf * (1 - imgCover);
    }
    return { alt, detail: df };
  }
  // Flatten curved detail onto the regional map. k = 0 restores the globe.
  function setFlat(k, fromVec, flatPoint) {
    st.flat = k;
    for (const [, t] of tiles) t.mesh.material.uniforms.flatK.value = k;
    const apply = (mesh, radius) => {
      const pos = mesh.geometry.attributes.position; if (!pos) return;
      if (!mesh.userData.sphere) mesh.userData.sphere = pos.array.slice();
      const src = mesh.userData.sphere;
      if (k <= 0.001) { pos.array.set(src); pos.needsUpdate = true; return; }
      for (let i = 0; i < pos.count; i++) {
        const sx = src[i * 3], sy = src[i * 3 + 1], sz = src[i * 3 + 2];
        const [lat, lng] = fromVec({ x: sx, y: sy, z: sz });
        const f = flatPoint(lat, lng, radius - R);
        pos.array[i * 3] = sx + (f.x - sx) * k;
        pos.array[i * 3 + 1] = sy + (f.y - sy) * k;
        pos.array[i * 3 + 2] = sz + (f.z - sz) * k;
      }
      pos.needsUpdate = true;
      mesh.geometry.computeBoundingSphere();
    };
    for (const [, t] of tiles) apply(t.mesh, R * 1.00002);
    for (const h of st.hs) apply(h.mesh, R * 1.00004);
    if (VEC.coast) { apply(VEC.coast, R * 1.00012); apply(VEC.rivers, R * 1.00012); apply(VEC.lakeLines, R * 1.00012); apply(VEC.lakeFill, R * 1.00008); }
  }
  return {
    update,
    setFlat,
    setRivers(on) { showRivers = on; },
    get riversDetailed() { return !!VEC.rivers && vecGroup.visible; },
    stats() { return { requested: st.requested, loaded: st.loaded, failed: st.failed, visible: st.visible, z: st.z, inflight: inflight.size, cached: tiles.size, host: TILE_HOST, detail: !!st.detail, hillshade: st.hs.filter((h) => h.mesh.visible).length, vectors: vecGroup.visible, config: CFG }; },
    setEnabled(on) { st.enabled = on; },
  };
}
