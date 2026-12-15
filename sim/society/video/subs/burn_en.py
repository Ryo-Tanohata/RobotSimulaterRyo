"""英語の字幕を、動画に焼きこむ (日本語の字幕のすぐ上に出す)。2026-12-15 りょうさん「日本語の字幕に加えて英語の字幕もつけたい」。
    python3 burn_en.py <動画.mp4> <英語.srt> <出力.mp4> [main|short]
main  (1280x720): 日本語の字幕の箱の上 (下から 152px)
short (1080x1920): 横長の絵の下の、ぼかした所 (下から 480px)"""
import os, re, subprocess, sys, tempfile
src, srt, out = sys.argv[1:4]; kind = sys.argv[4] if len(sys.argv) > 4 else "main"
W, H, FS, MV = (1280, 720, 21, 152) if kind == "main" else (1080, 1920, 38, 480)
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,DejaVu Sans,{FS},&H00FFFFFF,&H00FFFFFF,&H9A100C0C,&H9A100C0C,0,0,0,0,100,100,0,0,3,6,0,2,{int(W*0.1)},{int(W*0.1)},{MV},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def t(x):  # 00:00:01,000 → 0:00:01.00
    h, m, s = x.replace(",", ".").split(":"); return f"{int(h)}:{m}:{float(s):05.2f}"
for blk in re.split(r"\n\s*\n", open(srt, encoding="utf-8").read().strip()):
    ls = blk.splitlines()
    if len(ls) < 3: continue
    a, b = [x.strip() for x in ls[1].split("-->")]
    ass += f"Dialogue: 0,{t(a)},{t(b)},EN,,0,0,0,,{' '.join(ls[2:])}\n"
with tempfile.NamedTemporaryFile("w", suffix=".ass", delete=False, encoding="utf-8") as f:
    f.write(ass); ap = f.name
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", f"ass={ap}", "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
os.unlink(ap); print("できた:", out)
