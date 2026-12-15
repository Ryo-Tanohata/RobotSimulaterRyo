"""ショートの終わりに、2.5 秒の「テクノロジーツリー」の絵をつなぐ (2026-12-16 りょうさんの案。ありとなしを交互に試す)。
    python3 endcard.py <カードの json> <絵のフォルダ (endcard.cjs の出力)> <ショートのフォルダ> <出力フォルダ> [秒 (既定 2.5)]
ショートは <ショートのフォルダ>/<id>.mp4、出力は <出力フォルダ>/<id>.mp4 (絵つき) と <id>_card.mp4 (絵だけ)"""
import json, os, subprocess, sys
CARDS, IMG, SH, OUT = sys.argv[1:5]; SEC = float(sys.argv[5]) if len(sys.argv) > 5 else 2.5
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
os.makedirs(OUT, exist_ok=True)
for c in json.load(open(CARDS, encoding="utf-8")):
    i = c["id"]; img = os.path.join(IMG, f"{i}_card.png"); card = os.path.join(OUT, f"{i}_card.mp4")
    # 2026-12-16 りょうさんの決め: 覚えたときは「〇〇」を覚えた！ / Learned "〇〇"! (「村が」はつけない)
    if c["type"] == "grow":
        head, head_en = f"「{c['label']}」を覚えた！", f"Learned \u201c{c['label_en']}\u201d!"
        sub, sub_en = c.get("when", ""), c.get("when_en", "")
    else:
        head, head_en = "まだ新しいことは覚えていない", "Nothing new learned yet"
        sub, sub_en = c["label"], c["label_en"]
    w = 760 if c["type"] == "grow" else 1000
    esc = lambda s: s.replace(":", "\\:").replace("'", "’")
    vf = (f"[1:v]scale={w}:-1[im];[0:v][im]overlay=(W-w)/2:(H-h)/2+40,"
          f"drawtext=fontfile={FONT}:text='{esc(head)}':fontsize=72:fontcolor=#e8590c:x=(w-tw)/2:y=250,"
          f"drawtext=fontfile={FONT}:text='{esc(head_en)}':fontsize=44:fontcolor=#555555:x=(w-tw)/2:y=350,"
          f"drawtext=fontfile={FONT}:text='{esc(sub)}':fontsize=56:fontcolor=#222222:x=(w-tw)/2:y=1560,"
          f"drawtext=fontfile={FONT}:text='{esc(sub_en)}':fontsize=40:fontcolor=#555555:x=(w-tw)/2:y=1650")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=#f6f4ee:s=1080x1920:d={SEC}:r=30", "-i", img,
                    "-f", "lavfi", "-i", f"aevalsrc='0.25*sin(2*PI*880*t)*exp(-6*t)':s=48000:d={SEC}",
                    "-filter_complex", vf, "-map", "2:a", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", card], check=True)
    src = os.path.join(SH, f"{i}.mp4"); dst = os.path.join(OUT, f"{i}.mp4")
    if os.path.exists(src):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", card, "-filter_complex",
                        "[0:v]fps=30,setsar=1,setpts=PTS-STARTPTS,format=yuv420p[a];[0:a]aresample=48000,aformat=channel_layouts=stereo[aa];[1:v]fps=30,setsar=1,setpts=PTS-STARTPTS,format=yuv420p[b];[1:a]aresample=48000[ba];[a][aa][b][ba]concat=n=2:v=1:a=1[v][au]",
                        "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                        "-movflags", "+faststart", dst], check=True)
    print("できた:", i)
