"""記録と案の係: くらべる 2 つの写しの村を作る (トークン 0。docs/society_phase/office_prereg.md の 3.)。本物の村 (sim/society/data) は読むだけ

  python3.13 sim/society/tools/office_setup.py --commit <コミット>          (そのコミットの sim/society/data から写す。実験 4 の exp4_setup.sh と同じ形)
  python3.13 sim/society/tools/office_setup.py --src /home/user/RobotSimulaterRyo/sim/society/data   (止まっている村の置き場所から写す。読むだけ)
      [--names data_O0,data_O1] [--no-records]

- 写すもの: state.json・archive/・records/ (--no-records なら写さない)・app_data.json と、その日のお題 (prompts/dayN/。答えは写さない)。
  2 つの写しは、はじめは 1 バイトも同じ (O0 = 係なし。本物の村と同じ決まりで進む)。
- 年の終わりの集まりの歩 (段階 season・止まりなし・年の最後の日・まだ答えがない) でなければ、何も作らない。
- O1 だけ、SOC_DATA で写しを指して step.py office を動かす (係を置き、係のお題を書く。集まりのお題はまだ変えない)。
- 確かめ: O0 の state.json は写したもとと同じ / O1 の集まりのお題 (season・feeling) は写したもとと同じ (係の案は office_read のあとで足す)。
- 写しのはじめの数を office_start.json に書く (数え方 tools/office_measure.py が読む。世界は読まない)。コミットはしない。
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOC = HERE.parent
ROOT = SOC.parent.parent
YEAR = 120
START_KEYS = ("population", "adults", "children", "g5_stage", "leader", "disputes", "disputes_open", "settled", "judged", "penalty_laws",
              "penalties", "feasts", "fissions", "g7_written_laws", "g7_office_levels", "g7_levels", "g10_readers")


def _git_extract(commit, paths, dst):
    r = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", commit] + paths, capture_output=True)
    if r.returncode:
        sys.exit(f"git archive がうまくいかなかった: {r.stderr.decode('utf-8', 'replace')[:300]}")
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
        t.extractall(dst, filter="data")


def check_state(st):
    """写せる歩か (できないわけ。できるなら None)"""
    D = st["day"]
    g7 = (st.get("era2") or {}).get("g7")
    if not g7:
        return "G7 より前の村"
    if st.get("phase") != "season":
        return f"段階が season でない ({st.get('phase')})"
    if st.get("hold"):
        return "止まっている (HOLD)。本物の村で止まりを解いてから写す"
    if (D + 1) % YEAR:
        return f"年の最後の日でない ({D} 日目。年の集まりの歩は (日+1) が {YEAR} で割り切れる日)"
    if not g7.get("ask"):
        return "この歩は集まらない"
    for k in ("exp3", "exp4", "office"):
        if g7.get(k):
            return f"もう {k} の写し"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="記録と案の係: くらべる 2 つの写しの村を作る")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--commit")
    g.add_argument("--src")
    ap.add_argument("--names", default="data_O0,data_O1", help="写しの名前 (sim/society/ の下。係なし,係あり)")
    ap.add_argument("--no-records", action="store_true")
    ap.add_argument("--py", default=sys.executable)
    a = ap.parse_args(argv)
    n0, n1 = a.names.split(",")
    d0, d1 = SOC / n0, SOC / n1
    real = (SOC / "data").resolve()
    for d in (d0, d1):
        if d.exists():
            sys.exit(f"{d} はもうある (消してから作り直すか、ほかの名前にする)")
        if d.resolve() == real:
            sys.exit("本物の村の置き場所には作らない")
    tmp = Path(tempfile.mkdtemp(prefix="office_setup_"))
    try:
        src_rel = "sim/society/data"
        keep = ["state.json", "app_data.json", "archive"] + ([] if a.no_records else ["records"])
        if a.commit:
            _git_extract(a.commit, [f"{src_rel}/state.json"], tmp)
            base = tmp / src_rel
        else:
            base = Path(a.src)
        st_text = (base / "state.json").read_text(encoding="utf-8")
        st = json.loads(st_text)
        why = check_state(st)
        if why:
            sys.exit(f"写せない: {why} (何も作らない)")
        D = st["day"]
        day = f"prompts/day{D:03d}"
        if a.commit:
            _git_extract(a.commit, [f"{src_rel}/{k}" for k in keep if k != "state.json"] + [f"{src_rel}/{day}"], tmp)
        out = tmp / "copy"
        out.mkdir()
        for k in keep + [day]:
            s_ = base / k
            if not s_.exists():
                if k in ("records", "archive", "app_data.json"):
                    print(f"(写すもとに {k} がない。写さない)")
                    continue
                sys.exit(f"写すもとに {k} がない (何も作らない)")
            (out / k).parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if s_.is_dir() else shutil.copy2)(s_, out / k)
        ind = (st.get("era_info") or {}).get("indicators") or {}
        for d, arm in ((d0, "O0"), (d1, "O1")):
            shutil.copytree(out, d)
            (d / "office_start.json").write_text(json.dumps({"arm": arm, "day": D, "source": a.commit or str(a.src),
                                                             "indicators": {k: ind.get(k) for k in START_KEYS},
                                                             "laws_adopted": sum(1 for lw in st["laws"] if lw["status"] == "採用")},
                                                            ensure_ascii=False, indent=1), encoding="utf-8")
        env = dict(os.environ, SOC_DATA=str(d1), PYTHONUTF8="1", PYTHONIOENCODING="utf-8", SOC_RECORDS="0")
        r = subprocess.run([a.py, str(SOC / "step.py"), "office", "--note", f"記録と案の係の写しの村 O1 ({D} 日目から 5 年。docs/society_phase/office_prereg.md)"],
                           env=env, capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode:
            print(r.stderr)
            sys.exit(f"step.py office がうまくいかなかった (終わりのコード {r.returncode})")
        bad = []
        if (d0 / "state.json").read_text(encoding="utf-8") != st_text:
            bad.append("O0 の state.json が写したもとと違う")
        for kind in ("season", "feeling", "council"):
            sd = base / day / kind
            for f in sorted(sd.glob("*.md")) if sd.exists() else []:
                if (d1 / day / kind / f.name).read_text(encoding="utf-8") != f.read_text(encoding="utf-8"):
                    bad.append(f"O1 のお題 {kind}/{f.name} が写したもとと違う")
        if bad:
            sys.exit("確かめでちがいがあった: " + " / ".join(bad[:5]))
        print(f"確かめ: O0 の state はもとと同じ。O1 の集まりのお題はもとと同じ (係の案は office_read のあとで足す)")
        print(f"できた: {d0.relative_to(ROOT)} (係なし) と {d1.relative_to(ROOT)} (係あり)。{D // YEAR}年{D % YEAR + 1}日目 ({D} 日目) の年の集まりの歩から")
        for d in (d0, d1):
            rel = d.relative_to(ROOT)
            print(f"回し方 ({d.name}): tools/society2_seasons_workflow.js に "
                  f'{{"mode": "year", "years": 5, "py": "python3.13", "data": "{rel}", "session": "<セッションの URL>"}}'
                  + (' (記録づくりを止めるなら "records": false)' if not a.no_records else ' と "records": false'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
