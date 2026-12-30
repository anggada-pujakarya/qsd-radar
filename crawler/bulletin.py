"""The bulletin for each brand: the past 7 days in a few lines, refreshed every morning, kept once a week."""
from . import ai
from . import config as C
from .rollup import _dt, brand_payload  # noqa: F401
from .store import iso, now
from .words import CHANGE, LANGS, LESS, MENTIONS, MORE, NO_DATA, QUIET, RUMOURS, SENTIMENT, SHARE, TONE, WHY, tri


def why(a: dict, brand: str) -> dict:
    s = a["sn"].get(brand, 0) if "sn" in a and isinstance(a["sn"], dict) else a.get("sn", 0)
    return tri(WHY.get((a["tp"], s)) or WHY[("any", s)])


def figure(v, i: int):
    """A number the way each language writes it: 1,234.5 in English and Chinese, 1.234,5 in Indonesian."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return v
    out = f"{v:,}" if isinstance(v, int) else f"{v:,.1f}".removesuffix(".0")
    return out.translate(str.maketrans(",.", ".,")) if i == 1 else out


def template(p: dict) -> dict:
    """The bulletin from numbers alone, in three languages."""
    name, k = C.BRAND_NAMES[p["brand"]], p["kpi"]
    rid, rgl = k["regions"]["id"], k["regions"]["global"]
    lines: dict[str, list] = {x: [] for x in LANGS}

    def put(t: tuple, **kw):
        for i, lang in enumerate(LANGS):
            lines[lang].append(t[i].format(**{a: (v[i] if isinstance(v, tuple) else figure(v, i)) for a, v in kw.items()}))

    if rid["mentions"] is None and rgl["mentions"] is None and not k["all"]["n"]:
        put(NO_DATA)
        return {x: {"headline": _headline(p, i), "points": lines[x], "watch": ""} for i, x in enumerate(LANGS)}
    if rid["mentions"] is not None and rgl["mentions"] is not None:
        chg, both = ("", "", ""), (rid["before"], rgl["before"])
        if None not in both and sum(both) >= 20:
            pct = round(100 * (rid["mentions"] + rgl["mentions"] - sum(both)) / sum(both))
            if pct:
                chg = tuple(CHANGE[i].format(p=abs(pct), dir=(MORE if pct > 0 else LESS)[i]) for i in range(3))
        put(MENTIONS, name=name, id=rid["mentions"], gl=rgl["mentions"], chg=chg)
    if k["all"]["n"] >= 3:
        t = k["all"]
        put(SENTIMENT, tone=TONE["up" if t["net"] > 8 else "down" if t["net"] < -8 else "flat"], pos=t["pos"], neg=t["neg"], neu=t["neu"])
    else:
        put(QUIET, name=name)
    sid, sgl = p["sov"]["id"]["d7"], p["sov"]["global"]["d7"]
    if sid["total"] and sgl["total"]:
        put(SHARE, id=float(sid["rows"][0]["share"]), gl=float(sgl["rows"][0]["share"]), n=len(C.PEER_GROUPS[p["brand"]]))
    if k["rumours"] >= 3:
        put(RUMOURS, n=k["rumours"])
    return {x: {"headline": _headline(p, i), "points": lines[x], "watch": ""} for i, x in enumerate(LANGS)}


def _headline(p: dict, i: int) -> str:
    if p["top"]:
        want = "id" if LANGS[i] == "id" else "en"  # a headline the reader can read, when there is one
        a = next((x for x in p["top"] if x["l"] == want or (x.get("tt") or {}).get(LANGS[i])), p["top"][0])
        return (a.get("tt") or {}).get(LANGS[i]) or a["t"]
    return QUIET[i].format(name=C.BRAND_NAMES[p["brand"]])


def facts(p: dict, rivals: list[str]) -> str:
    t = template(p)["en"]
    lines = ["NUMBERS (past 7 days):", *t["points"], "", "TOP HEADLINES (mood: 1 good, 0 neutral, -1 bad for this brand):"]
    for a in p["top"]:
        lines.append(f"- [{a['st']}, mood {a['sn']}, {a['s']}, {a['d'][:10]}] {(a.get('tt') or {}).get('en') or a['t']}")
    lines += [f"- [{a['st']}, mood {a['sn']}, {a['s']}] {a['t']}" for a in p["news"][:14] if a["id"] not in {x['id'] for x in p['top']}]
    lines += ["", "OFFICIAL POSTS:"] + [f"- {o['at'][:10]} {o['title']}" for o in p["official"][:5]]
    lines += ["", "RIVAL HEADLINES:"] + [f"- {r}" for r in rivals[:6]]
    return "\n".join(lines)


def write(p: dict, rivals: list[str]) -> dict:
    base = template(p)
    smart = ai.bulletin(C.BRAND_NAMES[p["brand"]], facts(p, rivals)) or {}
    end = now()
    return {"at": iso(end), "by": "ai" if smart else "auto", "text": {**base, **smart}, "numbers": {x: base[x]["points"] for x in LANGS}}
