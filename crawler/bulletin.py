"""The bulletins of each brand: the past 7 days in a few lines, one for Indonesia and one for Global (all other countries). Refreshed every morning, kept once a week."""
from concurrent.futures import ThreadPoolExecutor

from . import ai
from . import config as C
from .rollup import _dt, brand_payload  # noqa: F401
from .store import iso, now
from .words import CHANGE, IN, LANGS, LESS, MENTIONS, MORE, NO_DATA, PLACE, QUIET, QUIET_HEAD, RUMOURS, SENTIMENT, SHARE, TONE, WHY, tri

ENOUGH = 3  # with fewer headlines there is no week to sum up, only to count


def why(a: dict, brand: str) -> dict:
    s = a["sn"].get(brand, 0) if "sn" in a and isinstance(a["sn"], dict) else a.get("sn", 0)
    return tri(WHY.get((a["tp"], s)) or WHY[("any", s)])


def figure(v, i: int):
    """A number the way each language writes it: 1,234.5 in English and Chinese, 1.234,5 in Indonesian."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return v
    out = f"{v:,}" if isinstance(v, int) else f"{v:,.1f}".removesuffix(".0")
    return out.translate(str.maketrans(",.", ".,")) if i == 1 else out


def template(p: dict, r: str) -> dict:
    """The bulletin of one place from numbers alone, in three languages."""
    name, k = C.BRAND_NAMES[p["brand"]], p["kpi"]["regions"][r]
    lines: dict[str, list] = {x: [] for x in LANGS}

    def put(t: tuple, **kw):
        for i, lang in enumerate(LANGS):
            lines[lang].append(t[i].format(place=IN[r][i], **{a: (v[i] if isinstance(v, tuple) else figure(v, i)) for a, v in kw.items()}))

    if k["mentions"] is None and not k["n"]:
        put(NO_DATA)
        return {x: {"headline": _headline(p, r, i), "points": lines[x], "watch": ""} for i, x in enumerate(LANGS)}
    if k["mentions"] is not None:
        chg = ("", "", "")
        if (k["before"] or 0) >= 20:
            pct = round(100 * (k["mentions"] - k["before"]) / k["before"])
            if pct:
                chg = tuple(CHANGE[i].format(p=figure(abs(pct), i), dir=(MORE if pct > 0 else LESS)[i]) for i in range(3))
        put(MENTIONS, name=name, n=k["mentions"], chg=chg)
    if k["n"] >= C.MIN_MOOD:
        put(SENTIMENT, tone=TONE["up" if k["net"] > 8 else "down" if k["net"] < -8 else "flat"], pos=k["pos"], neg=k["neg"], neu=k["neu"])
    else:
        put(QUIET, name=name)
    s = p["sov"][r]["d7"]
    if s["total"] >= C.MIN_SHARE:
        put(SHARE, v=float(s["rows"][0]["share"]), n=len(C.PEER_GROUPS[p["brand"]]))
    if k["rumours"] >= 3:
        put(RUMOURS, n=k["rumours"])
    return {x: {"headline": _headline(p, r, i), "points": lines[x], "watch": ""} for i, x in enumerate(LANGS)}


def _headline(p: dict, r: str, i: int) -> str:
    top = p["places"][r]["top"]
    if top:
        want = "id" if LANGS[i] == "id" else "en"  # a headline the reader can read, when there is one
        a = next((x for x in top if x["l"] == want or (x.get("tt") or {}).get(LANGS[i])), top[0])
        return (a.get("tt") or {}).get(LANGS[i]) or a["t"]
    return QUIET_HEAD[r][i].format(name=C.BRAND_NAMES[p["brand"]])


def facts(p: dict, rivals: list[str], r: str) -> str:
    t, top = template(p, r)["en"], p["places"][r]["top"]
    said = lambda a: (a.get("tt") or {}).get("en") or a["t"]  # noqa: E731
    lines = [f"PLACE: coverage {IN[r][0]} only", "", "NUMBERS (past 7 days):", *t["points"], "", "TOP HEADLINES (mood: 1 good, 0 neutral, -1 bad for this brand):"]
    lines += [f"- [{a['st']}, mood {a['sn']}, {a['s']}, {a['d'][:10]}] {said(a)}" for a in top]
    lines += [f"- [{a['st']}, mood {a['sn']}, {a['s']}] {said(a)}" for a in [x for x in p["news"] if x["r"] == r][:14] if a["id"] not in {x["id"] for x in top}]
    if r == "global":  # headquarters posts are not Indonesian news
        lines += ["", "OFFICIAL POSTS:"] + [f"- {o['at'][:10]} {o['title']}" for o in p["official"][:5]]
    lines += ["", "RIVAL HEADLINES:"] + [f"- {x}" for x in rivals[:6]]
    return "\n".join(lines)


def write(p: dict, rivals: list[str], r: str) -> dict:
    """The bulletin of one place. `by` is 'ai', 'auto' (AI was off or busy) or 'quiet' (too few headlines to need AI)."""
    base, quiet = template(p, r), p["kpi"]["regions"][r]["n"] < ENOUGH
    smart = {} if quiet else ai.bulletin(C.BRAND_NAMES[p["brand"]], IN[r][0], facts(p, rivals, r)) or {}
    return {"at": iso(now()), "by": "ai" if smart else "quiet" if quiet else "auto", "text": {**base, **smart}, "numbers": {x: base[x]["points"] for x in LANGS}}


def join(p: dict, parts: dict) -> dict:
    """Both places in one text, for the Sheet and older app versions. Each line says which place it is about."""
    lead = p["top"][0]["r"] if p["top"] else "id"
    text = {x: {"headline": parts[lead]["text"][x]["headline"], "watch": parts[lead]["text"][x]["watch"],
                "points": [f"{PLACE[r][i]}{'：' if x == 'zh' else ': '}{q}" for r in C.PLACES for q in parts[r]["text"][x]["points"][:2]]} for i, x in enumerate(LANGS)}
    return {"at": max(v["at"] for v in parts.values()), "by": "ai" if any(v["by"] == "ai" for v in parts.values()) else "auto", "text": text, "places": parts}


def refresh(latest: dict, pay: dict, rivals: dict, everything: bool) -> list[str]:
    """Write what is due and put all bulletins into the payloads. AI was busy last time: that one is tried again."""
    due = [(b, r) for b in C.BRANDS for r in C.PLACES if everything or r not in (latest.get(b) or {}).get("places", {}) or (ai.on() and latest[b]["places"][r]["by"] == "auto")]
    moves = {(b, r): [m["t"] for x in rivals["list"] if b in x["groups"] for m in [q for q in x["moves"] if q["r"] == r][:2]] for b, r in due}
    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(lambda j: write(pay[j[0]], moves[j], j[1]), due))
    for (b, r), x in zip(due, done):
        latest.setdefault(b, {}).setdefault("places", {})[r] = x
    for b in C.BRANDS:
        latest[b] = join(pay[b], latest[b]["places"])
        pay[b]["bulletin"] = {k: v for k, v in latest[b].items() if k != "places"}
        for r in C.PLACES:
            pay[b]["places"][r]["bulletin"] = latest[b]["places"][r]
    return [f"{b} {PLACE[r][0]} ({x['by']})" for (b, r), x in zip(due, done)]
