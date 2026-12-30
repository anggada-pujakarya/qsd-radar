"""Decides what a headline is about: which brand, which sponsor, news or noise, confirmed or rumour."""
import hashlib
import re
import unicodedata

from . import config as C


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = unicodedata.normalize("NFKC", s).replace("&amp;", "&").replace("&nbsp;", " ").replace("&#8217;", "’")
    return re.sub(r"\s+", " ", s).strip()


def root_domain(host: str) -> str:
    host = (host or "").lower().split(":")[0].removeprefix("www.").removeprefix("m.").removeprefix("amp.")
    parts = host.split(".")
    if len(parts) > 2 and parts[-2] in {"co", "com", "or", "go", "ac", "web", "net", "my", "disway"}:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) > 1 else host


def market_of(host: str) -> str:
    """The Asia Watch market a site belongs to: 'cn', 'tw' (with Hong Kong), 'my', 'vn' or 'in'. Empty for everyone else."""
    d = root_domain(host)
    end = {"hk": "tw"}.get(d.rsplit(".", 1)[-1], d.rsplit(".", 1)[-1])
    return C.MARKET_HOSTS.get(d) or (end if end in C.MARKETS else "")


def tier(host: str) -> int:
    d, h = root_domain(host), (host or "").removeprefix("www.")
    return 1 if d in C.TIER1 or h in C.TIER1 else 2 if d in C.TIER2 or h in C.TIER2 else 3


def article_id(title: str, domain: str) -> str:
    return hashlib.sha1(f"{fold(title)}|{root_domain(domain)}".encode()).hexdigest()[:14]


def fold(s: str) -> str:
    return re.sub(r"[^\w]+", " ", clean(s).lower()).strip()


STOP = set("the a an of to for in on with and or is are its it at as by from new be will yang dan di dengan untuk dari ini itu pada ke akan bakal jadi".split())


CHINESE = re.compile(r"[\u4e00-\u9fff]")
VIETNAMESE = re.compile(r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


def tokens(title: str) -> set[str]:
    if not CHINESE.search(title):
        return {w for w in fold(title).split() if w not in STOP and len(w) > 1}
    # Chinese has no spaces: compare every pair of characters, plus the model names between them.
    return {w for w in re.findall(r"[a-z0-9]+", fold(title)) if len(w) > 1 or w.isdigit()} | set(re.findall(r"(?=([\u4e00-\u9fff]{2}))", title))


# Words nearly every chip headline has; sharing them doesn't make two headlines the same story.
COMMON = set("""snapdragon qualcomm mediatek dimensity exynos elite extreme gen chip chips chipset chipsets soc processor prosesor cpu gpu ai 5g pro plus max ultra series
 hp smartphone smartphones phone phones laptop laptops ponsel android launch launches launched launching debut debuts unveils unveiled announced announces resmi rilis
 meluncur diluncurkan hadir segera bakal bawa pakai usung dibekali harga spesifikasi price specs specifications features battery baterai mah kamera camera cameras layar
 display global indonesia india china new terbaru stock qcom nasdaq shares inc more just here why how what says said could may report leak leaks leaked bocor bocoran
 juta jutaan mulai ram gb with latest first best worth performance performa
 骁龙 驍龍 高通 手机 手機 芯片 晶片 处理 處理 理器 发布 發布 發表 曝光 搭载 搭載 性能 价格 價格 mắt với màn hình điện thoại máy giá của cho và rasmi dilancarkan telefon cip skrin""".split())


def similar(a: set[str], b: set[str]) -> float:
    """0 to 1: how much two headlines share beyond the usual words. Model numbers count, so 'Xiaomi 18' and 'Xiaomi 17' stay apart."""
    a, b = a - COMMON, b - COMMON
    both, least = a & b, min(len(a), len(b))
    if least < 2:
        return float(a == b and bool(a))
    return len(both) / least if len(both) >= (2 if least < 4 else 3) else 0.0


def noise(title: str, text: str, domain: str, blocked: set[str] = frozenset()) -> str:
    """Why this item is not news about our brands ('' when it is fine)."""
    whole = f"{title} {text}"
    d = root_domain(domain)
    if d in C.BLOCKED_SOURCES or d in blocked or (domain or "").removeprefix("www.") in blocked:
        return "blocked source"
    if C.NOT_NEWS.search(title) or C.ONLY_A_NAME.search(title.strip()):
        return "not news"
    if tier(domain) == 3 and C.OLD_NEWS.search(title) and re.search(r"launch|unveil|announc|debut|first|to be|soon|meluncur|rilis", title, re.I):
        return "old story"
    named = C.BRAND_RX["snapdragon"].search(whole) or C.BRAND_RX["dragonwing"].search(whole)
    if named and not re.search(r"\bqualcomm\b|高通|骁龙|驍龍", whole, re.I):  # the Chinese name is never the flower
        if C.OTHER_NAMES.search(whole):
            return "another Snapdragon"
        partner = any(p.search(whole) for _, p in C.PARTNERS.values())
        if C.BOTANICAL.search(whole) and not re.search(r"\bgen ?\d|\bchip|\bsoc\b|prosesor|processor|\belite\b", whole, re.I):
            return "flower"
        if not C.TECH.search(whole) and not partner and tier(domain) == 3:
            return "no tech context"
    return ""


def brands_in(title: str, text: str = "") -> list[str]:
    """Our brands named in the headline, or in the summary when the headline names none."""
    def find(s: str) -> list[str]:
        company = C.PRODUCT_PREFIX.sub("", s)
        hit = [b for b in C.BRANDS if C.BRAND_RX[b].search(company if b == "qualcomm" else s)]
        return hit + ["dragonwing"] if "dragonwing" not in hit and "snapdragon" not in hit and C.DRAGONWING_MARKET.search(s) else hit
    return find(title) or find(text)


def peers_in(title: str, text: str = "") -> list[str]:
    hit = [k for k, (_, p) in C.PEERS.items() if p.search(title)]
    return hit or [k for k, (_, p) in C.PEERS.items() if text and p.search(text)]


def partners_in(title: str, text: str = "") -> list[str]:
    whole = f"{title} {text}"
    if not re.search(r"snapdragon|qualcomm|高通|骁龙", whole, re.I):
        return []
    return [k for k, (_, p) in C.PARTNERS.items() if p.search(whole)]


LISTICLE = re.compile(r"^\W*\d+ (?:hp|rekomendasi|laptop|pilihan|varian|tablet|best|top|smartphones?|phones?|laptops?)\b|\brekomendasi\b|\bdaftar\b|\btermurah\b|\bterbaik\b|\bmurah\b"
                      r"|\bsetara dengan\b|\bbest (?:\w+ ){0,3}(?:phones?|laptops?|tablets?|deals?)\b|\bbuying guide\b|\bcoupon|\bdiscount|\bdeals?\b|\bdiskon\b|\bpromo\b", re.I)


def topic(title: str, text: str = "") -> str:
    for s in (title, text):
        for name, p in C.TOPICS:
            if s and p.search(s):
                return name
    return "general"


def status(title: str, official: bool = False) -> str:
    if official:
        return "official"
    if C.RUMOUR.search(title):
        return "rumour"
    return "confirmed" if C.CONFIRMED.search(title) else "reported"


INDONESIAN = re.compile(r"\b(yang|dan|dengan|untuk|dari|di|ini|akan|bakal|harga|hp|resmi|pakai|jadi|bisa|lebih|pada|mulai|cocok|ponsel|segera|juga|serta|usung|"
                        r"bocor\w*|dikabarkan|dipastikan|dirilis|rilis|terungkap|mencuat|kena|anjlok|naik|turun|masih|sama|tanpa|punya|jelang|siap|ungkap\w*|perbedaan|pilihan|murah|jajaran|diluncurkan|meluncur|dibekali|tablet|gaming|tipis|spesifikasi|rekomendasi|terbaik|terbaru|hadir|luncurkan|baterai|layar|kamera|apa|juta\w*|laptop|"
                        r"siapkan|hadirkan|mirip|generasi|sebelumnya|pendahulu\w*|diperkirakan|bawa|pangkas|memori|layak|disorot|berbekal|tampil|lewati|benarkah|apakah|seberapa|masalah|teratasi|tambah|genggam|dibalut|kencang|bertenaga|andalkan|berikut|daftar|cara|kini|usai|gandeng|kuasai|kalahkan)\b", re.I)


def is_indonesian(title: str, region: str = "") -> bool:
    """One Indonesian word is enough in the Indonesian edition, two elsewhere."""
    return len(INDONESIAN.findall(title)) >= (1 if region == "id" else 2) or bool(re.search(r"\bRp ?\d", title))
