import json
import pathlib
import unittest
from datetime import datetime, timedelta
from unittest import mock

from crawler import ai, bulletin, classify as K, config as C, fetch as F, main as crawl, report, rollup as R
from crawler.sentiment import score
from crawler.store import Store, iso, language_of, now, pack, unpack

HERE = pathlib.Path(__file__).parent


class Noise(unittest.TestCase):
    def test_flower_is_not_a_chip(self):
        for t in ("How to grow snapdragon flowers from seed", "Snapdragon blooms fill the garden this spring", "Cara menanam bunga snapdragon di kebun"):
            self.assertTrue(K.noise(t, "", "example.com"), t)

    def test_chip_survives_flower_words(self):
        for t in ("Snapdragon 8 Elite Gen 6 blooms in benchmark", "Snapdragon X2 laptop review", "HP Snapdragon RAM 8 GB Paling Murah"):
            self.assertEqual(K.noise(t, "", "example.com"), "", t)

    def test_other_snapdragons(self):
        self.assertTrue(K.noise("See inside the secret passages of Snapdragon Books", "", "cincinnati.com"))

    def test_spec_pages_and_old_launches(self):
        self.assertTrue(K.noise("Google Tensor G6 Processor - Benchmarks and Specs", "", "notebookcheck.net"))
        self.assertEqual(K.noise("Xiaomi Mi 11 launched with Snapdragon 888", "", "somewhere.com.np"), "old story")

    def test_chip_database_pages(self):
        for t in ("Qualcomm Snapdragon 425 SoC", "Qualcomm Adreno 840 V Series", "Qualcomm Snapdragon S4 Plus APQ8060A", "Mediatek Helio P10 MT6755 SoC Benchmarks", "Samsung Exynos 2700",
                  "Snapdragon-8-Elite-Extreme-Gen-7-Platform", "Qualcomm Adreno X2-85", "Qualcomm Snapdragon 821 MSM8996 Pro SoC"):
            self.assertEqual(K.noise(t, "", "notebookcheck.net"), "not news", t)
        for t in ("Snapdragon 8 Elite Extreme Gen 7 Pangkas Bandwidth Memori", "Snapdragon 7 Gen 6 Leaks", "Snapdragon 8 Elite Gen 6 vs Dimensity 9600", "Dimensity 7300 Ultra Setara dengan Chipset Ini", "骁龙 8 Elite Gen 6 发布"):
            self.assertEqual(K.noise(t, "", "notebookcheck.net"), "", t)

    def test_stored_pages_are_taken_out_and_the_day_is_counted_again(self):
        st, day = Store(), iso(now() - timedelta(days=3))
        for t in ("Snapdragon 7 Gen 6 Leaks", "Xiaomi 18 Pro With Snapdragon Arrives"):
            st.add({"title": t, "url": "https://a.b/" + t[:3], "at": day, "host": "notebookcheck.net", "source": "Notebookcheck"})
        first = next(iter(st.d["articles"].values()))
        st.d["counts"] = {F.wib_day(day): {"global": {"snapdragon": 9, "mediatek": 4}, "id": {"snapdragon": 5}}}
        self.assertEqual(st.clean(), 0)
        first["t"] = "Qualcomm Snapdragon 425 SoC"
        self.assertEqual((st.clean(), len(st.d["articles"])), (1, 1))
        self.assertEqual(st.d["counts"][F.wib_day(day)], {"global": {"mediatek": 4}, "id": {"snapdragon": 5}})
        self.assertEqual((st.clean(frozenset({"notebookcheck.net"})), len(st.d["articles"])), (1, 0))


class Brands(unittest.TestCase):
    def test_sections(self):
        self.assertEqual(K.brands_in("Qualcomm Snapdragon 8 Elite Gen 6 tested"), ["snapdragon"])
        self.assertEqual(K.brands_in("Qualcomm confirms job cuts"), ["qualcomm"])
        self.assertEqual(K.brands_in("SpaceX selects Qualcomm Dragonwing for Starlink"), ["dragonwing"])
        self.assertEqual(K.brands_in("Qualcomm and TYM to develop AI-powered robots for farming"), ["qualcomm", "dragonwing"])
        self.assertEqual(K.brands_in("Qualcomm bets on Snapdragon X2 as Qualcomm shares rise"), ["snapdragon", "qualcomm"])

    def test_partners_need_our_brand(self):
        self.assertEqual(K.partners_in("Manchester United beat Arsenal"), [])
        self.assertEqual(K.partners_in("Snapdragon back on Manchester United shirts"), ["manutd"])

    def test_status(self):
        self.assertEqual(K.status("Galaxy S28 bocor pakai Exynos"), "rumour")
        self.assertEqual(K.status("Qualcomm completes aiMotive acquisition"), "confirmed")

    def test_grouping(self):
        a, b = "Qualcomm confirms job cuts amid smartphone chip slump", "Qualcomm confirms global job cuts, 5% layoff at UK unit"
        self.assertGreaterEqual(K.similar(K.tokens(a), K.tokens(b)), .4)
        self.assertLess(K.similar(K.tokens("Xiaomi 18 launches with Snapdragon 8 Elite Gen 6"), K.tokens("OnePlus 16 launches with Snapdragon 8 Elite Gen 6")), .7)


def story(title, host, edition="global", hours=2, **kw):
    return {"title": title, "url": f"https://{host}/x", "host": host, "source": host, "at": iso(now() - timedelta(hours=hours)), "edition": edition, **kw}


class AsiaWatch(unittest.TestCase):
    def test_chinese_names(self):
        self.assertEqual(K.brands_in("小米18搭載Snapdragon 8 Elite Gen 6"), ["snapdragon"])  # no space before the Latin name
        self.assertEqual(K.brands_in("高通第五代骁龙8领先版来临"), ["snapdragon"])
        self.assertEqual(K.brands_in("驍龍 X2 筆電實測"), ["snapdragon"])
        self.assertEqual(K.brands_in("高通发布机器人平台"), ["qualcomm", "dragonwing"])
        for t in ("中国同辐子公司中核高通增资引战", "容忍高通膨或冒險引爆衰退", "鱼跃龙门：2026高考"):
            self.assertEqual(K.brands_in(t), [], t)

    def test_buying_guides_are_not_news(self):
        self.assertTrue(K.noise("最新骁龙旗舰手机有哪些?2026年这三款值得重点看+FAQ", "", "sina.cn"))
        self.assertEqual(K.noise("骁龙8至尊版跑分出炉", "", "sina.cn"), "")

    def test_language_and_place(self):
        st = Store()
        for t, h, e, l, m in (("Redmi A8 Pro 5G lộ diện: Dùng chip Snapdragon", "congngheviet.com", "vn", "vi", "vn"), ("高通下代 Snapdragon X 處理器曝光", "today.line.me", "tw", "zh", "tw"),
                              ("Telefon ini guna cip Snapdragon yang laju dan bateri besar", "amanz.my", "my", "ms", "my"), ("Best Snapdragon phones under Rs 30,000 in India", "gadgets360.com", "in", "en", "in")):
            a = st.d["articles"][st.add(story(t, h, e))]
            self.assertEqual((a["r"], a["l"], a["mk"]), ("asia", l, m), t)
        a = st.d["articles"][st.add(story("HP Snapdragon ini resmi hadir dengan harga murah", "yangcanggih.com", "id"))]
        self.assertEqual((a["r"], a["l"], a.get("mk")), ("id", "id", None))

    def test_worldwide_edition_wins(self):
        st = Store()
        i = st.add(story("Snapdragon X3 laptop spotted on Geekbench", "gadgets360.com", "in"))
        self.assertEqual(st.d["articles"][i]["r"], "asia")
        st.add(story("Snapdragon X3 laptop spotted on Geekbench", "www.gadgets360.com"))
        self.assertEqual((st.d["articles"][i]["r"], st.d["articles"][i]["mk"]), ("global", "in"))
        st.add(story("Snapdragon X3 laptop spotted on Geekbench", "gadgets360.com", "in"))
        self.assertEqual(st.d["articles"][i]["r"], "global")

    def test_asia_stays_out_of_every_other_figure(self):
        st = Store()
        st.add(story("Snapdragon 8 Elite Gen 6 beats Dimensity 9600 in tests", "androidauthority.com"))
        before = json.dumps([R.kpis(st, "snapdragon"), R.sentiment(st, "snapdragon"), R.topics(st, "snapdragon"), R.competitors(st)["list"][0]["week"]])
        for n in range(5):
            st.add(story(f"骁龙8 Gen {n} 手机暴跌 天玑", "news.mydrivers.com", "cn"))
        st.cluster()
        self.assertEqual(before, json.dumps([R.kpis(st, "snapdragon"), R.sentiment(st, "snapdragon"), R.topics(st, "snapdragon"), R.competitors(st)["list"][0]["week"]]))
        self.assertEqual(len(R.news(st, "snapdragon")), 1)
        x = R.asia(st, "snapdragon")
        self.assertEqual(x["markets"][0]["k"], "cn")
        self.assertEqual((x["markets"][0]["n"], x["markets"][0]["neg"]), (5, 5))
        self.assertTrue(x["news"] and all(a["mk"] == "cn" for a in x["news"]))
        self.assertEqual(st.add(story("天玑9600 手机发布", "ithome.com", "cn")), "")  # rivals alone are not Asia Watch news

    def test_newsrooms_are_news_but_not_opinion(self):
        st = Store()
        i = st.add(story("Lenovo unveils its best Snapdragon X2 laptop yet", "news.lenovo.com", pr=True))
        self.assertEqual(st.d["articles"][i]["st"], "official")
        self.assertEqual((R.kpis(st, "snapdragon")["all"]["n"], len(R.news(st, "snapdragon"))), (0, 1))

    def test_feed_dates(self):
        self.assertEqual(F.when("Wed, 30 Dec 2026 19:52:00 GMT+7"), "2026-12-30T12:52:00Z")
        self.assertEqual(F.when("Wed, 30 Dec 2026 19:52:00 GMT"), "2026-12-30T19:52:00Z")
        self.assertEqual(F.when("12/30/2026 3:39:00 PM", 7), "2026-12-30T08:39:00Z")
        self.assertEqual(F.when("2026-12-30  07:12:51", 8), "2026-12-29T23:12:51Z")

    def test_moods(self):
        for t, v in (("高通股价暴跌", -1), ("骁龙跑分创新高", 1), ("Qualcomm bị kiện vì bằng sáng chế", -1), ("骁龙8 Gen 6 手机发布", 0)):
            self.assertEqual(score(t, "qualcomm" if "高通" in t or "Qual" in t else "snapdragon"), v, t)


class Mood(unittest.TestCase):
    def test_both_sides_of_a_comparison(self):
        t = "MediaTek Kalahkan Snapdragon di Pasar Chipset Global"
        self.assertEqual((score(t, "mediatek"), score(t, "snapdragon")), (1, -1))
        t = "Samsung drops Snapdragon for Exynos in Galaxy S27"
        self.assertEqual((score(t, "exynos"), score(t, "snapdragon")), (1, -1))

    def test_plain_launch_is_neutral(self):
        self.assertEqual(score("Redmi A8 Pro 5G Segera Meluncur, Andalkan Chip Snapdragon", "snapdragon"), 0)

    def test_rising_price_is_not_growth(self):
        self.assertEqual(score("Samsung Could Put Exynos in the Galaxy S28 Ultra as Snapdragon Prices Climb", "snapdragon"), -1)

    def test_accuracy_on_labelled_headlines(self):
        """252 headlines labelled by hand. Set C was scored once before any rule was adjusted to it: 0.82."""
        sets = json.loads((HERE / "headlines.json").read_text())
        for name, least in (("A", .95), ("B", .90), ("C", .80)):
            rows = sets[name]
            hit = [score(t, b.lower()) == v for v, b, t in rows]
            flip = [t for v, b, t in rows if v * score(t, b.lower()) == -1]
            self.assertGreaterEqual(sum(hit) / len(hit), least, name)
            self.assertLessEqual(len(flip), 1, flip)


class Counting(unittest.TestCase):
    def fill(self, st, days, n=10):
        for d in days:
            for r in ("id", "global"):
                for k in C.DAILY_KEYS:
                    st.d["counts"].setdefault(d, {}).setdefault(r, {})[k] = n

    def test_missing_is_not_zero(self):
        st = Store()
        self.assertIsNone(st.daily("id", "snapdragon", "2026-12-01", "news"))
        self.assertEqual(R.share_of_voice(st, "snapdragon")["id"]["d7"]["rows"], [])

    def test_shares_add_up(self):
        st = Store()
        self.fill(st, R.last_days(7))
        rows = R.share_of_voice(st, "snapdragon")["id"]["d7"]
        self.assertEqual((rows["days"], rows["total"]), (7, 560))
        self.assertAlmostEqual(sum(x["share"] for x in rows["rows"]), 100, delta=.5)

    def test_small_samples_give_no_percentage(self):
        small = {"total": 21, "days": 7, "rows": [{"k": "dragonwing", "name": "Dragonwing", "n": 3, "share": 14.3}, {"k": "nvidia", "name": "NVIDIA", "n": 18, "share": 85.7}]}
        self.assertNotIn("%</b>", report.bars(small, "dragonwing", 0))
        self.assertIn("Insufficient sample", report.bars(small, "dragonwing", 0))
        self.assertIn("14.3%", report.bars({**small, "total": 60}, "dragonwing", 0))

    def test_every_program_uses_the_same_limits(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        self.assertIn(f"share: {C.MIN_SHARE}, mood: {C.MIN_MOOD}", (root / "portal/core.js").read_text(encoding="utf-8"))
        models = (root / "app/src/main/java/net/pujakarya/qsdradar/data/Models.kt").read_text(encoding="utf-8")
        self.assertIn(f"MIN_SHARE = {C.MIN_SHARE}\n", models)
        self.assertIn(f"MIN_MOOD = {C.MIN_MOOD}\n", models)

    def test_a_day_counts_only_when_every_name_was_counted(self):
        st = Store()
        self.fill(st, R.last_days(7))
        del st.d["counts"][R.last_days(1)[0]]["id"]["exynos"]
        self.assertEqual(R.share_of_voice(st, "snapdragon")["id"]["d7"]["days"], 6)

    def test_correction_wins(self):
        st = Store()
        i = st.add({"title": "Qualcomm shares slump on weak forecast", "url": "https://x.y/z", "at": iso(now()), "source": "Reuters", "host": "reuters.com"})
        self.assertEqual(st.d["articles"][i]["sn"]["qualcomm"], -1)
        self.assertEqual(st.correct({f"{i}:qualcomm": 0, "gone:qualcomm": 1}), 1)
        self.assertEqual(st.d["articles"][i]["sn"]["qualcomm"], 0)
        self.assertEqual(st.d["articles"][i]["by"]["qualcomm"], "admin")

    def test_sponsorship_stays_out_of_product_mood(self):
        st = Store()
        for t in ("Snapdragon wins award with Manchester United kit", "Snapdragon laptops struggle with bugs"):
            st.add({"title": t, "url": "https://x.y/" + t[:9], "at": iso(now()), "source": "Reuters", "host": "reuters.com"})
        self.assertEqual(R.kpis(st, "snapdragon")["all"], {"n": 1, "pos": 0, "neu": 0, "neg": 1, "net": -100})

    def test_state_survives_packing(self):
        d = {"a": "骁龙", "n": [1, None]}
        self.assertEqual(unpack(pack(d)), d)

    def test_old_and_future_items_are_refused(self):
        st = Store()
        for at in (iso(now() - timedelta(days=C.KEEP_DAYS + 2)), iso(now() + timedelta(days=2)), ""):
            self.assertEqual(st.add({"title": "Snapdragon X2 chip news", "url": "u", "at": at, "host": "reuters.com"}), "")


class Places(unittest.TestCase):
    """Indonesia and all other countries are told apart in every figure, list and summary."""
    def setUp(self):
        self.st = Store()
        def add(title, host, edition):
            return self.st.add({"title": title, "url": f"https://{host}/{len(self.st.d['articles'])}", "at": iso(now() - timedelta(hours=3)), "source": host, "host": host, "edition": edition})
        self.home = [add("Snapdragon 8 Elite Gen 6 terbukti kencang dan hemat daya", "tekno.example.id", "id"), add("Ponsel Snapdragon terbaru resmi meluncur di Indonesia", "detik.com", "id"),
                     add("Laptop Snapdragon X2 mulai dijual, ini harganya", "kompas.com", "id"), add("Snapdragon phones win praise in Jakarta", "en.example.co.id", "global")]
        self.away = [add("Snapdragon X2 laptops struggle with bugs", "theverge.com", "global"), add("Snapdragon phone overheats and crashes, users complain", "reuters.com", "global"),
                     add("Snapdragon chip hit by serious security flaw", "bbc.com", "global")]
        self.st.cluster()
        self.p = R.brand_payload(self.st, "snapdragon")

    def test_every_list_keeps_to_its_place(self):
        k = self.p["kpi"]["regions"]
        self.assertEqual((k["id"]["n"], k["global"]["n"], self.p["kpi"]["all"]["n"]), (4, 3, 7))
        self.assertGreater(k["id"]["net"], 0)
        self.assertLess(k["global"]["net"], 0)
        for r, ids in (("id", self.home), ("global", self.away)):
            self.assertEqual({a["r"] for a in self.p["places"][r]["top"]}, {r})
            self.assertEqual({a["id"] for a in self.p["news"] if a["r"] == r}, set(ids))
            self.assertEqual(sum(t["n"] for t in self.p["places"][r]["topics"]), sum(1 for a in self.p["news"] if a["r"] == r and a["tp"] != "general"))

    def test_same_story_is_grouped_within_one_place(self):
        st = Store()
        for host in ("jakartanews.id", "surabayanews.id", "reuters.com", "bbc.com"):
            st.add({"title": "Snapdragon 8 Elite Gen 6 launch event starts today", "url": f"https://{host}/a", "at": iso(now()), "source": host, "host": host, "edition": "global"})
        st.cluster()
        self.assertEqual(sorted((a["r"], a["n"]) for a in st.recent(1, "snapdragon", leads=True)), [("global", 2), ("id", 2)])

    def test_summaries_are_written_from_one_place_only(self):
        seen = {}
        with mock.patch.object(ai, "bulletin", side_effect=lambda name, place, facts: seen.update({place: facts})):
            latest = {}
            pay = {b: R.brand_payload(self.st, b) for b in C.BRANDS}
            done = bulletin.refresh(latest, pay, {"list": []}, True)
        self.assertEqual(len(done), 6)
        self.assertEqual(set(seen), {"in Indonesia", "in global media"})  # the quiet brands need no AI
        self.assertIn("resmi meluncur", seen["in Indonesia"])
        self.assertNotIn("struggle with bugs", seen["in Indonesia"])
        self.assertNotIn("resmi meluncur", seen["in global media"])
        t = pay["snapdragon"]["bulletin"]["text"]
        self.assertTrue(t["en"]["points"][0].startswith("Indonesia: ") and t["en"]["points"][-1].startswith("Global: "))
        self.assertTrue(t["id"]["points"][-1].startswith("Global: ") and t["zh"]["points"][-1].startswith("全球："))
        self.assertEqual([r for r in C.PLACES if pay["snapdragon"]["places"][r]["bulletin"]["by"] == "auto"], list(C.PLACES))
        with mock.patch.object(ai, "on", return_value=True), mock.patch.object(ai, "bulletin", return_value={"en": {"headline": "H", "points": ["a", "b"], "watch": ""}}):
            self.assertEqual(len(bulletin.refresh(latest, pay, {"list": []}, False)), 2)  # only the two that AI could not write last time
            self.assertEqual(bulletin.refresh(latest, pay, {"list": []}, False), [])

    def test_one_chip_does_not_fill_the_list(self):
        st = Store()
        for n, t in enumerate(("Snapdragon 7 Gen 6 leaks with new cores", "What the Snapdragon 7 Gen 6 changes for buyers", "骁龙 7 Gen 6 架构曝光", "Benchmark shows Snapdragon 7 Gen 6 speed", "Snapdragon X2 laptop on sale")):
            st.add({"title": t, "url": f"https://site{n}.com/a", "at": iso(now()), "source": "s", "host": f"site{n}.id", "edition": "id"})
        st.cluster()
        got = [a["t"] for a in R.top_stories(st, "snapdragon", place="id")]
        self.assertEqual((len(got), sum("7 Gen 6" in t for t in got)), (3, 2))

    def test_indonesian_media_do_not_count_abroad(self):
        got = [{"title": "Snapdragon phones win praise in Jakarta", "host": "en.example.co.id"}, {"title": "Snapdragon X2 laptops tested", "host": "theverge.com"}]
        self.st.count("2026-12-01", "global", "snapdragon", got, frozenset())
        self.assertEqual(self.st.daily("global", "snapdragon", "2026-12-01", "news"), 1)

    def test_a_day_is_counted_after_midnight_and_again_after_noon(self):
        jobs, day = [("id", "snapdragon")], "2026-12-30"
        at = lambda s: mock.patch("crawler.store.now", lambda: datetime.fromisoformat(s + "+07:00"))  # noqa: E731
        due = lambda: [d for d, _, _ in self.st.missing_days(1, jobs)]  # noqa: E731
        self.st.d["counts"][day] = {"id": {"snapdragon": 18}}  # counted by an older version, with Google's day
        with at("2026-12-31T00:20"):
            self.assertEqual(due(), [day])
            self.st.d["counted"][day] = "2026-12-30T17:20:00Z"
            self.assertEqual(due(), [])
        with at("2026-12-31T12:30"):
            self.assertEqual(due(), [day])
            self.st.d["counted"][day] = "2026-12-31T05:30:00Z"
            self.assertEqual(due(), [])
            del self.st.d["counts"][day]["id"]["snapdragon"]
            self.assertEqual(due(), [day])

    def test_days_counted_late_are_never_compared(self):
        """Google returns fewer headlines for older days. Two weeks filled in at once showed a rise of 95% that never happened."""
        days = R.last_days(14)
        for i, d in enumerate(days):
            self.st.d["counts"][d] = {"id": {"snapdragon": 20 if i < 7 else 50}, "global": {"snapdragon": 50}}
            self.st.d["counted"][d] = f"{days[-1]}T18:00:00Z"
        self.assertEqual([self.st.on_time(d) for d in days], [False] * 11 + [True] * 3)
        self.assertIsNone(R.kpis(self.st, "snapdragon")["regions"]["id"]["before"])
        self.assertIsNone(self.st.usual("id", "snapdragon", days))
        for d in days:
            self.st.d["counted"][d] = f"{d}T18:00:00Z"
        self.assertEqual(R.kpis(self.st, "snapdragon")["regions"]["id"]["before"], 140)
        self.assertEqual(self.st.usual("id", "snapdragon", days), 35)

    def test_a_wib_day_needs_two_google_days(self):
        def search(query, edition, day="", recent=""):
            hours = {"2026-12-29": ("2026-12-29T16:00:00Z", "2026-12-29T18:00:00Z", "2026-12-30T08:00:00Z"), "2026-12-30": ("2026-12-30T08:00:00Z", "2026-12-30T16:00:00Z", "2026-12-30T18:00:00Z")}.get(day, ())
            return [{"title": f"Snapdragon X2 laptop story {h}", "url": "https://a.b/" + h, "at": h, "source": "s", "host": "theverge.com", "edition": edition} for h in hours]
        with mock.patch("crawler.store.now", lambda: datetime.fromisoformat("2026-12-31T00:20+07:00")), mock.patch("crawler.main.now", lambda: datetime.fromisoformat("2026-12-31T00:20+07:00")), \
                mock.patch.multiple("crawler.fetch", google_news=search, feed=mock.Mock(side_effect=OSError("off")), youtube=mock.Mock(side_effect=OSError("off")), hacker_news=mock.Mock(return_value=[]),
                                    qualcomm_urls=mock.Mock(return_value=[]), tkdn=mock.Mock(return_value=[])), mock.patch("crawler.main.log"):
            crawl.collect(self.st, {}, [], 1)
        self.assertEqual(self.st.d["counts"]["2026-12-30"]["global"]["snapdragon"], 3)  # 01:00, 15:00 (in both searches, counted once) and 23:00 WIB, not the evening before or the night after
        self.assertEqual(list(self.st.d["counted"]), ["2026-12-30"])


class Text(unittest.TestCase):
    def test_ai_may_not_add_numbers(self):
        self.assertTrue(ai.grounded("Revenue fell 26% to $5.14 billion", "26% ... 5.14 ..."))
        self.assertFalse(ai.grounded("Revenue fell 30%", "26%"))
        self.assertTrue(ai.grounded("1.500 karyawan", "1,500 employees"))

    def test_headlines_in_title_case(self):
        self.assertEqual(ai.headline_case("Indonesian Coverage of Qualcomm Rises slightly amid new vivo and iQOO phones"), "Indonesian Coverage of Qualcomm Rises Slightly amid New vivo and iQOO Phones")

    def test_bulletin_without_data(self):
        for b in C.BRANDS:
            for r in C.PLACES:
                x = bulletin.write(R.brand_payload(Store(), b), [], r)
                self.assertEqual((set(x["text"]), x["by"]), ({"en", "id", "zh"}, "quiet"))
                self.assertTrue(all(v["points"] and v["headline"] and "{" not in v["headline"] + v["points"][0] for v in x["text"].values()))

    def test_feed_reader(self):
        rss = b'<rss><channel><item><title>A &amp; B</title><link>https://a.b/c</link><pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate><description>&lt;p&gt;Hi&lt;/p&gt;</description></item></channel></rss>'
        atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title><link rel="alternate" href="https://a.b/d"/><updated>2026-12-29T17:00:00+07:00</updated></entry></feed>'
        self.assertEqual(F.parse_feed(rss)[0], {"title": "A & B", "url": "https://a.b/c", "text": "Hi", "at": "2026-12-29T10:00:00Z", "source": "", "source_url": ""})
        self.assertEqual((F.parse_feed(atom)[0]["url"], F.parse_feed(atom)[0]["at"]), ("https://a.b/d", "2026-12-29T10:00:00Z"))

    def test_a_web_page_is_not_a_feed(self):
        with self.assertRaisesRegex(ValueError, "web page"):
            F.parse_feed(b"<!DOCTYPE html><html><head><meta charset=utf-8><body>One moment, please...</body></html>")

    def test_tkdn_page(self):
        rows = F.parse_tkdn((HERE / "tkdn.html").read_text(), "xiaomi")
        self.assertEqual({k: rows[0][k] for k in ("brand", "model", "kind", "spec", "tkdn", "at")},
                         {"brand": "Redmi", "model": "2612ERNB3A", "kind": "Smartphone", "spec": "4G", "tkdn": "38.08%", "at": "2026-12-23"})

    def test_share_price_opinions_do_not_lead(self):
        for t in ("Your Qualcomm Stock Is Cheaper, Not Safer", "Mengapa saham Qualcomm turun hari ini?", "Is Qualcomm (QCOM) undervalued?"):
            self.assertTrue(R.STOCK_TALK.search(t), t)
        for t in ("Qualcomm Faces a 24% Drop in Android Chip Revenue", "Qualcomm's market share grows in cars"):
            self.assertFalse(R.STOCK_TALK.search(t), t)

    def test_numbers_follow_the_language(self):
        self.assertEqual([bulletin.figure(1234, i) for i in range(3)], ["1,234", "1.234", "1,234"])
        self.assertEqual([bulletin.figure(51.1, i) for i in range(3)], ["51.1", "51,1", "51.1"])

    def test_video_text_ends_cleanly(self):
        self.assertEqual(R.short("A higher standard is here, from the lab to your hands. Go behind the scenes of the new camera, " + "word " * 40), "A higher standard is here, from the lab to your hands.")
        self.assertTrue(R.short("word " * 60).endswith("word…"))
        self.assertEqual(R.short("Holiday fun. https://bit.ly/x more"), "Holiday fun.")

    def test_indonesian_edition_needs_one_word(self):
        self.assertEqual(K.is_indonesian("Snapdragon 7 Gen 6 Dikabarkan Muncul", "id"), True)
        self.assertEqual(K.is_indonesian("Snapdragon 7 Gen 6 Tablet Review"), False)
        for t in ("Qualcomm Siapkan Snapdragon 7 Gen 6, Arsitektur CPU Mirip Generasi Sebelumnya", "Snapdragon 8 Elite Extreme Gen 7 Pangkas Bandwidth Memori"):
            self.assertEqual(language_of(t, "id"), "id", t)
        for t in ("AMD, ASML and Qualcomm Face Different AI Growth Prospects", "Arizona Faces Duke in Holiday Bowl at Snapdragon Stadium"):
            self.assertEqual(language_of(t, "id"), "en", t)

    def test_outlet_name_is_not_part_of_a_headline(self):
        for t in ("Snapdragon 8 Gen 6, Apa Bedanya? - sumeks.disway.id", "Snapdragon 8 Gen 6, Apa Bedanya? - Sumeks", "Snapdragon 8 Gen 6, Apa Bedanya? - Sumeks - SUMEKS"):
            self.assertEqual(F.headline(t, "Sumeks"), "Snapdragon 8 Gen 6, Apa Bedanya?")
        self.assertEqual(F.headline("Snapdragon 8 Gen 6 - faster, cooler and out now", "PhoneArena"), "Snapdragon 8 Gen 6 - faster, cooler and out now")


if __name__ == "__main__":
    unittest.main()
