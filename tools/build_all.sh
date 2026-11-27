#!/bin/bash
# 本文（文庫判）・カバー展開図・応募原稿 をまとめて作り、08_output にコピーする。
# 使い方: VS Code のレシピ②、またはターミナルで  bash tools/build_all.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/05_manuscript"
OUT="$ROOT/08_output"
STAMP="$(date +%Y%m%d)"
mkdir -p "$OUT"
cd "$SRC"
for doc in main cover submission; do
  echo "=== $doc.tex をコンパイル中 ==="
  latexmk -lualatex -interaction=nonstopmode -file-line-error -outdir=build "$doc.tex"
done
cp build/main.pdf       "$OUT/${STAMP}_本文.pdf"
cp build/cover.pdf      "$OUT/${STAMP}_カバー.pdf"
cp build/submission.pdf "$OUT/${STAMP}_応募原稿.pdf"
bash "$ROOT/tools/make_extras.sh" "$SRC/build/main.pdf" "" --copy
echo "完了: $OUT に保存しました"
