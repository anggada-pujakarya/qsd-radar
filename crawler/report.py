"""The weekly PDF: one per brand and one for all, in English, Indonesian and Chinese. Drawn as a web page and printed by Chrome."""
import base64
import html
import os
import pathlib
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from . import config as C
from .fetch import WIB
from .rollup import last_days
from .words import LANGS, PLACE

ROOT = pathlib.Path(__file__).resolve().parent.parent
HUE = {"snapdragon": "#E71324", "qualcomm": "#3253DC", "dragonwing": "#31017D", "all": "#0B1B3A"}
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "id": "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()}
T = {  # English, Indonesian, Chinese
    "report": ("Weekly Report", "Laporan Pekanan", "每周报告"), "bulletin": ("The Week In Short", "Ringkasan Pekan Ini", "本周概要"), "watch": ("Watch Next", "Pantau Berikutnya", "后续关注"),
    "men": ("Mentions", "Penyebutan", "提及次数"), "net": ("Net Sentiment", "Sentimen Bersih", "净情绪值"), "rum": ("Rumors", "Rumor", "传闻"), "media": ("Media", "Media", "媒体数"), "more": ("More Stories", "Berita Lainnya", "更多新闻"),
    "prev": ("last week", "pekan lalu", "上周"), "sov": ("Share Of Voice, Estimate", "Share Of Voice, Perkiraan", "声量份额（估算）"), "few": ("Insufficient sample: {n} mentions. Counts shown, no percentages.", "Sampel belum cukup: {n} penyebutan. Yang tampil jumlah, bukan persentase.", "样本不足：{n} 次提及，仅显示次数。"), "of": ("{n} mentions in total, {d} days", "Total {n} penyebutan, {d} hari", "共 {n} 次提及，{d} 天"), "from": ("headlines: {n}", "berita: {n}", "新闻数：{n}"), "st_official": ("Official", "Resmi", "官方"), "st_rumour": ("Rumor", "Rumor", "传闻"), "st_reported": ("Reported", "Dilaporkan", "媒体报道"), "nosov": ("Not enough data yet.", "Data belum cukup.", "数据尚不足。"),
    "mood": ("Sentiment Of Headlines", "Sentimen Berita", "新闻情绪"), "good": ("Good", "Positif", "正面"), "neu": ("Neutral", "Netral", "中性"), "bad": ("Bad", "Negatif", "负面"),
    "top": ("Stories That Matter", "Berita Yang Penting", "重点新闻"), "why": ("Why It Matters", "Mengapa Ini Penting", "为何重要"), "official": ("Official Posts And Videos", "Pos Dan Video Resmi", "官方文章与视频"),
    "rivals": ("Competitor Moves", "Langkah Pesaing", "竞品动向"), "next": ("Next Dates", "Agenda Berikutnya", "近期日程"), "none": ("Nothing to report this week.", "Tidak ada untuk pekan ini.", "本周暂无内容。"),
    "foot": ("Share of voice and sentiment are estimates from news headlines, not market share. Snapdragon and Qualcomm Dragonwing are products of Qualcomm Technologies, Inc. and/or its subsidiaries. Snapdragon, Qualcomm and Dragonwing are trademarks or registered trademarks of Qualcomm Incorporated. Independent monitoring by PUJAKARYA.",
             "Share of voice dan sentimen adalah perkiraan dari judul berita, bukan pangsa pasar. Snapdragon dan Qualcomm Dragonwing adalah produk Qualcomm Technologies, Inc. dan/atau anak perusahaannya. Snapdragon, Qualcomm, dan Dragonwing adalah merek dagang atau merek dagang terdaftar Qualcomm Incorporated. Pemantauan independen oleh PUJAKARYA.",
             "声量份额与情绪均为基于新闻标题的估算，不代表市场份额。骁龙与 Qualcomm Dragonwing 是 Qualcomm Technologies, Inc. 和/或其子公司的产品。Snapdragon、Qualcomm 与 Dragonwing 是 Qualcomm Incorporated 的商标或注册商标。由 PUJAKARYA 独立监测。"),
}
CSS = """
@font-face{font-family:Jakarta;src:url(data:font/woff2;base64,%s);font-weight:200 800}
@page{size:A4;margin:0}*{box-sizing:border-box;margin:0;padding:0}
body{font:10.5px/1.5 Jakarta,'Noto Sans CJK SC','Noto Sans SC',sans-serif;color:#0B1B3A;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;min-height:296.5mm;padding:0 14mm 10mm;display:flex;flex-direction:column;break-after:page;background:#fff}.page:last-child{break-after:auto}
.band{margin:0 -14mm 6mm;padding:9mm 14mm 7mm;color:#fff;display:flex;justify-content:space-between;align-items:flex-end}.band .r{text-align:right;font-size:11px}.band .r b{display:block;font-size:15px}
.logo{height:13mm;width:auto;max-width:70mm;fill:#fff}.word{font-size:26px;font-weight:750;letter-spacing:-.02em}
h2{font-size:12.5px;margin:4.5mm 0 1.8mm;letter-spacing:-.005em}.figs{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm;border-bottom:1px solid #DCE5F1;padding-bottom:4mm}.figs b{display:block;font-size:19px;line-height:1.2;font-weight:700;letter-spacing:-.02em}.figs small{color:#5F6F8A;font-size:9.5px}
.lead{font-size:14.5px;font-weight:700;line-height:1.35;margin-bottom:1.5mm}ul{list-style:none}.pts li{padding-left:4mm;position:relative;color:#33425F;margin-bottom:.7mm}.pts li:before{content:'';position:absolute;left:0;top:1.9mm;width:1.5mm;height:1.5mm;border-radius:50%%;background:var(--c)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:9mm}.two>div{min-width:0}.split{position:relative}.split:before{content:"";position:absolute;left:50%%;top:0;bottom:0;border-left:1px solid #DCE5F1}.place{font-size:15px;font-weight:750;color:var(--c);letter-spacing:-.01em;padding-bottom:1.5mm}.bar{display:grid;grid-template-columns:25mm 1fr 12mm;gap:2mm;align-items:center;padding:.55mm 0;color:#44546F}.bar i{display:block;height:3mm;border-radius:0 1mm 1mm 0;background:#A9B6CB}.bar.own{color:#0B1B3A;font-weight:700}.bar.own i{background:var(--c)}.bar b{text-align:right}h3{font-size:10.5px;margin-bottom:1mm}
.mbar{display:flex;gap:.6mm;height:3.2mm;margin:1mm 0 1.2mm;border-radius:1mm;overflow:hidden}.st{padding:1.9mm 0;border-top:1px solid #DCE5F1;break-inside:avoid}.st:first-of-type{border:0;padding-top:0}.st a{color:#0B1B3A;text-decoration:none;font-weight:700;font-size:11px}.st small,.s{color:#5F6F8A;font-size:9.5px}.why{color:#33425F}.why b{color:#0B1B3A}
.dot{display:inline-block;width:2mm;height:2mm;border-radius:50%%;margin-right:1.2mm}.foot{margin-top:auto;padding-top:4mm;color:#5F6F8A;font-size:8px;line-height:1.45}
"""


def week_id(t) -> dict:
    """The last full week names the report; the dates are the seven days the numbers really cover."""
    d = t.astimezone(WIB).date()
    y, w, _ = (d - timedelta(days=d.isoweekday())).isocalendar()
    span = last_days(7)
    return {"id": f"{y}-W{w:02d}", "from": span[0], "to": span[-1]}


def nice(d: str, i: int) -> str:
    if len(d) == 7:
        y, m = int(d[:4]), int(d[5:])
        return f"{y} 年 {m} 月" if i == 2 else f"{MONTHS[LANGS[i]][m - 1]} {y}"
    if len(d) < 10:
        return d
    x = date.fromisoformat(d[:10])
    return f"{x.year} 年 {x.month} 月 {x.day} 日" if i == 2 else f"{x.day} {MONTHS[LANGS[i]][x.month - 1]} {x.year}"


def e(s) -> str:
    return html.escape(str(s if s is not None else ""))


def n(v, sign: bool = False, i: int = 0) -> str:
    if v is None:
        return "–"
    s = f"{abs(v):,}" if isinstance(v, int) else f"{abs(v):,.1f}"
    if i == 1:
        s = s.translate(str.maketrans(",.", ".,"))
    return ("+" if v > 0 and sign else "−" if v < 0 else "") + s


def bars(d: dict, brand: str, i: int) -> str:
    if not d["total"]:
        return f'<p class="s">{T["nosov"][i]}</p>'
    rows = sorted(d["rows"], key=lambda r: -r["n"])
    ok, top = d["total"] >= C.MIN_SHARE, max(r["n"] for r in rows) or 1
    size = T["of" if ok else "few"][i].format(n=n(d["total"], i=i), d=d["days"])
    return "".join(f'<div class="bar{" own" if r["k"] == brand else ""}"><span>{e(r["name"])}</span><i style="width:{max(1, 100 * r["n"] / top):.1f}%"></i><b>{n(float(r["share"]), i=i) + "%" if ok else n(r["n"], i=i)}</b></div>' for r in rows) + f'<p class="s">{size}</p>'


def mood(k: dict, i: int) -> str:
    if not k["n"]:
        return f'<p class="s">{T["none"][i]}</p>'
    parts = [(k["pos"], "#0B8F7D"), (k["neu"], "#CBD6E6"), (k["neg"], "#D9730D")]
    return ('<div class="mbar">' + "".join(f'<i style="flex:{v};background:{c}"></i>' for v, c in parts if v) + "</div>"
            f'<p class="s">{n(k["pos"], i=i)} {T["good"][i]} · {n(k["neu"], i=i)} {T["neu"][i]} · {n(k["neg"], i=i)} {T["bad"][i]}</p>')


def link(u: str, text: str) -> str:
    return f'<a href="{e(u)}">{e(text)}</a>' if str(u).startswith("https://") else f"<b>{e(text)}</b>"


def story(a: dict, i: int, why: bool = True) -> str:
    lang, dot = LANGS[i], {1: "#0B8F7D", -1: "#D9730D"}.get(a.get("sn"), "#A9B6CB")
    title = (a.get("tt") or {}).get(lang)
    note = f'<p class="why"><b>{T["why"][i]}</b> {e(a["why"].get(lang) or a["why"].get("en"))}</p>' if why and a.get("why") else ""
    label = T["good" if a.get("sn", 0) > 0 else "bad" if a.get("sn", 0) < 0 else "neu"][i]
    return f'<div class="st">{link(a["u"], title or a["t"])}{note}<small><i class="dot" style="background:{dot}"></i>{label} · {T.get("st_" + a.get("st", ""), T["st_reported"])[i]} · {e(a["s"])} · {nice(a["d"], i)}</small></div>'


def head(brand: str, week: dict, i: int) -> str:
    svg = ROOT / "portal/icons" / f"{brand}.svg"
    mark = svg.read_text(encoding="utf-8").replace("<svg ", '<svg class="logo" ', 1) if svg.exists() else '<div class="word">QSD Radar</div>'
    return f'<div class="band" style="background:{HUE[brand]}">{mark}<div class="r"><b>{T["report"][i]}</b>{nice(week["from"], i)} – {nice(week["to"], i)}</div></div>'


def side(draw) -> str:
    """Indonesia on the left, other countries on the right, never mixed."""
    return f'<div class="two split">{"".join(f"<div>{draw(r)}</div>" for r in C.PLACES)}</div>'


def brand_pages(p: dict, rivals: dict, events: list, week: dict, i: int) -> str:
    b, lang, at = p["brand"], LANGS[i], p["places"]
    foot = f'<div class="foot">{T["foot"][i]}</div>'
    fig = lambda v, name, prev="": f'<div><b>{v}</b><small>{name}{f"<br>{T["prev"][i]} {prev}" if prev else ""}</small></div>'  # noqa: E731

    def figs(r: str) -> str:
        k = p["kpi"]["regions"][r]
        before = n(k["before"], i=i) if k["before"] is not None else ""
        last = n(k["prev_net"], True, i) if k["prev_net"] is not None else ""
        return (f'<p class="place">{PLACE[r][i]}</p><div class="figs">{fig(n(k["mentions"], i=i), T["men"][i], before)}{fig(n(k["net"], True, i) if k["n"] >= C.MIN_MOOD else "–", f'{T["net"][i]}<br>{T["from"][i].format(n=n(k["n"], i=i))}', last)}'
                f'{fig(n(k["rumours"], i=i), T["rum"][i])}{fig(n(k["sources"], i=i), T["media"][i])}</div>')

    def words(r: str) -> str:
        x = at[r]["bulletin"]["text"][lang]
        watch = f'<p style="margin-top:1.5mm"><b>{T["watch"][i]}</b> {e(x["watch"])}</p>' if x.get("watch") else ""
        return f'<h2>{T["bulletin"][i]}</h2><p class="lead">{e(x["headline"])}</p><ul class="pts">{"".join(f"<li>{e(q)}</li>" for q in x["points"])}</ul>{watch}'

    def stories(r: str, part: slice, name: str) -> str:
        items = at[r]["top"][part]
        return f'<h2>{T[name][i]}</h2>{"".join(story(a, i) for a in items) or T["none"][i]}'

    one = (f'<section class="page" style="--c:{HUE[b]}">{head(b, week, i)}{side(figs)}{side(words)}{side(lambda r: f"<h2>{T["mood"][i]}</h2>{mood(p["kpi"]["regions"][r], i)}")}'
           f'{side(lambda r: f"<h2>{T["sov"][i]}</h2>{bars(p["sov"][r]["d7"], b, i)}")}{side(lambda r: stories(r, slice(0, 2), "top"))}{foot}</section>')
    said = sorted([(o["at"], (o.get("tt") or {}).get(lang) or o["title"], o["url"], o["channel"]) for o in p["official"] + p["videos"]], reverse=True)[:6]
    moves = [(q["name"], next(m for m in q["moves"] if m["r"] == r)) for r in C.PLACES for q in [q for q in rivals["list"] if b in q["groups"] and any(m["r"] == r for m in q["moves"])][:2]]
    mine = [v for v in events if v.get("Brand") in (C.BRAND_NAMES[b], "All") and (v.get("Ends") or v.get("Starts", "")) >= week["to"]]
    mine = sorted(mine, key=lambda v: v["Starts"])[:3]
    said_html = "".join(f'<div class="st">{link(u, t)}<br><small>{e(c)} · {nice(when, i)}</small></div>' for when, t, u, c in said)
    moves_html = "".join(f'<div class="st"><b>{e(name)}</b><br>{link(m["u"], (m.get("tt") or {}).get(lang) or m["t"])}<br><small>{PLACE[m["r"]][i]} · {e(m["s"])} · {nice(m["d"], i)}</small></div>' for name, m in moves)
    dates_html = "".join(f'<div class="st"><b>{nice(v["Starts"], i)}</b> · {e(v["Event"])}<br><small>{e(v.get("Place"))}</small></div>' for v in mine)
    more = side(lambda r: f'<p class="place">{PLACE[r][i]}</p>{stories(r, slice(2, 5), "more")}') if any(len(at[r]["top"]) > 2 for r in C.PLACES) else ""
    two = (f'<section class="page" style="--c:{HUE[b]}">{head(b, week, i)}{more}<div class="two"><div><h2>{T["official"][i]}</h2>{said_html or T["none"][i]}</div><div><h2>{T["rivals"][i]}</h2>{moves_html or T["none"][i]}'
           + (f'<h2>{T["next"][i]}</h2>{dates_html}' if mine else "") + f"</div></div>{foot}</section>")
    return one + two


def cover(pay: dict, week: dict, i: int) -> str:
    out = []
    for b in C.BRANDS:
        p, lang = pay[b], LANGS[i]

        def place(r: str) -> str:
            k, x = p["kpi"]["regions"][r], p["places"][r]["bulletin"]["text"][lang]
            net = n(k["net"], True, i) if k["n"] >= C.MIN_MOOD else "–"
            return (f'<h3>{PLACE[r][i]}</h3><p class="s">{T["men"][i]} <b>{n(k["mentions"], i=i)}</b> · {T["net"][i]} <b>{net}</b></p><p class="lead" style="font-size:12.5px;margin-top:1mm">{e(x["headline"])}</p>'
                    f'<ul class="pts">{"".join(f"<li>{e(q)}</li>" for q in x["points"][:3])}</ul>{mood(k, i)}')
        out.append(f'<div style="border-left:1.6mm solid {HUE[b]};padding:0 0 0 5mm;margin:5mm 0 3mm;--c:{HUE[b]}"><p style="font-weight:750;font-size:15px;color:{HUE[b]};margin-bottom:1.5mm">{C.BRAND_NAMES[b]}</p>{side(place)}</div>')
    return f'<section class="page" style="--c:{HUE["all"]}">{head("all", week, i)}<h2 style="font-size:16px;margin:0">{T["bulletin"][i]}</h2>{"".join(out)}<div class="foot">{T["foot"][i]}</div></section>'


def chrome() -> str:
    for c in (os.environ.get("CHROME", ""), "/opt/pw-browsers/chromium", "google-chrome", "chromium", "chromium-browser"):
        if c and (shutil.which(c) or (pathlib.Path(c).is_file() and os.access(c, os.X_OK))):
            return shutil.which(c) or c
    return ""


def build(pay: dict, rivals: dict, week: dict, events: list | None = None, out: pathlib.Path | None = None, log=print) -> list[dict]:
    """[{name, data}] with the PDF as base64. A failure here never stops the news."""
    exe = chrome()
    if not exe:
        log("Weekly report skipped: no Chrome found")
        return []
    css = CSS % base64.b64encode((ROOT / "portal/fonts/jakarta.woff2").read_bytes()).decode()
    jobs = []
    for i, lang in enumerate(LANGS):
        body = {b: brand_pages(pay[b], rivals, events or [], week, i) for b in C.BRANDS}
        jobs += [(f"QSD-Radar_{week['id']}_{b}_{lang}.pdf", lang, body[b]) for b in C.BRANDS]
        jobs.append((f"QSD-Radar_{week['id']}_all_{lang}.pdf", lang, cover(pay, week, i) + "".join(body.values())))

    def one(job):
        name, lang, body = job
        with tempfile.TemporaryDirectory() as tmp:
            src, pdf = pathlib.Path(tmp) / "p.html", pathlib.Path(tmp) / "p.pdf"
            src.write_text(f'<!DOCTYPE html><html lang="{"zh-Hans" if lang == "zh" else lang}"><head><meta charset="utf-8"><title>QSD Radar {week["id"]}</title><style>{css}</style></head><body>{body}</body></html>', encoding="utf-8")
            subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", f"--user-data-dir={tmp}/u", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri()], check=True, timeout=90, capture_output=True)
            data = pdf.read_bytes()
        if out:
            (out / name).write_bytes(data)
        return {"name": name, "data": base64.b64encode(data).decode()}

    try:
        with ThreadPoolExecutor(3) as pool:
            files = list(pool.map(one, jobs))
    except Exception as ex:  # noqa: BLE001
        log(f"Weekly report failed: {type(ex).__name__}")
        return []
    return files  # the combined Chinese one is last, so the e-mail goes out when all of them are saved
