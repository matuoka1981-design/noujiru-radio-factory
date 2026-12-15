"""ゲスト回を「マーケ探偵」と同じラジオドラマにするための道具（2026-12-14 本人「RADIOドラマのようにしたいんだよ、脳汁探偵のような」）。
探偵事務所に依頼人（ゲスト）が来る → 助手タカノのニセの手がかり → 「犯人が、分かりました」→ 一枚の絵 → 脳汁ポイント → 次の朝 → 宿題 → 締め。
声：王子＝Fish Audio 脳汁王子（1.4倍）／タカノ＝Fish「活力ある青年」（1.3倍）／ナレ＝VOICEVOX 青山龍星（1.4倍）。
ゲストの言葉は録音の本人の声だけを使う（rec）。本人が言っていないセリフを、ゲストの声で作らない。
王子の録音の声も rec で使える（「証言」）。台本の王子（Fish）は、探偵としての地の語り・問いかけ・謎解きのまとめだけ。
使い方：import jiken_lib as J; J.setup("haruta", src, cues) → J.cm() … J.build("あかりさん回フォルダ")
FISH_AUDIO_API_KEY は zsh -ilc の中で使う（チャットに出さない）。
"""
import hashlib, json, os, re, sys, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); import show  # 2026-12-15 ラジオ工場 第2段階：番組ごとの値は 番組設定/*.json から
L = None
T = []; SCRIPT = []; CHAP = []; NAME = ""
SPEED = show.get("voice.speed", 1.4)
FISH_MODEL_ID = show.get("voice.host_fish")  # 脳汁ドパーラジオは「脳汁王子」
FISH_TTS_MODEL = os.environ.get("FISH_TTS_MODEL", "s2.1-pro-free")
CAST = {k: tuple(v) for k, v in show.get("voice.cast", {}).items()}
HOST = show.get("voice.host_label", "王子")
SERIES = show.get("show.series", "事件簿")
READ = [("白旗", "しろはた"), ("一割", "いちわり"), ("1割", "いちわり"), ("一行", "いちぎょう"), ("触媒", "しょくばい"), ("依頼人", "いらいにん")]  # 2026-12-15 VOICEVOX が「イライジン」と読む
SCENE_VOL = 0.085

def setup(name, src, cues, read=()):
    global L, NAME
    NAME = name; READ.extend(read)
    os.environ.update(EP_NAME=f"jiken_{name}", EP_SRC=src, EP_CUES=cues)
    sys.path.insert(0, HERE); import drama_lib as _L
    L = _L; L.init()

def yomi(text):
    for a, b in READ: text = text.replace(a, b)
    return text.replace("、", "").replace("　", "")  # 「、」では止めない。「。」で息継ぎ

def fish(text, ref=FISH_MODEL_ID, tempo=SPEED):
    text = yomi(text)
    h = hashlib.sha1(f"{FISH_TTS_MODEL}|{ref}|{text}".encode()).hexdigest()[:12]
    mp3 = os.path.join(L.TMP, f"fish_{h}.mp3")
    if not os.path.exists(mp3):
        for i in range(6):
            try:
                req = urllib.request.Request("https://api.fish.audio/v1/tts", method="POST",
                    data=json.dumps({"text": text, "reference_id": ref, "format": "mp3"}).encode(),
                    headers={"Authorization": f"Bearer {os.environ['FISH_AUDIO_API_KEY']}",
                             "Content-Type": "application/json", "model": FISH_TTS_MODEL})
                with urllib.request.urlopen(req, timeout=180) as r: data = r.read()
                break
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
                if i == 5 or (isinstance(e, urllib.error.HTTPError) and e.code in (401, 402)): raise
                time.sleep(10 * (i + 1))
        open(mp3, "wb").write(data)
    out = L.newp("fish"); L.ff("-i", mp3, "-af", f"highpass=f=70,atempo={tempo},loudnorm=I=-16:TP=-1.5:LRA=9", *L.FMT, out)
    return out

def vv_voice(text, spk):
    """AIボイス（Fish）が無い番組の聞き手・助手：VOICEVOX の別の話者で読む"""
    raw = L.vv(yomi(text), spk, speed=SPEED, inton=1.2, tag="vvcast")
    out = L.newp("vvcast"); L.ff("-i", raw, "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9", *L.FMT, out)
    return out

def host_voice(text):
    return fish(text) if FISH_MODEL_ID else vv_voice(text, show.get("voice.host_voicevox", 11))

def cast_voice(who, text):
    ref, tempo = CAST[who]
    return vv_voice(text, ref) if isinstance(ref, int) else fish(text, ref, tempo)  # 数字なら VOICEVOX の話者番号

def narr_clip(text):
    raw = L.vv(yomi(text), L.NARR_SPK, speed=SPEED, inton=1.25, tag="narr")
    out = L.newp("narr")
    L.ff("-i", raw, "-af", "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,aecho=0.85:0.8:25:0.12,loudnorm=I=-15:TP=-1.5", *L.FMT, out)
    return out

# ---- 録音（本人の声）。相づちは落とす ----
AIZ = re.compile(r"^(はい|うん|うーん|ええ|おお|へえ|ああ|あー|あ|ねえ|ね|なるほど|なるほどね|確かに|そうですね|そうそう|そうです|"
                 r"そうだね|そう|まあ|で|あの|ですね|すごい|ありがとうございます|うんうん|うんうんうん|はいはい|そっか|そうかそうか|!)?[。、？?!！ー\s]*$")
def is_aiz(n):
    a, b, t = L.rows[n]
    body = re.sub(r"[。、？?\s]", "", t)
    for w in ("はい", "うん", "なるほど", "そう", "ああ"):
        body = re.sub(f"({w})+", w, body)
    return (b - a) < 1.8 and AIZ.match(body) is not None

def S(x): T.append(L.silence(x))
def rec(*specs, keep=(), label=""):
    """録音の本人の声。specs は cue 番号（"39 40 43-45" など）。複数あれば短い間でつなぐ"""
    for i, s in enumerate(specs):
        if i: S(0.25)
        ns = [n for n in L.ids(s) if n in keep or not is_aiz(n)]
        T.append(L.speech(ranges=L.spans(ns)))
    SCRIPT.append(f"- （録音 {' / '.join(specs)}）{label}")

def _say(who, x):
    parts = x.split("（間）")
    for j, p in enumerate(parts):
        if j: S(1.4)
        if not p.strip(): continue
        T.append(host_voice(p) if who == HOST else narr_clip(p) if who == "ナレ" else cast_voice(who, p))
    SCRIPT.append(f"- {who}「{x}」")

def seq(*items, gap=0.4):
    """("王子","…") ("タカノ","…") ("ナレ","…") ("REC","39-45" or ("39-45","40 41")) ("BGM","04") ("SFX","雨") ("S",1.0)"""
    prev = False
    for who, x in items:
        if who == "BGM": bgm(x); S(0.3); prev = False; continue
        if who == "SFX": sfx(x, 0.7); S(1.0); prev = False; continue
        if who == "S": S(x); prev = False; continue
        if prev: S(gap)
        if who == "RAW":  # 2026-12-15 文字起こしが抜けた所を秒で指定（("RAW", (7070.5, 7073.0))）。本人の声だけ
            T.append(L.speech(ranges=[x])); SCRIPT.append(f"- （録音 {x[0]:.1f}〜{x[1]:.1f}秒）"); prev = True; continue
        if who == "REC": rec(*(x if isinstance(x, tuple) else (x,)))
        else: _say(who, x)
        prev = True
def na(*texts): seq(*[("ナレ", x) for x in texts], gap=0.25)

def bgm(k): T.append(f"__BGM:{k}__" if k in ("HOUSE", "OFF") else f"__BGM:{k}|{SCENE_VOL}__"); SCRIPT.append(f"［BGM {k}］")
def sfx(k, vol=0.8, loop=None):
    T.append(f"__SFX:{k}|{vol}" + (f"|{loop}" if loop else "") + "__"); SCRIPT.append(f"［効果音 {k}］")
def chap(label): T.append(f"__CH:{len(CHAP)}__"); CHAP.append(label); SCRIPT.append(f"\n## {label}")

def cm():
    if show.get("audio.intro_sfx"): T.append(L.dopa()); S(0.15); na(show.get("cm.open")); S(0.5)
    SCRIPT.insert(0, "［どぱぁ］")

def knock(label, *items):
    """フック：ノック → ドア → 会話（謎を置く）"""
    chap(label); sfx("ドアのノック", 0.9); S(1.1); sfx("ドアを開ける", 0.5); S(0.9); seq(*items, gap=0.45)

def opening(file_title, guest_line):
    S(0.4); T.append(L.jingle_open); SCRIPT.append("［ジングル］")
    bgm("HOUSE"); S(0.3)
    na(f"{show.get('show.name')}。{SERIES}。{file_title}", guest_line); S(0.4)

def case(label, question, key, setting, *items, se=None):
    chap(label); na(question); S(0.5)
    bgm(key); sfx("場面転換", 0.7)
    if se: sfx(*se)
    S(0.6); na(setting); S(0.3); seq(*items)

def scene(label, key, *items, se=None):
    chap(label); bgm(key); sfx("場面転換", 0.6)
    if se: sfx(*se)
    S(0.6); seq(*items)

def reveal(label, culprit, *items):
    chap(f"謎解き：{label}")
    bgm("OFF"); sfx("壁の時計", 0.35, 4); S(1.4); seq((HOST, f"犯人が、分かりました。（間）{culprit}")); S(0.4)
    seq(*items, gap=0.4); S(0.5)

def point(term, line, expl):
    chap(f"{show.get('point.name', 'ポイント')}：{term}")
    S(0.15); T.append(L.stinger()); S(0.2); SCRIPT.append(f"［{show.get('point.name', 'ポイント')}］")
    seq(("王子", line)); S(0.35)
    if expl: na(expl); S(0.4)

def morning(label, *items):
    chap(label); bgm("01"); sfx("場面転換", 0.7); sfx("すずめの朝", 0.12, 10); S(0.8); seq(*items); S(0.6)

def homework(*lines):
    chap("明日のあなたへ：今日の宿題")
    bgm("HOUSE"); sfx("場面転換", 0.6); S(0.6)
    na("あなたも、試してみてください。"); S(0.2); seq(*[("王子", x) for x in lines], gap=0.5)
    S(0.3); na(show.get("drama.comment", "コメント欄に、ひとことどうぞ。")); S(0.4)

def ending(clues, guest_line, close=None):
    close = close or show.get("drama.close")
    chap("今日の手がかりと、無料プレゼント")
    bgm("10"); sfx("場面転換", 0.6); S(0.6)
    na("今日の手がかり。" + "".join(f"{n}。{c}" for n, c in zip(["ひとつ", "ふたつ", "みっつ", "よっつ", "いつつ"], clues)), guest_line); S(0.5)
    na(show.get("cm.close"))
    S(0.5); na(close); S(0.8)
    bgm("OFF"); T.extend([L.jingle_end, L.silence(0.3)] + ([L.juwa()] if show.get("audio.outro_sfx") else []) + [L.silence(1.0)]); SCRIPT.append("［締めジングル］→［じゅわぁ］")

def build(epdir, title, kind="事件簿版"):
    t = 0.0; times = {}
    for x in T:
        if x.startswith("__CH:"): times[int(x[5:-2])] = t
        elif not x.startswith("__"): t += L.dur(x)
    chapters = [(round(times[i], 1), lab) for i, lab in enumerate(CHAP)]
    json.dump({"chapters": chapters, "total": round(t, 1)}, open(os.path.join(epdir, "jiken_chapters.json" if kind == "事件簿版" else f"chapters_{kind}.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(epdir, f"台本_{kind}.md"), "w", encoding="utf-8").write(
        f"# {SERIES}「{title}」台本（音声版）\n\n- 作り方：`編集スクリプト/ep_{NAME}_jiken.py`（自動で書き出したもの）\n- （録音 …）は本人の声。番号は cues_lib.tsv\n\n" + "\n".join(SCRIPT) + "\n")
    print(json.dumps(chapters, ensure_ascii=False), round(t, 1))
    L.finish_scenes(T)
