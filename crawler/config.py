"""Who we track and how we tell them apart. The Google Sheet can override the lists marked (Sheet)."""
import re

VERSION = "1.0.0"
BRANDS = ("snapdragon", "qualcomm", "dragonwing")
BRAND_NAMES = {"snapdragon": "Snapdragon", "qualcomm": "Qualcomm", "dragonwing": "Dragonwing"}


def rx(p: str) -> re.Pattern:
    return re.compile(p, re.I)


# --- our three brands -------------------------------------------------------------------------------------------
BRAND_RX = {
    "snapdragon": rx(r"\bsnapdragon\b|骁龙|\badreno\b|\boryon\b"),
    # Dragonfly is Qualcomm's data-centre brand. It is a common word, so it only counts next to Qualcomm.
    "qualcomm": rx(r"\bqualcomm\b|高通|\bqcom\b|cristiano amon"),
    "dragonwing": rx(r"\bdragonwing\b|跃龙|\barduino uno q\b"
                     r"|\bqualcomm\b.{0,40}\b(?:iq-?\d{1,4}|qcs\d{4}|qcm\d{4}|qrb\d{4}|qru100|qdu100|rb3 gen 2)\b"),
}
# Qualcomm news about the markets Dragonwing serves, even when the headline doesn't use the name. Shown as "Dragonwing Market".
DRAGONWING_MARKET = rx(r"\bqualcomm\b.*\b(?:iot|industrial|industry 4\.0|robot(?:s|ics)?|humanoid|drones?|tractors?|agricultur\w+|farm(?:ing)?|surveillance|smart (?:city|factory|camera|home|retail)"
                       r"|edge ai|embedded|arduino|routers?|wi-?fi [78]|fixed wireless|fwa|5g ran|private 5g|point of sale|frontline workers?|zebra|logistics|warehouse|retail)\b")
# Old launches that search engines re-date as new.
OLD_NEWS = rx(r"snapdragon (?:8[0-8]\d|7[0-9]{2}|8 gen 1)\b")
# "Qualcomm Snapdragon 8" is Snapdragon news; it is Qualcomm news only when the company itself is the subject.
PRODUCT_PREFIX = rx(r"\bqualcomm(?:['’]s)?\s+(?=snapdragon|dragonwing|adreno|oryon)")

# --- competitors: key -> (name, pattern) --------------------------------------------------------------------------
PEERS = {
    "mediatek": ("MediaTek", rx(r"\bmedia\s?tek\b|\bdimensity\b|\bhelio [gp]\d|联发科|天玑")),
    "exynos": ("Samsung Exynos", rx(r"\bexynos\b|猎户座")),
    "apple": ("Apple Silicon", rx(r"\bapple silicon\b|\ba(?:19|20|21)(?: pro)?\b(?! ?5g)|\bapple m[4-7]\b|\bm[4-7] (?:pro|max|ultra)\b|\bmacbook\b.{0,40}\bm[4-7]\b")),
    "tensor": ("Google Tensor", rx(r"\b(?:google )?tensor g\d\b|\bgoogle tensor\b")),
    "kirin": ("Huawei Kirin", rx(r"\bkirin\b|麒麟")),
    "unisoc": ("Unisoc", rx(r"\bunisoc\b|紫光展锐")),
    "xring": ("Xiaomi XRING", rx(r"\bxring\b|玄戒")),
    "intel": ("Intel", rx(r"\bintel\b|\bcore ultra\b|英特尔")),
    "amd": ("AMD", rx(r"\bamd\b|\bryzen\b")),
    "nvidia": ("Nvidia", rx(r"\bnvidia\b|\bjetson\b|英伟达")),
    "arm": ("Arm", rx(r"\barm holdings\b|\bArm (?:agi|neoverse|cortex|lumex|sues|v\.?s?)\b")),
    "broadcom": ("Broadcom", rx(r"\bbroadcom\b|博通")),
    "nxp": ("NXP", rx(r"\bnxp\b|恩智浦")),
    "ti": ("Texas Instruments", rx(r"\btexas instruments\b|德州仪器")),
    "rockchip": ("Rockchip", rx(r"\brockchip\b|\brk3\d{3}\b|瑞芯微")),
    "renesas": ("Renesas", rx(r"\brenesas\b|瑞萨")),
}
# Google News query for each peer, used only to count headlines for share of voice.
PEER_QUERY = {
    "mediatek": "mediatek OR dimensity", "exynos": "exynos", "apple": '"apple silicon" OR "A20 Pro" OR "macbook M5"',
    "tensor": '"tensor g6" OR "google tensor"', "kirin": "kirin huawei", "unisoc": "unisoc", "xring": "xring xiaomi",
    "intel": '"core ultra" intel', "amd": '"ryzen ai"', "nvidia": "nvidia jetson", "broadcom": "broadcom chip", "arm": '"arm holdings" OR "arm neoverse"',
    "nxp": "nxp semiconductors", "ti": '"texas instruments" processor', "rockchip": "rockchip", "renesas": "renesas",
}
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
              r"|open source firmware|drop in office hours|privacy notice|start workflow|artifact release|redeem codes?")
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
}

# --- what a story is about; the first match wins --------------------------------------------------------------------
TOPICS = [
    ("sponsorship", rx(r"sponsor|\bpartner(?:ship)? of\b|jersey|front[- ]of[- ](?:shirt|kit)|livery|esports?|brand ambassador")),
    ("security", rx(r"vulnerab|security flaw|exploit|malware|\bcve-|celah keamanan|kerentanan|漏洞")),
    ("legal", rx(r"lawsuit|antitrust|\bsues?\b|\bsued\b|court|patent|licen[sc]|export (?:law|rule|control|risk)|tariff|\bban(?:s|ned)?\b|gugat|pengadilan|paten|lisensi|\bkppu\b|诉讼|专利")),
    ("finance", rx(r"\bstocks?\b|\bshares?\b|\brevenue\b|earnings|\bnasdaq\b|dividend|analyst|market cap|valuation|\bsaham\b|pendapatan|\blaba\b|\bipo\b|财报|股价|营收")),
    ("corporate", rx(r"layoffs?|job cuts?|cut jobs|workforce|acqui(?:re|res|red|sition)|merger|appoints?|\bnames\b .{0,40}\b(?:lead|chief|ceo)|\bphk\b|pangkas (?:karyawan|tenaga)|akuisisi|裁员|收购")),
    ("price", rx(r"\bprices?\b|pricing|\bcheaper\b|expensive|\bharga\b|\bmurah\b|\bmahal\b|价格|涨价")),
    ("performance", rx(r"benchmark|geekbench|antutu|\bvs\.?\b|faster|performance|battery life|thermal|overheat|review|performa|kencang|\bpanas\b|跑分|性能")),
    ("launch", rx(r"launch(?:es|ed)?|unveil|announce|debut|introduc|now available|goes on sale|resmi|rilis|meluncur|luncur|hadir|发布|推出")),
    ("ai", rx(r"\bai\b|\bllm\b|agentic|人工智能")),
]
RUMOUR = rx(r"\brumou?rs?\b|\bleak(?:s|ed)?\b|\btipped\b|\breportedly\b|\breport(?:ed)?:|\btipster\b|\bspotted\b|\bcould\b|\bmay\b|\bmight\b|\ballegedly\b|\bexpected to\b|\bexclusive:"
            r"|\bbocor\w*\b|\brumor\b|\bdikabarkan\b|\bkabarnya\b|\bdisebut\b|\bterungkap\b|\bkemungkinan\b|\bdiduga\b|\bmencuat\b|\bmuncul di geekbench\b|爆料|曝光|传闻|或将")
CONFIRMED = rx(r"\bofficial(?:ly)?\b|\blaunch(?:es|ed)\b|\bunveil(?:s|ed)\b|\bannounce[sd]\b|\bcompletes?\b|\bresmi\b|\bmeluncur(?:kan)?\b|\bdiluncurkan\b|\bmengumumkan\b|正式|发布")

# --- where we look -------------------------------------------------------------------------------------------------
UA = "Mozilla/5.0 (compatible; QSDRadar/1.0; news monitor)"
EDITIONS = {"id": "hl=id&gl=ID&ceid=ID:id", "global": "hl=en-US&gl=US&ceid=US:en"}
BRAND_QUERY = {"snapdragon": "snapdragon", "qualcomm": "qualcomm", "dragonwing": 'dragonwing OR "qualcomm iot"'}
# Extra searches for the last two days, on top of the daily brand searches. (Sheet: rows with Type "Search")
SEARCHES = [
    ("global", '"snapdragon" leak OR rumor OR geekbench'), ("id", "snapdragon bocoran OR bocor OR geekbench"),
    ("id", "laptop snapdragon"), ("id", "chipset HP snapdragon mediatek"), ("global", '"windows on arm"'),
    ("global", '"snapdragon x" laptop'), ("global", "qualcomm automotive OR robotics"), ("global", '"snapdragon summit" OR "qualcomm" CES'),
    ("global", '"snapdragon 8 elite" OR "snapdragon x2"'), ("global", 'qualcomm (router OR "wi-fi 8" OR industrial OR drone)'),
]
# Direct feeds. trade=True marks business and industry titles that cover Dragonwing's markets. (Sheet: "Sources" tab)
FEEDS = [dict(zip(("name", "url", "region", "trade"), f)) for f in (
    ("detikInet", "https://inet.detik.com/rss", "id", False), ("Jagat Review", "https://www.jagatreview.com/feed/", "id", False),
    ("Selular.ID", "https://selular.id/feed/", "id", False), ("Gizmologi", "https://gizmologi.id/feed/", "id", False),
    ("Droidlime", "https://www.droidlime.com/feed/", "id", False), ("CNN Indonesia Teknologi", "https://www.cnnindonesia.com/teknologi/rss", "id", False),
    ("CNBC Indonesia Tech", "https://www.cnbcindonesia.com/tech/rss", "id", False), ("Sindonews Tekno", "https://tekno.sindonews.com/rss", "id", False),
    ("Antara Tekno", "https://www.antaranews.com/rss/tekno.xml", "id", False), ("iNews Techno", "https://www.inews.id/feed/techno", "id", False),
    ("Android Authority", "https://www.androidauthority.com/feed/", "global", False), ("Android Police", "https://www.androidpolice.com/feed/", "global", False),
    ("XDA", "https://www.xda-developers.com/feed/", "global", False), ("9to5Google", "https://9to5google.com/feed/", "global", False),
    ("The Verge", "https://www.theverge.com/rss/index.xml", "global", False), ("TechRadar", "https://www.techradar.com/feeds.xml", "global", False),
    ("Tom's Hardware", "https://www.tomshardware.com/feeds/all", "global", False), ("Engadget", "https://www.engadget.com/rss.xml", "global", False),
    ("Notebookcheck", "https://www.notebookcheck.net/News.152.100.html", "global", False), ("Phoronix", "https://www.phoronix.com/rss.php", "global", False),
    ("Qualcomm Investor News", "https://investor.qualcomm.com/rss/news-releases.xml", "global", False),
    ("CNX Software", "https://www.cnx-software.com/feed/", "global", True), ("EE News Europe", "https://www.eenewseurope.com/en/feed/", "global", True),
    ("Embedded.com", "https://www.embedded.com/feed/", "global", True), ("The Robot Report", "https://www.therobotreport.com/feed/", "global", True),
    ("EE Times", "https://www.eetimes.com/feed/", "global", True), ("RCR Wireless", "https://rcrwireless.com/feed", "global", True),
    ("Semiconductor Engineering", "https://semiengineering.com/feed/", "global", True),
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
            "gadgetren.com", "carisinyal.com", "droidlime.com", "disway.id", "medcom.id", "beritasatu.com", "indotelko.com", "popline.id"}

KEEP_DAYS = 75          # articles older than this leave the store; daily counts stay for 400 days
SITE_DAYS = 30          # news shown on the site
