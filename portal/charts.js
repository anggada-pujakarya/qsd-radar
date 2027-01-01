// Charts drawn as plain SVG at their real width, so text never stretches. Data stays readable without color: every chart has labels and a table.
import { t, html, word, num, pct, shortDay, mood, NAME, HUE, BRANDS, said, MIN, enough, few, heads } from './core.js';

const GOOD = '#0B8F7D', BAD = '#D9730D', REST = '#A9B6CB', GRID = '#E3EAF4';
const plots = new Map();
let id = 0;
const e = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);

/** A placeholder that is drawn once the page is on screen, and again when its width changes. */
function plot(height, draw, label) {
  const key = 'p' + (++id);
  plots.set(key, { height, draw });
  return html`<div class="plot" data-plot="${key}" style="height:${height}px" role="img" aria-label="${label}"></div>`;
}
const watch = new ResizeObserver(list => list.forEach(x => paint(x.target)));
function paint(el) {
  const p = plots.get(el.dataset.plot), w = Math.floor(el.clientWidth);
  if (!p || !w || el.dataset.w === String(w)) return;
  el.dataset.w = w;
  el.innerHTML = `<svg width="${w}" height="${p.height}" viewBox="0 0 ${w} ${p.height}">${p.draw(w, p.height)}</svg>`;
}
export function mountPlots(root) {
  watch.disconnect();
  const seen = new Set();
  root.querySelectorAll('[data-plot]').forEach(el => { seen.add(el.dataset.plot); paint(el); watch.observe(el); });
  for (const k of plots.keys()) if (!seen.has(k)) plots.delete(k);
}

const table = (head, rows) => html`<details class="astable"><summary>${t('Show As Table', 'Tampilkan Sebagai Tabel', '以表格显示')}</summary><div class="scroll"><table><thead><tr>${head.map(h => html`<th>${h}</th>`)}</tr></thead><tbody>${rows.map(r => html`<tr>${r.map(c => html`<td>${c}</td>`)}</tr>`)}</tbody></table></div></details>`;
const key = (color, text, dash) => html`<span class="key"><i style="${dash ? `background:repeating-linear-gradient(90deg,${color} 0 5px,transparent 5px 8px);height:3px` : `background:${color}`}"></i>${text}</span>`;

/** Share of voice: the brand in its color, everyone else in one quiet gray. */
export function shareBars(d, brand) {
  if (!d || !d.total) return html`<p class="empty">${t('Not enough data yet. This fills in as the radar runs.', 'Data belum cukup. Bagian ini terisi seiring radar berjalan.', '数据尚不足，随着雷达运行将逐步补全。')}</p>`;
  const rows = [...d.rows].sort((a, b) => b.n - a.n), ok = enough(d), top = Math.max(...rows.map(r => r.n));
  return html`${ok ? '' : html`<p class="note under-min">${few()} ${t(`Below ${MIN.share} mentions in total, so counts are shown instead of percentages.`, `Total di bawah ${MIN.share} penyebutan, jadi yang tampil jumlahnya, bukan persentase.`, `提及总数不足 ${MIN.share} 次，因此显示次数而非百分比。`)}</p>`}<div class="hbars">${rows.map(r => html`<div class="hbar ${r.k === brand ? 'own' : ''}" data-tip="${r.name}: ${num(r.n)} ${t('mentions', 'penyebutan', '次提及')}">
    <span class="hname">${r.name}</span><span class="htrack"><i style="width:${Math.max(0.8, 100 * r.n / top)}%;background:${r.k === brand ? HUE[brand] : REST}"></i></span><b>${ok ? pct(r.share) : num(r.n)}</b></div>`)}</div>
    <p class="note">${t(`${num(d.total)} mentions over ${d.days} days`, `${num(d.total)} penyebutan dalam ${d.days} hari`, `${d.days} 天内共 ${num(d.total)} 次提及`)}${d.days < d.of ? t(` (of ${d.of} planned)`, ` (dari ${d.of} hari)`, `（应为 ${d.of} 天）`) : ''}${d.capped ? t('. Busy days are capped at 100 per name.', '. Hari yang sangat ramai dibatasi 100 per nama.', '。高峰日每个名称上限为 100 次。') : ''}</p>`;
}

/** 30-day share of voice: Indonesia, global (every other country), or both. */
export function shareTrend(tr, brand, place = 'all') {
  const show = (place === 'all' ? ['global', 'id'] : [place]).filter(r => tr[r].some(v => v !== null)), both = show.length > 1;
  if (!show.length) return '';
  const c = HUE[brand], names = { id: word('Indonesia'), global: word('Global') }, look = r => (r === 'global' && both ? ['#7C8BA5', '5 4'] : [c, '']), some = i => show.some(r => tr[r][i] !== null);
  const draw = (w, h) => {
    const L = 34, R = both ? 118 : 16, T = 10, B = 24, max = Math.max(10, Math.ceil(Math.max(...show.flatMap(r => tr[r])) / 20) * 20), n = tr.days.length;
    const x = i => L + (w - L - R) * i / (n - 1), y = v => T + (h - T - B) * (1 - v / max);
    let o = '';
    for (let v = 0; v <= max; v += max / 4) o += `<line x1="${L}" x2="${w - R}" y1="${y(v)}" y2="${y(v)}" stroke="${GRID}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" class="ax">${Math.round(v)}%</text>`;
    const step = w < 480 ? 14 : 7;
    for (let i = n - 1; i >= 0; i -= step) o += `<text x="${!both && i === n - 1 ? w : x(i)}" y="${h - 5}" text-anchor="${!both && i === n - 1 ? 'end' : 'middle'}" class="ax">${e(shortDay(tr.days[i]))}</text>`;
    const ends = [];
    for (const r of show) {
      const [color, dash] = look(r);
      let d = '', pen = false;
      tr[r].forEach((v, i) => { if (v === null) { pen = false; return; } d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`; pen = true; });
      o += `<path d="${d}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" ${dash ? `stroke-dasharray="${dash}"` : ''}/>`;
      const last = tr[r].findLastIndex(v => v !== null);
      o += `<circle cx="${x(last)}" cy="${y(tr[r][last])}" r="4" fill="${color}" stroke="#fff" stroke-width="2"/>`;
      ends.push([y(tr[r][last]), names[r], x(last)]);
    }
    if (ends.length === 2 && Math.abs(ends[0][0] - ends[1][0]) < 15) { const up = ends[0][0] <= ends[1][0] ? 0 : 1, mid = (ends[0][0] + ends[1][0]) / 2; ends[up][0] = mid - 8; ends[1 - up][0] = mid + 8; }
    if (both) ends.forEach(([py, name, px]) => { o += `<text x="${px + 9}" y="${py + 4}" class="lab">${name}</text>`; });
    for (let i = 0; i < n; i++) if (some(i)) o += `<rect class="hit" x="${x(i) - (w - L - R) / n / 2}" y="${T}" width="${(w - L - R) / n}" height="${h - T - B}" data-tip="${e(shortDay(tr.days[i]))}${show.map(r => `&#10;${names[r]}: ${pct(tr[r][i])}`).join('')}"/>`;
    return o;
  };
  const rows = tr.days.map((d, i) => [shortDay(d), ...show.map(r => pct(tr[r][i]))]).filter((_, i) => some(i)).reverse();
  return html`${both ? html`<div class="keys">${key(c, names.id)}${key('#7C8BA5', names.global, true)}</div>` : ''}${plot(210, draw, t('Share of voice over 30 days', 'Share of voice selama 30 hari', '30 天声量份额'))}${table([t('Day', 'Hari', '日期'), ...show.map(r => names[r])], rows)}`;
}

/** Good headlines above the line, bad ones below. */
export function moodColumns(s, place) {
  const { pos, neg, neu } = s[place], n = s.days.length;
  if (!pos.concat(neg, neu).some(Boolean)) return html`<p class="empty">${t('No headlines in this period.', 'Tidak ada berita di periode ini.', '该时段没有新闻。')}</p>`;
  const draw = (w, h) => {
    const L = 26, T = 8, B = 22, up = Math.max(3, ...pos), dn = Math.max(3, ...neg), H = h - T - B, zero = T + H * up / (up + dn), k = H / (up + dn), step = (w - L) / n, bw = Math.min(18, Math.max(3, step - 2));
    const bar = (x, y, hh, c, down) => { const r = Math.min(4, bw / 2, hh); return down ? `<path d="M${x} ${y}h${bw}v${hh - r}a${r} ${r} 0 0 1 -${r} ${r}h-${bw - 2 * r}a${r} ${r} 0 0 1 -${r} -${r}z" fill="${c}"/>` : `<path d="M${x} ${y + hh}v-${hh - r}a${r} ${r} 0 0 1 ${r} -${r}h${bw - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${hh - r}z" fill="${c}"/>`; };
    let o = `<text x="${L - 6}" y="${zero - up * k + 9}" text-anchor="end" class="ax">${up}</text><text x="${L - 6}" y="${zero + dn * k}" text-anchor="end" class="ax">${dn}</text><line x1="${L}" x2="${w}" y1="${zero}" y2="${zero}" stroke="#B9C5D8"/>`;
    for (let i = 0; i < n; i++) {
      const x = L + step * i + (step - bw) / 2;
      if (pos[i]) o += bar(x, zero - pos[i] * k - 1, pos[i] * k, GOOD);
      if (neg[i]) o += bar(x, zero + 1, neg[i] * k, BAD, true);
      if ((n - 1 - i) % (w < 480 ? 14 : 7) === 0) o += `<text x="${i === n - 1 ? w : x + bw / 2}" y="${h - 4}" text-anchor="${i === n - 1 ? 'end' : 'middle'}" class="ax">${e(shortDay(s.days[i]))}</text>`;
      o += `<rect class="hit" x="${L + step * i}" y="${T}" width="${step}" height="${H}" data-tip="${e(shortDay(s.days[i]))}&#10;${mood(1)}: ${pos[i]}&#10;${mood(-1)}: ${neg[i]}&#10;${mood(0)}: ${neu[i]}"/>`;
    }
    return o;
  };
  const rows = s.days.map((d, i) => [shortDay(d), pos[i], neg[i], neu[i]]).filter(r => r[1] + r[2] + r[3]).reverse();
  const sum = pos.concat(neg, neu).reduce((a, b) => a + b, 0);
  return html`<div class="keys">${key(GOOD, mood(1))}${key(BAD, mood(-1))}<span class="key soft">${t('Neutral headlines are not drawn', 'Berita netral tidak digambar', '中性新闻未绘制')}</span></div>${plot(200, draw, t('Good and bad headlines per day', 'Berita positif dan negatif per hari', '每日正面与负面新闻'))}${table([t('Day', 'Hari', '日期'), mood(1), mood(-1), mood(0)], rows)}<p class="note">${sum < MIN.mood ? few() : ''} ${t(`${heads(sum)} in this chart`, `${heads(sum)} di grafik ini`, `本图共 ${heads(sum)}`)}</p>`;
}

/** One bar split into good, neutral and bad, with the counts written out. */
export function moodBar(x, slim) {
  if (!x || !x.n && x.n !== undefined || !(x.pos + x.neu + x.neg)) return html`<div class="moodbar"><span class="mbar"></span>${slim ? '' : html`<small>${t('No headlines this week', 'Tidak ada berita pekan ini', '本周暂无新闻')}</small>`}</div>`;
  const n = x.pos + x.neu + x.neg, seg = (v, c) => (v ? html`<i style="flex:${v / n};background:${c}"></i>` : '');
  return html`<div class="moodbar" data-tip="${mood(1)}: ${x.pos}\n${mood(0)}: ${x.neu}\n${mood(-1)}: ${x.neg}"><span class="mbar">${seg(x.pos, GOOD)}${seg(x.neu, '#CBD6E6')}${seg(x.neg, BAD)}</span>
    ${slim ? '' : html`<small><b>${x.pos}</b> ${mood(1)} · <b>${x.neu}</b> ${mood(0)} · <b>${x.neg}</b> ${mood(-1)}</small>`}</div>`;
}

/** Front page: each brand's share in Indonesia next to its global share. */
export function shareCompare(homes) {
  const rows = BRANDS.filter(b => homes[b]).map(b => ({ b, id: homes[b].sov.id, gl: homes[b].sov.global }));
  const val = d => (enough(d) ? d.rows[0].share : null), size = d => (enough(d) ? t(`of ${num(d.total)} mentions`, `dari ${num(d.total)} penyebutan`, `共 ${num(d.total)} 次提及`) : d && d.total ? t(`only ${num(d.total)} mentions`, `hanya ${num(d.total)} penyebutan`, `仅 ${num(d.total)} 次提及`) : t('no count yet', 'belum ada hitungan', '暂无统计')), all = rows.flatMap(r => [val(r.id), val(r.gl)]).filter(v => v !== null), top = Math.max(10, ...all);
  const line = (label, v, c, d, soft) => html`<div class="cmpline" data-tip="${label}: ${pct(v)} ${size(d)}"><span>${label}</span><span class="htrack"><i style="width:${v === null ? 0 : Math.max(0.8, 100 * v / top)}%;background:${c};opacity:${soft ? 0.45 : 1}"></i></span><b>${pct(v)}</b><small>${v === null ? few() : ''} ${size(d)}</small></div>`;
  return html`<div class="cmp">${rows.map(r => html`<div><h4><i class="dot" style="background:${HUE[r.b]}"></i>${NAME[r.b]}</h4>${!(r.id && r.id.total) && !(r.gl && r.gl.total)
    ? html`<p class="empty small">${t('Counting started on the first day of this radar. The first full figures come after a week.', 'Penghitungan dimulai sejak hari pertama radar ini. Angka lengkap tersedia setelah satu pekan.', '统计从雷达首日开始，一周后显示完整数据。')}</p>`
    : html`${line(word('Indonesia'), val(r.id), HUE[r.b], r.id)}${line(word('Global'), val(r.gl), HUE[r.b], r.gl, true)}`}</div>`)}</div>`;
}

/** The radar: every dot is a story from the last 7 days. Closer to the middle is newer, larger is covered by more media. Filled is Indonesia, a ring is another country. */
export function radar(homes) {
  const list = BRANDS.filter(b => homes[b]), C = 180, sector = 360 / Math.max(1, list.length);
  const ring = d => (d <= 1 ? 34 + 26 * d : d <= 3 ? 60 + 50 * (d - 1) / 2 : 110 + 52 * Math.min(1, (d - 3) / 4));
  const dots = list.flatMap((b, k) => (homes[b].blips || []).map((a, i, all) => {
    const ang = sector * k + sector * (i + 0.5) / all.length - 90 + ((parseInt(a.id.slice(0, 4), 16) % 9) - 4), r = ring((Date.now() - Date.parse(a.d)) / 864e5), rad = ang * Math.PI / 180;
    const x = C + r * Math.cos(rad), y = C + r * Math.sin(rad), size = 4 + Math.min(5, 1.8 * Math.sqrt((a.n || 1) - 1) + (a.sn ? 1 : 0));
    return `<a href="${e(a.u)}" target="_blank" rel="noopener noreferrer" class="blip" data-tip="${e(said(a))}" data-head="${NAME[b]} · ${word(a.r === 'global' ? 'Global' : 'Indonesia')}" data-mood="${mood(a.sn)}" data-tone="${a.sn > 0 ? 'good' : a.sn < 0 ? 'bad' : 'flat'}" data-foot="${e(a.s)}"><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="13" fill="transparent"/><circle class="ping" style="animation-delay:${(((ang + 90 + 360) % 360) / 60).toFixed(2)}s;transform-origin:${x.toFixed(1)}px ${y.toFixed(1)}px" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${size.toFixed(1)}" fill="${HUE[b]}"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${size.toFixed(1)}" ${a.r === 'global' ? `fill="#fff" stroke="${HUE[b]}" stroke-width="2.5"` : `fill="${HUE[b]}" stroke="#fff" stroke-width="2"`}/></a>`;
  })).join('');
  const lines = list.length > 1 ? list.map((_, k) => { const r = (sector * k - 90) * Math.PI / 180; return `<line x1="${C + 24 * Math.cos(r)}" y1="${C + 24 * Math.sin(r)}" x2="${C + 168 * Math.cos(r)}" y2="${C + 168 * Math.sin(r)}" stroke="#D3DEEE"/>`; }).join('') : '';
  const svg = `<svg viewBox="0 0 360 360" role="img" aria-label="${e(t('Radar of this week\'s stories', 'Radar berita pekan ini', '本周新闻雷达'))}"><circle cx="180" cy="180" r="168" fill="#F6F9FE" stroke="#D3DEEE"/><circle cx="180" cy="180" r="110" fill="none" stroke="#D3DEEE"/><circle cx="180" cy="180" r="60" fill="none" stroke="#D3DEEE"/>${lines}
    <g class="sweep"><path d="M180 180 180 12A168 168 0 0 0 61.2 61.2Z" fill="url(#beam)"/><line x1="180" y1="180" x2="180" y2="12" stroke="#0B1B3A" stroke-opacity=".35" stroke-width="1.5"/></g>
    <defs><linearGradient id="beam" x1="1" y1="0" x2="0" y2=".35"><stop offset="0" stop-color="#3253DC" stop-opacity=".2"/><stop offset="1" stop-color="#3253DC" stop-opacity="0"/></linearGradient></defs>
    <circle cx="180" cy="180" r="4" fill="#0B1B3A"/>${dots}${[[60, t('24 Hours', '24 Jam', '24 小时')], [110, t('3 Days', '3 Hari', '3 天')], [168, t('7 Days', '7 Hari', '7 天')]].map(([r, s]) => `<text x="180" y="${180 - r + 4}" text-anchor="middle" class="ring">${s}</text>`).join('')}</svg>`;
  return Object.assign(html``, { s: svg });
}

export const keysFor = list => html`<div class="keys">${list.map(b => key(HUE[b], NAME[b]))}<span class="key"><i class="round"></i>${word('Indonesia')}</span><span class="key"><i class="round open"></i>${word('Global')}</span></div>`;
