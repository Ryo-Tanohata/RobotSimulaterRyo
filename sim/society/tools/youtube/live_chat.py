"""ライブのチャットの係の道具 (2026-12-14 りょうさんの決め「チャットの係の準備を進めてください」)。

係 (Claude Code のセッション) が、ライブの間 30〜60 秒ごとに読む → 返事を考える → 書き込む、をくり返すための道具。
返事を考えるのは係のセッション自身 (サブスクの中。API の別料金はなし)。決まりは live_chat_rules.md。

    python3 live_chat.py find [--video <動画ID>]    今のライブのチャットの ID を探す (なければ動画 ID から)
    python3 live_chat.py read                       前に読んだ所からあとの、新しいチャットを 1 行 1 件の JSON で出す
    python3 live_chat.py post "<返事>" [--dry-run]  チャットに書き込む (頭に「🤖 」をつける。200 字まで)
    python3 live_chat.py think                      「🤖 考え中…」を出す (返事を考え始めたとき。2026-12-14 りょうさんの希望)
    python3 live_chat.py post "<返事>" --reply      返事を書き、出していた「考え中…」を消す
    python3 live_chat.py status                     覚えている状態 (チャット ID・次に読む所・書いた数) を出す

試し (YouTube を使わない): LIVE_CHAT_FAKE=<jsonl> を渡すと、read はそのファイルから読み、post は書かずに出すだけ。

鍵 (アクセストークン) は、次の順に探す (値はどこにも書き出さない):
  1. 環境変数 YT_ACCESS_TOKEN
  2. 環境変数 YT_TOKEN_CMD (アクセストークンを 1 行出すコマンド。時空ツアーの道具など)
  3. upload.py と同じ ~/.youtube_kawabe/token.json (google-auth があるとき)

YouTube の決まり (2026-12-14 に公式の説明で見た): 読む liveChatMessages.list は 1 回 5 単位、書く insert は 1 回 20 単位、
1 日の上限は全部で 10,000 単位。読む間かくは YouTube が返す pollingIntervalMillis より短くしない。
"""
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3"
STATE = Path(os.environ.get("LIVE_CHAT_STATE", Path.home() / ".live_chat_state.json"))
PREFIX = "🤖 "
MAX_LEN = 200  # YouTube のチャットの 1 件の上限


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def save_state(s):
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


def token():
    if os.environ.get("YT_ACCESS_TOKEN"):
        return os.environ["YT_ACCESS_TOKEN"]
    if os.environ.get("YT_TOKEN_CMD"):
        return subprocess.run(os.environ["YT_TOKEN_CMD"], shell=True, check=True, capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(Path(__file__).parent))
    import upload  # noqa: E402  (~/.youtube_kawabe の鍵)
    return upload.creds().token


def call(method, path, params=None, body=None):
    url = f"{API}/{path}?{urllib.parse.urlencode(params or {})}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"YouTube が断った: HTTP {e.code} {e.read().decode(errors='replace')[:500]}")


def find(video=None):
    if video:
        items = call("GET", "videos", {"part": "liveStreamingDetails,snippet", "id": video}).get("items", [])
    else:
        items = call("GET", "liveBroadcasts", {"part": "snippet", "mine": "true", "broadcastStatus": "active"}).get("items", [])
    for it in items:
        cid = (it.get("liveStreamingDetails") or it.get("snippet") or {}).get("activeLiveChatId") or it["snippet"].get("liveChatId")
        if cid:
            s = {"chat_id": cid, "video": it["id"], "title": it["snippet"]["title"], "page": None, "posted": 0, "seen": 0}
            save_state(s)
            print(json.dumps({"chat_id": cid, "video": it["id"], "title": it["snippet"]["title"]}, ensure_ascii=False))
            return
    sys.exit("今のライブのチャットが見つからない (ライブが始まっていない・チャットがオフ・ID ちがい)")


def read():
    s = load_state()
    fake = os.environ.get("LIVE_CHAT_FAKE")
    if fake:
        rows = [json.loads(l) for l in Path(fake).read_text(encoding="utf-8").splitlines() if l.strip()]
        new = rows[s.get("seen", 0):]
        s["seen"] = len(rows)
        save_state(s)
        for m in new:
            print(json.dumps(m, ensure_ascii=False))
        return
    if not s.get("chat_id"):
        sys.exit("先に find でチャットの ID を探す")
    wait = (s.get("next_ok", 0) - time.time())
    if wait > 0:
        time.sleep(wait)  # YouTube が言う間かくを守る
    p = {"liveChatId": s["chat_id"], "part": "snippet,authorDetails", "maxResults": 200}
    if s.get("page"):
        p["pageToken"] = s["page"]
    r = call("GET", "liveChat/messages", p)
    s["page"] = r.get("nextPageToken")
    s["next_ok"] = time.time() + r.get("pollingIntervalMillis", 10000) / 1000
    first = s.get("seen", 0) == 0 and not p.get("pageToken")
    s["seen"] = s.get("seen", 0) + len(r.get("items", []))
    save_state(s)
    for it in r.get("items", []):
        sn, au = it["snippet"], it["authorDetails"]
        if sn.get("displayMessage", "").startswith(PREFIX.strip()):
            continue  # 係自身の返事は読まない
        print(json.dumps({"id": it["id"], "at": sn.get("publishedAt"), "name": au.get("displayName"),
                          "owner": au.get("isChatOwner", False), "mod": au.get("isChatModerator", False),
                          "text": sn.get("displayMessage", ""), "old": first}, ensure_ascii=False))


THINKING = "考え中…"


def think():
    """返事を考えている間の印。YouTube のチャットは書き直せないので、出しておいて、返事を書いたら消す (delete は 50 単位)"""
    s = load_state()
    if s.get("thinking_id"):
        return  # もう出ている
    if os.environ.get("LIVE_CHAT_FAKE"):
        s["thinking_id"] = "fake"
        save_state(s)
        print(json.dumps({"dry_run": True, "text": PREFIX + THINKING}, ensure_ascii=False))
        return
    r = call("POST", "liveChat/messages", {"part": "snippet"},
             {"snippet": {"liveChatId": s["chat_id"], "type": "textMessageEvent", "textMessageDetails": {"messageText": PREFIX + THINKING}}})
    s["thinking_id"] = r.get("id")
    save_state(s)
    print(json.dumps({"thinking": True, "id": s["thinking_id"]}, ensure_ascii=False))


def clear_thinking():
    s = load_state()
    tid = s.pop("thinking_id", None)
    save_state(s)
    if tid and tid != "fake" and not os.environ.get("LIVE_CHAT_FAKE"):
        call("DELETE", "liveChat/messages", {"id": tid})


def post(text, dry=False):
    text = text.strip()
    if not text.startswith(PREFIX.strip()):
        text = PREFIX + text
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN - 1] + "…"
    s = load_state()
    if dry or os.environ.get("LIVE_CHAT_FAKE"):
        print(json.dumps({"dry_run": True, "text": text, "len": len(text)}, ensure_ascii=False))
        return
    if not s.get("chat_id"):
        sys.exit("先に find でチャットの ID を探す")
    call("POST", "liveChat/messages", {"part": "snippet"},
         {"snippet": {"liveChatId": s["chat_id"], "type": "textMessageEvent", "textMessageDetails": {"messageText": text}}})
    s["posted"] = s.get("posted", 0) + 1
    save_state(s)
    print(json.dumps({"posted": s["posted"], "text": text}, ensure_ascii=False))


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd = a[0]
    if cmd == "find":
        find(a[a.index("--video") + 1] if "--video" in a else None)
    elif cmd == "read":
        read()
    elif cmd == "think":
        think()
    elif cmd == "post":
        post(a[1], dry="--dry-run" in a)
        if "--reply" in a and "--dry-run" not in a:
            clear_thinking()
    elif cmd == "status":
        s = load_state()
        s.pop("page", None)
        print(json.dumps(s, ensure_ascii=False, indent=1))
    else:
        sys.exit(f"知らないコマンド: {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
