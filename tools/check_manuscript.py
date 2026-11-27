#!/usr/bin/env python3
"""原稿（05_manuscript/chapters/*.tex）の機械チェックと文字数集計。

使い方:
    python3 tools/check_manuscript.py            # main.tex に \\input された順に全章を調べる
    python3 tools/check_manuscript.py 00_prologue  # 1ファイルだけ

結果は画面に表示し、07_reviews/reports/YYYYMMDD_機械チェック.md にも保存する。
表記ゆれの辞書は 01_setting/表記ルール.md の「表記ゆれ辞書」の表（| NG | OK |）から読む。

このスクリプトは「見落としを拾う網」であり、判断はしない。
指摘は人（または Claude の core-proofread チェック）が文脈を見て採否を決める。
"""
import datetime
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "05_manuscript"
RULES = ROOT / "01_setting" / "表記ルール.md"
REPORT_DIR = ROOT / "07_reviews" / "reports"

SENTENCE_MAX = 80     # 一文の上限（01_setting/執筆ルール.md と合わせる）
LINE_CHARS = 20       # 原稿用紙換算: 20字×20行
PAGE_LINES = 20


def chapter_files(only=None):
    main = (SRC / "main.tex").read_text(encoding="utf-8")
    files = []
    for m in re.finditer(r"^[^%\n]*\\input\{(chapters/[^}]+)\}", main, re.M):
        f = SRC / (m.group(1) + ("" if m.group(1).endswith(".tex") else ".tex"))
        if only and only not in f.stem:
            continue
        files.append(f)
    return files


def strip_comments(line):
    return re.sub(r"(?<!\\)%.*$", "", line)


def to_plain(tex):
    """LaTeX を本文の文字だけにする（文字数の集計用）。"""
    t = "\n".join(strip_comments(l) for l in tex.splitlines())
    t = re.sub(r"\\ruby\{([^}]*)\}\{[^}]*\}", lambda m: m.group(1).replace("|", ""), t)
    t = re.sub(r"\\(bouten|tcy|textbf|emph)\{([^}]*)\}", r"\2", t)
    t = re.sub(r"\\(chapter|section)\*?(\[[^\]]*\])?\{[^}]*\}", "", t)
    t = re.sub(r"\\verb\|[^|]*\|", "", t)
    t = re.sub(r"\\[a-zA-Z@]+\*?(\[[^\]]*\])?(\{[^}]*\})*", "", t)
    t = t.replace("{", "").replace("}", "")
    return t


def paragraphs(plain):
    return [p.replace("\n", "") for p in re.split(r"\n\s*\n", plain) if p.strip()]


def manuscript_pages(paras):
    lines = 0
    for p in paras:
        n = len(p.strip())
        lines += max(1, math.ceil((n + 1) / LINE_CHARS))  # +1 は段落頭の字下げ
    return lines, lines / PAGE_LINES


def load_yure():
    pairs = []
    if not RULES.exists():
        return pairs
    in_table = False
    for line in RULES.read_text(encoding="utf-8").splitlines():
        if line.startswith("## ") and "表記ゆれ" in line:
            in_table = True
            continue
        if in_table and line.startswith("## "):
            break
        m = re.match(r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
        if in_table and m and m.group(1) not in ("NG", "使わない") and not set(m.group(1)) <= set("-: "):
            for ng in m.group(1).split("／"):
                pairs.append((ng.strip(), m.group(2).strip()))
    return pairs


def check_file(path, yure):
    issues = []
    tex = path.read_text(encoding="utf-8")
    for no, raw in enumerate(tex.splitlines(), 1):
        line = strip_comments(raw)
        if not line.strip() or line.lstrip().startswith("\\chapter") or line.lstrip().startswith("\\section"):
            continue
        body = re.sub(r"\\tcy\{[^}]*\}", "", line)
        body = re.sub(r"\\[a-zA-Z@]+\*?(\[[^\]]*\])?", "", body)
        body = re.sub(r"\{(\.\./06_images|chapters|front|back)/[^}]*\}", "", body)

        def add(kind, msg):
            issues.append((path.name, no, kind, msg, raw.strip()[:50]))

        if re.search(r"[0-9]", body):
            add("数字", "半角数字。漢数字にするか、2桁なら \\tcy{} で縦中横に")
        if re.search(r"[!?]", body):
            add("記号", "半角の ! ? は横に寝る。全角にするか \\tcy{!?} を使う")
        for m in re.finditer(r"[！？‼⁉](?=[^　」』）！？‼⁉\s])", body):
            add("記号", "感嘆符・疑問符の後に全角空白がない（閉じ括弧の前は不要）")
        if re.search(r"(?<!…)…(?!…)", body):
            add("記号", "三点リーダーは「……」と2つ続ける")
        if re.search(r"(?<![―—])[―—](?![―—])", body):
            add("記号", "ダッシュは「——」と2つ続ける")
        if re.search(r"。」", body):
            add("記号", "閉じ括弧の直前の句点（「……。」）。小説では付けないのが一般的")
        if raw.startswith("　"):
            add("字下げ", "段落頭の全角空白は不要（自動で字下げされる）")
        for open_, close in (("「", "」"), ("『", "』"), ("（", "）")):
            if body.count(open_) != body.count(close):
                add("括弧", f"{open_}{close} の数が合わない（行をまたいでいるなら無視してよい）")
        for s in re.split(r"(?<=[。！？])", body):
            if len(s.strip()) > SENTENCE_MAX:
                add("長文", f"一文が{len(s.strip())}字（上限{SENTENCE_MAX}字）")
        for ng, ok in yure:
            if ng and ng in body:
                add("表記ゆれ", f"「{ng}」→「{ok}」")
    return issues, tex


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    files = chapter_files(only)
    yure = load_yure()
    all_issues, rows = [], []
    total_chars = total_lines = 0
    for f in files:
        issues, tex = check_file(f, yure)
        all_issues += issues
        paras = paragraphs(to_plain(tex))
        chars = sum(len(re.sub(r"\s", "", p)) for p in paras)
        lines, pages = manuscript_pages(paras)
        total_chars += chars
        total_lines += lines
        rows.append((f.name, chars, pages))

    today = datetime.date.today().strftime("%Y%m%d")
    out = [f"# 機械チェック {today}", "", "## 文字数", "",
           "| ファイル | 文字数（空白除く） | 原稿用紙換算（枚） |", "|---|---:|---:|"]
    for name, chars, pages in rows:
        out.append(f"| {name} | {chars:,} | {pages:.1f} |")
    out.append(f"| **合計** | **{total_chars:,}** | **{total_lines / PAGE_LINES:.1f}** |")
    out += ["", f"## 指摘（{len(all_issues)}件）", "", "| ファイル | 行 | 種類 | 内容 | 該当行 |", "|---|---:|---|---|---|"]
    for name, no, kind, msg, text in all_issues:
        out.append(f"| {name} | {no} | {kind} | {msg} | {text.replace('|', '｜')} |")
    report = "\n".join(out) + "\n"

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / f"{today}_機械チェック.md"
    path.write_text(report, encoding="utf-8")
    print(report)
    print(f"→ 保存: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
