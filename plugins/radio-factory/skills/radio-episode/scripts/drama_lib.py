#!/usr/bin/env python3
"""音声を組み立てる土台（ラジオ工場）。
冒頭フック → タイトル → 章ごとのナレーション → 本編（テンポ詰め） → 脳汁ポイントSE → エンディング。
ナレーション：VOICEVOX（青山龍星）、脳汁ポイントの声：VOICEVOX（ずんだもん）。
"""
import array, json, os, subprocess, sys, urllib.parse, urllib.request

SRC = os.path.expanduser(os.environ["EP_SRC"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import show  # 2026-12-15 ラジオ工場 第2段階：番組ごとの値は 番組設定/*.json から
# BGM・ジングルは 番組設定（audio.*）から。空なら既定のジングル・BGMなし。
BGM = show.path("audio.bgm")  # 2026-12-12 本人「BGMは通常通りのもので、ジングルとして新しい歌を使ってください」。テーマ曲のBGM版（脳汁テーマ_BGM.mp3）は使わない
JINGLE_OPEN_SRC = show.path("audio.jingle_open")  # サビ 12.5秒
JINGLE_END_SRC = show.path("audio.jingle_end")   # 締め 6秒
HERE = os.path.dirname(os.path.abspath(__file__))
CUES = os.environ["EP_CUES"]
WORK = os.path.expanduser(os.environ.get("RADIO_WORK") or HERE)  # 配る版は RADIO_WORK（作業ファイルと仕上がりの置き場）
os.makedirs(WORK, exist_ok=True)
TMP = os.path.join(WORK, "_tmp_" + os.environ["EP_NAME"]); os.makedirs(TMP, exist_ok=True)
OUT = os.path.join(WORK, os.environ["EP_NAME"] + "_drama.m4a")
SR = 48000
FMT = ["-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le"]
TEMPO = 1.06
NARR_SPK, POINT_SPK = show.get("voice.narrator_voicevox", 13), show.get("voice.point_voicevox", 3)  # 脳汁ドパーラジオは 青山龍星 / ずんだもん

def ff(*a):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)

def _ffprobe():
    """本物の ffprobe が無いとき（Windows・brew なしの Mac）は、となりの ffprobe_lite.py を使う"""
    import shutil
    p = shutil.which("ffprobe")
    return [p] if p else [sys.executable, os.path.join(HERE, "ffprobe_lite.py")]

def dur(p):
    return float(subprocess.run([*_ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)

rows = {}
for l in open(CUES, encoding="utf-8"):
    n, a, b, t = l.rstrip("\n").split("\t", 3)
    rows[int(n)] = (float(a), float(b), t)

def snap(t, win=0.15):
    a = max(0, t - win)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{2*win:.3f}", "-i", SRC,
                          "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    s = array.array("h"); s.frombytes(raw[: len(raw) // 2 * 2])
    fr, best, bi = 320, None, 0
    for i in range(0, max(1, len(s) - fr), 80):
        e = sum(x * x for x in s[i:i + fr:4])
        if best is None or e < best: best, bi = e, i
    return a + (bi + fr / 2) / 16000

def spans(ids):
    runs, cur = [], [ids[0]]
    for i in ids[1:]:
        if i == cur[-1] + 1: cur.append(i)
        else: runs.append(cur); cur = [i]
    runs.append(cur)
    out = []
    for r in runs:
        a, b = rows[r[0]][0], rows[r[-1]][1]
        nxt = rows.get(r[-1] + 1)
        if nxt: b = min(b, nxt[0] + 0.05)
        out.append((snap(a), snap(b + 0.08)))
    return out

def ids(spec):
    res = []
    for tok in spec.split():
        if "-" in tok:
            x, y = map(int, tok.split("-")); res += range(x, y + 1)
        else: res.append(int(tok))
    return res

_k = [0]
def newp(tag):
    _k[0] += 1
    return os.path.join(TMP, f"{_k[0]:04d}_{tag}.wav")

SPEECH_AF = (f"silenceremove=stop_periods=-1:stop_duration=0.32:stop_threshold=-38dB:stop_silence=0.14,"
             f"atempo={TEMPO},loudnorm=I=-16:TP=-1.5:LRA=9")

def cut(a, b):
    raw = newp("raw"); d = b - a
    ff("-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", SRC,
       "-af", f"afade=t=in:d=0.02,afade=t=out:st={max(0, d-0.04):.3f}:d=0.04", *FMT, raw)
    return raw

def speech(spec=None, ranges=None, gap=0.18):
    """会話パートを1本のクリップにする（cue番号 or 秒指定）。"""
    parts = [cut(a, b) for a, b in (spans(ids(spec)) if spec else ranges)]
    lst = newp("lst").replace(".wav", ".txt")
    sil = silence(gap)
    with open(lst, "w") as f:
        for i, p in enumerate(parts):
            if i: f.write(f"file '{sil.replace(os.sep, '/')}'\n")
            f.write(f"file '{p.replace(os.sep, '/')}'\n")
    joined = newp("join"); ff("-f", "concat", "-safe", "0", "-i", lst, *FMT, joined)
    out = newp("speech"); ff("-i", joined, "-af", SPEECH_AF, *FMT, out)
    return out

_sil = {}
def silence(sec):
    k = round(sec, 2)
    if k not in _sil:
        p = os.path.join(TMP, f"sil_{k}.wav")
        ff("-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", f"{sec}", *FMT, p)
        _sil[k] = p
    return _sil[k]

def vv(text, spk, speed=1.1, pitch=0.0, inton=1.2, tag="vv"):
    q = urllib.parse.urlencode({"text": text, "speaker": spk})
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:50021/audio_query?{q}", method="POST")) as r:
        query = json.load(r)
    query.update(speedScale=speed, pitchScale=pitch, intonationScale=inton,
                 prePhonemeLength=0.05, postPhonemeLength=0.08, outputSamplingRate=SR)
    req = urllib.request.Request(f"http://127.0.0.1:50021/synthesis?speaker={spk}", data=json.dumps(query).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    raw = newp(tag + "raw")
    with urllib.request.urlopen(req) as r: open(raw, "wb").write(r.read())
    return raw

def narr(text):
    raw = vv(text, NARR_SPK, speed=1.12, inton=1.25, tag="narr")
    out = newp("narr")
    ff("-i", raw, "-af", "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,aecho=0.85:0.8:25:0.12,loudnorm=I=-15:TP=-1.5", *FMT, out)
    return out

def tone(expr, vol="-6dB"):
    out = newp("tone"); ff("-f", "lavfi", "-i", expr, "-af", f"volume={vol}", *FMT, out); return out

def sine(f, d, fade_st=0.03):
    return f"sine=f={f}:d={d}:r={SR},afade=t=out:st={fade_st}:d={d-fade_st}"

def stinger():
    """脳汁ポイント：シュワッ→キラキラ和音→「脳汁ポイント！」"""
    voice = vv(show.get("point.voice_text", "ポイント！"), POINT_SPK, speed=1.15, pitch=0.04, inton=1.5, tag="point")
    out = newp("stinger")
    ff("-f", "lavfi", "-i", f"anoisesrc=color=pink:d=0.55:r={SR}:a=0.5:seed=3",
       "-f", "lavfi", "-i", sine(1047, 0.9), "-f", "lavfi", "-i", sine(1319, 0.9),
       "-f", "lavfi", "-i", sine(1568, 0.9), "-f", "lavfi", "-i", sine(2093, 1.0),
       "-i", voice,
       "-filter_complex",
       "[0:a]highpass=f=1500,afade=t=in:d=0.45,afade=t=out:st=0.45:d=0.1,volume=0.35[w];"
       "[1:a]adelay=420,volume=0.22[a];[2:a]adelay=480,volume=0.2[b];[3:a]adelay=540,volume=0.2[c];"
       "[4:a]adelay=600,volume=0.12[d];"
       "[5:a]adelay=650,aecho=0.8:0.6:60:0.25,loudnorm=I=-14:TP=-1.5[v];"
       "[w][a][b][c][d][v]amix=inputs=6:normalize=0,apad=pad_dur=0.25[o]",
       "-map", "[o]", *FMT, out)
    return out

def finish(T):
    lst = os.path.join(TMP, "timeline.txt"); t = 0.0; marks = {}; log = []
    with open(lst, "w") as f:
        for x in T:
            if x.startswith("__"): marks[x] = t; continue
            f.write(f"file '{x.replace(os.sep, '/')}'\n"); d = dur(x); log.append((round(t, 1), os.path.basename(x))); t += d
    voice = os.path.join(TMP, "voice.wav"); ff("-f", "concat", "-safe", "0", "-i", lst, *FMT, voice)
    bs = marks["__BGM_START__"]
    vol = f"volume='if(lt(t,{bs:.2f}),0,0.075)':eval=frame"
    ff("-i", voice, "-stream_loop", "-1", "-i", BGM, "-filter_complex",
       f"[1:a]aresample={SR},pan=mono|c0=0.5*c0+0.5*c1,{vol},afade=t=out:st={t-4:.2f}:d=4[b];"
       f"[0:a][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[o]",
       "-map", "[o]", "-t", f"{t:.2f}", "-c:a", "aac", "-b:a", "160k", OUT)
    json.dump(log, open(os.path.join(WORK, os.environ["EP_NAME"] + "_timeline.json"), "w"), ensure_ascii=False, indent=0)
    print(f"done {t:.1f}s -> {OUT}")


chime = chime2 = tick = jingle_open = jingle_end = None
def init():
    global chime, chime2, tick, jingle_open, jingle_end
    chime = tone(sine(1318, 0.6, 0.05)); chime2 = tone(sine(988, 0.8, 0.05))
    tick = tone(sine(1760, 0.18, 0.02), "-12dB")
    # テーマ曲ジングル。使い方：フックの後に L.jingle_open → "__BGM_START__"、最後に L.jingle_end
    jingle_open = os.path.join(TMP, "jingle_open.wav"); jingle_end = os.path.join(TMP, "jingle_end.wav")
    if JINGLE_OPEN_SRC: ff("-i", JINGLE_OPEN_SRC, "-af", "volume=0.6", *FMT, jingle_open)
    else: default_jingle(jingle_open, [523, 659, 784, 1047])   # 番組のジングルが無いときの既定（自作の和音。配ってよい）
    if JINGLE_END_SRC: ff("-i", JINGLE_END_SRC, "-af", "volume=0.6", *FMT, jingle_end)
    else: default_jingle(jingle_end, [1047, 784, 659, 523])

def default_jingle(out, notes, step=0.22):
    """配布用の既定ジングル：4音のアルペジオ＋最後に和音（ffmpeg だけで作る。素材の権利の心配がない）"""
    ins, fl = [], []
    for i, f in enumerate(notes):
        ins += ["-f", "lavfi", "-i", sine(f, 1.6 if i == len(notes) - 1 else 0.5, 0.05)]
        fl.append(f"[{i}:a]adelay={int(i * step * 1000)},volume=0.25[n{i}]")
    fl.append("".join(f"[n{i}]" for i in range(len(notes))) + f"amix=inputs={len(notes)}:normalize=0,aecho=0.8:0.5:60:0.3,loudnorm=I=-18:TP=-2,apad=pad_dur=0.3[o]")
    ff(*ins, "-filter_complex", ";".join(fl), "-map", "[o]", *FMT, out)


# 2026-12-14 本人「最初にどぱぁ、という効果音と、じゅわぁという効果音は最後に入れてほしい」
def dopa():
    """どぱぁ：低い「ド」の打撃＋液体がはじける「ぱぁ」。番組のいちばん最初に置く。"""
    out = newp("dopa")
    ff("-f", "lavfi", "-i", f"sine=f=70:d=0.5:r={SR}",
       "-f", "lavfi", "-i", f"anoisesrc=color=white:d=1.1:r={SR}:a=0.8:seed=5",
       "-f", "lavfi", "-i", f"aevalsrc='0.5*sin(2*PI*(300*t+900*t*t))*exp(-3*t)':d=0.9:s={SR}",
       "-filter_complex",
       "[0:a]afade=t=out:st=0.02:d=0.45,volume=0.9[k];"
       "[1:a]bandpass=f=1800:w=1600,afade=t=in:d=0.04,afade=t=out:st=0.12:d=0.95,adelay=60,volume=0.6[s];"
       "[2:a]adelay=50,volume=0.5[w];"
       "[k][s][w]amix=inputs=3:normalize=0,aecho=0.8:0.5:40:0.3,loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.2[o]",
       "-map", "[o]", *FMT, out)
    return out

def juwa():
    """じゅわぁ：炭酸がはじけるような細かい泡の音が、ゆっくり消えていく。番組のいちばん最後に置く。"""
    out = newp("juwa")
    ff("-f", "lavfi", "-i", f"anoisesrc=color=white:d=2.6:r={SR}:a=0.7:seed=11",
       "-f", "lavfi", "-i", f"anoisesrc=color=pink:d=2.6:r={SR}:a=0.5:seed=7",
       "-filter_complex",
       "[0:a]highpass=f=2500,lowpass=f=9000,tremolo=f=23:d=0.7,afade=t=in:d=0.25,afade=t=out:st=0.6:d=2.0,volume=0.55[a];"
       "[1:a]bandpass=f=900:w=700,tremolo=f=9:d=0.9,afade=t=in:d=0.15,afade=t=out:st=0.3:d=1.6,volume=0.45[b];"
       "[a][b]amix=inputs=2:normalize=0,loudnorm=I=-20:TP=-2[o]",
       "-map", "[o]", *FMT, out)
    return out


# ---- ラジオドラマ用：場面ごとにBGMを切り替え、効果音を重ねる（2026-12-14 本人「情景によってBGMが変わる、ラジオドラマのような形」） ----
# T の中に目印を置く：
#   "__BGM:03__"        … ここから 素材/BGM_情景/03_*.mp3 に切り替え（前の曲とクロスフェード）。"__BGM:03|0.12__" で音量指定
#   "__BGM:HOUSE__"     … いつもの BGM（番組設定の audio.bgm）
#   "__BGM:OFF__"       … BGMを消す（ジングルなど歌の前に置く）
#   "__SFX:心拍|0.8__"  … ここで 素材/効果音/心拍.wav を重ねる。"__SFX:時計の秒針|0.5|14__" で14秒ぶんループ
SOZAI = show.path("audio.sozai") or os.path.join(HERE, "..", "素材")
BGM_VOL = 0.10   # 曲は -16 LUFS にそろえてから、この倍率で声の下に敷く（いつもの 0.075 とほぼ同じ聞こえ方）

def _bgm_path(key):
    if key == "HOUSE": return BGM
    d = os.path.join(SOZAI, "BGM_ファンタジー" if key.startswith("F") else "BGM_情景")  # 2026-12-14 メンタル編：F01〜 はファンタジー
    hit = [f for f in sorted(os.listdir(d)) if f.startswith(key + "_") or f.startswith(key)]
    if not hit: raise SystemExit(f"BGM が見つからない: {key}")
    return os.path.join(d, hit[0])

def _norm(src, tag):
    out = os.path.join(TMP, f"norm_{tag}.wav")
    if not os.path.exists(out):
        ff("-i", src, "-af", f"aresample={SR},pan=mono|c0=0.5*c0+0.5*c1,loudnorm=I=-16:TP=-2,aresample={SR}", *FMT, out)
    return out

def finish_scenes(T, xfade=1.6, tail_fade=3.0):
    lst = os.path.join(TMP, "timeline.txt"); t = 0.0; bgm_ev = []; sfx = []; log = []
    with open(lst, "w") as f:
        for x in T:
            if x.startswith("__BGM:"):
                k, *v = x[6:-2].split("|")
                bgm_ev.append((t, None if k == "OFF" else k, float(v[0]) if v else BGM_VOL)); continue
            if x.startswith("__SFX:"):
                k, *v = x[6:-2].split("|")
                sfx.append((t, k, float(v[0]) if v else 0.8, float(v[1]) if len(v) > 1 else None)); continue
            if x.startswith("__"): continue
            f.write(f"file '{x.replace(os.sep, '/')}'\n"); d = dur(x); log.append((round(t, 1), os.path.basename(x))); t += d
    voice = os.path.join(TMP, "voice.wav"); ff("-f", "concat", "-safe", "0", "-i", lst, *FMT, voice)
    ins = ["-i", voice]; fl = []; labels = ["[0:a]"]; n = 1
    for i, (s, k, vol) in enumerate(bgm_ev):
        if k is None: continue
        e = bgm_ev[i + 1][0] if i + 1 < len(bgm_ev) else t
        last = i + 1 >= len(bgm_ev)
        fade_in = 0.0 if s == 0 else min(xfade, (e - s) / 2)
        length = e - s + (0 if last else xfade)
        fo = tail_fade if last else xfade
        ins += ["-stream_loop", "-1", "-i", _norm(_bgm_path(k), "bgm_" + k)]
        fl.append(f"[{n}:a]atrim=0:{length:.2f},asetpts=N/SR/TB,volume={vol},"
                  f"afade=t=in:d={max(fade_in, 0.01):.2f},afade=t=out:st={max(length - fo, 0):.2f}:d={fo:.2f},"
                  f"adelay={int(s * 1000)}:all=1[b{n}]")
        labels.append(f"[b{n}]"); n += 1
    for s, k, vol, loop in sfx:
        src = os.path.join(SOZAI, "効果音", k + ".wav")
        if not os.path.exists(src): src = os.path.join(SOZAI, "効果音_ファンタジー", k + ".mp3")  # 2026-12-14 メンタル編
        src = _norm(src, "sfx_" + k)
        if loop: ins += ["-stream_loop", "-1"]
        ins += ["-i", src]
        trim = f"atrim=0:{loop:.2f},asetpts=N/SR/TB,afade=t=out:st={max(loop - 1.5, 0):.2f}:d=1.5," if loop else ""
        fl.append(f"[{n}:a]{trim}volume={vol},adelay={int(s * 1000)}:all=1[s{n}]")
        labels.append(f"[s{n}]"); n += 1
    fl.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.89[o]")
    ff(*ins, "-filter_complex", ";".join(fl), "-map", "[o]", "-t", f"{t:.2f}", "-c:a", "aac", "-b:a", "160k", OUT)
    json.dump({"bgm": bgm_ev, "sfx": sfx, "clips": log},
              open(os.path.join(WORK, os.environ["EP_NAME"] + "_timeline.json"), "w"), ensure_ascii=False, indent=0)
    print(f"done {t:.1f}s -> {OUT}")
