#!/usr/bin/env python3
"""
NSE Dashboard Backend Server
─────────────────────────────
Serves the dashboard HTML + provides yfinance data API.

Endpoints:
  GET /                                   → dashboard HTML
  GET /api/candles?sym=RELIANCE&iv=15m    → OHLCV JSON
  GET /api/ltp?syms=RELIANCE,INFY         → latest prices JSON
  GET /api/picks                          → all pick LTPs
  GET /api/screen?syms=RELIANCE,INFY      → volume surge + golden cross indicators
"""

import json, os, sys, threading, time, traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta

# ─── Check yfinance ──────────────────────────────────────────────────────────
try:
    import yfinance as yf
except ImportError:
    print("\n❌  yfinance is not installed.")
    print("    Run:  pip3 install yfinance\n")
    sys.exit(1)

# ─── NSE Symbols (Nifty 50 + Dashboard picks) ────────────────────────────────
# Symbols used in the dashboard picks
PICK_SYMS = [
    "RELIANCE", "INFY", "TCS", "HDFCBANK", "ICICIBANK",
    "KOTAKBANK", "AXISBANK", "SBIN", "BHARTIARTL", "ITC",
    "HINDUNILVR", "LT", "ASIANPAINT", "MARUTI", "BAJFINANCE",
    "WIPRO", "HCLTECH", "TITAN", "SUNPHARMA", "NESTLEIND"
]

# yfinance uses .NS suffix for NSE stocks
def yf_sym(sym):
    return sym.strip().upper() + ".NS"

# ─── Interval mapping ────────────────────────────────────────────────────────
# dashboard iv → (yfinance interval, period)
INTERVAL_MAP = {
    "1m":  ("1m",  "5d"),
    "5m":  ("5m",  "30d"),
    "15m": ("15m", "60d"),
    "1H":  ("60m", "60d"),
    "1D":  ("1d",  "1y"),
}

# ─── Simple in-memory cache (5-minute TTL) ───────────────────────────────────
_cache = {}
_cache_lock = threading.Lock()
CACHE_TTL = 300  # seconds

def cache_get(key):
    with _cache_lock:
        entry = _cache.get(key)
        if entry and (time.time() - entry["ts"]) < CACHE_TTL:
            return entry["data"]
    return None

def cache_set(key, data):
    with _cache_lock:
        _cache[key] = {"data": data, "ts": time.time()}

# ─── Data fetchers ───────────────────────────────────────────────────────────

def fetch_indicators(sym):
    """
    Compute volume surge + golden cross + death cross for a symbol.
    Uses 1-year daily data from yfinance.
    Returns a dict with all screening results.
    """
    cache_key = f"indicators:{sym}"
    cached = cache_get(cache_key)
    if cached:
        return cached

    ticker = yf.Ticker(yf_sym(sym))
    try:
        df = ticker.history(period="1y", interval="1d")
    except Exception as e:
        raise RuntimeError(f"yfinance error for {sym}: {e}")

    if df.empty:
        raise RuntimeError(f"No data for {sym}")

    df = df.dropna(subset=["Close", "Volume"])

    result = {
        "sym": sym,
        # Volume screening
        "volume_surge":    False,
        "vol_ratio":       None,
        "today_vol":       None,
        "avg_vol_20":      None,
        # Moving average crossovers
        "golden_cross":       False,   # SMA50 > SMA200 currently
        "death_cross":        False,   # SMA50 < SMA200 currently
        "recent_golden_cross": False,  # Crossover happened in last 5 sessions
        "recent_death_cross":  False,
        "sma50":              None,
        "sma200":             None,
        "ema9":               None,
        "ema21":              None,
        "ema9_cross_ema21":   False,   # Fast golden cross (EMA9 > EMA21)
        # Extra
        "ltp":                None,
        "pct_change":         None,
    }

    n = len(df)

    # ── Volume Surge ─────────────────────────────────────────────────────────
    if n >= 21:
        today_vol   = float(df["Volume"].iloc[-1])
        avg_vol_20  = float(df["Volume"].iloc[-21:-1].mean())
        vol_ratio   = today_vol / avg_vol_20 if avg_vol_20 > 0 else 0
        result["today_vol"]    = int(today_vol)
        result["avg_vol_20"]   = int(avg_vol_20)
        result["vol_ratio"]    = round(vol_ratio, 2)
        result["volume_surge"] = vol_ratio >= 1.5   # 50% above avg = surge

    # ── SMA 50 / 200 Golden Cross ─────────────────────────────────────────────
    if n >= 200:
        sma50_series  = df["Close"].rolling(50).mean()
        sma200_series = df["Close"].rolling(200).mean()
        sma50_now  = float(sma50_series.iloc[-1])
        sma200_now = float(sma200_series.iloc[-1])

        result["sma50"]       = round(sma50_now, 2)
        result["sma200"]      = round(sma200_now, 2)
        result["golden_cross"] = sma50_now > sma200_now
        result["death_cross"]  = sma50_now < sma200_now

        # Detect recent crossover in last 5 sessions
        window = 6  # compare day i-1 vs day i
        for i in range(-window, 0):
            prev50  = float(sma50_series.iloc[i - 1])
            prev200 = float(sma200_series.iloc[i - 1])
            cur50   = float(sma50_series.iloc[i])
            cur200  = float(sma200_series.iloc[i])
            if prev50 <= prev200 and cur50 > cur200:
                result["recent_golden_cross"] = True
            if prev50 >= prev200 and cur50 < cur200:
                result["recent_death_cross"]  = True

    # ── EMA 9 / 21 Fast Cross ─────────────────────────────────────────────────
    if n >= 21:
        ema9_series  = df["Close"].ewm(span=9,  adjust=False).mean()
        ema21_series = df["Close"].ewm(span=21, adjust=False).mean()
        result["ema9"]            = round(float(ema9_series.iloc[-1]),  2)
        result["ema21"]           = round(float(ema21_series.iloc[-1]), 2)
        result["ema9_cross_ema21"] = float(ema9_series.iloc[-1]) > float(ema21_series.iloc[-1])

    # ── LTP + % change ────────────────────────────────────────────────────────
    if n >= 2:
        ltp  = float(df["Close"].iloc[-1])
        prev = float(df["Close"].iloc[-2])
        result["ltp"]        = round(ltp, 2)
        result["pct_change"] = round((ltp - prev) / prev * 100, 2) if prev else None

    cache_set(cache_key, result)
    return result


def fetch_candles(sym, iv):
    """Fetch OHLCV candles from yfinance. Returns list of dicts."""
    cache_key = f"candles:{sym}:{iv}"
    cached = cache_get(cache_key)
    if cached:
        return cached

    yf_interval, period = INTERVAL_MAP.get(iv, ("15m", "60d"))
    ticker = yf.Ticker(yf_sym(sym))

    try:
        df = ticker.history(period=period, interval=yf_interval)
    except Exception as e:
        raise RuntimeError(f"yfinance error for {sym}: {e}")

    if df.empty:
        raise RuntimeError(f"No data returned for {sym} ({yf_sym(sym)})")

    candles = []
    for ts, row in df.iterrows():
        # Convert timestamp to Unix seconds (integer)
        if hasattr(ts, "timestamp"):
            t = int(ts.timestamp())
        else:
            t = int(ts)

        o = round(float(row["Open"]),  2)
        h = round(float(row["High"]),  2)
        l = round(float(row["Low"]),   2)
        c = round(float(row["Close"]), 2)
        v = int(row.get("Volume", 0))

        # Skip rows with zero/NaN
        if any(x != x for x in [o, h, l, c]):  # NaN check
            continue
        if o <= 0 or h <= 0 or l <= 0 or c <= 0:
            continue

        candles.append({"time": t, "open": o, "high": h, "low": l, "close": c, "volume": v})

    if not candles:
        raise RuntimeError(f"All rows invalid for {sym}")

    cache_set(cache_key, candles)
    return candles


def fetch_ltp(syms):
    """Fetch latest prices for a list of symbols. Returns {sym: price}."""
    cache_key = "ltp:" + ",".join(sorted(syms))
    cached = cache_get(cache_key)
    if cached:
        return cached

    result = {}
    for sym in syms:
        try:
            ticker = yf.Ticker(yf_sym(sym))
            hist   = ticker.history(period="2d", interval="1d")
            if not hist.empty:
                result[sym] = round(float(hist["Close"].iloc[-1]), 2)
        except Exception:
            pass  # skip on error

    cache_set(cache_key, result)
    return result

# ─── HTTP Handler ─────────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Only log errors
        if args and str(args[1]) not in ("200", "304"):
            print(f"  [{args[1]}] {args[0]}")

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, msg, status=500):
        self.send_json({"error": msg}, status)

    def do_GET(self):
        parsed = urlparse(self.path)
        path   = parsed.path
        qs     = parse_qs(parsed.query)

        # ── Static files ──────────────────────────────────────────────────────
        if path == "/" or path == "/index.html":
            path = "/nse-dashboard.html"

        if not path.startswith("/api/"):
            # Serve static file
            file_path = os.path.join(os.path.dirname(__file__), path.lstrip("/"))
            if os.path.isfile(file_path):
                with open(file_path, "rb") as f:
                    body = f.read()
                ext = os.path.splitext(file_path)[1]
                ctype = {"html": "text/html", "js": "text/javascript",
                         "css": "text/css", "json": "application/json"}.get(ext.lstrip("."), "text/plain")
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", len(body))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()
            return

        # ── API: /api/candles ─────────────────────────────────────────────────
        if path == "/api/candles":
            sym = (qs.get("sym", ["RELIANCE"])[0]).upper()
            iv  = qs.get("iv", ["15m"])[0]
            if iv not in INTERVAL_MAP:
                self.send_error_json(f"Unknown interval: {iv}. Valid: {list(INTERVAL_MAP)}", 400)
                return
            try:
                candles = fetch_candles(sym, iv)
                self.send_json({"sym": sym, "iv": iv, "candles": candles, "count": len(candles)})
            except Exception as e:
                self.send_error_json(str(e))
            return

        # ── API: /api/ltp ─────────────────────────────────────────────────────
        if path == "/api/ltp":
            syms_raw = qs.get("syms", ["RELIANCE"])[0]
            syms = [s.strip().upper() for s in syms_raw.split(",") if s.strip()]
            try:
                prices = fetch_ltp(syms)
                self.send_json(prices)
            except Exception as e:
                self.send_error_json(str(e))
            return

        # ── API: /api/picks ───────────────────────────────────────────────────
        if path == "/api/picks":
            try:
                prices = fetch_ltp(PICK_SYMS)
                self.send_json(prices)
            except Exception as e:
                self.send_error_json(str(e))
            return

        # ── API: /api/screen ──────────────────────────────────────────────────
        # Returns: volume surge + golden cross + EMA9/21 for each symbol
        # Usage: /api/screen?syms=RELIANCE,INFY,TCS  OR /api/screen (all picks)
        if path == "/api/screen":
            syms_raw = qs.get("syms", [""])[0]
            if syms_raw.strip():
                syms = [s.strip().upper() for s in syms_raw.split(",") if s.strip()]
            else:
                syms = list(PICK_SYMS)
            results = {}
            errors  = []
            for sym in syms:
                try:
                    results[sym] = fetch_indicators(sym)
                except Exception as e:
                    results[sym] = {"sym": sym, "error": str(e)}
                    errors.append(f"{sym}: {e}")
            self.send_json({
                "screened": len(syms),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "results":  results,
                "errors":   errors
            })
            return

        self.send_error_json("Unknown endpoint", 404)


# ─── Server entry point ──────────────────────────────────────────────────────

def run(port=7788):
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    server = HTTPServer(("", port), Handler)
    print(f"  🔗  API  : http://localhost:{port}/api/candles?sym=RELIANCE&iv=15m")
    return server


if __name__ == "__main__":
    import argparse, webbrowser
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=7788)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    server = run(args.port)
    url = f"http://localhost:{args.port}/"
    print(f"\n  📈  Dashboard : {url}")
    print("  ⏹   Stop      : Ctrl+C\n")

    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.\n")
