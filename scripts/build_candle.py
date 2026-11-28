"""ローソク足レイヤーチャートのデータ作成（Yahoo Finance の1時間足から）。
使い方: python3 build_candle.py <Yahoo JSONの置き場> <出力data.json>（ページ本体は ローソク足チャート.html、data.json を読む）
  置き場には h_USDJPY.json など（chart API, range=1y, interval=1h）を置く。
日足は1時間足をまとめて作る。1日の区切りはNYクローズ（NY時間17時＝日本時間 冬7時・夏6時）で、
みんなのFXなど国内業者の日足と同じ区切り。日付はその日の日本時間の朝の日付ではなく「取引日」（NY17時の翌日側）。
"""
import json, sys, os, datetime as dt
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York")
PAIRS = [("USD/JPY",.01),("EUR/USD",.0001),("GBP/USD",.0001),("AUD/USD",.0001),("USD/CHF",.0001),("USD/CAD",.0001),
         ("EUR/JPY",.01),("GBP/JPY",.01),("AUD/JPY",.01),("EUR/GBP",.0001),("EUR/CHF",.0001)]
H_DAYS = 45      # 1時間足で持つ日数（表示は最大10日、残りは線の計算用）
D_DAYS = 230
src, out = sys.argv[1:3]
res = {}; asof = None
for name, pip in PAIRS:
    r = json.load(open(os.path.join(src, "h_" + name.replace("/", "") + ".json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]; nd = 3 if pip == .01 else 5
    bars = []
    for i, t in enumerate(r["timestamp"]):
        o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
        if None in (o, h, l, c) or (o == h == l == c): continue   # 空の足・週末の1本だけの足は捨てる
        ny = dt.datetime.fromtimestamp(t, NY)
        day = (ny + dt.timedelta(hours=7)).date()                     # NY17時で日付が変わる
        if day.weekday() >= 5: continue
        bars.append((t // 3600, day.isoformat(), o, h, l, c))
    # 日足
    days = []
    for b in bars:
        if not days or days[-1][0] != b[1]: days.append([b[1], b[2], b[3], b[4], b[5]])
        else:
            d = days[-1]; d[2] = max(d[2], b[3]); d[3] = min(d[3], b[4]); d[4] = b[5]
    days = days[-D_DAYS:]
    keep = {d[0] for d in days[-H_DAYS:]}; hb = [b for b in bars if b[1] in keep]
    di = {d[0]: i for i, d in enumerate(days)}
    R = lambda xs: [round(x, nd) for x in xs]
    res[name] = dict(pip=pip,
        d=dict(t=[d[0] for d in days], o=R(d[1] for d in days), h=R(d[2] for d in days), l=R(d[3] for d in days), c=R(d[4] for d in days)),
        h=dict(t0=hb[0][0], t=[b[0] - hb[0][0] for b in hb], di=[di[b[1]] for b in hb],
               o=R(b[2] for b in hb), h=R(b[3] for b in hb), l=R(b[4] for b in hb), c=R(b[5] for b in hb)))
    last = dt.datetime.fromtimestamp(hb[-1][0] * 3600 + 3600, ZoneInfo("Asia/Tokyo"))
    asof = max(asof or last, last)
D = dict(asof=asof.strftime("%Y/%m/%d %H:%M"), pairs=res)
json.dump(D, open(out, "w"), separators=(",", ":"))
print(D["asof"], {n: (len(p["d"]["t"]), len(p["h"]["t"]), p["d"]["t"][-1]) for n, p in res.items()})
