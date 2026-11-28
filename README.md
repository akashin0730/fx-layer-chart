# FXレイヤーチャート

公開URL: https://akashin0730.github.io/fx-layer-chart/

11通貨ペアの日足・1時間足ローソク足に、20/75本線（角度つき）、トレンドの通り道、20日の高値・安値、明日の値幅の目安、勢いの日、節目、IFOCO案（夜22時アラートのルール）を重ねて見る静的ページ。趣味用。投資助言ではありません。

## データ
- Yahoo Finance の1時間足（登録不要）。日足は1時間足をNYクローズ（NY時間17時）区切りでまとめたもの。
- GitHub Actions（`.github/workflows/update.yml`）が平日の日本時間 21:50 と 翌朝 7:20 に `data.json` を更新する。Actions タブの「Run workflow」で手動更新もできる。

## ファイル
- `index.html`：画面（`data.json` を読む）
- `scripts/fetch.sh`：Yahoo から取得 / `scripts/build_candle.py`：`data.json` を作る
