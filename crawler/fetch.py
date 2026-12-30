"""Reads public feeds and pages. One broken source never stops a run; it is written to the source report instead."""
import html
import re
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import requests

from . import config as C
from .classify import clean

WIB = timezone(timedelta(hours=7))
_local = threading.local()
_gate = threading.Lock()
_last = {}


def session() -> requests.Session:
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
        _local.s.headers["User-Agent"] = C.UA
    return _local.s


def get(url: str, tries: int = 3, gap: float = 0.0, timeout: int = 25, headers: dict | None = None) -> requests.Response:
    """GET with retries. `gap` spaces out requests to one host across all threads."""
    host, err = urllib.parse.urlparse(url).netloc, None
    for i in range(tries):
        if gap:
            with _gate:
                wait = _last.get(host, 0) + gap - time.time()
                _last[host] = max(time.time(), _last.get(host, 0) + gap)
            if wait > 0:
                time.sleep(wait)
        try:
            r = session().get(url, timeout=timeout, headers=headers)
            if r.status_code == 200 and r.content:
                return r
            err = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404, 410):
                break
        except requests.RequestException as e:
            err = type(e).__name__
        time.sleep(1.5 * (i + 1))
    raise ConnectionError(err or "no answer")


def parallel(fn, jobs: list, workers: int = 6) -> list:
    """[(job, result, error)] in order."""
    def run(j):
        try:
            return j, fn(*j), ""
        except Exception as e:  # noqa: BLE001 - reported, never fatal
            return j, None, f"{e}"[:120] or type(e).__name__
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(run, jobs))


def when(s: str, hours: float = 0) -> str:
    """Any feed date as ISO UTC, or ''. `hours` is the local time zone, for dates that don't name one."""
    s = re.sub(r"\b(?:GMT|UTC)\s*([+-])(\d{1,2})(?::?00)?$", lambda m: f"{m[1]}{int(m[2]):02d}00", (s or "").strip())  # "GMT+7"
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(re.sub(r"\s+", " ", s).replace("Z", "+00:00"))
        except ValueError:
            try:
                d = datetime.strptime(s, "%m/%d/%Y %I:%M:%S %p")
            except ValueError:
                return ""
    d = d if d.tzinfo else d.replace(tzinfo=timezone(timedelta(hours=hours)))
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def wib_day(iso: str) -> str:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(WIB).strftime("%Y-%m-%d")


def _tag(e) -> str:
    return e.tag.rsplit("}", 1)[-1]


def parse_feed(content: bytes, hours: float = 0) -> list[dict]:
    """RSS or Atom, read with the standard library."""
    if re.match(rb"\s*<(?:!doctype html|html)\b", content[:300], re.I):
        raise ValueError("the site sent a web page instead of its feed")
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        text = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)", "&amp;", content.decode("utf-8", "replace"))
        root = ET.fromstring(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text).encode())
    out = []
    for it in root.iter():
        if _tag(it) not in ("item", "entry"):
            continue
        f, link = {}, ""
        for c in it:
            t = _tag(c)
            if t == "link":
                link = link or (c.get("href") if c.get("rel", "alternate") == "alternate" else "") or (c.text or "").strip()
            elif t not in f:
                f[t] = c.text or ""
            if t == "source":
                f["source_url"] = c.get("url") or ""
        body = f.get("description") or f.get("summary") or ""
        out.append({"title": clean(html.unescape(f.get("title", ""))), "url": link, "text": clean(html.unescape(body))[:400],
                    "at": when(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date") or "", hours),
                    "source": f.get("source", ""), "source_url": f.get("source_url", "")})
    return [x for x in out if x["title"] and x["url"]]


def headline(title: str, source: str) -> str:
    """The headline without the outlet that Google adds behind it, by name or as a site address."""
    ends = r"(?:[\w-]+\.)+[a-z]{2,6}" + (f"|{re.escape(source)}" if source else "")
    return re.sub(rf"(?i)(?:\s+[-–|]\s+(?:{ends}))+\s*$", "", title)


def google_news(query: str, edition: str, day: str = "", recent: str = "") -> list[dict]:
    """Up to 100 headlines. `day` (YYYY-MM-DD) asks for one past day, `recent` for e.g. '2d'."""
    if day:
        query += f" after:{day} before:{date.fromisoformat(day) + timedelta(days=1)}"
    elif recent:
        query += f" when:{recent}"
    r = get(f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&{ {**C.EDITIONS, **C.ASIA}[edition]}", gap=0.12)
    out = []
    for x in parse_feed(r.content):
        src = clean(x["source"])
        title = headline(x["title"], src)
        out.append({"title": title, "url": x["url"], "text": "", "at": x["at"], "source": src,
                    "host": urllib.parse.urlparse(x["source_url"]).netloc.lower(), "edition": edition})
    return out


def feed(name: str, url: str, region: str) -> list[dict]:
    home, items = urllib.parse.urlparse(url).netloc.lower(), parse_feed(get(url, tries=2, timeout=45).content, C.LOCAL_HOURS.get(region, 0))
    # Dates in the future mean the feed writes its own local time without saying so.
    if region in C.LOCAL_HOURS and max((x["at"] for x in items), default="") > (datetime.now(timezone.utc) + timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"):
        for x in items:
            x["at"] = when((datetime.fromisoformat(x["at"].replace("Z", "+00:00")) - timedelta(hours=C.LOCAL_HOURS[region])).isoformat()) if x["at"] else ""
    hosts = [urllib.parse.urlparse(x["url"]).netloc.lower() if "feedburner" in home else home for x in items]  # FeedBurner only delivers; the site is in the link
    return [{**x, "source": name, "host": h, "edition": region} for x, h in zip(items, hosts)]


def youtube(name: str, channel: str) -> list[dict]:
    root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel}").content)
    out = []
    for e in root.iter():
        if _tag(e) != "entry":
            continue
        f = {_tag(c): c for c in e.iter()}
        vid = f["videoId"].text
        out.append({"id": vid, "title": clean(f["title"].text), "text": clean(f["description"].text or "")[:600] if "description" in f else "",
                    "at": when(f["published"].text), "url": f"https://www.youtube.com/watch?v={vid}", "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                    "views": int(f["statistics"].get("views") or 0) if "statistics" in f else None, "channel": name})
    return out


OFFICIAL_URL = re.compile(r"^https://www\.qualcomm\.com/(?:news/(onq|releases)/(\d{4})/(\d{2})/|(developer/blog)/|(snapdragon/news)/)[^/?#]+/?$")


def qualcomm_urls(since: str) -> list[tuple[str, str]]:
    """New or changed official posts since a day: [(url, lastmod)] newest first. Dated URLs must also carry a recent month."""
    text, out = get(C.SITEMAP, timeout=60).text, []
    for loc, mod in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", text):
        m = OFFICIAL_URL.match(loc.strip())
        if not m or mod[:10] < since:
            continue
        if m.group(2) and f"{m.group(2)}-{m.group(3)}" < since[:7]:
            continue  # an old post that was only edited
        out.append((loc.strip(), mod[:10]))
    return sorted(out, key=lambda x: x[1], reverse=True)


def _meta(page: str, *names: str) -> str:
    for n in names:
        m = re.search(rf'<meta[^>]+(?:property|name)=["\']{re.escape(n)}["\'][^>]*content=["\']([^"\']*)', page, re.I) or \
            re.search(rf'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|name)=["\']{re.escape(n)}["\']', page, re.I)
        if m and m.group(1).strip():
            return clean(html.unescape(m.group(1)))
    return ""


def official_post(url: str, lastmod: str) -> dict:
    page = get(url).text
    title = _meta(page, "og:title", "twitter:title") or clean(html.unescape((re.search(r"<title>([^<]*)", page) or ["", ""])[1]))
    title = re.sub(r"\s*\|\s*Qualcomm.*$", "", title)
    m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', page)
    d = when(m.group(1)) if m else when(_meta(page, "article:published_time", "publish-date", "date"))
    kind = "Press Release" if "/releases/" in url else "OnQ Blog" if "/onq/" in url else "Developer Blog" if "/developer/" in url else "Snapdragon News"
    return {"title": title, "text": _meta(page, "og:description", "description")[:500], "url": url, "at": d or f"{lastmod}T00:00:00Z", "exact": bool(d), "channel": kind}


def hacker_news(query: str) -> list[dict]:
    since = int(time.time()) - 3 * 86400
    j = get(f"https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=50&query={query}&numericFilters=created_at_i>{since}").json()
    return [{"title": clean(h.get("title") or ""), "url": f"https://news.ycombinator.com/item?id={h['objectID']}", "text": "", "at": h["created_at"].split(".")[0].rstrip("Z") + "Z",
             "source": "Hacker News", "host": "news.ycombinator.com", "edition": "global", "points": h.get("points") or 0, "comments": h.get("num_comments") or 0}
            for h in j.get("hits", []) if (h.get("points") or 0) >= 3 or (h.get("num_comments") or 0) >= 2]


MONTHS = {m: i for i, m in enumerate("januari februari maret april mei juni juli agustus september oktober november desember".split(), 1)}


def tkdn(brand: str) -> list[dict]:
    return parse_tkdn(get(C.TKDN + urllib.parse.quote(brand), gap=2.0, timeout=40).text, brand)


def parse_tkdn(page: str, brand: str) -> list[dict]:
    """Certificates on Kemenperin's public search page: what has been registered in Indonesia, often weeks before a launch."""
    page = re.sub(r"(?s)<(script|style|svg).*?</\1>", "", page)
    out = []
    for li in re.split(r'<li class="h-full">', page)[1:]:
        cells = [html.unescape(x).strip() for x in re.sub(r"<[^>]+>", "\n", re.sub(r"</?mark[^>]*>|<!-*>", "", li)).split("\n")]
        cells = [x for x in cells if x and x != "·"]
        text = " | ".join(cells)
        name = re.search(r"Merk ([^|]+?)(?: \|)? · ?(?:\| )?Tipe ([^|]+)", text)
        issued = re.search(r"Diterbitkan \| ?(\d{1,2}) (\w{3})\w* (\d{4})", text) or re.search(r"Diterbitkan ?\|? ?(\d{1,2}) (\w{3})\w* (\d{4})", text)
        month = next((i for m, i in MONTHS.items() if issued and m.startswith(issued.group(2).lower())), 0)
        if not name or not month:
            continue
        brand_name, model = name.group(1).strip(), name.group(2).strip()
        pct = re.search(r"Nilai TKDN \| (\d+) \| ,(\d+)", text)
        kind = re.search(re.escape(model) + r" \| ([^|]+)", text)
        spec = re.search(r"Spesifikasi \| ([^|]+)", text)
        out.append({"id": re.sub(r"\W+", "", brand_name + model).lower(), "brand": brand_name, "model": model,
                    "kind": kind.group(1).strip() if kind else "", "company": next((x for x in cells if re.match(r"(PT|CV)\b", x)), ""),
                    "spec": spec.group(1).strip() if spec else "", "tkdn": f"{pct.group(1)}.{pct.group(2)}%" if pct else "",
                    "at": f"{issued.group(3)}-{month:02d}-{int(issued.group(1)):02d}", "url": C.TKDN + urllib.parse.quote(brand)})
    return out
