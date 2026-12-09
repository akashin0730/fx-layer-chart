"""日足の履歴を更新する。初回だけ2004年からの全期間を取り、以後は直近1か月分だけ取って上書き・追記する。
使い方: python3 mail/update.py   （mail/history/<ペア>.csv を更新）"""
import csv, json, os, sys, time, urllib.request, datetime as dt

SYMS = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCAD", "USDCHF"]
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history")
UA = {"User-Agent": "Mozilla/5.0"}

def fetch(sym, q):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}=X?{q}&interval=1d"
    for i in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))["chart"]["result"][0]
            break
        except Exception as e:
            print(sym, "retry", e, file=sys.stderr); time.sleep(3 * (i + 1))
    else:
        return {}
    q0 = r["indicators"]["quote"][0]; out = {}
    for k, t in enumerate(r.get("timestamp", [])):
        o, h, l, c = (q0[x][k] for x in ("open", "high", "low", "close"))
        if None in (o, h, l, c) or min(o, h, l, c) <= 0: continue
        d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
        if d.weekday() >= 5: continue
        out[d.isoformat()] = (o, max(h, o, c), min(l, o, c), c)
    return out

def main():
    os.makedirs(DIR, exist_ok=True)
    for s in SYMS:
        p = os.path.join(DIR, s + ".csv"); rows = {}
        if os.path.exists(p):
            with open(p) as f:
                for r in csv.DictReader(f): rows[r["date"]] = tuple(float(r[k]) for k in "ohlc")
        new = fetch(s, "range=1mo" if len(rows) > 1000 else "period1=1072915200&period2=%d" % (time.time() + 86400))
        rows.update(new)
        with open(p, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["date", "o", "h", "l", "c"])
            for d in sorted(rows): w.writerow([d] + [f"{v:.5f}" for v in rows[d]])
        print(s, len(rows), "rows, +", len(new), "fetched, last", max(rows) if rows else "-")

if __name__ == "__main__":
    main()
