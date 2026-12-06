import requests, os
from datetime import datetime, timezone, timedelta
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
CAP = 200000
def send(m):
    u = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(u, data={"chat_id": CHAT_ID, "text": m})
def ema(d, n):
    k = 2/(n+1)
    e = d[0]
    o = []
    for v in d:
        e = v*k + e*(1-k)
        o.append(e)
    return o
def rsi(c):
    df = [c[i]-c[i-1] for i in range(1, len(c))]
    last = df[-14:]
    g = sum([max(x, 0) for x in last])/14
    l = sum([max(-x, 0) for x in last])/14
    if l == 0: return 100
    return 100-(100/(1+g/l))
def adx(h, l, c):
    tr, pl, mi = [], [], []
    for i in range(1, len(c)):
        tr.append(max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1])))
        up = h[i]-h[i-1]
        dn = l[i-1]-l[i]
        pl.append(up if up > dn and up > 0 else 0)
        mi.append(dn if dn > up and dn > 0 else 0)
    ta = sum(tr[-14:])/14
    pa = sum(pl[-14:])/14
    ma = sum(mi[-14:])/14
    if ta == 0: return 0
    dp = pa/ta*100
    dm = ma/ta*100
    if dp+dm == 0: return 0
    return abs(dp-dm)/(dp+dm)*100
def gc(p, g):
    try:
        H = {"User-Agent": "Mozilla/5.0"}
        u = f"https://api.exchange.coinbase.com/products/{p}/candles?granularity={g}"
        r = requests.get(u, headers=H, timeout=15).json()
        if not isinstance(r, list): return None, None, None
        rows = sorted(r, key=lambda x: x[0])
        cl = [float(x[4]) for x in rows]
        hi = [float(x[2]) for x in rows]
        lo = [float(x[1]) for x in rows]
        return cl, hi, lo
    except: return None, None, None
def gf(s):
    try:
        r = requests.get("https://api.bybit.com/v5/market/tickers", params={"category": "linear", "symbol": s}, timeout=10).json()
        return float(r["result"]["list"][0]["fundingRate"])
    except: return 0
def gd(p):
    try:
        H = {"User-Agent": "Mozilla/5.0"}
        u = f"https://api.exchange.coinbase.com/products/{p}/candles?granularity=86400"
        r = requests.get(u, headers=H, timeout=15).json()
        if not isinstance(r, list): return None
        rows = sorted(r, key=lambda x: x[0])
        cl = [float(x[4]) for x in rows]
        return ema(cl, 200)[-1]
    except: return None
        def check(n, p, g, s, de):
    cl, hi, lo = gc(p, g)
    if cl is None or len(cl) < 210:
        print(n, "loi gia"); return
    price = cl[-1]
    rv = rsi(cl)
    e200 = ema(cl, 200)[-1]
    e50 = ema(cl, 50)[-1]
    ax = adx(hi, lo, cl)
    fund = gf(s)
    d200 = de if de else price
    trs = [max(hi[i]-lo[i], abs(hi[i]-cl[i-1]), abs(lo[i]-cl[i-1])) for i in range(1, len(cl))]
    atr = sum(trs[-14:])/14
    atrp = atr/price*100
    dist = abs(price-e50)/price*100
    jh = datetime.now(timezone(timedelta(hours=9))).hour
    if 2 <= jh <= 6: print(n, "gio chet - bo"); return
    if "6h" in n:
        if atrp < 0.8 or atrp > 2.5: print(n, "ATR xau - bo"); return
        if ax < 25: print(n, "ADX yeu - bo"); return
        if dist > 3: print(n, "duoi gia - bo"); return
        need, t1, t2, t3 = 5, 2, 4, 6
    elif "1h" in n:
        if atrp < 0.7 or atrp > 2.0: print(n, "ATR xau - bo"); return
        if ax < 22: print(n, "ADX yeu - bo"); return
        if dist > 2: print(n, "duoi gia - bo"); return
        need, t1, t2, t3 = 5, 1.5, 3, 4
    else:
        if atrp < 0.5 or atrp > 1.5: print(n, "ATR xau - bo"); return
        if ax < 20: print(n, "ADX yeu - bo"); return
        if dist > 1.5: print(n, "duoi gia - bo"); return
        need, t1, t2, t3 = 5, 1, 1.5, 2
    ls = sum([rv < 45, price > e200, price > e50, fund < 0.0002, price > d200, ax > 20])
    ss = sum([rv > 55, price < e200, price < e50, fund > -0.0002, price < d200, ax > 20])
    if rv < 30: ss = 0
    if rv > 70: ls = 0
    if price > d200 and ax > 25: ss = 0
    if price < d200 and ax > 25: ls = 0
    print(f"{n} {price:.0f} RSI:{rv:.1f} ADX:{ax:.1f} ATR:{atrp:.2f}% L:{ls}/6 S:{ss}/6")
    risk = atr*1.2
    rp = risk/price
    size = (CAP*0.01)/rp if rp > 0 else 0
    if ls >= need:
        send(f"LONG {n} {ls}/6\nGia:{price:.0f}\nSL:{price-risk:.0f}\nSize:{size:.0f} yen\nTP1:{price+risk*t1:.0f} 50%\nTP2:{price+risk*t2:.0f} 30%\nTP3:{price+risk*t3:.0f} 20%")
    elif ss >= need:
        send(f"SHORT {n} {ss}/6\nGia:{price:.0f}\nSL:{price+risk:.0f}\nSize:{size:.0f} yen\nTP1:{price-risk*t1:.0f} 50%\nTP2:{price-risk*t2:.0f} 30%\nTP3:{price-risk*t3:.0f} 20%")

dd = gd("BTC-USD")
check("BTC 6h", "BTC-USD", 21600, "BTCUSDT", dd)
check("BTC 1h", "BTC-USD", 3600, "BTCUSDT", dd)
jh = datetime.now(timezone(timedelta(hours=9))).hour
if 21 <= jh or jh <= 1:
    check("BTC 15m US", "BTC-USD", 900, "BTCUSDT", dd)
print("XONG")
