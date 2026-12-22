// Checker agent (no LLM): opens demo links inside an iframe on a local page
// and records whether the game loads there.
// Usage: node scripts/check.mjs [--limit N]
// Picks never-checked games first, then the oldest checks. Writes data/checks.csv.
import { chromium } from 'playwright';
import fs from 'node:fs';
import http from 'node:http';

const ROOT = new URL('..', import.meta.url).pathname;
const LIMIT = Number(process.argv[process.argv.indexOf('--limit') + 1]) || 300;
const CONC = 6, TIMEOUT = 25000;
const today = new Date().toISOString().slice(0, 10);

const games = JSON.parse(fs.readFileSync(ROOT + 'site/data/games.json')).games
  .filter(g => g.demo_url && g.link_status !== 'needs_license'); // Slots Launch opens spend the paid monthly quota
const checksPath = ROOT + 'data/checks.csv';
const checks = new Map();
if (fs.existsSync(checksPath)) {
  const [head, ...rows] = fs.readFileSync(checksPath, 'utf8').trim().split('\n');
  const h = head.split(',');
  for (const r of rows) { const v = r.split(','); checks.set(v[0], Object.fromEntries(h.map((k, i) => [k, v[i] || '']))); }
}
const queue = games
  .map(g => ({ g, at: checks.get(g.id)?.checked_at || '' }))
  .sort((a, b) => a.at.localeCompare(b.at))
  .slice(0, LIMIT).map(x => x.g);

// local host page that frames the game, like a client site would
const server = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x').searchParams.get('u') || '';
  res.setHeader('content-type', 'text/html');
  res.end(`<!doctype html><iframe id=f style="width:1280px;height:720px" src="${u.replace(/"/g, '&quot;')}"></iframe>`);
}).listen(0);
const port = server.address().port;

function framePolicy(headers) {
  const xfo = (headers['x-frame-options'] || '').toLowerCase();
  const csp = (headers['content-security-policy'] || '').toLowerCase();
  if (xfo.includes('deny') || xfo.includes('sameorigin')) return 'blocked';
  const fa = csp.match(/frame-ancestors([^;]*)/);
  if (fa && !/(^|\s)(\*|https?:)(\s|$)/.test(fa[1])) return 'blocked';
  return 'ok';
}

// a frozen game page can hang evaluate() or close() forever, so cap each game
const capped = p => Promise.race([p, new Promise(res => setTimeout(res, 60000, { direct_check: 'broken', iframe_check: 'broken' }).unref())]);

async function checkOne(browser, g) {
  const page = await browser.newPage();
  let policy = 'ok', status = 0; // of the last document loaded in the game frame
  page.on('response', r => {
    try {
      // Only the game's own frame counts, and only its final answer: browsers ignore
      // X-Frame-Options on redirects and on frames nested inside the game.
      const f = r.frame();
      if (r.request().resourceType() !== 'document' || f.parentFrame() !== page.mainFrame()) return;
      if (r.status() >= 300 && r.status() < 400) return;
      status = r.status(); policy = framePolicy(r.headers());
    } catch {}
  });
  try {
    await page.goto(`http://localhost:${port}/?u=${encodeURIComponent(g.demo_url)}`, { timeout: TIMEOUT });
    // heavy games need up to 20 s; stop as soon as something is on screen
    let text = '', hasCanvas = false;
    for (const end = Date.now() + 20000; Date.now() < end;) {
      await page.waitForTimeout(2000);
      const child = page.frames().find(f => f !== page.mainFrame());
      if (child) {
        text = (await child.evaluate(() => document.body?.innerText || '').catch(() => '')).slice(0, 2000).trim().toLowerCase();
        hasCanvas = await child.evaluate(() => !!document.querySelector('canvas,iframe')).catch(() => false);
      }
      if (policy === 'blocked' || status >= 400 || hasCanvas || text.length > 0) break;
    }
    if (hasCanvas || text) await page.waitForTimeout(3000); // let a late error message show up
    const last = page.frames().find(f => f !== page.mainFrame());
    if (last) text = (await last.evaluate(() => document.body?.innerText || '').catch(() => text)).slice(0, 2000).toLowerCase();
    let iframe;
    if (policy === 'blocked') iframe = 'blocked';
    else if (status >= 400 || /game not found|not available|error 404|access denied|connection problem|an error has occurred|session has expired|not allowed to play|not accept players from your country|out of bandwidth|verify you are human|domain name may be for sale|domain is for sale/.test(text)) iframe = 'broken';
    else if (hasCanvas || text.length > 0) iframe = 'ok';
    else iframe = 'broken';
    return { direct_check: iframe === 'broken' ? 'broken' : 'opens', iframe_check: iframe };
  } catch { return { direct_check: 'broken', iframe_check: 'broken' }; }
  finally { page.close().catch(() => {}); }
}

const browser = await chromium.launch();
let i = 0;
await Promise.all(Array.from({ length: CONC }, async () => {
  while (i < queue.length) {
    const g = queue[i++];
    const r = await capped(checkOne(browser, g));
    checks.set(g.id, { id: g.id, provider: g.provider.replace(/,/g, ' '), ...r, checked_at: today });
  }
}));
await Promise.race([browser.close(), new Promise(r => setTimeout(r, 10000))]); server.close();

const cols = ['id', 'provider', 'direct_check', 'iframe_check', 'checked_at'];
fs.writeFileSync(checksPath, [cols.join(','), ...[...checks.values()].map(c => cols.map(k => c[k] || '').join(','))].join('\n') + '\n');
console.log(`checked ${queue.length}`);
process.exit(0);
