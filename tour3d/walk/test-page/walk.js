// Buttons and texts around tour-player.js. Only the set that is open is loaded: media/<set>/ holds its tour.json (ids and film times), stills and clips.
import { createTour, clipSize, wantsStill } from './tour-player.js';

// Names and sizes are the ones on the website, taken from the printed floor plans.
const READY = ['type-a', 'type-b', 'type-c', 'rooftop'];                                         // a set is shown once its clips are finished and checked
const APARTMENT = "Artist's impression. Room sizes follow the printed floor plan; furniture, colours and finishes show how the apartment can look and may differ.";
const ROOF = "Artist's impression. There is no drawing of the roof yet: the layout, sizes and equipment are a first suggestion and may change.";
const SETS = Object.fromEntries(Object.entries({
  'type-a': { name: 'Type A', note: APARTMENT, rooms: { lounge: ['Lounge', 'Kitchen and dining'], drawing: ['Drawing room', "14' × 14'"], 'bedroom-1': ['Bedroom 1', "11'-6\" × 13'-4\""], 'bedroom-2': ['Bedroom 2', "11'-6\" × 13'-4\""], 'bedroom-3': ['Bedroom 3', "11'-6\" × 13'-4\""], terrace: ['Terrace', 'Open air'] } },
  'type-b': { name: 'Type B', note: APARTMENT, rooms: { lounge: ['Lounge', 'Kitchen and dining'], drawing: ['Drawing room', "12'-6\" × 14'"], 'bedroom-1': ['Bedroom 1', "11'-6\" × 16'"], 'bedroom-2': ['Bedroom 2', "11'-6\" × 16'"], terrace: ['Terrace', "8'-7\" × 4'-1\""] } },
  'type-c': { name: 'Type C', note: APARTMENT, rooms: { lounge: ['Lounge', 'Kitchen and dining'], drawing: ['Drawing room', "12'-4\" × 13'-6\""], bedroom: ['Bedroom', "11'-6\" × 16'"], terrace: ['Terrace', "5' × 5'-6\""] } },
  rooftop: { name: 'Rooftop', note: ROOF, rooms: { garden: ['Rooftop garden', 'Lawn, plants and seating'], padel: ['Padel court', '10 × 20 m, standard size'], track: ['Jogging track', 'Around both towers'], play: ["Children's play area", 'Slides, swings, climbing'] } },
}).filter(([key]) => READY.includes(key)));
const walkTo = (name) => `Walking to ${/^Bedroom \d/.test(name) ? '' : 'the '}${name[0].toLowerCase()}${name.slice(1)}`;

const $ = (id) => document.getElementById(id);
const PAUSE = 'M5 3h4v14H5zM11 3h4v14h-4z', PLAY = 'M6 3l11 7-11 7z';
const el = (tag, props, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
let tour = null, turn = 0;

async function open(key) {
  const set = SETS[key], me = ++turn, still = $('still'), base = `media/${key}`, names = Object.values(set.rooms), hub = Object.keys(set.rooms)[0];
  tour?.destroy(); tour = null;
  still.src = `${base}/still/${hub}.webp`; still.alt = `${set.name}: ${names[0][0]}`;
  for (const b of $('sets').children) b.setAttribute('aria-pressed', String(b.dataset.key === key));
  $('note').textContent = set.note;

  const info = await fetch(`${base}/tour.json`).then((r) => { if (!r.ok) throw new Error(`${base}/tour.json: ${r.status}`); return r.json(); });
  if (me !== turn) return;                                                   // another set was opened in the meantime
  const { ids, stops, clips } = info, onlyStills = wantsStill();

  const film = el('button', { type: 'button', className: 'film', onclick: () => t.tour() }, el('b', { textContent: 'Full tour' }), el('small', { textContent: clips.tour ? clock(clips.tour.seconds) : '' }));
  film.hidden = onlyStills || !clips.tour;
  const buttons = ids.map((id, i) => {
    const [name, size] = set.rooms[id], b = el('button', { type: 'button', onclick: () => t.go(i) }, el('b', { textContent: name }), el('small', { textContent: size }));
    for (const e of ['pointerenter', 'focus']) b.addEventListener(e, () => t.preload(i));
    return b;
  });
  $('rooms').replaceChildren(film, ...buttons); $('rooms').style.setProperty('--n', ids.length); $('rooms').style.setProperty('--m', ids.length > 5 ? 3 : ids.length);

  const draw = (s) => {
    const [name, size] = set.rooms[ids[s.stage]], [b, small] = $('where').children;
    b.textContent = s.here ? name : walkTo(name); small.textContent = s.here ? size : '';
    buttons.forEach((x, i) => x.setAttribute('aria-pressed', String(i === s.stage)));
    film.setAttribute('aria-pressed', String(s.touring)); film.firstChild.textContent = s.touring ? 'Stop the tour' : 'Full tour';
    $('busy').classList.toggle('on', s.busy);
    $('pause').setAttribute('aria-label', s.paused ? 'Play' : 'Pause'); $('pause').querySelector('path').setAttribute('d', s.paused ? PLAY : PAUSE);
    const src = `${base}/still/${ids[s.poster]}.webp`; if (!still.src.endsWith(src)) { still.src = src; still.alt = `${set.name}: ${set.rooms[ids[s.poster]][0]}`; }
  };
  const t = tour = createTour({ frame: $('video'), ids, stops, still: onlyStills, onChange: draw, src: (clip) => `${base}/${clipSize()}/${clip}.mp4` });
  $('pause').hidden = onlyStills; $('pause').onclick = () => t.setPaused(!t.state().paused);
  draw(t.state());
  if (document.readyState === 'complete') t.start(); else addEventListener('load', () => t.start(), { once: true });   // the still first, then the lounge loop
}

$('sets').replaceChildren(...Object.entries(SETS).map(([key, s]) => { const b = el('button', { type: 'button', textContent: s.name, onclick: () => { try { history.replaceState(null, '', `#${key}`); } catch { /* a frame that does not allow it: the address just stays the same */ } open(key); } }); b.dataset.key = key; return b; }));
const wanted = () => (SETS[location.hash.slice(1)] ? location.hash.slice(1) : Object.keys(SETS)[0]);
addEventListener('hashchange', () => open(wanted()));
open(wanted());
