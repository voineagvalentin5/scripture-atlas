// Scripture Atlas — VR mode (WebXR immersive-vr), Codex Hive Labs. Built for the Meta Quest 3 / 3S browser first.
//
// How it works: the atlas scene is left as it is (globe of radius R scene units, markers, territories, routes), but
// while in VR its objects sit in one "world" group, scaled and placed so the globe is a ~0.8 m tabletop globe in front
// of the user at chest height ("globe space" = the app's usual scene coordinates). The viewer's camera, hands,
// controllers and panels stay in real metres. Turning or resizing the globe only changes the world group; the user's
// own head is never moved by the app (no forced camera motion).
//
// Input: hand tracking first (pinch = select / grab), controllers too (trigger = select / grab, grip = grab,
// thumbstick = spin and resize). Two hands or two controllers grabbing at once resize the globe.
// Panels are canvas textures: a place card (name, eras, description, KJV verse references), a journey card
// (route stop, Scripture text and references) and a menu (eras, timeline, kingdom maps, journeys, globe size,
// recenter, exit). Hive Scribe links open after leaving VR.
// No network requests: no controller or hand models are downloaded (simple shapes are drawn instead).
// (The camera is never put in a scaled parent: three.js sprites and its two-eye culling camera assume it is not.)

export function createVR(o) {
  const { THREE, renderer, scene, camera, controls, R, STEM, api } = o;
  const xr = renderer.xr;
  const V3 = THREE.Vector3, Y = new V3(0, 1, 0);
  const R_MIN = 0.15, R_MAX = 1.5, R_DEF = 0.55;           // globe radius in metres: 0.3 m to 3 m (room size) wide, 1.1 m at start
  const GAP = 0.35;                                         // the globe's near side never comes closer than this to the head
  const rig = new THREE.Group(); rig.name = 'vr-rig'; rig.visible = false; scene.add(rig);      // the viewer, in metres (identity)
  const world = new THREE.Group(); world.name = 'vr-world'; scene.add(world);                     // the atlas, in globe space
  const worldInv = new THREE.Matrix4();
  const protoAdd = THREE.Object3D.prototype.add, protoRemove = THREE.Object3D.prototype.remove;
  // while in VR, things the app adds to (or removes from) the scene go into (or out of) the world group
  scene.add = function (...objs) { if (S.on) { world.add(...objs.filter((x) => x !== rig && x !== world)); return this; } return protoAdd.apply(this, objs); };
  scene.remove = function (...objs) { if (S.on) world.remove(...objs); return protoRemove.apply(this, objs); };
  const S = { on: false, session: null, C: new V3(0, 1.15, -0.95), Q: new THREE.Quaternion(), r: R_DEF, rT: R_DEF, head0: new V3(0, 1.6, 0), fwd: new V3(0, 0, -1), right: new V3(1, 0, 0),
    frames: 0, saved: null, nearby: [], pendingScribe: null, hover: null, hoverBtn: null, loc: null, lastLayer: null, stateSig: '', presses: 0, lastPress: null,
    menuMode: 'home', jPage: 'ot', jSig: '', hoverStop: null };
  const tmp = new V3(), tmp2 = new V3(), headW = new V3(), qd = new THREE.Quaternion(), ray = new THREE.Raycaster(), sphere = new THREE.Sphere(new V3(), R);

  // ---------- globe placement: metres = C + Q⁻¹·(globe space)/k, k = R / globe radius in metres ----------
  function applyRig() {
    const k = R / S.r;
    world.position.copy(S.C); world.quaternion.copy(S.Q).invert(); world.scale.setScalar(1 / k);
    world.updateMatrixWorld(true); worldInv.copy(world.matrixWorld).invert();
  }
  const toGlobe = (v) => v.applyMatrix4(worldInv), toMetres = (v) => v.applyMatrix4(world.matrixWorld);
  function recenter(resetOrientation = true) {
    const h = camera.position, f = new V3(0, 0, -1).applyQuaternion(camera.quaternion); f.y = 0;
    if (f.lengthSq() < 1e-4) f.set(0, 0, -1); f.normalize();
    S.fwd.copy(f); S.right.set(-f.z, 0, f.x);
    S.head0.copy(h);
    S.C.copy(h).addScaledVector(f, 0.45 + S.r); S.C.y = Math.max(0.65, h.y - 0.33);   // in front, at chest height
    if (resetOrientation) {   // the Holy Land faces the viewer, north up
      const d = o.toVec(31.5, 35.5, 1); d.y = 0; d.normalize();
      const zl = f.clone().negate(), xl = new V3().crossVectors(Y, zl), xw = new V3().crossVectors(Y, d);
      const Mw = new THREE.Matrix4().makeBasis(xw, Y, d), Ml = new THREE.Matrix4().makeBasis(xl, Y, zl);
      S.Q.setFromRotationMatrix(Mw.multiply(Ml.transpose()));
    }
    applyRig(); layoutPanels();
  }
  // turn only the globe so a lat/lng faces the viewer, north up; the head and camera stay put
  function faceLatLng(lat, lng) {
    const d = o.toVec(lat, lng, 1); d.y = 0;
    if (d.lengthSq() < 1e-6) d.copy(o.toVec(lat, lng, 1));
    d.normalize();
    const zl = S.fwd.clone().negate(), xl = new V3().crossVectors(Y, zl), xw = new V3().crossVectors(Y, d);
    if (xl.lengthSq() < 1e-6 || xw.lengthSq() < 1e-6) return;
    const Mw = new THREE.Matrix4().makeBasis(xw.normalize(), Y, d), Ml = new THREE.Matrix4().makeBasis(xl.normalize(), Y, zl);
    S.Q.setFromRotationMatrix(Mw.multiply(Ml.transpose()));
    applyRig();
  }
  // size changes are eased (setRadius sets the target; update() moves toward it), centred on the globe and clamped;
  // only if the near side would come within GAP of the head does the centre step back, so you never end up inside it
  function setRadius(r) { S.rT = THREE.MathUtils.clamp(r, R_MIN, R_MAX); }
  function applyRadius(r) {
    S.r = THREE.MathUtils.clamp(r, R_MIN, R_MAX);
    const h = camera.position, dx = S.C.x - h.x, dz = S.C.z - h.z, d = Math.hypot(dx, dz), need = S.r + GAP;
    if (d < need) { const ux = d > 1e-3 ? dx / d : S.fwd.x, uz = d > 1e-3 ? dz / d : S.fwd.z; S.C.x = h.x + ux * need; S.C.z = h.z + uz * need; }
    applyRig();
  }
  // pins keep a readable size in metres at every globe size (they grow less than the globe and shrink less)
  const pinScale = () => 1.15 * Math.pow(R_DEF / S.r, 0.7);
  function spin(q) { S.Q.premultiply(q.clone().invert()); S.Q.normalize(); applyRig(); }   // turn the globe by q (globe space)

  // ---------- canvas panels ----------
  function makePanel(w, h, pxW, pxH, name) {
    const canvas = document.createElement('canvas'); canvas.width = pxW; canvas.height = pxH;
    const tex = new THREE.CanvasTexture(canvas); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: true, toneMapped: false }));
    mesh.name = name; mesh.renderOrder = 20; mesh.visible = false; rig.add(mesh);
    return { canvas, ctx: canvas.getContext('2d'), tex, mesh, w, h, pxW, pxH, buttons: [] };
  }
  const info = makePanel(0.5, 0.625, 1024, 1280, 'vr-info');
  const menu = makePanel(0.42, 0.4594, 1024, 1120, 'vr-menu');
  const GOLD = '#E8BC65', GOLD_HI = '#F5E3B7', PARCH = '#E4DFD2', MUTED = '#A99B80', NAVY = 'rgba(10,17,27,0.94)';
  function roundRect(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
  function frame(p) {
    const g = p.ctx; g.clearRect(0, 0, p.pxW, p.pxH);
    roundRect(g, 4, 4, p.pxW - 8, p.pxH - 8, 36); g.fillStyle = NAVY; g.fill(); g.lineWidth = 4; g.strokeStyle = 'rgba(232,188,101,0.6)'; g.stroke();
    p.buttons = []; return g;
  }
  function wrap(g, text, x, y, maxW, lh, maxLines = 99) {
    const words = String(text).split(/\s+/); let line = '', n = 0;
    for (let i = 0; i < words.length; i++) {
      const t = line ? line + ' ' + words[i] : words[i];
      if (g.measureText(t).width > maxW && line) {
        if (n === maxLines - 1) { while (g.measureText(line + '…').width > maxW && line.includes(' ')) line = line.replace(/\s+\S*$/, ''); g.fillText(line + '…', x, y); return y + lh; }
        g.fillText(line, x, y); y += lh; n++; line = words[i];
      } else line = t;
    }
    if (line) { g.fillText(line, x, y); y += lh; }
    return y;
  }
  function button(p, id, x, y, w, h, label, { on = false, small = false, disabled = false } = {}) {
    const g = p.ctx, hov = S.hoverBtn && S.hoverBtn.p === p && S.hoverBtn.id === id;
    roundRect(g, x, y, w, h, Math.min(26, h / 2));
    g.fillStyle = on ? GOLD : hov ? 'rgba(232,188,101,0.28)' : 'rgba(232,188,101,0.09)'; g.fill();
    g.lineWidth = hov ? 5 : 3; g.strokeStyle = on || hov ? GOLD_HI : 'rgba(232,188,101,0.55)'; g.stroke();
    g.fillStyle = on ? '#080D14' : disabled ? MUTED : PARCH; g.font = `600 ${small ? 30 : 36}px Inter, system-ui, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    let t = label; while (g.measureText(t).width > w - 24 && t.length > 3) t = t.slice(0, -2) + '…';
    g.fillText(t, x + w / 2, y + h / 2 + 1); g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    if (!disabled) p.buttons.push({ id, x, y, w, h });
  }
  function journeyNow() { return api.journey && api.journey(); }
  function drawJourney() {
    const j = journeyNow(); if (!j) { info.mesh.visible = false; return; }
    const step = Math.max(0, j.step), st = j.stops[step] || j.stops[0];
    const g = frame(info), W = info.pxW, pad = 56;
    button(info, 'jclose', W - 150, 28, 110, 84, '✕');
    g.fillStyle = GOLD; g.font = '600 42px Cinzel, "Cormorant Garamond", Georgia, serif';
    let y = wrap(g, j.name, pad, 78, W - pad * 2 - 130, 50, 2) + 4;
    g.fillStyle = MUTED; g.font = '500 26px Inter, system-ui, sans-serif';
    y = wrap(g, `${api.eraLabel(j.era)} · ${j.date}`, pad, y, W - pad * 2, 34, 2) + 6;
    if (j.note) { g.fillStyle = '#C9C1AE'; g.font = 'italic 400 26px "Crimson Pro", Georgia, serif'; y = wrap(g, j.note, pad, y, W - pad * 2, 34, 3) + 8; }
    g.strokeStyle = 'rgba(232,188,101,0.35)'; g.lineWidth = 2; g.beginPath(); g.moveTo(pad, y); g.lineTo(W - pad, y); g.stroke(); y += 42;
    g.fillStyle = GOLD; g.font = '600 28px Inter, system-ui, sans-serif'; g.fillText(`STOP ${step + 1} OF ${j.stops.length}`, pad, y); y += 40;
    g.fillStyle = GOLD_HI; g.font = '600 34px Inter, system-ui, sans-serif';
    y = wrap(g, st.title || st.name || '', pad, y, W - pad * 2, 42, 2) + 4;
    if (st.certainty === 'uncertain' || st.unc) { g.fillStyle = MUTED; g.font = 'italic 500 26px Inter, system-ui, sans-serif'; y = wrap(g, 'Location uncertain — traditional or proposed identification.', pad, y, W - pad * 2, 34, 2) + 4; }
    else if (st.certainty === 'probable') { g.fillStyle = MUTED; g.font = 'italic 500 26px Inter, system-ui, sans-serif'; y = wrap(g, 'Identification probable.', pad, y, W - pad * 2, 34, 1) + 4; }
    if (st.breakBefore) { g.fillStyle = MUTED; g.font = '500 26px Inter, system-ui, sans-serif'; y = wrap(g, 'No line from the previous stop: not one trip.', pad, y, W - pad * 2, 34, 1) + 4; }
    g.fillStyle = GOLD_HI; g.font = '600 32px Inter, system-ui, sans-serif'; g.fillText(st.ref || '', pad, y); y += 42;
    if (st.text) { g.fillStyle = '#C9C1AE'; g.font = 'italic 400 30px "Crimson Pro", Georgia, serif'; y = wrap(g, '“' + st.text + '”', pad + 8, y, W - pad * 2 - 8, 38, 7) + 10; }
    for (const v of st.also || []) {
      if (y > info.pxH - 280) break;
      g.fillStyle = GOLD_HI; g.font = '600 28px Inter, system-ui, sans-serif'; g.fillText(v.ref, pad, y); y += 36;
      if (v.text) { g.fillStyle = '#C9C1AE'; g.font = 'italic 400 28px "Crimson Pro", Georgia, serif'; y = wrap(g, '“' + v.text + '”', pad + 8, y, W - pad * 2 - 8, 34, 2) + 8; }
    }
    if (st.caption && y < info.pxH - 280) { g.fillStyle = MUTED; g.font = '400 26px Inter, system-ui, sans-serif'; y = wrap(g, st.caption, pad, y, W - pad * 2, 34, 2) + 6; }
    if (st.via === 'sea' && st.viaRef && y < info.pxH - 280) { g.fillStyle = MUTED; g.font = '400 26px Inter, system-ui, sans-serif'; y = wrap(g, 'By sea: ' + st.viaRef, pad, y, W - pad * 2, 34, 1) + 6; }
    const bw = (W - pad * 2 - 24) / 3;
    button(info, 'jprev', pad, info.pxH - 250, bw, 84, '‹ Prev', { disabled: step <= 0, small: true });
    button(info, 'jnext', pad + bw + 12, info.pxH - 250, bw, 84, 'Next ›', { disabled: step >= j.stops.length - 1, small: true });
    button(info, 'jclose', pad + 2 * (bw + 12), info.pxH - 250, bw, 84, 'Close', { small: true });
    const ref = st.ref, url = ref && api.scribeUrl(ref), queued = S.pendingScribe && S.pendingScribe.url === url;
    if (url) button(info, 'scribe', pad, info.pxH - 150, W - pad * 2, 84, queued ? `✓ ${ref} opens in Hive Scribe after VR` : `Read ${ref} in Hive Scribe (after VR)`, { on: queued, small: true });
    g.fillStyle = MUTED; g.font = '400 24px Inter, system-ui, sans-serif'; g.fillText('Scripture: King James Version (public domain) · Places: OpenBible.info (CC BY 4.0)', pad, info.pxH - 28);
    info.tex.needsUpdate = true; info.mesh.visible = true;
  }
  function drawJourneyList() {
    const all = (api.journeys && api.journeys()) || [], g = frame(menu), W = menu.pxW, pad = 48;
    g.fillStyle = GOLD; g.font = '600 48px Cinzel, Georgia, serif'; g.fillText('Journeys', pad, 88);
    button(menu, 'jback', W - pad - 160, 36, 160, 72, 'Back', { small: true });
    button(menu, 'jpage:ot', pad, 120, 220, 72, 'Old Test.', { on: S.jPage === 'ot', small: true });
    button(menu, 'jpage:nt', pad + 236, 120, 220, 72, 'New Test.', { on: S.jPage === 'nt', small: true });
    const list = S.jPage === 'nt'
      ? [...all.filter((j) => j.testament === 'NT' && j.apostles), ...all.filter((j) => j.testament === 'NT' && !j.apostles)]
      : all.filter((j) => j.testament !== 'NT');
    const cur = journeyNow();
    list.forEach((j, i) => button(menu, 'journey:' + j.id, pad, 214 + i * 92, W - pad * 2, 82, `${j.name}  ·  ${j.stops}`, { on: !!(cur && cur.id === j.id), small: true }));
    g.fillStyle = MUTED; g.font = '400 24px Inter, system-ui, sans-serif';
    wrap(g, 'Routes connect named stops with simple arcs. Land, sea and uncertain legs keep their usual line styles.', pad, 214 + list.length * 92 + 28, W - pad * 2, 30, 2);
    S.stateSig = sig(api.state());
    menu.tex.needsUpdate = true; menu.mesh.visible = true;
  }
  function drawInfo() {
    if (journeyNow()) { drawJourney(); return; }
    const loc = S.loc; if (!loc) { info.mesh.visible = false; return; }
    const g = frame(info), W = info.pxW, pad = 60;
    button(info, 'close', W - 150, 34, 110, 92, '✕');
    g.fillStyle = GOLD; g.font = '600 64px Cinzel, "Cormorant Garamond", Georgia, serif'; g.textBaseline = 'alphabetic';
    let y = wrap(g, loc.name, pad, 112, W - pad * 2 - 130, 74, 2) + 6;
    g.font = '500 30px Inter, system-ui, sans-serif'; let x = pad;
    for (const e of loc.eras || []) { const t = api.eraLabel(e), w = g.measureText(t).width + 34; if (x + w > W - pad) break; roundRect(g, x, y - 4, w, 48, 24); g.fillStyle = 'rgba(232,188,101,0.16)'; g.fill(); g.fillStyle = GOLD_HI; g.fillText(t, x + 17, y + 31); x += w + 12; }
    y += 82;
    if (loc.conf && loc.conf.level === 'low') { g.fillStyle = MUTED; g.font = 'italic 500 30px Inter, system-ui, sans-serif'; y = wrap(g, 'Location uncertain — the marker shows a traditional or proposed identification.', pad, y, W - pad * 2, 40, 2) + 8; }
    g.fillStyle = PARCH; g.font = '400 36px Inter, system-ui, sans-serif';
    y = wrap(g, loc.description || '', pad, y, W - pad * 2, 50, 7) + 18;
    g.strokeStyle = 'rgba(232,188,101,0.35)'; g.lineWidth = 2; g.beginPath(); g.moveTo(pad, y); g.lineTo(W - pad, y); g.stroke(); y += 58;
    g.fillStyle = GOLD; g.font = '600 32px Inter, system-ui, sans-serif'; g.fillText('VERSES (KJV)', pad, y); y += 54;
    const qs = loc.quotes || (loc.verses || []).map((v) => ({ ref: v, snippet: '' }));
    const nb = (S.nearby || []).map((id) => o.markers.find((m) => m.loc.id === id)).filter(Boolean);
    const bottom = info.pxH - (nb.length ? 300 : 190);
    for (const q of qs) {
      if (y > bottom - 60) break;
      g.fillStyle = GOLD_HI; g.font = '600 36px Inter, system-ui, sans-serif'; g.fillText(q.ref, pad, y); y += 46;
      if (q.snippet) { g.fillStyle = '#C9C1AE'; g.font = 'italic 400 33px "Crimson Pro", Georgia, serif'; y = wrap(g, '“' + q.snippet + '”', pad + 20, y, W - pad * 2 - 20, 42, y > bottom - 120 ? 1 : 2) + 14; }
      else y += 6;
    }
    if (nb.length) {   // places too close together to point at separately
      g.fillStyle = MUTED; g.font = '600 28px Inter, system-ui, sans-serif'; g.fillText('ALSO HERE', pad, info.pxH - 262);
      const bw = (W - pad * 2 - 230 - (nb.length - 1) * 14) / nb.length;
      nb.forEach((m, i) => button(info, 'near:' + m.loc.id, pad + 230 + i * (bw + 14), info.pxH - 300, bw, 80, m.loc.name.replace(/\s*\(.*\)$/, ''), { small: true }));
    }
    const ref = qs[0] && qs[0].ref, url = ref && api.scribeUrl(ref), queued = S.pendingScribe && S.pendingScribe.url === url;
    if (url) button(info, 'scribe', pad, info.pxH - 160, W - pad * 2, 96, queued ? `✓ ${ref} opens in Hive Scribe after VR` : `Read ${ref} in Hive Scribe (after VR)`, { on: queued, small: true });
    g.fillStyle = MUTED; g.font = '400 26px Inter, system-ui, sans-serif'; g.fillText('Scripture: King James Version (public domain) · Places: OpenBible.info (CC BY 4.0)', pad, info.pxH - 30);
    info.tex.needsUpdate = true; info.mesh.visible = true;
  }
  function drawMenu() {
    if (S.menuMode === 'journeys') { drawJourneyList(); return; }
    const st = api.state(), g = frame(menu), W = menu.pxW, pad = 48;
    g.fillStyle = GOLD; g.font = '600 52px Cinzel, Georgia, serif'; g.fillText('Scripture Atlas', pad, 96);
    g.fillStyle = MUTED; g.font = '500 30px Inter, system-ui, sans-serif'; g.fillText('VR', W - pad - 46, 92);
    const lab = (t, y) => { g.fillStyle = MUTED; g.font = '600 28px Inter, system-ui, sans-serif'; g.fillText(t, pad, y); };
    lab('ERA', 160);
    const eras = [{ id: 'all', label: 'All eras' }, ...st.eras.map((e) => ({ id: e.id, label: e.id === 'between' ? 'Between' : e.id === 'nt' ? 'New Test.' : e.label }))];
    const bw = (W - pad * 2 - 3 * 16) / 4;
    eras.forEach((e, i) => button(menu, 'era:' + e.id, pad + (i % 4) * (bw + 16), 180 + Math.floor(i / 4) * 100, bw, 84, e.label, { on: st.era === e.id, small: true }));
    lab('TIMELINE', 420);
    button(menu, 'year:-100', pad, 440, 230, 88, '◀ 100 yrs', { small: true });
    button(menu, 'year:100', W - pad - 230, 440, 230, 88, '100 yrs ▶', { small: true });
    g.fillStyle = PARCH; g.font = '600 38px Inter, system-ui, sans-serif'; g.textAlign = 'center'; g.fillText(st.year == null ? 'All eras' : st.yearLabel, W / 2, 497); g.textAlign = 'left';
    lab('KINGDOMS & EMPIRES', 590);
    button(menu, 'map:-1', pad, 610, 110, 88, '◀');
    button(menu, 'map:1', W - pad - 110, 610, 110, 88, '▶');
    g.fillStyle = st.layer ? GOLD_HI : MUTED; g.font = '600 32px Inter, system-ui, sans-serif'; g.textAlign = 'center';
    let ln = st.layerName ? `${st.layerName}` : 'No map shown'; while (g.measureText(ln).width > W - pad * 2 - 260 && ln.length > 4) ln = ln.slice(0, -2) + '…';
    g.fillText(ln, W / 2, 652); g.fillStyle = MUTED; g.font = '400 26px Inter, system-ui, sans-serif'; g.fillText(st.layerDate || '', W / 2, 688); g.textAlign = 'left';
    button(menu, 'map:toggle', pad, 714, W - pad * 2, 72, st.layer ? 'Hide kingdom map' : 'Show kingdom map', { small: true, on: !!st.layer });
    button(menu, 'journeys', pad, 798, W - pad * 2, 72, journeyNow() ? 'Journeys · ' + journeyNow().name : 'Journeys', { small: true, on: !!journeyNow() });
    lab(`GLOBE SIZE · ${(S.rT * 2).toFixed(1)} m`, 892);
    const gw = (W - pad * 2 - 3 * 16) / 4;
    button(menu, 'size:0.8', pad, 908, gw, 76, '−', { disabled: S.rT <= R_MIN + 1e-6 });
    button(menu, 'size:1.25', pad + gw + 16, 908, gw, 76, '+', { disabled: S.rT >= R_MAX - 1e-6 });
    button(menu, 'size:reset', pad + 2 * (gw + 16), 908, gw, 76, 'Reset', { small: true });
    button(menu, 'recenter', pad + 3 * (gw + 16), 908, gw, 76, 'Recenter', { small: true });
    button(menu, 'exit', pad, 1000, W - pad * 2, 88, 'Exit VR');
    S.stateSig = sig(st);
    menu.tex.needsUpdate = true; menu.mesh.visible = true;
  }
  const sig = (st) => [st.era, st.year, st.layer, S.rT.toFixed(2), S.menuMode, S.jPage, journeyNow() && journeyNow().id, S.hoverBtn && S.hoverBtn.p === menu ? S.hoverBtn.id : ''].join('|');
  function layoutPanels() {   // beside the user (not the globe), so a room-size globe never swallows them
    const y = Math.max(0.8, S.head0.y - 0.2);
    info.mesh.position.copy(S.head0).addScaledVector(S.fwd, 0.62).addScaledVector(S.right, 0.72); info.mesh.position.y = y + 0.02;
    menu.mesh.position.copy(S.head0).addScaledVector(S.fwd, 0.62).addScaledVector(S.right, -0.72); menu.mesh.position.y = y - 0.04;
  }
  function facePanels() {
    camera.getWorldPosition(headW);
    for (const p of [info, menu]) { if (!p.mesh.visible) continue; p.mesh.lookAt(headW); }
  }
  function press(id, src) {
    S.presses++; S.lastPress = id; pulse(src, 0.5, 30);
    const [k, v] = id.split(':');
    if (k === 'close') { api.closePanel(); return; }
    if (k === 'jclose') { closeJourneyVR(); return; }
    if (k === 'near') { const cur = S.loc && S.loc.id; S.nearby = [cur, ...S.nearby.filter((x) => x !== v)].filter(Boolean); api.select(v); return; }
    if (k === 'scribe') {
      const j = journeyNow(), st = j && j.stops[Math.max(0, j.step)];
      const ref = st ? st.ref : (S.loc.quotes ? S.loc.quotes[0].ref : S.loc.verses[0]), url = api.scribeUrl(ref);
      S.pendingScribe = S.pendingScribe && S.pendingScribe.url === url ? null : { url, ref }; drawInfo(); return;
    }
    if (k === 'journeys') { S.menuMode = 'journeys'; S.jPage = (journeyNow() && (api.journeys() || []).find((x) => x.id === journeyNow().id)?.testament === 'NT') ? 'nt' : 'ot'; drawMenu(); return; }
    if (k === 'jback') { S.menuMode = 'home'; drawMenu(); return; }
    if (k === 'jpage') { S.jPage = v; drawMenu(); return; }
    if (k === 'journey') { openJourneyVR(v); return; }
    if (k === 'jprev' || k === 'jnext') { const j = journeyNow(); if (!j) return; const n = Math.max(0, j.step) + (k === 'jnext' ? 1 : -1); if (n >= 0 && n < j.stops.length) goJourneyStep(n); return; }
    if (k === 'era') { api.setEra(v); }
    else if (k === 'year') { const st = api.state(); const y = st.year == null ? (+v < 0 ? 100 : -2100) : st.year; api.setYear(THREE.MathUtils.clamp(y + +v, -2100, 100)); }
    else if (k === 'map') {
      const st = api.state(), L = st.layers;
      if (v === 'toggle') { if (st.layer) { S.lastLayer = st.layer; api.setLayer(null); } else api.setLayer(S.lastLayer || L[L.length - 1].id); }
      else { const i = L.findIndex((l) => l.id === st.layer); const n = i < 0 ? (+v > 0 ? 0 : L.length - 1) : (i + +v + L.length) % L.length; api.setLayer(L[n].id); }
    }
    else if (k === 'size') setRadius(v === 'reset' ? R_DEF : S.rT * +v);
    else if (k === 'recenter') { S.r = S.rT = R_DEF; recenter(true); }
    else if (k === 'exit') { exit(); return; }
    drawMenu();
  }
  function pulse(src, v, ms) { try { const h = src && src.gamepad && src.gamepad.hapticActuators && src.gamepad.hapticActuators[0]; if (h && h.pulse) h.pulse(v, ms); } catch { /* no haptics */ } }

  // ---------- labels for the main places (CSS labels do not exist in VR) ----------
  const labelCache = new Map();
  function labelSprite(text) {
    let s = labelCache.get(text); if (s) return s;
    const c = document.createElement('canvas'), g = c.getContext('2d'), font = '600 44px Inter, system-ui, sans-serif'; g.font = font;
    const w = Math.ceil(g.measureText(text).width) + 40; c.width = w; c.height = 72; g.font = font;
    roundRect(g, 2, 2, w - 4, 68, 30); g.fillStyle = 'rgba(8,13,20,0.82)'; g.fill(); g.strokeStyle = 'rgba(232,188,101,0.7)'; g.lineWidth = 3; g.stroke();
    g.fillStyle = GOLD_HI; g.textBaseline = 'middle'; g.fillText(text, 20, 38);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
    s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false }));
    s.center.set(0.5, -0.4); s.userData.aspect = w / 72; s.renderOrder = 15; s.visible = false; world.add(s); labelCache.set(text, s);
    return s;
  }
  const stopGroup = new THREE.Group(); stopGroup.name = 'vr-journey-stops'; stopGroup.visible = false; world.add(stopGroup);
  const stopCache = new Map();
  function stopSprite(text, on, unc) {
    const key = text + (on ? '|on' : '') + (unc ? '|u' : '');
    let s = stopCache.get(key); if (s) return s;
    const c = document.createElement('canvas'); c.width = 96; c.height = 96; const g = c.getContext('2d');
    g.beginPath(); g.arc(48, 48, 40, 0, Math.PI * 2); g.fillStyle = on ? GOLD : 'rgba(8,13,20,0.88)'; g.fill();
    g.lineWidth = 6; g.strokeStyle = unc ? '#cfc4a8' : GOLD_HI; if (unc) g.setLineDash([8, 6]); g.stroke();
    g.fillStyle = on ? '#080D14' : GOLD_HI; g.font = '700 36px Inter, system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, 48, 50);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
    s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false }));
    s.renderOrder = 16; s.userData.stop = true; stopCache.set(key, s); return s;
  }
  function clearStops() { while (stopGroup.children.length) stopGroup.remove(stopGroup.children[0]); }
  function syncStops() {
    const j = journeyNow(); clearStops();
    if (!j || !S.on) { stopGroup.visible = false; return; }
    stopGroup.visible = true;
    const k = R / S.r, hgt = 0.028 * THREE.MathUtils.clamp(Math.sqrt(S.r / R_DEF), 0.85, 1.7);
    const step = Math.max(0, j.step);
    for (const mk of j.marks) {
      const on = mk.idx.includes(step), spr = stopSprite(mk.label, on, mk.unc).clone();
      const p = o.toVec(mk.lat, mk.lng, R + 2.4);
      spr.position.copy(p); spr.scale.setScalar(hgt * k * (on ? 1.25 : 1)); spr.visible = true;
      spr.userData.mark = mk; spr.userData.home = p.clone();
      stopGroup.add(spr);
    }
  }
  function faceJourneyStop() {
    const j = journeyNow(); if (!j) return;
    const st = j.stops[Math.max(0, j.step)] || j.stops[0]; if (st) faceLatLng(st.lat, st.lng);
  }
  function goJourneyStep(i) {
    api.goStep(i); S.jSig = ''; syncJourney(true);
  }
  function openJourneyVR(id) {
    api.startJourney(id); api.goStep(0); S.menuMode = 'home'; S.loc = null; S.nearby = [];
    syncJourney(true); drawMenu();
  }
  function closeJourneyVR() {
    api.endJourney(); S.menuMode = 'home'; S.jSig = ''; clearStops(); stopGroup.visible = false;
    S.loc = null; info.mesh.visible = false; recenter(true); drawMenu();
  }
  function syncJourney(face) {
    const j = journeyNow();
    const sigJ = j ? [j.id, j.step, j.marks.length, S.r.toFixed(3)].join('|') : '';
    if (sigJ === S.jSig && !face) return;
    S.jSig = sigJ;
    if (!j) { clearStops(); stopGroup.visible = false; if (!S.loc) info.mesh.visible = false; return; }
    if (j.step < 0) { api.goStep(0); return; }
    syncStops(); drawJourney();
    if (face) faceJourneyStop();
  }
  const RANKED = ['jerusalem', 'babylon', 'rome', 'sinai', 'nineveh', 'ur', 'athens', 'ephesus', 'galilee', 'bethlehem', 'damascus', 'antioch', 'corinth', 'nazareth'];
  const rankOf = (m) => (S.loc && S.loc.id === m.loc.id ? -2 : m.loc.id === S.hover ? -1 : RANKED.indexOf(m.loc.id));
  function updateLabels() {
    const k = R / S.r, hgt = 0.022 * THREE.MathUtils.clamp(Math.sqrt(S.r / R_DEF), 0.85, 1.7);   // ~2 cm tall at the start size, a bit taller on a big (farther) globe
    const want = new Map();
    for (const m of o.markers) {
      if (!m.group.visible) continue;
      const id = m.loc.id, isSel = S.loc && S.loc.id === id;
      if (RANKED.includes(id) || id === S.hover || isSel) want.set(id, m);
    }
    for (const [, s] of labelCache) s.visible = false;
    // the selected and pointed-at places first, then by rank; a label too close to one already shown is left out
    const order = [...want.values()].sort((x, y) => rankOf(x) - rankOf(y)), placed = [], sep = 2.5 * hgt * k;
    for (const m of order) {
      const id = m.loc.id, p = aimPoint(m, new V3());
      if (placed.some((q) => q.distanceTo(p) < sep)) continue; placed.push(p);
      const s = labelSprite(m.loc.name.replace(/\s*\(.*\)$/, ''));
      s.position.copy(p); tmp.copy(p).normalize(); s.position.addScaledVector(tmp, 1.2);
      const big = id === S.hover || (S.loc && S.loc.id === id) ? 1.35 : 1;
      s.scale.set(hgt * k * s.userData.aspect * big, hgt * k * big, 1); s.visible = true;
    }
  }

  // ---------- inputs: hands first, controllers too ----------
  const lineGeo = new THREE.BufferGeometry().setFromPoints([new V3(0, 0, 0), new V3(0, 0, -1)]);
  const dotGeo = new THREE.SphereGeometry(1, 12, 8), jointGeo = new THREE.SphereGeometry(0.0075, 8, 6);
  const jointMat = new THREE.MeshBasicMaterial({ color: 0xF5E3B7, transparent: true, opacity: 0.75 });
  const inputs = [0, 1].map((i) => {
    const ctrl = xr.getController(i), grip = xr.getControllerGrip(i), hand = xr.getHand(i);
    const line = new THREE.Line(lineGeo, new THREE.LineBasicMaterial({ color: 0xE8BC65, transparent: true, opacity: 0.8 }));
    line.name = 'ray'; line.scale.z = 2; ctrl.add(line);
    const dot = new THREE.Mesh(dotGeo, new THREE.MeshBasicMaterial({ color: 0xF5E3B7, depthTest: false, transparent: true })); dot.renderOrder = 30; dot.visible = false; rig.add(dot);
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.018, 0.11, 12).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x2a3a4d }));
    body.position.z = 0.03; grip.add(body);
    rig.add(ctrl, grip, hand);
    const st = { i, ctrl, grip, hand, line, dot, body, src: null, mode: null, t0: 0, p0: new V3(), anchor: new V3(), moved: 0, hit: null };
    ctrl.addEventListener('connected', (e) => { st.src = e.data; body.visible = !e.data.hand; });
    ctrl.addEventListener('disconnected', () => { st.src = null; st.mode = null; dot.visible = false; });
    ctrl.addEventListener('selectstart', () => begin(st, false));
    ctrl.addEventListener('selectend', () => end(st, false));
    ctrl.addEventListener('squeezestart', () => begin(st, true));
    ctrl.addEventListener('squeezeend', () => end(st, true));
    return st;
  });
  const gRay = new THREE.Ray();
  function rayFrom(st) {   // sets the panel ray (metres, in ray.ray) and returns the same ray in globe space
    st.ctrl.updateWorldMatrix(true, false); ray.ray.origin.setFromMatrixPosition(st.ctrl.matrixWorld); ray.ray.direction.set(0, 0, -1).transformDirection(st.ctrl.matrixWorld);
    return gRay.copy(ray.ray).applyMatrix4(worldInv);
  }
  function sphereHit(r, out) {   // where the ray meets the globe, or the nearest point of the globe to the ray
    if (r.intersectSphere(sphere, out)) return true;
    r.closestPointToPoint(sphere.center, out); out.setLength(R); return false;
  }
  function uiHit(r) {
    let best = null;
    for (const p of [info, menu]) {
      if (!p.mesh.visible) continue;
      const h = ray.intersectObject(p.mesh, false)[0]; if (!h || (best && best.distance < h.distance)) continue;
      const px = h.uv.x * p.pxW, py = (1 - h.uv.y) * p.pxH;
      const b = p.buttons.find((b) => px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h);
      best = { p, b, distance: h.distance, point: h.point };
    }
    return best;
  }
  const mp = new V3(), toM = new V3();
  // where a pin is aimed at, in globe space: its light at the normal VR pin size (steady while pins grow when selected)
  function aimPoint(m, out) { return out.copy(m.home).addScaledVector(tmp2.copy(m.home).normalize(), STEM * pinScale()); }
  const prominence = (m) => (m.minor ? 0 : 1e5) + (m.loc.mentions || 0);
  function stopHit(r) {
    if (!stopGroup.visible) return null;
    const near = [];
    for (const spr of stopGroup.children) {
      const mp2 = spr.position.clone(); toM.copy(mp2).sub(r.origin); const d = toM.length(); if (d < 1e-6) continue;
      const a = Math.acos(THREE.MathUtils.clamp(toM.dot(r.direction) / d, -1, 1));
      if (a < 0.045) near.push({ spr, a, distance: d, point: mp2, mark: spr.userData.mark });
    }
    if (!near.length) return null;
    near.sort((x, y) => x.a - y.a);
    const best = near[0];
    const s = new V3(); if (r.intersectSphere(sphere, s) && s.distanceTo(r.origin) < best.distance - R * 0.08) return null;
    return best;
  }
  function markerHit(r) {   // the visible marker nearest the ray, within ~2.3 degrees (forgiving for hand rays);
    const near = [];        // pins closer together than the hand can tell apart go to the better-known place
    for (const m of o.markers) {
      if (!m.group.visible) continue;
      aimPoint(m, mp); toM.copy(mp).sub(r.origin); const d = toM.length(); if (d < 1e-6) continue;
      const a = Math.acos(THREE.MathUtils.clamp(toM.dot(r.direction) / d, -1, 1));
      if (a < 0.04) near.push({ m, a, distance: d, point: mp.clone() });
    }
    if (!near.length) return null;
    const amin = Math.min(...near.map((n) => n.a));
    let best = null; for (const n of near) if (n.a <= amin + 0.006 && (!best || prominence(n.m) > prominence(best.m))) best = n;
    best.others = near.filter((n) => n !== best && n.a <= amin + 0.02).sort((x, y) => x.a - y.a).slice(0, 3).map((n) => n.m.loc.id);
    if (best) {   // hidden behind the globe?
      const s = new V3(); if (r.intersectSphere(sphere, s) && s.distanceTo(r.origin) < best.distance - R * 0.08) return null;
    }
    return best;
  }
  function begin(st, squeeze) {
    if (!S.on) return;
    const r = rayFrom(st);
    if (!squeeze) { const u = uiHit(r); if (u) { st.mode = 'ui'; if (u.b) press(u.b.id, st.src); return; } }
    st.mode = squeeze ? 'grab' : 'pending'; st.t0 = performance.now(); st.p0.copy(st.ctrl.position); st.moved = 0;
    sphereHit(r, st.anchor); st.downStop = stopHit(r); st.downMarker = st.downStop ? null : markerHit(r);
    if (squeeze) pulse(st.src, 0.25, 20);
    startTwoHand();
  }
  function end(st, squeeze) {
    if (!S.on) return;
    const wasPending = st.mode === 'pending' || (st.mode === 'grab' && !squeeze && st.moved < 0.015);
    if (squeeze && st.mode !== 'grab') return;
    st.mode = null; two = null;
    if (wasPending) {
      const rayNow = rayFrom(st), sh = stopHit(rayNow) || st.downStop;
      if (sh && sh.mark) {
        const j = journeyNow(), idx = sh.mark.idx, cur = j ? idx.indexOf(Math.max(0, j.step)) : -1;
        goJourneyStep(idx[(cur + 1) % idx.length]); pulse(st.src, 0.6, 40); return;
      }
      const h = markerHit(rayNow) || st.downMarker;
      if (h) {
        const j = journeyNow();
        if (j) {
          const hits = j.stops.map((s, i) => s.place === h.m.loc.id ? i : -1).filter((i) => i >= 0);
          if (hits.length) { const cur = hits.indexOf(Math.max(0, j.step)); goJourneyStep(hits[(cur + 1) % hits.length]); pulse(st.src, 0.6, 40); return; }
        }
        S.nearby = h.others || []; api.select(h.m.loc.id); pulse(st.src, 0.6, 40);
      }
    }
  }
  let two = null;
  function startTwoHand() {
    const g = inputs.filter((s) => s.mode === 'grab' || s.mode === 'pending');
    if (g.length === 2) { two = { d0: Math.max(0.05, g[0].ctrl.position.distanceTo(g[1].ctrl.position)), r0: S.r }; g.forEach((s) => { s.mode = 'grab'; }); }
  }
  function updateInputs(dt) {
    let hoverM = null, hoverB = null;
    for (const st of inputs) {
      const vis = !!st.src; st.line.visible = vis; if (!vis) { st.dot.visible = false; continue; }
      const r = rayFrom(st), k = R / S.r;
      if (st.mode === 'pending') { st.moved = Math.max(st.moved, st.ctrl.position.distanceTo(st.p0)); if (st.moved > 0.02) st.mode = 'grab'; }
      if (st.mode === 'grab' && !two) {
        const p1 = new V3(); sphereHit(r, p1);
        const a = st.anchor.clone().normalize(), b = p1.normalize();
        if (a.angleTo(b) > 1e-4) { qd.setFromUnitVectors(a, b); spin(qd); }
        st.moved = Math.max(st.moved, st.ctrl.position.distanceTo(st.p0));
      }
      // thumbstick (controllers): left / right spins the globe, up / down resizes it
      const gp = st.src.gamepad; if (gp && gp.axes && gp.axes.length >= 4 && !st.src.hand) {
        const ax = gp.axes[2], ay = gp.axes[3];
        if (Math.abs(ax) > 0.2) { qd.setFromAxisAngle(Y, ax * dt * 1.6); spin(qd); }
        if (Math.abs(ay) > 0.25) setRadius(S.rT * Math.exp(-ay * dt * 0.9));
      }
      // what the ray points at: panel button > marker > globe
      const u = uiHit(r); let len = 3, hitP = null;   // len in metres; hitP in metres
      if (u) { len = u.distance; hitP = u.point.clone(); if (u.b) hoverB = { p: u.p, id: u.b.id }; }
      else {
        const sh = st.mode == null || st.mode === 'pending' ? stopHit(r) : null;
        const m = !sh && (st.mode == null || st.mode === 'pending') ? markerHit(r) : null;
        if (sh) { hoverM = hoverM || ('stop:' + sh.mark.label); len = sh.distance / k; hitP = toMetres(sh.point.clone()); }
        else if (m) { hoverM = hoverM || m.m.loc.id; len = m.distance / k; hitP = toMetres(m.point.clone()); }
        else { const s = new V3(); if (r.intersectSphere(sphere, s)) { len = s.distanceTo(r.origin) / k; hitP = toMetres(s); } }
      }
      st.line.scale.z = len;
      if (hitP) { st.dot.visible = true; st.dot.position.copy(hitP); st.dot.scale.setScalar(0.006); } else st.dot.visible = false;
      st.line.material.color.set(st.mode === 'grab' ? 0x4fc1b5 : hoverM || hoverB ? 0xF5E3B7 : 0xE8BC65);
      // hands: draw the joints as small spheres (no downloaded hand models)
      if (st.src.hand && st.hand.joints) for (const j of Object.values(st.hand.joints)) if (!j.userData.vis) { j.add(new THREE.Mesh(jointGeo, jointMat)); j.userData.vis = true; }
    }
    if (two) {
      const g = inputs.filter((s) => s.mode === 'grab');
      if (g.length === 2) setRadius(two.r0 * g[0].ctrl.position.distanceTo(g[1].ctrl.position) / two.d0); else two = null;
    }
    if (hoverM !== S.hover) { S.hover = hoverM; api.setHover(hoverM); }
    const hb = hoverB ? hoverB.p.mesh.name + hoverB.id : '', ob = S.hoverBtn ? S.hoverBtn.p.mesh.name + S.hoverBtn.id : '';
    if (hb !== ob) { const old = S.hoverBtn; S.hoverBtn = hoverB; if ((old && old.p === info) || (hoverB && hoverB.p === info)) drawInfo(); if ((old && old.p === menu) || (hoverB && hoverB.p === menu)) drawMenu(); }
  }

  // ---------- session ----------
  async function enter() {
    if (S.session || !navigator.xr) return;
    const session = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'] });
    S.saved = { pos: camera.position.clone(), quat: camera.quaternion.clone(), near: camera.near, far: camera.far, ctrl: controls.enabled };
    camera.clearViewOffset(); controls.enabled = false;
    camera.position.set(0, 1.6, 0); camera.quaternion.identity(); camera.near = 0.02; camera.far = 250; camera.updateProjectionMatrix();
    rig.add(camera); rig.visible = true;
    if (o.stars) { S.starParent = o.stars.parent; rig.add(o.stars); o.stars.scale.setScalar(0.012); }   // stars stay put around the user (20-40 m) while the globe turns
    protoAdd.apply(world, scene.children.filter((x) => x !== rig && x !== world));
    S.session = session; S.on = true; S.frames = 0; S.r = S.rT = R_DEF; S.pendingScribe = null; S.menuMode = 'home'; S.jSig = '';
    session.addEventListener('end', onEnd);
    xr.setReferenceSpaceType('local-floor');
    await xr.setSession(session);
    try { if (session.supportedFrameRates && [...session.supportedFrameRates].includes(72) && session.updateTargetFrameRate) session.updateTargetFrameRate(72).catch(() => {}); } catch { /* optional */ }
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    S.loc = api.selectedLoc(); recenter(true); drawMenu(); drawInfo();
    api.onEnter && api.onEnter();
    if (journeyNow()) { S.loc = null; syncJourney(true); }
    o.button && o.button.setAttribute('aria-pressed', 'true');
  }
  function exit() { if (S.session) S.session.end().catch(() => onEnd()); }
  function onEnd() {
    if (!S.on) return;
    S.on = false; S.session = null; rig.visible = false;
    for (const st of inputs) { st.mode = null; st.dot.visible = false; }
    two = null; S.hover = null; api.setHover(null);
    for (const [, s] of labelCache) s.visible = false;
    clearStops(); stopGroup.visible = false; S.menuMode = 'home'; S.jSig = '';
    info.mesh.visible = false; menu.mesh.visible = false;
    if (o.stars) { (S.starParent || scene).add(o.stars); o.stars.scale.setScalar(1); }
    protoAdd.apply(scene, world.children.filter((x) => x !== stopGroup && !(x.isSprite && [...labelCache.values()].includes(x))));
    world.position.set(0, 0, 0); world.quaternion.identity(); world.scale.setScalar(1); world.updateMatrixWorld(true); worldInv.identity();
    rig.remove(camera);
    const sv = S.saved; if (sv) { camera.position.copy(sv.pos); camera.quaternion.copy(sv.quat); camera.near = sv.near; camera.far = sv.far; controls.enabled = sv.ctrl; }
    camera.scale.set(1, 1, 1); camera.updateProjectionMatrix(); camera.updateMatrixWorld(true); controls.update();
    o.button && o.button.setAttribute('aria-pressed', 'false');
    api.onExit && api.onExit();
    const p = S.pendingScribe; S.pendingScribe = null;
    if (p) setTimeout(() => api.openReader(p.url, p.ref), 250);   // the Hive Scribe link chosen in VR opens now
  }

  // ---------- per-frame (called from the app's frame loop while presenting) ----------
  let lastT = 0;
  function update(t) {
    if (!S.on) return;
    const dt = lastT ? Math.min(0.1, t - lastT) : 0.016; lastT = t;
    S.frames++;
    if (Math.abs(S.rT - S.r) > 1e-5) applyRadius(Math.abs(S.rT - S.r) < 0.002 ? S.rT : S.r + (S.rT - S.r) * (1 - Math.exp(-dt * 9)));
    if (S.frames === 3) recenter(true);   // the real head pose is known after the first frames
    updateInputs(dt);
    const st = api.state(); if (sig(st) !== S.stateSig) drawMenu();
    syncJourney(false);
    facePanels(); updateLabels();
    if (stopGroup.visible) { const k = R / S.r, hgt = 0.028 * THREE.MathUtils.clamp(Math.sqrt(S.r / R_DEF), 0.85, 1.7); for (const spr of stopGroup.children) spr.scale.setScalar(hgt * k * (spr.userData.mark && journeyNow() && spr.userData.mark.idx.includes(Math.max(0, journeyNow().step)) ? 1.25 : 1)); }
  }
  function showPlace(loc) { S.loc = loc || null; if (!loc) S.nearby = []; if (S.on) { if (journeyNow() && loc) { /* place select ends the journey in 2D; keep the card in sync */ } drawInfo(); } }

  // ---------- Enter VR button: shown only where immersive-vr is supported ----------
  async function initButton(btn) {
    o.button = btn;
    if (!btn || !navigator.xr || !navigator.xr.isSessionSupported) return false;
    let ok = false; try { ok = await navigator.xr.isSessionSupported('immersive-vr'); } catch { ok = false; }
    if (!ok) return false;
    btn.hidden = false;
    btn.addEventListener('click', () => { if (S.session) exit(); else enter().catch((e) => { console.warn('VR could not start', e); api.toast && api.toast('VR could not start: ' + (e && e.message || e)); }); });
    return true;
  }

  return {
    rig, world, enter, exit, update, showPlace, initButton, recenter, setRadius, pinScale,
    limits: { R_MIN, R_MAX, R_DEF },
    toGlobe: (v) => toGlobe(v),
    headGlobe: (out) => toGlobe(camera.getWorldPosition(out)),
    get presenting() { return S.on; },
    get session() { return S.session; },
    debug: () => ({ on: S.on, r: S.r, rTarget: S.rT, headGap: Math.hypot(S.C.x - camera.position.x, S.C.z - camera.position.z) - S.r, pinMetres: STEM * pinScale() * S.r / R, nearby: [...S.nearby], C: S.C.toArray(), globeScale: R / S.r, hover: S.hover, loc: S.loc && S.loc.id, pendingScribe: S.pendingScribe, presses: S.presses, lastPress: S.lastPress,
      menuVisible: menu.mesh.visible, infoVisible: info.mesh.visible, labels: [...labelCache].filter(([, s]) => s.visible).map(([t]) => t),
      menuMode: S.menuMode, journey: journeyNow() && { id: journeyNow().id, step: journeyNow().step, stops: journeyNow().stops.length, marks: stopGroup.children.length },
      cam: camera.position.toArray(),
      calls: renderer.info.render.calls, triangles: renderer.info.render.triangles,
      inputs: inputs.map((s) => ({ connected: !!s.src, hand: !!(s.src && s.src.hand), mode: s.mode })), markersVisible: o.markers.filter((m) => m.group.visible).length }),
    press: (id) => press(id, null),
    // test helper: where a marker or a panel button is, in the viewer's reference space (metres), for emulated input
    targetLocal(kind, id) {
      let w = null;
      if (kind === 'marker') { const m = o.markers.find((x) => x.loc.id === id); if (!m) return null; w = toMetres(aimPoint(m, new V3())); }   // metres
      else if (kind === 'stop') { const spr = stopGroup.children.find((s) => s.userData.mark && s.userData.mark.idx.map(String).includes(String(id))); if (!spr) return null; w = toMetres(spr.position.clone()); }
      else { const p = kind === 'info' ? info : menu, b = p.buttons.find((x) => x.id === id); if (!b) return null; p.mesh.updateWorldMatrix(true, false); w = new V3(((b.x + b.w / 2) / p.pxW - 0.5) * p.w, (0.5 - (b.y + b.h / 2) / p.pxH) * p.h, 0).applyMatrix4(p.mesh.matrixWorld); }
      return w.toArray();
    },
    get rigQuat() { return S.Q.toArray(); },
    debugPick(i = 1) { const st = inputs[i]; if (!st || !st.src) return null; const h = markerHit(rayFrom(st)); return h && { id: h.m.loc.id, others: h.others }; },
    panels: { info, menu },
  };
}
