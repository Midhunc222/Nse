#!/bin/bash
# ─────────────────────────────────────────────────────────────────
#  NSE Dashboard → GitHub Deployment Script
# ─────────────────────────────────────────────────────────────────
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "┌──────────────────────────────────────────────┐"
echo "│  📈  NSE Dashboard  →  GitHub Pages Deploy   │"
echo "└──────────────────────────────────────────────┘"
echo ""

# ── 1. Check git ─────────────────────────────────────────────────
if ! command -v git &>/dev/null; then
  echo "❌  git not found."
  echo "    Install Xcode Command Line Tools:  xcode-select --install"
  exit 1
fi
echo "✅  git $(git --version | awk '{print $3}')"

# ── 2. GitHub username ───────────────────────────────────────────
echo ""
printf "👤  Enter your GitHub username: "
read -r GITHUB_USER
REPO="nse-dashboard"
REPO_URL="https://github.com/$GITHUB_USER/$REPO.git"

echo ""
echo "─────────────────────────────────────────────────"
echo "  ⚠️  First, create the repo on GitHub if you"
echo "  haven't already:"
echo ""
echo "  1. Open: https://github.com/new"
echo "  2. Name: $REPO"
echo "  3. Visibility: Public"
echo "  4. Do NOT tick 'Add README'"
echo "  5. Click 'Create repository'"
echo "─────────────────────────────────────────────────"
echo ""
printf "  Press Enter once the repo is created…"
read -r _

# ── 3. Git init ───────────────────────────────────────────────────
if [ ! -d .git ]; then
  git init
  echo ""
  echo "✅  Git repository initialised"
fi

# ── 4. Set git identity if missing ──────────────────────────────
if [ -z "$(git config --global user.name 2>/dev/null)" ]; then
  printf "📝  Your name (for commits): "
  read -r GIT_NAME
  git config --global user.name "$GIT_NAME"
fi
if [ -z "$(git config --global user.email 2>/dev/null)" ]; then
  printf "📧  Your email: "
  read -r GIT_EMAIL
  git config --global user.email "$GIT_EMAIL"
fi

# ── 5. Stage all files ───────────────────────────────────────────
git add .
echo "✅  Files staged"

# ── 6. Commit ────────────────────────────────────────────────────
if git diff --cached --quiet; then
  echo "ℹ️   Nothing new to commit (repo already up to date)"
else
  git commit -m "🚀 NSE Dashboard — yfinance live data, Golden Cross, Vol Surge, proper R:R targets"
  echo "✅  Committed"
fi

# ── 7. Set branch + remote ──────────────────────────────────────
git branch -M main
git remote remove origin 2>/dev/null || true
git remote add origin "$REPO_URL"
echo "✅  Remote set → $REPO_URL"

# ── 8. Push ──────────────────────────────────────────────────────
echo ""
echo "📤  Pushing to GitHub…  (you may be asked to log in)"
echo ""
if git push -u origin main; then
  echo ""
  echo "┌──────────────────────────────────────────────────────────┐"
  echo "│  🎉  DEPLOYED SUCCESSFULLY!                              │"
  echo "├──────────────────────────────────────────────────────────┤"
  echo "│                                                          │"
  echo "│  GitHub repo :                                           │"
  printf "│    https://github.com/%-35s│\n" "$GITHUB_USER/$REPO"
  echo "│                                                          │"
  echo "│  NOW — Enable GitHub Pages (one-time):                  │"
  printf "│    https://github.com/%-35s│\n" "$GITHUB_USER/$REPO/settings/pages"
  echo "│    → Source: GitHub Actions  → Save                     │"
  echo "│                                                          │"
  echo "│  Live URL (ready in ~60 seconds):                       │"
  printf "│    https://%-49s│\n" "$GITHUB_USER.github.io/$REPO/"
  echo "│                                                          │"
  echo "└──────────────────────────────────────────────────────────┘"
  echo ""
  echo "  Future updates → just run:  git add . && git commit -m 'update' && git push"
  echo ""
else
  echo ""
  echo "❌  Push failed. Common fixes:"
  echo ""
  echo "  Option A — GitHub CLI (easiest):"
  echo "    brew install gh"
  echo "    gh auth login"
  echo "    Then re-run this script."
  echo ""
  echo "  Option B — Personal Access Token:"
  echo "    1. Go to: https://github.com/settings/tokens/new"
  echo "    2. Tick 'repo' scope → Generate token"
  echo "    3. When git asks for password, paste the token"
  echo ""
fi
