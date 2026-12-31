// Flat regional map readability: fan overlapping pins apart and keep every shown pin labelled.
// Geographic coordinates stay in the place data; this only nudges the drawn marker on the flat map.

export function separateFlatMarkers(items, minPx, maxPx) {
  for (const it of items) { it.x = it.ox; it.y = it.oy; }
  for (let n = 0; n < 10; n++) {
    let moved = false;
    for (let i = 0; i < items.length; i++) {
      for (let j = i + 1; j < items.length; j++) {
        const a = items[i], b = items[j];
        let dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
        if (d < 0.01) { dx = (i % 2 ? 1 : -1); dy = (j % 2 ? 0.4 : -0.4); d = Math.hypot(dx, dy); }
        if (d >= minPx) continue;
        const push = (minPx - d) / 2, ux = dx / d, uy = dy / d;
        a.x -= ux * push; a.y -= uy * push;
        b.x += ux * push; b.y += uy * push;
        moved = true;
      }
    }
    if (!moved) break;
  }
  for (const it of items) {
    let dx = it.x - it.ox, dy = it.y - it.oy, d = Math.hypot(dx, dy);
    if (d > maxPx) { dx *= maxPx / d; dy *= maxPx / d; it.x = it.ox + dx; it.y = it.oy + dy; }
    it.dx = it.x - it.ox; it.dy = it.y - it.oy;
  }
  return items;
}

export function labelSlots(w, h, sel) {
  const lift = sel ? 42 : 36;
  return [
    { cls: 'pos-above', dx: 0, dy: -lift, bw: w, bh: h },
    { cls: 'pos-below', dx: 0, dy: lift - 6, bw: w, bh: h },
    { cls: 'pos-right', dx: w / 2 + 22, dy: -4, bw: w, bh: h },
    { cls: 'pos-left', dx: -(w / 2 + 22), dy: -4, bw: w, bh: h },
  ];
}
