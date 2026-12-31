"""What a life told in Chinese texts needs: the old calendar, words found whatever way their characters are written, and places by their old names.
Dates in a draft may be written by the Chinese calendar with a c before them:  c200-10  the tenth month of the year that began early in AD 200;  c200-10-4  its fourth day;  c200-10-甲子  the day jiazi of it;
c200-3L  the leap month after the third;  c200-s2  the summer;  cb207-10  the tenth month of the year that began early in 207 BC (whatever name the people of the time gave the year). Two of them can be joined by ..
Months are worked out from the moon and the sun (lua.py), so a month alone can be a day off, and before 104 BC a month off in a leap year; a day named by its two signs is sure, for the round of sixty was never broken.
Tests: tests/test_china_gente.py"""
from array import array
import functools, math, os, re, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lua, tempo
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STEMS, BRANCHES = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
OLD, NEW = tempo.Tempo(), tempo.Tempo(gregorian=True)
off = []          # what was asked for and does not fit its month


def sign(jd): i = (jd - 11) % 60; return STEMS[i % 10] + BRANCHES[i % 12]


def month(y, m, leap=False):
    """First and last day of a month."""
    a = lua.first(y, m, leap); k = round((a + 15 - 2451550.1) / 29.530588861)
    return a, min(lua.new_moon(i) for i in range(k - 1, k + 3) if lua.new_moon(i) > a) - 1


def one(t):
    """First and last day (count of days) of a date with a c."""
    y, *rest = t[1:].split("-"); y = 1 - int(y[1:]) if y[0] == "b" else int(y)
    if not rest: return month(y, 1)[0], month(y, 12)[1]
    if rest[0][0] == "s": s = int(rest[0][1]); return month(y, 3 * s - 2)[0], month(y, 3 * s)[1]
    leap = rest[0].endswith("L"); a, b = month(y, int(rest[0].rstrip("L")), leap)
    if len(rest) == 1: return a, b
    if rest[1].isdigit(): d = a + int(rest[1]) - 1; return d, d
    i = next(i for i in range(60) if STEMS[i % 10] + BRANCHES[i % 12] == rest[1]); mid = (a + b) // 2; d = mid - 30 + (i - (mid - 30 - 11)) % 60
    if not a - 2 <= d <= b + 2: off.append(f"{t}: {rest[1]} lies {a - d if d < a else d - b} days {'before' if d < a else 'after'} the month")
    return d, d


def written(jd, new=False):
    y, m, d = (NEW if new else OLD).date_of(jd); return (f"b{1 - y}" if y < 1 else f"{y:04d}") + f"-{m:02d}-{d:02d}"


def date(t, new=False):
    """A date of the draft as the hand files have it. One without a c stays as it is."""
    a, dots, b = t.partition("..")
    if "c" not in t: return t
    lo = one(a) if a[0] == "c" else None; hi = lo if not b else one(b) if b[0] == "c" else None
    x, y = written(lo[0], new) if lo else a, written(hi[1], new) if hi else b
    return x if x == y else f"{x}..{y}"


# ---- words ---------------------------------------------------------------------------------------------------------------------
SAME = "為爲 眾衆 會㑹 德徳 闊濶 鄉郷鄊 陰隂 遠逺 黃黄 卷巻 錄録 總縂緫 祿禄 歲歳 往徃 寇冦宼㓂 於扵 內内 護䕶 吳吴呉 兗兖 奇竒 荊荆 產産 顏顔 教敎 既旣 即卽 青靑 溫温 強强彊 床牀 涼凉 并併並幷竝 效効 回迴囘廻囬 關闗 解觧 參叅 劫刼刧 蘇蘓 悅恱 說説 兌兊 稅税 脫脱 銳鋭 閱閲 高髙 凡凢 寶寳 邊邉 逾踰 閑閒間 鄰隣 群羣 峰峯 啟啓 略畧 鎮鎭 真眞 慎愼 填塡 戶户戸 虛虚 毀毁 賓賔 屬属 曆歴歷厯 拔抜 恆恒 災灾 寧寗甯寕 館舘 葬塟 壽夀 陝陜 陷䧟 克尅剋 仇讐讎 攜擕携 諫諌 清淸 達逹 向嚮 晉晋 寬寛 勳勲勛 敕勅勑 曹曺 鼓鼔 裡裏 蒙䝉 夢夣 衛衞 柳栁 舊旧 乘乗 凶兇 宜冝 決决 況况 減减 湊凑 沖冲 冊册 劍劔 剿勦 臥卧 卻却 廠厰 告吿 嘗甞 器噐 國国 圖圗 垂埀 婿壻 獎奬 奸姦 宮宫 將将 尚尙 屍尸 岩巖 廄廐廏 征徵 協恊 憑慿 戰战 擊击 敘敍 旗旂 望朢 柏栢 款欵 步歩 沒没歿殁 泛汎 洩泄 蒞涖 涉渉 淫滛 潛潜 煙烟 爭争 墻牆 妙玅 留畱 盜盗 蓋盖葢 炮砲礮 秘祕 年秊 窗窻 個箇 絕絶 緒緖 美羙 恥耻 修脩 臺台 舍舎 答荅 處䖏 蛇虵 睹覩 贊賛讃讚 輩軰 輒輙 逃迯 遊游逰 遁遯 鐘鍾 陳陣 隸隷 雞鷄 霸覇 面靣 賴頼 養飬 饋餽 驗騐 鬥鬭鬪 默黙 齎賫 幾㡬 微㣲 旨㫖 沿㳂 點㸃 策䇿 捷㨗 盧廬 裝装 狀状 莊荘 庄 薩 齊齐斉 泰太 赦 喪丧 歸帰 辭辞 亂乱 號号 尋 蕭簫 盡尽 無无 舉擧 與与 傳传 據拠 擔担 飢饑 屯 暮莫 陽阳 餘余 于於 升昇陞 淮 注註 泝溯 僚寮 熙煕 靜静 增増 曾曽 層 鄭郑 綠緑 彥彦 濟済 劉刘 豐豊 禮礼 義 肅粛 體体 萬万 寫冩 兒児 飲飮 巡廵 殺煞 縣県 懸 謚諡 陞 剛 昂昻 樞枢 概槩 糧粮 杯盃 階堦 救捄 葛 俯俛 罪辠 冰氷 雁鴈 廚厨 疎疏 塗途 荅 仙僊 泛 岳嶽 迺乃廼 嶺岭 誌志 贇 奄 遷迁 婦媍 褒襃 徧遍 鑑鑒 喚 妃 鴈 仆 寢寑 弒弑 鬚須 鵰雕 韃 驅駈 蠻蛮 觀覌 珍珎 甕瓮 藏蔵 醫醤 皋皐臯 惇敦 瀘 嵩崧 隄堤 嘆歎 欲慾 燈灯 甦穌 糾糺 肯 俛 踪蹤 蔥 飧 俟竢 彌弥".split()
_T = {}
for _g in SAME:
    for _c in _g: _T.setdefault(ord(_c), _g[0])
_T[ord("於")] = _T[ord("扵")] = _T[ord("于")] = "於"
HAN = re.compile(r"[\u3400-\u9fff\U00020000-\U0003ffff]")


def plain(t): return re.sub(r"[^\u3400-\u9fff\U00020000-\U0003ffff]+", "", t).translate(_T)


def clean(t):
    """A saved Chinese text without the marks of its pages and the small print of its commentators, which stand in ( ) inside the sentences."""
    return re.sub(r"\([^()\n]{0,400}\)|\[p\. [^\]\n]*\]", "", t)


class Book:
    """One saved text. Finds words in it, whatever way the characters are written, and tells the chapter they stand in."""

    def __init__(self, path):
        with open(path, encoding="utf-8", errors="replace") as f: t = f.read()
        keep, marks, at, n = [], [], 0, 0; self.name = os.path.basename(path)[:-4]
        for m in re.finditer(r"\[p\. ([^\]\n]*)\]|^(\d)\.(\d+)《", t, re.M):
            c = clean(t[at:m.start()]); keep.append(c); n += len(c); at = m.start() if m[2] else m.end()
            marks.append((n, m[1] if m[1] else f"chapter {dict(zip('12345', (0, 12, 22, 30, 60)))[m[2]] + int(m[3])}" if m[2] in "12345" else ""))
        c = clean(t[at:]); keep.append(c); self.raw = "".join(keep); self.marks = [(a, w) for a, w in marks if w]
        self.at = array("I", (m.start() for m in HAN.finditer(self.raw))); self.t = plain(self.raw); self.starts = [a for a, _ in self.marks]

    def where(self, i):
        import bisect
        j = bisect.bisect_right(self.starts, i) - 1
        if j < 0: return "opening"
        w = self.marks[j][1]
        if self.name == "KR2a0001": return next((x for _, x in reversed(self.marks[:j + 1]) if x.startswith("chapter")), "part " + w)
        if w.startswith("ch. "): return "chapter " + w[4:]
        m = re.match(r"(\d+)-(\w+)$", w); return f"juan {int(m[1])}, leaf {m[2]}" if m else w

    def span(self, juan):
        """Where a juan (or a chapter) stands in the letters."""
        import bisect
        hit = [i for i, (_, w) in enumerate(self.marks) if re.match(rf"0*{juan}-|ch\. {juan}$|chapter {juan}$", w)]
        if not hit: return 0, len(self.t)
        if self.marks[hit[0]][1].startswith("chapter"): hit.append(next((i - 1 for i in range(hit[0] + 1, len(self.marks)) if self.marks[i][1].startswith("chapter")), len(self.marks) - 1))          # leaves are marked inside it
        a, b = self.marks[hit[0]][0], self.marks[hit[-1] + 1][0] if hit[-1] + 1 < len(self.marks) else len(self.raw); return bisect.bisect_left(self.at, a), bisect.bisect_left(self.at, b)

    def find(self, words, juan=None, most=90):
        """(how well they fit, the words as they stand, where). `A…B`: from A to the next B, no more than `most` letters on."""
        from rapidfuzz import fuzz
        lo, hi = self.span(juan) if juan else (0, len(self.t)); a, _, b = words.partition("…"); a, b = plain(a), plain(b)
        def spot(q, lo, hi):
            i = self.t.find(q, lo, hi)
            if i >= 0: return 100, i, i + len(q)
            r = fuzz.partial_ratio_alignment(q, self.t[lo:hi]); return r.score, lo + r.dest_start, lo + r.dest_end
        if b:          # the first A that has its B soon after
            i = self.t.find(a, lo, hi)
            while i >= 0:
                j = self.t.find(b, i + len(a), i + len(a) + most)
                if j >= 0: return 100, self.said(i, j + len(b)), self.where(self.at[i])
                i = self.t.find(a, i + 1, hi)
        s, i, j = spot(a, lo, hi)
        if b: s2, _, j2 = spot(b, j, min(hi, j + most)); s, j = min(s, s2), j2
        return s, self.said(i, j), self.where(self.at[i])

    def said(self, i, j): return re.sub(r"\s+", "", self.raw[self.at[i]:self.at[j - 1] + 1])

    def all(self, words, juan=None, width=60, most=5):
        """Every place of some words, with what stands round them."""
        lo, hi = self.span(juan) if juan else (0, len(self.t)); q = [plain(x) for x in words.split("+")]; out = []; i = self.t.find(q[0], lo, hi); last = -999
        while i >= 0 and len(out) < most:
            near = self.t[max(lo, i - width):i + width]
            if i - last > width and all(x in near for x in q[1:]): out.append((self.where(self.at[i]), self.said(max(0, i - width // 2), min(len(self.at), i + width)))); last = i
            i = self.t.find(q[0], i + 1, hi)
        return out


def whole(path):
    """The letters of a saved text as `Book.raw` has them, for a search of exact words: without the tables that a Book keeps, which are large."""
    with open(path, encoding="utf-8", errors="replace") as f: return "".join(clean(x) for x in re.split(r"\[p\. [^\]\n]*\]", f.read()))


@functools.lru_cache(None)
def book(path): return Book(path)


# ---- places --------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def _towns():
    f = os.path.join(ROOT, "documents", "china", "raw", "data", "cbdb_20261226.sqlite3"); c = sqlite3.connect(f"file:{f}?mode=ro", uri=True); out = {}
    for n, a, b, x, y in c.execute("select c_name_chn, c_firstyear, c_lastyear, x_coord, y_coord from ADDR_CODES where x_coord > 60 and c_name_chn is not null"):
        for k in {plain(n), re.sub("(?<=..)[縣州府郡]$", "", plain(n))}: out.setdefault(k, []).append((a or 0, b or 0, x, y))
    return out


def town(name, near=None):
    """Where an old town lay, by the table of the China Biographical Database: (lon, lat), and the other towns of that name."""
    from trilha import miles
    got = _towns().get(plain(name), [])
    if not got: return None, []
    if near: got = sorted(got, key=lambda g: miles([g[2:], near])); return got[0][2:], []
    kinds = []
    for g in got:
        k = next((k for k in kinds if miles([k[0][2:], g[2:]]) < 25), None)
        if k: k.append(g)
        else: kinds.append([g])
    kinds.sort(key=len, reverse=True); return kinds[0][0][2:], [k[0][2:] for k in kinds[1:]]
