"""Asks every news source once and prints its name and how many items came back. Stores and sends nothing."""
import sys

from . import config as C, fetch as F


def main() -> int:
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
