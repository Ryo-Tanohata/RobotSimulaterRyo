"""話のサムネイル (1280x720)。3D の村の一場面に、その話で覚えたテクノロジーツリーの箱を重ねる (2026-12-16 りょうさん「動画のサムネはテクノロジーツリーを随時挟んで」)。
    python3 thumb.py <話の動画.mp4> <場面の秒> <箱の絵.png (endcard.cjs の grow) か -> <題の上の行> <題の下の行> <覚えたもの (例 定住) か -> <英語 (例 Settlement)> <出力.jpg>
箱の絵が - のときは、場面と題だけ (覚えたものがない話)"""
import subprocess, sys
src, sec, box, t1, t2, skill, skill_en, out = sys.argv[1:9]
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
esc = lambda s: s.replace(":", "\\:").replace("'", "’")
inputs = ["-ss", sec, "-i", src] + (["-i", box] if box != "-" else [])
vf = ("[0:v]scale=1280:720,crop=1280:672:0:48,scale=1280:720,eq=brightness=-0.05:saturation=1.1[bg];"
      "[bg]drawbox=x=0:y=0:w=1280:h=225:color=black@0.55:t=fill,"
      f"drawtext=fontfile={FONT}:text='{esc(t1)}':fontsize=50:fontcolor=#ffd27a:x=40:y=58,"
      f"drawtext=fontfile={FONT}:text='{esc(t2)}':fontsize=84:fontcolor=white:borderw=4:bordercolor=black:x=40:y=120")
if box != "-":
    vf += ("[t];[1:v]scale=330:-1[b];[t][b]overlay=W-w-40:H-h-40,"
           f"drawbox=x=0:y=600:w=880:h=120:color=black@0.6:t=fill,"
           f"drawtext=fontfile={FONT}:text='「{esc(skill)}」を覚えた！':fontsize=60:fontcolor=#ffb15c:x=40:y=612,"
           f"drawtext=fontfile={FONT}:text='Learned “{esc(skill_en)}”!':fontsize=32:fontcolor=white:x=44:y=680")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-frames:v", "1", "-filter_complex", vf, "-q:v", "2", out], check=True)
print("できた:", out)
