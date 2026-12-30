"""One crawl: read the state, collect, count, write, push.

    python -m crawler.main                      normal run (needs ENGINE_URL and CRAWLER_KEY)
    python -m crawler.main --local out          keep everything in a folder instead, for development
    python -m crawler.main --backfill 35        also count this many past days in one go (first run)

The log of a public repository is public, so nothing private is ever printed: only source names and counts.
"""
import argparse
import json
import pathlib
import time
from datetime import date, timedelta

from . import ai, alerts, bulletin, report
from . import classify as K
from . import config as C
from . import fetch as F
from . import rollup as R
from . import translate
from .store import Store, iso, now, pack, unpack

T0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - T0:5.0f}s] {msg}", flush=True)


def split(s) -> list[str]:
    return [x.strip().lower() for x in str(s or "").replace("\n", ",").split(",") if x.strip()]


def plan(rows: list[dict]) -> tuple[list[dict], list[tuple], set[str]]:
    """Built-in sources, plus what the Sources tab adds or switches off."""
    off = {r["Name"].strip().lower() for r in rows if str(r.get("Active", "")).strip().lower() in ("no", "off", "false")}
    feeds, searches = [dict(f) for f in C.FEEDS], list(C.SEARCHES)
    known = {f["name"].lower() for f in feeds}
    for r in rows:
        name, link = r["Name"].strip(), str(r.get("Address", "")).strip()
        region = C.MARKET_WORDS.get(str(r.get("Region", "")).strip().lower()[:4], "global")
        if name.lower() in known or not link:
            continue
        if r.get("Type") == "Feed" and link.startswith("https://"):
            use = str(r.get("Use", "")).lower()
            feeds.append({"name": name, "url": link, "region": region, "trade": "trade" in use, "pr": "newsroom" in use})
        elif r.get("Type") == "Search":
            searches.append((region, link))
    return [f for f in feeds if f["name"].lower() not in off], searches, off


def collect(st: Store, conf: dict, rows: list[dict], backfill: int) -> tuple[list[dict], list[dict], list[dict]]:
    """Everything new. Returns (source report, new certificates, new official posts)."""
    blocked = frozenset(split(conf.get("BLOCKED_SITES")))
    feeds, searches, off = plan(rows)
    status = []

    def note(name: str, n, err: str) -> None:
        status.append({"name": name, "ok": not err, "n": n or 0, "error": err})

    # 1. The latest headlines from Google News: the Indonesian and worldwide editions, then four Asian ones.
    jobs = [(q, r, "", "2d") for q in C.BRAND_QUERY.values() for r in C.EDITIONS] + [(q, r, "", "2d") for r, q in searches]
    jobs += [(C.PEER_QUERY[k], r, "", "2d") for k in C.RIVAL_SEARCHES for r in C.EDITIONS]
    jobs += [(q, m, "", "2d" if st.d.get("asia") else "7d") for m, q in C.ASIA_SEARCHES]
    got = F.parallel(F.google_news, jobs)
    bad = [e for _, _, e in got if e]
    for _, items, _ in got:
        for x in items or []:
            st.add(x, blocked=blocked)
    side = F.parallel(F.google_news, [(q, "global", "", "7d" if st.d["first"] else "60d") for q in C.PARTNER_QUERIES])
    for _, items, _ in side:
        for x in items or []:
            st.add(x, blocked=blocked, partner_search=True)
    got += side
    note("Google News", sum(len(x or []) for _, x, _ in got), "" if len(bad) <= len(got) // 3 else bad[0])
    log(f"Google News: {len(got)} searches, {len(bad)} failed, {len(st.new)} new stories")

    # 2. Past days, for share of voice. A day is counted after midnight and once more from noon, when late headlines are in. Missed days are filled in later runs, newest first.
    todo = st.missing_days(35, [(r, k) for k in C.DAILY_KEYS for r in C.EDITIONS])
    days = sorted({d for d, _, _ in todo}, reverse=True)[:backfill]
    todo = [j for j in todo if j[0] in days]
    before = lambda d: str(date.fromisoformat(d) - timedelta(days=1))  # noqa: E731
    # Google's day runs from midnight in California, which is mid-afternoon in Jakarta. A WIB day needs the search of its own date and of the date before.
    # Headlines without a time are dated at that midnight and come back in both searches; they count once.
    got = {j: (items, err) for j, items, err in F.parallel(lambda d, r, k: F.google_news(C.BRAND_QUERY.get(k) or C.PEER_QUERY[k], r, day=d), sorted({(x, r, k) for d, r, k in todo for x in (d, before(d))}))}
    failed = set()
    for d, r, k in todo:
        parts = [got[(x, r, k)] for x in (before(d), d)]
        if any(err for _, err in parts):
            failed.add(d)
            continue
        st.count(d, r, k, [x for items, _ in parts for x in items if F.wib_day(x["at"]) == d], blocked, full=any(len(items) >= 100 for items, _ in parts))
    for items, _ in got.values():
        for x in items or []:
            st.add(x, blocked=blocked)
    for d in set(days) - failed:
        st.d["counted"][d] = iso(now())
    if todo:
        log(f"Daily counts: {len(days)} days, {len(got)} searches, {sum(1 for _, err in got.values() if err)} failed (retried next run)")

    # 3. Feeds we read directly. The worldwide ones come first, so a story they carry is filed as worldwide.
    feeds.sort(key=lambda f: f["region"] in C.MARKETS)
    for (name, _, region), items, err in F.parallel(F.feed, [(f["name"], f["url"], f["region"]) for f in feeds], 16):
        note(name, len(items or []), err)
        f = next(f for f in feeds if f["name"] == name)
        for x in items or []:
            if region in C.EDITIONS and not f.get("pr"):  # a company's own newsroom is not media, so it doesn't count for share of voice
                st.outlet_count(x, region)
            st.add({**x, "trade": f["trade"], "pr": f.get("pr", False)}, blocked=blocked)
    st.d["asia"] = True

    # 4. Official videos, and well-known reviewers.
    for (name, channel, b), items, err in F.parallel(lambda n, c, b: F.youtube(n, c), [c for c in C.OFFICIAL_CHANNELS if f"{c[0]} on youtube".lower() not in off]):
        note(f"{name} on YouTube", len(items or []), err)
        for v in items or []:
            named = K.brands_in(v["title"]) or [b]
            st.d["videos"][v["id"]] = {**v, "b": named[0] if len(named) == 1 else b}
    for (name, _, region), items, err in F.parallel(lambda n, c, r: F.youtube(n, c), [c for c in C.CREATORS if f"{c[0]} on youtube".lower() not in off]):
        note(f"{name} on YouTube", len(items or []), err)
        for v in items or []:
            if K.brands_in(f"{v['title']} {v['text']}"):
                st.add({**v, "source": name, "host": "youtube.com", "edition": region}, kind="video")

    # 5. Forums that offer an open feed.
    if "hacker news" not in off:
        got = F.parallel(F.hacker_news, [("snapdragon",), ("qualcomm",)], 2)
        note("Hacker News", sum(len(x or []) for _, x, _ in got), next((e for _, _, e in got if e), ""))
        for _, items, _ in got:
            for x in items or []:
                st.add(x, kind="forum")

    # 6. Qualcomm's own blog, press releases and Snapdragon pages.
    fresh_posts = []
    try:
        since = str((now() - timedelta(days=45 if not st.d["official"] else 12)).date())
        urls = [] if "qualcomm official pages" in off else [u for u in F.qualcomm_urls(since) if u[0] not in {o["url"] for o in st.d["official"].values()}][:60]
        for (url, _), p, err in F.parallel(F.official_post, urls, 4):
            if err or not p["title"]:
                continue
            named = K.brands_in(f"{p['title']} {p['text']}")
            i = K.article_id(p["title"], "qualcomm.com")
            o = {"id": i, **p, "b": next((b for b in ("dragonwing", "snapdragon") if b in named), "qualcomm"), "pt": K.partners_in(p["title"], p["text"])}
            if i not in st.d["official"]:
                fresh_posts.append(o)
            st.d["official"][i] = o
        note("Qualcomm Official Pages", len(urls), "")
    except Exception as e:  # noqa: BLE001
        note("Qualcomm Official Pages", 0, str(e)[:120])

    # 7. Indonesian registrations, once a day.
    new_certs, today = [], F.wib_day(iso(now()))
    if st.d.get("tkdn_day") != today and not off & {"tkdn", "tkdn certificates"}:
        got = F.parallel(F.tkdn, [(b,) for b in C.TKDN_BRANDS], 2)
        ok = [g for g in got if not g[2]]
        note("TKDN Certificates", sum(len(x or []) for _, x, _ in got), "" if ok else got[0][2])
        for (b,), items, err in got:
            for c in (x for x in items or [] if b.replace("-", "") in x["brand"].lower().replace("-", "").replace(" ", "")):
                if c["id"] not in st.d["tkdn"]:
                    if b in st.d["seeded_tkdn"] and c["at"] >= str((now() - timedelta(days=21)).date()):
                        new_certs.append(c)
                    st.d["tkdn"][c["id"]] = {**c, "seen": today}
            if not err and b not in st.d["seeded_tkdn"]:
                st.d["seeded_tkdn"].append(b)  # the first look fills the list without raising alerts
        if ok:
            st.d["tkdn_day"] = today
    st.d["first"] = st.d["first"] or today
    return status, new_certs, fresh_posts


WORD = {1: "Good", 0: "Neutral", -1: "Bad"}


def wib(s: str) -> str:
    from datetime import datetime
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(F.WIB).strftime("%Y-%m-%d %H:%M")


def sheet_rows(st: Store) -> dict:
    """Readable rows for the Sheet. The engine adds the new ones and leaves your own columns alone."""
    news, official, daily = [], [], []
    for i in st.new:
        a = st.d["articles"].get(i)
        for b in (a or {}).get("b", []):
            news.append([f"{i}:{b}", wib(a["d"]), C.BRAND_NAMES[b], {"id": "Indonesia", "asia": "Asia"}.get(a["r"], "Global"), a["t"], a["s"], a["tp"].title(),
                         a["st"].replace("rumour", "rumor").title(), WORD[a["sn"].get(b, 0)], a["u"]])
    for o in sorted(st.d["official"].values(), key=lambda x: x["at"], reverse=True)[:60]:
        official.append([o["id"], wib(o["at"])[:10], C.BRAND_NAMES[o["b"]], o["channel"], o["title"], o["text"], o["url"]])
    for b in C.BRANDS:
        sov, mood = R.share_of_voice(st, b)["trend"], R.sentiment(st, b)
        for n, d in enumerate(sov["days"]):
            for r in ("id", "global"):
                m = mood["days"].index(d) if d in mood["days"] else None
                count = st.daily(r, b, d, "news")
                if count is not None:
                    daily.append([f"{d}:{b}:{r}", d, C.BRAND_NAMES[b], "Indonesia" if r == "id" else "Global", count, sov[r][n] if sov[r][n] is not None else "",
                                  *(([mood[r][k][m] for k in ("pos", "neu", "neg")]) if m is not None else ["", "", ""])])
    certs = [[c["id"], c["at"], c["brand"], c["model"], c["kind"], c["spec"], c["tkdn"], c["url"]] for c in R.signals(st)["certs"]]
    return {"News": sorted(news, key=lambda x: x[1], reverse=True)[:1500], "Official Posts": official, "Daily Numbers": daily, "Registrations": certs}


def run(args) -> dict:
    local = pathlib.Path(args.local) if args.local else None
    eng = None
    if local:
        local.mkdir(parents=True, exist_ok=True)
        f = local / "state.json"
        start = {"enabled": True, "config": {}, "sources": [], "corrections": {}, "events": [], "state": f.read_text() if f.exists() else ""}
    else:
        from .engine import Engine
        eng = Engine()
        start = eng.call("crawl_state")
    if not start["enabled"] and not args.force:
        log("The crawler is switched off in the Control tab. Nothing was collected.")
        return {}
    st, conf = Store(unpack(start["state"]) if start.get("state") else None), start.get("config") or {}
    fixed = st.correct(start.get("corrections"))
    gone = st.clean(frozenset(split(conf.get("BLOCKED_SITES"))))
    if gone:
        log(f"{gone} stored pages were not news and are taken out")
    status, certs, posts = collect(st, conf, start.get("sources") or [], args.backfill)
    st.cluster()
    ai.STOP = T0 + 28 * 60
    log(f"{len(st.new)} new stories filed; left out: {st.dropped or 'none'}")

    tops = {a["id"] for b in C.BRANDS for place in ("", *C.PLACES) for a in R.top_stories(st, b, place=place)}
    read = ai.enrich(st, tops)
    log(f"AI read {read} headlines" if ai.on() else "AI is off: rules and fixed texts are used")
    raised = alerts.check(st, conf, certs, posts)

    today = F.wib_day(iso(now()))
    pay = {b: R.brand_payload(st, b) for b in C.BRANDS}
    rivals, sponsors, leaks = R.competitors(st), R.partners(st), R.signals(st)
    shown, memory = {**pay, "competitors": rivals, "partners": sponsors, "signals": leaks}, st.d.setdefault("translations", {})
    translated = translate.run(memory, shown, min(time.time() + 9 * 60, T0 + 20 * 60), log)
    translate.fill(memory, shown)
    wrote = bulletin.refresh(st.d["bulletins"].setdefault("latest", {}), pay, rivals, st.d["bulletins"].get("day") != today or args.fresh)
    if wrote:
        st.d["bulletins"]["day"] = today
        log("Bulletins written: " + ", ".join(wrote))
    for b in C.BRANDS:
        for x in [a for group in (pay[b], *pay[b]["places"].values()) for a in group["top"]]:
            if not x.get("why"):
                x["why"], x["auto"] = bulletin.why(x, b), True

    files, week = [], report.week_id(now())
    if week["id"] not in st.d["bulletins"].setdefault("weeks", {}) or args.fresh:
        files = report.build(pay, rivals, week, start.get("events"), out=local, log=log)
        if files:
            st.d["bulletins"]["weeks"][week["id"]] = {**week, "at": iso(now()), "files": [f["name"] for f in files]}
            st.d["bulletins"]["weeks"] = dict(sorted(st.d["bulletins"]["weeks"].items(), reverse=True)[:60])
            log(f"Weekly report {week['id']}: {len(files)} PDF files")
    st.prune()

    payloads = {**pay, **{f"home_{b}": R.home_payload(pay[b]) for b in C.BRANDS}, "competitors": rivals, "partners": sponsors, "signals": leaks,
                "meta": {"at": iso(now()), "version": C.VERSION, "ai": ai.on(), "stories": len(st.d["articles"]), "since": st.d["first"],
                         "sources": [{k: s[k] for k in ("name", "ok", "n")} for s in status],
                         "weeks": [{k: w[k] for k in ("id", "from", "to", "files")} for w in st.d["bulletins"]["weeks"].values()]}}
    rows = sheet_rows(st)
    if files:
        rows["Bulletins"] = []
        for b in C.BRANDS:
            for tail, name, x in (("", "", pay[b]), (":id", ", Indonesia", pay[b]["places"]["id"]), (":global", ", Other Countries", pay[b]["places"]["global"])):
                x = x["bulletin"]["text"]["en"]
                rows["Bulletins"].append([f"{week['id']}:{b}{tail}", week["id"], f"{week['from']} to {week['to']}", C.BRAND_NAMES[b] + name, x["headline"], "\n".join(x["points"]), x["watch"]])
    for a in raised:
        a.pop("new", None)
    entry = {"at": iso(now()), "new": len(st.new), "failed": [s["name"] for s in status if not s["ok"]], "seconds": round(time.time() - T0), "ai": read, "translated": translated["done"], "waiting": translated["left"], "corrected": fixed}
    if local:
        (local / "state.json").write_text(pack(st.d))
        for k, v in payloads.items():
            (local / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")))
        (local / "push.json").write_text(json.dumps({"rows": rows, "sources": status, "alerts": raised, "log": entry}, ensure_ascii=False))
    else:
        eng.call("crawl_push", state=pack(st.d), payloads={k: json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in payloads.items()},
                 rows=rows, sources=status, alerts=raised, log=entry)
        for f in files:
            eng.call("crawl_file", name=f["name"], data=f["data"], week=week["id"], last=f is files[-1])
    log(f"Done: {len(st.new)} new, {len(raised)} alerts, {len(entry['failed'])} sources failed" + (f" ({', '.join(entry['failed'])})" if entry["failed"] else ""))
    return payloads


def cli() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--local", default="", help="folder for a run without the engine")
    p.add_argument("--backfill", type=int, default=6, help="how many uncounted past days to fill in this run")
    p.add_argument("--fresh", action="store_true", help="write the bulletins and the weekly report again")
    p.add_argument("--force", action="store_true", help="run even when the crawler is switched off")
    run(p.parse_args())


if __name__ == "__main__":
    cli()
