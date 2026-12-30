// Just enough of Google Apps Script to run the real Code.gs in node, with Google's limits enforced where the engine could hit them.
const fs = require('fs'), vm = require('vm'), crypto = require('crypto'), path = require('path');

class Range {
  constructor(s, r, c, h, w) { Object.assign(this, { s, r, c, h, w }); if (r < 1 || c < 1 || h < 1 || w < 1) throw new Error('The number of rows in the range must be at least 1.'); }
  each(fn) { for (let i = 0; i < this.h; i++) for (let j = 0; j < this.w; j++) fn(this.r - 1 + i, this.c - 1 + j, i, j); return this; }
  getValues() { const o = []; for (let i = 0; i < this.h; i++) o.push(Array.from({ length: this.w }, (_, j) => (this.s.rows[this.r - 1 + i] || [])[this.c - 1 + j] ?? '')); return o; }
  getValue() { return this.getValues()[0][0]; }
  setValues(v) {
    if (v.length !== this.h || v.some(r => r.length !== this.w)) throw new Error(`The number of rows or columns in the data does not match the range (${v.length}x${v[0] && v[0].length} into ${this.h}x${this.w}).`);
    if (this.r + this.h - 1 > this.s.max) throw new Error('The coordinates of the range are outside the dimensions of the sheet.');
    return this.each((r, c, i, j) => this.s.set(r, c, v[i][j]));
  }
  setValue(v) { return this.each((r, c) => this.s.set(r, c, v)); }
  setFontWeight() { return this; } setNumberFormat() { return this; }
  sort(o) { const k = o.column - 1, a = this.s.rows.splice(this.r - 1, this.h); a.sort((x, y) => (String(x[k]) < String(y[k]) ? -1 : String(x[k]) > String(y[k]) ? 1 : 0) * (o.ascending ? 1 : -1)); this.s.rows.splice(this.r - 1, 0, ...a); return this; }
}
class Sheet {
  constructor(name) { this.name = name; this.rows = []; this.max = 1000; }
  set(r, c, v) { while (this.rows.length <= r) this.rows.push([]); if (typeof v === 'string') { if (v[0] === '=') throw new Error('A formula got in: ' + v); if (v[0] === "'") v = v.slice(1); } this.rows[r][c] = v; }
  getName() { return this.name; } getMaxRows() { return this.max; }
  getLastRow() { let n = this.rows.length; while (n && !(this.rows[n - 1] || []).some(x => x !== '' && x !== undefined && x !== null)) n--; return n; }
  getLastColumn() { return Math.max(0, ...this.rows.map(r => r.length)); }
  getRange(r, c, h = 1, w = 1) { return new Range(this, r, c, h, w); }
  appendRow(v) { const n = this.getLastRow(); if (n + 1 > this.max) this.max++; this.rows.length = n; v.forEach((x, c) => this.set(n, c, x)); return this; }
  insertRowsAfter(r, n) { this.max += n; if (r < this.rows.length) this.rows.splice(r, 0, ...Array.from({ length: n }, () => [])); return this; }
  deleteRows(r, n) { this.rows.splice(r - 1, n); this.max -= n; }
  setFrozenRows() { }
}

function make(opts = {}) {
  const sheets = [], files = [], mails = [], props = {}, cache = new Map(), alerts = [];
  let clock = () => new Date();
  const ss = { getId: () => 'sheet1', getSheetByName: n => sheets.find(s => s.name === n) || null, getSheets: () => sheets, setSpreadsheetTimeZone() { }, insertSheet(n) { const s = new Sheet(n); sheets.push(s); return s; } };
  const file = (name, data) => ({ name, data, trashed: false, setContent(t) { this.data = Buffer.from(t); }, setTrashed(v) { this.trashed = v; }, getName() { return name; }, getBlob() { return { name, bytes: this.data, getDataAsString: () => this.data.toString('utf8'), getBytes: () => [...this.data] }; } });
  const folder = { getId: () => 'folder1', createFile(a, b) { const f = typeof a === 'string' ? file(a, Buffer.from(b)) : file(a.name, Buffer.from(a.bytes)); files.push(f); return f; }, getFilesByName(n) { const l = files.filter(f => f.name === n && !f.trashed); return { hasNext: () => l.length > 0, next: () => l.shift() }; } };
  const bytes = b => [...b].map(x => (x > 127 ? x - 256 : x)); // Apps Script bytes are signed
  const C = {
    get: k => { const h = cache.get(k); return h && h.until > clock() ? h.v : null; },
    put(k, v, s = 600) { if (Buffer.byteLength(v) > 100 * 1024) throw new Error('Argument too large: value'); cache.set(k, { v: String(v), until: +clock() + s * 1000 }); },
    putAll(o, s) { for (const k in o) this.put(k, o[k], s); }, getAll(ks) { const o = {}; ks.forEach(k => { const v = this.get(k); if (v !== null) o[k] = v; }); return o; }, remove(k) { cache.delete(k); }
  };
  const ctx = {
    console: { log: m => alerts.push(String(m)), error: (...a) => { ctx.lastError = a.join(' '); if (opts.loud) console.error(...a); } }, Date: class extends Date { constructor(...a) { a.length ? super(...a) : super(+clock()); } static now() { return +clock(); } },
    SpreadsheetApp: { openById: () => ss, getActiveSpreadsheet: () => ss, flush() { }, getUi() { throw new Error('no window'); } },
    DriveApp: { createFolder: () => folder, getFolderById: () => folder },
    CacheService: { getScriptCache: () => C }, LockService: { getScriptLock: () => ({ waitLock() { }, releaseLock() { } }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: k => props[k] ?? null, setProperty(k, v) { if (Buffer.byteLength(String(v)) > 9000) throw new Error('Property too large'); props[k] = String(v); } }) },
    Utilities: {
      DigestAlgorithm: { SHA_256: 1 }, Charset: { UTF_8: 1 }, computeDigest: (_, t) => bytes(crypto.createHash('sha256').update(t).digest()), getUuid: () => crypto.randomUUID(), sleep() { },
      formatDate(d, tz, f) { const w = new Date(+d + 7 * 36e5).toISOString(); return f === 'yyyy-MM-dd' ? w.slice(0, 10) : w.slice(0, 16).replace('T', ' '); },
      base64Decode: s => bytes(Buffer.from(s, 'base64')), base64Encode: b => Buffer.from(b.map(x => x & 255)).toString('base64'), newBlob: (b, t, name) => ({ name, bytes: Uint8Array.from(b.map(x => x & 255)) })
    },
    MailApp: { sendEmail: m => mails.push(m) }, Session: { getEffectiveUser: () => ({ getEmail: () => 'owner@example.com' }) },
    ContentService: { MimeType: { JSON: 1 }, createTextOutput: t => ({ t, setMimeType() { return this; } }) }
  };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../Code.gs'), 'utf8'), ctx);
  return { ctx, ss, sheets, files, mails, props, alerts, setClock: f => { clock = f; }, post: b => JSON.parse(ctx.doPost({ postData: { contents: typeof b === 'string' ? b : JSON.stringify(b) } }).t), rows: n => ctx.read(n) };
}
module.exports = { make };
