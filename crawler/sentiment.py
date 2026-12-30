"""Sentiment from the brand's point of view, by rules anyone can read: English and Indonesian, and the basics in Chinese, Vietnamese and Malay.

"MediaTek beats Snapdragon" is good for MediaTek and bad for Snapdragon, which is where ordinary sentiment models fail.
When a Gemini key is set, gemini.py re-reads the headlines and its answer replaces the rule. An admin's correction wins over both.
"""
import re

from . import config as C


def _rx(p):
    return re.compile(p, re.I)


# "A <beats> B": good for whoever is named before it, bad for whoever is named after it.
BEATS = _rx(r"\b(beat(?:s|en|ing)?|outperform(?:s|ed)?|outpace[sd]?|crush(?:es|ed)?|tops|surpass(?:es|ed)?|overtakes?|overtook|dethrones?|edges? out|trounces?|"
            r"(?:faster|better|stronger|cooler|quicker|more efficient) than|ahead of|leads? over|"
            r"(?:meng)?alahkan|kalahkan|(?:meng)?ungguli|(?:me(?:ny)?)?salip|menyalip|melampaui|libas|(?:me)?lewati|lebih (?:kencang|unggul|hemat|baik|cepat|efisien|bagus) (?:dari|dibanding)\w*)\b|超越|击败|擊敗|领先|領先|反超|完胜|完勝|vượt mặt|vượt qua|đánh bại|mengatasi")
TRAILS = _rx(r"\b(loses? (?:out )?to|lost to|trails?|lags?(?: behind)?|falls? behind|(?:slower|worse|weaker|hotter) than|"
             r"kalah(?: \w+)? (?:dari|dibanding)\w*|tertinggal (?:dari|jauh)|di bawah)\b|落后|落後|不如|不敌|不敵|输给|輸給|thua kém|thua xa|kém hơn")
SWAP = _rx(r"\b(?:drops?|ditch(?:es)?|dumps?|replaces?|swaps?|abandons?|leaves?|tinggalkan|gantikan|ganti|buang)\b(?P<a>.{2,60}?)\b(?:for|with|to|in favou?r of|demi|dengan|ke)\b(?P<b>.{2,60})")
PICKS = _rx(r"\b(?:picks?|selects?|chooses?|taps|bets on|sticks? with|switch(?:es)? to|adopts?|pilih|gandeng|andalkan)\b")

PLUS = [(_rx(p), w) for p, w in (
    (r"\bwins?\b|\bwon\b|\baward(?:s|-winning)?\b|\bvictory\b|\bmenang\b|\bpenghargaan\b|\bjuara\b", 2),
    (r"\brecord(?:-breaking)?\b(?! low)|\brekor\b|\bsurg(?:es?|ed|ing)\b|\bsoars?\b|\bsoared\b|\bjump(?:s|ed)\b|\bmelonjak\b|\bmelesat\b|\bmeroket\b", 2),
    (r"\bbeats? (?:estimates|expectations|forecasts?)\b|\braises? (?:guidance|forecast|outlook)\b|\bupgrade[sd]? (?:to|by)\b|\bundervalued\b|\bbullish\b", 2),
    (r"\bgrowth\b|\bgrows?\b|\bgrew\b|\brises?\b|\brose\b|\bgains?\b|\bclimbs?\b|\btumbuh\b|\bpertumbuhan\b|\bmeningkat\b|\bnaik daun\b", 1),
    (r"\bimpress(?:es|ive)?\b|\bexcellent\b|\bstunning\b|\bpowerful\b|\bpower meets\b|\bbrilliant\b|\bgame[- ]chang\w+|\bbest[- ]in[- ]class\b|\bworld['’]?s (?:first|fastest)\b|\blove\b|\bfavou?rite\b", 1),
    (r"\bdoubl(?:es?|ed)\b|\btripl(?:es?|ed)\b|\bruns? (?:smoothly|natively|flawlessly)\b|\brunning smoothly\b|\blancar\b|\bastounding\b", 1),
    (r"\bup \d[\d.,]*\s?%|\bnaik \d[\d.,]*\s?(?:%|persen)|\bprice appreciation\b|\b(?:screaming|strong) buy\b|\bbuy rating\b|\boutperform rating\b|\braises? .{0,20}(?:target|dividend)\b|\brall(?:y|ies|ied)\b(?=.{0,25}(?:on|after|as))", 2),
    (r"\b(?:to|will) (?:co-?)?develop\b|\bpartners? to\b|\bjoin(?:s)? forces\b|\bbrings? .{2,40} to\b|\bpowers?\b(?= .{3,})|\bselected by\b|\bapproves?\b|\bi['’]?d pick\b|\bwhy i (?:chose|switched)\b|\bchang(?:es|ing) what\b", 1),
    (r"\bfaster\b|\bboosts?\b|\bimproves?\b|\bimproved\b|\bimprovement\b|\bbetter\b|\befficien(?:t|cy)\b|\bease[sd]?\b|\blonger battery\b|\btwo-day battery\b|\bplenty of\b", 1),
    (r"\b(?:irit|berkelas|gahar|ngebut|canggih|andal|tangguh|hemat|unggul|jagoan|favorit|memukau|monster|terkencang|terdepan)\b", 1),
    (r"\b(?:lebih )?kencang\b|\bperforma (?:naik|meningkat|stabil|tinggi)\b|\bmakin (?:kencang|cepat|canggih|gahar)\b|\bterbukti\b|\bdukung\b", 1),
    (r"\bselects?\b|\bpicks\b|\bwins? deal\b|\bstrategic (?:agreement|partnership|collaboration)\b|\bcompletes?\b.{0,30}\bacqui\w+|\bacqui(?:res|sition of)\b|\bteams? up\b|\bpartners? with\b|\bgandeng\b|\bkolaborasi\b", 1),
    (r"创新高|創新高|新纪录|新紀錄|大涨|大漲|暴涨|飙升|飆升|拿下|获奖|獲獎|kỷ lục|tăng vọt|tăng mạnh|bứt phá|melonjak naik", 2),
    (r"增长|增長|提升|强劲|強勁|首发|首發|携手|攜手|联手|聯手|商机|商機|看好|旗舰级|满血|領跑|领跑|流畅|省电|tăng trưởng|mạnh mẽ|ấn tượng|vượt trội|hợp tác|mượt|tiết kiệm pin|đột phá|\b(?:berkuasa|kerjasama|pantas|menakjubkan)\b", 1),
    (r"\bcertified\b|\bsupport(?:s)? (?:to|for)\b|\bexpands?\b|\bmilestone\b|\bgood news\b|\bkabar baik\b|\bon track\b|\bflagship features\b", 1),
)]
MINUS = [(_rx(p), w) for p, w in (
    (r"\blay ?offs?\b|\bjob (?:cuts?|losses)\b|\bcuts? jobs\b|\bcutting jobs\b|\bjob losses\b|\bslash(?:es|ing)? .{0,20}jobs\b|\bcut(?:s|ting)? .{0,20}(?:staff|workforce|employees)\b|\bphk\b|\b(?:mem)?pangkas (?:karyawan|tenaga|pegawai|proyeksi)\b|裁员", 3),
    (r"\bvulnerab\w+|\bflaws?\b|\bexploit(?:s|ed)?\b|\bhack(?:s|ed|ers)?\b|\bmalware\b|\bcelah\b|\bkerentanan\b|\bretas\b|漏洞|lỗ hổng|sa thải", 3),
    (r"\bslump\w*|\bplung(?:es?|ed)\b|\bcrash(?:es|ed)?\b|\btumbl(?:es?|ed)\b|\banjlok\b|\bambruk\b|\bambles\b|\bmerosot\b|\bterjun\b|\blesu\b|\blesunya\b|\bdown \d|\bslid(?:es?|ing)? (?:over |more than )?(?:\d|as|after|on|\w+ as)|\bshares? slide\b|\bstock slides\b|\bcollaps\w+|\bsell rating\b|\btumbang\b|暴跌|大跌|重挫|下跌|砍单|砍單|lao dốc|giảm mạnh|sụt giảm|\bjatuh\b", 2),
    (r"\bdips?\b|\bfalls?\b|\bfell\b|\bdrops? (?:\d|in|after)|\blarger drop\b|\b\d+% drop\b|\bslips?\b|\bdeclin(?:es?|ed|ing)\b|\bweak(?:er|ness|ens)?\b|\bpressures?\b|\bturun\b|\bmelemah\w*\b|\blemah(?:nya)?\b|\btertekan\b|\btekanan\b", 1),
    (r"\bbad news\b|\bkabar buruk\b|\bdisappoint\w+|\bmengecewakan\b|\bworse\b|\bworst\b|\bpoor\b|\bburuk\b|\bjelek\b|\bunderwhelm\w+|\bgoing wrong\b|\bgo(?:es)? wrong\b", 2),
    (r"\boverheat\w*|\bthrottl\w+|\bcepat panas\b|\bpanas (?:saat|berlebih)|\bkepanasan\b|\bboros\b|\bbugs?\b|\bissues?\b|\bproblems?\b|\bkeluh\w*|\bdikeluhkan\b|\bmasalah\b|\bstruggl\w+|\bgagal\b|\bfails?\b|\bfailed\b", 2),
    (r"\blawsuits?\b|\bsue[sd]?\b|\bfin(?:e|ed)\b(?! ?wine)|\bloses?\b|\bantitrust\b|\bprobe\b|\binvestigat\w+|\bban(?:s|ned)?\b|\bdigugat\b|\bgugat(?:an)?\b|\bdenda\b|\bexport (?:law|risk|curbs?|ban)\b", 2),
    (r"\bdelay(?:s|ed)?\b|\bpostpon\w+|\bcancel\w*|\bditunda\b|\bbatal\b|\bmolor\b|\bshortage\b|\bsupply (?:limits?|constraints?|crunch|tightens?)\b|\bconstrain\w+|\bstalls?\b|\bstalled\b|\bmay not launch\b|\bbelow target\b|\bholds? back\b", 2),
    (r"\bprice (?:hikes?|increases?|rise)\b|\bmore expensive\b|\bpricey\b|\bcosts? (?:\w+ )?more\b|\bprices? (?:climbs?|soar|jump|surge)\w*\b|\bpricier\b|\bharga (?:\w+ ){0,4}(?:naik|mahal|melonjak)\b|\bmakin mahal\b|\bdorong harga\b|\bmahal\b|涨价|漲價|đắt đỏ", 2),
    (r"\bditch\w*\b|\bhurts?\b|\brisk(?:s|ier)?\b|\bovershadow\w*|\bconcerns?\b|\bworr(?:y|ies)\b|\bwarn(?:s|ing)?\b|\bthreat\w*|\bancam\w*|\bnot safer\b|\bcritici[sz]\w+|\bbearish\b|\bdowngrade\w*", 1),
    (r"下滑|疲软|疲軟|缩水|縮水|承压|承壓|难扛|难产|翻车|翻車|发热|發熱|过热|過熱|降频|耗电|诉讼|訴訟|起诉|起訴|罚款|罰款|反垄断|反壟斷|裁員|双重打击|quá nhiệt|nóng máy|bị kiện|yếu kém|không vui|\b(?:kelemahan|masalah panas)\b", 2),
    (r"原地踏步|挤牙膏|擠牙膏|延期|推迟|推遲|放弃|放棄|弃用|棄用|风险|風險|chậm trễ|trì hoãn|thất vọng|lo ngại", 1),
    (r"\blooks a lot like\b|\bwithout chang\w+|\bmasih sama\b|\bmirip generasi sebelumnya\b|\bbenarkah\b|\btertinggal\b|\bkalah\b|\bsame old\b|\bstrip out\b", 1),
)]


PRICE_UP = _rx(r"\b(?:prices?|harga|costs?|biaya)\b(?: \w+){0,3} (?:climbs?|rises?|rose|jump(?:s|ed)|surg\w+|soar\w*|gains?|naik|melonjak|meroket|meningkat)\b"
               r"|world['’]?s first (?:phone|smartphone)\b.{0,20}\bwith\b")


def _spots(text: str, brand: str) -> tuple[list[int], list[int]]:
    """Where the brand is named, and where any rival is named."""
    ours = C.BRANDS if brand in C.BRANDS else (brand,)
    mine = [m.start() for b in ours for m in (C.BRAND_RX[b] if b in C.BRANDS else C.PEERS[b][1]).finditer(text)]
    rivals = [m.start() for k, (_, p) in C.PEERS.items() if k != brand for m in p.finditer(text)]
    if brand not in C.BRANDS:
        rivals += [m.start() for b in C.BRANDS for m in C.BRAND_RX[b].finditer(text)]
    return mine, rivals


def _versus(text: str, brand: str) -> int:
    mine, rivals = _spots(text, brand)
    if not mine or not rivals:
        return 0
    s = SWAP.search(text)
    if s:
        def inside(xs, g):
            return any(s.start(g) <= x < s.end(g) for x in xs)
        if inside(mine, "a") and inside(rivals, "b"):
            return -1
        if inside(rivals, "a") and inside(mine, "b"):
            return 1
    for pattern, sign in ((BEATS, 1), (TRAILS, -1)):
        m = pattern.search(text)
        if m:
            if min(mine) < m.start() and any(r > m.start() for r in rivals):
                return sign
            if any(x > m.start() for x in mine) and min(rivals) < m.start():
                return -sign
    return 0


def score(title: str, brand: str) -> int:
    """+1 good, 0 neutral, -1 bad for this brand."""
    text = title.replace("’", "'")
    v = _versus(text, brand)
    if v:
        return v
    mine, rivals = _spots(text, brand)
    if rivals and mine and re.search(r"\bvs\.?\b|\bversus\b|\bmana (?:yang|chipset)\b|\bsiapa\b", text, re.I):
        return 0
    good = sum(w for p, w in PLUS if p.search(PRICE_UP.sub(" ", text)))
    bad = sum(w for p, w in MINUS if p.search(text))
    if re.search(r"\?$", text.strip()) and good and not bad:
        good -= 1  # a question is a tease, not praise
    total = good - bad
    return 1 if total > 0 else -1 if total < 0 else 0
