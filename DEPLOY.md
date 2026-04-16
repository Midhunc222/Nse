# How to Publish to GitHub Pages

Follow these steps once. After that, every push to `main` auto-deploys the site.

---

## Step 1 — Create a GitHub repository

1. Go to https://github.com/new
2. Repository name: `nse-dashboard`  (or any name you like)
3. Set visibility: **Public** (required for free GitHub Pages)
4. **Do NOT** tick "Add README" — we already have one
5. Click **Create repository**

---

## Step 2 — Push your local folder to GitHub

Open **Terminal**, run these commands one by one:

```bash
# Go to your dashboard folder
cd ~/Documents/nse-dashboard

# Initialize git repo
git init

# Stage all files
git add .

# First commit
git commit -m "Initial commit — NSE Trading Dashboard"

# Set branch name to main
git branch -M main

# Connect to GitHub  (replace YOUR-USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR-USERNAME/nse-dashboard.git

# Push!
git push -u origin main
```

---

## Step 3 — Enable GitHub Pages

1. On GitHub, open your repo → **Settings** tab
2. Left sidebar → **Pages**
3. Under **Source**, select **GitHub Actions**
4. Click **Save**

The workflow (`.github/workflows/deploy.yml`) will automatically run and deploy your site.

---

## Step 4 — Get your URL

After ~1 minute, your dashboard is live at:

```
https://YOUR-USERNAME.github.io/nse-dashboard/
```

Go to **Settings → Pages** to see the exact URL with a clickable link.

---

## Updating the site later

Whenever you make changes, just run:

```bash
cd ~/Documents/nse-dashboard
git add .
git commit -m "Update picks / fix"
git push
```

GitHub Actions automatically redeploys within ~60 seconds.

---

## Notes

- **GitHub Pages** serves `index.html` at the root — that's your dashboard.
- Charts load live data from **Yahoo Finance API** directly in the browser.
- **No server needed** for the hosted version — it's 100% static.
- For real-time refresh (every 5 min with yfinance), run `python3 run_dashboard.py` locally.
