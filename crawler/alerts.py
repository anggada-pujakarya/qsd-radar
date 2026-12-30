"""Alerts: only things worth interrupting someone for, each raised once."""
from datetime import timedelta

from . import config as C
from .fetch import wib_day
from .rollup import last_days, product_news
from .store import Store, iso, now
from .words import ALERT, tri

DEFAULTS = {"ALERT_NEGATIVE_MIN": 4, "ALERT_NEGATIVE_X": 2.5, "ALERT_VOLUME_X": 2.0, "ALERT_VOLUME_MIN": 20}


def _put(st: Store, aid: str, brand: str, kind: str, level: str, url: str = "", text: str = "", place: str = "", **kw) -> None:
    if aid not in st.d["alerts"]:
        st.d["alerts"][aid] = {"id": aid, "at": iso(now()), "b": brand, "kind": kind, "level": level, "title": tri(ALERT[kind], name=C.BRAND_NAMES.get(brand, ""), **kw),
                               "text": text, "url": url, "new": True, **({"r": place} if place else {})}  # r: the place it is about, when it is one place


def check(st: Store, conf: dict | None = None, new_certs: list | None = None, new_official: list | None = None) -> list[dict]:
    lim = {k: float((conf or {}).get(k) or v) for k, v in DEFAULTS.items()}
    today = wib_day(iso(now()))
    before = set(st.d["alerts"])
    for b in C.BRANDS:
        arts = [a for a in st.recent(15, b, leads=True) if product_news(a) and a["k"] != "video"]
        cut = iso(now() - timedelta(hours=24))
        fresh = [a for a in arts if a["d"] >= cut]
        bad = [a for a in fresh if a["sn"].get(b) == -1]
        usual = sum(1 for a in arts if a["d"] < cut and a["sn"].get(b) == -1) / 14
        if len(bad) >= max(lim["ALERT_NEGATIVE_MIN"], lim["ALERT_NEGATIVE_X"] * usual):
            _put(st, f"spike:{b}:{today}", b, "spike", "high", bad[0]["u"], bad[0]["t"], place=bad[0]["r"] if len({a["r"] for a in bad}) == 1 else "", n=len(bad))
        for r in ("id", "global"):
            y = last_days(1)[0]
            n, norm = st.daily(r, b, y, "news"), st.usual(r, b, last_days(15)[:-1])
            if n and norm and n >= lim["ALERT_VOLUME_MIN"] and n >= lim["ALERT_VOLUME_X"] * norm:
                _put(st, f"volume:{b}:{r}:{y}", b, "volume", "medium", n=n, x=round(n / norm, 1), text="Indonesia" if r == "id" else "Other Countries", place=r)
        for a in fresh:
            if a["sn"].get(b) != -1:
                continue
            if a["tp"] in ("security", "legal", "corporate") and (a["tr"] == 1 or a.get("n", 1) >= 3):
                _put(st, f"risk:{b}:{a['id']}", b, "risk", "high", a["u"], a["t"], place=a["r"])
            elif a["p"] and a["tr"] <= 2 and any(a["sn"].get(p) == 1 for p in a["p"]):
                _put(st, f"rival:{b}:{a['id']}", b, "rival", "medium", a["u"], a["t"], place=a["r"])
    if new_certs:
        names = ", ".join(f"{c['brand']} {c['model']}" for c in new_certs[:6]) + (" …" if len(new_certs) > 6 else "")
        _put(st, f"tkdn:{today}", "snapdragon", "tkdn", "info", new_certs[0]["url"], names, place="id", n=len(new_certs))
    for o in new_official or []:
        if o["channel"] == "Press Release" and o["at"] >= iso(now() - timedelta(days=4)):
            _put(st, f"official:{o['id']}", o["b"], "official", "info", o["url"], o["title"])
    return [a for i, a in st.d["alerts"].items() if i not in before]
