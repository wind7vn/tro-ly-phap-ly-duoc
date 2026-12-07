#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/wind7vn/tro-ly-phap-ly-duoc.git"
TARGET_DIR="${1:-$HOME/tro-ly-phap-ly-duoc}"

echo "============================================================"
echo "  CAI DAT TRO LY AI TRA CUU PHAP LUAT DUOC & Y TE"
echo "============================================================"

# 1. Check git
if ! command -v git >/dev/null 2>&1; then
  echo "[LOI] May chua cai Git. Vui long cai Git (hoac Xcode Command Line Tools) truoc."
  exit 1
fi

# 2. Check python3
if ! command -v python3 >/dev/null 2>&1; then
  echo "[LOI] May chua cai Python 3. Vui long cai Python 3 truoc."
  exit 1
fi

# 3. Clone or update repo
if [ -d "$TARGET_DIR/.git" ]; then
  echo "[1/3] Thu muc da ton tai -> dang cap nhat ban moi nhat tai: $TARGET_DIR"
  git -C "$TARGET_DIR" pull --ff-only
else
  echo "[1/3] Dang tai du lieu & bo skill ve: $TARGET_DIR"
  git clone "$REPO_URL" "$TARGET_DIR"
fi

# 4. Verify search index & CLI
echo "[2/3] Dang kiem tra chi muc tra cuu phap luat (SQLite FTS5)..."
python3 "$TARGET_DIR/.agents/skills/tra-luat/scripts/search_law.py" --doc qd-168-qd-ubnd-2025 --dieu 1 >/dev/null

echo "[3/3] Cai dat hoan tat!"
echo ""
echo "============================================================"
echo "  DA SAN SANG SU DUNG!"
echo "  Thu muc du an : $TARGET_DIR"
echo "  Huong dan     : $TARGET_DIR/HUONG-DAN-SU-DUNG.md"
echo ""
echo "  Cach dung:"
echo "  1. Mo Antigravity -> Open Folder -> chon thu muc:"
echo "     $TARGET_DIR"
echo "  2. Trong o chat, go dau / de chon 1 trong 7 lenh:"
echo "     /kiem-tra | /tra-luat | /xu-phat | /ho-so | /gpp | /soan-van-ban | /them-luat"
echo "     (Hoac hoi truc tiep bang tieng Viet binh thuong)"
echo "============================================================"
