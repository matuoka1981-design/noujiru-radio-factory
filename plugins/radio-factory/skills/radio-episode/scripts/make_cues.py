"""w/segments.json（transcribe_w.py）から cues_lib.tsv と cues_view.txt を作る。
使い方: python3 make_cues.py ../〇〇さん回"""
import json, os, sys
d = sys.argv[1]
segs = json.load(open(os.path.join(d, "w", "segments.json"), encoding="utf-8"))
with open(os.path.join(d, "cues_lib.tsv"), "w", encoding="utf-8") as f, open(os.path.join(d, "cues_view.txt"), "w", encoding="utf-8") as g:
    for i, s in enumerate(segs):
        t = s["text"].strip().replace("\t", " ")
        f.write(f"{i}\t{s['start']:.3f}\t{s['end']:.3f}\t{t}\n")
        m, sec = divmod(s["start"], 60)
        g.write(f"{i}|{int(m)}:{sec:04.1f}|{t}\n")
print(len(segs))
