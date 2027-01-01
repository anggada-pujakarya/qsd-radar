const assert = require('assert'), { make } = require('./fake-google');
let n = 0;
const test = (name, fn) => { try { fn(); n++; } catch (e) { console.error('FAILED: ' + name + '\n', e); process.exitCode = 1; } };
const boot = () => { const g = make(); g.ctx.setUp(); const code = /QSD-\S+/.exec(g.alerts.join('\n'))[0]; g.admin = g.post({ action: 'signin', code }).token; g.key = g.props.CRAWLER_KEY; g.adminCode = code; return g; };
const news = id => ({ id, t: 'x', sn: -1 });
const push = (g, extra = {}) => g.post({
  action: 'crawl_push', key: g.key, state: 'STATE', sources: [{ name: 'detikInet', ok: true, n: 5, error: '' }, { name: 'XDA', ok: false, n: 0, error: 'HTTP 403' }], alerts: [], log: { new: 2, failed: ['XDA'], seconds: 9 },
  payloads: {
    ...Object.fromEntries(['snapdragon', 'qualcomm', 'dragonwing'].flatMap(b => [[b, JSON.stringify({ brand: b, news: [news('a1')], top: [news('a1')] })], ['home_' + b, JSON.stringify({ brand: b, secret: 'only-' + b })]])),
    competitors: JSON.stringify({ list: [{ k: 'mediatek', versus: { snapdragon: { n: 1 }, qualcomm: { n: 2 } } }] }), partners: '{"list":[]}', signals: JSON.stringify({ certs: [{ id: 'redmi1', model: '1' }], leaks: [] }),
    meta: JSON.stringify({ at: 'now', sources: [1], weeks: [{ id: '2026-W52', files: ['QSD-Radar_2026-W52_snapdragon_en.pdf', 'QSD-Radar_2026-W52_qualcomm_en.pdf', 'QSD-Radar_2026-W52_all_en.pdf'] }] })
  },
  rows: {
    News: [['a1:snapdragon', '2026-12-30 09:00', 'Snapdragon', 'Global', '=HYPERLINK("bad")', 'XDA', 'Launch', 'Rumor', 'Bad', 'https://x'], ['a2:qualcomm', '2026-12-30 10:00', 'Qualcomm', 'Global', 'Newer', 'XDA', 'Launch', 'Rumor', 'Good', 'https://y']],
    'Daily Numbers': [['2026-12-29:snapdragon:id', '2026-12-29', 'Snapdragon', 'Indonesia', 30, 50, 1, 2, 3]], Registrations: [['redmi1', '2026-12-23', 'Redmi', '1', 'Smartphone', '4G', '38%', 'https://t']]
  }, ...extra
});
const client = (g, sections, more = {}) => { const r = g.post({ action: 'access_create', token: g.admin, name: 'Client', company: 'Co', sections, ...more }); return { ...r, token: g.post({ action: 'signin', code: r.code }).token }; };

test('set-up makes every tab, one admin code, and can run twice', () => {
  const g = boot(); const before = g.rows('Access').length; g.ctx.setUp();
  assert.equal(g.rows('Access').length, before); assert.equal(g.rows('Control').length, 10); assert.ok(g.key.length === 40);
});
test('codes: wrong, sloppy typing, never stored in clear', () => {
  const g = boot();
  assert.equal(g.post({ action: 'signin', code: 'QSD-AAAA-AAAA-AAAA' }).error, 'WRONG_CODE'); assert.equal(g.post({ action: 'signin', code: '' }).error, 'WRONG_CODE');
  assert.ok(g.post({ action: 'signin', code: ' ' + g.adminCode.toLowerCase().replace(/-/g, ' ') }).token);
  assert.ok(!JSON.stringify(g.sheets.map(s => s.rows)).includes(g.adminCode.slice(4)));
});
test('a client gets only their sections, everywhere', () => {
  const g = boot(); push(g); const c = client(g, ['Snapdragon', 'reports']);
  const h = g.post({ action: 'home', token: c.token });
  assert.deepEqual(Object.keys(h.brands), ['snapdragon']); assert.ok(!JSON.stringify(h).includes('only-qualcomm')); assert.equal(h.meta.sources, undefined);
  assert.deepEqual(h.meta.weeks[0].files, ['QSD-Radar_2026-W52_snapdragon_en.pdf']);
  assert.ok(g.post({ action: 'section', name: 'snapdragon', token: c.token }).data);
  for (const s of ['qualcomm', 'dragonwing', 'competitors', 'partners', 'signals', 'state', 'home_qualcomm']) assert.equal(g.post({ action: 'section', name: s, token: c.token }).error, 'NOT_ALLOWED', s);
  assert.deepEqual(Object.keys(g.post({ action: 'tables', names: ['devices', 'stores', 'sponsors', 'events'], token: c.token }).tables), ['events']);
  for (const a of ['admin_state', 'access_create', 'access_update', 'correct', 'crawler', 'social_add']) assert.equal(g.post({ action: a, token: c.token, id: 'x', on: false }).error, 'ADMIN_ONLY', a);
});
test('head-to-head mood is hidden for brands a client may not see', () => {
  const g = boot(); push(g); const c = client(g, ['competitors', 'snapdragon']);
  assert.deepEqual(Object.keys(g.post({ action: 'section', name: 'competitors', token: c.token }).data.list[0].versus), ['snapdragon']);
});
test('sheet rows: other brands, hidden rows and private columns stay private', () => {
  const g = boot(); const c = client(g, ['snapdragon']);
  const t = g.ss.getSheetByName('Events');
  t.appendRow(['Summit', 'Snapdragon', '2027-09-21', '', '', 'Expected', '', '', '', '', 'Please Check', 'private note']); t.appendRow(['Earnings', 'Qualcomm', '2027-02-03']); t.appendRow(['CES', 'All', '2027-01-06']); t.appendRow(['Old', 'Snapdragon', '2027-01-06', '', '', '', '', '', '', '', 'Hidden']);
  const r = g.post({ action: 'tables', names: ['events'], token: c.token }).tables.events;
  assert.deepEqual(r.map(x => x.Event), ['Summit', 'CES']); assert.ok(!JSON.stringify(r).includes('private note')); assert.equal(r[0].Status, 'Please Check');
});
test('switching off, expiry and a new code end sessions', () => {
  const g = boot(); let c = client(g, ['snapdragon'], { expires: '2099-01-01' });
  assert.ok(g.post({ action: 'home', token: c.token }).ok);
  g.post({ action: 'access_update', token: g.admin, id: c.id, active: false }); assert.equal(g.post({ action: 'home', token: c.token }).error, 'SWITCHED_OFF'); assert.equal(g.post({ action: 'signin', code: c.code }).error, 'SWITCHED_OFF');
  g.post({ action: 'access_update', token: g.admin, id: c.id, active: true, expires: '2020-01-01' }); assert.equal(g.post({ action: 'home', token: c.token }).error, 'EXPIRED');
  const again = g.post({ action: 'access_update', token: g.admin, id: c.id, expires: '', newCode: true }); assert.equal(g.post({ action: 'home', token: c.token }).error, 'SIGN_IN'); assert.equal(g.post({ action: 'signin', code: c.code }).error, 'WRONG_CODE'); assert.ok(g.post({ action: 'signin', code: again.code }).ok);
});
test('forged or stale tokens fail', () => {
  const g = boot(), p = g.admin.split('.');
  for (const t of ['', 'a.b.c', p[0] + '.' + (Number(p[1]) + 1) + '.' + p[2], [p[0], p[1], ''].join('.'), undefined]) assert.equal(g.post({ action: 'home', token: t }).error, 'SIGN_IN');
  g.setClock(() => new Date(Date.now() + 31 * 864e5)); assert.equal(g.post({ action: 'home', token: g.admin }).error, 'SIGN_IN');
});
test('an unreadable expiry date never means forever', () => { const g = boot(); assert.equal(g.ctx.accessState({ Status: 'Active', Expires: 'June 2027' }, '2026-12-30'), 'Off'); assert.equal(g.ctx.accessState({ Status: 'Active', Expires: '2026-12-30' }, '2026-12-30'), 'Active'); });
test('an admin cannot lock themselves out', () => { const g = boot(), id = g.rows('Access')[0]['Access ID']; assert.equal(g.post({ action: 'access_update', token: g.admin, id, active: false }).error, 'OWN_ACCESS'); });
test('bad input is refused', () => {
  const g = boot(), t = g.admin;
  assert.equal(g.post({ action: 'access_create', token: t, name: ' ', sections: ['All'] }).error, 'NAME_NEEDED'); assert.equal(g.post({ action: 'access_create', token: t, name: 'A', sections: ['nothing'] }).error, 'SECTION_NEEDED');
  assert.equal(g.post({ action: 'access_create', token: t, name: 'A', sections: ['All'], expires: '2027-13-40' }).error, 'BAD_DATE'); assert.equal(g.post({ action: 'social_add', token: t, text: 'x', link: 'javascript:alert(1)' }).error, 'BAD_LINK');
  assert.equal(g.post('not json').error, 'ENGINE_ERROR'); assert.equal(g.post({ action: 'nope' }).error, 'BAD_REQUEST');
});
test('the crawler needs its key and cannot be fooled by an empty one', () => { const g = make(); for (const key of ['', null, undefined, 'x']) assert.equal(g.post({ action: 'crawl_state', key }).error, 'UNAUTHORIZED'); });
test('a crawl fills the Sheet once, newest first, formulas defused', () => {
  const g = boot(); push(g); push(g); const r = g.rows('News');
  assert.deepEqual(r.map(x => x.ID), ['a2:qualcomm', 'a1:snapdragon']); assert.equal(r[1].Headline, '=HYPERLINK("bad")');
  assert.equal(g.rows('Daily Numbers').length, 1); assert.equal(g.rows('Sources').find(x => x.Name === 'XDA')['Last Result'], 'Failed: HTTP 403'); assert.equal(g.post({ action: 'crawl_state', key: g.key }).state, 'STATE');
});
test('a correction reaches the Sheet, the site and the next crawl', () => {
  const g = boot(); push(g); assert.ok(g.post({ action: 'correct', token: g.admin, article: 'a1', brand: 'snapdragon', value: 1 }).ok);
  const a = g.post({ action: 'section', name: 'snapdragon', token: g.admin }).data.news[0]; assert.deepEqual([a.sn, a.by], [1, 'admin']);
  assert.equal(JSON.stringify(g.post({ action: 'crawl_state', key: g.key }).corrections), '{"a1:snapdragon":1}'); push(g); assert.equal(g.rows('News').find(x => x.ID === 'a1:snapdragon')['Your Correction'], 'Good');
  assert.equal(g.post({ action: 'correct', token: g.admin, article: 'zz', brand: 'snapdragon', value: 1 }).error, 'NOT_FOUND'); assert.equal(g.post({ action: 'correct', token: g.admin, article: 'a1', brand: 'snapdragon', value: 5 }).error, 'BAD_REQUEST');
});
test('the crawler switch works from the app and the Sheet', () => {
  const g = boot(); assert.equal(g.post({ action: 'crawl_state', key: g.key }).enabled, true); g.post({ action: 'crawler', token: g.admin, on: false }); assert.equal(g.post({ action: 'crawl_state', key: g.key }).enabled, false);
  g.ctx.startCrawler(); assert.equal(g.post({ action: 'crawl_state', key: g.key }).enabled, true);
});
test('your notes on a registration reach the site', () => {
  const g = boot(); push(g); const t = g.ss.getSheetByName('Registrations'); t.getRange(2, 9, 1, 2).setValues([['Redmi 17', 'Snapdragon 4 Gen 4']]); push(g);
  const c = g.post({ action: 'section', name: 'signals', token: g.admin }).data.certs[0]; assert.deepEqual([c.name, c.chip], ['Redmi 17', 'Snapdragon 4 Gen 4']);
  assert.equal(c.by, 0); t.getRange(1, 11, 1, 2).setValues([['Confidence', 'Reviewed By']]); t.getRange(2, 11, 1, 2).setValues([['Low', 'A Reviewer']]); push(g);
  const sent = JSON.stringify(g.post({ action: 'section', name: 'signals', token: g.admin })); assert.ok(sent.includes('"sure":"Low"') && sent.includes('"by":1') && !sent.includes('A Reviewer'));
});
test('alerts are mailed to the owner unless switched off; info alerts never are', () => {
  const g = boot(), a = l => [{ level: l, title: { en: 'Risk' }, text: 't', url: 'u' }]; push(g, { alerts: a('high') }); assert.equal(g.mails.length, 1); assert.equal(g.mails[0].to, 'owner@example.com'); push(g, { alerts: a('info') }); assert.equal(g.mails.length, 1);
  g.ctx.setSetting('ALERT_EMAIL', 'Off'); push(g, { alerts: a('high') }); assert.equal(g.mails.length, 1);
});
test('weekly PDF: saved, mailed, and opened only by those allowed', () => {
  const g = boot(); push(g); const data = Buffer.from([37, 80, 68, 70, 255, 0]).toString('base64'); g.ctx.setSetting('REPORT_EMAILS', 'a@b.co, nonsense');
  for (const who of ['snapdragon', 'all']) assert.ok(g.post({ action: 'crawl_file', key: g.key, name: `QSD-Radar_2026-W52_${who}_en.pdf`, data, week: '2026-W52', last: who === 'all' }).ok);
  assert.equal(g.mails[0].bcc, 'a@b.co'); assert.equal(g.post({ action: 'crawl_file', key: g.key, name: '../x.pdf', data }).error, 'BAD_REQUEST');
  const c = client(g, ['snapdragon', 'reports']), d = client(g, ['snapdragon']); assert.equal(g.post({ action: 'file', token: c.token, name: 'QSD-Radar_2026-W52_snapdragon_en.pdf' }).data, data);
  assert.equal(g.post({ action: 'file', token: c.token, name: 'QSD-Radar_2026-W52_all_en.pdf' }).error, 'NOT_ALLOWED'); assert.equal(g.post({ action: 'file', token: d.token, name: 'QSD-Radar_2026-W52_snapdragon_en.pdf' }).error, 'NOT_ALLOWED'); assert.equal(g.post({ action: 'file', token: g.admin, name: 'state.txt' }).error, 'NOT_ALLOWED');
});
test('big Chinese texts survive the cache limits', () => { const g = boot(), t = '骁龙芯片'.repeat(60000); g.ctx.putText('big.json', t); assert.equal(g.ctx.getText('big.json'), t); });
console.log(n + ' engine tests passed');
