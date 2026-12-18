#!/usr/bin/env python3
"""ラジオ工場の入り口（配る版）。Claude はこのファイルだけを呼ぶ。

置き場所：RADIO_HOME（ふつうは ~/ラジオ工場）
    番組.json   … 番組ごとの設定（init で見本を置く）
    .env        … Zoom の鍵（チャットに出さない）
    〇〇さん回/  … 1回ぶんのフォルダ（src/ に録音、企画案・台本・仕上がり）
    _作業/      … 音声を組み立てる途中のファイル

使い方：
    radio.py init                       はじめの1回：置き場所と見本を作る
    radio.py tools                      足りない道具（ffmpeg・文字起こし・VOICEVOX）を自動で入れる
    radio.py doctor                     道具がそろっているか確かめる
    radio.py guide open|now|todo|done …  ガイド画面（~/ラジオ工場/ガイド.html）を開く・いまの段階を見せる（guide.py）
    radio.py local list                 このパソコンに保存された Zoom の録画（~/Documents/Zoom）を新しい順に
    radio.py local get <番号> --to "〇〇さん回"   その録画の音声を回のフォルダへ
    radio.py add <音声か動画のファイル> --to "〇〇さん回"   どんな録音でも回のフォルダへ
    radio.py zoom check|list|get …      Zoom のクラウド録画（鍵がある人だけ。zoom_fetch.py と同じ引数）
    radio.py consent "〇〇さん回"        公開の了承の候補を拾う → 了承チェック.md
    radio.py transcribe "〇〇さん回"     文字起こし → cues_lib.tsv / cues_view.txt
    radio.py build "〇〇さん回/ep.py"    台本スクリプトから音声を作り、stand.fm 用 mp3 を回のフォルダに置く
    radio.py upload "〇〇さん回" --yes  できた番組を脳汁マーケ（研究所のサイト）に届ける。はじめての時は会員（LINE でログイン）とつなぐ
                                       （--yes は、本人が「サイトに載せてよい」と答えたときだけ付ける。公開は脳汁王子が聴いてから）
    radio.py upload --status            届けた番組の状態（承認待ち・公開中など）は会員ページで見る：https://noujiru-marketing.com/member/
"""
import datetime, glob, json, os, platform, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request, zipfile

WIN = os.name == "nt"
if WIN and not sys.flags.utf8_mode:  # Windows は文字コードが日本語の古い形（cp932）なので、UTF-8 でやり直す
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "templates")
HOME = os.path.abspath(os.path.expanduser(os.environ.get("RADIO_HOME") or "~/ラジオ工場"))
WORK = os.path.join(HOME, "_作業")
BIN = os.path.join(HOME, "bin")  # tools が入れる ffmpeg / ffprobe（brew が無い人向け）
os.environ["PATH"] = os.pathsep.join([BIN, "/opt/homebrew/bin", "/usr/local/bin", os.environ.get("PATH", "")])
ZOOM_LOCAL = os.path.expanduser(os.environ.get("ZOOM_LOCAL_DIR") or "~/Documents/Zoom")
ENV = dict(os.environ, RADIO_HOME=HOME, RADIO_WORK=WORK, PYTHONPATH=HERE, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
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
    print(f"✓ 置き場所：{HOME}\n  次：番組.json（5項目）を書く → radio.py tools（道具を自動で入れる）")


def doctor():
    ok = True
    def line(good, msg, fix=""):
        nonlocal ok
        ok &= good; print(("  ✓ " if good else "  ✗ ") + msg + ("" if good or not fix else f"\n      → {fix}"))
    line(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "Python 3.9 以上を入れてください")
    line(bool(shutil.which("ffmpeg")), "ffmpeg（音の編集）", "radio.py tools")
    line(_has_whisper(), "文字起こしの道具（" + _whisper_pkg() + "）", "radio.py tools")
    try:
        urllib.request.urlopen("http://127.0.0.1:50021/version", timeout=3).read()
        line(True, "VOICEVOX（ナレーションの声）")
    except Exception:
        line(False, "VOICEVOX が起動していない", "radio.py tools（入っていなければ入れて、起動する）")
    conf = os.path.join(HOME, "番組.json")
    line(os.path.exists(conf), f"番組.json（{conf}）", "radio.py init")
    if os.path.exists(conf):
        try:
            c = json.load(open(conf, encoding="utf-8"))
            line(True, "番組.json の書き方")
        except ValueError as e:
            c = {}; line(False, f"番組.json の書き方がこわれている（{e}）", "「,」や「\"」が消えていないか見る")
        line(c.get("番組名") not in (None, "", "〇〇ラジオ"), f"番組名：{c.get('番組名')}", "番組.json の 番組名 を書き換える")
        line(c.get("プレゼントのURL", "").startswith("http") and c.get("プレゼントのURL") != "https://",
             "プレゼントのURL", "番組.json の プレゼントのURL を書き換える")
    env = os.path.join(HOME, ".env")
    keys = {}
    if os.path.exists(env):
        for l in open(env, encoding="utf-8"):
            if "=" in l and not l.strip().startswith("#"):
                k, v = l.split("=", 1); keys[k.strip()] = bool(v.strip())
    if all(keys.get(k) for k in ("ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET")):
        print("  ✓ Zoom のクラウド録画の鍵（中身は表示しない）")
    else:
        print(f"  ・ Zoom の鍵なし → このパソコンに保存した録画（{ZOOM_LOCAL}）か、録音ファイルを使います（これでOK）")
    print("✓ そろっています" if ok else "✗ 上の ✗ を直してから、もう一度 radio.py doctor")
    return 0 if ok else 1


def _say(m): print(m, flush=True)


def _dl(url, dst):
    _say(f"  ダウンロード中：{url.split('/')[-1]}")
    req = urllib.request.Request(url, headers={"User-Agent": "radio-factory"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)


def _voicevox_up(wait=0):
    for i in range(max(1, wait)):
        try:
            urllib.request.urlopen("http://127.0.0.1:50021/version", timeout=3).read(); return True
        except Exception:
            if wait: __import__("time").sleep(1)
    return False


VV_WIN_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/AppData/Local"), "Programs")


def _voicevox_app():
    if WIN:
        cands = [os.path.join(VV_WIN_DIR, "VOICEVOX", "VOICEVOX.exe")]
    else:
        cands = [os.path.join(d, "VOICEVOX.app") for d in ("/Applications", os.path.expanduser("~/Applications"))]
    return next((p for p in cands if os.path.exists(p)), None)


def _whisper_pkg():
    """Apple シリコンの Mac は mlx-whisper（速い）、ほか（Windows など）は faster-whisper"""
    return "mlx-whisper" if platform.system() == "Darwin" and platform.machine() == "arm64" else "faster-whisper"


def _has_whisper():
    mod = _whisper_pkg().replace("-", "_")
    return subprocess.call([sys.executable, "-c", f"import {mod}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0


def ffprobe_cmd():
    """本物の ffprobe が無いとき（Windows・brew なしの Mac）は ffprobe_lite.py を使う"""
    p = shutil.which("ffprobe")
    if p and not WIN: return [p]
    if p and p.lower().endswith(".exe"): return [p]
    return [sys.executable, os.path.join(HERE, "ffprobe_lite.py")]


def _pip(pkg):
    """--user で入れる（仮想環境の中なら --user なし）。sudo は使わない"""
    user = [] if sys.prefix != getattr(sys, "base_prefix", sys.prefix) else ["--user"]
    return subprocess.call([sys.executable, "-m", "pip", "install", *user, "--quiet", "--disable-pip-version-check", pkg])


def _install_ffmpeg():
    _say("… ffmpeg を入れます（Python の公式パッケージ置き場 PyPI の imageio-ffmpeg から）")
    _pip("imageio-ffmpeg")
    exe = subprocess.check_output([sys.executable, "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"], text=True).strip()
    os.makedirs(BIN, exist_ok=True)
    if WIN:  # Windows はリンクに管理者の権限が要るので、コピーする
        shutil.copy(exe, os.path.join(BIN, "ffmpeg.exe"))
        _say("✓ ffmpeg を入れました" if shutil.which("ffmpeg") else "✗ ffmpeg を入れられませんでした"); return
    link = os.path.join(BIN, "ffmpeg")
    if os.path.lexists(link): os.remove(link)
    os.symlink(exe, link)
    if not shutil.which("ffprobe"):
        shutil.copy(os.path.join(HERE, "ffprobe_lite.py"), os.path.join(BIN, "ffprobe"))
        os.chmod(os.path.join(BIN, "ffprobe"), 0o755)
    _say("✓ ffmpeg を入れました" if shutil.which("ffmpeg") and shutil.which("ffprobe") else "✗ ffmpeg を入れられませんでした")


def _install_voicevox_win():
    """公式の GitHub リリースの Windows 版（CPU・エンジン同梱の zip）を %LOCALAPPDATA%\\Programs\\VOICEVOX に展開（管理者の権限は不要）"""
    _say("… VOICEVOX を入れます（公式の配布から。約2GBなので、しばらくかかります）")
    rel = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://api.github.com/repos/VOICEVOX/voicevox/releases/latest", headers={"User-Agent": "radio-factory"}), timeout=30))
    url = next(a["browser_download_url"] for a in rel["assets"] if re.match(r"^voicevox-windows-cpu-[\d.]+\.zip$", a["name"]))
    os.makedirs(VV_WIN_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        z = os.path.join(t, "voicevox.zip"); _dl(url, z)
        _say("… 展開しています")
        with zipfile.ZipFile(z) as zf:
            if not all(n.startswith("VOICEVOX/") for n in zf.namelist()): sys.exit("✗ VOICEVOX の配布の形が想定と違います")
            zf.extractall(VV_WIN_DIR)
    app = _voicevox_app()
    _say(f"✓ VOICEVOX を入れました（{app}）"); return app


def _install_voicevox_mac(arm):
    _say("… VOICEVOX を入れます（公式の配布から。約2GBなので、しばらくかかります）")
    rel = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://api.github.com/repos/VOICEVOX/voicevox/releases/latest", headers={"User-Agent": "radio-factory"}), timeout=30))
    want = re.compile(r"^VOICEVOX-CPU\.[\d.]+-" + ("arm64" if arm else "x64") + r"\.dmg$")
    url = next(a["browser_download_url"] for a in rel["assets"] if want.match(a["name"]))
    with tempfile.TemporaryDirectory() as t:
        dmg = os.path.join(t, "voicevox.dmg"); _dl(url, dmg)
        mnt = os.path.join(t, "mnt"); os.makedirs(mnt)
        subprocess.check_call(["hdiutil", "attach", "-nobrowse", "-quiet", "-mountpoint", mnt, dmg])
        try:
            os.makedirs(os.path.expanduser("~/Applications"), exist_ok=True)
            src = glob.glob(os.path.join(mnt, "*.app"))[0]
            app = os.path.expanduser("~/Applications/VOICEVOX.app")
            subprocess.check_call(["ditto", src, app])
        finally:
            subprocess.call(["hdiutil", "detach", "-quiet", mnt])
    _say(f"✓ VOICEVOX を入れました（{app}）"); return app


def _start_voicevox(app):
    if WIN:  # 画面を開いたまま、ラジオ工場とは別に動かしておく
        subprocess.Popen([app], cwd=os.path.dirname(app), close_fds=True,
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    else:
        subprocess.call(["open", "-g", app])


def tools():
    """足りない道具を入れる。sudo（パスワード）は使わない。入れる先：ffmpeg→~/ラジオ工場/bin、文字起こし→pip --user、VOICEVOX→~/Applications"""
    system = platform.system()
    if system not in ("Darwin", "Windows"): sys.exit("✗ いまは Mac と Windows だけです")
    arm = platform.machine().lower() in ("arm64", "aarch64")
    os.makedirs(BIN, exist_ok=True)
    # 1. ffmpeg（Mac で brew があればそれ。なければ PyPI の imageio-ffmpeg）
    if shutil.which("ffmpeg"):
        _say("✓ ffmpeg はもう入っています")
    elif shutil.which("brew"):
        _say("… ffmpeg を Homebrew で入れます"); subprocess.call(["brew", "install", "ffmpeg"])
    else:
        _install_ffmpeg()
    # 2. 文字起こし（Apple シリコンの Mac は mlx-whisper、Windows などは faster-whisper）
    if _has_whisper():
        _say("✓ 文字起こしの道具はもう入っています")
    else:
        _say(f"… 文字起こしの道具（{_whisper_pkg()}）を入れます（数分）")
        _pip(_whisper_pkg())
        _say("✓ 文字起こしの道具を入れました" if _has_whisper() else "✗ 文字起こしの道具を入れられませんでした")
    # 3. VOICEVOX（公式の GitHub リリースから、エンジン同梱の CPU 版）
    if _voicevox_up():
        _say("✓ VOICEVOX は起動しています")
    else:
        app = _voicevox_app() or (_install_voicevox_win() if WIN else _install_voicevox_mac(arm))
        _say("… VOICEVOX を起動します（はじめての起動は1〜2分かかります）")
        _start_voicevox(app)
        _say("✓ VOICEVOX が起動しました" if _voicevox_up(wait=180) else
             "✗ VOICEVOX が応答しません。開いた VOICEVOX の画面に「利用規約」などが出ていたら、確かめて進めてください")
    return doctor()


def _audio_into(src, name):
    """録音（m4a/mp4/mp3/wav など）を <回>/src/ に m4a で置く"""
    d = name if os.path.isabs(name) else os.path.join(HOME, name)
    os.makedirs(os.path.join(d, "src"), exist_ok=True)
    dst = os.path.join(d, "src", "recording.m4a")
    if src.lower().endswith(".m4a"): shutil.copy(src, dst)
    else: subprocess.check_call(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-c:a", "aac", "-b:a", "96k", dst])
    for v in glob.glob(os.path.join(os.path.dirname(os.path.abspath(src)), "*.vtt")):  # Zoom の文字起こし（あれば）
        shutil.copy(v, os.path.join(d, "src", os.path.basename(v))); _say(f"✓ 文字起こし（vtt）も取り込みました：{os.path.basename(v)}")
    dur = float(subprocess.check_output([*ffprobe_cmd(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst]))
    _say(f"✓ {os.path.basename(d)}/src/recording.m4a（{int(dur // 60)}分{int(dur % 60)}秒）")
    return d


def _local_list():
    """~/Documents/Zoom（Windows も「ドキュメント\\Zoom」）の録画フォルダ（新しい順）。音声だけのファイル（audio*.m4a）があればそれ、なければ mp4"""
    out = []
    for f in glob.glob(os.path.join(ZOOM_LOCAL, "*")):
        if not os.path.isdir(f): continue
        files = glob.glob(os.path.join(f, "*.m4a")) + glob.glob(os.path.join(f, "*.mp4"))
        if not files: continue
        # 音声だけの m4a（audio_only.m4a など）→ ほかの m4a → いちばん大きい mp4
        best = sorted(files, key=lambda x: (not x.endswith(".m4a"), "audio" not in os.path.basename(x).lower(), -os.path.getsize(x)))[0]
        out.append((os.path.getmtime(best), os.path.basename(f), best))
    return sorted(out, reverse=True)


def _done_path(): return os.path.join(HOME, ".取得済み.json")


def local(rest):
    sub = rest[0] if rest else "list"
    items = _local_list()
    done = json.load(open(_done_path(), encoding="utf-8")) if os.path.exists(_done_path()) else {}
    if sub == "list":
        if not items:
            _say(f"（{ZOOM_LOCAL} に録画がありません。Zoom で「レコーディング」→「このコンピューターにレコーディング」で録ってください）"); return 1
        for i, (t, name, p) in enumerate(items[:20], 1):
            mark = f"［取得済み：{done[p]}］" if p in done else ""
            _say(f"{i:>2}. {datetime.datetime.fromtimestamp(t):%Y-%m-%d %H:%M}  {name}  {mark}")
        return 0
    if sub == "get":
        n = int(rest[1]); to = rest[rest.index("--to") + 1]
        p = items[n - 1][2]; _audio_into(p, to)
        done[p] = to; json.dump(done, open(_done_path(), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 0
    sys.exit(__doc__)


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


NJ_API = (os.environ.get("NOUJIRU_API") or "https://noujiru-marketing.com").rstrip("/")


def _env_get(k):
    p = os.path.join(HOME, ".env")
    if not os.path.exists(p): return ""
    for l in open(p, encoding="utf-8"):
        if l.strip().startswith(k + "="): return l.split("=", 1)[1].strip()
    return ""


def _env_set(k, v):
    p = os.path.join(HOME, ".env")
    lines = [l for l in (open(p, encoding="utf-8").read().splitlines() if os.path.exists(p) else []) if not l.strip().startswith(k + "=")]
    lines.append(f"{k}={v}")
    open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    try: os.chmod(p, 0o600)
    except OSError: pass


def _nj(method, path, body=None, token=None, data=None, ctype=None):
    h = {"User-Agent": "radio-factory"}
    if token: h["Authorization"] = "Bearer " + token
    if body is not None: data = json.dumps(body).encode(); ctype = "application/json"
    if ctype: h["Content-Type"] = ctype
    req = urllib.request.Request(NJ_API + "/api/member/" + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {}


def _nj_connect():
    """会員とつなぐ：ブラウザで LINE ログイン →「つなぐ」。鍵はチャットに出さず、~/ラジオ工場/.env に置く"""
    st, j = _nj("POST", "device/start", {})
    if st != 200: sys.exit(f"✗ 脳汁マーケにつながりません（{st}）。少しおいて、もう一度")
    _say(f"… 脳汁マーケの会員とつなぎます。開いたページで LINE でログインして、番号「{j['code']}」が同じなら「つなぐ」を押してください")
    _say(f"   （ページが開かないとき：{j['url']}）")
    subprocess.call([sys.executable, os.path.join(HERE, "guide.py"), "todo", "connect", "脳汁マーケとつなぐ", f"開いたページで LINE でログイン → 番号「{j['code']}」を確かめて「つなぐ」"], env=ENV)
    try:
        if sys.platform == "darwin": subprocess.call(["open", j["url"]])
        elif WIN: os.startfile(j["url"])
        else: __import__("webbrowser").open(j["url"])
    except Exception: pass
    t0 = __import__("time").time()
    while __import__("time").time() - t0 < 900:
        __import__("time").sleep(3)
        st, r = _nj("POST", "device/poll", {"device": j["device"]})
        if r.get("status") == "ok":
            _env_set("NOUJIRU_TOKEN", r["token"]); _say("✓ 脳汁マーケの会員とつながりました"); return r["token"]
        if r.get("status") == "expired": break
    sys.exit("✗ つなぐ時間（15分）が過ぎました。もう一度 radio.py upload で")


def _standfm_text(d):
    """stand.fm下書き.md から、タイトル（番組名の前まで）と説明文を取る"""
    p = os.path.join(d, "stand.fm下書き.md")
    if not os.path.exists(p): return "", ""
    s = open(p, encoding="utf-8").read()
    t = re.search(r"\*\*タイトル\*\*\s*\n(.+)", s)
    title = t.group(1).split("｜")[0].strip() if t else ""
    m = re.search(r"\*\*説明文\*\*\s*\n([\s\S]*?)(?:\n#[^\n]*\s*$|$)", s.strip())
    desc = m.group(1).strip() if m else ""
    desc = re.sub(r"\n#\S.*$", "", desc).strip()
    desc = desc.split("━━━")[0].strip()  # もくじ・ポイント・応援表記は stand.fm 用。サイトの説明は本文と案内まで
    return title, desc


def upload(rest):
    if not rest or rest[0].startswith("-"): sys.exit(__doc__)
    d = ep_dir(rest[0]); stem = os.path.basename(d)
    if "--yes" not in rest:
        sys.exit("✗ 先に本人に聞いてください：「この番組を、脳汁マーケティング研究所のサイトに載せてよいですか？（脳汁王子が聴いてから公開されます）」。"
                 "はいなら radio.py upload \"" + stem + "\" --yes")
    opt = lambda k: rest[rest.index(k) + 1] if k in rest and rest.index(k) + 1 < len(rest) else ""
    audio = next((p for p in [os.path.join(d, stem + "_standfm.mp3"), *sorted(glob.glob(os.path.join(d, "*_standfm.mp3"))), os.path.join(d, stem + "_仕上がり.m4a")] if os.path.exists(p)), None)
    if not audio: sys.exit("✗ 仕上がりの音声がありません。先に radio.py build")
    title, desc = _standfm_text(d)
    title = opt("--title") or title or stem
    desc = opt("--desc") or desc
    show = {}
    try: show = json.load(open(os.path.join(HOME, "番組.json"), encoding="utf-8"))
    except Exception: pass
    token = _env_get("NOUJIRU_TOKEN") or _nj_connect()
    st, me = _nj("GET", "upload/me", token=token)
    if st == 401: token = _nj_connect(); st, me = _nj("GET", "upload/me", token=token)
    size = os.path.getsize(audio)
    try: secs = float(subprocess.check_output([*ffprobe_cmd(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio]).strip())
    except Exception: secs = 0
    st, j = _nj("POST", "upload/start", {"title": title, "desc": desc, "show": show.get("番組名", ""), "call": show.get("あなたの呼び方", ""),
                                         "seconds": secs, "bytes": size, "type": "audio/mp4" if audio.endswith(".m4a") else "audio/mpeg", "consent": True,
                                         "consentText": "本人が Claude の確認に「はい」と答えた（ラジオ工場 radio.py upload --yes）"}, token=token)
    if st != 200: sys.exit(f"✗ 受け付けてもらえませんでした：{j.get('error', st)}")
    _say(f"… 脳汁マーケに送っています（{size // 1048576 + 1}MB）")
    with open(audio, "rb") as f:
        for n in range(j["parts"]):
            for tries in range(3):
                f.seek(n * j["chunk"]); buf = f.read(j["chunk"])
                s2, r = _nj("PUT", f"upload/{j['id']}/{n}", token=token, data=buf, ctype="application/octet-stream")
                if s2 == 200: break
            else: sys.exit(f"✗ 送れませんでした：{r.get('error', s2)}")
            _say(f"  {n + 1}/{j['parts']}")
    st, r = _nj("POST", f"upload/{j['id']}/done", {}, token=token)
    if st != 200: sys.exit(f"✗ 送り終わりを受け付けてもらえませんでした：{r.get('error', st)}")
    _say(f"✓ 届けました（{j['id']}「{title}」）。脳汁王子が聴いてから、研究所のサイトに公開されます。状態は会員ページで：{NJ_API}/member/")
    return 0


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    if cmd == "init": return init()
    if cmd == "doctor": return doctor()
    if cmd == "tools": return tools()
    if cmd == "guide": return run("guide.py", *rest)
    if cmd == "local": return local(rest)
    if cmd == "add": return 0 if _audio_into(os.path.expanduser(rest[0]), rest[rest.index("--to") + 1]) else 1
    if cmd == "zoom": return run("zoom_fetch.py", *rest)
    if cmd == "consent": return run("consent_scan.py", ep_dir(rest[0]))
    if cmd == "transcribe": return transcribe(rest[0])
    if cmd == "build": return build(rest[0])
    if cmd == "upload": return upload(rest)
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
