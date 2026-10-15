#!/usr/bin/env bash
# resume-writer - 用本机 Edge/Chrome headless 把单文件 HTML 渲染为 PDF。
# 用法:
#   bash export_pdf.sh <简历.html> [输出.pdf]
#
# 自动探测本机浏览器: 优先 Edge(Win), 其次 Chrome(Win/macOS/Linux)。
# 找不到浏览器时打印手动 Ctrl+P 提示。

set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "用法: bash export_pdf.sh <简历.html> [输出.pdf]"
  exit 1
fi

HTML=$(realpath "$1")
OUT="$(basename "${1%.html}").pdf"
[ "$#" -ge 2 ] && OUT="$(realpath "$2")"

FILE_URL="file://${HTML//\\//}"
FILE_URL="${FILE_URL// /%20}"

# --- 探测浏览器 ---
BROWSER=""
if [ -f "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" ]; then
  BROWSER="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
elif [ -f "/c/Program Files/Google/Chrome/Application/chrome.exe" ]; then
  BROWSER="/c/Program Files/Google/Chrome/Application/chrome.exe"
elif command -v chromium-browser >/dev/null 2>&1; then
  BROWSER="chromium-browser"
elif command -v google-chrome >/dev/null 2>&1; then
  BROWSER="google-chrome"
elif command -v "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" >/dev/null 2>&1; then
  BROWSER="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
fi

if [ -z "$BROWSER" ]; then
  echo "未找到 Edge/Chrome。请手动导出 PDF:"
  echo "  浏览器打开 $HTML → Ctrl+P → 另存为 PDF → 边距 None → 勾选背景图形 → 保存"
  exit 1
fi

echo "使用浏览器: $BROWSER"
echo "HTML: $FILE_URL"
echo "OUT : $OUT"
"$BROWSER" --headless --disable-gpu --no-sandbox \
  --print-to-pdf="$OUT" --print-to-pdf-no-header "$FILE_URL" >/dev/null 2>&1

if [ -f "$OUT" ]; then
  echo "PDF 已生成: $OUT"
else
  echo "PDF 生成失败，请手动 Ctrl+P 导出。"
  exit 1
fi