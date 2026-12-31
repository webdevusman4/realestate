// Small local server for the test page, with byte ranges like a real host (videos need them).   node serve.mjs [PORT] [MEDIA_DIR]    MEDIA_DIR holds type-a/, type-b/, ... (default: test-page/media)
import { createServer } from 'node:http'; import { createReadStream, statSync } from 'node:fs'; import { dirname, extname, join, normalize } from 'node:path'; import { fileURLToPath } from 'node:url';
const HERE = dirname(fileURLToPath(import.meta.url)), TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.mp4': 'video/mp4', '.woff2': 'font/woff2' };
export function serve(port = 0, media = join(HERE, 'test-page/media')) {
  const s = createServer((q, r) => {
    const p = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)); if (p.includes('..')) return r.writeHead(403).end(); const f = p.startsWith('/media/') ? join(media, p.slice(7)) : join(HERE, 'test-page', p === '/' ? 'index.html' : p);
    let size; try { size = statSync(f).size; } catch { return r.writeHead(404).end(); }
    const h = { 'content-type': TYPES[extname(f)] || 'application/octet-stream', 'accept-ranges': 'bytes', 'cache-control': 'max-age=3600' }, m = /^bytes=(\d*)-(\d*)$/.exec(q.headers.range || '');
    if (!m) { r.writeHead(200, { ...h, 'content-length': size }); return createReadStream(f).on('error', () => r.destroy()).pipe(r); }
    const a = m[1] ? +m[1] : size - +m[2], b = m[1] && m[2] ? Math.min(+m[2], size - 1) : size - 1; if (a > b) return r.writeHead(416, { 'content-range': `bytes */${size}` }).end();
    r.writeHead(206, { ...h, 'content-length': b - a + 1, 'content-range': `bytes ${a}-${b}/${size}` }); createReadStream(f, { start: a, end: b }).on('error', () => r.destroy()).pipe(r);
  });
  return new Promise((ok) => s.listen(port, () => ok({ url: `http://localhost:${s.address().port}`, close: () => { s.closeAllConnections(); s.close(); } })));
}
if (process.argv[1] === fileURLToPath(import.meta.url)) { const s = await serve(+(process.argv[2] || 8080), process.argv[3]); console.log(s.url); }
