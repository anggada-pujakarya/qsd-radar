// State, languages, formatting and the connection to the engine.
const store = kind => ({
  get(k) { try { return JSON.parse(window[kind].getItem('qsd:' + k)); } catch { return null; } },
  set(k, v) { try { window[kind].setItem('qsd:' + k, JSON.stringify(v)); } catch { /* full or blocked: the site works without it */ } },
  del(k) { try { window[kind].removeItem('qsd:' + k); } catch { /* same */ } }
});
export const keep = store('localStorage'), tab = store('sessionStorage');
export const BRANDS = ['snapdragon', 'qualcomm', 'dragonwing'];
export const NAME = { snapdragon: 'Snapdragon', qualcomm: 'Qualcomm', dragonwing: 'Dragonwing' };
export const HUE = { snapdragon: '#E71324', qualcomm: '#3253DC', dragonwing: '#31017D' };

const first = keep.get('lang') || 'en';
export const S = { lang: ['en', 'id', 'zh'].includes(first) ? first : 'en', token: keep.get('token'), place: ['id', 'global', 'all'].includes(keep.get('place')) ? keep.get('place') : 'id', home: null, data: {}, tables: {}, ui: {} };

/** One text in three languages. English is the default. */
export const t = (en, id, zh) => ({ en, id, zh })[S.lang] ?? en;
export const pick = o => (o && (o[S.lang] || o.en)) || '';
/** Indonesia, other countries, or both next to each other. The choice stays until the reader changes it. */
export function setPlace(p) { S.place = p; keep.set('place', p); }
export function setLang(l) { S.lang = l; keep.set('lang', l); document.documentElement.lang = l === 'zh' ? 'zh-Hans' : l; }

/* Safe HTML: every value is escaped unless it was made by html`` itself. */
class Html { constructor(s) { this.s = s; } toString() { return this.s; } }
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const put = v => (v instanceof Html ? v.s : Array.isArray(v) ? v.map(put).join('') : v === null || v === undefined || v === false ? '' : esc(v));
export const html = (parts, ...vals) => new Html(parts.reduce((o, p, i) => o + put(vals[i - 1]) + p));
export const url = u => (/^https:\/\//.test(String(u)) ? u : '#');

/* Texts from outside. `tt` and `tx` hold translations of the title and the text; what the checks refused stays in its own language. */
export const said = (o, field = 't', into = 'tt') => (o[into] && o[into][S.lang]) || o[field] || '';
export function langName(code) {
  try { const n = new Intl.DisplayNames([LOC()], { type: 'language' }).of(code); return n[0].toUpperCase() + n.slice(1); } catch { return String(code || '').toUpperCase(); }
}
export const translator = text => `https://translate.google.com/?sl=auto&tl=${S.lang === 'zh' ? 'zh-CN' : S.lang}&op=translate&text=${encodeURIComponent(text)}`;

/* Numbers and dates, the way each language writes them. Missing is shown as a dash, never as zero. */
const LOC = () => ({ en: 'en-US', id: 'id-ID', zh: 'zh-CN' })[S.lang];
const isNum = v => typeof v === 'number' && Number.isFinite(v);
export const num = v => (isNum(v) ? v.toLocaleString(LOC()) : '–');
export const pct = v => (isNum(v) ? v.toLocaleString(LOC(), { maximumFractionDigits: 1 }) + '%' : '–');
export const signed = v => (isNum(v) ? (v > 0 ? '+' : v < 0 ? '−' : '') + num(Math.abs(v)) : '–');
export const compact = v => (isNum(v) ? new Intl.NumberFormat(LOC(), { notation: 'compact', maximumFractionDigits: 1 }).format(v) : '–');
const parts = { timeZone: 'Asia/Jakarta' };
export function day(s, o = { day: 'numeric', month: 'short', year: 'numeric' }) {
  s = String(s || '');
  if (/^\d{4}$/.test(s)) return s;
  if (/^\d{4}-\d{2}$/.test(s)) return new Date(s + '-15T00:00:00Z').toLocaleDateString(LOC(), { month: 'short', year: 'numeric', timeZone: 'UTC' });
  const d = new Date(/^\d{4}-\d{2}-\d{2}$/.test(s) ? s + 'T05:00:00Z' : s);
  return isNaN(d) ? s : d.toLocaleDateString(LOC(), { ...o, ...parts });
}
export const shortDay = s => day(s, { day: 'numeric', month: 'short' });
export const stamp = s => (s ? `${day(s)}, ${new Date(s).toLocaleTimeString(LOC(), { hour: '2-digit', minute: '2-digit', hour12: false, ...parts })} WIB` : '–');
/* A percentage or a score needs enough headlines behind it. The same limits stand in crawler/config.py and in the app. */
export const MIN = { share: 50, mood: 10 };
export const enough = d => !!d && d.total >= MIN.share;
export const few = () => html`<span class="chip warn">${t('Insufficient Sample', 'Sampel Belum Cukup', '样本不足')}</span>`;
export const heads = n => t(`${num(n)} ${n === 1 ? 'headline' : 'headlines'}`, `${num(n)} berita`, `${num(n)} 条新闻`);
/** Short sentences in one line, with the full stops of each language. */
export const join = (...parts) => parts.filter(Boolean).map(x => x + t('.', '.', '。')).join(t(' ', ' ', ''));
export const asof = at => t(`As of ${stamp(at)}`, `Per ${stamp(at)}`, `截至 ${stamp(at)}`);
/** The dates behind a figure. Mentions use whole days that have ended, sentiment runs up to the last crawl. */
const wib = (at, back) => new Date(Date.parse(at) + 7 * 36e5 - back * 864e5).toISOString().slice(0, 10);
export const wholeDays = (at, n) => `${shortDay(wib(at, n))} – ${shortDay(wib(at, 1))}`;
export const upTo = (at, n) => `${shortDay(wib(at, n))} – ${shortDay(wib(at, 0))}`;
export const today = () => new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
export const daysTo = s => Math.round((Date.parse(String(s).slice(0, 10) + 'T00:00:00Z') - Date.parse(today() + 'T00:00:00Z')) / 864e5);
export function ago(s) {
  const h = (Date.now() - Date.parse(s)) / 36e5;
  if (h < 1) return t('Just Now', 'Baru Saja', '刚刚');
  if (h < 24) { const n = Math.floor(h); return t(`${n} h Ago`, `${n} Jam Lalu`, `${n} 小时前`); }
  const n = Math.floor(h / 24);
  return n < 7 ? t(n === 1 ? 'Yesterday' : `${n} Days Ago`, n === 1 ? 'Kemarin' : `${n} Hari Lalu`, n === 1 ? '昨天' : `${n} 天前`) : day(s);
}

/* Words that come from the Sheet or the crawler as fixed values. */
const W = {
  Snapdragon: 0, Qualcomm: 0, Dragonwing: 0, All: ['All Brands', 'Semua Merek', '全部品牌'],
  launch: ['Launches', 'Peluncuran', '新品发布'], performance: ['Performance', 'Performa', '性能'], price: ['Prices', 'Harga', '价格'], ai: ['AI', 'AI', '人工智能'], finance: ['Finance', 'Keuangan', '财经'],
  corporate: ['Company', 'Perusahaan', '公司动态'], legal: ['Legal And Trade', 'Hukum Dan Perdagangan', '法律与贸易'], security: ['Security', 'Keamanan', '安全'], sponsorship: ['Sponsorship', 'Sponsor', '赞助'], general: ['General', 'Umum', '综合'],
  rumour: ['Rumor', 'Rumor', '传闻'], confirmed: ['Reported', 'Dilaporkan', '媒体报道'], reported: ['Reported', 'Dilaporkan', '媒体报道'], official: ['Official', 'Resmi', '官方'],
  Confirmed: ['Confirmed', 'Terkonfirmasi', '已确认'], Expected: ['Expected', 'Perkiraan', '预计'], Announced: ['Announced', 'Sudah Diumumkan', '已公布'], Rumor: ['Rumor', 'Rumor', '传闻'], High: ['High', 'Tinggi', '高'], Medium: ['Medium', 'Sedang', '中'], Low: ['Low', 'Rendah', '低'], Research: ['Research', 'Riset', '研究中'],
  Active: ['Active', 'Aktif', '活跃'], Slow: ['Slow', 'Jarang', '更新较少'], Inactive: ['Inactive', 'Tidak Aktif', '停更'], 'Not Found': ['Not Found', 'Tidak Ditemukan', '未找到'], Unknown: ['Unknown', 'Belum Diketahui', '未知'], Yes: ['Yes', 'Ya', '是'], No: ['No', 'Tidak', '否'],
  Company: ['Company', 'Perusahaan', '公司'], Technology: ['Technology', 'Teknologi', '技术'], Acquisition: ['Acquisition', 'Akuisisi', '收购'], Product: ['Product', 'Produk', '产品'], Partnership: ['Partnership', 'Kemitraan', '合作'], Community: ['Community', 'Komunitas', '社区'], Legal: ['Legal', 'Hukum', '法律'], Global: ['Global', 'Global', '全球'],
  Smartphone: ['Smartphone', 'Smartphone', '智能手机'], Laptop: ['Laptop', 'Laptop', '笔记本电脑'], Tablet: ['Tablet', 'Tablet', '平板'], 'Wearable And Audio': ['Wearables And Audio', 'Wearable Dan Audio', '穿戴与音频'], 'Router And 5G': ['Routers And 5G', 'Router Dan 5G', '路由器与 5G'], 'Business And Industrial': ['Business And Industrial', 'Bisnis Dan Industri', '商用与工业'],
  'Telepon Seluler': ['Smartphone', 'Telepon Seluler', '手机'], 'Komputer Tablet': ['Tablet', 'Komputer Tablet', '平板'], 'Jam Tangan Pintar': ['Smartwatch', 'Jam Tangan Pintar', '智能手表'], Indonesia: ['Indonesia', 'Indonesia', '印尼'], Global: ['Global', 'Global', '全球'],
  'Other Countries': ['Global', 'Global', '全球'],
  Official: ['Official', 'Resmi', '官方'], Marketplaces: ['Marketplaces', 'Marketplace', '电商平台'], 'Business Channel': ['Business Channel', 'Jalur Bisnis', '商用渠道'], Importers: ['Importers', 'Importir', '进口商'], 'Not Confirmed': ['Not Confirmed', 'Belum Pasti', '未确认'],
  cn: ['China', 'Tiongkok', '中国大陆'], tw: ['Taiwan And Hong Kong', 'Taiwan Dan Hong Kong', '港台地区'], my: ['Malaysia', 'Malaysia', '马来西亚'], vn: ['Vietnam', 'Vietnam', '越南'], in: ['India', 'India', '印度'],
  Football: ['Football', 'Sepak Bola', '足球'], 'Formula 1': ['Formula 1', 'Formula 1', '一级方程式'], Esports: ['Esports', 'Esports', '电子竞技'], Motorsport: ['Motorsport', 'Balap Mobil', '赛车'], Golf: ['Golf', 'Golf', '高尔夫'], Venue: ['Venue', 'Stadion', '场馆'], Ambassador: ['Ambassadors', 'Duta Merek', '代言人'],
  Retailer: ['Retailer', 'Toko Ritel', '零售商'], 'Brand Store': ['Brand Store', 'Toko Merek', '品牌店'], 'Business Distributor': ['Business Distributor', 'Distributor Bisnis', '商用分销商'], 'Business Seller': ['Business Seller', 'Penjual Bisnis', '商用卖家'], Marketplace: ['Marketplace', 'Marketplace', '电商平台'], 'Brand Promotion': ['Brand Promotion', 'Promosi Merek', '品牌促销'], Website: ['Website', 'Situs Web', '网站']
};
export const word = v => (W[v] ? t(...W[v]) : String(v ?? ''));
export const mood = v => (v > 0 ? t('Good', 'Positif', '正面') : v < 0 ? t('Bad', 'Negatif', '负面') : t('Neutral', 'Netral', '中性'));

/* ---------- Engine ---------- */
export const ERRORS = {
  WRONG_CODE: () => t('That passcode was not recognized. Please check it and try again.', 'Kode akses tidak dikenali. Silakan periksa dan coba lagi.', '无法识别该访问码，请检查后重试。'),
  EXPIRED: () => t('This passcode has expired. Please ask your contact at PUJAKARYA for a new one.', 'Kode akses ini sudah kedaluwarsa. Silakan minta yang baru ke kontak Anda di PUJAKARYA.', '该访问码已过期，请向您的 PUJAKARYA 联系人索取新的访问码。'),
  SWITCHED_OFF: () => t('This passcode has been switched off. Please ask your contact at PUJAKARYA.', 'Kode akses ini sudah dinonaktifkan. Silakan hubungi kontak Anda di PUJAKARYA.', '该访问码已停用，请联系您的 PUJAKARYA 联系人。'),
  SIGN_IN: () => t('Please sign in again.', 'Silakan masuk lagi.', '请重新登录。'), NOT_ALLOWED: () => t('Your passcode does not include this section.', 'Kode akses Anda tidak mencakup bagian ini.', '您的访问码不包含此版块。'),
  NOT_FOUND: () => t('This file is no longer available.', 'File ini sudah tidak tersedia.', '该文件已不可用。'), NO_ENGINE: () => t('The website is not connected to its data yet.', 'Situs ini belum terhubung ke datanya.', '网站尚未连接数据。'),
  NETWORK: () => t('No connection. Please check your internet and try again.', 'Tidak ada koneksi. Periksa internet Anda lalu coba lagi.', '无法连接，请检查网络后重试。')
};
export const errorText = c => (ERRORS[c] || (() => t('Something went wrong. Please try again in a minute.', 'Terjadi kesalahan. Silakan coba lagi sebentar lagi.', '出现错误，请稍后重试。')))();

export async function engine(action, body = {}) {
  if (!window.ENGINE_URL) throw new Error('NO_ENGINE');
  let r;
  try {
    r = await fetch(window.ENGINE_URL, { method: 'POST', headers: { 'content-type': 'text/plain' }, body: JSON.stringify({ action, token: S.token, ...body }) }); // text/plain: Apps Script cannot answer a preflight request
    r = await r.json();
  } catch { throw new Error('NETWORK'); }
  if (!r.ok) throw new Error(r.error);
  return r;
}
export function signOut() { S.token = null; S.home = null; S.data = {}; S.tables = {}; keep.del('token'); tab.del('home'); }
