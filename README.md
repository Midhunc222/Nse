# 📈 NSE Trading Dashboard

A real-time NSE intraday & swing trading dashboard with:
- **Live candlestick charts** — powered by Yahoo Finance (no login needed)
- **SuperTrend overlay** — configurable ATR period & multiplier
- **Stock picks** — with proper R:R targets (T1 = 2R, T2 = 3.5R, T3 = 6R)
- **Volume Surge detector** — flags stocks with 1.5× average volume
- **Golden Cross / Death Cross** — SMA50 vs SMA200 signals
- **EMA9/21 fast cross** — short-term momentum signal
- **Backtest table** — last 90-day trade history per pick

---

## 🌐 Live Website

> **[Open Dashboard →](https://YOUR-USERNAME.github.io/nse-dashboard)**

*(Replace `YOUR-USERNAME` with your GitHub username after deploying)*

---

## 🚀 Run Locally (with real-time data)

Running locally gives you live data via yfinance — charts refresh every 5 minutes.

```bash
# 1. Clone the repo
git clone https://github.com/YOUR-USERNAME/nse-dashboard.git
cd nse-dashboard

# 2. Install dependency
pip3 install yfinance

# 3. Launch dashboard
python3 run_dashboard.py
```

The browser opens automatically at `http://localhost:7788`.

---

## 📊 Data Sources

| Mode | Data Source | Requires |
|---|---|---|
| **GitHub Pages** | Yahoo Finance API (browser) | Nothing — just open the URL |
| **Local (server.py)** | yfinance Python library | `pip3 install yfinance` |
| **Offline fallback** | Simulated OHLCV | Nothing |

The dashboard automatically tries sources in order — no manual config needed.

---

## 📁 Files

| File | Purpose |
|---|---|
| `index.html` | Dashboard (GitHub Pages entry point) |
| `nse-dashboard.html` | Same dashboard (local use) |
| `server.py` | Python backend — serves yfinance API locally |
| `run_dashboard.py` | One-click launcher for local use |

---

## ⚠️ Disclaimer

This dashboard is for **educational and informational purposes only**.  
It does **not** constitute financial advice. Always do your own research before trading.

---

*Built with [Lightweight Charts](https://tradingview.github.io/lightweight-charts/) · Data from [Yahoo Finance](https://finance.yahoo.com)*
