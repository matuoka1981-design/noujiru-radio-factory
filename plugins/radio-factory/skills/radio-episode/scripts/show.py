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
