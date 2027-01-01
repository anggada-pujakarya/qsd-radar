"""Turns the store into what the site shows. Every number on the site is computed here, never by AI."""
import re
from collections import Counter
from datetime import timedelta

from . import config as C
from .fetch import WIB, wib_day
from .classify import LISTICLE, similar, tokens
from .store import Store, iso, now

BASIS = {"snapdragon": "news", "dragonwing": "news", "qualcomm": "outlets"}


def last_days(n: int, end_offset: int = 1) -> list[str]:
    """The last n complete WIB days, oldest first."""
    today = now().astimezone(WIB).date()
    return [str(today - timedelta(days=i)) for i in range(n + end_offset - 1, end_offset - 1, -1)]


def total(st: Store, region: str, key: str, days: list[str], basis: str) -> int | None:
    v = [x for x in (st.daily(region, key, d, basis) for d in days) if x is not None]
    return sum(v) if v else None


def share_of_voice(st: Store, brand: str) -> dict:
    basis, out = BASIS[brand], {"basis": BASIS[brand]}
    keys = [brand] + C.PEER_GROUPS[brand]
    for region in ("id", "global"):
        out[region] = {}
        for label, n in (("d7", 7), ("d30", 30)):
            days = last_days(n)
            counted = [d for d in days if all(st.daily(region, k, d, basis) is not None for k in keys)]
            rows = [(k, total(st, region, k, counted, basis) or 0) for k in keys] if counted else []
            s = sum(n for _, n in rows)
            capped = basis == "news" and any(st.d["counts"].get(d, {}).get(region, {}).get(k, 0) < 0 for d in counted for k in keys)
            out[region][label] = {"days": len(counted), "of": n, "total": s, "capped": capped, "rows": [
                {"k": k, "name": C.SOV_NAMES.get(brand, {}).get(k) or C.BRAND_NAMES.get(k) or C.PEERS[k][0], "n": v, "share": round(100 * v / s, 1) if s else None} for k, v in rows]}
    days = last_days(30)
    trend = {"days": days}
    for region in ("id", "global"):
        line = []
        for i in range(len(days)):
            win = days[max(0, i - 6):i + 1]
            ok = [d for d in win if all(st.daily(region, k, d, basis) is not None for k in keys)]
            s = sum(total(st, region, k, ok, basis) or 0 for k in keys) if len(ok) >= 3 else 0
            line.append(round(100 * (total(st, region, brand, ok, basis) or 0) / s, 1) if s >= C.MIN_SHARE else None)
        trend[region] = line
    out["trend"] = trend
    return out


def tally(arts: list[dict], key: str) -> dict:
    c = Counter(a["sn"].get(key, 0) for a in arts)
    n = len(arts)
    return {"n": n, "pos": c[1], "neu": c[0], "neg": c[-1], "net": round(100 * (c[1] - c[-1]) / n) if n else None}


def product_news(a: dict) -> bool:
    """Sponsorship stories are counted on their own page, so a football win never lifts chip sentiment."""
    return not a["pt"]


def media(a: dict) -> bool:
    """What the media wrote. A company's own press release is news, but its mood is not public opinion."""
    return product_news(a) and not a.get("pr")


def sentiment(st: Store, brand: str, days: int = 30) -> dict:
    arts = [a for a in st.recent(days + 1, brand) if media(a)]
    span, out = last_days(days, 0), {}
    for region in ("id", "global"):
        by: dict[str, list] = {d: [] for d in span}
        for a in arts:
            if a["r"] == region and wib_day(a["d"]) in by:
                by[wib_day(a["d"])].append(a["sn"].get(brand, 0))
        out[region] = {k: [sum(1 for v in by[d] if v == s) for d in span] for k, s in (("pos", 1), ("neu", 0), ("neg", -1))}
    return {"days": span, **out}


def kpis(st: Store, brand: str) -> dict:
    t, week = now(), {}
    arts = [a for a in st.recent(14, brand) if media(a)]
    cut = iso(t - timedelta(days=7))
    this, prev = [a for a in arts if a["d"] >= cut], [a for a in arts if a["d"] < cut]
    whole = {r: all(st.daily(r, brand, d, "news") is not None for d in last_days(14)) for r in C.PLACES}  # a fair comparison needs two full weeks

    def extra(now_, before_, covered):
        old = tally(before_, brand)
        return {"prev_net": old["net"] if covered and old["n"] >= C.MIN_MOOD else None, "rumours": sum(1 for a in now_ if a["st"] == "rumour" and a.get("c", a["id"]) == a["id"]), "sources": len({a["h"] for a in now_})}

    for r in C.PLACES:
        days, before = last_days(7), last_days(14)[:7]
        a, b = total(st, r, brand, days, "news"), total(st, r, brand, before, "news")
        full = all(st.daily(r, brand, d, "news") is not None and st.on_time(d) for d in days + before)
        here = [x for x in this if x["r"] == r]
        week[r] = {"mentions": a, "before": b if full else None, **tally(here, brand), **extra(here, [x for x in prev if x["r"] == r], whole[r])}
    return {"regions": week, "all": tally(this, brand), **extra(this, prev, all(whole.values()))}


def topics(st: Store, brand: str, place: str = "") -> list[dict]:
    g: dict[str, list] = {}
    for a in st.recent(7, brand, place):
        if media(a):
            g.setdefault(a["tp"], []).append(a)
    return sorted(({"k": k, **tally(v, brand)} for k, v in g.items() if k != "general"), key=lambda x: -x["n"])[:7]


# Opinion about the share price, which is not news about the company.
STOCK_TALK = re.compile(r"\b(?:stocks?|shares|saham|undervalued|overvalued|dividends?|nasdaq|nyse|analysts?|price target|valuation|qcom|looks cheap)\b", re.I)


def weight(a: dict, brand: str) -> float:
    """How much a story deserves an executive's attention."""
    age = (now() - _dt(a["d"])).total_seconds() / 86400
    w = 3 * a.get("n", 1) ** 0.6 + {1: 4, 2: 2, 3: 0}[a["tr"]]
    w += {"security": 4, "legal": 3, "corporate": 3, "finance": 1.5, "launch": 1.5}.get(a["tp"], 0)
    w += 2.5 * abs(a["sn"].get(brand, 0)) + (2 if a["r"] == "id" else 0) + (2 if a["st"] in ("official", "confirmed") else 0)
    if LISTICLE.search(a["t"]):
        w -= 6
    if STOCK_TALK.search(a["t"]) or re.search(r"\w-backed\b", a["t"], re.I):  # "Qualcomm-backed startup" is about the startup
        w -= 6
    spot = (C.BRAND_RX.get(brand) or C.PEERS[brand][1]).search(a["t"])
    if spot and spot.start() < 28:  # the brand is the subject, not one line in a phone's spec list
        w += 3
    return w - 1.1 * age


def _dt(s: str):
    from datetime import datetime
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


CHIP = re.compile(r"(?:snapdragon|骁龙)\s*((?:x2|x|[4678]s?)(?:\s+(?:elite|plus|extreme|gen\s*\d))*)", re.I)


def top_stories(st: Store, brand: str, n: int = 6, days: int = 7, place: str = "") -> list[dict]:
    pool = sorted((a for a in st.recent(days, brand, place, leads=True) if product_news(a) and a["k"] != "forum"), key=lambda a: -weight(a, brand))
    picked, seen = [], []
    for a in pool:
        tk = tokens(a["t"])
        chips = {c.lower() for c in CHIP.findall(a["t"])}
        if any(similar(tk, s) >= 0.5 for s in seen) or sum(1 for p in picked if p["tp"] == a["tp"]) >= 3 or sum(1 for p in picked if chips & {c.lower() for c in CHIP.findall(p["t"])}) >= 2:  # one new chip never fills the list
            continue
        picked.append(a)
        seen.append(tk)
        if len(picked) == n:
            break
    return picked


def item(a: dict, key: str = "") -> dict:
    """One headline as the site receives it."""
    out = {"id": a["id"], "t": a["t"], "u": a["u"], "s": a["s"], "d": a["d"], "r": a["r"], "l": a["l"], "st": a["st"], "tp": a["tp"], "tr": a["tr"], "n": a.get("n", 1), "k": a["k"]}
    if key:
        out["sn"] = a["sn"].get(key, 0)
        by = a.get("by", {}).get(key)
        if by:
            out["by"] = by
    for f in ("sm", "why", "views", "points", "comments", "pt", "p", "b", "x", "thumb"):
        if a.get(f):
            out[f] = a[f]
    return out


def news(st: Store, brand: str, limit: int = 180) -> list[dict]:
    """The newest stories of each place, so a busy week abroad never pushes out the Indonesian ones."""
    arts = [a for r in C.PLACES for a in [x for x in st.recent(C.SITE_DAYS, brand, r, leads=True) if x["k"] in ("news", "forum") and product_news(x)][:limit]]
    return [item(a, brand) for a in sorted(arts, key=lambda a: a["d"], reverse=True)]


def asia(st: Store, brand: str, each: int = 30) -> dict:
    """What media in five more Asian markets write about one brand. Its numbers stand on their own and never enter the other figures."""
    arts = [a for a in st.recent(C.SITE_DAYS, brand, "asia") if a["k"] == "news" and product_news(a)]
    week, seen, out = iso(now() - timedelta(days=7)), set(), []
    for a in arts:
        if a.get("c", a["id"]) not in seen and sum(1 for x in out if x["mk"] == a["mk"]) < each:
            seen.add(a.get("c", a["id"]))
            out.append({**item(a, brand), "mk": a["mk"]})
    return {"markets": [{"k": k, **tally([a for a in arts if a["mk"] == k and a["d"] >= week], brand)} for k in C.MARKETS], "news": out}


DEVICE = re.compile(r"phone|ponsel|seluler|handset|tablet|laptop|notebook|komputer|smart ?watch|jam tangan|wearable|router|modem|point of sale|\bpos\b|mobile", re.I)


def trade(st: Store) -> list[dict]:
    """What the trade press says about Dragonwing's markets: Qualcomm and the industrial chip rivals."""
    rivals = set(C.PEER_GROUPS["dragonwing"])
    arts = [a for a in st.recent(21, leads=True) if a.get("trade") and ("dragonwing" in a["b"] or "qualcomm" in a["b"] or rivals & set(a["p"]))]
    return [item(a, "dragonwing" if "dragonwing" in a["b"] else (a["p"] or a["b"])[0]) for a in arts[:40]]


BRAND_CASE = {b.lower(): b for b in ("Samsung", "Xiaomi", "Redmi", "POCO", "OPPO", "vivo", "iQOO", "realme", "Infinix", "TECNO", "itel", "Motorola", "HONOR", "ASUS", "Lenovo", "OnePlus", "Nothing", "Huawei", "Acer", "HP", "Zebra")}


def signals(st: Store) -> dict:
    """Early launch signals: local-content registrations, and Snapdragon leaks that name a device."""
    certs = sorted((c for c in st.d["tkdn"].values() if DEVICE.search(c["kind"]) and re.search(r"\w", c["brand"])), key=lambda x: (x["at"], x["model"]), reverse=True)[:90]
    certs = [{**c, "brand": BRAND_CASE.get(c["brand"].lower(), c["brand"])} for c in certs]
    leaks = [item(a, "snapdragon") for a in st.recent(21, "snapdragon", leads=True) if a["st"] == "rumour" and product_news(a)][:40]
    return {"certs": certs, "leaks": leaks}


def competitors(st: Store) -> dict:
    out = []
    for k, (name, _) in C.PEERS.items():
        arts = [a for a in st.recent(7) if k in a["p"]]
        own = [a for a in arts if a["sn"].get(k) is not None]
        ranked = sorted((a for a in own if a.get("c", a["id"]) == a["id"]), key=lambda a: -weight(a, k))
        first = {a["id"] for r in C.PLACES for a in [x for x in ranked if x["r"] == r][:4]}
        groups = [b for b in C.BRANDS if k in C.PEER_GROUPS[b]]
        head = [a for a in st.recent(30) if k in a["p"] and a["b"]]

        def figures(place=""):
            near = [a for a in head if place in ("", a["r"])]
            return {"week": tally([a for a in own if not a.get("pr") and place in ("", a["r"])], k), "versus": {b: tally([a for a in near if b in a["b"]], b) for b in C.BRANDS if any(b in a["b"] for a in near)}}

        out.append({"k": k, "name": name, "groups": groups, "moves": [item(a, k) for a in ranked if a["id"] in first], **figures(), "places": {r: figures(r) for r in C.PLACES}})
    out.sort(key=lambda x: -x["week"]["n"])
    return {"list": out}


def partners(st: Store) -> dict:
    out = []
    for k, (name, _) in C.PARTNERS.items():
        arts = [a for a in st.recent(C.KEEP_DAYS) if k in a["pt"]]
        lead = [a for a in arts if a.get("c", a["id"]) == a["id"]]
        month = [a for a in arts if a["d"] >= iso(now() - timedelta(days=30))]
        scores = [next(iter(a["sn"].values()), 0) for a in month]
        first = {a["id"] for r in C.PLACES for a in [x for x in lead if x["r"] == r][:4]}
        out.append({"k": k, "name": name, "month": len(month), "months": {r: sum(1 for a in month if a["r"] == r) for r in C.PLACES}, "pos": scores.count(1), "neu": scores.count(0), "neg": scores.count(-1),
                    "news": [item(a, (a["b"] or ["snapdragon"])[0]) for a in lead if a["id"] in first]})
    return {"list": out}


def short(text: str, limit: int = 180) -> str:
    """The first sentences of a video description that fit, never cut inside a word."""
    text = re.split(r"\s*(?:https?://|www\.|►|#\w+\s+#)", text or "")[0].strip()
    if len(text) <= limit:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?。！？](?=\s|$)", text[:limit + 1])]
    return text[:ends[-1]] if ends and ends[-1] > 40 else text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-•") + "…"


def brand_payload(st: Store, brand: str) -> dict:
    top = top_stories(st, brand)
    return {"brand": brand, "at": iso(now()), "since": st.d["first"], "kpi": kpis(st, brand), "sov": share_of_voice(st, brand), "sentiment": sentiment(st, brand),
            "topics": topics(st, brand), "top": [item(a, brand) for a in top],
            "places": {r: {"top": [item(a, brand) for a in top_stories(st, brand, place=r)], "topics": topics(st, brand, r)} for r in C.PLACES}, "news": news(st, brand), "asia": asia(st, brand), **({"trade": trade(st)} if brand == "dragonwing" else {}),
            "creators": [{**item(a, brand), "x": short(a.get("x", ""))} for a in st.recent(30, brand) if a["k"] == "video"][:12],
            "official": [v for v in sorted(st.d["official"].values(), key=lambda x: x["at"], reverse=True) if v["b"] == brand][:40],
            "videos": [{**v, "text": short(v["text"])} for v in sorted(st.d["videos"].values(), key=lambda x: x["at"], reverse=True) if v["b"] == brand][:40],
            "alerts": [a for a in sorted(st.d["alerts"].values(), key=lambda x: x["at"], reverse=True) if a["b"] == brand][:25],
            "bulletin": st.d["bulletins"].get("latest", {}).get(brand)}


def blips(items: list[dict]) -> list[dict]:
    """The dots of the front-page radar: the most covered stories of each of the last 7 days, from Indonesia and from other countries."""
    by: dict[str, list] = {}
    for a in items:
        if a["k"] == "news" and a["d"] >= iso(now() - timedelta(days=7)):
            by.setdefault(wib_day(a["d"]), []).append(a)
    rank = lambda a: (-a["n"], a["tr"], -abs(a["sn"]))  # noqa: E731
    best = [a for v in by.values() for r in C.PLACES for a in sorted((x for x in v if x["r"] == r), key=rank)[:2 if len(by) > 3 else 3]]
    return [{f: a[f] for f in ("id", "t", "tt", "l", "u", "s", "d", "n", "r", "sn") if f in a} for a in best]


def home_payload(p: dict) -> dict:
    """The front-page box for one brand."""
    return {"brand": p["brand"], "at": p["at"], "since": p["since"], "kpi": p["kpi"], "top": p["top"][:3], "alerts": [a for a in p["alerts"] if a["level"] != "info"][:3],
            "bulletin": p["bulletin"], "places": {r: {"top": p["places"][r]["top"][:1], "bulletin": p["places"][r].get("bulletin")} for r in C.PLACES}, "sov": {r: p["sov"][r]["d7"] for r in ("id", "global")}, "basis": p["sov"]["basis"],
            "blips": blips(p["news"]),
            "spark": {r: [sum(x) for x in zip(*(p["sentiment"][r][k] for k in ("pos", "neu", "neg")))][-14:] for r in ("id", "global")}}
