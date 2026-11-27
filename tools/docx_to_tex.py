#!/usr/bin/env python3
"""ver4.docx の本文を chapters/*.tex に書き出す（本文は一字も変えない）。
使い方: python3 tools/docx_to_tex.py 04_drafts/旧版docx/sample.docx
  - 「　」で始まる段落 → 通常の段落（字下げは自動）
  - 「 」『 で始まる段落 → \\noindent（天付き。Word 版と同じ）
  - 本文中の空段落 → \\scenebreak（1行空き）
  - 画像だけの段落 → \\illustpage（Word のセクション区切り＋全面画像に相当）
"""
import sys, re, docx
from pathlib import Path

src = Path(sys.argv[1]); out = Path(__file__).resolve().parent.parent / "05_manuscript" / "chapters"
ps = docx.Document(str(src)).paragraphs

# (docx の段落番号, 画像ファイル（06_images 配下を直接参照）, 左右)  ※左右は Word 版プレビューの配置どおり
IL = "../06_images/illustrations/"
ILLUST = {49: (IL + "02_aqua/構図.png", "odd"), 152: (IL + "03_yun/構図.png", "even"), 289: (IL + "04_wiz/構図.png", "even"),
          378: (IL + "05_meg/構図.png", "odd"), 531: (IL + "06_dak/構図.png", "even"), 652: (IL + "07_cli/構図.png", "even"),
          713: (IL + "08_wal/案A.png", "odd")}
HEADS = {19: "プロローグ", 35: "１", 135: "２", 215: "３", 329: "４", 469: "５", 653: "エピローグ", 698: "エピローグ２"}
FILES = [  # (ファイル名, 開始段落, 終了段落, 先頭の命令)
    ("00_prologue.tex", 19, 34, ""),
    ("01_chapter.tex", 35, 134, r"\clearpage"),
    ("02_chapter.tex", 135, 214, ""),
    ("03_chapter.tex", 215, 328, ""),
    ("04_chapter.tex", 329, 468, ""),
    ("05_chapter.tex", 469, 652, ""),
    ("06_epilogue.tex", 653, 697, ""),
    ("07_epilogue2.tex", 698, 713, r"\clearpage"),
]
def esc(t):
    assert not re.search(r"[%#&$\\{}_^~]", t), t
    return t

for name, a, b, pre in FILES:
    lines = [r"%!TEX root = ../main.tex", f"%% chapters/{name} ― {src.name} の段落 {a}〜{b} から自動生成（手で直してよい）"]
    if pre: lines.append(pre)
    i = a
    while i <= b:
        t = ps[i].text
        if i in HEADS:
            lines.append(r"\bookhead{%s}" % HEADS[i]); lines.append(""); i += 1
            if i <= b and not ps[i].text.strip() and i not in ILLUST: i += 1   # 見出しの後の空行は \bookhead が出す
            continue
        if i in ILLUST:
            f, side = ILLUST[i]
            lines.append(r"\illustpage{%s}" % f); lines.append(""); i += 1; continue   # 奇偶は指定しない（Word版の左右は ILLUST に記録のみ）
        if not t.strip():
            # 見出しの直前の空行は \scenebreak として残す（Word 版も空行がある）
            lines.append(r"\scenebreak"); lines.append(""); i += 1; continue
        if t.startswith("　"):
            lines.append(esc(t[1:]))
        else:
            lines.append(r"\noindent " + esc(t))
        lines.append("")
        i += 1
    (out / name).write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    print("wrote", name, len(lines))
