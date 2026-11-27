# .latexmkrc ― LuaLaTeX で PDF を作る設定（VS Code の LaTeX Workshop / ターミナルの latexmk 共通）
$pdf_mode   = 4;   # 4 = lualatex
$lualatex   = 'lualatex -synctex=1 -interaction=nonstopmode -file-line-error -halt-on-error %O %S';
$out_dir    = 'build';
$max_repeat = 5;
@default_files = ('main.tex');
