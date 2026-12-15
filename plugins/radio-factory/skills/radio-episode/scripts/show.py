"""番組設定（ラジオ工場 第2段階）。番組ごとに違う部分を JSON 1枚から読む。
RADIO_SHOW=設定ファイルのパス（無ければ ラジオ工場/番組設定/脳汁ドパーラジオ.json）。
使い方：import show; show.get("cm.open") / show.path("audio.bgm")
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.expanduser(os.environ.get("RADIO_SHOW")
    or (os.path.join(os.path.expanduser(os.environ["RADIO_HOME"]), "番組.json") if os.environ.get("RADIO_HOME") else "")
    or os.path.join(HERE, "..", "ラジオ工場", "番組設定", "脳汁ドパーラジオ.json"))
CONF = json.load(open(FILE, encoding="utf-8"))

# ---- 配る版：使う人の 番組.json は日本語の5項目だけ。既定.json（決まりごと込み）にかぶせる ----
def _voicevox_id(name, default=2):
    if isinstance(name, int): return name
    if str(name).isdigit(): return int(name)
    try:
        import urllib.request
        for sp in json.load(urllib.request.urlopen("http://127.0.0.1:50021/speakers", timeout=3)):
            if sp["name"] == name: return sp["styles"][0]["id"]
    except Exception:
        pass
    return default

if "番組名" in CONF:
    simple = CONF
    CONF = json.load(open(os.path.join(HERE, "既定.json"), encoding="utf-8"))
    name = simple.get("番組名") or "ラジオ"
    CONF["show"]["name"] = name
    CONF["show"]["host"] = simple.get("あなたの呼び方", "")
    CONF["cm"]["cta_url"] = simple.get("プレゼントのURL", "")
    CONF["cm"]["close"] = simple.get("プレゼントの案内") or CONF["cm"]["close"]
    CONF["drama"]["close"] = f"{name}。また次回。"
    CONF["voice"]["narrator_voicevox"] = _voicevox_id(simple.get("ナレーションの声", 2))
    CONF["audio"]["jingle_open"] = simple.get("ジングル（冒頭）", "")
    CONF["audio"]["jingle_end"] = simple.get("ジングル（締め）", "")
    CONF["audio"]["bgm"] = simple.get("BGM", "")

def get(key, default=None):
    v = CONF
    for k in key.split("."):
        if not isinstance(v, dict) or k not in v: return default
        v = v[k]
    return v

def path(key, default=None):
    """ファイルの場所。~ はホーム、相対パスは設定ファイルの場所から。空・未設定は None。"""
    v = get(key, default)
    if not v: return None
    v = os.path.expanduser(v)
    return v if os.path.isabs(v) else os.path.normpath(os.path.join(os.path.dirname(FILE), v))
