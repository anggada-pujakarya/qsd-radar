"""The crawler's memory: articles, daily counts, registrations, videos and alerts, in one compressed JSON file kept in your private Drive."""
import base64
import gzip
import json
import re
import statistics
from datetime import datetime, timedelta, timezone

from . import classify as K
from . import config as C
from .fetch import WIB, wib_day
from .sentiment import score


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pack(obj) -> str:
    return base64.b64encode(gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()


def unpack(text: str):
    return json.loads(gzip.decompress(base64.b64decode(text)))


def region_of(title: str, host: str, edition: str = "") -> str:
    """'id', 'global', or 'asia': found only through the Asia Watch, or written in Chinese, Vietnamese or Malay."""
    d, market = K.root_domain(host), K.market_of(host)
    if d in C.ID_HOSTS or d.endswith(".id") or (not market and edition not in C.MARKETS and K.is_indonesian(title)):
        return "id"
    return "asia" if edition in C.MARKETS or language_of(title, "", market) not in ("en", "id") else "global"


def language_of(title: str, region: str = "", market: str = "") -> str:
    if K.CHINESE.search(title):
        return "zh"
    if K.VIETNAMESE.search(title):
        return "vi"
    if K.is_indonesian(title, region):  # Malay and Indonesian share these words, so the site decides
        return "ms" if market == "my" else "id"
    return "en"


class Store:
    def __init__(self, data: dict | None = None):
        d = data or {}
        self.d = {"v": 1, "articles": {}, "counts": {}, "outlets": {}, "tkdn": {}, "official": {}, "videos": {}, "alerts": {}, "bulletins": {}, "counted": {},
                  "first": "", "seeded_tkdn": [], **d}
        self.new: list[str] = []
        self.dropped: dict[str, int] = {}

    # --- articles ---
    def add(self, x: dict, kind: str = "news", blocked: frozenset = frozenset(), partner_search: bool = False) -> str:
        """File one headline if it is about us, a rival or a sponsorship. Returns its id, or ''."""
        title, text, host = x["title"], x.get("text", ""), x.get("host", "")
        why = K.noise(title, text, host, blocked)
        if why:
            self.dropped[why] = self.dropped.get(why, 0) + 1
            return ""
        if not x.get("at") or x["at"] > iso(now() + timedelta(hours=2)) or x["at"] < iso(now() - timedelta(days=C.KEEP_DAYS)):
            return ""
        brands, partners = K.brands_in(title, text if kind != "news" or x.get("trade") else ""), K.partners_in(title, text)
        if partner_search and not partners:  # the search already matched Snapdragon or Qualcomm in the article itself
            partners = [k for k, (_, p) in C.PARTNERS.items() if p.search(title)]
        rivals = K.peers_in(title)
        if not brands and not partners and not (rivals and K.tier(host) <= 2):
            return ""
        i, arts, edition = K.article_id(title, host), self.d["articles"], x.get("edition", "")
        region = "id" if kind == "video" and edition == "id" else region_of(title, host, edition)  # a reviewer belongs to their own country, whatever language the title is in
        if i in arts:
            if kind == "video":
                arts[i]["r"] = region
            if arts[i]["r"] == "asia" and region != "asia":  # the worldwide edition carries it too
                arts[i]["r"] = region
            if x.get("pr"):
                arts[i].update(pr=True, st="official")
            return i
        market = K.market_of(host) or (edition if edition in C.MARKETS else "")
        if region == "asia" and (not brands or not market):
            return ""
        a = {"t": title[:240], "u": x["url"], "s": re.sub(r"^www\.(?=\S+$)", "", x.get("source") or "") or K.root_domain(host), "h": K.root_domain(host), "d": x["at"], "r": region,
             "l": language_of(title, region, market), "b": brands, "p": rivals, "pt": partners, "tp": "sponsorship" if partners else K.topic(title, text), "st": K.status(title, bool(x.get("pr"))),
             "tr": K.tier(host), "k": kind, "sn": {b: score(title, b) for b in brands + rivals}}
        if market and region != "id":
            a["mk"] = market
        if text and kind != "news":
            a["x"] = text[:300]
        for f in ("views", "points", "comments", "trade", "thumb", "pr"):
            if x.get(f):
                a[f] = x[f]
        arts[i] = a
        self.new.append(i)
        return i

    def cluster(self) -> None:
        """Group headlines that tell the same story within three days; the best source leads."""
        arts = self.d["articles"]
        for a in arts.values():  # stories filed before a word was known
            if a["r"] == "id" and a["l"] == "en":
                a["l"] = language_of(a["t"], "id")
        toks = {i: K.tokens(a["t"]) for i, a in arts.items()}
        order = sorted((i for i in arts if arts[i]["d"] >= iso(now() - timedelta(days=C.SITE_DAYS + 5))), key=lambda i: arts[i]["d"])
        groups: list[dict] = []
        for i in order:
            a, tk = arts[i], toks[i]
            lane = (a["l"], a["r"])  # Indonesia, other countries and the Asia Watch are grouped apart, so no story hides one from elsewhere
            open_groups = [g for g in groups[-900:] if g["l"] == lane]
            t = datetime.fromisoformat(a["d"].replace("Z", "+00:00"))
            best, top = None, 0.0
            for g in reversed(open_groups):
                if t - g["last"] > timedelta(hours=72):
                    continue
                if not (set(a["b"] + a["p"] + a["pt"]) & g["names"]):
                    continue
                s = max(K.similar(tk, m) for m in g["tokens"][:4])
                if s > top:
                    best, top = g, s
            if best is not None and top >= 0.7:
                best["ids"].append(i)
                best["tokens"].append(tk)
                best["last"] = max(best["last"], t)
            else:
                groups.append({"ids": [i], "tokens": [tk], "last": t, "l": lane, "names": set(a["b"] + a["p"] + a["pt"])})
        for g in groups:
            lead = min(g["ids"], key=lambda i: (arts[i]["k"] != "news", arts[i]["tr"], arts[i]["d"]))
            for i in g["ids"]:
                arts[i]["c"], arts[i]["n"] = lead, len({arts[j]["h"] for j in g["ids"]})

    def recent(self, days: float, brand: str = "", region: str = "", leads: bool = False) -> list[dict]:
        """Newest first. Asia Watch stories are left out unless region is 'asia', which also returns worldwide stories by media from those markets."""
        lo, out = iso(now() - timedelta(days=days)), []
        for i, a in self.d["articles"].items():
            if (not a.get("mk") if region == "asia" else a["r"] == "asia"):
                continue
            if a["d"] < lo or (brand and brand not in a["b"]) or (region not in ("", "asia") and a["r"] != region) or (leads and a.get("c", i) != i):
                continue
            out.append({"id": i, **a})
        return sorted(out, key=lambda a: a["d"], reverse=True)

    def correct(self, fixes: dict) -> int:
        """Admin corrections, keyed 'articleid:brand'. They win over the rules and over AI, for good."""
        n = 0
        for key, v in (fixes or {}).items():
            i, _, b = key.partition(":")
            a = self.d["articles"].get(i)
            if a and v in (-1, 0, 1) and (a["sn"].get(b) != v or a.get("by", {}).get(b) != "admin"):
                a["sn"][b] = v
                a.setdefault("by", {})[b] = "admin"
                n += 1
        return n

    def clean(self, blocked: frozenset = frozenset()) -> int:
        """Take out stories that today's rules or the Sheet's blocked sites leave out, and count their days again."""
        arts, out = self.d["articles"], 0
        for i, a in list(arts.items()):
            if a["k"] != "news" or "admin" in (a.get("by") or {}).values() or K.noise(a["t"], "", a["h"], blocked) not in ("not news", "blocked source"):
                continue
            day = wib_day(a["d"])
            if day >= str(now().astimezone(WIB).date() - timedelta(days=30)):  # older days are no longer counted again, so they keep what they have
                for b in a["b"]:
                    self.d["counts"].get(day, {}).get(a["r"], {}).pop(b, None)
            del arts[i]
            out += 1
        return out

    # --- share of voice ---
    def missing_days(self, back: int, jobs: list[tuple]) -> list[tuple]:
        """(day, region, key) still to count, newest first. Today is never counted: it isn't over. A day counted before the noon after it is counted once more."""
        t = now().astimezone(WIB)
        out = []
        for n in range(1, back + 1):
            day = str(t.date() - timedelta(days=n))
            have, noon = self.d["counts"].get(day, {}), datetime.fromisoformat(day).replace(tzinfo=WIB) + timedelta(hours=36)
            again = self.d["counted"].get(day, "") < iso(noon) and (t >= noon or day not in self.d["counted"])
            out += [(day, r, k) for r, k in jobs if again or k not in have.get(r, {})]
        return out

    def count(self, day: str, region: str, key: str, items: list[dict], blocked: frozenset, full: bool = False) -> None:
        seen = {K.fold(x["title"]) for x in items if not K.noise(x["title"], "", x["host"], blocked)
                and not (region == "global" and region_of(x["title"], x["host"], region) == "id")}  # Indonesian media in the worldwide edition count for Indonesia only
        self.d["counts"].setdefault(day, {}).setdefault(region, {})[key] = -max(len(seen), 1) if full or len(items) >= 100 else len(seen)  # minus = hit the 100 limit

    def outlet_count(self, x: dict, region: str) -> None:
        """Headlines naming each company in the outlets we read directly. Used for Qualcomm, whose rivals overflow Google News."""
        if not x.get("at"):
            return
        names = (["qualcomm"] if set(K.brands_in(x["title"])) or C.BRAND_RX["qualcomm"].search(x["title"]) else []) + K.peers_in(x["title"])
        for n in names:
            ids = self.d["outlets"].setdefault(wib_day(x["at"]), {}).setdefault(region, {}).setdefault(n, [])
            h = K.article_id(x["title"], x["host"])[:8]
            if h not in ids:
                ids.append(h)

    def daily(self, region: str, key: str, day: str, basis: str) -> int | None:
        """One day's count, or None when that day was never collected. Missing is not zero."""
        if basis == "outlets":
            d = self.d["outlets"].get(day)
            return None if d is None or not self.d["first"] or day < self.d["first"] else len(d.get(region, {}).get(key, []))
        v = self.d["counts"].get(day, {}).get(region, {}).get(key)
        return None if v is None else abs(v)

    def on_time(self, day: str) -> bool:
        """Counted within three days. Google gives fewer usable headlines for older days, so a day counted late looks quieter than it was and is never compared."""
        end = datetime.fromisoformat(day).replace(tzinfo=WIB) + timedelta(days=4)
        return "" < self.d["counted"].get(day, "") <= iso(end)

    def usual(self, region: str, key: str, days: list[str], basis: str = "news") -> float | None:
        v = [x for x in (self.daily(region, key, d, basis) for d in days if basis != "news" or self.on_time(d)) if x is not None]
        return statistics.median(v) if len(v) >= 7 else None

    # --- housekeeping ---
    def prune(self) -> None:
        lo = iso(now() - timedelta(days=C.KEEP_DAYS))
        d = self.d
        d["articles"] = {i: a for i, a in d["articles"].items() if a["d"] >= lo}
        year = str((now() - timedelta(days=400)).date())
        for k in ("counts", "outlets", "counted"):
            d[k] = {day: v for day, v in d[k].items() if day >= year}
        d["alerts"] = {i: a for i, a in d["alerts"].items() if a["at"] >= iso(now() - timedelta(days=45))}
        d["official"] = dict(sorted(d["official"].items(), key=lambda kv: kv[1]["at"], reverse=True)[:220])
        d["videos"] = dict(sorted(d["videos"].items(), key=lambda kv: kv[1]["at"], reverse=True)[:160])
        d["tkdn"] = dict(sorted(d["tkdn"].items(), key=lambda kv: kv[1]["at"], reverse=True)[:900])
