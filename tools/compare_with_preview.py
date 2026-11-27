#!/usr/bin/env python3
"""tex から作った本文PDF（A6・1頁ずつ）と、Word版プレビューPDF（見開き）を頁ごとに突き合わせる。
使い方（05_manuscript で latexmk main.tex をした後、プロジェクト直下で）:
  python3 tools/compare_with_preview.py 05_manuscript/build/main.pdf 04_drafts/旧版docx/sample_見開きプレビュー.pdf
比べるもの: 総頁数、各頁の本文テキスト（頁番号・空白・異体字セレクタを除く）。画像頁は「本文なし」同士で一致扱い。
"""
import sys, re, subprocess, unicodedata
V = "︎️"
def norm(t):
    t = unicodedata.normalize("NFKC", t)               # 縦書き用の字形（︒﹁︙など）を通常の字へ
    t = re.sub(r"[—―─]{1,2}", "―", t).replace("...", "…").replace("‥", "…")
    t = re.sub(r"[\s" + V + "]|p\\.", "", t)
    return re.sub(r"^\d+|\d+$", "", t)
def run(a): return subprocess.run(a, capture_output=True, text=True).stdout
built, prev = sys.argv[1], sys.argv[2]
n_built = int(re.search(r"Pages:\s+(\d+)", run(["pdfinfo", built])).group(1))
def b(n): return norm(run(["pdftotext", "-f", str(n), "-l", str(n), "-raw", built, "-"]))
def p(n):   # プレビュー: 1頁目=p1のみ、2頁目以降は 右=偶数頁・左=奇数頁
    if n == 1: return norm(run(["pdftotext", "-f", "1", "-l", "1", "-raw", prev, "-"]))
    k, x = (n // 2 + 1, 298) if n % 2 == 0 else ((n + 1) // 2, 0)
    return norm(run(["pdftotext", "-f", str(k), "-l", str(k), "-x", str(x), "-y", "0", "-W", "298", "-H", "420", "-raw", prev, "-"]))
print(f"総頁数: tex={n_built} / プレビュー=64", "" if n_built == 64 else "  ← 不一致（4の倍数かも確認）")
ok = 0
for n in range(1, min(n_built, 64) + 1):
    x, y = b(n), p(n)
    if x == y: ok += 1; continue
    k = next((i for i, (u, v) in enumerate(zip(x, y)) if u != v), min(len(x), len(y)))
    print(f"p{n}: 不一致（最初の相違 {k} 字目） tex「{x[max(0,k-6):k+8]}」 プレビュー「{y[max(0,k-6):k+8]}」")
print(f"一致 {ok} / 64 頁")
