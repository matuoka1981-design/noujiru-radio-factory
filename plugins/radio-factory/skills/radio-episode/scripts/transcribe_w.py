"""mlx_whisper で <回フォルダ>/src/*.m4a を起こし、<回フォルダ>/w/segments.json に書く。使い方: python3 transcribe_w.py ../〇〇さん回"""
import glob, json, os, sys, mlx_whisper
d = sys.argv[1]
os.makedirs(os.path.join(d, "w"), exist_ok=True)
src = sorted(glob.glob(os.path.join(d, "src", "*.m4a")))[0]
r = mlx_whisper.transcribe(src, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="ja", verbose=False, word_timestamps=True)
json.dump(r["segments"], open(os.path.join(d, "w", "segments.json"), "w"), ensure_ascii=False)
print("done", len(r["segments"]))
