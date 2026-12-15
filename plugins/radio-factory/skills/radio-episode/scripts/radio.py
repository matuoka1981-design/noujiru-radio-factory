#!/usr/bin/env python3
"""ラジオ工場の入り口（配る版）。Claude はこのファイルだけを呼ぶ。

置き場所：RADIO_HOME（ふつうは ~/ラジオ工場）
    番組.json   … 番組ごとの設定（init で見本を置く）
    .env        … Zoom の鍵（チャットに出さない）
    〇〇さん回/  … 1回ぶんのフォルダ（src/ に録音、企画案・台本・仕上がり）
    _作業/      … 音声を組み立てる途中のファイル

使い方：
    radio.py init                       はじめの1回：置き場所と見本を作る
    radio.py doctor                     道具がそろっているか確かめる
    radio.py zoom check|list|get …      Zoom の録画（zoom_fetch.py と同じ引数）
    radio.py consent "〇〇さん回"        公開の了承の候補を拾う → 了承チェック.md
    radio.py transcribe "〇〇さん回"     文字起こし → cues_lib.tsv / cues_view.txt
    radio.py build "〇〇さん回/ep.py"    台本スクリプトから音声を作り、stand.fm 用 mp3 を回のフォルダに置く
"""
import glob, json, os, shutil, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "templates")
HOME = os.path.abspath(os.path.expanduser(os.environ.get("RADIO_HOME") or "~/ラジオ工場"))
WORK = os.path.join(HOME, "_作業")
ENV = dict(os.environ, RADIO_HOME=HOME, RADIO_WORK=WORK, PYTHONPATH=HERE)
ENV.setdefault("RADIO_SHOW", os.path.join(HOME, "番組.json"))


def run(script, *args):
    return subprocess.call([sys.executable, os.path.join(HERE, script), *args], env=ENV, cwd=HOME)


def ep_dir(name):
    d = name if os.path.isabs(name) else os.path.join(HOME, name)
    if not os.path.isdir(d): sys.exit(f"✗ フォルダがありません：{d}")
    return d


def init():
    os.makedirs(WORK, exist_ok=True)
    for src, dst in [("番組.json", "番組.json"), ("env.example", ".env"), ("はじめに_Zoomの鍵.md", "はじめに_Zoomの鍵.md"),
                     ("ep_見本.py", "ep_見本.py")]:
        p = os.path.join(HOME, dst)
        if os.path.exists(p): print(f"  = {dst}（もうあります。上書きしない）")
        else: shutil.copy(os.path.join(TPL, src), p); print(f"  + {dst}")
    print(f"✓ 置き場所：{HOME}\n  次：番組.json の番組名・CM・誘導先を書き換える → .env に Zoom の鍵（はじめに_Zoomの鍵.md）→ radio.py doctor")


def doctor():
    ok = True
    def line(good, msg, fix=""):
        nonlocal ok
        ok &= good; print(("  ✓ " if good else "  ✗ ") + msg + ("" if good or not fix else f"\n      → {fix}"))
    line(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "Python 3.9 以上を入れてください")
    line(bool(shutil.which("ffmpeg")) and bool(shutil.which("ffprobe")), "ffmpeg / ffprobe", "brew install ffmpeg")
    has_whisper = subprocess.call([sys.executable, "-c", "import mlx_whisper"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0
    line(has_whisper, "mlx_whisper（文字起こし。Apple シリコンの Mac）", f"{sys.executable} -m pip install mlx-whisper")
    try:
        urllib.request.urlopen("http://127.0.0.1:50021/version", timeout=3).read()
        line(True, "VOICEVOX（ナレーションの声）")
    except Exception:
        line(False, "VOICEVOX が起動していない", "https://voicevox.hiroshiba.jp/ から入れて、アプリを起動しておく")
    conf = os.path.join(HOME, "番組.json")
    line(os.path.exists(conf), f"番組.json（{conf}）", "radio.py init")
    if os.path.exists(conf):
        c = json.load(open(conf, encoding="utf-8"))
        line(c.get("show", {}).get("name") not in (None, "", "テストラジオ", "〇〇ラジオ"), "番組名が自分の番組になっている", "番組.json の show.name を書き換える")
        line("脳汁マーケティング研究所が応援" in c.get("cm", {}).get("open", "").replace("、", ""), "冒頭CMに「脳汁マーケティング研究所が応援しています」",
             "番組.json の cm.open を見本どおりに戻す（配る版の決まり）")
        line(bool(c.get("credit", {}).get("url")), "stand.fm 説明文の応援表記と URL（credit）", "番組.json の credit を見本どおりに戻す")
    env = os.path.join(HOME, ".env")
    keys = {}
    if os.path.exists(env):
        for l in open(env, encoding="utf-8"):
            if "=" in l and not l.strip().startswith("#"):
                k, v = l.split("=", 1); keys[k.strip()] = bool(v.strip())
    line(all(keys.get(k) for k in ("ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET")),
         "Zoom の鍵（中身は表示しない）", "はじめに_Zoomの鍵.md の手順で .env に入れる")
    print("✓ そろっています" if ok else "✗ 上の ✗ を直してから、もう一度 radio.py doctor")
    return 0 if ok else 1


def transcribe(name):
    d = ep_dir(name)
    return run("transcribe_w.py", d) or run("make_cues.py", d)


def build(script):
    p = script if os.path.isabs(script) else os.path.join(HOME, script)
    before = set(glob.glob(os.path.join(WORK, "*_drama.m4a")))
    t0 = max([os.path.getmtime(x) for x in before] or [0])
    rc = subprocess.call([sys.executable, p], env=ENV, cwd=os.path.dirname(p))
    if rc: return rc
    outs = sorted(glob.glob(os.path.join(WORK, "*_drama.m4a")), key=os.path.getmtime)
    if not outs or os.path.getmtime(outs[-1]) < t0: sys.exit("✗ 仕上がりの音声が見つかりません")
    m4a = outs[-1]; d = os.path.dirname(p); stem = os.path.basename(d)
    shutil.copy(m4a, os.path.join(d, stem + "_仕上がり.m4a"))
    mp3 = os.path.join(d, stem + "_standfm.mp3")
    subprocess.check_call(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", m4a, "-ac", "1", "-b:a", "64k", mp3])
    print(f"✓ 仕上がり：{stem}_仕上がり.m4a ／ stand.fm 用：{stem}_standfm.mp3（{os.path.getsize(mp3) // 1024} KB）")
    return 0


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    if cmd == "init": return init()
    if cmd == "doctor": return doctor()
    if cmd == "zoom": return run("zoom_fetch.py", *rest)
    if cmd == "consent": return run("consent_scan.py", ep_dir(rest[0]))
    if cmd == "transcribe": return transcribe(rest[0])
    if cmd == "build": return build(rest[0])
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
