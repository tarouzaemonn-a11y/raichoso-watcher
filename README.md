# 雷鳥荘 空室チェック → LINE通知

雷鳥荘（てなわん予約システム）の 2026年11月21日 の空室ページを
GitHub Actionsで15分おきに自動チェックし、状態が変化したら
（＝満室ではなさそうになったら）LINEに通知します。

※ LINE Notifyは2025年3月に終了しているため、本ツールは
**LINE Messaging API（LINE公式アカウント）** を使います。

---

## 1. このリポジトリをGitHubにアップロードする

1. GitHubで新しいリポジトリを作成（Private推奨）
2. このフォルダの中身一式（`check_availability.py` / `requirements.txt` /
   `.github/workflows/check.yml` / `README.md`）をそのリポジトリにpush

```bash
git init
git add .
git commit -m "init"
git branch -M main
git remote add origin https://github.com/あなたのユーザー名/リポジトリ名.git
git push -u origin main
```

---

## 2. LINE公式アカウント（Messaging API）を作る

1. https://developers.line.biz/ja/ にアクセスし、LINEアカウントでログイン
2. 「新規プロバイダー作成」→ プロバイダー名を適当に決めて作成
3. そのプロバイダーの中で「Messaging API」チャネルを新規作成
   （チャネル名・業種などは個人利用でOK、業種は「個人」でも作成できます）
4. 作成したチャネルの管理画面 →「Messaging API設定」タブを開く
5. ページ下部の「チャネルアクセストークン（長期）」の「発行」ボタンを押し、
   表示されたトークンをコピーしておく（これが `LINE_CHANNEL_ACCESS_TOKEN`）
6. 同じ画面にQRコードが表示されているので、**自分のLINEアプリでそのQRコードを
   読み取り、このBotを友だち追加**しておく（これをしないと通知が届きません）
7. 「応答メッセージ」機能は使わないので、Messaging API設定内の
   「応答メッセージ」をオフ、「Webhookの利用」もオフのままでOK

---

## 3. GitHubリポジトリにSecretsを登録する

1. GitHubのリポジトリページ →「Settings」→「Secrets and variables」→「Actions」
2. 「New repository secret」から以下を1つ登録
   - Name: `LINE_CHANNEL_ACCESS_TOKEN`
   - Value: 手順2-5でコピーしたトークン

---

## 4. 動作確認

1. リポジトリの「Actions」タブ →「雷鳥荘 空室チェック」ワークフローを選択
2. 「Run workflow」から手動実行（`debug` を `true` にすると、取得したHTMLを
   Artifactとしてダウンロードできるので、判定がおかしい時の確認に使えます）
3. 実行ログの `[判定結果] ...` を確認
4. 状態が変化した場合はLINEにメッセージが届きます

実行後、`state.json` がリポジトリに自動コミットされ、次回以降は
「前回と状態が変わった時だけ」通知されるようになります。
（＝満室のままなら通知は来ません。「空きかも」「不明」に変わった瞬間に届きます）

---

## 5. 注意点・カスタマイズ

- **チェック頻度**：`.github/workflows/check.yml` の `cron: "*/15 * * * *"` を
  変更すれば頻度を調整できます。ただしGitHub Actionsの無料枠には実行時間の
  上限があり、また相手サイトへの負荷も考慮し、あまり高頻度（数分おき等）に
  しすぎないことをおすすめします。
- **判定ロジック**：雷鳥荘のページを実際にクロールできない環境で作成したため、
  `check_availability.py` 内の `UNAVAILABLE_KEYWORDS` / `AVAILABLE_KEYWORDS`
  はページの一般的な言い回し（「満室」「予約する」など）から推測したものです。
  もし通知が来ない／逆に毎回「unknown」で通知が来る場合は、手順4の
  debugモードでHTMLを取得し、実際の文言に合わせてキーワードを調整してください。
  （そのHTMLを共有していただければ、判定ロジックを正確なものに直せます）
- **日付の変更**：別の日付をチェックしたい場合は `check.yml` 内の `TARGET_YM`
  （西暦下2桁+月2桁、例:2611=2026年11月）と `TARGET_D`（日）を変更してください。
- サイトの利用規約に沿って、常識的な範囲での利用をお願いします。
