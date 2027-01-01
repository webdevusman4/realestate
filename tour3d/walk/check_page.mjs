// Uses the test page like a visitor would and checks what is loaded, shown and said.   node check_page.mjs [SET ...] (default type-a)     env MEDIA: folder with the clips, SHOTS: folder for screenshots
import { createRequire } from 'node:module'; import { readFileSync, mkdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { serve } from './serve.mjs';
const { chromium, devices } = createRequire(import.meta.url)('playwright'), HERE = dirname(fileURLToPath(import.meta.url)), MEDIA = process.env.MEDIA || join(HERE, 'test-page/media'), SHOTS = process.env.SHOTS, SETS = process.argv.length > 2 ? process.argv.slice(2) : ['type-a'];
if (SHOTS) mkdirSync(SHOTS, { recursive: true });
let bad = 0; const lines = [], say = (ok, t) => { if (!ok) bad++; lines.push(`${ok ? 'ok ' : 'BAD'} ${t}`); };
say(readFileSync(join(HERE, 'tour-player.js'), 'utf8') === readFileSync(join(HERE, 'test-page/tour-player.js'), 'utf8'), 'tour-player.js on the page is the original, unchanged');
const srv = await serve(0, MEDIA), browser = await chromium.launch(), until = async (f, ms = 20000) => { const t = Date.now(); for (;;) { const r = await f(); if (r) return r; if (Date.now() - t > ms) return null; await new Promise((k) => setTimeout(k, 30)); } };

async function visit(name, ctxOpt, set, work) {
  const ctx = await browser.newContext(ctxOpt), page = await ctx.newPage(), asked = [], errors = [];
  page.on('request', (r) => { const m = /\/media\/(.+)$/.exec(r.url()); if (m && !asked.includes(m[1])) asked.push(m[1]); }); page.on('pageerror', (e) => errors.push(e.message)); page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) errors.push(m.text()); });
  const s = (ok, t) => say(ok, `${set} ${name}: ${t}`), shot = (n) => (SHOTS ? page.screenshot({ path: join(SHOTS, `${set}-${name}-${n}.png`) }) : null);
  const top = () => page.evaluate(() => { const v = [...document.querySelectorAll('#video video')].filter((e) => getComputedStyle(e).opacity > 0.5).sort((a, b) => b.style.zIndex - a.style.zIndex)[0]; return v ? { clip: v.src.split('/').pop().replace('.mp4', ''), size: v.src.split('/').at(-2), time: v.currentTime, paused: v.paused, w: v.videoWidth } : null; });
  const where = () => page.evaluate(() => [...document.querySelectorAll('#where *')].map((e) => e.textContent).join(' | ')), clips = () => asked.filter((a) => a.endsWith('.mp4')).map((a) => a.split('/').pop().replace('.mp4', ''));
  await page.goto(`${srv.url}/#${set}`, { waitUntil: 'load' }); await work({ page, asked, s, top, where, clips, shot, errors, info: JSON.parse(readFileSync(join(MEDIA, set, 'tour.json'))) });
  s((await page.locator('.tag').innerText()) === "Artist's impression" && await page.locator('.tag').isVisible(), '"Artist\'s impression" is visible'); s(!errors.length, `no errors ${errors.slice(0, 3).join(' / ')}`); await ctx.close();
}
const watch = async (top, ms, stop) => { const seen = []; const t = Date.now(); while (Date.now() - t < ms) { const v = await top(); if (v && seen.at(-1) !== v.clip) seen.push(v.clip); if (stop(seen)) break; await new Promise((k) => setTimeout(k, 40)); } return seen; };

const jobs = [];
for (const set of SETS) {
  jobs.push(visit('desktop', { viewport: { width: 1440, height: 900 } }, set, async ({ page, asked, s, top, where, clips, shot, info }) => {
    const hub = info.ids[0], [r1, r2] = [info.ids[1], info.ids[2]], room = (i) => page.locator('#rooms button').nth(i + 1);
    s(asked[0] === `${set}/still/${hub}.webp`, `the still is asked for first (${asked.slice(0, 3).join(', ')})`); const v = await until(top); s(v?.clip === `${hub}-loop` && v.size === '1080', `then plays ${v?.clip} in ${v?.size}p`); await page.waitForTimeout(700);
    s(clips().join() === `${hub}-loop`, `nothing else is loaded: ${clips().join()}`); s(asked.every((a) => a.startsWith(set + '/')), 'only this set is loaded'); await shot('1-lounge');
    await room(1).hover(); await until(() => clips().length >= 4); s(clips().slice(1).sort().join() === [`${r1}-in`, `${r1}-loop`, `${r1}-out`].sort().join(), `pointing at the button loads ${clips().slice(1).join(', ')}`);
    await room(1).click(); await page.waitForTimeout(500); s(/^Walking to/.test(await where()), `text on the way: ${await where()}`); let seen = await watch(top, 15000, (x) => x.at(-1) === `${r1}-loop`); await page.waitForTimeout(200); s(seen.join().endsWith(`${r1}-in,${r1}-loop`), `clips: ${seen.join(' > ')}`); s(!/Walking/.test(await where()) && await room(1).getAttribute('aria-pressed') === 'true', `text in the room: ${await where()}`); await shot('2-room');
    await room(2).click(); seen = await watch(top, 25000, (x) => x.at(-1) === `${r2}-loop`); s(seen.join().endsWith(`${r1}-out,${r2}-in,${r2}-loop`), `room to room: ${seen.join(' > ')}`);
    await page.locator('#pause').click(); await page.waitForTimeout(200); let t = await top(); s(t.paused && await page.locator('#pause').getAttribute('aria-label') === 'Play', 'pause stops the picture'); await page.locator('#pause').click(); await page.waitForTimeout(300); t = await top(); s(!t.paused, 'play goes on');
  }));
  jobs.push(visit('film', { viewport: { width: 1180, height: 820 } }, set, async ({ page, s, top, where, shot, info }) => {
    if (!info.clips.tour) return s(false, 'there is no film'); await until(top); await page.locator('.film').click(); const v = await until(async () => { const x = await top(); return x?.clip === 'tour' && x; }); s(!!v, 'the button starts the film');
    for (const st of info.stops.slice(1)) { await page.evaluate((x) => { document.querySelector('#video video[src$="tour.mp4"]').currentTime = x; }, (st.from + st.to) / 2); const want = await until(async () => await page.locator('#rooms button').nth(st.stage + 1).getAttribute('aria-pressed') === 'true' && !/Walking/.test(await where()), 6000); s(!!want, `film at ${((st.from + st.to) / 2).toFixed(1)} s: ${await where()}`); if (st.stage === 1) await shot('1'); }
    await page.evaluate(() => { const f = document.querySelector('#video video[src$="tour.mp4"]'); f.currentTime = f.duration - 0.8; }); const back = await until(async () => (await top())?.clip === `${info.ids[0]}-loop`, 8000); s(!!back, 'after the film the first loop goes on'); await page.waitForTimeout(400); s(!/Walking/.test(await where()), `text after the film: ${await where()}`);
  }));
  jobs.push(visit('phone', { ...devices['iPhone 14'], defaultBrowserType: undefined }, set, async ({ page, s, top, where, clips, shot, info }) => {
    const v = await until(top); s(v?.size === '720', `loads the ${v?.size}p clips`); await shot('1'); await page.locator('#rooms button').last().tap(); const id = info.ids.at(-1), seen = await watch(top, 20000, (x) => x.at(-1) === `${id}-loop`); s(seen.join().endsWith(`${id}-in,${id}-loop`), `tap: ${seen.join(' > ')} (${await where()})`); await shot('2');
    for (const [w, h] of [[360, 700], [412, 800], [768, 1000], [901, 700], [1024, 640], [1200, 609], [1366, 580], [1536, 700], [1920, 900]]) {      // small phones to large screens, also low laptop windows: no label may be cut off or run into the next one
      await page.setViewportSize({ width: w, height: h }); const cut = await page.evaluate(() => [...document.querySelectorAll('#rooms b, #rooms small, #sets button, h1')].filter((e) => { const r = document.createRange(); r.selectNodeContents(e); const t = r.getBoundingClientRect(), c = (e.closest('button') || e).getBoundingClientRect(); return t.width && (t.left < c.left + 3 || t.right > c.right - 3) && e.tagName !== 'H1' || t.right > innerWidth; }).map((e) => e.textContent));
      const v = await page.evaluate(() => { const q = (x) => document.querySelector(x).getBoundingClientRect(); return { film: Math.round(q('.stage').width), low: Math.round(q('#rooms').bottom) }; }); s(!cut.length, `labels fit at ${w}x${h} (film ${v.film} px wide, buttons end at ${v.low})${cut.length ? ': ' + cut.join(' / ') : ''}`); if (w > 900) s(v.low <= h + 24, `film and buttons fit on one screen at ${w}x${h}`);
    }
    for (const w of [360, 400, 700, 1024, 1440]) { await page.setViewportSize({ width: w, height: 800 }); const x = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth); s(x <= 0, `no sideways scrolling at ${w} px`); }
  }));
  jobs.push(visit('still', { viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' }, set, async ({ page, s, clips, where, info }) => { await page.waitForTimeout(600); await page.locator('#rooms button').nth(3).click(); await page.waitForTimeout(500); s(!clips().length && (await page.locator('#still').getAttribute('src')).endsWith(`${info.ids[2]}.webp`), `visitor who wants less motion gets pictures only (${await where()})`); }));
}
await Promise.all(jobs); await browser.close(); srv.close(); console.log(lines.join('\n')); console.log(bad ? `${bad} PROBLEMS` : 'PAGE OK'); process.exit(bad ? 1 : 0);
