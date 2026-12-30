"""Asks every news source once and prints its name and how many items came back. Stores and sends nothing.

    python -m crawler.sources                     the built-in sources
    python -m crawler.sources site.com/feed ...   any address: is there a feed, how fresh is it, does it write about us?
"""
import re
import sys
import urllib.parse
from datetime import timedelta

from . import classify as K, config as C, fetch as F
from .store import iso, now

USUAL = ("/feed/", "/rss", "/rss.xml", "/feed", "/feed.xml", "/index.xml", "/atom.xml", "/rss/index.xml")


def look(address: str) -> dict:
    """The feed behind an address: the address itself, the one the page announces, or one of the usual places."""
    url = address if "://" in address else f"https://{address}"
    tried, err = [], ""
    queue = [url]
    while queue and len(tried) < 14:
        u = queue.pop(0)
        if u in tried:
            continue
        tried.append(u)
        try:
            r = F.get(u, tries=1, timeout=15)
        except Exception as e:  # noqa: BLE001
            err = err or str(e)
            r = None
        if r is not None:
            try:
                items = F.parse_feed(r.content)
                if items:
                    return {"url": u, "items": items}
            except Exception:  # noqa: BLE001 - a web page, not a feed
                links = re.findall(rb"<link[^>]+application/(?:rss|atom)\+xml[^>]*>", r.content[:400000], re.I)
                hrefs = [m[1].decode("utf-8", "replace") for m in (re.search(rb"href=[\"']?([^\"' >]+)", x) for x in links) if m]
                queue = [h for h in (urllib.parse.urljoin(u, x.replace("&amp;", "&")) for x in hrefs) if "comments" not in h][:4] + queue
        if len(tried) == 1:
            root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
            queue += [(url.rstrip("/") if len(urllib.parse.urlparse(url).path) > 1 else root) + p for p in USUAL[:3]] + [root + p for p in USUAL]
    raise ConnectionError(err or "no feed found")


def test(addresses: list[str]) -> int:
    for (a,), x, err in F.parallel(look, [(a,) for a in addresses], 12):
        if err:
            print(f"NO FEED  {a}  ({err})")
            continue
        dated = sorted(i["at"] for i in x["items"] if i["at"])
        ours = [i for i in x["items"] if K.brands_in(i["title"], i["text"])]
        rivals = [i for i in x["items"] if K.peers_in(i["title"], i["text"])]
        state = "ok      " if dated and dated[-1] >= iso(now() - timedelta(days=7)) else "NO DATES" if not dated else "OLD     "
        if state == "NO DATES":
            raw = re.search(rb"<(?:pubDate|published|updated|dc:date)[^>]*>\s*(?:<!\[CDATA\[)?([^<\]]+)", F.get(x["url"]).content.split(b"<item", 1)[-1])
            state += f" ({raw[1].decode('utf-8', 'replace').strip()[:60] if raw else 'none written'})"
        print(f"{state} {a}  ->  {x['url']}  items {len(x['items'])}, newest {dated[-1][:16] if dated else '-'}, oldest {dated[0][:10] if dated else '-'}, "
              f"about us {len(ours)}, about rivals {len(rivals)}")
    return 0


def main() -> int:
    if sys.argv[1:]:
        return test([a for x in sys.argv[1:] for a in x.split()])
    jobs = [("Google News", lambda: F.google_news(C.BRAND_QUERY["snapdragon"], "id", "", "2d")), ("Hacker News", lambda: F.hacker_news("snapdragon"))]
    jobs += [(f["name"], lambda f=f: F.feed(f["name"], f["url"], f["region"])) for f in C.FEEDS]
    jobs += [(f"{c[0]} on YouTube", lambda c=c: F.youtube(c[0], c[1])) for c in [*C.OFFICIAL_CHANNELS, *C.CREATORS]]
    bad = []
    for (name, _), items, err in F.parallel(lambda _, ask: ask(), jobs):
        print(f"{'FAILED' if err else 'empty ' if not items else 'ok    '} {name}: {err or len(items)}")
        if err or not items:
            bad.append(name)
    print(f"{len(jobs) - len(bad)} of {len(jobs)} sources answer." + (f" Look at: {', '.join(bad)}" if bad else ""))
    return 1 if len(bad) > len(jobs) // 3 else 0


if __name__ == "__main__":
    sys.exit(main())
