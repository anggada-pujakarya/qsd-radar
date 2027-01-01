"""Who we track and how we tell them apart. The Google Sheet can override the lists marked (Sheet)."""
import re

VERSION = "1.0.0"
BRANDS = ("snapdragon", "qualcomm", "dragonwing")
BRAND_NAMES = {"snapdragon": "Snapdragon", "qualcomm": "Qualcomm", "dragonwing": "Dragonwing"}


def rx(p: str) -> re.Pattern:
    return re.compile(p, re.I | re.A)  # ASCII word edges, so "搭載Snapdragon" is found without a space


# --- our three brands -------------------------------------------------------------------------------------------
BRAND_RX = {
    "snapdragon": rx(r"\bsnapdragon\b|骁龙|驍龍|\badreno\b|\boryon\b"),
    # Dragonfly is Qualcomm's data-centre brand. It is a common word, so it only counts next to Qualcomm.
    # 高通 also starts "high inflation" and "high throughput", and 中核高通 is a nuclear medicine company.
    "qualcomm": rx(r"\bqualcomm\b|(?<!中核)高通(?![胀脹膨量道过過])|\bqcom\b|cristiano amon"),
    "dragonwing": rx(r"\bdragonwing\b|(?<!鱼)(?<!魚)(?:跃龙(?!门)|躍龍(?!門))|\barduino uno q\b"
                     r"|\bqualcomm\b.{0,40}\b(?:iq-?\d{1,4}|qcs\d{4}|qcm\d{4}|qrb\d{4}|qru100|qdu100|rb3 gen 2)\b"),
}
# Qualcomm news about the markets Dragonwing serves, even when the headline doesn't use the name. Shown as "Dragonwing Market".
DRAGONWING_MARKET = rx(r"\bqualcomm\b.*\b(?:iot|industrial|industry 4\.0|robot(?:s|ics)?|humanoid|drones?|tractors?|agricultur\w+|farm(?:ing)?|surveillance|smart (?:city|factory|camera|home|retail)"
                       r"|edge ai|embedded|arduino|routers?|wi-?fi [78]|fixed wireless|fwa|5g ran|private 5g|point of sale|frontline workers?|zebra|logistics|warehouse|retail)\b"
                       r"|高通.*(?:物联网|物聯網|机器人|機器人|工业|工業|工控|无人机|無人機|路由器)")
# Old launches that search engines re-date as new.
OLD_NEWS = rx(r"snapdragon (?:8[0-8]\d|7[0-9]{2}|8 gen 1)\b")
# "Qualcomm Snapdragon 8" is Snapdragon news; it is Qualcomm news only when the company itself is the subject.
PRODUCT_PREFIX = rx(r"\bqualcomm(?:['’]s)?\s+(?=snapdragon|dragonwing|adreno|oryon)|高通\s*(?=(?:第.{1,2}代)?\s*(?:骁龙|驍龍|跃龙|躍龍|snapdragon|dragonwing|adreno))")

# --- competitors: key -> (name, pattern) --------------------------------------------------------------------------
PEERS = {
    "mediatek": ("MediaTek", rx(r"\bmedia\s?tek\b|\bdimensity\b|\bhelio [gp]\d|联发科|聯發科|天玑|天璣")),
    "exynos": ("Samsung Exynos", rx(r"\bexynos\b|猎户座|獵戶座")),
    "apple": ("Apple Silicon", rx(r"\bapple silicon\b|\ba(?:19|20|21)(?: pro)?\b(?! ?5g)|\bapple m[4-7]\b|\bm[4-7] (?:pro|max|ultra)\b|\bmacbook\b.{0,40}\bm[4-7]\b")),
    "tensor": ("Google Tensor", rx(r"\b(?:google )?tensor g\d\b|\bgoogle tensor\b")),
    "kirin": ("Huawei Kirin", rx(r"\bkirin\b|麒麟")),
    "unisoc": ("Unisoc", rx(r"\bunisoc\b|紫光展锐")),
    "xring": ("Xiaomi XRING", rx(r"\bxring\b|玄戒")),
    "intel": ("Intel", rx(r"\bintel\b|\bcore ultra\b|英特尔|英特爾")),
    "amd": ("AMD", rx(r"\bamd\b|\bryzen\b")),
    "nvidia": ("Nvidia", rx(r"\bnvidia\b|\bjetson\b|英伟达|輝達")),
    "arm": ("Arm", rx(r"\barm holdings\b|\bArm (?:agi|neoverse|cortex|lumex|sues|v\.?s?)\b")),
    "broadcom": ("Broadcom", rx(r"\bbroadcom\b|博通")),
    "nxp": ("NXP", rx(r"\bnxp\b|恩智浦")),
    "ti": ("Texas Instruments", rx(r"\btexas instruments\b|德州仪器|德州儀器")),
    "rockchip": ("Rockchip", rx(r"\brockchip\b|\brk3\d{3}\b|瑞芯微")),
    "renesas": ("Renesas", rx(r"\brenesas\b|瑞萨|瑞薩")),
}
# Google News query for each peer, used only to count headlines for share of voice.
PEER_QUERY = {
    "mediatek": "mediatek OR dimensity", "exynos": "exynos", "apple": '"apple silicon" OR "A20 Pro" OR "macbook M5"',
    "tensor": '"tensor g6" OR "google tensor"', "kirin": "kirin huawei", "unisoc": "unisoc", "xring": "xring xiaomi",
    "intel": '"core ultra" intel', "amd": '"ryzen ai"', "nvidia": "nvidia jetson", "broadcom": "broadcom chip", "arm": '"arm holdings" OR "arm neoverse"',
    "nxp": "nxp semiconductors", "ti": '"texas instruments" processor', "rockchip": "rockchip", "renesas": "renesas",
}
# A percentage or a score needs enough headlines behind it. Same limits: portal/core.js (MIN) and the app (Models.kt).
MIN_SHARE, MIN_MOOD = 50, 10
# Who each brand is compared with. `basis` says which articles are counted (see rollup.py).
PEER_GROUPS = {
    "snapdragon": ["mediatek", "exynos", "apple", "tensor", "kirin", "unisoc", "xring"],
    "qualcomm": ["mediatek", "intel", "amd", "nvidia", "broadcom", "arm"],
    "dragonwing": ["nvidia", "nxp", "ti", "rockchip", "renesas"],
}

SOV_NAMES = {"dragonwing": {"nvidia": "Nvidia Jetson", "ti": "TI Processors"}}
# Counted once a day on Google News; the others overflow its 100-result limit and are counted in the outlets we read directly.
DAILY_KEYS = ["snapdragon", "qualcomm", "dragonwing", "mediatek", "exynos", "apple", "tensor", "kirin", "unisoc", "xring", "nvidia", "nxp", "ti", "rockchip", "renesas"]
RIVAL_SEARCHES = ["intel", "amd", "broadcom", "arm"]

# --- sponsorships, kept out of product sentiment -------------------------------------------------------------------
PARTNERS = {
    "manutd": ("Manchester United", rx(r"manchester united|man(?:chester)?\.? utd|\bmufc\b|曼联")),
    "mercedesf1": ("Mercedes-AMG PETRONAS F1", rx(r"mercedes.{0,20}(?:f1|formula|petronas)|(?:f1|formula (?:1|one)).{0,40}mercedes|\bantonelli\b|\bgeorge russell\b|\btoto wolff\b")),
    "f1academy": ("F1 Academy", rx(r"\bf1 academy\b")),
    "mission44": ("Mission 44 (Lewis Hamilton)", rx(r"\bmission 44\b|lewis hamilton")),
    "esports": ("Snapdragon Pro Series Esports", rx(r"snapdragon (?:pro series|mobile (?:masters|challenge|open))|\besports?\b|\be-sports\b|\bmlbb\b|\besl\b")),
    "nascar": ("NASCAR San Diego And Trackhouse Racing", rx(r"\bnascar\b|trackhouse|project ?91")),
    "golf": ("Bryson DeChambeau And Crushers GC", rx(r"dechambeau|crushers gc")),
    "sdfc": ("San Diego FC", rx(r"san diego fc|right to dream")),
    "stadium": ("Snapdragon Stadium", rx(r"snapdragon stadium|(?:holiday|poinsettia) bowl")),
    "insiders": ("Snapdragon Insiders And Ambassadors", rx(r"snapdragon insiders?|brand ambassador|duta merek|insiders ?elite")),
}
PARTNER_QUERIES = [
    "snapdragon \"manchester united\"", "snapdragon mercedes f1", "\"snapdragon pro series\"", "qualcomm nascar",
    "qualcomm \"san diego fc\"", "snapdragon dechambeau", "snapdragon \"f1 academy\"", "snapdragon \"brand ambassador\"",
    "qualcomm sponsor OR partnership team",
]

# --- noise ---------------------------------------------------------------------------------------------------------
BOTANICAL = rx(r"\bflowers?\b|\bblooms?\b|\bblooming\b|\bgarden(?:ing|er|s)?\b|antirrhinum|\bseeds?\b|\bseedlings?\b|\bbouquets?\b"
               r"|\bpetals?\b|\bflorists?\b|\bbegonias?\b|\bperennials?\b|\bpollinators?\b|\bbunga\b|\btanaman\b|\bbenih\b|\bkebun\b|\bkelopak\b|金鱼草|花园")
TECH = rx(r"\bchip(?:set)?s?\b|\bsoc\b|\bprocessors?\b|\bprosesor\b|\bgen ?\d|\belite\b|\bphones?\b|\bsmartphones?\b|\bponsel\b|\bhp\b|\blaptops?\b"
          r"|\bpcs?\b|\btablets?\b|\bwindows\b|\bandroid\b|\blinux\b|\bbenchmarks?\b|\bgeekbench\b|\bantutu\b|\bai\b|\b5g\b|\b6g\b|\bqualcomm\b|\bgpus?\b"
          r"|\bcpus?\b|\bnpu\b|\bsamsung\b|\bgalaxy\b|\bxiaomi\b|\bredmi\b|\bpoco\b|\boppo\b|\bvivo\b|\biqoo\b|\boneplus\b|\bhonor\b|\bmotorola\b|\blenovo\b"
          r"|\basus\b|\bdell\b|\bacer\b|\bsurface\b|\bwear(?:able)?s?\b|\bsmart ?(?:watch|glasses)\b|\bheadset\b|\bxr\b|\bmodem\b|\bdriver\b|\bemulat\w+\b"
          r"|\bgaming\b|\bgames?\b|\binsiders?\b|\bdeveloper|\bautomotive\b|\bcockpit\b|\bgadget\b|\bsnapdragon (?:x|w|s|xr|ar|\d)|手机|芯片|处理器|笔记本")
# Other things called Snapdragon or Dragonwing: a bookshop, a graphic novel, a theatre group, game items.
OTHER_NAMES = rx(r"snapdragon (?:books?|press|theat(?:re|er)|school|farm|cafe|restaurant|bakery|horse|salon|yoga|quilt)|graphic novel|world of warcraft")
# Pages that are not news: spec tables, tickers, price trackers, teardown catalogues.
NOT_NEWS = rx(r"benchmarks and specs|application processor tsmc|floorplan analysis|\bpmic\b|holding history|statistics [–-] |tokenized|\bto idr\b|derivatives\)"
              r"|harga .{0,40}hari ini|\bprice targe|stock price today|\bprocessor (?:essentials|analysis)|digital floorplan|^mediatek dimensity \d{4}x?$"
              r"|open source firmware|drop in office hours|privacy notice|start workflow|artifact release|redeem codes?|\+ ?FAQ$|\bFAQ$|选购FAQ|討論牆|讨论区|即時報價|股吧|^\$\S+ \(\w+\.US\)")
# A headline that is only a product name is a page of a chip database, such as "Qualcomm Snapdragon 425 SoC". Something about it must be said to be news.
ONLY_A_NAME = rx(r"^(?:(?:qualcomm|mediatek|samsung|apple|arm|hisilicon|nvidia|intel|amd|unisoc|snapdragon|adreno|exynos|dimensity|helio|kirin|mali|geforce|radeon|hexagon"
                 r"|(?:mobile|compute)? ?platform|soc|gpu|cpu|npu|modem|benchmarks?|specs|and|gen|elite|extreme|plus|pro|max|ultra|lite|series|leading|version|[a-z]{0,4}\d[\w.+]*|[a-z])(?:[\s/()-]+|$))+$")
BLOCKED_SOURCES = {  # (Sheet) spun or machine-translated copies and stock-ticker farms seen on 30 Dec 2026
    "kalkine.com", "kalkine.ca", "kalkinemedia.com", "kalkine.com.au", "kalkine.co.uk", "fourweekmba.com", "shattered.io", "vietnam.vn",
    "news.lavx.hu", "lavx.hu", "meteoraweb.com", "tech-insider.org", "ts2.tech", "gate.com", "bitget.com", "techinsights.com",
}
TIER1 = {
    "reuters.com", "bloomberg.com", "ft.com", "wsj.com", "nikkei.com", "asia.nikkei.com", "cnbc.com", "theverge.com", "engadget.com", "arstechnica.com",
    "wired.com", "techcrunch.com", "zdnet.com", "cnet.com", "androidauthority.com", "9to5google.com", "androidcentral.com", "androidpolice.com",
    "tomshardware.com", "anandtech.com", "notebookcheck.net", "gsmarena.com", "pcworld.com", "windowscentral.com", "xda-developers.com", "theregister.com",
    "eetimes.com", "semiengineering.com", "digitimes.com", "trendforce.com", "phoronix.com", "techradar.com", "sammobile.com", "lightreading.com",
    "detik.com", "inet.detik.com", "kompas.com", "tekno.kompas.com", "tempo.co", "cnnindonesia.com", "cnbcindonesia.com", "antaranews.com", "liputan6.com",
    "jagatreview.com", "selular.id", "kumparan.com", "bisnis.com", "kontan.co.id", "katadata.co.id", "tirto.id", "qualcomm.com", "forbes.com", "idc.com",
    "counterpointresearch.com", "therobotreport.com", "electronicdesign.com", "embedded.com", "rcrwireless.com", "datacenterdynamics.com", "ieee.org",
}
TIER2 = {
    "gizmologi.id", "droidlime.com", "gadgetren.com", "carisinyal.com", "pricebook.co.id", "idntimes.com", "suara.com", "sindonews.com", "inews.id",
    "okezone.com", "viva.co.id", "merdeka.com", "jawapos.com", "republika.co.id", "voi.id", "hybrid.co.id", "indotelko.com", "gizmochina.com",
    "androidheadlines.com", "wccftech.com", "phonearena.com", "digitaltrends.com", "tomsguide.com", "pcmag.com", "laptopmag.com", "huaweicentral.com",
    "cnx-software.com", "eenewseurope.com", "linuxgizmos.com", "hackster.io", "iotbusinessnews.com", "iot-now.com", "marketscreener.com", "finance.yahoo.com",
    "seekingalpha.com", "fool.com", "investing.com", "telecomlead.com", "storagereview.com", "hpcwire.com", "vr.org", "roadtovr.com", "uploadvr.com",
    "techmeme.com", "hardwarezone.com.sg", "techinasia.com", "gadgetmatch.com", "yugatech.com", "manilashaker.com", "uzone.id", "yangcanggih.com",
    "technologue.id", "dailysocial.id", "telset.id", "winpoin.com", "overclockingid.com",
    "ithome.com", "mydrivers.com", "ifanr.com", "expreview.com", "technode.com", "pandaily.com", "ifeng.com", "technews.tw", "cool3c.com", "eprice.com.tw",
    "techbang.com", "ctee.com.tw", "cnyes.com", "soyacincau.com", "amanz.my", "lowyat.net", "technave.com", "astroawani.com", "genk.vn", "tinhte.vn", "vnexpress.net",
    "cellphones.com.vn", "thanhnien.vn", "dantri.com.vn", "vietnamplus.vn", "tuoitre.vn", "gadgets360.com", "beebom.com", "smartprix.com", "fonearena.com", "91mobiles.com",
    "indiatimes.com", "thehindu.com", "livemint.com", "business-standard.com", "electronicsforu.com",
}

# --- what a story is about; the first match wins --------------------------------------------------------------------
TOPICS = [
    ("sponsorship", rx(r"sponsor|\bpartner(?:ship)? of\b|jersey|front[- ]of[- ](?:shirt|kit)|livery|esports?|brand ambassador")),
    ("security", rx(r"vulnerab|security flaw|exploit|malware|\bcve-|celah keamanan|kerentanan|漏洞|lỗ hổng")),
    ("legal", rx(r"lawsuit|antitrust|\bsues?\b|\bsued\b|court|patent|licen[sc]|export (?:law|rule|control|risk)|tariff|\bban(?:s|ned)?\b|gugat|pengadilan|paten|lisensi|\bkppu\b|诉讼|訴訟|专利|專利|vụ kiện|khởi kiện|bị kiện|bằng sáng chế")),
    ("finance", rx(r"\bstocks?\b|\bshares?\b|\brevenue\b|earnings|\bnasdaq\b|dividend|analyst|market cap|valuation|\bsaham\b|pendapatan|\blaba\b|\bipo\b|财报|財報|股价|股價|营收|營收|股票|cổ phiếu|doanh thu|lợi nhuận")),
    ("corporate", rx(r"layoffs?|job cuts?|cut jobs|workforce|acqui(?:re|res|red|sition)|merger|appoints?|\bnames\b .{0,40}\b(?:lead|chief|ceo)|\bphk\b|pangkas (?:karyawan|tenaga)|akuisisi|裁员|裁員|收购|收購|sa thải|mua lại")),
    ("price", rx(r"\bprices?\b|pricing|\bcheaper\b|expensive|\bharga\b|\bmurah\b|\bmahal\b|价格|價格|涨价|漲價|降价|降價|跌至|giảm giá|tăng giá|mức giá|giá (?:bán|từ|chỉ|khởi điểm|rẻ)")),
    ("performance", rx(r"benchmark|geekbench|antutu|\bvs\.?\b|faster|performance|battery life|thermal|overheat|review|performa|kencang|\bpanas\b|跑分|性能|效能|实测|實測|hiệu năng|điểm hiệu năng|\bulasan\b")),
    ("launch", rx(r"launch(?:es|ed)?|unveil|announce|debut|introduc|now available|goes on sale|resmi|rilis|meluncur|luncur|hadir|发布|發布|發表|推出|登场|登場|上市|ra mắt|trình làng|\blancar|dilancar|\brasmi\b")),
    ("ai", rx(r"\bai\b|\bllm\b|agentic|人工智能|智能体")),
]
RUMOUR = rx(r"\brumou?rs?\b|\bleak(?:s|ed)?\b|\btipped\b|\breportedly\b|\breport(?:ed)?:|\btipster\b|\bspotted\b|\bcould\b|\bmay\b|\bmight\b|\ballegedly\b|\bexpected to\b|\bexclusive:"
            r"|\bbocor\w*\b|\brumor\b|\bdikabarkan\b|\bkabarnya\b|\bdisebut\b|\bterungkap\b|\bkemungkinan\b|\bdiduga\b|\bmencuat\b|\bmuncul di geekbench\b|爆料|曝光|传闻|傳聞|据传|據傳|或将|或將|疑似|偷跑|流出|外泄|外洩|网传|rò rỉ|lộ (?:ảnh|diện|cấu hình|toàn bộ|thiết kế|thông số)|tin đồn|được cho là|\bdijangka\b|khabar angin|\bdikatakan\b")
CONFIRMED = rx(r"\bofficial(?:ly)?\b|\blaunch(?:es|ed)\b|\bunveil(?:s|ed)\b|\bannounce[sd]\b|\bcompletes?\b|\bresmi\b|\bmeluncur(?:kan)?\b|\bdiluncurkan\b|\bmengumumkan\b|正式|发布|發布|發表|chính thức|ra mắt|\brasmi\b|\bdilancar(?:kan)?\b")

# --- where we look -------------------------------------------------------------------------------------------------
UA = "Mozilla/5.0 (compatible; QSDRadar/1.0; news monitor)"
EDITIONS = {"id": "hl=id&gl=ID&ceid=ID:id", "global": "hl=en-US&gl=US&ceid=US:en"}
# Asia Watch: news from five more markets, shown on its own and never added to the Indonesian or worldwide figures.
# India's English edition returns the same list as the worldwide one, so India is read through its own media only.
ASIA = {"cn": "hl=zh-CN&gl=CN&ceid=CN:zh-Hans", "tw": "hl=zh-TW&gl=TW&ceid=TW:zh-Hant", "my": "hl=ms-MY&gl=MY&ceid=MY:ms", "vn": "hl=vi&gl=VN&ceid=VN:vi"}
MARKETS = {"cn": "China", "tw": "Taiwan And Hong Kong", "my": "Malaysia", "vn": "Vietnam", "in": "India"}
ASIA_SEARCHES = [("cn", "骁龙"), ("cn", "高通"), ("cn", "高通跃龙 OR 高通物联网 OR 高通机器人"), ("tw", "驍龍 OR snapdragon"), ("tw", "高通"), ("tw", "dragonwing OR 高通物聯網 OR 高通機器人"),
                 ("my", "snapdragon"), ("my", "qualcomm"), ("vn", "snapdragon"), ("vn", "qualcomm"), ("vn", "dragonwing")]
MARKET_WORDS = {"indo": "id", "chin": "cn", "taiw": "tw", "hong": "tw", "mala": "my", "viet": "vn", "indi": "in"}  # the Region column in the Sheet, first four letters
LOCAL_HOURS = {"cn": 8, "tw": 8, "my": 8, "vn": 7, "id": 7, "in": 5.5}  # some feeds write local time as if it were UTC
BRAND_QUERY = {"snapdragon": "snapdragon", "qualcomm": "qualcomm", "dragonwing": 'dragonwing OR "qualcomm iot"'}
# Extra searches for the last two days, on top of the daily brand searches. (Sheet: rows with Type "Search")
SEARCHES = [
    ("global", '"snapdragon" leak OR rumor OR geekbench'), ("id", "snapdragon bocoran OR bocor OR geekbench"),
    ("id", "laptop snapdragon"), ("id", "chipset HP snapdragon mediatek"), ("global", '"windows on arm"'),
    ("global", '"snapdragon x" laptop'), ("global", "qualcomm automotive OR robotics"), ("global", '"snapdragon summit" OR "qualcomm" CES'),
    ("global", '"snapdragon 8 elite" OR "snapdragon x2"'), ("global", 'qualcomm (router OR "wi-fi 8" OR industrial OR drone)'),
]
# Direct feeds, each tested from GitHub. trade=True marks business and industry titles that cover Dragonwing's markets. (Sheet: "Sources" tab)
FEEDS = [dict(zip(("name", "url", "region", "trade"), f)) for f in (
    ("detikInet", "https://inet.detik.com/rss", "id", False), ("Jagat Review", "https://www.jagatreview.com/feed/", "id", False),
    ("Selular.ID", "https://selular.id/feed/", "id", False), ("Gizmologi", "https://gizmologi.id/feed/", "id", False),
    ("Droidlime", "https://www.droidlime.com/feed/", "id", False), ("CNN Indonesia Teknologi", "https://www.cnnindonesia.com/teknologi/rss", "id", False),
    ("CNBC Indonesia Tech", "https://www.cnbcindonesia.com/tech/rss", "id", False), ("Sindonews Tekno", "https://tekno.sindonews.com/rss", "id", False),
    ("Antara Tekno", "https://www.antaranews.com/rss/tekno.xml", "id", False), ("iNews Techno", "https://www.inews.id/feed/techno", "id", False),
    ("Liputan6 Tekno", "https://feed.liputan6.com/rss/tekno", "id", False), ("Kumparan", "https://lapi.kumparan.com/v2.0/rss/", "id", False),
    ("Katadata", "https://katadata.co.id/rss", "id", False), ("Tirto", "https://tirto.id/sitemap/r/google-discover", "id", False),
    ("JawaPos Teknologi", "https://www.jawapos.com/rss/teknologi", "id", False), ("BBC News Indonesia", "https://feeds.bbci.co.uk/indonesia/rss.xml", "id", False),
    ("The Conversation Indonesia", "https://theconversation.com/id/articles.atom", "id", False), ("Gadget Jagat Review", "https://gadget.jagatreview.com/feed/", "id", False),
    ("Carisinyal", "https://carisinyal.com/feed/", "id", False), ("Uzone.id", "https://uzone.id/feed/", "id", False), ("Yangcanggih", "https://www.yangcanggih.com/feed/", "id", False),
    ("Technologue.id", "https://technologue.id/feed/", "id", False), ("Hybrid.co.id", "https://hybrid.co.id/feed/", "id", False), ("DailySocial", "https://dailysocial.id/feed", "id", False),
    ("PemmzChannel", "https://pemmzchannel.com/feed/", "id", False), ("OverclockingID", "https://overclockingid.com/feed/", "id", False), ("Telset.id", "https://telset.id/feed/", "id", False),
    ("Gadgetdiva", "https://gadgetdiva.id/feed/", "id", False), ("WinPoin", "https://winpoin.com/feed/", "id", False),
    ("Android Authority", "https://www.androidauthority.com/feed/", "global", False), ("Android Police", "https://www.androidpolice.com/feed/", "global", False),
    ("XDA", "https://www.xda-developers.com/feed/", "global", False), ("9to5Google", "https://9to5google.com/feed/", "global", False),
    ("The Verge", "https://www.theverge.com/rss/index.xml", "global", False), ("TechRadar", "https://www.techradar.com/feeds.xml", "global", False),
    ("Tom's Hardware", "https://www.tomshardware.com/feeds/all", "global", False), ("Engadget", "https://www.engadget.com/rss.xml", "global", False),
    ("Notebookcheck", "https://www.notebookcheck.net/News.152.100.html", "global", False), ("Phoronix", "https://www.phoronix.com/rss.php", "global", False),
    ("GSMArena", "https://www.gsmarena.com/rss-news-reviews.php3", "global", False), ("Wccftech", "https://wccftech.com/feed/", "global", False),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "global", False), ("Techmeme", "https://www.techmeme.com/feed.xml", "global", False),
    ("DIGITIMES Asia", "https://www.digitimes.com/rss/daily.xml", "global", False), ("Gizmochina", "https://www.gizmochina.com/feed/", "global", False),
    ("HardwareZone Singapore", "https://www.hardwarezone.com.sg/feed/", "global", False), ("GadgetMatch", "https://www.gadgetmatch.com/feed/", "global", False),
    ("Tech in Asia", "https://www.techinasia.com/feed", "global", False), ("TechCrunch", "https://techcrunch.com/feed/", "global", False),
    ("Windows Central", "https://www.windowscentral.com/feeds.xml", "global", False), ("Android Central", "https://www.androidcentral.com/feeds.xml", "global", False),
    ("Android Headlines", "https://www.androidheadlines.com/feed", "global", False), ("PhoneArena", "https://www.phonearena.com/feed", "global", False),
    ("The Register", "https://www.theregister.com/headlines.atom", "global", False), ("PCWorld", "https://www.pcworld.com/feed", "global", False),
    ("Digital Trends", "https://www.digitaltrends.com/feed/", "global", False), ("UploadVR", "https://www.uploadvr.com/rss/", "global", False),
    ("Road to VR", "https://www.roadtovr.com/feed/", "global", False), ("YugaTech", "https://www.yugatech.com/feed/", "global", False), ("ManilaShaker", "https://manilashaker.com/feed/", "global", False),
    ("CNX Software", "https://www.cnx-software.com/feed/", "global", True), ("EE News Europe", "https://www.eenewseurope.com/en/feed/", "global", True),
    ("Embedded.com", "https://www.embedded.com/feed/", "global", True), ("The Robot Report", "https://www.therobotreport.com/feed/", "global", True),
    ("EE Times", "https://www.eetimes.com/feed/", "global", True), ("RCR Wireless", "https://rcrwireless.com/feed", "global", True),
    ("Semiconductor Engineering", "https://semiengineering.com/feed/", "global", True), ("Light Reading", "https://www.lightreading.com/rss.xml", "global", True),
    ("IT Home", "https://www.ithome.com/rss/", "cn", False), ("MyDrivers", "https://rss.mydrivers.com/rss.aspx?Tid=1", "cn", False), ("ifanr", "https://www.ifanr.com/feed", "cn", False),
    ("Expreview", "https://www.expreview.com/rss.php", "cn", False), ("TechNode", "https://technode.com/feed/", "cn", False), ("Pandaily", "https://pandaily.com/feed", "cn", False),
    ("TechNews Taiwan", "https://technews.tw/feed/", "tw", False), ("Cool3c", "https://www.cool3c.com/rss", "tw", False), ("ePrice Taiwan", "https://www.eprice.com.tw/news/rss.xml", "tw", False),
    ("T-kebang", "https://feeds.feedburner.com/techbang/daily", "tw", False), ("Kocpc", "https://www.kocpc.com.tw/feed", "tw", False), ("INSIDE Taiwan", "https://www.inside.com.tw/feed/rss", "tw", False),
    ("Agirls", "https://agirls.aotter.net/feed", "tw", False), ("iThome Taiwan", "https://www.ithome.com.tw/rss", "tw", False),
    ("Amanz", "https://amanz.my/feed/", "my", False), ("SoyaCincau", "https://soyacincau.com/feed/", "my", False), ("SoyaCincau BM", "https://bm.soyacincau.com/feed/", "my", False),
    ("Wiser.my", "https://wiser.my/feed/", "my", False), ("TechNave", "https://technave.com/feed/", "my", False), ("TechNave BM", "https://bm.technave.com/feed", "my", False),
    ("Astro AWANI", "https://www.astroawani.com/rss.xml", "my", False), ("Lowyat.NET", "https://www.lowyat.net/feed/", "my", False), ("KLGadgetGuy", "https://klgadgetguy.com/feed", "my", False),
    ("Adam Lobo TV", "https://adamlobo.tv/feed", "my", False), ("Zing Gadget", "https://zinggadget.com/feed/", "my", False), ("Nasi Lemak Tech", "https://nasilemaktech.com/feed/", "my", False),
    ("Fuzz Malaysia", "https://fuzz.my/feed/", "my", False), ("Tekkaus", "https://www.tekkaus.com/feeds/posts/default", "my", False),
    ("GenK", "https://genk.vn/rss/home.rss", "vn", False), ("Tuoi Tre", "https://tuoitre.vn/rss/nhip-song-so.rss", "vn", False), ("Tinh Te", "https://tinhte.vn/rss", "vn", False), ("VnExpress So Hoa", "https://vnexpress.net/rss/so-hoa.rss", "vn", False),
    ("VnExpress International", "https://e.vnexpress.net/rss/tech.rss", "vn", False), ("CellphoneS Sforum", "https://cellphones.com.vn/sforum/feed", "vn", False),
    ("Thanh Nien", "https://thanhnien.vn/rss/cong-nghe.rss", "vn", False), ("Dan Tri", "https://dantri.com.vn/rss/cong-nghe.rss", "vn", False), ("CafeF", "https://cafef.vn/home.rss", "vn", False),
    ("Kenh14 Tek-Life", "https://kenh14.vn/tek-life.rss", "vn", False), ("VietnamPlus", "https://www.vietnamplus.vn/rss/khoahoc-congnghe.rss", "vn", False),
    ("VietTimes", "https://viettimes.vn/rss/home.rss", "vn", False), ("VTC News", "https://vtcnews.vn/rss/khoa-hoc-cong-nghe.rss", "vn", False),
    ("Gadgets 360", "https://feeds.feedburner.com/gadgets360-latest", "in", False), ("Beebom", "https://beebom.com/feed/", "in", False), ("Smartprix Bytes", "https://www.smartprix.com/bytes/feed/", "in", False),
    ("ET Telecom", "https://telecom.economictimes.indiatimes.com/rss/topstories", "in", False), ("FoneArena", "https://www.fonearena.com/blog/feed", "in", False),
    ("MobiGyaan", "https://www.mobigyaan.com/feed", "in", False), ("Cashify News", "https://www.cashify.in/feed/", "in", False), ("My Mobile India", "https://www.mymobileindia.com/feed/", "in", False),
    ("The Hindu Technology", "https://www.thehindu.com/sci-tech/technology/feeder/default.rss", "in", False), ("Mint Technology", "https://www.livemint.com/rss/technology", "in", False),
    ("Business Standard Technology", "https://www.business-standard.com/rss/technology-108.rss", "in", False), ("Electronics For You", "https://www.electronicsforu.com/feed", "in", True),
)] + [{"name": n, "url": u, "region": r, "trade": False, "pr": True} for n, u, r in (  # companies' own newsrooms: device makers, then rivals and suppliers
    ("Samsung Newsroom Indonesia", "https://news.samsung.com/id/category/press-resources/feed", "id"), ("Axioo Newsroom", "https://www.axiooworld.com/rss.xml", "id"),
    ("Samsung Newsroom", "https://news.samsung.com/global/category/press-resources/feed", "global"), ("ASUS Pressroom", "https://press.asus.com/rss.xml", "global"),
    ("Lenovo StoryHub", "https://news.lenovo.com/feed/", "global"), ("Windows Blog", "https://blogs.windows.com/feed/", "global"),
    ("Meta Newsroom", "https://about.fb.com/news/feed/", "global"), ("Sennheiser Newsroom", "https://newsroom.sennheiser.com/feed", "global"),
    ("Arduino Blog", "https://blog.arduino.cc/feed/", "global"), ("Arm Newsroom", "https://newsroom.arm.com/feed", "global"),
    ("MediaTek Newsroom", "https://www.mediatek.com/press-room/rss.xml", "global"), ("Samsung Semiconductor Newsroom", "https://news.samsungsemiconductor.com/global/feed/", "global"),
    ("NVIDIA Newsroom", "https://nvidianews.nvidia.com/releases.xml", "global"), ("AMD Newsroom", "https://ir.amd.com/news-events/press-releases/rss", "global"),
)]
OFFICIAL_CHANNELS = [("Qualcomm", "UCH6eZr6vbZ6Bx53TyuSzxrg", "qualcomm"), ("Snapdragon", "UCZRYEa3YILhcdYd7MHkFGzg", "snapdragon")]
CREATORS = [("GadgetIn", "UC1dI4tO13ApuSX0QeX8pHng", "id"), ("Droidlime", "UCtaSWbg8OHxg6h10axQXV-g", "id"),
            ("Jagat Review", "UCbyVnlQdFIcdViuoPIPK68A", "id"), ("Marques Brownlee", "UCBJycsmduvYEL83R_U4JriQ", "global")]
SITEMAP = "https://www.qualcomm.com/sitemap.xml"
TKDN = "https://tkdn.kemenperin.go.id/sertifikat?q="
TKDN_BRANDS = ["samsung", "xiaomi", "redmi", "poco", "oppo", "vivo", "iqoo", "realme", "honor", "motorola", "nothing", "huawei", "infinix",
               "tecno", "asus", "lenovo", "zebra", "sunmi", "tp-link", "zte"]
ID_HOSTS = {"detik.com", "kompas.com", "tempo.co", "liputan6.com", "cnnindonesia.com", "cnbcindonesia.com", "antaranews.com", "jagatreview.com", "okezone.com",
            "sindonews.com", "suara.com", "kumparan.com", "idntimes.com", "merdeka.com", "jawapos.com", "bisnis.com", "tribunnews.com", "viva.co.id",
            "gadgetren.com", "carisinyal.com", "droidlime.com", "disway.id", "medcom.id", "beritasatu.com", "indotelko.com", "popline.id",
            "yangcanggih.com", "pemmzchannel.com", "overclockingid.com", "winpoin.com"}
# Media whose address doesn't end in their country's letters.
MARKET_HOSTS = {**dict.fromkeys(("ithome.com", "mydrivers.com", "ifanr.com", "expreview.com", "technode.com", "pandaily.com", "ifeng.com", "sohu.com", "163.com", "qq.com", "36kr.com", "huxiu.com",
                                 "eastmoney.com", "csdn.net", "antutu.com", "itheat.com", "zol.com.cn", "pconline.com.cn", "leiphone.com", "c114.com.cn"), "cn"),
                **dict.fromkeys(("techritual.com", "eprice.com.hk", "ezone.hk", "newmobilelife.com", "mobilemagazinehk.com", "qooah.com", "cool3c.com", "techbang.com", "supermoto8.com", "cnyes.com",
                                 "mobile01.com", "aotter.net", "digitimes.com", "nextapple.com", "udn.com", "chinatimes.com", "yam.com", "line.me", "aastocks.com", "now.com"), "tw"),
                **dict.fromkeys(("soyacincau.com", "technave.com", "lowyat.net", "budiey.com", "astroawani.com", "klgadgetguy.com", "zinggadget.com", "nasilemaktech.com", "tekkaus.com", "adamlobo.tv", "pokde.net"), "my"),
                **dict.fromkeys(("vnexpress.net", "thegioididong.com", "congngheviet.com", "minhtuanmobile.com"), "vn"),
                **dict.fromkeys(("gadgets360.com", "beebom.com", "smartprix.com", "indiatimes.com", "fonearena.com", "mobigyaan.com", "91mobiles.com", "gizbot.com", "mymobileindia.com", "thehindu.com",
                                 "livemint.com", "business-standard.com", "electronicsforu.com", "indianexpress.com", "hindustantimes.com", "ndtv.com", "moneycontrol.com", "mysmartprice.com"), "in")}

KEEP_DAYS = 75          # articles older than this leave the store; daily counts stay for 400 days
PLACES = ("id", "global")  # Indonesia, and media in all other countries: never mixed in one summary
SITE_DAYS = 30          # news shown on the site
