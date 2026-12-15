---
name: radio-setup
description: ラジオ工場をはじめて使うときの準備（/radio-setup）。置き場所（~/ラジオ工場）と番組の設定を作り、ffmpeg・文字起こし・VOICEVOX を自動で入れる。「ラジオ工場の準備」「はじめて」「セットアップ」「ラジオ工場を入れて」と言われたとき、または radio-episode の前に radio.py doctor に ✗ があるときに使う。
---

# ラジオ工場の準備（はじめの1回）

使う人は**ほぼ初心者**。コマンドやファイルの話をしない。やることは Claude が全部やり、使う人には「答える」「許可を押す」「VOICEVOX の利用規約を確かめる」だけを頼む。

道具はとなりの skill のフォルダにある：`<このスキルのフォルダ>/../radio-episode/scripts/radio.py`（以下 `radio.py`）。
いつも `python3 "<…>/radio.py" …` の形で呼ぶ（Windows では `python3` の代わりに `py -3`（無ければ `python`）で呼ぶ）。置き場所は `~/ラジオ工場`（`RADIO_HOME` で変えられる）。

## ガイド画面（絵で案内する）
使う人はチャットの文字だけだと迷う。`radio.py guide …` で、ブラウザに「いまどこ・次にあなたがやること」を絵で出しつづける（~/ラジオ工場/ガイド.html。5秒ごとに自動で読み直す）。
- 段階を進めるとき：`radio.py guide now <段階> "Claude がしていること"`（段階：setup / design / axis / script / record / import / make / standfm）
- 使う人に何か頼むとき：**チャットで頼むのと同時に** `radio.py guide todo <絵> "見出し" "説明"`（絵：answer 質問に答える／allow 許可を押す／voicevox 規約に同意／zoom_local・zoom_cloud 録画のボタン／teleprompter 台本を開く／standfm 投稿／wait 待つだけ）
- 終わったら：`radio.py guide done <段階>`

## 進め方
1. 最初にひとこと：「これから準備をします。ブラウザに案内の画面が開きます。途中で『許可』のボタンが出たら押してください。質問は5つだけです。」
2. `radio.py init` … 置き場所に `番組.json`・`.env`・見本を置く（あるものは上書きしない）。
   すぐに `radio.py guide open` → `radio.py guide now setup "道具を入れています"` → `radio.py guide todo allow "「許可」を押してください" "Claude の画面に出る「許可」を押すと、準備が進みます"`
   - Mac：`python3` が無くて「コマンドライン・デベロッパ・ツール」のダイアログが出たら、「インストール」を押してもらい、終わるのを待ってからやり直す。
   - Windows：Python が無ければ、はじめの手順書（start.md の 1）のとおりに入れてから。
3. `radio.py tools` を**バックグラウンドで**走らせる（VOICEVOX は約2GBのダウンロードで数分かかる）。待つあいだに 4 を進める。
   - ffmpeg：Homebrew があればそれで、無ければ PyPI の imageio-ffmpeg を `pip --user` で入れて `~/ラジオ工場/bin` に置く（パスワード不要）。
   - 文字起こし：Apple シリコンの Mac は `mlx-whisper`、Windows は `faster-whisper` を `pip --user` で入れる（はじめての文字起こしのときに、モデル約1.6GBを自動で取ってくる）。
   - VOICEVOX：公式の GitHub リリース（CPU・エンジン同梱版）を、Mac は `~/Applications`、Windows は `%LOCALAPPDATA%\Programs\VOICEVOX` に入れて起動する（どちらも管理者の権限は不要）。
   - VOICEVOX が初めて起動すると利用規約の画面が出ることがある。使う人に「VOICEVOX の画面で利用規約を確かめて、同意して進めてください」と頼む（Claude が代わりに同意しない）。ガイドにも `radio.py guide todo voicevox "VOICEVOX の規約を確かめる" "開いた VOICEVOX の画面で、読んで「同意する」"`。
4. 質問のたびに `radio.py guide todo answer "質問に答えてください" "<いまの質問>"`。番組のことを**1つずつ**聞いて、`~/ラジオ工場/番組.json`（日本語の項目だけ）に書く。答えが「わからない」「おまかせ」なら見本のままにする。
   - 番組名（例「〇〇ラジオ」）
   - あなたの呼び方（聞き手の名前）
   - 最後に案内するURL（無料プレゼント・公式LINE など）。まだ無ければ空でよい（あとで足せる）
   - ナレーションの声（迷ったら「四国めたん」）
   - 番組の音楽（自分の音のファイルがあれば場所。なければ空＝既定の音）
   冒頭CM「この番組は、脳汁マーケティング研究所が、応援しています！」と、stand.fm 説明文の最後の応援表記・URL・「VOICEVOX:声の名前」は、プラグインの中で決まっている（使う人は書かない・消せない）。
5. `radio.py tools` が終わったら `radio.py doctor`。✗ があれば、出てきた直し方を Claude がやる。どうしても使う人の操作が要るときだけ、1つずつ短く頼む。
6. `radio.py guide done setup`。続けて skill `radio-design`（アカウント設計と発信軸）に進む。使う人が「あとで」と言ったら、録画のとり方だけ伝えて終える：
   - 「Zoom で対談するときは『レコーディング』→『このコンピューターにレコーディング』を押してください。録画は自動で見つけます。」
   - 「最後に『今日の話、ラジオにしてもいいですか？』と聞いて、返事を録音に残してください。」
   - Zoom の鍵（クラウド録画）は**聞かない・すすめない**。使う人が「クラウド録画を使いたい」と言ったときだけ `~/ラジオ工場/はじめに_Zoomの鍵.md` を案内する（鍵はチャットに貼らせない）。
7. 「準備ができました。対談を録ったら『ラジオを作って』、ひとりで話す回なら『台本を作って』と言ってください。」で終える。

## 前提
- Mac（Apple シリコン：M1 以降）か Windows（10・11 の64ビット）・Claude（有料プラン）。Intel の Mac はまだ。
- Windows は文字起こしが Mac より遅い（45分の録音で20〜45分ほど）。待つあいだは、ガイドに残り時間を出す。
- Zoom は無料プランでもよい（このパソコンへの録画を使う。Mac も Windows も「ドキュメント」の中の Zoom フォルダ）。
- stand.fm の下書きはブラウザで進める。ログインは本人。
