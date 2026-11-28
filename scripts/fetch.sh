#!/bin/sh
# Yahoo Finance から11ペアの1時間足（1年分）を取る。使い方: sh fetch.sh <置き場>
mkdir -p "$1"
for s in USDJPY EURUSD GBPUSD AUDUSD USDCHF USDCAD EURJPY GBPJPY AUDJPY EURGBP EURCHF; do
  curl -s -m 30 -A "Mozilla/5.0" "https://query1.finance.yahoo.com/v8/finance/chart/$s=X?range=1y&interval=1h" -o "$1/h_$s.json"
done
