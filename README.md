# 📻 ラジオ工場

**Zoom で話すだけ。あなたの番組が、できあがる。**

対談の録画を選んで、ひとつの質問（「どこが面白かったですか？」）に答えるだけ。
台本・音声・配信の説明文まで、Claude Code がまとめて作り、stand.fm の下書きに入れます。最後の「投稿」ボタンだけ、あなたが押します。

👉 **使い方と導入チュートリアル（画像つき）：https://matuoka1981-design.github.io/noujiru-radio-factory/**

**この仕組みは、[脳汁マーケティング研究所](https://noujiru-marketing.com) が応援しています。** ラジオ工場は無料です。

---

## はじめ方：Claude に1行貼るだけ
1. [Claude のアプリ](https://claude.ai/download)を入れてログイン（有料プラン Pro 以上）
2. 左上の **Code** を開いて、新しい会話を始める
3. この1行を貼って送る：
   ```
   https://matuoka1981-design.github.io/noujiru-radio-factory/start.md を読んで、そのとおりにラジオ工場を入れて準備して
   ```
あとは Claude が、ラジオ工場・音の道具・文字起こし・VOICEVOX を入れて、番組名など5つを聞きます（20〜30分。ほとんど待つだけ）。途中の「許可」は押してください。

<details><summary>ターミナルで自分で入れたい人</summary>

```bash
claude plugin marketplace add matuoka1981-design/noujiru-radio-factory
claude plugin install radio-factory@noujiru-radio-factory
```
そのあと `claude` で「ラジオ工場の準備をして」。
</details>

## 毎回
Zoom で対談（「このコンピューターにレコーディング」で録って、ゲストに「ラジオにしてもいいですか？」と聞いておく）→ 新しい会話で「ラジオを作って」→「どこが面白かった？」にひとこと → 30分ほど待つ → stand.fm の下書きを見て「投稿」。

## 用意するもの
- Mac（Apple シリコン：M1 以降）。Windows はまだ
- Claude の有料プラン（Pro 以上）
- Zoom（無料プランでOK。この Mac に録画する）
- stand.fm のアカウント・VOICEVOX（どちらも無料）

## できること
1. この Mac に保存した Zoom の録画を見つける（録音ファイルを渡してもOK。クラウド録画は鍵を入れた人だけ）
2. 「ラジオにしていいですか」の了承が録音に入っているかを確かめる（無ければゲストの声は使わず、確認文を作って止まる）
3. 文字起こし → 企画案 → 台本（脳汁王子流：聴く人の今日の場面から入る・謎を置く・一枚の絵をくり返す）
4. 音声を組み立てる（冒頭の言葉 → フック → ジングル → 章ごとの問いかけ → ゲストの声 → ポイントの効果音 → 締め）
5. できた音声を聞き直して、読み間違いを直す
6. stand.fm の説明文を作って、下書きに保存する（「投稿する」は押しません）

## 決まりごと
- ゲストの声を使うのは、配信の了承が取れている回だけ
- 番組の冒頭に「この番組は、脳汁マーケティング研究所が、応援しています！」、説明文の最後に応援表記と URL が入ります
- VOICEVOX の声を使うので、説明文に「VOICEVOX:声の名前」を自動で入れます
- 道具は Claude が入れる（パスワードは使わない）。入れるのはラジオ工場・PyPI の公式パッケージ・VOICEVOX の公式配布だけ

## 更新
```bash
claude plugin marketplace update noujiru-radio-factory
```

## 利用規約
無料で使って、あなたの番組を作れます（商用の番組も可）。書き換えたものの再配布・販売と、応援表記を外して使うことはできません。くわしくは [LICENSE.md](LICENSE.md)。
