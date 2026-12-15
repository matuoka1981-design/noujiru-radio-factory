# 📻 ラジオ工場

**Zoom で話すだけ。あなたの番組が、できあがる。**

対談の録画を選んで、ひとつの質問（「どこが面白かったですか？」）に答えるだけ。
台本・音声・配信の説明文まで、Claude Code がまとめて作り、stand.fm の下書きに入れます。最後の「投稿」ボタンだけ、あなたが押します。

👉 **使い方と導入チュートリアル（画像つき）：https://matuoka1981-design.github.io/noujiru-radio-factory/**

**この仕組みは、[脳汁マーケティング研究所](https://noujiru-marketing.com) が応援しています。** ラジオ工場は無料です。

---

## はじめ方（3ステップ）

### 1. Claude Code とラジオ工場を入れる
Mac の「ターミナル」に、1行ずつ貼りつけて Enter。
```bash
curl -fsSL https://claude.ai/install.sh | bash
```
```bash
claude plugin marketplace add matuoka1981-design/noujiru-radio-factory
```
```bash
claude plugin install radio-factory@noujiru-radio-factory
```

### 2. VOICEVOX を入れて、起動しておく
https://voicevox.hiroshiba.jp/ （ナレーションの声。無料）

### 3. Claude に準備を頼む
ターミナルで `claude` と入力して開き、こう話しかけます。
> ラジオ工場の準備をして

番組名などを1つずつ聞かれるので、答えるだけ。Zoom の鍵づくり（5〜10分）も案内します。

## 毎回
Zoom で対談（ゲストに「ラジオにしてもいいですか？」と聞いておく）→ Claude に
```
/radio
```
→「どこが面白かった？」にひとこと → 30分ほど待つ → stand.fm の下書きを見て「投稿」。

## 用意するもの
- Mac（Apple シリコン：M1 以降）。Windows はまだ
- Claude の有料プラン（Pro 以上）
- Zoom の有料プラン（クラウド録画）
- stand.fm のアカウント・VOICEVOX（どちらも無料）

## できること
1. Zoom のクラウド録画を取ってくる
2. 「ラジオにしていいですか」の了承が録音に入っているかを確かめる（無ければゲストの声は使わず、確認文を作って止まる）
3. 文字起こし → 企画案 → 台本（脳汁王子流：聴く人の今日の場面から入る・謎を置く・一枚の絵をくり返す）
4. 音声を組み立てる（冒頭の言葉 → フック → ジングル → 章ごとの問いかけ → ゲストの声 → ポイントの効果音 → 締め）
5. できた音声を聞き直して、読み間違いを直す
6. stand.fm の説明文を作って、下書きに保存する（「投稿する」は押しません）

## 決まりごと
- ゲストの声を使うのは、配信の了承が取れている回だけ
- 番組の冒頭に「この番組は、脳汁マーケティング研究所が、応援しています！」、説明文の最後に応援表記と URL が入ります
- VOICEVOX の声を使うので、説明文に「VOICEVOX:声の名前」を自動で入れます
- Zoom の鍵はチャットに貼らない（`~/ラジオ工場/.env` に置くだけ）

## 更新
```bash
claude plugin marketplace update noujiru-radio-factory
```

## 利用規約
無料で使って、あなたの番組を作れます（商用の番組も可）。書き換えたものの再配布・販売と、応援表記を外して使うことはできません。くわしくは [LICENSE.md](LICENSE.md)。
