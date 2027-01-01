/**
 * QSD Radar engine. Paste this whole file into the Sheet: Extensions > Apps Script, then run "setUp" once.
 *
 * It keeps everything private in your own Google account: the Sheet you edit, and a Drive folder with the data the site shows.
 * The website and the Android app only get what a passcode allows. The crawler signs in with its own key.
 */
var ENGINE_VERSION = '1.1.0';
var BRANDS = ['snapdragon', 'qualcomm', 'dragonwing'];
var SECTIONS = {
  snapdragon: 'Snapdragon', qualcomm: 'Qualcomm', dragonwing: 'Dragonwing', competitors: 'Competitors',
  partners: 'Partners And Sponsors', indonesia: 'Indonesia Market', reports: 'Weekly Reports'
};
var TABS = {
  'Read Me': ['QSD Radar'],
  'Control': ['Setting', 'Value', 'What It Does'],
  'Access': ['Access ID', 'Name', 'Company', 'Role', 'Sections', 'Expires', 'Status', 'Created', 'Last Seen', 'Visits', 'Code Ends In', 'Code Hash'],
  'Sources': ['Name', 'Type', 'Region', 'Use', 'Address', 'Active', 'Last Result', 'Items', 'Last Checked', 'Notes'],
  'News': ['ID', 'Published (WIB)', 'Brand', 'Region', 'Headline', 'Source', 'Topic', 'Status', 'Sentiment', 'Link', 'Your Correction'],
  'Official Posts': ['ID', 'Date', 'Brand', 'Channel', 'Title', 'Summary', 'Link'],
  'Social Log': ['Date', 'Brand', 'Channel', 'Account', 'What Was Posted', 'Link', 'Status', 'Notes'],
  'Bulletins': ['ID', 'Week', 'Dates', 'Brand', 'Headline', 'Points', 'Watch Next'],
  'Daily Numbers': ['ID', 'Date', 'Brand', 'Region', 'Mentions', 'Share Of Voice %', 'Good', 'Neutral', 'Bad'],
  'Events': ['Event', 'Brand', 'Starts', 'Ends', 'Place', 'Certainty', 'Details', 'Details (Indonesian)', 'Details (Chinese)', 'Link', 'Status', 'Notes', 'Last Checked'],
  'Upcoming Tech': ['Technology', 'Brand', 'Expected', 'Stage', 'Details', 'Details (Indonesian)', 'Details (Chinese)', 'Link', 'Status', 'Notes', 'Last Checked'],
  'Milestones': ['Date', 'Brand', 'Milestone', 'Milestone (Indonesian)', 'Milestone (Chinese)', 'Type', 'Link', 'Status', 'Notes', 'Last Checked'],
  'Devices': ['Device', 'Maker', 'Type', 'Brand', 'Chip Or Solution', 'Sold In Indonesia', 'Launched', 'Price (Rp)', 'Link', 'Status', 'Last Checked', 'Notes'],
  'Online Partners': ['Partner', 'Platform', 'Type', 'What They Sell', 'Link', 'Status', 'Last Checked', 'Notes'],
  'Offline Stores': ['Store', 'Chain', 'Type', 'City', 'Province', 'Address', 'Phone', 'Status', 'Last Checked', 'Notes'],
  'Official Channels': ['Account', 'Brand', 'Country Or Region', 'Platform', 'Link', 'Followers', 'Last Post Seen', 'Activity', 'Official', 'Status', 'Last Checked', 'Notes'],
  'Partners And Sponsors': ['Name', 'Group', 'Brand', 'Deal', 'Deal (Indonesian)', 'Deal (Chinese)', 'Since', 'Until', 'Link', 'Status', 'Notes', 'Last Checked'],
  'Registrations': ['ID', 'Issued', 'Brand', 'Model', 'Type', 'Network', 'Local Content', 'Link', 'Likely Name', 'Likely Chip', 'Confidence', 'Reviewed By'],
  'Log': ['When (WIB)', 'What', 'Result', 'Details']
};
// Tabs the site reads straight from the Sheet: name -> [tab, section needed]. 'brand' means the row's own brand decides.
var TABLES = {
  events: ['Events', 'brand'], upcoming: ['Upcoming Tech', 'brand'], milestones: ['Milestones', 'brand'], social: ['Social Log', 'brand'],
  devices: ['Devices', 'indonesia'], online: ['Online Partners', 'indonesia'], stores: ['Offline Stores', 'indonesia'], channels: ['Official Channels', 'indonesia'],
  sponsors: ['Partners And Sponsors', 'partners']
};
var PRIVATE_COLUMNS = ['Notes', 'Code Hash'];
var CONTROL = [
  ['CRAWLER', 'On', 'On or Off. Off stops all collecting at the next run. The site keeps showing the last data.'],
  ['ALERT_EMAIL', 'On', 'On or Off. Sends important alerts to the owner of this Sheet.'],
  ['REPORT_EMAILS', '', 'Extra addresses for the weekly PDF, separated by commas. Empty means only you.'],
  ['PORTAL_URL', '', 'The address of the website. Used in e-mails and sign-in links.'],
  ['ALERT_NEGATIVE_MIN', 4, 'At least this many negative headlines in 24 hours before an alert is raised.'],
  ['ALERT_NEGATIVE_X', 2.5, 'And this many times the usual number.'],
  ['ALERT_VOLUME_MIN', 20, 'At least this many mentions in a day before a volume alert.'],
  ['ALERT_VOLUME_X', 2, 'And this many times the usual number.'],
  ['BLOCKED_SITES', '', 'Sites to ignore, separated by commas, for example example.com, other.net'],
  ['NEWS_ROWS', 4000, 'How many headlines to keep in the News tab. Older ones are removed from the Sheet.']
];
var ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
var MOOD = { Good: 1, Neutral: 0, Bad: -1 };

/* ---------- Plain functions, tested with node ---------- */

function cleanCode(s) { return String(s || '').toUpperCase().replace(/[^A-Z0-9]/g, '').replace(/^QSD(?=.{12}$)/, ''); }

function showCode(c) { return 'QSD-' + c.replace(/(.{4})(?=.)/g, '$1-'); }

function parseSections(v, role) {
  if (role === 'Admin' || /^\s*all\s*$/i.test(String(v))) return Object.keys(SECTIONS);
  var want = String(v || '').toLowerCase().split(/[,;\n]/).map(function (s) { return s.trim().replace('&', 'and'); });
  return Object.keys(SECTIONS).filter(function (k) { return want.indexOf(k) >= 0 || want.indexOf(SECTIONS[k].toLowerCase()) >= 0; });
}

function sectionNames(keys) {
  return keys.length === Object.keys(SECTIONS).length ? 'All' : keys.filter(function (k) { return SECTIONS[k]; }).map(function (k) { return SECTIONS[k]; }).join(', ');
}

/** 'Active', 'Off' or 'Expired' for an access row, on a given WIB day (yyyy-mm-dd). The last day still works. */
function accessState(row, today) {
  if (String(row.Status).trim().toLowerCase() !== 'active') return 'Off';
  var e = String(row.Expires || '').trim();
  if (e && !/^\d{4}-\d{2}-\d{2}$/.test(e)) return 'Off'; // an unreadable date must never mean "forever"
  return e && e < today ? 'Expired' : 'Active';
}

function rowsToObjects(values) {
  var head = (values[0] || []).map(function (h) { return String(h).trim(); });
  return values.slice(1).map(function (r, i) {
    var o = { _row: i + 2 };
    head.forEach(function (h, c) { if (h) o[h] = r[c] === null || r[c] === undefined ? '' : r[c]; });
    return o;
  }).filter(function (o) { return head.some(function (h) { return h && String(o[h]).trim() !== ''; }); });
}

/** Text that a spreadsheet would run as a formula is stored as plain text. */
function safeCell(v) { return typeof v === 'string' && /^[=+\-@\t\r]/.test(v) ? "'" + v : v; }

/** Rows of one Sheet tab as the site may see them. */
function publicRows(rows, need, sections) {
  if (need !== 'brand' && sections.indexOf(need) < 0) return null;
  return rows.filter(function (r) {
    if (/^hidden$/i.test(String(r.Status).trim())) return false;
    if (need !== 'brand') return true;
    var b = String(r.Brand).toLowerCase();
    return !BRANDS.some(function (x) { return b.indexOf(x) >= 0; }) || BRANDS.some(function (x) { return b.indexOf(x) >= 0 && sections.indexOf(x) >= 0; });
  }).map(function (r) {
    var o = {};
    Object.keys(r).forEach(function (k) { if (k !== '_row' && PRIVATE_COLUMNS.indexOf(k) < 0 && r[k] !== '') o[k] = r[k]; });
    return o;
  });
}

/** Which PDF files a viewer may open. Names look like QSD-Radar_2026-W52_snapdragon_en.pdf */
function mayOpen(name, sections) {
  var m = /^QSD-Radar_\d{4}-W\d{2}_([a-z]+)_(en|id|zh)\.pdf$/.exec(String(name));
  if (!m || sections.indexOf('reports') < 0) return false;
  return m[1] === 'all' ? BRANDS.every(function (b) { return sections.indexOf(b) >= 0; }) : sections.indexOf(m[1]) >= 0;
}

/** New rows go under the old ones; rows already there keep what you typed. Returns [rows to append, {rowIndex: values to rewrite}]. */
function mergeRows(existing, incoming, width, rewrite) {
  var at = {}, add = [], change = {};
  existing.forEach(function (r, i) { at[String(r[0])] = i; });
  incoming.forEach(function (r) {
    var k = String(r[0]), full = r.slice(0, width).map(safeCell);
    if (at[k] === undefined) { at[k] = -1; while (full.length < width) full.push(''); add.push(full); return; }
    if (rewrite && at[k] >= 0 && full.some(function (v, c) { return String(existing[at[k]][c]) !== String(r[c]); })) change[at[k]] = full;
  });
  return [add, change];
}

function patchMood(json, id, value) {
  var hit = false;
  ['news', 'top', 'trade'].forEach(function (list) {
    (json[list] || []).forEach(function (a) { if (a.id === id) { a.sn = value; a.by = 'admin'; hit = true; } });
  });
  return hit;
}

/* ---------- Google services ---------- */

function props() { return PropertiesService.getScriptProperties(); }
function book() { return SpreadsheetApp.openById(props().getProperty('SHEET_ID')); }
function tab(name) { var t = book().getSheetByName(name); if (!t) throw new Error('The "' + name + '" tab is missing. Run setUp again.'); return t; }
function wib(fmt, d) { return Utilities.formatDate(d || new Date(), 'Asia/Jakarta', fmt || 'yyyy-MM-dd HH:mm'); }

/** A tab as objects. Dates typed in the Sheet come back as yyyy-mm-dd text, as you see them. */
function read(name) {
  var t = tab(name), n = t.getLastRow();
  if (n < 2) return [];
  var v = t.getRange(1, 1, n, t.getLastColumn()).getValues();
  return rowsToObjects(v.map(function (r) { return r.map(function (c) { return c instanceof Date ? wib('yyyy-MM-dd', c) : c; }); }));
}

function column(t, header) {
  var h = t.getRange(1, 1, 1, t.getLastColumn()).getValues()[0].map(function (x) { return String(x).trim(); }), i = h.indexOf(header);
  if (i < 0) throw new Error('Column "' + header + '" is missing in the "' + t.getName() + '" tab.');
  return i + 1;
}

function settings() {
  var o = {};
  CONTROL.forEach(function (r) { o[r[0]] = r[1]; });
  read('Control').forEach(function (r) { if (r.Setting) o[String(r.Setting).trim()] = r.Value; });
  return o;
}

function setSetting(key, value) {
  var t = tab('Control'), row = read('Control').filter(function (r) { return String(r.Setting).trim() === key; })[0];
  if (row) t.getRange(row._row, column(t, 'Value')).setValue(value); else t.appendRow([key, value, '']);
}

function logLine(what, result, details) {
  var t = tab('Log');
  t.insertRowsAfter(1, 1);
  t.getRange(2, 1, 1, 4).setValues([[wib(), what, result, safeCell(String(details || '')).slice(0, 900)]]).setFontWeight('normal');
  if (t.getLastRow() > 600) t.deleteRows(501, t.getLastRow() - 500);
}

function folder() {
  var id = props().getProperty('DATA_FOLDER');
  if (id) { try { return DriveApp.getFolderById(id); } catch (e) { /* deleted: make a new one */ } }
  var f = DriveApp.createFolder('QSD Radar Data (Do Not Edit)');
  props().setProperty('DATA_FOLDER', f.getId());
  return f;
}

function fileNamed(name) { var it = folder().getFilesByName(name); return it.hasNext() ? it.next() : null; }

function putText(name, text) {
  var f = fileNamed(name);
  if (f) f.setContent(text); else folder().createFile(name, text, 'text/plain');
  cachePut('f:' + name, text);
}

function getText(name) {
  var hit = cacheGet('f:' + name);
  if (hit !== null) return hit;
  var f = fileNamed(name);
  if (!f) return null;
  var text = f.getBlob().getDataAsString('UTF-8');
  cachePut('f:' + name, text);
  return text;
}

/* The cache holds 100 KB per key, so longer texts are cut in parts. Chinese characters take three bytes. */
function cachePut(key, text) {
  var c = CacheService.getScriptCache(), n = Math.ceil(text.length / 30000) || 1, all = {};
  if (n > 40) { c.remove(key); return; }
  var stamp = Utilities.getUuid().slice(0, 8);
  for (var i = 0; i < n; i++) all[key + ':' + stamp + ':' + i] = text.substr(i * 30000, 30000);
  try { c.putAll(all, 21600); c.put(key, stamp + ':' + n, 21600); } catch (e) { c.remove(key); }
}

function cacheGet(key) {
  var c = CacheService.getScriptCache(), h = c.get(key);
  if (!h) return null;
  var p = h.split(':'), keys = [];
  for (var i = 0; i < Number(p[1]); i++) keys.push(key + ':' + p[0] + ':' + i);
  var got = c.getAll(keys), out = '';
  for (var j = 0; j < keys.length; j++) { if (got[keys[j]] === undefined || got[keys[j]] === null) return null; out += got[keys[j]]; }
  return out;
}

function sha(text) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, text, Utilities.Charset.UTF_8).map(function (b) { return ('0' + (b & 255).toString(16)).slice(-2); }).join('');
}

function randomText(n) {
  var out = '';
  while (out.length < n) {
    var bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, Utilities.getUuid() + Utilities.getUuid() + Date.now());
    for (var i = 0; i < bytes.length && out.length < n; i++) { var b = bytes[i] & 255; if (b < 248) out += ALPHABET[b % 31]; } // 248 = 8 x 31, so every letter is equally likely
  }
  return out;
}

function hashCode(code) { return sha(props().getProperty('SALT') + ':' + cleanCode(code)); }

/* ---------- Who may see what ---------- */

function accessRows() {
  var hit = cacheGet('access');
  if (hit !== null) return JSON.parse(hit);
  var rows = read('Access');
  cachePut('access', JSON.stringify(rows));
  CacheService.getScriptCache().put('access', CacheService.getScriptCache().get('access'), 60); // edits in the Sheet count within a minute
  return rows;
}

function person(row) {
  var role = String(row.Role).trim() === 'Admin' ? 'Admin' : 'Client';
  return { id: String(row['Access ID']), name: String(row.Name), company: String(row.Company), role: role, sections: parseSections(row.Sections, role), expires: String(row.Expires || '') };
}

function makeToken(row) {
  var body = row['Access ID'] + '.' + (Date.now() + 30 * 864e5);
  return body + '.' + sha(props().getProperty('SECRET') + '|' + body + '|' + row['Code Hash']);
}

/** The person behind a token. A changed passcode, a switched-off row or a passed date ends every session at once. */
function who(token) {
  var p = String(token || '').split('.');
  if (p.length !== 3 || Number(p[1]) < Date.now()) throw new Error('SIGN_IN');
  var row = accessRows().filter(function (r) { return String(r['Access ID']) === p[0]; })[0];
  if (!row || sha(props().getProperty('SECRET') + '|' + p[0] + '.' + p[1] + '|' + row['Code Hash']) !== p[2]) throw new Error('SIGN_IN');
  var s = accessState(row, wib('yyyy-MM-dd'));
  if (s !== 'Active') throw new Error(s === 'Expired' ? 'EXPIRED' : 'SWITCHED_OFF');
  return person(row);
}

function signIn(b) {
  var h = hashCode(b.code), row = cleanCode(b.code).length === 12 ? read('Access').filter(function (r) { return r['Code Hash'] === h; })[0] : null;
  if (!row) { Utilities.sleep(900); throw new Error('WRONG_CODE'); }
  var s = accessState(row, wib('yyyy-MM-dd'));
  if (s !== 'Active') throw new Error(s === 'Expired' ? 'EXPIRED' : 'SWITCHED_OFF');
  var t = tab('Access');
  t.getRange(row._row, column(t, 'Last Seen')).setValue(wib());
  t.getRange(row._row, column(t, 'Visits')).setValue(Number(row.Visits || 0) + 1);
  return { token: makeToken(row), me: person(row) };
}

function admin(token) { var me = who(token); if (me.role !== 'Admin') throw new Error('ADMIN_ONLY'); return me; }

/* ---------- What the website and the app ask for ---------- */

function home(me) {
  var out = { me: me, meta: JSON.parse(getText('meta.json') || 'null'), brands: {} };
  BRANDS.forEach(function (b) { if (me.sections.indexOf(b) >= 0) out.brands[b] = JSON.parse(getText('home_' + b + '.json') || 'null'); });
  out.events = tables(['events'], me).events;
  if (out.meta && me.role !== 'Admin') delete out.meta.sources;
  if (out.meta) out.meta.weeks = (out.meta.weeks || []).map(function (w) { w.files = w.files.filter(function (f) { return mayOpen(f, me.sections); }); return w; }).filter(function (w) { return w.files.length; });
  return out;
}

function section(name, me) {
  var file = { snapdragon: 'snapdragon', qualcomm: 'qualcomm', dragonwing: 'dragonwing', competitors: 'competitors', partners: 'partners', signals: 'signals' }[name];
  var need = name === 'signals' ? 'indonesia' : name;
  if (!file || me.sections.indexOf(need) < 0) throw new Error('NOT_ALLOWED');
  var data = JSON.parse(getText(file + '.json') || 'null');
  if (data && name === 'signals') {
    var mine = {};
    read('Registrations').forEach(function (r) { if (r['Likely Name'] || r['Likely Chip']) mine[r.ID] = [r['Likely Name'], r['Likely Chip'], r.Confidence, r['Reviewed By']]; });
    data.certs.forEach(function (c) { if (mine[c.id]) { c.name = mine[c.id][0]; c.chip = mine[c.id][1]; c.sure = mine[c.id][2] || ''; c.by = mine[c.id][3] ? 1 : 0; } });
  }
  if (data && name === 'competitors') data.list.forEach(function (x) { // the head-to-head mood only for brands this person may see
    Object.keys(x.versus || {}).forEach(function (b) { if (me.sections.indexOf(b) < 0) delete x.versus[b]; });
  });
  return data;
}

function tables(names, me) {
  var out = {};
  names.forEach(function (n) {
    var t = TABLES[n];
    if (!t) return;
    var key = 't:' + n, hit = cacheGet(key), rows = hit === null ? read(t[0]) : JSON.parse(hit);
    if (hit === null) { cachePut(key, JSON.stringify(rows)); var c = CacheService.getScriptCache(); c.put(key, c.get(key) || '', 300); }
    var r = publicRows(rows, t[1], me.sections);
    if (r) out[n] = r;
  });
  return out;
}

/* ---------- Admin ---------- */

function adminState() {
  var today = wib('yyyy-MM-dd'), c = settings();
  return {
    engine: ENGINE_VERSION, crawler: String(c.CRAWLER).toLowerCase() !== 'off', alertEmail: String(c.ALERT_EMAIL).toLowerCase() !== 'off', portal: String(c.PORTAL_URL || ''), sheet: 'https://docs.google.com/spreadsheets/d/' + props().getProperty('SHEET_ID'), sections: SECTIONS,
    access: read('Access').map(function (r) {
      var p = person(r);
      p.state = accessState(r, today); p.created = r.Created; p.seen = String(r['Last Seen'] || ''); p.visits = Number(r.Visits || 0); p.ends = String(r['Code Ends In'] || '');
      return p;
    }),
    log: read('Log').slice(0, 30).map(function (r) { return { at: String(r['When (WIB)']), what: r.What, result: r.Result, details: r.Details }; }),
    sources: read('Sources').map(function (r) { return { name: r.Name, active: !/^(no|off)$/i.test(String(r.Active)), result: String(r['Last Result'] || ''), items: r.Items, checked: String(r['Last Checked'] || '') }; })
  };
}

function checkDate(s) {
  s = String(s || '').trim();
  if (s && (!/^\d{4}-\d{2}-\d{2}$/.test(s) || isNaN(new Date(s + 'T00:00:00Z').getTime()))) throw new Error('BAD_DATE');
  return s;
}

function createAccess(b) {
  var name = String(b.name || '').trim(), role = b.role === 'Admin' ? 'Admin' : 'Client', sec = parseSections((b.sections || []).join(','), role);
  if (!name) throw new Error('NAME_NEEDED');
  if (!sec.length) throw new Error('SECTION_NEEDED');
  var code = randomText(12), id = 'A' + randomText(7), t = tab('Access');
  var row = { 'Access ID': id, Name: name, Company: String(b.company || '').trim(), Role: role, Sections: sectionNames(sec), Expires: checkDate(b.expires), Status: 'Active',
    Created: wib('yyyy-MM-dd'), 'Last Seen': '', Visits: 0, 'Code Ends In': code.slice(-4), 'Code Hash': hashCode(code) };
  var head = t.getRange(1, 1, 1, t.getLastColumn()).getValues()[0];
  t.appendRow(head.map(function (h) { return safeCell(row[String(h).trim()] === undefined ? '' : row[String(h).trim()]); }));
  forget('access');
  logLine('Access', 'Created', name + ' (' + row.Sections + ')');
  return { id: id, code: showCode(code) };
}

function updateAccess(b, me) {
  var t = tab('Access'), row = read('Access').filter(function (r) { return String(r['Access ID']) === String(b.id); })[0], out = {};
  if (!row) throw new Error('NOT_FOUND');
  function set(h, v) { t.getRange(row._row, column(t, h)).setValue(safeCell(v)); }
  if (me && me.id === String(b.id) && (b.active === false || (b.role && b.role !== 'Admin') || b.expires)) throw new Error('OWN_ACCESS'); // nobody can lock themselves out by accident
  if (b.name !== undefined) { if (!String(b.name).trim()) throw new Error('NAME_NEEDED'); set('Name', String(b.name).trim()); }
  if (b.company !== undefined) set('Company', String(b.company).trim());
  if (b.role !== undefined) set('Role', b.role === 'Admin' ? 'Admin' : 'Client');
  if (b.sections !== undefined) { var sec = parseSections(b.sections.join(','), b.role || row.Role); if (!sec.length) throw new Error('SECTION_NEEDED'); set('Sections', sectionNames(sec)); }
  if (b.expires !== undefined) set('Expires', checkDate(b.expires));
  if (b.active !== undefined) set('Status', b.active ? 'Active' : 'Off');
  if (b.newCode) { var code = randomText(12); set('Code Hash', hashCode(code)); set('Code Ends In', code.slice(-4)); out.code = showCode(code); }
  forget('access');
  logLine('Access', b.active === false ? 'Switched Off' : b.newCode ? 'New Code' : 'Changed', row.Name);
  return out;
}

function forget(key) { CacheService.getScriptCache().remove(key); }

function correct(b) {
  if ([1, 0, -1].indexOf(b.value) < 0) throw new Error('BAD_REQUEST');
  var t = tab('News'), key = String(b.article) + ':' + String(b.brand), n = t.getLastRow();
  var ids = n > 1 ? t.getRange(2, column(t, 'ID'), n - 1, 1).getValues().map(function (r) { return String(r[0]); }) : [], i = ids.indexOf(key);
  if (i < 0) throw new Error('NOT_FOUND');
  t.getRange(i + 2, column(t, 'Your Correction')).setValue(b.value === 1 ? 'Good' : b.value === 0 ? 'Neutral' : 'Bad');
  var file = b.brand + '.json', json = JSON.parse(getText(file) || 'null');
  if (json && patchMood(json, String(b.article), b.value)) putText(file, JSON.stringify(json));
  logLine('Correction', b.value === 1 ? 'Good' : b.value === 0 ? 'Neutral' : 'Bad', t.getRange(i + 2, column(t, 'Headline')).getValue());
  return {};
}

function addSocial(b) {
  if (!String(b.text || '').trim()) throw new Error('TEXT_NEEDED');
  if (b.link && !/^https:\/\/[^\s"'<>]+$/.test(b.link)) throw new Error('BAD_LINK');
  tab('Social Log').appendRow([checkDate(b.date) || wib('yyyy-MM-dd'), SECTIONS[b.brand] || 'Snapdragon', String(b.channel || ''), String(b.account || ''), String(b.text).slice(0, 600), String(b.link || ''), 'Verified', ''].map(safeCell));
  forget('t:social');
  return {};
}

function setCrawler(on, by) {
  setSetting('CRAWLER', on ? 'On' : 'Off');
  logLine('Crawler', on ? 'Switched On' : 'Switched Off', by);
  return { crawler: on };
}

/* ---------- The crawler ---------- */

function crawlState() {
  var c = settings(), fixes = {};
  read('News').forEach(function (r) { var v = MOOD[String(r['Your Correction']).trim()]; if (v !== undefined) fixes[r.ID] = v; });
  var conf = {};
  ['ALERT_NEGATIVE_MIN', 'ALERT_NEGATIVE_X', 'ALERT_VOLUME_MIN', 'ALERT_VOLUME_X', 'BLOCKED_SITES'].forEach(function (k) { conf[k] = c[k]; });
  var src = read('Sources').map(function (r) { var o = {}; ['Name', 'Type', 'Region', 'Use', 'Address', 'Active'].forEach(function (k) { o[k] = String(r[k] === undefined ? '' : r[k]); }); return o; });
  return { enabled: String(c.CRAWLER).trim().toLowerCase() !== 'off', config: conf, sources: src, corrections: fixes, events: publicRows(read('Events'), 'brand', BRANDS), state: getText('state.txt') || '' };
}

function appendNew(name, rows, rewrite) {
  if (!rows || !rows.length) return 0;
  var t = tab(name), width = rows[0].length, n = t.getLastRow();
  var old = n > 1 ? t.getRange(2, 1, n - 1, width).getValues().map(function (r) { return r.map(function (c) { return c instanceof Date ? wib('yyyy-MM-dd', c) : c; }); }) : [];
  var m = mergeRows(old, rows, width, rewrite), add = m[0], change = m[1];
  Object.keys(change).forEach(function (i) { t.getRange(Number(i) + 2, 1, 1, width).setValues([change[i]]); });
  if (add.length) {
    var need = n + add.length - t.getMaxRows();
    if (need > 0) t.insertRowsAfter(t.getMaxRows(), need + 200);
    t.getRange(Math.max(n, 1) + 1, 1, add.length, width).setNumberFormat('@').setValues(add);
    t.getRange(2, 1, t.getLastRow() - 1, t.getLastColumn()).sort({ column: 2, ascending: false });
  }
  return add.length;
}

function crawlPush(b) {
  putText('state.txt', b.state);
  Object.keys(b.payloads).forEach(function (k) { if (/^[a-z_]+$/.test(k)) putText(k + '.json', b.payloads[k]); });
  var rows = b.rows || {}, added = {};
  added.News = appendNew('News', rows.News, false);
  added['Official Posts'] = appendNew('Official Posts', rows['Official Posts'], false);
  added.Bulletins = appendNew('Bulletins', rows.Bulletins, true);
  appendNew('Registrations', rows.Registrations, false);
  dailyNumbers(rows['Daily Numbers']);
  var t = tab('News'), keep = Number(settings().NEWS_ROWS) || 4000;
  if (t.getLastRow() - 1 > keep) t.deleteRows(keep + 2, t.getLastRow() - 1 - keep);
  sourceResults(b.sources || []);
  if (b.alerts && b.alerts.length) mailAlerts(b.alerts);
  var l = b.log || {};
  logLine('Crawl', (l.failed || []).length ? 'Done, Some Sources Failed' : 'Done', (l.new || 0) + ' new stories in ' + (l.seconds || 0) + ' s' + ((l.failed || []).length ? '. Failed: ' + l.failed.join(', ') : ''));
  props().setProperty('LAST_CRAWL', String(Date.now()));
  return { added: added };
}

function dailyNumbers(rows) {
  if (!rows || !rows.length) return;
  var t = tab('Daily Numbers'), w = TABS['Daily Numbers'].length, n = t.getLastRow(), all = {};
  if (n > 1) t.getRange(2, 1, n - 1, w).getValues().forEach(function (r) { all[r[0]] = r.map(function (c) { return c instanceof Date ? wib('yyyy-MM-dd', c) : c; }); });
  rows.forEach(function (r) { all[r[0]] = r; });
  var out = Object.keys(all).sort().reverse().slice(0, 2600).map(function (k) { return all[k]; });
  if (out.length + 1 > t.getMaxRows()) t.insertRowsAfter(t.getMaxRows(), out.length + 100 - t.getMaxRows());
  t.getRange(2, 1, out.length, w).setValues(out);
}

function sourceResults(list) {
  var t = tab('Sources'), rows = read('Sources'), at = {}, c = ['Last Result', 'Items', 'Last Checked'].map(function (h) { return column(t, h); }), now = wib();
  rows.forEach(function (r) { at[String(r.Name).trim().toLowerCase()] = r._row; });
  list.forEach(function (s) {
    var row = at[s.name.toLowerCase()];
    if (!row) { t.appendRow([s.name, 'Built In', '', '', '', 'Yes', '', '', '', '']); row = t.getLastRow(); }
    t.getRange(row, c[0], 1, 3).setValues([[s.ok ? 'OK' : 'Failed: ' + s.error, s.n, now]]);
  });
}

function owner() { return Session.getEffectiveUser().getEmail(); }

function mailAlerts(list) {
  var c = settings(), big = list.filter(function (a) { return a.level !== 'info'; });
  if (!big.length || String(c.ALERT_EMAIL).toLowerCase() === 'off') return;
  var body = big.map(function (a) { return a.title.en + (a.text ? '\n' + a.text : '') + (a.url ? '\n' + a.url : ''); }).join('\n\n');
  MailApp.sendEmail({ to: owner(), name: 'QSD Radar', subject: 'QSD Radar: ' + (big.length === 1 ? big[0].title.en : big.length + ' New Alerts'),
    body: body + '\n\n' + (c.PORTAL_URL ? 'Open the radar: ' + c.PORTAL_URL + '\n' : '') + 'To stop these e-mails, set ALERT_EMAIL to Off in the Control tab.' });
}

function crawlFile(b) {
  if (!/^QSD-Radar_\d{4}-W\d{2}_[a-z]+_(en|id|zh)\.pdf$/.test(b.name)) throw new Error('BAD_REQUEST');
  var old = fileNamed(b.name);
  if (old) old.setTrashed(true); // only this engine's own earlier copy of the same report
  folder().createFile(Utilities.newBlob(Utilities.base64Decode(b.data), 'application/pdf', b.name));
  if (b.last) {
    var c = settings(), f = fileNamed('QSD-Radar_' + b.week + '_all_en.pdf');
    var extra = String(c.REPORT_EMAILS || '').split(/[,;\s]+/).filter(function (x) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(x); });
    if (f) MailApp.sendEmail({ to: owner(), bcc: extra.join(','), name: 'QSD Radar', subject: 'QSD Radar Weekly Report ' + b.week, attachments: [f.getBlob()],
      body: 'The weekly report for Snapdragon, Qualcomm and Dragonwing is attached.' + (c.PORTAL_URL ? '\n\nIndonesian and Chinese versions are on the site: ' + c.PORTAL_URL : '') });
    logLine('Weekly Report', 'Saved', b.week);
  }
  return {};
}

/* ---------- Requests ---------- */

function route(b) {
  switch (b.action) {
    case 'signin': return signIn(b);
    case 'home': return home(who(b.token));
    case 'section': return { data: section(b.name, who(b.token)) };
    case 'tables': return { tables: tables(b.names || [], who(b.token)) };
    case 'file':
      if (!mayOpen(b.name, who(b.token).sections)) throw new Error('NOT_ALLOWED');
      var f = fileNamed(b.name);
      if (!f) throw new Error('NOT_FOUND');
      return { data: Utilities.base64Encode(f.getBlob().getBytes()) };
    case 'admin_state': admin(b.token); return adminState();
    case 'access_create': admin(b.token); return locked(function () { return createAccess(b); });
    case 'access_update': var me = admin(b.token); return locked(function () { return updateAccess(b, me); });
    case 'correct': admin(b.token); return locked(function () { return correct(b); });
    case 'social_add': admin(b.token); return locked(function () { return addSocial(b); });
    case 'crawler': var by = admin(b.token); return locked(function () { return setCrawler(!!b.on, by.name); });
    case 'crawl_state': case 'crawl_push': case 'crawl_file':
      if (!b.key || b.key !== props().getProperty('CRAWLER_KEY')) throw new Error('UNAUTHORIZED');
      return b.action === 'crawl_state' ? crawlState() : locked(function () { return b.action === 'crawl_push' ? crawlPush(b) : crawlFile(b); });
  }
  throw new Error('BAD_REQUEST');
}

function locked(fn) {
  var l = LockService.getScriptLock();
  l.waitLock(60000);
  try { return fn(); } finally { SpreadsheetApp.flush(); l.releaseLock(); }
}

var KNOWN = /^(SIGN_IN|WRONG_CODE|EXPIRED|SWITCHED_OFF|NOT_ALLOWED|NOT_FOUND|ADMIN_ONLY|BAD_REQUEST|UNAUTHORIZED|BAD_DATE|BAD_LINK|NAME_NEEDED|SECTION_NEEDED|TEXT_NEEDED|OWN_ACCESS)$/;

function answer(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

function doPost(e) {
  try {
    var b = JSON.parse(e.postData.contents), out = route(b);
    out.ok = true;
    return answer(out);
  } catch (err) {
    var m = String(err && err.message || err);
    if (!KNOWN.test(m)) { console.error(m, err && err.stack); m = 'ENGINE_ERROR'; } // details stay in your own Apps Script log
    return answer({ ok: false, error: m });
  }
}

function doGet() { return answer({ ok: true, app: 'QSD Radar', engine: ENGINE_VERSION, ready: !!props().getProperty('CRAWLER_KEY') }); }

/* ---------- Set-up and the menu in the Sheet ---------- */

function onOpen() {
  SpreadsheetApp.getUi().createMenu('QSD Radar').addItem('Set Up', 'setUp').addItem('Create Access Code', 'menuCreate').addItem('New Admin Code', 'menuAdmin').addSeparator()
    .addItem('Stop Crawler', 'stopCrawler').addItem('Start Crawler', 'startCrawler').addSeparator().addItem('Show Crawler Key', 'menuKey').addItem('Refresh The Site Now', 'refreshSite').addToUi();
}

/** Run once after pasting. Safe to run again: it only adds what is missing. */
function setUp() {
  var ss = SpreadsheetApp.getActiveSpreadsheet(), p = props();
  p.setProperty('SHEET_ID', ss.getId());
  ss.setSpreadsheetTimeZone('Asia/Jakarta');
  if (!p.getProperty('SALT')) p.setProperty('SALT', randomText(32));
  if (!p.getProperty('SECRET')) p.setProperty('SECRET', randomText(48));
  if (!p.getProperty('CRAWLER_KEY')) p.setProperty('CRAWLER_KEY', randomText(40));
  Object.keys(TABS).forEach(function (name) {
    var t = ss.getSheetByName(name) || ss.insertSheet(name, ss.getSheets().length), have = t.getLastColumn() ? t.getRange(1, 1, 1, t.getLastColumn()).getValues()[0].map(String) : [];
    if (name === 'Read Me') return;
    TABS[name].forEach(function (h) { if (have.indexOf(h) < 0) { have.push(h); t.getRange(1, have.length).setValue(h).setFontWeight('bold'); } });
    t.setFrozenRows(1);
  });
  var known = read('Control').map(function (r) { return String(r.Setting).trim(); });
  CONTROL.forEach(function (r) { if (known.indexOf(r[0]) < 0) tab('Control').appendRow(r); });
  folder();
  var text = 'Crawler key (for GitHub, secret CRAWLER_KEY):\n' + p.getProperty('CRAWLER_KEY');
  if (!read('Access').some(function (r) { return r.Role === 'Admin' && accessState(r, wib('yyyy-MM-dd')) === 'Active'; })) {
    text = 'Your admin passcode (shown only once, keep it safe):\n' + createAccess({ name: 'Admin', company: '', role: 'Admin', sections: ['All'] }).code + '\n\n' + text;
  }
  show('QSD Radar Is Set Up', text);
}

function show(title, text) {
  try { SpreadsheetApp.getUi().alert(title, text, SpreadsheetApp.getUi().ButtonSet.OK); } catch (e) { console.log(title + '\n' + text); } // from the script editor there is no window: read it in the log
}

function menuCreate() {
  var ui = SpreadsheetApp.getUi(), a = ui.prompt('Create Access Code', 'Who is it for?', ui.ButtonSet.OK_CANCEL);
  if (a.getSelectedButton() !== ui.Button.OK || !a.getResponseText().trim()) return;
  var b = ui.prompt('Sections', 'Type All, or some of: ' + Object.keys(SECTIONS).map(function (k) { return SECTIONS[k]; }).join(', '), ui.ButtonSet.OK_CANCEL);
  if (b.getSelectedButton() !== ui.Button.OK) return;
  var d = ui.prompt('Last Day', 'Last day it works, as 2027-06-30. Leave empty for no end date.', ui.ButtonSet.OK_CANCEL);
  if (d.getSelectedButton() !== ui.Button.OK) return;
  var all = /^\s*all\s*$/i.test(b.getResponseText());
  try {
    var r = locked(function () { return createAccess({ name: a.getResponseText(), sections: all ? ['All'] : parseSections(b.getResponseText()), expires: d.getResponseText() }); });
    show('Passcode For ' + a.getResponseText(), r.code + '\n\nIt is shown only once.');
  } catch (e) { show('Not Created', e.message === 'BAD_DATE' ? 'Please type the date like 2027-06-30.' : e.message === 'SECTION_NEEDED' ? 'No section name was recognized.' : e.message); }
}

function menuAdmin() { show('New Admin Passcode', locked(function () { return createAccess({ name: 'Admin', role: 'Admin', sections: ['All'] }).code; }) + '\n\nIt is shown only once. Older admin codes keep working until you switch them off in the Access tab.'); }
function menuKey() { show('Crawler Key', props().getProperty('CRAWLER_KEY') || 'Run Set Up first.'); }
function stopCrawler() { setCrawler(false, 'Sheet menu'); show('Crawler Stopped', 'Nothing new is collected from the next run on. The site keeps showing the last data.'); }
function startCrawler() { setCrawler(true, 'Sheet menu'); show('Crawler Started', 'It collects again at the next run, within three hours.'); }
function refreshSite() { Object.keys(TABLES).forEach(function (n) { forget('t:' + n); }); forget('access'); show('Done', 'Your edits in the Sheet are now live.'); }

if (typeof module !== 'undefined') module.exports = {};
