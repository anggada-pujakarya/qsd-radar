"""Fixed texts in English, Indonesian and Simplified Chinese, used whenever AI is off or its answer fails a check."""
LANGS = ("en", "id", "zh")

TONE = {"up": ("lean positive", "cenderung positif", "偏正面"), "down": ("lean negative", "cenderung negatif", "偏负面"), "flat": ("are balanced", "berimbang", "基本持平")}

# The two places are always told apart: media in Indonesia, and Global, which means media in every other country.
PLACE = {"id": ("Indonesia", "Indonesia", "印尼"), "global": ("Global", "Global", "全球")}
IN = {"id": ("in Indonesia", "di Indonesia", "在印尼"), "global": ("in global media", "di media global", "在全球媒体")}
MENTIONS = ("{name} drew {n} news mentions {place} in the past 7 days{chg}.", "{name} mendapat {n} penyebutan berita {place} dalam 7 hari terakhir{chg}.", "过去 7 天，{name} {place}获得 {n} 次新闻提及{chg}。")
CHANGE = (", {p}% {dir} than the week before", ", {p}% {dir} dibanding pekan sebelumnya", "，较前一周{dir} {p}%")
MORE = ("more", "lebih banyak", "增加")
LESS = ("fewer", "lebih sedikit", "减少")
SENTIMENT = ("Headlines {tone}: {pos} good, {neg} bad and {neu} neutral.", "Judul berita {tone}: {pos} positif, {neg} negatif, dan {neu} netral.", "新闻标题{tone}：正面 {pos} 条，负面 {neg} 条，中性 {neu} 条。")
SHARE = ("Estimated share of voice {place} is {v}% against {n} rivals.", "Perkiraan share of voice {place} {v}% dibanding {n} pesaing.", "与 {n} 个竞品相比，{place}的估算声量份额为 {v}%。")
RUMOURS = ("{n} rumor stories are circulating; treat them as unconfirmed.", "Ada {n} berita rumor yang beredar; anggap belum terkonfirmasi.", "目前有 {n} 条传闻流传，请视为未经证实。")
QUIET = ("A quiet week for {name} {place}: very few headlines were found.", "Pekan yang sepi untuk {name} {place}: hanya sedikit berita yang ditemukan.", "{name} 本周{place}较为平静，仅发现少量新闻。")
QUIET_HEAD = {"id": ("A Quiet Week For {name} In Indonesia", "Pekan Yang Sepi Untuk {name} Di Indonesia", "{name} 本周在印尼较为平静"),
              "global": ("A Quiet Week For {name} In Global Media", "Pekan Yang Sepi Untuk {name} Di Media Global", "{name} 本周在全球媒体较为平静")}
NO_DATA = ("Not enough data has been collected yet.", "Data yang terkumpul belum cukup.", "目前收集的数据还不够。")

# Why a story matters, by topic and direction. Shown as "Auto Note" when AI is off.
WHY = {
    ("security", -1): ("Security stories travel fast. Check whether a fix is out and prepare a short answer for partners.", "Berita keamanan cepat menyebar. Cek apakah perbaikannya sudah ada dan siapkan jawaban singkat untuk mitra.", "安全类新闻传播很快。请确认修复是否已发布，并为合作伙伴准备简短说明。"),
    ("legal", -1): ("Legal or trade limits can change supply, licensing income or where products are sold.", "Persoalan hukum atau perdagangan bisa mengubah pasokan, pendapatan lisensi, atau wilayah penjualan.", "法律或贸易限制可能影响供应、授权收入或销售地区。"),
    ("legal", 1): ("A legal win protects licensing income, a steady source of profit for Qualcomm.", "Kemenangan hukum melindungi pendapatan lisensi, sumber laba yang stabil bagi Qualcomm.", "法律胜诉有助于保护授权收入，这是高通稳定的利润来源。"),
    ("corporate", -1): ("Cuts shape how partners and talent see the company. Expect questions about priorities.", "Pengurangan karyawan memengaruhi pandangan mitra dan talenta. Siap-siap ditanya soal prioritas perusahaan.", "裁员会影响合作伙伴和人才对公司的看法，请准备回答有关业务重点的问题。"),
    ("corporate", 1): ("A deal or appointment shows where the company is investing next.", "Akuisisi atau penunjukan pejabat menunjukkan arah investasi perusahaan berikutnya.", "收购或任命显示公司下一步的投资方向。"),
    ("finance", -1): ("Weak market news sets the tone for business media and partner talks.", "Berita pasar yang lemah memengaruhi nada media bisnis dan pembicaraan dengan mitra.", "疲弱的市场消息会影响财经媒体和合作洽谈的基调。"),
    ("finance", 1): ("Good market news supports partner confidence and business coverage.", "Berita pasar yang baik mendukung kepercayaan mitra dan liputan bisnis.", "积极的市场消息有助于增强合作伙伴信心和财经报道。"),
    ("price", -1): ("Higher prices are a sore point for Indonesian buyers and can push brands to rival chips.", "Harga yang naik sensitif bagi pembeli Indonesia dan bisa mendorong merek beralih ke chip pesaing.", "涨价对印尼消费者较敏感，也可能促使品牌转向竞品芯片。"),
    ("performance", -1): ("Heat, speed and battery complaints spread quickly among gamers and reviewers.", "Keluhan panas, kecepatan, dan baterai cepat menyebar di kalangan gamer dan pengulas.", "关于发热、速度和续航的抱怨在玩家和评测者中传播很快。"),
    ("performance", 1): ("Independent proof of performance is strong material for retail and partner talks.", "Bukti performa dari pihak independen adalah bahan kuat untuk toko dan mitra.", "独立的性能证明是零售和合作沟通的有力素材。"),
    ("launch", 1): ("A new device means fresh reviews and shop displays to support.", "Perangkat baru berarti ada ulasan dan materi toko baru yang bisa didukung.", "新设备意味着新的评测和门店展示机会。"),
    ("launch", 0): ("A new device adds to the range on sale and starts a new round of reviews.", "Perangkat baru menambah pilihan di pasar dan memulai gelombang ulasan baru.", "新设备丰富了在售产品，并将带来新一轮评测。"),
    ("ai", 1): ("AI on the device is the main message of this product generation.", "AI di dalam perangkat adalah pesan utama generasi produk ini.", "端侧 AI 是这一代产品的核心信息。"),
    ("any", -1): ("Negative story. Watch whether larger media pick it up in the next two days.", "Berita negatif. Pantau apakah media besar ikut mengangkatnya dalam dua hari ke depan.", "负面新闻。请关注未来两天是否被大型媒体跟进。"),
    ("any", 1): ("Positive story that can be shared with partners.", "Berita positif yang bisa dibagikan ke mitra.", "正面新闻，可与合作伙伴分享。"),
    ("any", 0): ("Worth following: it shapes what buyers and partners read this week.", "Layak dipantau: ini yang dibaca pembeli dan mitra pekan ini.", "值得关注：这是消费者和合作伙伴本周会看到的内容。"),
}

ALERT = {
    "spike": ("{name}: Negative Headlines Are Rising ({n} In 24 Hours)", "{name}: Berita Negatif Meningkat ({n} Dalam 24 Jam)", "{name}：负面新闻增加（24 小时内 {n} 条）"),
    "volume": ("{name}: Unusually High Coverage ({n} Mentions, {x}x The Usual)", "{name}: Liputan Jauh Di Atas Biasa ({n} Penyebutan, {x}x Lipat)", "{name}：报道量异常高（{n} 次提及，为平时的 {x} 倍）"),
    "risk": ("{name}: Risk Story To Watch", "{name}: Berita Berisiko Yang Perlu Dipantau", "{name}：需关注的风险新闻"),
    "rival": ("{name}: A Rival Is Ahead In This Story", "{name}: Pesaing Unggul Di Berita Ini", "{name}：该新闻中竞品占优"),
    "tkdn": ("{n} New Device Registrations In Indonesia", "{n} Pendaftaran Perangkat Baru Di Indonesia", "印尼新增 {n} 款设备认证"),
    "official": ("{name}: New Official Announcement", "{name}: Pengumuman Resmi Baru", "{name}：新的官方公告"),
}


def tri(t: tuple, **kw) -> dict:
    return {lang: (s.format(**kw) if kw else s) for lang, s in zip(LANGS, t)}
