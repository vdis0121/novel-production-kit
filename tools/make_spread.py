#!/usr/bin/env python3
"""本文PDFから「見開きPDF」を作る（実際の本を開いたときと同じ並び）。

使い方:
    python3 tools/make_spread.py 05_manuscript/build/main.pdf 05_manuscript/build/main_見開き.pdf
    オプション:  --binding right（右綴じ・縦書き。既定） / left（左綴じ・横書き）

右綴じ（縦書きの本）の並び: 1頁目は単独（左側）→ 2-3頁が見開き（右が2頁・左が3頁）→ … → 最終頁（偶数なら単独で右側）。
Python の pypdf があればそれで、無ければ LaTeX の pdfpages で作る（どちらもこのテンプレートの環境で動く）。
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

for d in ("/Library/TeX/texbin", "/opt/homebrew/bin", "/usr/local/bin"):
    if os.path.isdir(d) and d not in os.environ["PATH"].split(":"):
        os.environ["PATH"] += ":" + d

def pdf_info(pdf):
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    n = int(re.search(r"Pages:\s+(\d+)", out).group(1))
    m = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", out)
    return n, float(m.group(1)), float(m.group(2))

def spreads(n, binding):
    """[(左に置く頁, 右に置く頁), ...]  頁は1始まり、None は白。"""
    if binding == "right":
        s = [(1, None)]
        k = 2
        while k <= n:
            s.append((k + 1 if k + 1 <= n else None, k)); k += 2
        return s
    s = [(None, 1)]
    k = 2
    while k <= n:
        s.append((k, k + 1 if k + 1 <= n else None)); k += 2
    return s

def with_pypdf(src, dst, sp, w, h):
    from pypdf import PdfReader, PdfWriter, PageObject, Transformation
    r = PdfReader(str(src)); wr = PdfWriter()
    for left, right in sp:
        pg = PageObject.create_blank_page(width=2 * w, height=h)
        if left:  pg.merge_transformed_page(r.pages[left - 1], Transformation().translate(0, 0))
        if right: pg.merge_transformed_page(r.pages[right - 1], Transformation().translate(w, 0))
        wr.add_page(pg)
    wr.add_metadata({"/Title": Path(src).stem + "（見開き）"})
    with open(dst, "wb") as f: wr.write(f)

def with_pdfpages(src, dst, sp, w, h):
    order = []
    for left, right in sp:
        order += [str(left) if left else "{}", str(right) if right else "{}"]
    tex = (r"\documentclass{article}" "\n"
           rf"\usepackage[paperwidth={2*w:.4f}bp,paperheight={h:.4f}bp,margin=0bp]{{geometry}}" "\n"
           r"\usepackage{pdfpages}\pagestyle{empty}" "\n"
           r"\begin{document}" "\n"
           rf"\includepdf[pages={{{','.join(order)}}},nup=2x1,noautoscale,frame=false]{{{Path(src).resolve().as_posix()}}}" "\n"
           r"\end{document}" "\n")
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "spread.tex").write_text(tex, encoding="utf-8")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "spread.tex"],
                           cwd=td, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 or not (Path(td) / "spread.pdf").exists():
            print(r.stdout[-1500:]); sys.exit("pdflatex（pdfpages）で見開きPDFを作れませんでした")
        shutil.copyfile(Path(td) / "spread.pdf", dst)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--binding", choices=["right", "left"], default="right")
    a = ap.parse_args()
    n, w, h = pdf_info(a.src)
    sp = spreads(n, a.binding)
    try:
        import pypdf  # noqa
        with_pypdf(a.src, a.dst, sp, w, h); how = "pypdf"
    except ImportError:
        with_pdfpages(a.src, a.dst, sp, w, h); how = "pdfpages"
    print(f"見開きPDF（{how}）: {a.dst}  {n}頁 → {len(sp)}見開き")

if __name__ == "__main__":
    main()
