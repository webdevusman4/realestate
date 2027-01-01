// node check_sees.mjs SET [HOW_MANY]   Leaving out the rooms that cannot be seen must not change the picture: random places and directions, drawn with and without it. About 40 seconds.
import { createRequire } from 'node:module'; import { ARGS, enginePage } from './engine_page.mjs'; const { chromium } = createRequire('/opt/')('playwright');
const [set, many = '60'] = process.argv.slice(2), b = await chromium.launch({ args: ARGS }), { page: p, close } = await enginePage(b, { width: 320, height: 200 });
const r = await p.evaluate(async ([set, many]) => {
  const w = await self.open3d(set, { keep: true, level: 3 }); w.size(); const S = w.S, f = S.floor, sees = S.sees, W = w.canvas.width, H = w.canvas.height, bad = []; let seed = 5, worst = 0, t0 = 0, t1 = 0; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, spots = []; for (let i = 0; i < f.free.length; i++) if (f.free[i] >= 44) spots.push(i);
  const shot = () => { w.asked = 0; for (const m of S.mirrors) { m.seen = true; m.asked = true; m.q = null; } const g = w.gl, real = g.getQueryParameter; g.getQueryParameter = () => false; w.draw(); g.getQueryParameter = real; const px = new Uint8Array(W * H * 4); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, px); return px; };
  const differ = (a, c) => {                                          // dots that differ together with a neighbour on two sides: a hairline one dot wide (rounding where two walls meet) is no missing room
    const o = new Uint8Array(W * H); let n = 0; for (let i = 0; i < o.length; i++) { const q = i * 4; o[i] = Math.abs(a[q] - c[q]) + Math.abs(a[q + 1] - c[q + 1]) + Math.abs(a[q + 2] - c[q + 2]) > 24 ? 1 : 0; }
    for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) { const i = y * W + x; if (o[i] && (o[i - 1] || o[i + 1]) && (o[i - W] || o[i + W])) n++; } return n;
  };
  for (let k = 0; k < many; k++) {
    const i = spots[Math.floor(rnd() * spots.length)], x = (f.x0 + (i % f.nx) * f.step) * 0.3048, y = -(f.y0 + Math.floor(i / f.nx) * f.step) * 0.3048, h = rnd() * 360, v = -20 + rnd() * 30; w.place(x, y, h, v); S.sees = sees; const a = shot(); t0 += w.tri; S.sees = null; const c = shot(); t1 += w.tri; const n = differ(a, c); worst = Math.max(worst, n); const miss = []; if (n > W * H * 0.0005) for (let r = 0; r < S.rooms.length + 1; r++) if (!sees[w.room].includes(r)) { const own = sees[w.room]; S.sees = { ...sees, [w.room]: [...own, r] }; const d = shot(); const m = differ(d, c); if (m < n) miss.push(`${S.rooms[r]?.id || r} (${n - m})`); }
    if (n > W * H * 0.0005) bad.push(`${S.rooms[w.room]?.id} x ${(x / 0.3048).toFixed(1)} y ${(-y / 0.3048).toFixed(1)} h ${h.toFixed(0)} p ${v.toFixed(0)}: ${n} dots, left out: ${miss.join(', ')}`);
  }
  return { bad, worst, all: W * H, share: t0 / t1, many };
}, [set, +many]);
console.log(`${r.many} places, triangles drawn: ${(r.share * 100).toFixed(0)} % of all, largest difference ${r.worst} of ${r.all} dots`); for (const t of r.bad.slice(0, 12)) console.log('  ', t); console.log(r.bad.length ? 'SEES WRONG' : 'SEES OK'); await b.close(); close(); process.exit(r.bad.length ? 1 : 0);
