#!/usr/bin/env python3
"""Zoom クラウド録画を取ってくる（Server-to-Server OAuth アプリ）。

鍵は $RADIO_HOME/.env（ふつうは ~/ラジオ工場/.env）に入れる（Git には入らない）。チャットには出さない。
    ZOOM_ACCOUNT_ID=...
    ZOOM_CLIENT_ID=...
    ZOOM_CLIENT_SECRET=...
    ZOOM_USER=            # 空でよい。Zoomのログインメールを入れると、そのユーザーの録画を見る

使い方（radio.py から呼ぶ）:
    radio.py zoom check / radio.py zoom list [--days 30] / radio.py zoom get 1 --to "〇〇さん回" [--video]

保存するもの：音声 m4a・文字起こし vtt（あれば）・zoom_meta.json。
ファイル名は今までの回と同じ GMTyyyymmdd-hhmmss_Recording.m4a / .transcript.vtt。
"""
import argparse, base64, datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request

ROOT = os.path.expanduser(os.environ.get("RADIO_HOME") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # 配る版は RADIO_HOME（例 ~/ラジオ工場）
ROOT = os.path.abspath(ROOT)
API = os.environ.get("ZOOM_API_BASE", "https://api.zoom.us/v2")
OAUTH = os.environ.get("ZOOM_OAUTH_URL", "https://zoom.us/oauth/token")
CACHE = os.path.join(ROOT, ".zoom_list.json") if os.environ.get("RADIO_HOME") else os.path.join(ROOT, "ラジオ工場", ".zoom_list.json")  # 直前の list の結果（番号で get するため）


def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    miss = [k for k in ("ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET") if not os.environ.get(k)]
    if miss:
        sys.exit(f"✗ .env に {', '.join(miss)} がありません（{p}）。手順：はじめに_Zoomの鍵.md")


def _req(url, data=None, headers=None, method=None):
    r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=60) as res:
            return json.loads(res.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"HTTP {e.code} {url.split('?')[0]} : {body}") from None


_TOKEN = None
def token():
    global _TOKEN
    if _TOKEN:
        return _TOKEN
    basic = base64.b64encode(f"{os.environ['ZOOM_CLIENT_ID']}:{os.environ['ZOOM_CLIENT_SECRET']}".encode()).decode()
    q = urllib.parse.urlencode({"grant_type": "account_credentials", "account_id": os.environ["ZOOM_ACCOUNT_ID"]})
    j = _req(f"{OAUTH}?{q}", data=b"", headers={"Authorization": f"Basic {basic}"}, method="POST")
    _TOKEN = j["access_token"]
    return _TOKEN


def api(path, **params):
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    return _req(f"{API}{path}{q}", headers={"Authorization": f"Bearer {token()}"})


def user_id():
    u = os.environ.get("ZOOM_USER", "").strip()
    if u:
        return u
    try:
        return api("/users/me")["id"]
    except RuntimeError:
        users = api("/users", status="active", page_size=30).get("users", [])
        if len(users) == 1:
            return users[0]["id"]
        sys.exit("✗ ユーザーが決められません。.env の ZOOM_USER= に Zoom のログインメールを入れてください。")


def recordings(days):
    uid = user_id()
    today = dt.date.today()
    out, end = [], today
    start_limit = today - dt.timedelta(days=days)
    while end > start_limit:  # Zoom は1回30日まで
        frm = max(start_limit, end - dt.timedelta(days=30))
        tok = ""
        while True:
            j = api(f"/users/{urllib.parse.quote(uid)}/recordings", **{"from": frm.isoformat(), "to": end.isoformat(),
                                                                         "page_size": 300, "next_page_token": tok})
            out += j.get("meetings", [])
            tok = j.get("next_page_token") or ""
            if not tok:
                break
        end = frm - dt.timedelta(days=1)
    seen, uniq = set(), []
    for m in sorted(out, key=lambda m: m.get("start_time", ""), reverse=True):
        if m["uuid"] not in seen:
            seen.add(m["uuid"]); uniq.append(m)
    return uniq


def jst(iso):
    t = dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    return t.astimezone(dt.timezone(dt.timedelta(hours=9)))


def kinds(m):
    ks = {f.get("file_type") for f in m.get("recording_files", [])}
    return " ".join(k for k, lab in (("M4A", "音声"), ("TRANSCRIPT", "文字"), ("MP4", "動画")) if k in ks) or "-"


def cmd_check(a):
    load_env(); token()
    uid = user_id()
    print("✓ 鍵は通りました。録画を見るユーザー：", uid if "@" in uid else "（アカウントの持ち主）")


def cmd_list(a):
    load_env()
    ms = recordings(a.days)
    json.dump(ms, open(CACHE, "w"), ensure_ascii=False)
    if not ms:
        print(f"直近{a.days}日のクラウド録画はありません。--days 90 のように広げられます。"); return
    have = fetched()
    for i, m in enumerate(ms, 1):
        where = have.get(stem_of(m))
        tag = f"  ← 取得済み：{where}" if where else ""
        if not where and os.path.isdir(os.path.join(ROOT, m.get("topic", "").strip() + "回", "src")):
            tag = f"  ← たぶん取得済み：{m['topic'].strip()}回"  # 昔の回は src/recording.m4a という名前
        print(f"{i:>3}. {jst(m['start_time']):%Y-%m-%d %H:%M}  {m.get('duration', 0):>4}分  [{kinds(m)}]  {m.get('topic', '')}{tag}")


def _stem(iso):
    return "GMT" + dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y%m%d-%H%M%S") + "_Recording"


def stem_of(m):
    """Zoom のファイル名と同じ。会議の開始ではなく、録音の開始（recording_start）の時刻"""
    fs = [f for f in m.get("recording_files", []) if f.get("recording_start")]
    fs.sort(key=lambda f: (f.get("file_type") != "M4A", f["recording_start"]))
    return _stem(fs[0]["recording_start"] if fs else m["start_time"])


def fetched():
    """どの録画がもうどの回のフォルダにあるか（ファイル名の GMT… で見る）"""
    out = {}
    for d in os.listdir(ROOT):
        src = os.path.join(ROOT, d, "src")
        if os.path.isdir(src):
            for f in os.listdir(src):
                if f.startswith("GMT") and f.endswith(".m4a"):
                    out[f[:-4]] = d
    return out


def pick(sel):
    if not os.path.exists(CACHE):
        sys.exit("✗ 先に list を実行してください。")
    ms = json.load(open(CACHE))
    if sel.isdigit():
        i = int(sel)
        if not 1 <= i <= len(ms):
            sys.exit(f"✗ 番号は 1〜{len(ms)}")
        return ms[i - 1]
    hit = [m for m in ms if m["uuid"] == sel or sel in m.get("topic", "")]
    if len(hit) != 1:
        sys.exit(f"✗ 「{sel}」に当てはまる録画が {len(hit)} 本あります。番号で指定してください。")
    return hit[0]


def download(url, dst):
    tmp = dst + ".part"
    sep = "&" if "?" in url else "?"
    # Zoom の download_url は別ホストへ転送されることがあるので、トークンはクエリでも渡す
    req = urllib.request.Request(f"{url}{sep}access_token={token()}")
    with urllib.request.urlopen(req, timeout=600) as res, open(tmp, "wb") as f:
        total = int(res.headers.get("Content-Length") or 0); got = 0
        while True:
            b = res.read(1 << 20)
            if not b:
                break
            f.write(b); got += len(b)
            if total:
                print(f"\r  {os.path.basename(dst)} {got * 100 // total}%", end="", flush=True)
    os.replace(tmp, dst)
    print(f"\r  ✓ {os.path.basename(dst)} ({got / 1e6:.1f}MB)")


def cmd_get(a):
    load_env()
    m = pick(a.sel)
    folder = a.to if os.path.isabs(a.to) else os.path.join(ROOT, a.to)
    src = os.path.join(folder, "src"); os.makedirs(src, exist_ok=True)
    os.makedirs(os.path.join(folder, "w"), exist_ok=True)
    want = {"M4A": ".m4a", "TRANSCRIPT": ".transcript.vtt"}
    if a.video:
        want["MP4"] = ".mp4"
    done = {}
    # 途中で録画を止めて再開した回は、音声が2本以上になる。録音の開始時刻ごとに別の名前で全部取る
    for f in sorted(m.get("recording_files", []), key=lambda f: f.get("recording_start", "")):
        ext = want.get(f.get("file_type"))
        if not ext or f.get("status", "completed") != "completed":
            continue
        stem = _stem(f["recording_start"]) if f.get("recording_start") else stem_of(m)
        dst = os.path.join(src, stem + ext)
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            print(f"  = {os.path.basename(dst)}（もうあります）")
        else:
            download(f["download_url"], dst)
        done.setdefault(f["file_type"], []).append(dst)
    if len(done.get("M4A", [])) > 1:
        print(f"⚠ 録画が {len(done['M4A'])} 本に分かれています（途中で止めて再開）。編集ではつないで使う。")
    if "M4A" not in done:
        print("⚠ 音声（m4a）がありません。Zoom の設定「クラウド記録 → 音声のみのファイル」をオンにしてください。")
    if "TRANSCRIPT" not in done:
        print("⚠ 文字起こし（vtt）がありません。Zoom の設定「音声トランスクリプト」をオンにすると次から付きます。"
              "今回は transcribe_w.py で起こせます。")
    meta = {k: m.get(k) for k in ("uuid", "id", "topic", "start_time", "duration")}
    meta.update(start_jst=f"{jst(m['start_time']):%Y-%m-%d %H:%M}", files={k: [os.path.basename(x) for x in v] for k, v in done.items()},
                fetched_at=dt.datetime.now().isoformat(timespec="seconds"))
    json.dump(meta, open(os.path.join(src, "zoom_meta.json"), "w"), ensure_ascii=False, indent=1)
    print(f"✓ 保存先：{os.path.relpath(src, ROOT)}  ／ 次：consent_scan.py \"{os.path.relpath(folder, ROOT)}\"")


def main():
    p = argparse.ArgumentParser(description="Zoom クラウド録画を取ってくる")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("check").set_defaults(fn=cmd_check)
    l = s.add_parser("list"); l.add_argument("--days", type=int, default=30); l.set_defaults(fn=cmd_list)
    g = s.add_parser("get"); g.add_argument("sel", help="list の番号・会議名の一部・uuid")
    g.add_argument("--to", required=True, help="保存する回のフォルダ（例：〇〇さん回）")
    g.add_argument("--video", action="store_true"); g.set_defaults(fn=cmd_get)
    a = p.parse_args()
    try:
        a.fn(a)
    except RuntimeError as e:
        msg = str(e)
        if "4711" in msg or "scope" in msg.lower():
            msg += "\n→ Zoom アプリの Scopes に録画の読み取りが足りません（はじめに_Zoomの鍵.md の3）。"
        elif "HTTP 400" in msg and "oauth" in msg:
            msg += "\n→ 鍵の組み合わせが違うか、アプリが Activate されていません。"
        sys.exit("✗ " + msg)


if __name__ == "__main__":
    main()
