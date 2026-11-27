#!/usr/bin/env python3
"""版面仕様（layout/*.ini）から、LaTeX の版面設定 05_manuscript/presets/<name>.def を作る。

使い方:
    python3 layout/make_preset.py layout/sneaker.ini            # presets/sneaker.def を作り直す
    python3 layout/make_preset.py layout/sneaker.ini --check    # 計算結果だけ表示（ファイルは作らない）

仕様 ini の数値を書き換えてから実行する。出力の .def は自動生成なので、直接は直さない。
同時に layout/<name>_計算結果.md（字詰め・行数・余白の検算）も書き出す。
"""
import argparse, configparser, sys
from pathlib import Path

PT_PER_MM = 72.27 / 25.4

def load(path):
    cp = configparser.ConfigParser(inline_comment_prefixes=None, interpolation=None)
    cp.read(path, encoding="utf-8")
    return cp

def calc(cp):
    g = lambda s, k: cp.get(s, k).strip()
    f = lambda s, k: float(g(s, k))
    v = dict(
        name=g("meta", "name"), title=g("meta", "title"),
        W=f("paper", "width_mm"), H=f("paper", "height_mm"),
        chars=int(g("text", "chars_per_line")), lines=int(g("text", "lines_per_page")),
        zw=f("text", "char_pitch_pt"), lp=f("text", "line_pitch_pt"),
        head=f("margin", "head_mm"), gutter=f("margin", "gutter_mm"),
        fore=f("margin", "fore_mm"), foot=f("margin", "foot_mm"), hf=f("margin", "headfoot_mm"),
        hang=int(g("hanging", "enabled")),
        head_font=g("running", "head_font"), nombre_font=g("running", "nombre_font"),
    )
    v["block_len_pt"] = v["chars"] * v["zw"]                      # 1行の長さ（字詰め方向）
    v["block_wid_pt"] = (v["lines"] - 1) * v["lp"] + v["zw"]      # 行の並ぶ幅
    v["block_len_mm"] = v["block_len_pt"] / PT_PER_MM
    v["block_wid_mm"] = v["block_wid_pt"] / PT_PER_MM
    v["text_area_w_mm"] = v["W"] - v["gutter"] - v["fore"]        # Word の本文領域の幅
    v["text_area_h_mm"] = v["H"] - v["head"] - v["foot"]          # Word の本文領域の高さ
    v["max_lines_in_area"] = v["text_area_w_mm"] * PT_PER_MM / v["lp"]
    v["max_chars_in_area"] = v["text_area_h_mm"] * PT_PER_MM / v["zw"]
    return v

def report(v):
    L = []
    L.append(f"# 版面の計算結果 ― {v['title']}（{v['name']}）\n")
    L.append("`sneaker.ini` の値から自動で計算した検算。LaTeX にはこの値が使われる。\n")
    L.append("| 項目 | 値 |\n|---|---|")
    L.append(f"| 用紙 | {v['W']:g} × {v['H']:g} mm |")
    L.append(f"| 字詰め × 行数 | {v['chars']} 字 × {v['lines']} 行 |")
    L.append(f"| 字送り / 行送り | {v['zw']:g} pt / {v['lp']:g} pt |")
    L.append(f"| 1行の長さ（字詰め方向） | {v['block_len_pt']:.1f} pt = {v['block_len_mm']:.1f} mm |")
    L.append(f"| 行の並ぶ幅 | {v['block_wid_pt']:.1f} pt = {v['block_wid_mm']:.1f} mm |")
    L.append(f"| 余白 天 / のど / 小口 / 地 | {v['head']:g} / {v['gutter']:g} / {v['fore']:g} / {v['foot']:g} mm |")
    L.append(f"| Word の本文領域 | 幅 {v['text_area_w_mm']:g} mm × 高さ {v['text_area_h_mm']:g} mm |")
    L.append(f"| 本文領域に入る文字数（高さ÷字送り） | {v['max_chars_in_area']:.2f} 字 |")
    L.append(f"| 本文領域に入る行数（幅÷行送り） | {v['max_lines_in_area']:.2f} 行 |")
    L.append(f"| ぶら下げ組み | {'する（行末の。、を41字目に出す）' if v['hang'] else 'しない'} |")
    L.append("")
    warn = []
    if abs(v["max_chars_in_area"] - v["chars"]) > 0.5:
        warn.append(f"字詰め {v['chars']} 字は本文領域の高さ（{v['max_chars_in_area']:.2f} 字ぶん）と合わない")
    if v["lines"] > int(v["max_lines_in_area"] + 1e-6):
        warn.append(f"行数 {v['lines']} が本文領域に入る行数（{v['max_lines_in_area']:.2f}）を超える")
    if v["block_wid_mm"] + v["gutter"] > v["W"]:
        warn.append("行の並ぶ幅＋のど余白が用紙幅を超える")
    L.append("## 検算の注意\n")
    L += [f"- ⚠ {w}" for w in warn] or ["- 問題なし"]
    L.append("")
    return "\n".join(L), warn

DEF = r'''%% presets/__NAME__.def ― __TITLE__の版面
%%
%% ★ 自動生成: layout/__NAME__.ini を python3 layout/make_preset.py で変換したもの。
%%   数値を直したい時はこのファイルではなく layout/__NAME__.ini を直して作り直す。
%%
%%   用紙        __W__ × __H__ mm
%%   字詰め      __CHARS__ 字 × __LINES__ 行（字送り __ZW__ pt／行送り __LP__ pt）
%%   余白        天 __HEAD__ mm／のど __GUTTER__ mm（小口 __FORE__ mm・地 __FOOT__ mm は参考値）
%%   ぶら下げ    __HANGTXT__
\def\novel@jlreqopts{%
  tate,book,twoside,openany,
  paper={__W__mm,__H__mm},
  fontsize=__ZW__pt,jafontsize=__ZW__pt,
  line_length=__CHARS__zw,number_of_lines=__LINES__,baselineskip=__LP__pt,
  head_space=__HEAD__mm,gutter=__GUTTER__mm,
  headfoot_verticalposition=__HF__mm}
\def\novel@hangdefault{__HANG__}

%% 版面の数値（確認用の枠描画で使う）
\def\novel@paperW{__W__mm}\def\novel@paperH{__H__mm}
\def\novel@head{__HEAD__mm}\def\novel@gutter{__GUTTER__mm}
\def\novel@zw{__ZW__pt}\def\novel@lineskip{__LP__pt}
\def\novel@chars{__CHARS__}\def\novel@lines{__LINES__}

%% 柱とノンブル（\LoadClass の後で実行される）
%%   偶数ページ: 小口側の天に「作品タイトル」、小口側の地にノンブル
%%   奇数ページ: 小口側の天に「章題」、小口側の地にノンブル
%%   章の始まりのページ・扉・挿絵ページは柱もノンブルも出さない（隠しノンブル）
\def\novel@afterclass{%
  \NewPageStyle{novel}{yoko,
    running_head_font=__HEADFONT__,
    nombre_font=__NOMBREFONT__,
    running_head_position=top-fore-edge,
    nombre_position=bottom-fore-edge,
    odd_running_head=_chapter,
    even_running_head={\BookTitle},
    mark_format={_chapter={##1}}}%
  \NewPageStyle{novelnohead}{yoko,nombre_font=__NOMBREFONT__,nombre_position=bottom-fore-edge}%
  \pagestyle{novel}%
  \ModifyHeading{chapter}{pagestyle=empty}%
  \jlreqsetup{frontmatter_pagination={arabic,continuous},frontmatter_pagebreak=,mainmatter_pagebreak=,backmatter_pagebreak=clearpage}%
}

%% 確認用の枠: 版面（灰色の枠）と __CHARS__字×__LINES__行 の升目
\def\novel@drawframe{%
  \pgfmathsetlengthmacro\novel@blockW{(\novel@lines-1)*\novel@lineskip+\novel@zw}%
  \pgfmathsetlengthmacro\novel@blockH{\novel@chars*\novel@zw}%
  \ifodd\c@page
    \pgfmathsetlengthmacro\novel@xR{\novel@paperW-\novel@gutter}%
  \else
    \pgfmathsetlengthmacro\novel@xR{\novel@gutter+\novel@blockW}%
  \fi
  \begin{scope}[shift={(current page.north west)},yscale=-1]
    \foreach \i in {1,...,\novel@lines}{%
      \pgfmathsetlengthmacro\novel@x{\novel@xR-(\i-1)*\novel@lineskip}%
      \draw[cyan!35,line width=.15pt,step=\novel@zw]
        (\novel@x-\novel@zw,\novel@head) rectangle (\novel@x,\novel@head+\novel@blockH);
      \foreach \j in {1,...,\novel@chars}{%
        \draw[cyan!20,line width=.1pt]
          (\novel@x-\novel@zw,\novel@head+\j*\novel@zw)--(\novel@x,\novel@head+\j*\novel@zw);}%
    }
    \draw[red!60,line width=.3pt](\novel@xR-\novel@blockW,\novel@head) rectangle (\novel@xR,\novel@head+\novel@blockH);
  \end{scope}}
'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ini"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", help="presets の出力先（既定: ../05_manuscript/presets）")
    a = ap.parse_args()
    ini = Path(a.ini).resolve(); cp = load(ini); v = calc(cp)
    text, warn = report(v)
    print(text)
    if a.check: return 1 if warn else 0
    out = Path(a.out) if a.out else ini.parent.parent / "05_manuscript" / "presets"
    n = lambda x: f"{x:g}"
    rep = {"NAME": v["name"], "TITLE": v["title"], "W": n(v["W"]), "H": n(v["H"]),
           "CHARS": str(v["chars"]), "LINES": str(v["lines"]), "ZW": n(v["zw"]), "LP": n(v["lp"]),
           "HEAD": n(v["head"]), "GUTTER": n(v["gutter"]), "FORE": n(v["fore"]), "FOOT": n(v["foot"]),
           "HF": n(v["hf"]), "HANG": str(v["hang"]), "HANGTXT": "する（行末の。、を41字目に出す）" if v["hang"] else "しない",
           "HEADFONT": v["head_font"], "NOMBREFONT": v["nombre_font"]}
    s = DEF
    for k, val in rep.items(): s = s.replace(f"__{k}__", val)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{v['name']}.def").write_text(s, encoding="utf-8")
    (ini.parent / f"{v['name']}_計算結果.md").write_text(text, encoding="utf-8")
    print(f"\n→ {out / (v['name'] + '.def')} を作り直しました")
    return 0

if __name__ == "__main__":
    sys.exit(main())
