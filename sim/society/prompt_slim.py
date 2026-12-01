"""お題を短くする (2026-12-01 本人の決め「1 年の走りを安くする」。docs/society_phase/slim_prompts.md)

印 g7.slim (step.py slim_prompts が日を残す) があるときだけ、G7 からの集まりのお題 (年の集まり・寄る季節の集まり) の、
長い並び (村の大人みな・子みな・畑の 1 枚ずつ・家ごとの住まいと持ち物・年の名前みな・字の読める人みな など) を、
答える代表 1 人に要る分 (自分の家は全部・村は数とまとめ・名前の出る人は少し) にする。
決めるのに使う数 (蓄え・ヤギ・草の量・畑の残り など) は残す。答えに書く番号 (場所・もめごと・申し出・掟・村・頼み) の並びは変えない。

- 印がなければ、お題は 1 文字も変わらない (apply は text をそのまま返す)
- できあがったお題の文の、決まった形の行だけを書きかえる (形が変わって合わなければ、その行は短くならないだけで、そのまま残る)
- state は読むだけ (世界・乱数・出来事・答えの読み方は変えない)
"""
import re
from collections import Counter

import era2
import world

YEAR_NAMES_LAST, YEAR_NAMES_FIRST, YEAR_NAMES_COMMON = 20, 3, 5  # 年の名前: 新しい 20 年 + 古い 3 年 + よく使われた名前 5 つ
OLDEST_N = 5  # 村の大人: いちばん年上の人を何人まで名前で
HEARD_N = 8  # 名前の出る人: 最近聞いた話の人 (お題の「最近聞いた話」と同じ数)
TRUST_N = 10  # 名前の出る人: 信頼が 0 でない人 (大きい順)
TOP_N = 5  # 家ごとの出し入れ・倉: 多い家を何家まで
SEED_KINDS = 6  # 畑: まいた種の量ごとの数を何通りまで
TREE_NAMES = 8  # 種を埋めた人の名前を何人まで
READ_EX = 5  # 字の読める人: 家の外の人を何人まで例に


def on(state):
    return ((state.get("era2") or {}).get("g7") or {}).get("slim") is not None


def apply(state, p, text):
    """印 g7.slim があるときだけ、お題を短くする (なければ text をそのまま返す)"""
    if not on(state):
        return text
    ctx = _ctx(state, p)
    out, head, sec = [], "", []

    def flush():
        out.extend(_section(state, ctx, head, sec))

    for line in text.split("\n"):
        if line.startswith("## "):
            flush()
            head, sec = line[3:], [line]
        else:
            sec.append(line)
    flush()
    return "\n".join(out)


# ---------------- 代表 1 人のまわり ----------------

def _ctx(state, p):
    ads = era2.adults(state)
    h = p.get("household")
    fam = [q for q in ads if h and q.get("household") == h] or [p]
    alive = {q["name"] for q in ads}
    named = []  # 名前の出る人 (順に。自分の家・まとめ役・まとめ役に名前があがった人・最近聞いた話の人・信頼が 0 でない人)
    lead = (state["era2"].get("g5") or {}).get("leader")
    named += [q["name"] for q in sorted(fam, key=lambda q: -q["age"])]
    if lead:
        named.append(lead)
    named += [n for n, _ in sorted(((state["era2"].get("g5") or {}).get("votes") or {}).get("votes", {}).items(), key=lambda kv: -kv[1])][:3]  # まとめ役に名前があがった人
    named += [x["from"] for x in reversed(p.get("heard", [])[-HEARD_N:])]
    named += [n for n, v in sorted(p.get("trust", {}).items(), key=lambda kv: -abs(kv[1])) if v][:TRUST_N]
    named = [n for n in dict.fromkeys(named) if n in alive and n != p["name"]]
    return {"p": p, "h": h, "fam": fam, "famn": {q["name"] for q in fam}, "named": named, "ads": ads, "lead": lead}


def _who(q):
    return f"{q['name']} ({q['sex']}、{q['age']} 歳)"


# ---------------- 節ごと ----------------

def _section(state, ctx, head, lines):
    if not head:  # はじめの節 (決まり・あなた・事実)
        return [_trust(ctx, x) if x.startswith("仲間への信頼 (-1〜+1): ") else _trees(x) if x.startswith("キャンプのそばに、種から育った木の実の木が ") else x
                for x in lines]
    if head == "村のようす":
        return [_adults_line(state, ctx) if x.startswith("村の大人: ") else _kids_line(state, ctx) if x.startswith("村の子: ")
                else _fields_line(state, ctx) if x.startswith("畑: ") else _homes_line(state, ctx) if x.startswith("家族の住まい: ")
                else _goods_line(state, ctx) if x.startswith("家ごとの持ち物: ") else x for x in lines]
    if head == "村で覚えている年の名前":
        return _year_names(lines)
    if head == "いま":
        return [_with_names(ctx, x) for x in lines]
    out = []
    for x in lines:
        if x.startswith("村の家族: "):
            x = _homes_count(ctx, x)
        elif x.startswith("家の印: "):
            x = _seals(ctx, x)
        elif x.startswith("前の季節の、家ごとの村の蓄えへの出し入れ ("):
            x = _flow(ctx, x)
        elif x.startswith("- 字を読み書きできる人: "):
            x = _readers(ctx, x)
        out.append(x)
    return _merge_same(out)


def _trust(ctx, line):
    """仲間への信頼: 0 でない人だけ名前で (ほかはみな +0.0)"""
    body = line[len("仲間への信頼 (-1〜+1): "):]
    items = [x for x in body.split("、") if x]
    if not all(re.match(r"^\S+ [+-]\d\.\d$", x) for x in items):  # もう短くした行・ちがう形の行は、そのまま
        return line
    keep = [x for x in items if not re.search(r" [+-]0\.0$", x)]
    if len(keep) == len(items):
        return line
    rest = len(items) - len(keep)
    return "仲間への信頼 (-1〜+1): " + ("、".join(keep) + f"。ほかの仲間 {rest} 人は +0.0" if keep else f"仲間 {rest} 人みな +0.0")


def _trees(line):
    """種から育った木: 種を埋めた人の名前は、はじめの何人かだけ"""
    m = re.match(r"^(キャンプのそばに、種から育った木の実の木が \d+ 本ある \()(.+?)( が種を埋めた木.*)$", line)
    if not m:
        return line
    names = m.group(2).split("・")
    if len(names) <= TREE_NAMES:
        return line
    return m.group(1) + "・".join(names[:TREE_NAMES]) + f" ほか {len(names) - TREE_NAMES} 人" + m.group(3)


def _band(age, edges):
    for lo, hi in edges:
        if lo <= age <= hi:
            return f"{lo}〜{hi} 歳" if hi < 999 else f"{lo} 歳から"
    return "?"


AD_BANDS = ((15, 19), (20, 29), (30, 39), (40, 49), (50, 59), (60, 69), (70, 999))
KID_BANDS = ((0, 4), (5, 9), (10, 11), (12, 14))


def _adults_line(state, ctx):
    ads = ctx["ads"]
    if not ads:
        return "村の大人: なし"
    sx = Counter(q["sex"] for q in ads)
    bands = Counter(_band(q["age"], AD_BANDS) for q in ads)
    order = [_band(lo, AD_BANDS) for lo, _ in AD_BANDS]
    old = sorted(ads, key=lambda q: -q["age"])[:OLDEST_N]
    skill = "・".join(f"{k} {sum(1 for q in ads if q['skills'].get(k, 0) >= 0.9)} 人" for k in ads[0]["skills"])
    by = {q["name"]: q for q in ads}
    named = [by[n] for n in ctx["named"] if n in by and n not in ctx["famn"]]
    return (f"村の大人: {len(ads)} 人 (" + "・".join(f"{s} {n}" for s, n in sorted(sx.items())) + ")。年ごと: "
            + "・".join(f"{b} {bands[b]}" for b in order if bands[b]) + f"。いちばん年上の人: {'、'.join(_who(q) for q in old)}。"
            + f"技能 0.9 以上の人: {skill}。"
            + "あなたの家の大人: " + "、".join(_who(q) for q in sorted(ctx["fam"], key=lambda q: -q["age"]))
            + ("。名前を知っている人 (まとめ役・最近話を聞いた人・信頼する人など): " + "、".join(_who(q) for q in named) if named else "")
            + " (ほかの大人の名前は、ここでは略した)")


def _kids_line(state, ctx):
    kids = era2.children(state)
    if not kids:
        return "村の子: なし"
    sx = Counter(c["sex"] for c in kids)
    bands = Counter(_band(c["age"], KID_BANDS) for c in kids)
    order = [_band(lo, KID_BANDS) for lo, _ in KID_BANDS]
    mine = [c for c in kids if ctx["h"] and c.get("household") == ctx["h"]]
    return (f"村の子: {len(kids)} 人 (" + "・".join(f"{s} {n}" for s, n in sorted(sx.items())) + ")。年ごと: "
            + "・".join(f"{b} {bands[b]}" for b in order if bands[b]) + "。あなたの家の子: "
            + ("、".join(f"{c['name']} ({c['sex']}、{c['age']} 歳、母 {c.get('mother', '-')})" for c in mine) or "なし")
            + " (ほかの子の名前は、ここでは略した)")


def _field_words(fs):
    ripe = [f for f in fs if f["state"] == "実った"]
    grow = [f for f in fs if f["state"] == "育つ"]
    parts = []
    if ripe:
        parts.append(f"実って刈れる畑 {len(ripe)} 枚 (まいた種 合わせて {sum(f['seed'] for f in ripe)} つかみ、"
                     f"残り 約 {sum(f['yield'] - f['harvested'] for f in ripe)} つかみ)")
    if grow:
        parts.append(f"育っている畑 {len(grow)} 枚 (まいた種 合わせて {sum(f['seed'] for f in grow)} つかみ)")
    return "、".join(parts)


def _fields_line(state, ctx):
    fs = [f for f in state["era2"]["fields"] if f["state"] in ("育つ", "実った")]
    if not fs:
        return "畑: なし"
    seeds = Counter(f["seed"] for f in fs).most_common()
    sk = "・".join(f"{s} つかみ {n} 枚" for s, n in seeds[:SEED_KINDS]) + (f" ほか {sum(n for _, n in seeds[SEED_KINDS:])} 枚" if len(seeds) > SEED_KINDS else "")
    mine = [f for f in fs if ctx["h"] and f.get("owner") == ctx["h"]]
    return (f"畑: {_field_words(fs)}。まいた種の量ごと: {sk}。あなたの家の畑: " + (_field_words(mine) or "なし")
            + " (畑の 1 枚ずつは、ここでは略した)")


def _home_word(state, h):
    v = state["era2"].get("homes", {}).get(h)
    return ("まだない" if not v else f"できている、広さ 約 {v['size']} m²" if v["built"] is not None
            else f"建てかけ、でき具合 約 {max(1, round(v['work'] / era2.HOUSE_HOURS * 10))} 割")


def _households(state):
    return sorted({q.get("household") for q in state["people"] if q["alive"] and q.get("household")})


def _homes_line(state, ctx):
    hs = _households(state)
    homes = state["era2"].get("homes", {})
    built = [h for h in hs if homes.get(h) and homes[h].get("built") is not None]
    half = [h for h in hs if homes.get(h) and homes[h].get("built") is None]
    size = Counter(homes[h]["size"] for h in built)
    return (f"家族の住まい: {len(hs)} 家のうち、できている {len(built)}"
            + (" (広さ " + "・".join(f"約 {s} m² {n}" for s, n in sorted(size.items())) + ")" if size else "")
            + (f"・建てかけ {len(half)}" if half else "") + f"・まだない {len(hs) - len(built) - len(half)}"
            + (f"。あなたの家 ({ctx['h']}): {_home_word(state, ctx['h'])}" if ctx["h"] else "") + " (家ごとの住まいは、ここでは略した)")


def _goods(state, h):
    hs = state["era2"].get("house", {}).get(h) or {"store": [], "keep": False}  # 読むだけ (era2._house は無い家を足すので使わない)
    goats = sum(1 for g in state["era2"]["goats"] if g.get("owner") == h)
    return hs, goats


def _goods_line(state, ctx):
    hs = _households(state)
    rows = {h: _goods(state, h) for h in hs}
    kcal = {h: sum(f["kcal"] for f in v[0]["store"]) for h, v in rows.items()}
    total = {}
    for v in rows.values():
        for f in v[0]["store"]:
            total[f["kind"]] = total.get(f["kind"], 0) + f["kcal"]

    def one(h):
        v, goats = rows[h]
        return f"{h} (倉: {'持つ' if v['keep'] else '持たない'}、{world.food_words(world.holdings({'food': v['store']})) or 'からっぽ'}、ヤギ {goats} 頭)"

    rich = [h for h in sorted(hs, key=lambda h: -kcal[h]) if kcal[h] > 0][:TOP_N]
    goat = [h for h in sorted(hs, key=lambda h: -rows[h][1]) if rows[h][1] > 0][:TOP_N]
    return (("家ごとの持ち物: あなたの家 " + one(ctx["h"]) + "。" if ctx["h"] in rows else "家ごとの持ち物: ")
            + f"村の家ぜんぶ ({len(hs)} 家): 倉を持つ家 {sum(1 for v in rows.values() if v[0]['keep'])}・家の倉の食べ物 合わせて "
            + world.food_words(total) + f"・家の倉に食べ物のある家 {sum(1 for h in hs if kcal[h] > 0)}・家のヤギ 合わせて {sum(v[1] for v in rows.values())} 頭"
            + ("。家の倉の食べ物の多い家: " + "、".join(one(h) for h in rich) if rich else "")
            + ("。ヤギの多い家: " + "、".join(f"{h} {rows[h][1]} 頭" for h in goat) if goat else "")
            + " (ほかの家ごとの持ち物は、ここでは略した)")


def _year_names(lines):
    """村で覚えている年の名前: 古い 3 年と新しい 20 年。そのあいだは、よく使われた名前と数だけ"""
    rows = [i for i, x in enumerate(lines) if re.match(r"^- \d+〜\d+ 日目の年: 「", x)]
    if len(rows) <= YEAR_NAMES_LAST + YEAR_NAMES_FIRST + 1:
        return lines
    mid = [lines[i] for i in rows[YEAR_NAMES_FIRST:-YEAR_NAMES_LAST]]
    names = Counter(re.search(r"「(.*)」", x).group(1) for x in mid)
    common = "・".join(f"「{n}」{k} 回" for n, k in names.most_common(YEAR_NAMES_COMMON))
    note = f"- (そのあいだの {len(mid)} 年の名前は略した。よく使われた名前: {common})"
    keep = set(rows[:YEAR_NAMES_FIRST]) | set(rows[-YEAR_NAMES_LAST:])
    out = []
    for i, x in enumerate(lines):
        if i in rows and i not in keep:
            if i == rows[YEAR_NAMES_FIRST]:
                out.append(note)
            continue
        out.append(x)
    return out


def _with_names(ctx, line):
    """主な仕事の「一緒に行きたい人 (村の大人みな)」: 名前の出る人だけにして、ほかの大人の名前も書けると言う"""
    m = re.match(r"^(.*一緒に行きたい人 \()(.+?)(\) がいれば書く.*)$", line)
    if not m or m.group(2) == "なし":
        return line
    n = len(m.group(2).split("、"))
    if n <= len(ctx["named"]) + 1:
        return line
    ex = "、".join(ctx["named"])
    return m.group(1) + (f"村の大人の名前。たとえば {ex}。ほかの大人の名前も書ける" if ex else "村の大人の名前") + m.group(3)


def _homes_count(ctx, line):
    m = re.match(r"^村の家族: (\d+) つ \(.*\)$", line)
    if not m:
        return line
    return f"村の家族: {m.group(1)} つ (" + (f"あなたの家は {ctx['h']}。" if ctx["h"] else "") + "家ごとの名前は、ここでは略した)"


def _seals(ctx, line):
    m = re.match(r"^(家の印: .*?)。印のない家: (.+)$", line)
    if not m:
        return line
    no = [x for x in m.group(2).split("、") if x and x != "なし"]
    if len(no) <= 3:
        return line
    return (m.group(1) + f"。印のない家: {len(no)} 家" + (f" (あなたの家 {ctx['h']} も印がない)" if ctx["h"] in no else f" (あなたの家 {ctx['h']} は印がある)" if ctx["h"] else ""))


def _num(s):
    xs = [int(x) for x in re.findall(r"\d+", s)]
    return max(xs) if xs else 0


def _flow(ctx, line):
    """家ごとの村の蓄えへの出し入れ: 自分の家と、多く取った家・多く入れた家だけ。ほかは数"""
    m = re.match(r"^(前の季節の、家ごとの村の蓄えへの出し入れ \(.*?草の種にして\): )(.+)$", line)
    if not m:
        return line
    items = m.group(2).split("、")
    rows = []
    for x in items:
        r = re.match(r"^(\S+) 入れた (.+?)・取った (.+)$", x)
        if not r:
            return line
        rows.append((r.group(1), x, _num(r.group(2)), _num(r.group(3))))
    if len(rows) <= 2 * TOP_N + 1:
        return line
    mine = [x for h, x, _, _ in rows if h == ctx["h"]]
    took = [x for h, x, _, o in sorted(rows, key=lambda r: -r[3]) if h != ctx["h"]][:TOP_N]
    gave = [x for h, x, i, _ in sorted(rows, key=lambda r: -r[2]) if h != ctx["h"] and i > 0][:TOP_N]
    return (m.group(1) + ("あなたの家 " + mine[0] + "。" if mine else "") + "多く取った家: " + "、".join(took)
            + ("。多く入れた家: " + "、".join(gave) if gave else "。入れた家はみな少ない")
            + f" (ほか {len(rows) - len(mine) - len(set(took) | set(gave))} 家は、ここでは略した)")


def _readers(ctx, line):
    m = re.match(r"^(- 字を読み書きできる人: )([^。 ]+)(.*)$", line)
    if not m or m.group(2) == "いない":
        return line
    rd = m.group(2).split("・")
    if len(rd) <= READ_EX + 3:
        return line
    mine = [n for n in rd if n in ctx["famn"]]
    ex = ([n for n in ctx["named"] if n in rd and n not in ctx["famn"]] + [n for n in rd if n not in ctx["famn"] and n not in ctx["named"]])[:READ_EX]
    return (m.group(1) + f"{len(rd)} 人 (あなたの家の: {'・'.join(mine) or 'いない'}。ほかに {'・'.join(ex)} など。名前は、ここでは略した)" + m.group(3))


def _merge_same(lines):
    """番号だけちがう同じ文の行がならんだら (止まっている水の輪 など)、1 行にまとめる"""
    out, i = [], 0
    pat = re.compile(r"^- (.+?) \(([A-Z]\d+)\): (.+)$")
    while i < len(lines):
        m = pat.match(lines[i])
        j = i + 1
        if m:
            while j < len(lines):
                n = pat.match(lines[j])
                if not (n and n.group(1) == m.group(1) and n.group(3) == m.group(3)):
                    break
                j += 1
        if m and j - i >= 3:
            ids = [pat.match(x).group(2) for x in lines[i:j]]
            out.append(f"- {m.group(1)} {len(ids)} つ ({'・'.join(ids)}): どれも、{m.group(3)}")
        else:
            out.extend(lines[i:j])
        i = j
    return out
