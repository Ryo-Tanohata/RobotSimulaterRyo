#!/bin/bash
# P0 (コピー村) の人の顔を 3D モデルにして、顔の絵 (900x900) を出す。使い方: bash build_p0_faces.sh 名前,名前,名前 [日]
# 前提: /dev/shm/bpy (bpy 4.5) と /dev/shm/heads/src/vrmsamples (VRoid サンプル 5 つ) が env_setup.sh のとおりにあること。画像と模型は git に入れない
set -e
NAMES=$1 DAY=${2:-40439}
R=/home/user/RobotSimulaterRyo/sim/society; D=/dev/shm/sena/d3; W=/dev/shm/sena_P0
mkdir -p $D/records $W/vroid/logs
python3.13 - "$NAMES" <<'PY'
import json, sys
st = json.load(open("/home/user/RobotSimulaterRyo/sim/society/data_P0/state.json", encoding="utf-8")); P = {p["name"]: p for p in st["people"]}
names = []
def add(n):
    if n in names or n not in P: return
    names.append(n); m = P[n].get("mother")
    if m: add(m)
for n in sys.argv[1].split(","): add(n)
d = "/dev/shm/sena/d3"
json.dump([{"name": n, "id": "P%d" % (9000 + i), "sex": P[n]["sex"], "born_day": P[n].get("born_day"), "died_day": None} for i, n in enumerate(names)], open(d + "/records/people.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"people": [{k: P[n].get(k) for k in ("name", "alive", "age", "sex", "mass", "personality", "skills", "mother")} | {"since": P[n].get("born_day") or 0, "left": None, "born_day": P[n].get("born_day")} for n in names]}, open(d + "/app_data.json", "w", encoding="utf-8"), ensure_ascii=False)
PY
python3.13 $R/tools/human/auto_people.py --data $D --names $NAMES --day $DAY --out /dev/shm/sena/auto3.json
for F in $(python3.13 -c "import json;print(' '.join(json.load(open('/dev/shm/sena/auto3.json'))['configs']))"); do
  PEOPLE_ERA=leather HUMAN_GLB_DIR=$W VROID_WORK=$W/vroid BLENDER_USER_RESOURCES=/dev/shm/sena/userres PYTHONPATH=/dev/shm/bpy \
    python3.11 -u $R/tools/human/run.py $R/tools/human/build_person_vroid.py -- --config /dev/shm/sena/auto3.json --person $F --samples 48 --only face > $W/vroid/logs/$F.txt 2>&1
  echo "$F rc=$?"   # 顔の絵: sim/society/out/human/${F}_vroid_face.png
done
