// Lists the finished films and free-walk files for the website:  node tour3d/walk/manifest.mjs [--check]
// Run it whenever something in public/tour3d/film or public/tour3d/walk has changed. It writes src/lib/tour3d-media.json:
// order of the rooms and times of each film, bytes of every free-walk file (progress bar, MB on the button), and a version per set.
// The version is part of every address, so a browser never mixes old and new files of a set. --check only says whether the list is up to date.
import { createHash } from 'node:crypto'; import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../..'), MEDIA = join(ROOT, 'public/tour3d'), OUT = join(ROOT, 'src/lib/tour3d-media.json');
const list = (dir) => readdirSync(dir, { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).map((e) => join(e.parentPath, e.name)).sort();
const version = (files) => { const h = createHash('sha1'); for (const f of files) h.update(readFileSync(f)); return h.digest('hex').slice(0, 8); };
const walk = (name) => { const dir = join(MEDIA, 'walk', name), files = list(dir); return { v: version(files), files: Object.fromEntries(files.map((f) => [f.slice(dir.length + 1), readFileSync(f).length])) }; };

const sets = {};
for (const name of readdirSync(join(MEDIA, 'film')).sort()) {
  const dir = join(MEDIA, 'film', name), { ids, stops, clips } = JSON.parse(readFileSync(join(dir, 'tour.json')));
  for (const clip of Object.keys(clips)) for (const size of ['1080', '720']) if (!existsSync(join(dir, size, clip + '.mp4'))) throw new Error(`${name}: ${size}/${clip}.mp4 is missing`);
  for (const id of ids) if (!existsSync(join(dir, 'still', id + '.webp'))) throw new Error(`${name}: still/${id}.webp is missing`);
  sets[name] = { film: { v: version(list(dir)), seconds: clips.tour.seconds, ids, stops }, walk: walk(name) };
}
const text = JSON.stringify({ common: walk('common'), ...sets }, null, 1) + '\n', same = existsSync(OUT) && readFileSync(OUT, 'utf8') === text;
if (process.argv.includes('--check')) { console.log(same ? 'the list is up to date' : 'the list is OLD: run node tour3d/walk/manifest.mjs'); process.exit(same ? 0 : 1); }
writeFileSync(OUT, text); console.log(`${Object.keys(sets).join(', ')}: ${same ? 'nothing new' : 'written'}`);
