# ラジオ工場（Claude Code プラグイン）

Zoom で対談を録るだけで、Claude Code が**ラジオ1本と stand.fm の下書き**まで作ります。
投稿（公開）は、あなたがボタンを押すだけ。

**この仕組みは、[脳汁マーケティング研究所](https://noujiru-marketing.com) が応援しています。**

## できること
1. Zoom のクラウド録画を取ってくる
2. 「ラジオにしていいですか」の了承が録音に入っているかを確かめる
3. 文字起こし → 企画案 → 台本
4. 音声を組み立てる（冒頭CM → フック → ジングル → 章ごとの問いかけ → ゲストの声 → ポイント → 締め）
5. stand.fm の説明文を作って、下書きに保存する（「投稿する」は押しません）

## 入れ方（Claude Code で2行）
```
/plugin marketplace add matuoka1981-design/noujiru-radio-factory
/plugin install radio-factory@noujiru-radio-factory
```
更新は `/plugin marketplace update noujiru-radio-factory`。

いまは非公開のリポジトリです。入れるには、GitHub でこのリポジトリに招待されていること（と、`gh auth login` などで GitHub にログインしていること）が必要です。

## はじめの1回
Claude Code に「ラジオ工場の準備をして」と言ってください。
- あなたがすること：番組名などの質問に答える／Zoom の鍵を `~/ラジオ工場/.env` に貼る（5分）／VOICEVOX アプリを起動しておく
- 必要なもの：Mac（Apple シリコン）・Zoom の有料プラン（クラウド録画）・ffmpeg・VOICEVOX

## 毎回
```
/radio
```
「どこが面白かったか」を聞かれたら、ひとこと答えるだけ。

## 決まりごと
- ゲストの声を使うのは、公開の了承が取れている回だけ
- 冒頭で「この番組は、脳汁マーケティング研究所が、応援しています！」と流れ、stand.fm の説明文の最後に応援表記と URL が入ります
- 鍵はチャットに貼らない
