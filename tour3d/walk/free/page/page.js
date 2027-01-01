// Buttons, map and joysticks around walk3d.js. Nothing heavy is loaded before "Start walking" is pressed; then only the set that is open.
{
  const FT = 0.3048, $ = (id) => document.getElementById(id), stage = $('stage');
  const el = (tag, props, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
  const APARTMENT = "Artist's impression. Room sizes follow the printed floor plan. Furniture, colours, bathrooms and finishes show how the apartment can look and may differ.";
  const ROOF = "Artist's impression. There is no drawing of the roof yet: the layout, sizes and equipment are a first suggestion and may change.";
  // Names and sizes are the ones on the website, taken from the printed floor plans.
  const SETS = {
    'type-a': { name: 'Type A', about: 'Three bedrooms, a drawing room, lounge, kitchen, four baths and a terrace.', note: APARTMENT, rooms: { living: ['Kitchen and dining', "16'-5\" wide"], lounge: ['Lounge', "10' wide"], drawing: ['Drawing room', "14' × 14'"], bed1: ['Bedroom 1', "11'-6\" × 13'-4\""], bed2: ['Bedroom 2', "11'-6\" × 13'-4\""], bed3: ['Bedroom 3', "11'-6\" × 13'-4\""], bath1: ['Bath 1', "8' × 5'"], bath2: ['Bath 2', "8' × 5'"], bath3: ['Bath 3', "8' × 5'"], bath4: ['Bath 4', "5'-6\" × 7'"], balcony: ['Balcony', "8' × 3'"], terrace: ['Terrace', "9' × 11'-11\""] } },
    'type-b': { name: 'Type B', about: 'Two bedrooms, a drawing room, lounge, kitchen, three baths and a terrace.', note: APARTMENT, rooms: { living: ['Kitchen and dining', "16'-5\" × 11'-6\""], lounge: ['Lounge', ''], drawing: ['Drawing room', "12'-6\" × 14'"], bed1: ['Bedroom 1', "11'-6\" × 16'"], bed2: ['Bedroom 2', "11'-6\" × 16'"], bath1: ['Bath 1', ''], bath2: ['Bath 2', ''], bath3: ['Bath 3', ''], terrace: ['Terrace', "8'-7\" × 4'-1\""] } },
    'type-c': { name: 'Type C', about: 'One bedroom, a drawing room, lounge, kitchen, two baths and a terrace.', note: APARTMENT, rooms: { living: ['Kitchen, dining and TV lounge', "15' × 11'-6\""], lounge: ['Lounge', ''], drawing: ['Drawing room', "12'-4\" × 13'-6\""], bed: ['Bedroom', "11'-6\" × 16'"], bath1: ['Bath 1', ''], bath2: ['Bath 2', "7' × 7'"], terrace: ['Terrace', "5' × 5'-6\""] } },
    rooftop: { name: 'Rooftop', about: "Garden, padel court, jogging track and children's play area on top of the two connected towers.", note: ROOF, speed: 1.35, rest: 'Rooftop', rooms: { garden: ['Rooftop garden', ''], padel: ['Padel court', '10 × 20 m'], track: ['Jogging track', ''], play: ["Children's play area", ''] } },
  };
  let files = {}, key = '', walk = null, busy = false, turn = 0;
  const small = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700, SKIP = small ? /\/(light|sky)\.webp$/ : /\/(light|sky)-s\.webp$/;
  const bytes = (k) => Object.entries(files).reduce((t, [u, n]) => t + ((u.startsWith(`media/${k}/`) || u.startsWith('media/common/')) && !SKIP.test(u) && !u.endsWith('still.webp') ? n : 0), 0);

  // ------------------------------------------------ choosing
  function choose(k) {
    key = k; const s = SETS[k]; for (const b of $('sets').children) b.setAttribute('aria-pressed', String(b.dataset.key === k));
    $('still').src = `media/${k}/still.webp`; $('still').alt = `${s.name}, furnished`; $('about').textContent = s.about; $('note').textContent = s.note; $('size').textContent = `${Math.max(1, Math.round(bytes(k) / 1e6))} MB`;
  }
  const show = (v) => { stage.dataset.view = v; $('start').hidden = v === 'walk'; $('walk').hidden = v !== 'walk'; $('go').hidden = v === 'load'; $('load').hidden = v !== 'load'; };
  function trouble(text) { walk?.destroy(); walk = null; busy = false; show('start'); $('about').textContent = text; }

  async function start() {
    if (busy) return; busy = true; const me = ++turn, s = SETS[key]; show('load'); $('bar').style.transform = 'scaleX(0)'; $('loadtext').textContent = 'Loading the rooms';
    try {
      walk?.destroy(); walk = new Walk3D(stage, { base: `media/${key}/`, common: 'media/common/', sizes: files, small, speed: s.speed, ...self.WALK_OPTIONS });
      await walk.load((p) => { $('bar').style.transform = `scaleX(${p})`; if (p >= 0.97) $('loadtext').textContent = 'Getting the rooms ready'; });
    } catch (e) { console.error(e); if (me === turn) trouble(/webgl/i.test(e.message) ? 'This browser cannot show the free walk. Please try it in a current Chrome, Edge, Safari or Firefox.' : 'The rooms could not be loaded. Please check the connection and press the button again.'); return; }
    if (me !== turn) return; busy = false; drawMap(); show('walk'); walk.on_('room', where).on_('move', person).on_('lost', lost);
    walk.room = -2; walk.where(); walk.start(); hint(true); if (!small) walk.canvas.focus?.(); holdCanvas(walk.canvas);
  }
  /** phones take the picture away while another app is open and give it back afterwards: then the walk goes on where it was. Only if nothing comes back (about 6 seconds in view) one has to start again */
  function lost() { const w = walk; let n = 0; const wait = () => { if (walk !== w || !w.dead) return; if (++n > 360) trouble('The picture was stopped by the browser. Please start again.'); else requestAnimationFrame(wait); }; wait(); }
  function leave() { turn++; if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); openMap(false); walk?.destroy(); walk = null; show('start'); $('go').focus(); }

  // ------------------------------------------------ where am I
  const nameOf = (r) => (r && SETS[key].rooms[r.id]) || null;
  function where(r) { const n = nameOf(r) || (SETS[key].rest && [SETS[key].rest, '']); if (!n) return; const [b, s] = $('where').children; b.textContent = n[0]; s.textContent = n[1]; }
  let lx = 0, ly = 0, gait = 0;
  /** the little person on the map: stands where the visitor is, the light cone shows the direction of the view. No line behind */
  function person(c) {
    const m = walk.S.map, x = (c.x / FT - m.x0) * m.k / m.w, y = (-c.y / FT - m.y0) * m.k / m.h; $('me').style.transform = `translate(${x * $('plan').clientWidth}px,${y * $('plan').clientHeight}px)`; $('eye').setAttribute('transform', `rotate(${c.h})`);
    const d = Math.hypot(c.x - lx, c.y - ly); lx = c.x; ly = c.y; if (d > 0.5) return; gait = d > 1e-4 ? gait + d * 5 : 0; const a = Math.sin(gait) * 4; $('leg1').setAttribute('d', `M-4-20V${-1 - Math.max(0, a)}`); $('leg2').setAttribute('d', `M4-20V${-1 - Math.max(0, -a)}`);
  }
  function drawMap() {
    const m = walk.S.map; $('mapimg').src = `media/${key}/map.webp`; $('mapimg').width = m.w; $('mapimg').height = m.h; $('map').style.setProperty('--wh', m.w / m.h);
    const big = {}; walk.S.rooms.forEach((r) => { if (!big[r.id] || r.w * r.h > big[r.id].w * big[r.id].h) big[r.id] = r; });
    const rooms = Object.values(big).filter((r) => nameOf(r)), button = (r) => { const [n, size] = nameOf(r); return el('button', { type: 'button', onclick: () => go(r) }, n, ...(size ? [el('small', { textContent: size })] : [])); };
    $('labels').replaceChildren(...rooms.map((r) => { const b = button(r), [x, y] = r.at || [r.x + r.w / 2, r.y + r.h / 2]; b.style.left = `${(x - m.x0) * m.k / m.w * 100}%`; b.style.top = `${(y - m.y0) * m.k / m.h * 100}%`; return b; }));
    $('list').replaceChildren(...Object.keys(SETS[key].rooms).map((id) => rooms.find((r) => r.id === id)).filter(Boolean).map(button));
  }
  /** jump to a room from the large map: to the place where one sees most of it */
  function go(r) { const q = r.stand || [r.x + r.w / 2, r.y + r.h / 2, walk.cam.h, -4], p = walk.free(q[0] * FT, -q[1] * FT, 4); if (p) walk.place(p[0], p[1], q[2], q[3]); openMap(false); }
  function openMap(on) { $('map').classList.toggle('big', on); $('grow').setAttribute('aria-expanded', String(on)); $('grow').setAttribute('aria-label', on ? 'Close the map' : 'Open the map'); if (walk) person(walk.cam); }

  // ------------------------------------------------ joysticks: drag the knob, or press an arrow
  function pad(box, set) {
    const knob = box.querySelector('i'), arrows = [...box.querySelectorAll('button')]; let id = null;
    const put = (x, y) => { set(x, y); const r = box.clientWidth / 2 - 30; knob.style.transform = `translate(${x * r}px,${-y * r}px)`; box.classList.toggle('on', !!(x || y)); arrows.forEach((a) => { const [u, v] = a.dataset.d.split(',').map(Number); a.classList.toggle('on', u * x + v * y > 0.35); }); };
    const at = (e) => { const r = box.getBoundingClientRect(), R = r.width / 2 - 26; let x = (e.clientX - r.left - r.width / 2) / R, y = -(e.clientY - r.top - r.height / 2) / R; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } const dead = 0.12, k = l < dead ? 0 : 1; if (Math.abs(x) < 0.22 * Math.abs(y)) x = 0; if (Math.abs(y) < 0.22 * Math.abs(x)) y = 0; put(x * k, y * k); };
    box.addEventListener('pointerdown', (e) => { if (id !== null) return; id = e.pointerId; box.setPointerCapture(id); e.preventDefault(); at(e); });
    box.addEventListener('pointermove', (e) => { if (e.pointerId === id) at(e); });
    for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) box.addEventListener(n, (e) => { if (e.pointerId === id) { id = null; put(0, 0); } });
    box.addEventListener('contextmenu', (e) => e.preventDefault());
    arrows.forEach((a) => { const d = a.dataset.d.split(',').map(Number); a.addEventListener('keydown', (e) => { if (e.code === 'Enter' || e.code === 'Space') { e.preventDefault(); put(...d); } }); for (const n of ['keyup', 'blur']) a.addEventListener(n, () => id === null && put(0, 0)); });
    return put;
  }
  pad($('padwalk'), (x, y) => { if (walk) { walk.move.s = x; walk.move.f = y; } if (y || x) hint(false); });
  pad($('padlook'), (x, y) => { if (walk) { walk.look.x = x; walk.look.y = y; } if (y || x) hint(false); });

  // ------------------------------------------------ the picture itself can be dragged, and the keyboard
  function holdCanvas(c) {
    let id = null, x = 0, y = 0; c.addEventListener('pointerdown', (e) => { if (id !== null) return; id = e.pointerId; x = e.clientX; y = e.clientY; c.setPointerCapture(id); c.classList.add('held'); document.activeElement?.blur?.(); });
    c.addEventListener('pointermove', (e) => { if (e.pointerId !== id || !walk) return; const k = (e.pointerType === 'touch' ? 130 : 105) / Math.min(c.clientWidth, c.clientHeight * 1.6); walk.cam.h -= (e.clientX - x) * k; walk.cam.p = Math.min(70, Math.max(-70, walk.cam.p + (e.clientY - y) * k)); x = e.clientX; y = e.clientY; walk.dirty = true; });
    for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, (e) => { if (e.pointerId === id) { id = null; c.classList.remove('held'); } });
  }
  const KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'KeyR', 'KeyF', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'ShiftLeft', 'ShiftRight']);
  addEventListener('keydown', (e) => {
    if (!walk || stage.dataset.view !== 'walk') return; if (e.code === 'Escape') { if ($('map').classList.contains('big')) openMap(false); return; }
    if (e.ctrlKey || e.metaKey || e.altKey || !KEYS.has(e.code)) return; e.preventDefault(); walk.keys.add(e.code); if (!e.code.startsWith('Shift')) hint(false);
  });
  addEventListener('keyup', (e) => walk?.keys.delete(e.code)); addEventListener('blur', () => walk?.keys.clear()); document.addEventListener('visibilitychange', () => walk?.keys.clear());
  let fade = 0; function hint(on) { clearTimeout(fade); if (on) $('hint').classList.remove('gone'); else fade = setTimeout(() => $('hint').classList.add('gone'), 2500); }

  // ------------------------------------------------ rest
  $('go').onclick = start; $('back').onclick = leave; $('grow').onclick = () => openMap(!$('map').classList.contains('big'));
  $('full').hidden = !document.fullscreenEnabled; $('full').onclick = () => (document.fullscreenElement ? document.exitFullscreen() : stage.requestFullscreen()).catch(() => { $('full').hidden = true; });
  new ResizeObserver(() => { if (walk?.gl) { walk.size(); walk.dirty = true; if (walk.S?.map) person(walk.cam); } }).observe(stage);
  addEventListener('hashchange', () => { const k = location.hash.slice(1); if (SETS[k] && k !== key && !walk) choose(k); });
  (async () => {
    files = await fetch('media/files.json').then((r) => r.json()).catch(() => ({})); const ready = Object.keys(SETS).filter((k) => files[`media/${k}/scene.json`]); $('sets').hidden = ready.length < 2;
    $('sets').replaceChildren(...ready.map((k) => { const b = el('button', { type: 'button', textContent: SETS[k].name, onclick: () => { if (busy) return; choose(k); try { history.replaceState(null, '', `#${k}`); } catch { /* a frame that does not allow it */ } } }); b.dataset.key = k; return b; }));
    const k = location.hash.slice(1); choose(ready.includes(k) ? k : ready[0]);
  })();
}
