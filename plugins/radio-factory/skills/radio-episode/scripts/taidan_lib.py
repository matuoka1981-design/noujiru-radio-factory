"""対談の切り抜き形式（ラジオ工場 第2段階・配る版の既定。2026-12-15 本人「Interview clips」で決定）。
番組ごとの値は 番組設定/*.json（RADIO_SHOW）から。AIボイス・配れない素材がなくても作れる：
  ナレ＝VOICEVOX（voice.narrator_voicevox）／ジングル・BGM は設定に無ければ既定のジングル・BGMなし／効果音は ffmpeg で作るものだけ。
並び：（どぱぁ）→ 冒頭CM → フック（ゲストの声）→ ジングル → タイトル → 章（問いのナレ → ゲストの声 → ポイント）… → 締め → ラストCM → 締めジングル →（じゅわぁ）
台本の書き方は jiken_lib と同じ：("REC","12-15 18") ゲストの声／("ナレ","…")／("RAW",(秒,秒))／("S",0.5)。ゲストが言っていないことを、ゲストの声で作らない。
使い方：import taidan_lib as D; D.setup(名前, 音声, cues) → D.cm() → D.hook(...) → D.opening(...) → D.chapter(...) → D.point(...) → D.ending(...) → D.build(回のフォルダ, タイトル)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import jiken_lib as J
import show

def setup(name, src, cues, read=()):
    J.setup("taidan_" + name, src, cues, read)  # 出力は 編集スクリプト/jiken_taidan_<名前>_drama.m4a
    J.NAME = "taidan_" + name

def cm():
    if show.get("audio.intro_sfx"): J.T.append(J.L.dopa()); J.S(0.15); J.SCRIPT.append("［オープニングの効果音］")
    J.na(show.get("cm.open")); J.S(0.5)

def hook(*items):
    """冒頭フック：ゲストのいちばん強い言葉を、3つまで畳みかける"""
    J.chap("オープニング"); J.seq(*items, gap=0.35)

def opening(title, guest_line):
    J.S(0.4); J.T.append(J.L.jingle_open); J.SCRIPT.append("［ジングル］")
    if show.path("audio.bgm"): J.bgm("HOUSE")
    J.S(0.3); J.na(f"{show.get('show.name')}。{title}", guest_line); J.S(0.4)

def chapter(label, question, *items):
    """章：チャイム → 「あなたにも〜ありませんか」の問い → ゲストの声"""
    J.chap(label); J.S(0.3); J.T.append(J.L.chime); J.S(0.15); J.na(question); J.S(0.35); J.seq(*items)

def point(term, line):
    """ポイント：効果音 →（番組のポイント名）→ ナレがひとことでまとめる"""
    J.chap(f"{show.get('point.name', 'ポイント')}：{term}")
    J.S(0.15); J.T.append(J.L.stinger()); J.S(0.2); J.SCRIPT.append(f"［{show.get('point.name', 'ポイント')}］")
    J.na(line); J.S(0.4)

def ending(points, guest_line, question):
    J.chap("エンディング"); J.S(0.4); J.T.append(J.L.chime); J.S(0.2)
    J.na("今日のポイント。" + "".join(f"{n}。{c}" for n, c in zip(["ひとつ", "ふたつ", "みっつ", "よっつ", "いつつ"], points)), guest_line)
    J.S(0.4); J.na(f"今日の問い。{question}", show.get("drama.comment", "コメント欄に、ひとことどうぞ。")); J.S(0.4)
    if show.get("cm.close"): J.na(show.get("cm.close")); J.S(0.4)
    J.na(show.get("drama.close") or f"{show.get('show.name')}。また次回。"); J.S(0.6)
    J.bgm("OFF"); J.T.append(J.L.jingle_end); J.S(0.3)
    if show.get("audio.outro_sfx"): J.T.append(J.L.juwa())
    J.S(1.0); J.SCRIPT.append("［締めジングル］")

POINTS = []

def voicevox_credit():
    """VOICEVOX の各キャラクターの規約どおり「VOICEVOX:名前」を説明文に入れる（ナレとポイントの声）"""
    import urllib.request
    ids = {show.get("voice.narrator_voicevox"), show.get("voice.point_voicevox")} - {None}
    try:
        sp = json.load(urllib.request.urlopen("http://localhost:50021/speakers", timeout=5))
    except Exception:
        print("⚠ VOICEVOX につながらないので、説明文に「VOICEVOX:声の名前」を手で足してください"); return []
    names = []
    for s in sp:
        if any(st["id"] in ids for st in s["styles"]) and f"VOICEVOX:{s['name']}" not in names:
            names.append(f"VOICEVOX:{s['name']}")
    return names
def build(epdir, title):
    J.build(epdir, title, kind="対談版")

def standfm(epdir, title, lead, points, tags):
    """stand.fm の説明文の下書き（本人がそのまま貼れる形）。応援の表記と URL は番組設定の credit から必ず入れる"""
    ch = json.load(open(os.path.join(epdir, "chapters_対談版.json"), encoding="utf-8"))["chapters"]
    mmss = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
    pn = show.get("point.name", "ポイント")
    lines = [f"# stand.fm 下書き：{title}", "", "**タイトル**", f"{title}｜{show.get('show.name')}", "", "**説明文**", lead, ""]
    if show.get("cm.cta_url"): lines += ["🎁 無料のプレゼント", show.get("cm.cta_url"), ""]
    lines += ["━━━━━━━━", "◻︎ もくじ"] + [f"{mmss(t)} {lab}" for t, lab in ch if not lab.startswith(pn)]
    lines += ["", "━━━━━━━━", f"◻︎ {pn}"] + [f"・{p}" for p in points]
    if show.get("credit.text"): lines += ["", "━━━━━━━━", show.get("credit.text")] + ([show.get("credit.url")] if show.get("credit.url") else [])
    vv = voicevox_credit()
    if vv: lines += ["", "音声：" + "、".join(vv)]
    lines += ["", " ".join("#" + t for t in tags)]
    out = os.path.join(epdir, "stand.fm下書き.md"); open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("stand.fm 下書き ->", out)
