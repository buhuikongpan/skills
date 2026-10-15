#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# themes-preview.sh —— 一键生成主题色板预览页 + 自动打开浏览器。
#
# 用法：
#   bash <skill>/scripts/themes-preview.sh <target-dir> [recommended-ids...]
#
# 例子：
#   bash scripts/themes-preview.sh ./my-video
#   bash scripts/themes-preview.sh ./my-video midnight-press bold-signal terminal-green
#
# 行为：
#   1) 用内置模板（scripts/themes-preview.js）遍历 skill 全部主题，
#      渲染 <target-dir>/themes-preview.html（推荐主题打 ★）
#   2) 自动用系统默认浏览器打开（Windows: PowerShell Start-Process /
#      macOS: open / Linux: xdg-open）
# ─────────────────────────────────────────────────────────────
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${1:?用法: themes-preview.sh <target-dir> [recommended-ids...]}"
shift

TARGET_ABS="$(cd "$TARGET" 2>/dev/null && pwd || echo "$TARGET")"
# Git Bash → Windows 反斜杠路径（Start-Process 不吃正斜杠）
WIN_PATH="$(cygpath -w "$TARGET_ABS/themes-preview.html" 2>/dev/null || echo "$TARGET_ABS/themes-preview.html")"

export WVP_THEMES_DIR="$SKILL_DIR/themes"
export WVP_TARGET="$TARGET_ABS"
export WVP_RECS="$*"

node "$SKILL_DIR/scripts/themes-preview.js"

case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    powershell -Command "Start-Process '$WIN_PATH'"
    ;;
  Darwin*)
    open "$TARGET_ABS/themes-preview.html"
    ;;
  *)
    xdg-open "$TARGET_ABS/themes-preview.html" >/dev/null 2>&1 || true
    ;;
esac

echo "预览页已在浏览器打开：$TARGET_ABS/themes-preview.html"
