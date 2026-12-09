"""毎日の基礎情報メールを作る（通貨強弱・重要イベント・4ペアの月足/週足/日足チャート）。
使い方: python3 mail/build.py <出力フォルダ>
  入力: mail/history/*.csv（update.py が更新）, mail/events.csv
  出力: mail.html（メール本文, 画像は cid:EURUSD などで参照）, web.html（同じ内容を画像ファイル参照で）, <ペア>.png, subject.txt
モデルは何も読み込まない。重い処理はすべてここで済ませる。"""
import csv, json, os, sys, html, urllib.request, datetime as dt
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
JST = dt.timezone(dt.timedelta(hours=9))
CHART_PAIRS = [("EURUSD", "ユーロドル"), ("USDJPY", "ドル円"), ("GBPUSD", "ポンドドル"), ("AUDUSD", "豪ドル米ドル")]
# 各通貨の「対ドルの値打ち」: +1 なら XXXUSD、-1 なら USDXXX
CCY = {"USD": None, "EUR": ("EURUSD", 1), "JPY": ("USDJPY", -1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1),
       "NZD": ("NZDUSD", 1), "CAD": ("USDCAD", -1), "CHF": ("USDCHF", -1)}
JP = {"USD": "米ドル", "EUR": "ユーロ", "JPY": "円", "GBP": "ポンド", "AUD": "豪ドル", "NZD": "NZドル", "CAD": "加ドル", "CHF": "フラン"}
WINDOWS = [("月足", 21, "直近1か月"), ("週足", 5, "直近1週間"), ("日足", 1, "前日")]
DAY_LABEL = {"today": "今日（いままで）", "prev": "前日"}

for f in ["Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "TakaoGothic"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f; break


def load(sym):
    df = pd.read_csv(os.path.join(HERE, "history", sym + ".csv"), parse_dates=["date"]).set_index("date")
    # Yahoo の日足には時々ひげだけ飛んだ値があるので、実体から離れすぎたひげは切る
    rng = (df.h - df.l).rolling(60, min_periods=5).median().bfill()
    top, bot = df[["o", "c"]].max(axis=1), df[["o", "c"]].min(axis=1)
    df["h"] = df.h.where(df.h - top <= 6 * rng, top + rng)
    df["l"] = df.l.where(bot - df.l <= 6 * rng, bot - rng)
    return df


def resample(df, rule):
    g = df.resample(rule)
    return pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last()}).dropna()


# ---------- 通貨強弱 ----------
def strength(data):
    close = pd.DataFrame({s: d.c for s, d in data.items()}).dropna()
    import numpy as np
    lv = pd.DataFrame({c: (0.0 if v is None else v[1] * np.log(close[v[0]])) for c, v in CCY.items()}, index=close.index)
    out = {}
    for name, n, _ in WINDOWS:
        ch = (lv.iloc[-1] - lv.iloc[-1 - n]) * 100
        out[name] = (ch - ch.mean()).sort_values(ascending=False)
    return out, close.index[-1]


LINE_COL = {"USD": "#338ced", "EUR": "#e76624", "JPY": "#00a888", "GBP": "#9887ef", "AUD": "#d28e05",
            "NZD": "#e24d8b", "CAD": "#eb6263", "CHF": "#0aac23"}
HIST = [("MS", 12, "過去12か月の流れ（月足）"), ("W-FRI", 13, "過去3か月の流れ（週足）"), ("D", 20, "過去20日の流れ（日足）")]


BG, PANEL, GRID, TXT, SUB = "#0f1420", "#161c2b", "#252d40", "#e8ecf4", "#8a94a8"
UP, DN, MLV, WLV = "#26a69a", "#ef5350", "#4da3ff", "#ffb74d"
STRONG, WEAK = "#3d8bff", "#ff5a6a"


def _dark(ax):
    ax.set_facecolor(PANEL)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.tick_params(colors=SUB, length=0)


def _header(fig, title, sub):
    fig.patches.append(matplotlib.patches.Rectangle((0, 0.955), 1, 0.045, transform=fig.transFigure, color="#1d2740", zorder=-1))
    fig.text(0.03, 0.977, title, fontsize=20, fontweight="bold", color=TXT, va="center")
    fig.text(0.97, 0.977, sub, fontsize=12, color=SUB, va="center", ha="right")


def strength_chart(data, st, out):
    """3段（月足・週足・日足）。上=今の強弱（青=強い・赤=弱い）、下=強弱の推移の線（端に通貨名）。暗い背景"""
    import numpy as np
    close = pd.DataFrame({s: d.c for s, d in data.items()}).dropna()
    lv = pd.DataFrame({c: (0.0 if v is None else v[1] * np.log(close[v[0]])) for c, v in CCY.items()}, index=close.index)
    lv = lv.sub(lv.mean(axis=1), axis=0) * 100
    fig, a6 = plt.subplots(6, 1, figsize=(6.4, 16), facecolor=BG,
                           gridspec_kw=dict(height_ratios=[0.95, 1, 0.95, 1, 0.95, 1], hspace=0.36))
    _header(fig, "通貨の強弱", f"{close.index[-1]:%Y/%m/%d}まで")
    for r, ((name, _, desc), (rule, n, htitle)) in enumerate(zip(WINDOWS, HIST)):
        v = st[name][::-1]; ax = a6[2 * r]; _dark(ax)
        m = max(abs(v.values).max(), 0.05) * 1.45
        ax.hlines(range(8), 0, [m * 1.0 if x > 0 else -m for x in v.values], color="#1b2233", linewidth=13).set_capstyle("round")
        lc = ax.hlines(range(8), 0, v.values, color=[STRONG if x > 0 else WEAK for x in v.values], linewidth=13)
        lc.set_capstyle("round")
        ax.axvline(0, color=SUB, linewidth=0.8, alpha=0.6)
        ax.set_xlim(-m * 1.08, m * 1.08); ax.set_ylim(-0.7, 7.7)
        for i, (c, x) in enumerate(v.items()):
            big = i in (0, 7)
            ax.text(-m * 1.02 if x > 0 else m * 1.02, i, JP[c], ha="left" if x > 0 else "right", va="center",
                    fontsize=13 if big else 11.5, color=TXT if big else "#c3c9d6", fontweight="bold" if big else "normal")
            ax.text(x + (m * 0.05 if x > 0 else -m * 0.05), i, f"{x:+.1f}%", ha="left" if x > 0 else "right", va="center",
                    fontsize=10, color=STRONG if x > 0 else WEAK, fontweight="bold")
        ax.set_yticks([]); ax.set_xticks([])
        ax.set_title(f"  {name}　{desc}", loc="left", fontsize=15, fontweight="bold", color=TXT, pad=8)
        # 推移
        if rule != "D":
            real = pd.Series(lv.index, index=lv.index).resample(rule).last().dropna()
            h = lv.resample(rule).last().dropna(); h.index = real.loc[h.index].values
        else:
            h = lv
        h = h.tail(n + 1); h = h - h.iloc[0]
        ax = a6[2 * r + 1]; _dark(ax); order = h.iloc[-1].sort_values(ascending=False)
        x = range(len(h))
        for c in order.index[::-1]:
            hl = c in (order.index[0], order.index[-1])
            if hl: ax.plot(x, h[c].values, color=LINE_COL[c], linewidth=7, alpha=0.18, solid_capstyle="round")
            ax.plot(x, h[c].values, color=LINE_COL[c], linewidth=2.6 if hl else 1.2, alpha=1 if hl else 0.55, solid_capstyle="round")
            if hl: ax.scatter([len(h) - 1], [h[c].values[-1]], s=30, color=LINE_COL[c], zorder=5, edgecolors=PANEL, linewidths=1.5)
        ys = list(order.values); span = (max(ys) - min(ys)) or 1; gap = span * 0.105; pos = []
        for y in ys: pos.append(min(y, pos[-1] - gap) if pos else y)
        if pos[-1] < min(ys): pos = [p + (min(ys) - pos[-1]) / 2 for p in pos]
        for i, (c, y) in enumerate(zip(order.index, pos)):
            ax.text(len(h) - 1 + len(h) * 0.03, y, JP[c], color=LINE_COL[c], fontsize=11, va="center",
                    fontweight="bold" if i in (0, 7) else "normal")
        ax.axhline(0, color=SUB, linewidth=0.7, alpha=0.5)
        ax.set_xlim(-0.3, len(h) - 1 + len(h) * 0.22)
        fmt = "%y/%m" if rule == "MS" else "%m/%d"
        idx = [0, len(h) // 2, len(h) - 1]
        ax.set_xticks(idx); ax.set_xticklabels([h.index[i].strftime(fmt) for i in idx], fontsize=10)
        ax.tick_params(axis="y", labelsize=9); ax.set_yticks([])
        ax.grid(axis="y", color=GRID, linewidth=0.6)
        ax.set_title(f"  {htitle}", loc="left", fontsize=11, color=SUB, pad=4)
    fig.text(0.03, 0.008, "8通貨の平均と比べた上がり下がり（%）。線は上にあるほど強い。", fontsize=10, color=SUB)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.935, bottom=0.03)
    fig.savefig(os.path.join(out, "STRENGTH.png"), dpi=90, facecolor=BG)
    plt.close(fig)


def cell_color(v):
    a = min(abs(v) / 1.5, 1) * 0.55 + 0.08
    return f"rgba(37,125,224,{a:.2f})" if v > 0 else f"rgba(236,70,71,{a:.2f})"


def strength_html(st):
    th = "".join(f'<th style="padding:5px 4px;font-size:13px;background:#f2f2f2">{n}<br><span style="font-weight:normal;font-size:11px;color:#666">{d}</span></th>' for n, _, d in WINDOWS)
    rows = ""
    for i in range(8):
        tds = ""
        for name, _, _ in WINDOWS:
            c, v = st[name].index[i], st[name].iloc[i]
            tds += (f'<td style="padding:5px 6px;background:{cell_color(v)};font-size:13px;line-height:1.25">'
                    f'<b>{JP[c]}</b><br><span style="font-size:11px">{v:+.2f}%</span></td>')
        rows += f'<tr><td style="padding:5px 6px;color:#888;font-size:12px;text-align:center">{i + 1}</td>{tds}</tr>'
    return (f'<table cellspacing="2" style="border-collapse:separate;width:100%;max-width:640px">'
            f'<tr><th style="font-size:11px;color:#888">順位</th>{th}</tr>{rows}</table>')


def summary(st):
    m, w, d = (st[n] for n, _, _ in WINDOWS)
    strong = [c for c in m.index[:3] if c in w.index[:3]]
    weak = [c for c in m.index[-3:] if c in w.index[-3:]]
    s = []
    if strong: s.append("月足・週足とも強い: " + "・".join(JP[c] for c in strong))
    if weak: s.append("月足・週足とも弱い: " + "・".join(JP[c] for c in weak))
    s.append(f"{WINDOWS[2][2].split('（')[0]}いちばん強い: {JP[d.index[0]]}、弱い: {JP[d.index[-1]]}")
    return s


# ---------- 節目の水平線 ----------
def pivots(df, k):
    h, l = df.h.values, df.l.values; out = []
    for i in range(k, len(df) - k):
        if h[i] == max(h[i - k:i + k + 1]): out.append(h[i])
        if l[i] == min(l[i - k:i + k + 1]): out.append(l[i])
    return out


def levels(df, k, tol, price, n_side):
    """山・谷の値を近いものどうしでまとめ、今の値段に近い順に上下 n_side 本ずつ返す（触れた回数が多いほど太く）"""
    pts = sorted(pivots(df, k)); groups = []
    for p in pts:
        if groups and p - groups[-1][-1] <= tol: groups[-1].append(p)
        else: groups.append([p])
    lv = [(sum(g) / len(g), len(g)) for g in groups]
    up = sorted([x for x in lv if x[0] > price], key=lambda x: x[0])[:n_side]
    dn = sorted([x for x in lv if x[0] <= price], key=lambda x: -x[0])[:n_side]
    return up + dn


# ---------- チャート ----------
def candles(ax, df, title, lines, digits):
    _dark(ax)
    x = range(len(df)); up = df.c >= df.o
    col = [UP if u else DN for u in up]
    ax.vlines(x, df.l, df.h, color=col, linewidth=0.9)
    ax.bar(x, (df.c - df.o).abs().clip(lower=(df.h - df.l).median() * 0.02), bottom=df[["o", "c"]].min(axis=1),
           color=col, width=0.72, linewidth=0)
    lo, hi = df.l.min(), df.h.max(); pad = (hi - lo) * 0.06
    ax.set_ylim(lo - pad, hi + pad)
    shown = []
    for price, kind, cnt in lines:
        if not (lo - pad < price < hi + pad): continue
        c = MLV if kind == "月" else WLV
        ax.axhline(price, color=c, linewidth=1.0 + 0.5 * min(cnt - 1, 3) if kind == "月" else 0.9,
                   linestyle="-" if kind == "月" else "--", alpha=0.85)
        if any(abs(price - q) < (hi - lo) * 0.035 for q in shown): continue
        shown.append(price)
        ax.text(len(df) + 0.3, price, f"{kind} {price:.{digits}f}", color=BG, fontsize=8.5, va="center", ha="left", fontweight="bold",
                bbox=dict(facecolor=c, edgecolor="none", boxstyle="round,pad=0.25"))
    last = df.c.iloc[-1]
    ax.axhline(last, color=TXT, linewidth=0.6, linestyle=":", alpha=0.7)
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=TXT, pad=6)
    ax.set_xlim(-1, len(df) + 0.5)
    step = max(len(df) // 6, 1); idx = list(range(0, len(df), step))
    fmt = "%Y" if "月足" in title else "%Y/%m" if "週足" in title else "%m/%d"
    ax.set_xticks(idx); ax.set_xticklabels([df.index[i].strftime(fmt) for i in idx], fontsize=9)
    ax.tick_params(axis="y", labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.6)


def chart(sym, jp, d, out):
    digits = 3 if sym.endswith("JPY") else 5
    m, w = resample(d, "MS"), resample(d.loc[d.index[-1] - pd.Timedelta(days=365 * 6):], "W-FRI")
    price = d.c.iloc[-1]
    mr, wr = (m.h - m.l).tail(60).mean(), (w.h - w.l).tail(104).mean()
    lines = [(p, "月", n) for p, n in levels(m, 3, mr * 0.25, price, 3)]
    lines += [(p, "週", n) for p, n in levels(w.tail(156), 3, wr * 0.3, price, 2)
              if all(abs(p - q) > wr * 0.3 for q, _, _ in lines)]
    fig, axs = plt.subplots(3, 1, figsize=(8, 11), facecolor=BG, gridspec_kw=dict(hspace=0.24))
    chg = (d.c.iloc[-1] / d.c.iloc[-2] - 1) * 100
    _header(fig, f"{sym[:3]}/{sym[3:]}  {jp}", f"{price:.{digits}f}  （前日比 {chg:+.2f}%）")
    candles(axs[0], m.tail(72), "月足", lines, digits)
    candles(axs[1], w.tail(78), "週足", lines, digits)
    candles(axs[2], d.tail(90), "日足", lines, digits)
    fig.text(0.03, 0.008, "青の線＝月足の節目（太いほど何度も止まった）　橙の点線＝週足の節目　白の点線＝今の値段", fontsize=9, color=SUB)
    fig.subplots_adjust(left=0.08, right=0.86, top=0.925, bottom=0.04)
    fig.savefig(os.path.join(out, sym + ".png"), dpi=90, facecolor=BG)
    plt.close(fig)
    return price, digits


# ---------- 重要イベント ----------
FF_KEEP = {("USD", "Non-Farm Employment Change"): "米雇用統計", ("USD", "CPI m/m"): "米CPI（消費者物価）",
           ("USD", "Federal Funds Rate"): "FOMC 政策金利発表", ("JPY", "BOJ Policy Rate"): "日銀 政策金利発表",
           ("EUR", "Main Refinancing Rate"): "ECB 政策金利発表", ("GBP", "Official Bank Rate"): "英中銀 政策金利発表",
           ("AUD", "Cash Rate"): "豪中銀 政策金利発表"}
CTRY = {"USD": "米国", "JPY": "日本", "EUR": "ユーロ", "GBP": "英国", "AUD": "豪州"}


def events(today, days=14):
    ev = []
    with open(os.path.join(HERE, "events.csv")) as f:
        for r in csv.DictReader(x for x in f if not x.startswith("#")):
            ev.append((dt.date.fromisoformat(r["date"]), r["time"], r["country"], r["name"]))
    # 今週分は ForexFactory の週間カレンダーでも確認（時刻の変更や英・豪の中銀を拾う）。取れなくても止めない
    try:
        req = urllib.request.Request("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers={"User-Agent": "Mozilla/5.0"})
        for e in json.load(urllib.request.urlopen(req, timeout=20)):
            name = FF_KEEP.get((e.get("country"), e.get("title")))
            if not name: continue
            t = dt.datetime.fromisoformat(e["date"]).astimezone(JST)
            key = name[:4]
            ev = [x for x in ev if not (x[0] == t.date() and x[3][:4] == key) and not (abs((x[0] - t.date()).days) <= 1 and x[3][:4] == key)]
            ev.append((t.date(), t.strftime("%-H:%M"), CTRY[e["country"]], name))
    except Exception as e:
        print("calendar feed skipped:", e, file=sys.stderr)
    return sorted([x for x in ev if today <= x[0] <= today + dt.timedelta(days)], key=lambda x: (x[0], x[1].zfill(5)))


def events_html(ev, today):
    if not ev: return '<p style="color:#666">この2週間は大きな予定なし</p>'
    wd = "月火水木金土日"; rows = ""
    for d, t, c, n in ev:
        hot = d <= today + dt.timedelta(1)
        bg = "#fff4d6" if hot else "#fff"
        rows += (f'<tr style="background:{bg}"><td style="padding:5px 8px;white-space:nowrap;font-size:14px">'
                 f'{"<b>" if hot else ""}{d.month}/{d.day}（{wd[d.weekday()]}）{t}{"</b>" if hot else ""}</td>'
                 f'<td style="padding:5px 8px;font-size:12px;color:#666">{html.escape(c)}</td>'
                 f'<td style="padding:5px 8px;font-size:14px">{html.escape(n)}</td></tr>')
    return f'<table style="border-collapse:collapse;width:100%;max-width:640px">{rows}</table>'


# ---------- まとめ ----------
def main(out):
    os.makedirs(out, exist_ok=True)
    data = {s: load(s) for s in ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCAD", "USDCHF"]}
    st, last = strength(data)
    now = dt.datetime.now(JST); today = now.date()
    WINDOWS[2] = ("日足", 1, DAY_LABEL["today" if last.date() == today else "prev"])
    ev = events(today)
    strength_chart(data, st, out)
    charts = []
    for sym, jp in CHART_PAIRS:
        price, digits = chart(sym, jp, data[sym], out)
        charts.append((sym, jp, price, digits))
    wd = "月火水木金土日"
    subject = f"FX基礎情報 {today.month}/{today.day}（{wd[today.weekday()]}）"
    head = (f'<div style="font-family:-apple-system,Helvetica,Arial,sans-serif;color:#222;max-width:660px">'
            f'<h2 style="margin:0 0 4px;font-size:18px">{subject}</h2>'
            f'<p style="margin:0 0 12px;font-size:12px;color:#888">{last:%Y/%m/%d} までの日足で計算</p>'
            f'<ul style="margin:0 0 12px;padding-left:18px;font-size:14px">' + "".join(f"<li>{html.escape(x)}</li>" for x in summary(st)) + "</ul>"
            f'<h3 style="font-size:16px;margin:16px 0 6px">通貨の強弱</h3>@@STRENGTH@@'
            f'<h3 style="font-size:16px;margin:18px 0 6px">これから2週間の重要イベント（日本時間）</h3>{events_html(ev, today)}'
            f'<h3 style="font-size:16px;margin:18px 0 6px">チャート</h3>'
            f'<p style="font-size:13px;margin:0 0 6px">' + "　".join(f"{jp} {p:.{dg}f}" for _, jp, p, dg in charts) + "</p>")
    tail = '<p style="font-size:11px;color:#999">毎日のデータは差分だけ取り足して作っています。</p></div>'
    imgs = lambda src: "".join(f'<p style="margin:10px 0"><img src="{src(s)}" alt="{jp}" style="width:100%;max-width:640px"></p>' for s, jp, _, _ in charts)
    simg = lambda src: f'<p style="margin:0 0 8px"><img src="{src}" alt="通貨の強弱" style="width:100%;max-width:640px"></p>'
    open(os.path.join(out, "mail.html"), "w").write(head.replace("@@STRENGTH@@", simg("cid:STRENGTH")) + imgs(lambda s: f"cid:{s}") + tail)
    open(os.path.join(out, "web.html"), "w").write(f"<!DOCTYPE html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>{subject}</title>" + head.replace("@@STRENGTH@@", simg("STRENGTH.png")) + imgs(lambda s: f"{s}.png") + tail)
    open(os.path.join(out, "subject.txt"), "w").write(subject)
    print(subject, "| events", len(ev), "| last bar", last.date())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "mail/out")
