import json
import pathlib
import unittest
from datetime import timedelta

from crawler import ai, bulletin, classify as K, config as C, fetch as F, rollup as R
from crawler.sentiment import score
from crawler.store import Store, iso, now, pack, unpack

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


class Text(unittest.TestCase):
    def test_ai_may_not_add_numbers(self):
        self.assertTrue(ai.grounded("Revenue fell 26% to $5.14 billion", "26% ... 5.14 ..."))
        self.assertFalse(ai.grounded("Revenue fell 30%", "26%"))
        self.assertTrue(ai.grounded("1.500 karyawan", "1,500 employees"))

    def test_bulletin_without_data(self):
        for b in C.BRANDS:
            t = bulletin.write(R.brand_payload(Store(), b), [])["text"]
            self.assertEqual(set(t), {"en", "id", "zh"})
            self.assertTrue(all(t[x]["points"] for x in t))

    def test_feed_reader(self):
        rss = b'<rss><channel><item><title>A &amp; B</title><link>https://a.b/c</link><pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate><description>&lt;p&gt;Hi&lt;/p&gt;</description></item></channel></rss>'
        atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title><link rel="alternate" href="https://a.b/d"/><updated>2026-12-29T17:00:00+07:00</updated></entry></feed>'
        self.assertEqual(F.parse_feed(rss)[0], {"title": "A & B", "url": "https://a.b/c", "text": "Hi", "at": "2026-12-29T10:00:00Z", "source": "", "source_url": ""})
        self.assertEqual((F.parse_feed(atom)[0]["url"], F.parse_feed(atom)[0]["at"]), ("https://a.b/d", "2026-12-29T10:00:00Z"))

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

    def test_outlet_name_is_not_part_of_a_headline(self):
        for t in ("Snapdragon 8 Gen 6, Apa Bedanya? - sumeks.disway.id", "Snapdragon 8 Gen 6, Apa Bedanya? - Sumeks", "Snapdragon 8 Gen 6, Apa Bedanya? - Sumeks - SUMEKS"):
            self.assertEqual(F.headline(t, "Sumeks"), "Snapdragon 8 Gen 6, Apa Bedanya?")
        self.assertEqual(F.headline("Snapdragon 8 Gen 6 - faster, cooler and out now", "PhoneArena"), "Snapdragon 8 Gen 6 - faster, cooler and out now")


if __name__ == "__main__":
    unittest.main()
