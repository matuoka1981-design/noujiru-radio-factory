"""<回フォルダ>/src/*.m4a を文字起こしして、<回フォルダ>/w/segments.json に書く。
Apple シリコンの Mac は mlx_whisper（速い）、Windows などは faster_whisper（CPU。録音の長さの半分〜同じくらいかかる）。
使い方: python3 transcribe_w.py ../〇〇さん回"""
import glob, json, os, sys
d = sys.argv[1]
os.makedirs(os.path.join(d, "w"), exist_ok=True)
src = sorted(glob.glob(os.path.join(d, "src", "*.m4a")))[0]
try:
    import mlx_whisper
    r = mlx_whisper.transcribe(src, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="ja", verbose=False, word_timestamps=True)
    segs = r["segments"]
except ImportError:
    from faster_whisper import WhisperModel
    model = WhisperModel(os.environ.get("RADIO_WHISPER_MODEL", "large-v3-turbo"), device="cpu", compute_type="int8")
    it, info = model.transcribe(src, language="ja", vad_filter=True)
    segs, last = [], -60
    for s in it:
        segs.append({"id": len(segs), "start": round(s.start, 3), "end": round(s.end, 3), "text": s.text})
        if s.end - last >= 60:
            last = s.end; print(f"  … {int(s.end // 60)}分 / {int(info.duration // 60)}分", flush=True)
json.dump(segs, open(os.path.join(d, "w", "segments.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("done", len(segs))
