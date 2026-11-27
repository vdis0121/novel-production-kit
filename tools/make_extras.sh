#!/bin/bash
# 本文PDF（main）から「見開きPDF」と「電子書籍HTML」を作る。
# 使い方: bash tools/make_extras.sh [PDFのパス or TeXの名前(拡張子なし可)] [タイトル]
#   引数なし = 05_manuscript/build/main.pdf。main 以外（cover/submission）を渡されたら何もしない。
export PATH="/Library/TeX/texbin:/opt/homebrew/bin:/usr/local/bin:$PATH"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# Python: venv/hobby/pyenv（pdfplumber・pypdf入り。tex_setup/setup_pyenv.command で作る）があればそれを使う
PY="$HOME/venv/hobby/pyenv/bin/python3"; [ -x "$PY" ] || PY=python3
ARG="${1:-$ROOT/05_manuscript/build/main.pdf}"
NAME="$(basename "${ARG%.*}")"
if [ "$NAME" != "main" ]; then echo "(見開き・電子書籍は main のときだけ作ります)"; exit 0; fi
BUILD="$ROOT/05_manuscript/build"
PDF="$BUILD/main.pdf"
[ -f "$PDF" ] || { echo "main.pdf がありません。先にPDF化してください"; exit 1; }
TITLE="${2:-$(basename "$ROOT" | sed 's/_小説プロジェクト$//')}"
"$PY" "$ROOT/tools/make_spread.py" "$PDF" "$BUILD/main_見開き.pdf" --binding right || echo "見開きPDFの作成に失敗"
"$PY" "$ROOT/tools/make_ebook.py" "$PDF" "$BUILD/main_電子書籍.html" --title "$TITLE" --binding right || echo "電子書籍HTMLの作成に失敗"
if [ "$3" = "--copy" ]; then
  OUT="$ROOT/08_output"; STAMP="$(date +%Y%m%d)"; mkdir -p "$OUT"
  cp "$BUILD/main_見開き.pdf" "$OUT/${STAMP}_見開き.pdf" 2>/dev/null
  cp "$BUILD/main_電子書籍.html" "$OUT/${STAMP}_電子書籍.html" 2>/dev/null
  echo "08_output に保存: ${STAMP}_見開き.pdf / ${STAMP}_電子書籍.html"
fi
