"""記録と案の係 (村の小さな役所。2026-11-28。docs/society_phase/office_design.md・office_prereg.md)

- 写しの村 (sim/society/data_O1 など) だけで使う。本物の村 (sim/society/data) では step.py office が断る。
- 切り替え: state["era2"]["g7"]["office"] = {"day": 入れた日, "note": わけ, "clerk": 係の名前, "clerks": [...], "book": {年: 書きつけ},
  "notes": {年: 係の書いた一言}, "troubles": {年: [...]}, "props": [...], "read": 日, "missed": [...]}。
  係のお題は、年の終わりの集まりの歩で、係がいて、まだ読んでいない (read がその日でない) ときに書く (due。state だけで決まる。お題を書いても state は変えない)。
  鍵がなければ、世界もお題も今のまま (1 バイトも同じ。どの関数も、はじめに on() を見て何もしない)。
- 係は村の人 (読み書きできる大人) が受け持つ。外の AI ではない。係のお題は、その人 1 人が答える (年の集まりの前に 1 回)。
- 係の務め: (1) 村の掟と毎年の出来事を書きつける (book。state から数えた事実) (2) 困りごとを拾う (3) 書きつけをもとに案を出す。
- 決めるのは年の集まり: 係の案は「掟の提案」と同じに state["laws"] に入り (proposer = 係)、家の代表の votes で決まる
  (knowledge.settle_meeting の大人の半分をこえる賛成。今までの掟と同じ決まり)。決まらなかった案は、その集まりで取り下げ (status「取り下げ」)。
- 係は命じない・物を集めない・取り立てない・罰を決めない: 係の案には罰 (penalty)・取り立て (tax)・換算 (rate) をつけられない (欄がない)。
  係の仕事のために、世界の物・乱数・仕事の日は動かさない (【仮定】書く手間は数えない)。
- 数はみな整数で数える。乱数は使わない。
"""
import json
import re

import era2
import knowledge
from world import log, season

YEAR = era2.YEAR
KEY = "office"
KIND = "office"  # お題と答えの置き場所 (prompts/dayN/office/<係>.md・answers/dayN/office/<係>.json)
CLERK_AGE = (20, 55)  # 【仮定】新しく選ぶ係の年 (この中から)
RETIRE_AGE = 60  # 【仮定】この年をこえたら、年の終わりに係を交代する
BOOK_SHOW = 5  # 係のお題に見せる書きつけの年の数
MAX_PROPS = 2  # 1 回の集まりに出せる案の数
TEXT_MAX, WHY_MAX, NOTE_MAX, TROUBLE_MAX, TROUBLE_N = 120, 80, 120, 40, 3
LAWS_SHOW, DISPUTES_SHOW = 20, 8
TOPICS = ("蓄え", "もめごと", "病と死", "子", "畑と仕事", "その他")
TOPIC_KEYS = {"蓄え": ("store_min_winter", "famine"), "もめごと": ("disputes_new",), "病と死": ("deaths",),
              "子": ("kid_deaths", "births"), "畑と仕事": ("store_end",), "その他": ("deaths", "disputes_new")}
WITHDRAWN = "取り下げ"
HEAD = "## 記録と案の係の案 (この集まりで決める)"
ANCHOR = "\n## いま\n"
LETTER_ACTS = ("字を習う", "字を教える", "知らせを書く", "帳をつける", era2.ACT_RECORD)
NOTE = "記録と案の係の写しの村 (docs/society_phase/office_prereg.md)"


def x(state):
    return (((state.get("era2") or {}).get("g7") or {}).get(KEY)) or None


def on(state):
    return x(state) is not None


# ---------------- 入れる・断る ----------------

def path_refusal(data_dir, real_dir):
    """state を読む前に断るわけ (本物の村の置き場所なら)"""
    try:
        same = data_dir.resolve() == real_dir.resolve()
    except OSError:
        same = False
    return "本物の村 (sim/society/data) には入れない (写しの村 SOC_DATA=… だけ)" if same else None


def refusal(state, data_dir, real_dir):
    """step.py office ができないわけ (できるなら None)"""
    why = path_refusal(data_dir, real_dir)
    if why:
        return why
    g = (state.get("era2") or {}).get("g7")
    if not g:
        return f"G7 より前の村には入れない (今は {state.get('era')})"
    if "g10" not in g:
        return "字 (G10 の読み書き) のない村には入れない (係は読み書きできる大人)"
    if state.get("phase") != "season":
        return f"段階が season でない (今は {state.get('phase')})"
    for k in ("exp3", "exp4"):
        if g.get(k):
            return f"実験 {k[-1]} の写しには入れない (係は別の写しで)"
    return None


def turn_on(state, note, data=None):
    """係を置く (乱数・世界の物にはさわらない)。もうあれば None。前の年の書きつけを、state (としまった年) から書いておく"""
    g = state["era2"]["g7"]
    if KEY in g:
        return None
    D = state["day"]
    g[KEY] = o = {"day": D, "note": note, "clerk": None, "clerks": [], "book": {}, "notes": {}, "troubles": {},
                  "props": [], "read": None, "missed": []}
    y_now = D // YEAR if (D + 1) % YEAR == 0 else D // YEAR - 1  # 終わった年のうち、いちばん新しい年
    for y in range(y_now - BOOK_SHOW + 1, y_now + 1):
        f = year_facts(state, y, live=(y == y_now and (D + 1) % YEAR == 0), data=data)
        if f is not None:
            o["book"][str(y)] = f
    ensure_clerk(state)
    return o


# ---------------- 係を選ぶ ----------------

def _readers(state):
    return set(((state["era2"]["g7"].get("g10") or {}).get("readers")) or [])


def letter_days(state):
    """この 1 年 (g7.past の季節) の、字の仕事の日数 (人ごと)"""
    out = {}
    for s in state["era2"]["g7"].get("past", []):
        for n, acts in (s.get("days") or {}).items():
            k = sum(int(v) for a, v in acts.items() if a in LETTER_ACTS and isinstance(v, (int, float)))
            if k:
                out[n] = out.get(n, 0) + k
    return out


def can_hold(state, p):
    return bool(p) and p["alive"] and not p.get("child") and not p.get("left") and p["name"] in _readers(state) and p["age"] <= RETIRE_AGE


def choose_clerk(state):
    """新しい係: 読み書きできる大人で CLERK_AGE の年の人、まとめ役でない人。字の仕事の日が多い人 → 年上 → 名前の順 (乱数なし)"""
    rd, lead, ld = _readers(state), era2._leader(state), letter_days(state)
    cand = [p for p in era2.adults(state) if p["name"] in rd and CLERK_AGE[0] <= p["age"] <= CLERK_AGE[1] and p["name"] != lead and not p.get("left")]
    if not cand:
        return None
    return min(cand, key=lambda p: (-ld.get(p["name"], 0), -p["age"], p["name"]))["name"]


def _person(state, name):
    return next((q for q in state["people"] if q["name"] == name), None) if name else None


def ensure_clerk(state):
    """係がいなければ (亡くなった・村を出た・年をこえた・はじめ)、選ぶ。変わったら出来事「係」に残す"""
    o = x(state)
    cur = _person(state, o["clerk"])
    if cur and can_hold(state, cur):
        return o["clerk"]
    D = state["day"]
    if o["clerk"]:
        why = "亡くなった" if not cur or not cur["alive"] else "村を出た" if cur.get("left") else f"{RETIRE_AGE} 歳をこえた" if cur["age"] > RETIRE_AGE else "続けられない"
        o["clerks"][-1].update({"to": D, "why": why})
    new = choose_clerk(state)
    o["clerk"] = new
    if new:
        p = _person(state, new)
        o["clerks"].append({"name": new, "house": p.get("household"), "from": D, "to": None, "why": None})
        log(state, "係", new, f"{new} ({p.get('household') or '家なし'}) が、村の記録と案の係になった (掟と出来事を書きつけ、年の集まりに案を出す。決めるのは集まり)",
            office="clerk")
    return new


# ---------------- 書きつけ (state から数えた事実) ----------------

def _year_rows(state, kind, y, data=None):
    """その年の events か stats。しまった年は data/archive/ から (data がなければ None)"""
    up = (state.get("archive") or {}).get("upto")
    if up is not None and y <= up:
        if data is None:
            return None
        import archive  # noqa: E402
        f = archive.path(data, kind, y)
        if not f.exists():
            return None
        return [json.loads(s) for s in f.read_text(encoding="utf-8").splitlines() if s.strip()]
    lo, hi = y * YEAR, y * YEAR + YEAR - 1
    return [e for e in state.get(kind, []) if lo <= e["day"] <= hi]


AGE_RE = re.compile(r"\((\d+) 歳\)")


def store_days_of(row):
    """日ごとの数 (stats) の 1 行から、村の蓄えの日数の目安 (蓄え ÷ (その日の人数 × 大人 1 人の 1 日分))。くらべる 2 つの村で同じ数え方"""
    return int(row["store"] // max(1, row["alive"] * era2.DAY_FOOD))


def year_facts(state, y, live=False, data=None):
    """y 年の書きつけ (出来事と日ごとの数から)。live なら年の終わりの日の、人数・おなか・残っているもめごとも。読めなければ None"""
    ev, st = _year_rows(state, "events", y, data), _year_rows(state, "stats", y, data)
    if ev is None or st is None or not st:
        return None
    lo, hi = y * YEAR, y * YEAR + YEAR - 1
    deaths = [e for e in ev if e["type"] == "死"]
    kid = 0
    for e in deaths:
        m = AGE_RE.search(e.get("text", ""))
        kid += bool(m and int(m.group(1)) < 15)
    win = [r for r in st if season(r["day"]) == "冬"]
    ds = [d for d in (state["era2"].get("g5") or {}).get("disputes", []) if lo <= d["day"] <= hi]
    f = {"year": y, "births": sum(e["type"] == "生まれる" for e in ev), "deaths": len(deaths), "kid_deaths": kid,
         "famine": sum(e["type"] == "蓄えが尽きる" for e in ev),
         "store_min_winter": min(store_days_of(r) for r in win) if win else None,
         "store_end": store_days_of(max(st, key=lambda r: r["day"])),
         "disputes_new": len(ds), "disputes_settled": sum(d["status"] != era2.OPEN for d in ds),
         "laws_adopted": sum(e["type"] == "掟" and "採用された" in e.get("text", "") for e in ev),
         "left": sum(e["type"] == "去る" for e in ev)}
    if live:
        ads = era2.adults(state)
        f.update({"pop": len(ads) + len(era2.children(state)), "adults": len(ads), "children": len(era2.children(state)),
                  "hungry": sum(1 for p in ads if p.get("hunger", 0) >= 0.3),
                  "disputes_open": sum(d["status"] == era2.OPEN for d in (state["era2"].get("g5") or {}).get("disputes", [])),
                  "g5_stage": (state["era2"].get("g5") or {}).get("stage"), "leader": era2._leader(state)})
    return f


def book_line(f):
    """書きつけ 1 年分の文 (係のお題と、集まりのお題に出す)"""
    k = f"記{f['year']}"
    pop = f" 人 {f['pop']} (大人 {f['adults']}・子 {f['children']})、" if f.get("pop") is not None else " "
    win = f"冬のいちばん少ない日の村の蓄え 約 {f['store_min_winter']} 日分" if f.get("store_min_winter") is not None else "冬の蓄えの数は書いていない"
    return (f"- {k} ({f['year']}年):{pop}生まれた子 {f['births']}、亡くなった人 {f['deaths']} (うち子 {f['kid_deaths']})、{win}、"
            f"年の終わりの村の蓄え 約 {f['store_end']} 日分、蓄えが尽きた日 {f['famine']}、新しいもめごと {f['disputes_new']} (そのうち収まった {f['disputes_settled']})、"
            f"決まった掟 {f['laws_adopted']}、村を出た家 {f['left']}"
            + (f"、年の終わりにおなかがすいている大人 {f['hungry']}" if f.get("hungry") is not None else "")
            + (f"、まだ収まっていないもめごと {f['disputes_open']}" if f.get("disputes_open") is not None else ""))


def season_end(state):
    """季節の終わり (step.py season。季節を進めたあと)。年の終わりなら、その年の書きつけを書き、係を確かめる。係がなければ何もしない"""
    o = x(state)
    if o is None:
        return
    D = state["day"]
    if (D + 1) % YEAR:
        return
    y = D // YEAR
    f = year_facts(state, y, live=True)
    if f is not None:
        o["book"][str(y)] = f
    ensure_clerk(state)


# ---------------- 係のお題 ----------------

def due(state):
    """この歩で係がお題に答えるか: 係がいて、年の終わりの集まりの歩 (年の集まりか寄る季節) で、まだ読んでいない"""
    o = x(state)
    if o is None or not o.get("clerk"):
        return False
    D = state["day"]
    return (D + 1) % YEAR == 0 and bool(state["era2"]["g7"].get("ask")) and o.get("read") != D


def _shown_books(o):
    ys = sorted(o["book"], key=int)[-BOOK_SHOW:]
    return [o["book"][y] for y in ys]


def _adopted_laws(state):
    return [lw for lw in state["laws"] if lw["status"] == "採用"][-LAWS_SHOW:]


def _open_disputes(state):
    return [d for d in (state["era2"].get("g5") or {}).get("disputes", []) if d["status"] == era2.OPEN][-DISPUTES_SHOW:]


def valid_refs(state):
    o = x(state)
    return ({f"記{f['year']}" for f in _shown_books(o)} | {lw["id"] for lw in _adopted_laws(state)} | {d["id"] for d in _open_disputes(state)})


def after_text(o, pr):
    """前の係の案の「その後」(書きつけで、案の年の前の年と、案の年をくらべる。数だけ。よい悪いは書かない)"""
    b = o["book"]
    y = pr["year"]
    pre, now = b.get(str(y - 1)), b.get(str(y))
    if not pre or not now:
        return "その後: まだ書きつけがない"
    keys = TOPIC_KEYS.get(pr.get("topic"), TOPIC_KEYS["その他"])
    words = {"store_min_winter": "冬の蓄え (日分)", "famine": "蓄えが尽きた日", "disputes_new": "新しいもめごと", "deaths": "亡くなった人",
             "kid_deaths": "亡くなった子", "births": "生まれた子", "store_end": "年の終わりの蓄え (日分)"}
    return "その後: " + "、".join(f"{words[k]} {pre.get(k)}→{now.get(k)}" for k in keys)


def clerk_prompt(state):
    """係のお題 (係の人 1 人。年の集まりの前)"""
    import characters  # noqa: E402
    o = x(state)
    p = _person(state, o["clerk"])
    D = state["day"]
    y = (D + 1) // YEAR  # これから決める年
    books = _shown_books(o)
    laws = _adopted_laws(state)
    ops = _open_disputes(state)
    past = [pr for pr in o["props"] if pr["status"] in ("採用", WITHDRAWN)][-6:]
    board = ""
    if "i4" in state["era2"]["g7"]:
        import i4  # noqa: E402
        if i4.on(state):
            board = i4.board_block(state, p, answer=False)
    hungry = sum(1 for q in era2.adults(state) if q.get("hunger", 0) >= 0.3)
    rows_past = [f"- {pr['year']}年 [{pr['law']}] 「{pr['text']}」 ({pr['topic']}): {pr['status']} (答えた代表の賛成 {pr.get('yes', 0)}・反対 {pr.get('no', 0)})。"
                 + (after_text(o, pr) if pr["status"] == "採用" else "") for pr in past]
    return f"""あなたは {p['name']} ({p['sex']}、{p['age']} 歳)。{p.get('household') or '家なし'} の人で、字を読み書きできる。
あなたは村の「記録と案の係」を受け持っている。係の務めは 3 つ:
1. 村の掟と、毎年の出来事を書きつけておく (下の「係の書きつけ」は、これまでに書きつけたもの)
2. 村の困りごとを拾う
3. 書きつけをもとにした案を、年の集まりに出す
決めるのは年の集まり (家の代表の投票で、大人の半分をこえる賛成で決まる。今までの掟と同じ)。係は命じない。物を集めたり、取り立てたりしない。罰を決めない。
案は掟の案と同じ形で集まりに出て、決まらなければ、その集まりで取り下げになる。案は {MAX_PROPS} つまで (出さなくてもよい)。

## 係の書きつけ (年ごと。番号は「記」と年)
{chr(10).join(book_line(f) for f in books) or '(まだない)'}

## いまの掟 (採用された掟のうち、新しい {LAWS_SHOW} 本まで)
{chr(10).join(f"- [{lw['id']}] {lw['text'][:80]}" for lw in laws) or '(まだない)'}

## これまでの係の案と、その後
{chr(10).join(rows_past) or '(まだない)'}

## 困りごとの手がかり
- まだ収まっていないもめごと: {len(ops)} 件
{chr(10).join(f"  - [{d['id']}] {d['what'][:80]} ({d['day']} 日目)" for d in ops)}
- いま、おなかがすいている大人 (少し空腹より強い): {hungry} 人 / 大人 {len(era2.adults(state))} 人
- あなたが最近聞いた話:
{characters._heard(p)}
{board}
## いま
{D + 1} 日目。{y}年の年の集まりの前。あなたは書きつけを読みなおし、集まりに出す案を決める。

## あなたが答えること
1. この年の書きつけに、係として一言そえる (book。{NOTE_MAX} 字まで。書きつけの数にないことは「聞いた」「見た」と分けて書く)
2. 拾った困りごと (troubles。{TROUBLE_N} つまで。1 つ {TROUBLE_MAX} 字まで)
3. 集まりに出す案 (proposals。0〜{MAX_PROPS} つ)。1 つごとに:
   text: 案の文 ({TEXT_MAX} 字まで。集まりが決める決まりの形で。係が命じる・集める・取り立てる・罰する形にはしない)
   topic: {' / '.join(TOPICS)} のどれか
   because: もとにした書きつけの番号 (「記」と年)・掟の番号 (L…)・もめごとの番号 (M…) の並び。上に出ている番号だけ。1 つもない案は集まりに出ない
   why: 案のわけ ({WHY_MAX} 字まで)
4. 今の気持ちを一言

## 答えの形 (JSON)
{{"book": "...", "troubles": ["..."],
 "proposals": [{{"text": "...", "topic": "...", "because": ["記{books[-1]['year'] if books else y - 1}"], "why": "..."}}],
 "feeling": "..."}}"""


def write_prompt(state, folder):
    """係のお題を書く (step.py write_prompts の季節の段階から。folder(kind) が prompts/dayN/<kind> を返す)。いまの歩で答えないなら何もしない"""
    if not due(state):
        return None
    o = x(state)
    d = folder(KIND)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{o['clerk']}.md").write_text(clerk_prompt(state), encoding="utf-8")
    return d / f"{o['clerk']}.md"


def waiting(state):
    """step.py who の OFFICE の行: 係のお題を書く歩で、まだ読んでいないなら係の名前 (なければ None。お題のファイルがあるかは step.py が見る)"""
    return x(state)["clerk"] if due(state) else None


# ---------------- 係の答えを読む (step.py office_read。年の集まりの答えより前) ----------------

def _text(v, n):
    if not isinstance(v, str):
        return ""
    t = " ".join(v.split()).strip()
    return "" if t in ("...", "null", "なし") else t[:n]


def read_answer(state, raw):
    """係の答えを読んで、案を掟の案として state["laws"] に入れる。読んだ案の並びを返す (答えがなければ [])"""
    import characters  # noqa: E402
    o = x(state)
    D = state["day"]
    y = (D + 1) // YEAR
    name = o["clerk"]  # 係が変わるのは年の終わり (season_end) だけなので、お題を書いたときと同じ人
    p = _person(state, name)
    o["read"] = D
    a = characters.parse(raw) if raw else {}
    if not a:
        o["missed"].append({"day": D, "clerk": name, "why": "答えがない・読めない"})
        return []
    o["notes"][str(y - 1)] = _text(a.get("book"), NOTE_MAX)
    o["troubles"][str(y - 1)] = [t for t in (_text(v, TROUBLE_MAX) for v in (a.get("troubles") or [])[:TROUBLE_N] if isinstance(a.get("troubles"), list)) if t]
    refs = valid_refs(state)
    out = []
    props = a.get("proposals") if isinstance(a.get("proposals"), list) else []
    for i, pr in enumerate(props[:MAX_PROPS], 1):
        if not isinstance(pr, dict):
            continue
        t = _text(pr.get("text"), TEXT_MAX)
        if not t:
            continue
        topic = pr.get("topic") if pr.get("topic") in TOPICS else "その他"
        because = [str(b) for b in (pr.get("because") or []) if isinstance(b, (str, int)) and str(b) in refs] if isinstance(pr.get("because"), list) else []
        row = {"id": f"O{y}-{i}", "day": D, "year": y, "clerk": name, "text": t, "topic": topic, "because": because,
               "why": _text(pr.get("why"), WHY_MAX), "law": None}
        if not because:
            row["status"] = "根拠なし"  # 書きつけにもとづかない案は、集まりに出さない
        else:
            knowledge.propose(state, p, t, [])
            lw = state["laws"][-1]
            lw["office"] = {"id": row["id"], "topic": topic, "because": because}
            row["law"], row["status"] = lw["id"], "出した"
        o["props"].append(row)
        out.append(row)
    n = sum(r["status"] == "出した" for r in out)
    log(state, "係", name, f"記録と案の係 {name} が、{y}年の年の集まりに案を {n} つ出した (決めるのは集まり)", office="propose", n=n)
    return out


def today_props(state):
    o = x(state)
    return [pr for pr in o["props"] if pr["day"] == state["day"] and pr["status"] == "出した"] if o else []


# ---------------- 集まりのお題に足す節 ----------------

def section(state):
    o = x(state)
    props = today_props(state)
    if not props:
        return ""
    clerk = props[0]["clerk"]
    p = _person(state, clerk)
    books = _shown_books(o)
    y = props[0]["year"]
    tr = o["troubles"].get(str(y - 1)) or []
    rows = [HEAD,
            f"村の記録と案の係は {clerk} ({(p or {}).get('household') or '家なし'})。係は村の掟と毎年の出来事を書きつけ、困りごとを拾い、書きつけをもとに案を出す。"
            "決めるのはこの集まり。係は命じたり、物を集めたり取り立てたりしない。",
            "係の書きつけ (去年):", book_line(books[-1]) if books else "- (まだない)"]
    if o["notes"].get(str(y - 1)):
        rows.append(f"係の一言: 「{o['notes'][str(y - 1)]}」")
    if tr:
        rows.append("係が拾った困りごと: " + " / ".join(tr))
    rows.append("係の案 (掟の案と同じに、votes に番号ごとに賛成 (agree: true) か反対 (agree: false) を書く。大人の半分をこえる賛成で決まる。"
                "決まらなければ、この集まりで取り下げになる):")
    rows += [f"- [{pr['law']}] 「{pr['text']}」 ({pr['topic']}。わけ: {pr['why'] or '書いていない'}。もとにした書きつけ: {'・'.join(pr['because'])})" for pr in props]
    return "\n" + "\n".join(rows) + "\n"


def apply(state, p, text):
    """年の終わりの集まりのお題 (代表・まとめ役) に係の案の節を足す。係がない・案がないなら text をそのまま返す"""
    if not on(state):
        return text
    add = section(state)
    if not add:
        return text
    if text.count(ANCHOR) != 1:
        raise ValueError("お題に「## いま」の見出しが 1 つだけでない (係の案の節を足せない)")
    return text.replace(ANCHOR, add.rstrip("\n") + "\n" + ANCHOR, 1)


def strip(text):
    """apply で足した節を取りのぞく (確かめ用)"""
    i = text.find("\n" + HEAD + "\n")
    if i < 0:
        return text
    j = text.find(ANCHOR, i + 1)
    return text[:i] + text[j:]


# ---------------- 集まりのあと (step.py season。g7.apply_year のあと) ----------------

def before_meeting(state):
    """集まりの答えを当てる前: 係のお題を書いたのに読まなかった (office_read をしなかった) 歩を残す"""
    o = x(state)
    if o is None:
        return
    if due(state):
        o["read"] = state["day"]
        o["missed"].append({"day": state["day"], "clerk": o["clerk"], "why": "係の答えを集まりの前に読まなかった"})


def after_meeting(state):
    """この集まりで係の案が決まったか (掟と同じ決まり)。決まらなかった案は取り下げ"""
    o = x(state)
    if o is None:
        return
    D = state["day"]
    laws = {lw["id"]: lw for lw in state["laws"]}
    for pr in today_props(state):
        lw = laws.get(pr["law"])
        vl = [v for v in (lw or {}).get("vote_log", []) if v.get("day") == D]
        pr["yes"], pr["no"] = sum(1 for v in vl if v.get("agree")), sum(1 for v in vl if not v.get("agree"))
        if lw and lw["status"] == "採用":
            pr["status"] = "採用"
        else:
            pr["status"] = WITHDRAWN
            if lw and lw["status"] == "提案":
                lw["status"], lw["changed"] = WITHDRAWN, D
            log(state, "係", pr["clerk"], f"係の案「{pr['text'][:40]}」は集まりで決まらず、取り下げになった (答えた代表の賛成 {pr['yes']}・反対 {pr['no']})",
                office="withdrawn", law=pr["law"])


# ---------------- まとめ (step.py status・年報・数え方) ----------------

def summary(o):
    ps = [p for p in o["props"] if p["status"] in ("採用", WITHDRAWN)]
    ad = sum(p["status"] == "採用" for p in ps)
    return {"clerk": o.get("clerk"), "props": len(ps), "adopted": ad, "rate": (ad / len(ps)) if ps else None,
            "no_ground": sum(p["status"] == "根拠なし" for p in o["props"]), "missed": len(o.get("missed", []))}


def status_line(state):
    o = x(state)
    if o is None:
        return None
    s = summary(o)
    return (f"記録と案の係: {s['clerk'] or 'いない'} ({o['day']} 日目から)。出た案 {s['props']}・採用 {s['adopted']}"
            + (f" ({round(s['rate'] * 100)}%)" if s["rate"] is not None else "") + f"・根拠なし {s['no_ground']}・読まなかった歩 {s['missed']}")


def year_rows(o, y):
    """年報の節: y 年に出た案 (y 年の集まり = y−1 年の終わりの日) と、その後"""
    return [dict(pr, after=after_text(o, pr) if pr["status"] == "採用" else None) for pr in o["props"] if pr["year"] == y]

