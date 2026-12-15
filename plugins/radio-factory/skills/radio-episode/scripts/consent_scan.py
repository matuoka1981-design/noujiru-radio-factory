#!/usr/bin/env python3
"""録画の文字起こしから「公開の了承」と「オフレコ」の場面を拾って、<回>/了承チェック.md に書く。

ゲストの声を使う回は、公開の了承が取れているものだけを使う（本人指定）。
このスクリプトは候補を拾うだけ。了承があるかの判断は、拾った前後を読んで Claude（と本人）が決める。

使い方：radio.py consent "〇〇さん回"
読むもの：<回>/src/*.transcript.vtt（Zoom）か、なければ <回>/w/segments.json（transcribe_w.py）
"""
import glob, json, os, re, sys

ROOT = os.path.abspath(os.path.expanduser(os.environ.get("RADIO_HOME") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
YES = r"ラジオ|配信|放送|スタエフ|stand\.?fm|ポッドキャスト|公開|流して|流れ|使って(いい|も)|録音|録画|収録|出しても|出して(いい|も)"
OFF = r"オフレコ|残せない|カットして|切って|出さないで|流さないで|使わないで|内緒|ここだけ|ここだけの話|言えない|ラジオであれ|ラジオでは"


def from_vtt(p):
    rows, t, who = [], None, ""
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        m = re.match(r"(\d+):(\d\d):(\d\d)\.\d+ -->", line)
        if m:
            t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]); continue
        if t is not None and line and not line.isdigit() and line != "WEBVTT":
            rows.append((t, line)); t = None
    return rows


def from_segments(p):
    return [(int(s["start"]), s["text"].strip()) for s in json.load(open(p, encoding="utf-8"))]


def mmss(s):
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
    d = d if os.path.isabs(d) else os.path.join(ROOT, d)
    vtt = sorted(glob.glob(os.path.join(d, "src", "*.vtt")))
    seg = os.path.join(d, "w", "segments.json")
    if vtt:
        rows, srcname = from_vtt(vtt[0]), os.path.basename(vtt[0])
    elif os.path.exists(seg):
        rows, srcname = from_segments(seg), "w/segments.json"
    else:
        sys.exit("✗ 文字起こしがありません。先に：radio.py transcribe \"" + os.path.basename(d) + "\"")
    out = [f"# 了承チェック（{os.path.basename(d)}）", "",
           f"- 元：`{srcname}`。拾っただけ。**判断は前後を読んで決める**（了承＝ラジオで流すことを伝え、相手が「いいですよ」等と言っている）。",
           "- 判定：`［ ］はっきり了承　［ ］あいまい（公開前に本人に確認）　［ ］了承なし（ゲストの声は使わない）`", ""]
    for title, pat in (("公開・了承の候補", YES), ("オフレコ・使わないでの候補", OFF)):
        out += [f"## {title}", ""]
        hits = [i for i, (_, x) in enumerate(rows) if re.search(pat, x)]
        if not hits:
            out += ["（なし）", ""]; continue
        for i in hits:
            ctx = rows[max(0, i - 1): i + 2]
            out.append(f"- **{mmss(rows[i][0])}** " + " ／ ".join(x for _, x in ctx))
        out.append("")
    first10 = [x for t, x in rows if t < 600 and re.search(YES, x)]
    out += ["## めやす", "",
            f"- 冒頭10分に了承の候補：{len(first10)}件。0件ならゲストの声は使わず、本人に確認する（ゲストへの確認文を作る）。", ""]
    dst = os.path.join(d, "了承チェック.md")
    open(dst, "w", encoding="utf-8").write("\n".join(out))
    print("\n".join(out[:60]))
    print(f"\n✓ 書いた：{os.path.relpath(dst, ROOT)}")


if __name__ == "__main__":
    main()
