#!/usr/bin/env python3
"""チェック（Claude に頼む確認作業）の管理ツール。標準ライブラリだけで動く。

  python3 tools/checks.py list                 一覧（有効／無効・説明）
  python3 tools/checks.py enable  <名前>...    チェックを有効にする
  python3 tools/checks.py disable <名前>...    チェックを無効にする
  python3 tools/checks.py new <名前>           新しいチェックを雛形から作って有効にする（例: series-lovelive-check）
  python3 tools/checks.py init --type original|fanwork [--genre a,b] [--series name]
                                               作品の種類・ジャンルに合わせて有効なチェックを決める
  python3 tools/checks.py status [--pending]   章ごとの実施状況（✓実施済み／△原稿が更新された／－未実施）
  python3 tools/checks.py sync                 checks/active.md の内容を .claude/skills/ に反映する

仕組み: checks/library/<名前>/SKILL.md が全チェックの置き場（ここを直す・足す）。
        checks/active.md で有効にしたものだけが .claude/skills/ にコピーされ、Claude から使える。
"""
import argparse, datetime, glob, os, re, shutil, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LIB = os.path.join(ROOT, "checks", "library")
ACTIVE = os.path.join(ROOT, "checks", "active.md")
SKILLS = os.path.join(ROOT, ".claude", "skills")
LINE = re.compile(r"^- \[( |x)\] ([A-Za-z0-9_\-]+)(.*)$")

def library():
    return sorted(d for d in os.listdir(LIB) if not d.startswith("_") and os.path.isfile(os.path.join(LIB, d, "SKILL.md")))

def description(name):
    for l in open(os.path.join(LIB, name, "SKILL.md"), encoding="utf-8"):
        if l.startswith("description:"): return l.split(":", 1)[1].strip()
    return ""

def read_active():
    if not os.path.exists(ACTIVE): return []
    return open(ACTIVE, encoding="utf-8").read().splitlines()

def enabled_set():
    return {m.group(2) for l in read_active() for m in [LINE.match(l)] if m and m.group(1) == "x"}

def set_flag(name, on):
    if name not in library(): sys.exit(f"ライブラリにありません: {name}（`list` で確認）")
    lines = read_active(); done = False
    for i, l in enumerate(lines):
        m = LINE.match(l)
        if m and m.group(2) == name:
            lines[i] = f"- [{'x' if on else ' '}] {name}{m.group(3)}"; done = True
    if not done:
        if "## 追加" not in lines: lines += ["", "## 追加"]
        lines.append(f"- [{'x' if on else ' '}] {name}")
    open(ACTIVE, "w", encoding="utf-8").write("\n".join(lines).rstrip("\n") + "\n")

def sync():
    os.makedirs(SKILLS, exist_ok=True); on = enabled_set(); lib = set(library())
    for n in sorted(lib):
        dst = os.path.join(SKILLS, n)
        if n in on:
            if os.path.isdir(dst): shutil.rmtree(dst)
            shutil.copytree(os.path.join(LIB, n), dst)
        elif os.path.isdir(dst): shutil.rmtree(dst)
    missing = on - lib
    if missing: print("ライブラリに無い有効指定:", ", ".join(sorted(missing)))
    print(f"有効なチェック {len(on & lib)} 件を .claude/skills/ に反映しました")

def cmd_list(_):
    on = enabled_set()
    for n in library():
        print(f"[{'x' if n in on else ' '}] {n}\n      {description(n)[:90]}")

def cmd_new(a):
    n = a.name
    if not re.fullmatch(r"[a-z0-9\-]+", n): sys.exit("名前は半角英小文字・数字・ハイフンだけ（例: series-lovelive-check）")
    dst = os.path.join(LIB, n)
    if os.path.exists(dst): sys.exit(f"すでにあります: {n}")
    os.makedirs(dst)
    s = open(os.path.join(LIB, "_template", "SKILL.md"), encoding="utf-8").read().replace("__NAME__", n)
    open(os.path.join(dst, "SKILL.md"), "w", encoding="utf-8").write(s)
    set_flag(n, True); sync()
    print(f"作成: checks/library/{n}/SKILL.md\n→ 観点を書き込んでください（Claude に「{n} を作って」と頼んでも作れます）")

def cmd_init(a):
    lib = library(); sel = [n for n in lib if n.startswith("core-")]
    if a.type == "fanwork": sel += [n for n in lib if n.startswith("fanwork-")]
    for g in filter(None, (a.genre or "").split(",")):
        n = g if g.startswith("genre-") else f"genre-{g}"
        if n not in lib: sys.exit(f"ジャンルが見つかりません: {g}")
        sel.append(n)
    for s in filter(None, (a.series or "").split(",")):
        n = s if s.startswith("series-") else f"series-{s}"
        n = n if n in lib else (n + "-check" if n + "-check" in lib else n)
        if n not in lib: sys.exit(f"作品固有チェックが見つかりません: {s}")
        sel.append(n)
    head = ["# この作品で使うチェック", "",
            "`- [x]` が有効、`- [ ]` が無効。変えたら `python3 tools/checks.py sync`（または `enable`/`disable`）で反映する。",
            "Claude は、頼まれた内容に合う有効なチェックの SKILL.md を読んでから作業する（`.claude/skills/` に反映されたもの）。",
            "", f"作品の種類: {a.type}", ""]
    groups = [("## 共通（全作品）", "core-"), ("## 二次創作", "fanwork-"), ("## ジャンル別", "genre-"), ("## 作品固有", "series-")]
    out = head[:]
    for title, pre in groups:
        names = [n for n in lib if n.startswith(pre)]
        if not names: continue
        out += [title]
        out += [f"- [{'x' if n in sel else ' '}] {n}" for n in names] + [""]
    others = [n for n in lib if not n.startswith(tuple(p for _, p in groups))]
    if others: out += ["## 追加"] + [f"- [{'x' if n in sel else ' '}] {n}" for n in others] + [""]
    os.makedirs(os.path.dirname(ACTIVE), exist_ok=True)
    open(ACTIVE, "w", encoding="utf-8").write("\n".join(out).rstrip("\n") + "\n"); sync()

REPORT = re.compile(r"^(\d{8})_([a-z0-9\-]+)_(.+)\.md$")
NOT_PER_CHAPTER = {"core-review-planner", "core-balance-review", "core-submission-check", "core-build-and-proof",
                   "core-page-turn-check", "core-title-synopsis-check", "core-rights-safety-check", "fanwork-guideline-check",
                   "core-editor-review"}

def cmd_status(a):
    chdir = os.path.join(ROOT, "05_manuscript", "chapters")
    chapters = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(chdir, "*.tex")))
    mt = {c: datetime.date.fromtimestamp(os.path.getmtime(os.path.join(chdir, c + ".tex"))).strftime("%Y%m%d") for c in chapters}
    rep = {}   # (check, target) -> 最新の日付
    rdir = os.path.join(ROOT, "07_reviews", "reports")
    for f in (os.listdir(rdir) if os.path.isdir(rdir) else []):
        m = REPORT.match(f)
        if m and m.group(2) in library():
            k = (m.group(2), m.group(3)); rep[k] = max(rep.get(k, ""), m.group(1))
    on = sorted(enabled_set() & set(library()))
    print(f"章: {len(chapters)}（{', '.join(chapters) or 'なし'}）")
    for n in on:
        if n in ("core-review-planner",): continue
        whole = rep.get((n, "all"), "")
        if n in NOT_PER_CHAPTER or not chapters:
            last = max([v for (c, t), v in rep.items() if c == n] or [""])
            st = f"✓ 最終 {last}" if last else "－ 未実施"
            if not a.pending or not last: print(f"  {n:34s} {st}")
            continue
        ok, stale, none = [], [], []
        for c in chapters:
            d = max(rep.get((n, c), ""), whole)
            (none if not d else stale if mt[c] > d else ok).append(c)
        if a.pending and not stale and not none: continue
        s = f"✓{len(ok)} △{len(stale)} －{len(none)}"
        if stale: s += "  要再確認: " + ", ".join(stale)
        if none: s += "  未実施: " + ", ".join(none)
        print(f"  {n:34s} {s}")

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="c", required=True)
    sp.add_parser("list").set_defaults(f=cmd_list)
    q = sp.add_parser("status"); q.add_argument("--pending", action="store_true"); q.set_defaults(f=cmd_status)
    sp.add_parser("sync").set_defaults(f=lambda a: sync())
    for c, on in (("enable", True), ("disable", False)):
        q = sp.add_parser(c); q.add_argument("names", nargs="+")
        q.set_defaults(f=lambda a, on=on: ([set_flag(n, on) for n in a.names], sync()))
    q = sp.add_parser("new"); q.add_argument("name"); q.set_defaults(f=cmd_new)
    q = sp.add_parser("init"); q.add_argument("--type", choices=["original", "fanwork"], default="original")
    q.add_argument("--genre", default=""); q.add_argument("--series", default=""); q.set_defaults(f=cmd_init)
    a = p.parse_args(); a.f(a)

if __name__ == "__main__":
    main()
