// Sign-in, navigation and clicks.
import { S, t, html, keep, tab, engine, errorText, signOut, setLang, setPlace, stamp, BRANDS, NAME } from './core.js';
import * as P from './pages.js';
import { mountPlots } from './charts.js';

const $ = s => document.querySelector(s), app = $('#app');
const NEEDS = { indonesia: ['devices', 'online', 'stores', 'channels'], calendar: ['events', 'upcoming', 'milestones'], partners: ['sponsors'], brand: ['social'] };
let turn = 0;

/* ---------- Sign in ---------- */
function signInPage(error = '') {
  document.title = 'QSD Radar';
  app.className = 'gate';
  app.innerHTML = html`<main class="signin"><img src="icons/mark.svg" alt="" width="64" height="64"><h1>QSD Radar</h1><p>${t('News and sentiment for Snapdragon, Qualcomm and Dragonwing.', 'Berita dan sentimen untuk Snapdragon, Qualcomm, dan Dragonwing.', '骁龙、高通与 Dragonwing 的新闻与情绪监测。')}</p>
    <form id="signin"><label for="code">${t('Your Passcode', 'Kode Akses Anda', '您的访问码')}</label><input id="code" name="code" autocomplete="current-password" autocapitalize="characters" spellcheck="false" placeholder="QSD-XXXX-XXXX-XXXX" required><p class="err" role="alert">${error}</p><button class="btn ink">${t('Sign In', 'Masuk', '登录')}</button></form>${langs()}</main>`;
  if (innerWidth > 800) $('#code').focus();
}
const langs = () => html`<div class="seg lang" role="group" aria-label="Language">${[['en', 'EN'], ['id', 'ID'], ['zh', '中文']].map(([k, n]) => html`<button type="button" data-lang="${k}" aria-pressed="${String(k === S.lang)}">${n}</button>`)}</div>`;

/* ---------- Frame ---------- */
function links() {
  const has = s => S.home.me.sections.includes(s);
  return [['', t('Overview', 'Ringkasan', '总览'), 'home', true], ...BRANDS.map(b => [b, NAME[b], '', has(b)]), ['competitors', t('Competitors', 'Pesaing', '竞品'), 'rival', has('competitors')], ['partners', t('Partners', 'Mitra', '合作伙伴'), 'star', has('partners')],
    ['indonesia', t('Indonesia Market', 'Pasar Indonesia', '印尼市场'), 'pin', has('indonesia')], ['calendar', t('Calendar', 'Agenda', '日程'), 'cal', true], ['reports', t('Weekly Reports', 'Laporan', '每周报告'), 'doc', has('reports')], ['methods', t('How It Works', 'Cara Kerja', '数据说明'), 'info', true]].filter(l => l[3]);
}
const navLink = ([id, name, ic], at) => html`<a href="#/${id}" class="nav ${id === at ? 'on' : ''}" ${id === at ? html`aria-current="page"` : ''}>${ic ? P.icon(ic) : html`<i class="mark ${id}"></i>`}<span>${name}</span></a>`;
function frame(page, body) {
  const all = links(), main = all.filter(l => ['', ...BRANDS].includes(l[0])), rest = all.filter(l => !main.includes(l)), m = S.home.meta;
  app.className = 'shell';
  app.innerHTML = html`<aside class="side"><a class="brandmark" href="#/"><img src="icons/mark.svg" alt="" width="34" height="34"><b>QSD Radar</b></a><nav>${main.map(l => navLink(l, page))}<hr>${rest.map(l => navLink(l, page))}</nav></aside>
    <div class="main"><header class="top"><a class="brandmark small" href="#/"><img src="icons/mark.svg" alt="" width="30" height="30"><b>QSD Radar</b></a><small class="upd">${m ? t(`Updated ${stamp(m.at)}`, `Diperbarui ${stamp(m.at)}`, `更新于 ${stamp(m.at)}`) : ''}</small>${langs()}<button type="button" class="who" data-out title="${t('Sign Out', 'Keluar', '退出登录')}"><span>${S.home.me.name}</span>${P.icon('out')}</button></header>
    <main id="view">${body}</main><footer class="foot">QSD Radar · PUJAKARYA</footer></div>
    <nav class="bottom">${main.map(l => navLink(l, page))}<button type="button" class="nav ${rest.some(l => l[0] === page) ? 'on' : ''}" data-more>${P.icon('more')}<span>${t('More', 'Lainnya', '更多')}</span></button></nav>
    <dialog id="more"><nav>${rest.map(l => navLink(l, page))}</nav></dialog>`;
  mountPlots(app);
}
const loading = () => html`<div class="loading"><img src="icons/mark.svg" alt="" width="44" height="44"><p>${t('Loading The Latest Data', 'Memuat Data Terbaru', '正在加载最新数据')}</p></div>`;

/* ---------- Pages ---------- */
async function tables(names) {
  const need = names.filter(n => !S.tables[n]);
  if (need.length) Object.assign(S.tables, (await engine('tables', { names: need })).tables);
}
const section = async name => { S.data[name] ??= (await engine('section', { name })).data; return S.data[name]; };

async function draw(top = true) {
  const my = ++turn, [page = '', sub = ''] = location.hash.replace(/^#\/?/, '').split('/');
  if (!S.token) return signInPage();
  const y = scrollY;
  try {
    if (!S.home) {
      S.home = tab.get('home');
      if (S.home) refresh(); else { app.className = 'gate'; app.innerHTML = loading(); await refresh(true); }
      if (my !== turn) return;
    }
    const known = links().some(l => l[0] === page) ? page : '', at = P.TABS[known] ? (P.TABS[known]().find(x => x[0] === sub) || P.TABS[known]()[0])[0] : '';
    const ready = BRANDS.includes(known) ? S.data[known] && S.tables.social : known === 'competitors' ? S.data.competitors : known === 'partners' ? S.data.partners && S.tables.sponsors : known === 'indonesia' ? S.tables.devices && (at !== 'signals' || S.data.signals) : known === 'calendar' ? S.tables.milestones : true;
    if (!ready) {
      frame(known, loading());
      await Promise.all([tables(NEEDS[BRANDS.includes(known) ? 'brand' : known] || []), BRANDS.includes(known) || ['competitors', 'partners'].includes(known) ? section(known) : at === 'signals' ? section('signals') : null]);
      if (my !== turn) return;
    }
    const empty = html`<p class="empty">${t('The first data arrives after the first crawl.', 'Data pertama muncul setelah pengumpulan pertama.', '首次采集后将显示数据。')}</p>`;
    const body = BRANDS.includes(known) ? (S.data[known] ? P.brand(known, S.data[known]) : empty) : { competitors: () => (S.data.competitors ? P.competitors(S.data.competitors) : empty), partners: () => P.partners(S.data.partners || { list: [] }), indonesia: () => P.indonesia(at, S.data.signals), calendar: () => P.calendar(at), reports: P.reports, methods: P.methods }[known]?.() ?? P.home();
    document.title = (known ? links().find(l => l[0] === known)[1] + ' · ' : '') + 'QSD Radar';
    frame(known, body);
    const on = document.querySelector('.tabs [aria-current]');
    if (on) on.parentElement.scrollLeft = on.offsetLeft - (on.parentElement.clientWidth - on.offsetWidth) / 2; // on a phone the open tab may sit outside the row
    scrollTo(0, top ? 0 : y);
  } catch (e) { fail(e.message); }
}
/** The saved copy opens at once; the newest data replaces it when it arrives. */
async function refresh(must) {
  try {
    const h = await engine('home'), changed = S.home && JSON.stringify(h) !== JSON.stringify(S.home);
    S.home = h; tab.set('home', h);
    if (changed && !must) { S.data = {}; S.tables = {}; draw(false); }
  } catch (e) { if (must) throw e; fail(e.message); }
}
function fail(code) {
  if (['SIGN_IN', 'EXPIRED', 'SWITCHED_OFF'].includes(code)) { signOut(); return signInPage(errorText(code)); }
  if (S.home) { if (!$('#view')) frame('', P.home()); const v = $('#view .loading'); if (v) v.outerHTML = html`<p class="empty">${errorText(code)}</p>`; return toast(errorText(code)); }
  app.className = 'gate';
  app.innerHTML = html`<main class="signin"><img src="icons/mark.svg" alt="" width="64" height="64"><p>${errorText(code)}</p><button type="button" class="btn ink" data-retry>${t('Try Again', 'Coba Lagi', '重试')}</button></main>`;
}
let hide;
function toast(s) { const el = $('#toast'); el.textContent = s; el.hidden = false; clearTimeout(hide); hide = setTimeout(() => { el.hidden = true; }, 5000); }

/* ---------- Clicks and typing ---------- */
addEventListener('submit', async ev => {
  if (ev.target.id !== 'signin') return;
  ev.preventDefault();
  const b = ev.target.querySelector('button'), code = ev.target.code.value;
  b.disabled = true; b.textContent = t('Signing In…', 'Sedang Masuk…', '正在登录…');
  try { const r = await engine('signin', { code }); S.token = r.token; keep.set('token', r.token); S.home = null; tab.del('home'); draw(); }
  catch (e) { signInPage(errorText(e.message)); $('#code').value = code; }
});
addEventListener('click', async ev => {
  const q = s => ev.target.closest(s);
  let el;
  if ((el = q('[data-lang]'))) { setLang(el.dataset.lang); return S.token ? draw(false) : signInPage(); }
  if (q('[data-out]')) { signOut(); location.hash = '#/'; return signInPage(); }
  if (q('[data-retry]')) return draw();
  if (q('[data-more]')) return $('#more').showModal();
  if (ev.target.id === 'more' || q('#more a')) $('#more').close();
  if ((el = q('[data-place]'))) { setPlace(el.dataset.place); if (el.tagName === 'BUTTON') return draw(false); }
  if ((el = q('button[data-set]'))) { S.ui[el.dataset.set] = el.dataset.val; return draw(false); }
  if ((el = q('[data-jump]'))) { ev.preventDefault(); return document.getElementById(el.dataset.jump).scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
  if ((el = q('[data-pdf]'))) {
    el.disabled = true;
    try {
      const r = await engine('file', { name: el.dataset.pdf }), a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([Uint8Array.from(atob(r.data), c => c.charCodeAt(0))], { type: 'application/pdf' })); a.download = el.dataset.pdf; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    } catch (e) { fail(e.message); }
    el.disabled = false;
  }
});
addEventListener('change', ev => { if (ev.target.matches('select[data-set]')) { S.ui[ev.target.dataset.set] = ev.target.value; draw(false); } });
let typing;
addEventListener('input', ev => {
  const k = ev.target.dataset && ev.target.dataset.find;
  if (!k) return;
  clearTimeout(typing);
  typing = setTimeout(async () => { S.ui[k] = ev.target.value; const at = ev.target.selectionStart; await draw(false); const el = document.querySelector(`[data-find="${k}"]`); if (el) { el.focus(); el.setSelectionRange(at, at); } }, 250);
});

/* One tooltip for every chart: follows the mouse, and shows on tap and on keyboard focus. */
const tip = $('#tip');
function showTip(ev) {
  const el = ev.target.closest && ev.target.closest('[data-tip]');
  if (!el) { tip.hidden = true; return; }
  const { tip: text, head, mood, tone, foot } = el.dataset, part = (tag, cls, ...inside) => { const x = document.createElement(tag); x.className = cls; x.append(...inside); return x; };
  tip.replaceChildren(...(head ? [part('b', 'tiphead', `${head} · `, part('span', tone, mood))] : []), text, ...(foot ? [part('cite', 'tipfoot', foot)] : [])); tip.hidden = false;
  const r = el.getBoundingClientRect(), x = ev.clientX ?? r.left + r.width / 2, y = ev.clientY ?? r.top;
  tip.style.left = Math.max(8, Math.min(innerWidth - tip.offsetWidth - 8, x - tip.offsetWidth / 2)) + 'px';
  tip.style.top = (y - tip.offsetHeight - 14 < 8 ? y + 18 : y - tip.offsetHeight - 14) + 'px';
}
addEventListener('pointermove', showTip); addEventListener('pointerdown', showTip); addEventListener('focusin', showTip); addEventListener('scroll', () => { tip.hidden = true; }, { passive: true });
addEventListener('hashchange', () => { S.ui = {}; draw(); });
setInterval(() => { if (S.token && S.home && document.visibilityState === 'visible') refresh(); }, 15 * 60e3);
setLang(S.lang);
draw();
