# 静かなFXチャート

公開URL: https://akashin0730.github.io/fx-layer-chart/

11通貨ペアの日足・1時間足ローソク足に、20/75本線（角度つき）、トレンドの通り道、20日の高値・安値、明日の値幅の目安、勢いの日、節目、IFOCO案（夜22時アラートのルール）を重ねて見る静的ページ。趣味用。投資助言ではありません。

## データ
- Yahoo Finance の1時間足（登録不要）。日足は1時間足をNYクローズ（NY時間17時）区切りでまとめたもの。
- GitHub Actions（`.github/workflows/update.yml`）が平日の日本時間 21:50 と 翌朝 7:20 に `data.json` を更新する。Actions タブの「Run workflow」で手動更新もできる。

## ファイル
- `index.html`：画面（`data.json` を読む）
- `scripts/fetch.sh`：Yahoo から取得 / `scripts/build_candle.py`：`data.json` を作る

## 毎日の基礎情報メール（mail/）
- `mail/history/*.csv` … 7ペアの日足（2004年〜）。一度だけ全部取り、以後 `update.py` が直近1か月分だけ取り足す。
- `mail/build.py` … 通貨強弱（8通貨・月足/週足/日足）、重要イベント（`mail/events.csv`＋今週分はForexFactory）、4ペアの月足・週足・日足チャート（節目の水平線つき）を `mail/latest/` に作る。
- `mail/send.py` … リポジトリの Secrets に `GMAIL_USER` と `GMAIL_APP_PASSWORD`（Gmailのアプリパスワード）があればそのまま送信。
- `.github/workflows/daily-mail.yml` … 平日朝に上の3つを実行。最新版は Pages の `mail/latest/web.html` でも見られる。
