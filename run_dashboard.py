#!/usr/bin/env python3
"""
NSE Trading Dashboard Launcher
--------------------------------
Starts the yfinance backend server and opens the dashboard in your browser.

Usage:
    python3 run_dashboard.py
    python3 run_dashboard.py --port 8080
    python3 run_dashboard.py --no-browser
"""

import subprocess, sys, os, webbrowser, time, socket, argparse

DEFAULT_PORT = 7788

def find_free_port(start):
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("", port))
                return port
            except OSError:
                continue
    raise RuntimeError("No free port found")

def check_yfinance():
    try:
        import yfinance
        return True
    except ImportError:
        return False

def main():
    parser = argparse.ArgumentParser(description="NSE Dashboard Launcher")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    server_py  = os.path.join(script_dir, "server.py")

    # ── Check yfinance installed ────────────────────────────────────────────
    if not check_yfinance():
        print("\n⚠️  yfinance is not installed. Installing now…")
        subprocess.run([sys.executable, "-m", "pip", "install", "yfinance", "-q"], check=True)
        print("✅  yfinance installed.\n")

    port = find_free_port(args.port)
    url  = f"http://localhost:{port}/"

    print()
    print("┌──────────────────────────────────────────────────┐")
    print("│   📈  NSE Trading Dashboard  (yfinance edition)  │")
    print("├──────────────────────────────────────────────────┤")
    print(f"│   URL    : {url:<39}│")
    print(f"│   Port   : {port:<39}│")
    print("│   Data   : Yahoo Finance (NSE real prices)       │")
    print("│   Stop   : Press Ctrl+C                          │")
    print("└──────────────────────────────────────────────────┘")
    print()
    print("  ⏳  Starting server…")

    # ── Launch server.py ───────────────────────────────────────────────────
    proc = subprocess.Popen(
        [sys.executable, server_py, "--port", str(port), "--no-browser"],
        cwd=script_dir,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1
    )

    # Wait until server is up (poll port)
    for _ in range(40):
        time.sleep(0.25)
        with socket.socket() as s:
            if s.connect_ex(("localhost", port)) == 0:
                break
    else:
        print("❌  Server failed to start. Check server.py for errors.")
        proc.kill()
        sys.exit(1)

    print(f"  ✅  Server ready at {url}")
    print("  💡  First chart load fetches real NSE data from Yahoo Finance (~3–5s)\n")

    if not args.no_browser:
        webbrowser.open(url)

    # Forward server output to console
    try:
        for line in proc.stdout:
            if line.strip():
                print(" ", line.rstrip())
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
        print("\n\n🛑  Dashboard stopped. Goodbye!\n")

if __name__ == "__main__":
    main()
