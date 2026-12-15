#!/usr/bin/env python3
"""ffprobe が無い人向けの小さな代わり（ラジオ工場が使う「長さを秒で出す」だけ）。
radio.py tools が ~/ラジオ工場/bin/ffprobe として置く。
対応：ffprobe -v error -show_entries format=duration -of csv=p=0 <ファイル>
"""
import os, re, subprocess, sys

args = sys.argv[1:]
if "format=duration" not in args or not args:
    sys.exit("ffprobe_lite: 長さ（format=duration）だけに対応しています")
ffmpeg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ffmpeg")
r = subprocess.run([ffmpeg if os.path.exists(ffmpeg) else "ffmpeg", "-nostdin", "-hide_banner", "-i", args[-1]],
                   stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
m = re.search(r"Duration: (\d+):(\d\d):(\d\d(?:\.\d+)?)", r.stderr)
if not m:
    sys.exit(f"ffprobe_lite: 長さが読めません：{args[-1]}")
print(f"{int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]):.6f}")
