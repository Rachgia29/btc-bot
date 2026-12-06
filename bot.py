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
