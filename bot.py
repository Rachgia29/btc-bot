# bot.py - Chạy 24/7 trên VPS, không cần mở Chrome
import requests
import json
import time
from datetime import datetime

TELE_TOKEN = "8911286750:AAEVDqA9-6JzVOE66ZLLift3a00lnbfTzuU"
CHAT_ID = "8558952948"

HEADERS = {"User-Agent": "Mozilla/5.0"}
LAST_SIGNAL = ""

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def get_okx(url, params):
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=15)
        txt = r.text.strip()
        if r.status_code != 200 or not txt.startswith("{"):
            return None
        j = json.loads(txt)
        if j.get("code") != "0":
            return None
        return j["data"]
    except:
        return None

def send(msg):
    try:
        requests.post(f"https://api.telegram.org/bot{TELE_TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": msg}, timeout=10)
    except Exception as e:
        log(f"Loi gui Telegram: {e}")

def ema(closes, length):
    if len(closes) < length: return closes[-1]
    k = 2 / (length + 1)
    e = closes[0]
    for c in closes[1:]:
        e = c * k + e * (1 - k)
    return e

def rsi(closes, length=14):
    if len(closes) < length + 1: return 50
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i-1]
        gains.append(max(d, 0)); losses.append(max(-d, 0))
    ag = sum(gains[-length:]) / length
    al = sum(losses[-length:]) / length
    if al == 0: return 100
    rs = ag / al
    return 100 - (100 / (1 + rs))

def candles(bar, limit):
    d = get_okx("https://www.okx.com/api/v5/market/candles",
                {"instId":"BTC-USDT-SWAP","bar":bar,"limit":str(limit)})
    if not d: return []
    d = d[::-1]
    return [{"high": float(c[2]), "low": float(c[3]), "close": float(c[4]), "vol": float(c[5])} for c in d]

def check_once():
    global LAST_SIGNAL
    d1 = get_okx("https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio",
                 {"ccy":"BTC","period":"5m","limit":"1"})
    if not d1: log("Khong lay duoc L/S"); return
    first = d1[0]
    ls = float(first[1]) if isinstance(first, list) else float(first["longShortRatio"])

    d2 = get_okx("https://www.okx.com/api/v5/public/funding-rate", {"instId":"BTC-USDT-SWAP"})
    funding = float(d2[0].get("fundingRate", 0))*100 if d2 else 0

    d3 = get_okx("https://www.okx.com/api/v5/public/open-interest", {"instId":"BTC-USDT-SWAP"})
    oi = float(d3[0].get("oi", d3[0].get("openInterest", 0))) if d3 else 0

    doi = get_okx("https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history",
                  {"ccy":"BTC","period":"1H","limit":"2"})
    oi_chg = 0
    try:
        if doi and len(doi) >= 2:
            oi_now = float(doi[0][1]) if isinstance(doi[0], list) else float(doi[0].get("oi", 0))
            oi_old = float(doi[1][1]) if isinstance(doi[1], list) else float(doi[1].get("oi", 0))
            if oi_old > 0: oi_chg = (oi_now - oi_old) / oi_old * 100
    except: oi_chg = 0

    d4 = get_okx("https://www.okx.com/api/v5/market/ticker", {"instId":"BTC-USDT-SWAP"})
    price = float(d4[0].get("last", 0)) if d4 else 0

    h4 = candles("4H", 60)
    m15 = candles("15m", 60)
    if not h4 or not m15: log("Khong lay duoc nen"); return
    h4_closes = [x["close"] for x in h4]
    m15_closes = [x["close"] for x in m15]
    ema200 = ema(h4_closes, 50)
    res = max([x["high"] for x in h4[-50:]])
    sup = min([x["low"] for x in h4[-50:]])
    rsi15 = rsi(m15_closes, 14)
    rsi_prev = rsi(m15_closes[:-1], 14)
    swept_high = max([x["high"] for x in m15[-20:]]) > res and price < res
    swept_low = min([x["low"] for x in m15[-20:]]) < sup and price > sup
    near_res = price >= res * 0.995
    near_sup = price <= sup * 1.005

    log(f"L/S {ls:.2f} | Fund {funding:.4f}% | OI {oi:,.0f} ({oi_chg:+.1f}%) | Gia {price:,.0f} | RSI15 {rsi15:.0f} | Res {res:,.0f} Sup {sup:,.0f}")

    short_score, short_why = 0, []
    if ls > 1.3: short_score += 1; short_why.append(f"L/S {ls:.2f}>1.3")
    if funding > 0.05: short_score += 1; short_why.append(f"Fund {funding:.3f}% >0.05%")
    if near_res or swept_high: short_score += 1; short_why.append("O khang cu / Quet dinh")
    if rsi15 > 65: short_score += 1; short_why.append(f"RSI {rsi15:.0f} qua mua")
    if price < ema200: short_score += 1; short_why.append("Duoi EMA H4")
    if oi_chg > 2: short_score += 1; short_why.append(f"OI +{oi_chg:.1f}%")

    long_score, long_why = 0, []
    if ls < 0.77: long_score += 1; long_why.append(f"L/S {ls:.2f}<0.77")
    if funding < -0.05: long_score += 1; long_why.append(f"Fund {funding:.3f}% <-0.05%")
    if near_sup or swept_low: long_score += 1; long_why.append("O ho tro / Quet day")
    if rsi15 < 35: long_score += 1; long_why.append(f"RSI {rsi15:.0f} qua ban")
    if price > ema200: long_score += 1; long_why.append("Tren EMA H4")
    if oi_chg > 2: long_score += 1; long_why.append(f"OI +{oi_chg:.1f}%")

    signal, why = "", []
    if short_score >= 3 and short_score >= long_score:
        signal, why = "SHORT", short_why
    elif long_score >= 3 and long_score > short_score:
        signal, why = "LONG", long_why

    if signal == "":
        LAST_SIGNAL = ""
        log(f"Chua du 3 diem - SHORT {short_score}/6 | LONG {long_score}/6 - Khong bao")
        return
    if signal == LAST_SIGNAL:
        log(f"Da bao {signal} roi, doi tin hieu moi")
        return
    LAST_SIGNAL = signal

    if signal == "SHORT":
        tp, sl = price * 0.98, price * 1.01
        send(f"⚠️ CANH SHORT ({short_score}/6)\n" + "\n".join(["• "+w for w in why]) + f"\nGia: {price:,.0f}\nTP 2%: {tp:,.0f}\nSL 1%: {sl:,.0f}")
    else:
        tp, sl = price * 1.02, price * 0.99
        send(f"⚠️ CANH LONG ({long_score}/6)\n" + "\n".join(["• "+w for w in why]) + f"\nGia: {price:,.0f}\nTP 2%: {tp:,.0f}\nSL 1%: {sl:,.0f}")

log("Bot VPS bat dau chay, 5 phut check 1 lan...")
while True:
    try:
        check_once()
    except Exception as e:
        log(f"Loi: {e}")
    time.sleep(300)
