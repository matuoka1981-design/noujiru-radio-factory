---
name: radio-setup
description: ラジオ工場をはじめて使うときの準備。置き場所（~/ラジオ工場）と番組の設定を作り、ffmpeg・文字起こし・VOICEVOX・Zoom の鍵がそろっているかを確かめる。「ラジオ工場の準備」「はじめて」「セットアップ」と言われたとき、または radio-episode の前に radio.py doctor に ✗ があるときに使う。
---

# ラジオ工場の準備（はじめの1回）

道具はとなりの skill のフォルダにある：`<このスキルのフォルダ>/../radio-episode/scripts/radio.py`（以下 `radio.py`）。
いつも `python3 "<…>/radio.py" …` の形で呼ぶ。置き場所は `~/ラジオ工場`（`RADIO_HOME` で変えられる）。

## 進め方
1. `radio.py init` … 置き場所に `番組.json`・`.env`・`はじめに_Zoomの鍵.md`・`ep_見本.py` を置く（あるものは上書きしない）。
2. 番組のことを**3つだけ**聞いて、`番組.json` に書く（ほかは見本のまま）。
   - 番組名（例「〇〇ラジオ」）と、聞き手（あなた）の呼び方
   - 最後に案内する先（無料プレゼント・公式LINE などの URL）と、その言い方
   - ナレーションの声（VOICEVOX の話者。迷ったら見本のまま）
   **変えないもの（配る版の決まり）**：冒頭CM `cm.open`「この番組は、脳汁マーケティング研究所が、応援しています！」と、stand.fm 説明文の `credit`（「この番組は、脳汁マーケティング研究所が応援しています。」＋ https://noujiru-marketing.com ）。
3. `radio.py doctor` … ✗ があれば、出てきた直し方を本人に案内する。
   - ffmpeg・mlx_whisper はコマンドを見せて、本人の了承を取ってから入れる。
   - VOICEVOX はアプリを入れて起動してもらう（本人の操作）。
4. Zoom の鍵：`~/ラジオ工場/はじめに_Zoomの鍵.md` を開いて案内する。**鍵はチャットに貼らせない**。本人が `.env` に貼って保存する。
   終わったら `radio.py zoom check`。
5. `radio.py doctor` が「✓ そろっています」になったら準備完了。`/radio` で1本目へ。

## 前提
- Mac（Apple シリコン）・Python 3.9 以上・Claude Code。Windows はまだ。
- Zoom は有料プランのクラウド録画。Server-to-Server OAuth アプリは、Zoom アカウントの管理者でないと作れないことがある。
- stand.fm の下書きはブラウザで進める。ログインは本人。
