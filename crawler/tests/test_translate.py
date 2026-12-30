"""The checks that decide whether a translation may be shown. The headlines are real ones."""
import time
import unittest
from unittest import mock

from crawler import translate as T

GOOD = [  # original, its language, (English, Indonesian, Chinese)
    ("Trên tay vivo Y32 5G: Độ bền chuẩn quân đội, chip Snapdragon 4 Gen 2, pin 8.000 mAh", "vi", ("Hands-on with the vivo Y32 5G: military-grade durability, Snapdragon 4 Gen 2 chip, 8,000 mAh battery",
     "Menjajal vivo Y32 5G: ketahanan standar militer, chip Snapdragon 4 Gen 2, baterai 8.000 mAh", "vivo Y32 5G 上手：军工级耐用，搭载骁龙 4 Gen 2 芯片，8000mAh 电池")),
    ("HONOR 800 series rò rỉ màn hình rộng 6.39 inch, chip Snapdragon 8 Elite Gen 5 và ba camera 200MP", "vi", ("HONOR 800 series leak: wide 6.39-inch display, Snapdragon 8 Elite Gen 5 chip and three 200MP cameras",
     "Bocoran seri HONOR 800: layar lebar 6,39 inci, chip Snapdragon 8 Elite Gen 5, dan tiga kamera 200MP", "HONOR 800 系列泄露：6.39 英寸宽屏、骁龙 8 Elite Gen 5 芯片与三颗 2 亿像素摄像头")),
    ("REDMI A8 Pro 5G ra mắt ngày 11/1: chip Snapdragon, camera chính 50MP", "vi", ("REDMI A8 Pro 5G launches on January 11: Snapdragon chip, 50MP main camera", "REDMI A8 Pro 5G meluncur 11 Januari: chip Snapdragon, kamera utama 50MP", "REDMI A8 Pro 5G 将于 1 月 11 日发布：骁龙芯片，5000 万像素主摄")),
    ("Qualcomm kiếm khoảng 6 tỷ USD từ Apple năm ngoái", "vi", ("Qualcomm earned about 6 billion USD from Apple last year", "Qualcomm meraup sekitar 6 miliar dolar AS dari Apple tahun lalu", "高通去年从苹果获得约 60 亿美元")),
    ("奇瑞全新艾瑞泽7正式上市,1.5T+骁龙8155,售价7.39万起", "zh", ("Chery's all-new Arrizo 7 goes on sale with a 1.5T engine and Snapdragon 8155, from 73,900 yuan", "Arrizo 7 terbaru dari Chery resmi dijual dengan mesin 1.5T dan Snapdragon 8155, mulai 73.900 yuan", "")),
    ("双2亿影像,小米18 Max爆料:骁龙8E6大屏旗舰暂定2027年二季度", "zh", ("Dual 200MP cameras: Xiaomi 18 Max leak points to a large-screen Snapdragon 8 Elite Gen 6 flagship in the second quarter of 2027",
     "Kamera ganda 200MP: bocoran Xiaomi 18 Max mengarah ke flagship layar besar Snapdragon 8 Elite Gen 6 pada kuartal kedua 2027", "")),
    ("第六代骁龙8至尊版加持,小米18小机身也能打", "zh", ("With Snapdragon 8 Elite Gen 6, the compact Xiaomi 18 can still compete", "Dengan Snapdragon 8 Elite Gen 6, Xiaomi 18 yang ringkas tetap mampu bersaing", "")),
    ("高通第五代骁龙8领先版曝光 联想moto razr X全球首发", "zh", ("Snapdragon 8 Gen 5 Leading Version leaks, with the Lenovo moto razr X first in the world to use it",
     "Snapdragon 8 Gen 5 Leading Version bocor, Lenovo moto razr X jadi yang pertama di dunia memakainya", "")),
    ("三星 Galaxy S27 系列四款機型全數曝光!Pro 版搭載 6.5 吋螢幕,Ultra 傳全面採用高通晶片", "zh", ("All four Samsung Galaxy S27 models leak: the Pro gets a 6.5-inch screen, and the Ultra is said to use only Qualcomm chips",
     "Keempat model Samsung Galaxy S27 bocor: Pro berlayar 6,5 inci, Ultra kabarnya sepenuhnya memakai chip Qualcomm", "三星 Galaxy S27 系列四款机型全数曝光!Pro 版搭载 6.5 英寸屏幕,Ultra 传全面采用高通芯片")),
    ("Harga iQOO 16 di Indonesia Mulai Rp 21 Jutaan, Pakai Snapdragon 8 Elite Extreme Gen 6", "id", ("iQOO 16 price in Indonesia starts in the Rp21 million range, with Snapdragon 8 Elite Extreme Gen 6", "", "iQOO 16 印尼售价 2100 万印尼盾起，搭载骁龙 8 Elite Extreme Gen 6")),
    ("Analyst sees Qualcomm's handset chip revenue falling to $11 billion in 2027", "en", ("", "Analis memperkirakan pendapatan chip ponsel Qualcomm turun menjadi $11 miliar pada 2027", "分析师预计高通手机芯片营收 2027 年将降至 110 亿美元")),
    ("4 Rekomendasi HP Xiaomi RAM 8 GB Snapdragon, Harga Mulai Rp2,699 Juta", "id", ("4 Recommended Xiaomi Phones With 8 GB of RAM and Snapdragon, Prices From Rp2.699 Million", "", "4 款推荐的小米骁龙手机：8 GB 内存，售价 269.9 万印尼盾起")),
    ("7 HP Snapdragon RAM 6 GB, Harga Mulai Rp2 Jutaan", "id", ("7 Snapdragon Phones With 6 GB of RAM, From the Rp2 Million Range", "", "7 款 6 GB 内存骁龙手机，售价 200 多万印尼盾起")),
    ("HP Snapdragon Terbaik Harga Rp2-3 Juta", "id", ("Best Snapdragon Phones for Rp2-3 Million", "", "200 万至 300 万印尼盾的最佳骁龙手机")),
    ("Qualcomm FY26 Automotive Revenue Tops $1.2B", "en", ("", "Pendapatan Otomotif Qualcomm pada Tahun Fiskal 2026 Melampaui $1,2 Miliar", "高通 2026 财年汽车业务营收突破 12 亿美元")),
]
BAD = [  # original, its language, target, a wrong translation, what is wrong
    ("pin 8.000 mAh, chip Snapdragon 4 Gen 2", "vi", "en", "80,000 mAh battery, Snapdragon 4 Gen 2 chip", "numbers differ"),
    ("Snapdragon 7 Gen 6 rò rỉ", "vi", "en", "Snapdragon 7 Gen 5 leaks", "numbers differ"),
    ("双2亿影像,小米18 Max爆料", "zh", "en", "Dual 20MP cameras: Xiaomi 18 Max leak", "numbers differ"),
    ("骁龙8797与IM Claw落地智己LS9", "zh", "en", "Snapdragon 8797 arrives in the IM LS7", "model names changed"),
    ("高通中端芯片要换代了", "zh", "en", "A new mid-range chip is coming", "names are missing: Qualcomm"),
    ("Moto G88 lộ trọn bộ cấu hình", "vi", "en", "Moto G88 with Snapdragon leaks in full", "not in the original: Snapdragon"),
    ("Chip Snapdragon mới ra mắt hôm nay", "vi", "id", "Chip Snapdragon mới ra mắt hôm nay", "Vietnamese"),
    ("高通发布新芯片", "zh", "id", "Qualcomm 发布 chip baru", "Chinese letters"),
    ("HP Snapdragon Harga Rp2 Jutaan", "id", "en", "Snapdragon Phones From Rp3 Million", "numbers differ"),
    ("Redmi A8 Pro 5G Segera Meluncur", "id", "en", "Redmi A9 Pro 5G Launches Soon", "model names changed"),
    ("Qualcomm unveils a new chip", "en", "zh", "Qualcomm unveils a new chip", "not in Chinese"),
    ("Snapdragon X2 Elite laptop costs less now", "en", "id", "Snapdragon X2 Elite laptop costs less now", "not translated"),
]


class Checks(unittest.TestCase):
    def test_right_translations_pass(self):
        for original, lang, three in GOOD:
            for to, text in zip(T.LANGS, three):
                if to == lang and text:
                    self.assertEqual(T.simplified(original), text)
                elif text:
                    self.assertEqual(T.fault(original, lang, T.tidy(text, to), to), "", f"{to}: {text}")

    def test_wrong_translations_are_refused(self):
        for original, lang, to, text, reason in BAD:
            self.assertIn(reason, T.fault(original, lang, T.tidy(text, to), to), text)

    def test_chinese_forms(self):
        self.assertEqual(T.simplified("聯發科天璣9600 記憶體"), "联发科天玑9600 内存")
        self.assertEqual(T.simplified("高通骁龙7 Gen 6测试机曝光"), "高通骁龙7 Gen 6测试机曝光")
        self.assertEqual(T.prepared("第五代骁龙8至尊版"), "骁龙 8 Elite Gen 5")
        self.assertEqual(T.tidy("Qualcomm's Snapdragon 8 Elite Gen 6 is faster", "en"), "Snapdragon 8 Elite Gen 6 is faster")
        self.assertEqual(T.tidy("高通 Snapdragon X2 發布", "zh"), "骁龙 X2 发布")


class Flow(unittest.TestCase):
    def page(self):
        a = {"id": "1", "t": "Snapdragon 7 Gen 6 rò rỉ", "l": "vi", "d": "2026-12-30T01:00:00Z", "k": "news"}
        b = {"id": "2", "t": "三星改用高通晶片", "l": "zh", "d": "2026-12-30T02:00:00Z", "k": "news"}
        return {"snapdragon": {"top": [], "news": [], "asia": {"news": [a, b]}, "alerts": []}}, a, b

    def test_a_wrong_answer_is_asked_again_and_nothing_twice(self):
        calls = []

        def gemini(prompt, schema, lite=True, **_):
            batch = __import__("json").loads(prompt[prompt.rindex("\n\n") + 2:])
            calls.append(batch)
            out = []
            for x in batch:
                if "Gen 6" in x["text"]:
                    n = "6" if "fix" in x else "5"
                    out.append({"i": x["i"], "l": "vi", "en": f"Snapdragon 7 Gen {n} leaks", "id": f"Snapdragon 7 Gen {n} bocor", "zh": f"骁龙 7 Gen {n} 泄露"})
                else:
                    out.append({"i": x["i"], "l": "zh", "en": "Samsung switches to Qualcomm chips", "id": "Samsung beralih ke chip Qualcomm", "zh": ""})
            return out

        memory = {}
        with mock.patch.object(T.ai, "on", return_value=True), mock.patch.object(T.ai, "ask", side_effect=gemini):
            pay, a, b = self.page()
            r = T.run(memory, pay, time.time() + 60, log=lambda s: None)
            T.fill(memory, pay)
            self.assertEqual((r["done"], r["left"], len(calls)), (2, 0, 2))
            self.assertIn("missing 6", calls[1][0]["fix"])
            self.assertEqual(a["tt"], {"en": "Snapdragon 7 Gen 6 leaks", "id": "Snapdragon 7 Gen 6 bocor", "zh": "骁龙 7 Gen 6 泄露"})
            self.assertEqual(b["tt"]["zh"], "三星改用高通芯片")
            T.run(memory, self.page()[0], time.time() + 60, log=lambda s: None)
            self.assertEqual(len(calls), 2)

    def test_without_ai_the_original_stays(self):
        pay, a, b = self.page()
        memory = {}
        with mock.patch.object(T.ai, "on", return_value=False):
            self.assertEqual(T.run(memory, pay, time.time() + 60, log=lambda s: None)["left"], 2)
        T.fill(memory, pay)
        self.assertNotIn("tt", a)
        self.assertEqual(b["tt"], {"zh": "三星改用高通芯片"})
