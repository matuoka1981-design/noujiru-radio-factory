# ラジオ工場：はじめの準備（Claude が読む手順書）

これは、使う人に「この手順どおりにラジオ工場を入れて準備して」と頼まれた Claude が読む手順書です。
使う人は**ほぼ初心者**です。コマンドやファイルの話はせず、短い日本語で進み具合だけを伝えてください。
ここに書いてある以外のことはしません。わからないこと・決められないことは、使う人に聞いてください。

- ラジオ工場：https://github.com/matuoka1981-design/noujiru-radio-factory （無料。脳汁マーケティング研究所が応援しています）
- 利用規約：https://github.com/matuoka1981-design/noujiru-radio-factory/blob/main/LICENSE.md

## 0. 最初に伝える
「ラジオ工場の準備を始めます。20〜30分ほどかかります（ほとんど待つだけです）。途中で『許可』のボタンが出たら押してください。」

## 1. 動く環境か確かめる
- **Mac** で Apple シリコン（`uname -m` が `arm64`）、または **Windows**（10・11 の64ビット）であること。どちらでもなければ（Intel の Mac など）「いまは M1 以降の Mac か Windows だけです」と伝えて終わる。
- **Mac**：`python3 --version` が 3.9 以上で動くこと。
  「コマンドライン・デベロッパ・ツール」のダイアログが出たら、使う人に「インストール」を押してもらい、終わってから続ける。
- **Windows**：
  - Python 3.9 以上を探す：`py -3 --version` → だめなら `python --version`。Microsoft Store が開く・何も出ないときは「無い」とみなす。
  - 無ければ、使う人に1行で聞く：「Python（無料のプログラム）を、Windows の公式の入れ方（winget）で入れます。利用条件に同意して進めてよいですか？」。「はい」なら：
    ```
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements --override "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1"
    ```
    入れたあとは、いまの画面ではまだ `py` が見えないことがあるので、`"$LOCALAPPDATA/Programs/Python/Python312/python.exe"` を直接使う。
    winget が無いときは、使う人に python.org から入れてもらう（「Add python.exe to PATH」にチェック → Install Now）。ガイドの代わりに、この2つだけを短く伝える。
  - これ以降、手順書やスキルに `python3` と書いてあるところは、見つけた Python（`py -3` など）で呼ぶ。
  - 文字起こしは Mac より遅い（45分の録音で20〜45分ほど）、と先に伝えておく。

## 2. ラジオ工場（Claude Code のプラグイン）を入れる
1. `claude` コマンドがあれば：
   ```
   claude plugin marketplace add matuoka1981-design/noujiru-radio-factory
   claude plugin install radio-factory@noujiru-radio-factory
   ```
   すでに入っていれば `claude plugin marketplace update noujiru-radio-factory` で最新にする。
2. `claude` コマンドが無ければ（アプリだけ入れている人）：`~/.claude/settings.json` に次を**足す**（ほかの設定は消さない・変えない）。足す前に、何を足すかを使う人に1行で伝える。
   ```json
   "extraKnownMarketplaces": { "noujiru-radio-factory": { "source": { "source": "github", "repo": "matuoka1981-design/noujiru-radio-factory" } } },
   "enabledPlugins": { "radio-factory@noujiru-radio-factory": true }
   ```

## 3. 準備の手順書を読む
ラジオ工場の中の `skills/radio-setup/SKILL.md` を読み、その手順どおりに進める。
- 2-1 で入れたとき：`~/.claude/plugins/cache/noujiru-radio-factory/radio-factory/*/`（いちばん新しい版）の中にある。
- 見つからないとき（2-2 のとき）：公式の GitHub から取ってくる。
  ```
  mkdir -p ~/ラジオ工場/.本体 && curl -fsSL https://github.com/matuoka1981-design/noujiru-radio-factory/archive/refs/heads/main.tar.gz | tar xz -C ~/ラジオ工場/.本体 --strip-components=1
  ```
  → `~/ラジオ工場/.本体/plugins/radio-factory/` の中を使う。
`radio.py` は `skills/radio-episode/scripts/radio.py`。

準備のあいだ、ブラウザに**ガイド画面**（`radio.py guide open`）を開いて、いまの段階と「あなたがやること」を絵で見せ続ける（くわしくは radio-setup/SKILL.md）。
準備のあとは、続けて `skills/radio-design/SKILL.md`（番組のアカウント設計と発信軸）に進む。使う人が「あとで」と言えば 4 へ。

## 4. 終わったら伝える
- 「準備ができました 🎉」
- 「Zoom で対談するときは『レコーディング』→『このコンピューターにレコーディング』。最後に『ラジオにしてもいいですか？』と聞いておいてください。」
- 「録ったら、**新しい会話**で『ラジオを作って』（ひとりで話す回は『台本を作って』）と言ってください。」（プラグインは新しい会話から使えるようになるため）
- 「ガイド画面は、いつでも『ガイドを開いて』で開けます。」

## 守ること
- パスワードや鍵を、チャットに出さない・使う人に貼らせない。`sudo` は使わない。
- 入れるものは、ラジオ工場（GitHub）・PyPI の公式パッケージ（imageio-ffmpeg・mlx-whisper・faster-whisper）・VOICEVOX の公式配布・（Windows で無いときだけ）Python の公式版だけ。管理者の権限が要るものは入れない。
- VOICEVOX や各サービスの利用規約への同意は、使う人が自分で行う（Claude が代わりに同意しない）。
