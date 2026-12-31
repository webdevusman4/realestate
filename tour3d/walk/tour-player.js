// Plays a pre-rendered apartment walkthrough. Plain JavaScript: no framework, no live 3D.
//
// Room 0 is the hub (for example the lounge). Every other room has three clips:
//   <id>-in    the camera walks from the hub into the room
//   <id>-loop  a slow, seamless look around inside the room
//   <id>-out   the camera walks back to the hub
// The hub has only <id>-loop. "tour" is one long film through all rooms.
// Going from one room to another plays out, then in.
// Every clip must end on the exact first frame of the clip that follows it, otherwise the cut is visible.
//
//   const t = createTour({
//     frame: document.querySelector('.video'),          // positioned box with the still image behind it
//     ids: ['lounge', 'bedroom-1', 'bedroom-2'],
//     stops: [{ stage: 1, from: 6, to: 12 }, { stage: 2, from: 18, to: 24 }],   // seconds in the tour film at which each room is on screen
//     src: (clip) => `/tour/type-a/${clipSize()}/${clip}.mp4`,
//     onChange: (s) => { /* update the text and the buttons */ },
//     still: wantsStill(),
//   });
//   addEventListener('load', t.start);   t.go(1);   t.tour();   t.setPaused(true);   t.preload(2);   t.destroy();

/**
 * @typedef {{ stage: number, here: boolean, touring: boolean, paused: boolean, busy: boolean, poster: number }} TourState
 *   stage: chosen stage. here: the camera has arrived. busy: waiting for a video to load. poster: number of the still image to show under the videos.
 * @typedef {{ stage: number, from: number, to: number }} TourStop
 */

/**
 * @param {{ frame: HTMLElement, ids: string[], stops: TourStop[], src: (clip: string) => string, onChange: (s: TourState) => void, still?: boolean }} o
 *   frame: the videos are added here, on top of what it already holds. still: show posters only (reduced motion, data saver).
 */
export function createTour({ frame, ids, stops, src, onChange, still = false }) {
  /** @type {TourState} */
  let s = { stage: 0, here: true, touring: false, paused: false, busy: false, poster: 0 };
  /** @type {Record<string, HTMLVideoElement>} */
  const vids = {};
  /** @type {HTMLVideoElement | null} */
  let top = null;
  let z = 1, at = 0, want = 0, running = false, dead = false, visible = true;

  const set = (/** @type {Partial<TourState>} */ p) => { if (dead) return; const n = { ...s, ...p }; if (Object.keys(p).some((k) => /** @type {any} */ (s)[k] !== /** @type {any} */ (n)[k])) { s = n; onChange(s); } };
  const clip = (/** @type {number} */ i, /** @type {string} */ k) => `${ids[i]}-${k}`;
  const wait = (/** @type {number} */ ms) => new Promise((r) => setTimeout(r, ms));
  const awake = () => visible && !s.paused && !document.hidden;
  const play = (/** @type {HTMLVideoElement} */ v) => v.play().catch((e) => { if (e.name !== 'AbortError') throw e; });   // AbortError: paused again before it started, harmless
  const sync = () => { if (top) awake() ? play(top).catch(() => {}) : top.pause(); };

  function vid(/** @type {string} */ n) {
    if (vids[n]) return vids[n];
    const v = document.createElement('video');
    Object.assign(v, { muted: true, playsInline: true, preload: 'auto', loop: n.endsWith('-loop'), tabIndex: -1, disableRemotePlayback: true, src: src(n) });
    v.setAttribute('muted', ''); v.setAttribute('aria-hidden', 'true');
    v.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;pointer-events:none';
    frame.append(v); return (vids[n] = v);
  }
  const preload = (/** @type {number} */ i) => { if (!still && !dead && i) for (const k of ['in', 'loop', 'out']) vid(clip(i, k)); };

  const ready = (/** @type {HTMLVideoElement} */ v) => v.readyState >= 3 ? null : new Promise((ok, no) => {
    set({ busy: true });
    const end = (/** @type {Function} */ f) => () => { v.removeEventListener('canplay', good); v.removeEventListener('error', bad); set({ busy: false }); f(); };
    const good = end(ok), bad = end(() => no(new Error('This video did not load: ' + v.src.slice(0, 120))));
    v.addEventListener('canplay', good); v.addEventListener('error', bad); v.load();
  });
  const painted = (/** @type {HTMLVideoElement} */ v) => Promise.race([wait(300), new Promise((r) => v.requestVideoFrameCallback ? v.requestVideoFrameCallback(r) : requestAnimationFrame(() => requestAnimationFrame(r)))]);
  const ended = (/** @type {HTMLVideoElement} */ v) => v.ended ? null : new Promise((r) => v.addEventListener('ended', r, { once: true }));

  // put a clip on top once its first frame is really on screen, so there is never a black flash
  async function show(/** @type {string} */ n, /** @type {number} */ fade) {
    const v = vid(n), old = top; await ready(v); if (dead) throw new Error('stopped');
    v.style.transition = 'none'; v.style.opacity = '0'; v.style.zIndex = String(++z); v.playbackRate = 1; if (v.currentTime) v.currentTime = 0;
    const first = painted(v); if (awake()) await play(v); await first; if (dead) throw new Error('stopped');
    v.style.transition = fade ? `opacity ${fade}ms linear` : 'none'; v.style.opacity = '1'; top = v; sync(); if (fade) await wait(fade);
    requestAnimationFrame(() => requestAnimationFrame(() => { if (old && old !== v && old !== top) { old.pause(); old.style.transition = 'none'; old.style.opacity = '0'; } }));
    return v;
  }

  const land = (/** @type {number} */ i) => { at = i; for (const v of Object.values(vids)) { v.pause(); v.style.opacity = '0'; } top = null; set({ poster: i, stage: i, here: true, touring: false, busy: false }); };   // videos cannot play here: use the still image

  async function go(/** @type {number} */ i) {
    want = i; if (still) return land(i); set({ paused: false, stage: i, here: false }); sync(); preload(i);
    if (running) { if (top && !top.loop && !s.touring) top.playbackRate = 1.8; return; } running = true;
    try {
      let fade = 180, settled = false; if (s.touring) { set({ touring: false }); fade = 320; }
      while (!settled) { const t = want;
        if (at === t) { await show(clip(at, 'loop'), fade); settled = want === at; fade = settled ? 0 : 180; if (settled) set({ stage: at, here: true }); }
        else if (at) { const v = await show(clip(at, 'out'), fade); await ended(v); at = 0; fade = 0; }
        else { preload(t); const v = await show(clip(t, 'in'), fade); at = t; await ended(v); fade = 0; } }
    } catch (e) { if (!dead) { console.error(e); land(want); } } running = false;
  }

  // full tour: one film. The text follows the times in stops
  const stop = (/** @type {number} */ t) => { const now = stops.find((x) => t >= x.from && t < x.to), next = stops.find((x) => x.from > t); return now ? { stage: now.stage, here: true } : { stage: next ? next.stage : 0, here: false }; };
  async function tour() {
    if (still) return; if (s.touring) return go(at); if (at || running) { await go(0); while (running && !dead) await wait(60); if (want) return; }
    set({ touring: true, paused: false }); let v; try { v = await show('tour', 180); } catch (e) { if (!dead) { console.error(e); land(0); } return; } const film = v;
    film.ontimeupdate = () => { if (!s.touring || top !== film) return; const p = stop(film.currentTime); at = want = p.stage; set(p); };
    film.onended = async () => { if (!s.touring) return; at = want = 0; set({ touring: false }); try { await show(clip(0, 'loop'), 0); } catch { return land(0); } if (!want) set({ stage: 0, here: true }); };
  }

  const setPaused = (/** @type {boolean} */ paused) => { set({ paused }); sync(); };
  const start = () => { if (still || dead || running || top) return; show(clip(0, 'loop'), 300).catch((e) => { if (!dead) console.warn('The video is off, showing the still image.', e.message); }); };
  const eye = new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }); eye.observe(frame); document.addEventListener('visibilitychange', sync);
  const destroy = () => { dead = true; eye.disconnect(); document.removeEventListener('visibilitychange', sync); for (const v of Object.values(vids)) { v.pause(); v.removeAttribute('src'); v.load(); v.remove(); } };
  return { start, go, tour, setPaused, preload, destroy, state: () => ({ ...s, at, want, running, top: Object.keys(vids).find((n) => vids[n] === top) }) };
}

/** 1080p for large sharp screens, 720p for phones. */
export const clipSize = () => Math.min(innerWidth, 1920) * Math.min(devicePixelRatio || 1, 2) > 1300 ? '1080' : '720';
/** True when the visitor asked for less motion or less data. */
export const wantsStill = () => matchMedia('(prefers-reduced-motion: reduce)').matches || !!(/** @type {any} */ (navigator).connection?.saveData);
