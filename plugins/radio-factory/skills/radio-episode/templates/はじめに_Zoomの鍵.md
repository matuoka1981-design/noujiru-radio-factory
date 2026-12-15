# はじめに：Zoom の鍵を1回だけ入れる（あなたの作業はここだけ・5分）

Zoom の録画を自動で取ってくるために、Zoom に「Server-to-Server OAuth アプリ」を1つ作ります。
**鍵はチャットに貼らないでください。** `.env` ファイルに貼るだけです。

## 1. アプリを作る
1. https://marketplace.zoom.us/ にいつもの Zoom でログイン
2. 右上「Develop」→「Build App」→ **Server-to-Server OAuth App** →「Create」
3. 名前は「ラジオ工場」など何でもよい

## 2. 鍵を `.env` に貼る
「App Credentials」に出る3つを、`~/ラジオ工場/.env` の `=` のうしろに貼って保存。
```
ZOOM_ACCOUNT_ID=（Account ID）
ZOOM_CLIENT_ID=（Client ID）
ZOOM_CLIENT_SECRET=（Client Secret）
```
（`.env` は `radio.py init` で作られます。）

## 3. Scopes（読める範囲）を足す
「Scopes」→「+ Add Scopes」で、次を検索してチェック：
- `cloud_recording:read:list_user_recordings:admin`（録画の一覧）
- `cloud_recording:read:list_recording_files:admin`（録画のファイル）
- `user:read:user:admin`（自分のユーザー情報）

画面が古い形式なら `recording:read:admin` と `user:read:admin` の2つで同じです。

## 4. Activate
「Information」でメールアドレスなどを入れ、「Activation」→ **Activate your app**。

## 5. Zoom の録画設定（1回だけ・もうオンなら不要）
Zoom の「設定」→「記録」→ クラウド記録で、
- **音声のみのファイル** をオン（m4a が付く）
- **音声トランスクリプト** をオン（文字起こし vtt が付く）

---
ここまでできたら Claude に「鍵入れた」と言うだけ。あとは Claude が
`radio.py zoom check` で確かめて、録画一覧を出します。
