"""話とショートの字幕ファイル (SRT、日本語と英語) を作る (2026-12-15 りょうさんの希望「英語版もつけて」)。
動画には焼きこまず、YouTube の字幕の欄に上げる。時刻はナレーションの記録 (out/society_S1Vd<話>.timeline.json) と、
はじめの「今回のテクノロジーツリー」の声の長さ (tech_today の voice/durations.json) から合わせる。英語は en_S1.json・en_tree.json。
    python3 make_subs.py <話の番号> <テクノロジーツリーの作業フォルダ> <出力フォルダ>
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.dirname(HERE)
EP, TT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
EN = json.load(open(os.path.join(HERE, "en_S1.json"), encoding="utf-8"))
ENT = json.load(open(os.path.join(HERE, "en_tree.json"), encoding="utf-8"))[f"ep{EP}"]
tree = json.load(open(os.path.join(V, "tech_today", f"ep{EP}.json"), encoding="utf-8"))
tdur = json.load(open(os.path.join(TT, "voice", "durations.json"), encoding="utf-8"))
tl = json.load(open(os.path.join(V, "out", f"society_S1Vd{EP}.timeline.json"), encoding="utf-8"))
SHORTS = {"1": [("n05", "n07"), ("n09", "n11"), ("n12", "n13"), ("n14", "n15")],
          "2": [("n17", "n19"), ("n22", "n23"), ("n24", "n25"), ("n29", "n30")]}[EP]  # shorts.py と同じ


def ts(x):
    x = max(0, x); h, r = divmod(int(round(x * 1000)), 3600000); m, r = divmod(r, 60000); s, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write(name, rows):
    for lang in ("ja", "en"):
        with open(os.path.join(OUT, f"{name}.{lang}.srt"), "w", encoding="utf-8") as f:
            for i, (a, b, ja, en) in enumerate(rows, 1):
                f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{ja if lang == 'ja' else en}\n\n")


# 本編 = テクノロジーツリー (1 文ごとに 0.3 秒あけて声、0.7 秒の間) + 話
rows, t = [], 0.0
for l in tree:
    d = tdur[l["id"]]; rows.append((t + 0.3, t + 0.3 + d, l["text"], ENT[l["id"]])); t += 0.3 + d + 0.7
import subprocess
t = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(TT, "tech_today.mp4")],
                         capture_output=True, text=True).stdout)  # 本編が始まる時刻は、つないだテクノロジーツリーの動画の長さ
for n in tl["narration"]:
    rows.append((t + n["start"], t + n["start"] + n["duration"] + 0.3, n["text"], EN[n["id"]]))
write(f"day{int(EP):02d}_main", rows)
# ショート = 話の動画の一部 (最初の文の 1 秒前から)
N = {n["id"]: n for n in tl["narration"]}; ids = [n["id"] for n in tl["narration"]]
for k, (a, b) in enumerate(SHORTS, 1):
    s0 = max(0, N[a]["start"] - 1.0); sel = ids[ids.index(a): ids.index(b) + 1]
    write(f"day{int(EP):02d}_short{k}", [(N[i]["start"] - s0, N[i]["start"] - s0 + N[i]["duration"] + 0.3, N[i]["text"], EN[i]) for i in sel])
print("できた:", sorted(os.listdir(OUT)))
