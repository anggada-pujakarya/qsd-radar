// Runs the real Code.gs behind a small web server, so the site, the app and the crawler can be tried without Google.
// node backend/test/dev-server.js [--seed seed.json] [--crawl folder-from---local] [--port 8787]
const http = require('http'), fs = require('fs'), path = require('path'), { make } = require('./fake-google');
const arg = k => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : ''; };
const g = make({ loud: true }), port = Number(arg('port')) || 8787, web = path.join(__dirname, '../../portal');
g.props.CRAWLER_KEY = 'dev-key';
if (arg('seed')) for (const [name, rows] of Object.entries(JSON.parse(fs.readFileSync(arg('seed'))))) { const s = g.ss.insertSheet(name); rows.forEach((r, i) => r.forEach((v, c) => s.set(i, c, v))); }
g.ctx.setUp();
const admin = /QSD-\S+/.exec(g.alerts.join('\n'))[0];
if (arg('crawl')) {
  const dir = arg('crawl'), payloads = {};
  for (const f of fs.readdirSync(dir)) if (/\.json$/.test(f) && !['push.json', 'state.json'].includes(f)) payloads[f.slice(0, -5)] = fs.readFileSync(path.join(dir, f), 'utf8');
  const r = g.post({ action: 'crawl_push', key: 'dev-key', state: fs.readFileSync(path.join(dir, 'state.json'), 'utf8'), payloads, ...JSON.parse(fs.readFileSync(path.join(dir, 'push.json'))) });
  if (!r.ok) throw new Error(r.error);
}
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
http.createServer((q, s) => {
  if (q.url === '/engine') {
    if (q.method !== 'POST') return s.end(g.ctx.doGet().t);
    let b = ''; q.on('data', d => { b += d; }); q.on('end', () => { s.setHeader('content-type', 'application/json'); s.end(JSON.stringify(g.post(b))); });
    return;
  }
  const f = path.join(web, path.normalize(decodeURIComponent(q.url.split('?')[0])).replace(/\/$/, '/index.html'));
  if (!f.startsWith(web) || !fs.existsSync(f)) { s.statusCode = 404; return s.end('Not found'); }
  s.setHeader('content-type', TYPE[path.extname(f)] || 'application/octet-stream');
  s.end(f.endsWith('config.js') ? "window.ENGINE_URL = '/engine';\n" : fs.readFileSync(f));
}).listen(port, () => console.log(JSON.stringify({ url: `http://localhost:${port}/`, admin })));
