%% novelbook.cls  ―  小説・ライトノベル用 縦組みクラス（jlreq のラッパー）
%%
%%  使い方（main.tex の1行目）:
%%    \documentclass[sneaker]{novelbook}            % 角川スニーカー文庫の版面（既定）
%%    \documentclass[a4submit]{novelbook}           % 応募用 A4 縦書き 40字×30行
%%    \documentclass[sneaker,showframe]{novelbook}  % 版面の枠と字詰めグリッドを表示（確認用）
%%    \documentclass[sneaker,tombo]{novelbook}      % トンボ（裁ち落とし3mm）付き（入稿用）
%%
%%  その他のオプション:
%%    nohang         … ぶら下げ組みをしない（既定はぶら下げ組みする）
%%    bracket=nibu   … 段落頭の始め括弧を二分下げにする（既定は全角下げ・折り返し天付き）
%%    hiragino / haranoaji / morisawa … 和文フォントを固定（既定は自動選択）
%%
%%  版面の数値はすべて presets/*.def にある。新しいレーベル用の版面は、
%%  presets/sneaker.def をコピーして数値を書き換え、オプション名を足すだけで作れる。
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{novelbook}[2026/11/17 v1.0 novel typesetting wrapper for jlreq]

%% ---- オプション ---------------------------------------------------------
\def\novel@preset{sneaker}
\def\novel@font{auto}
\def\novel@bracket{zenkaku_tentsuki}
\newif\ifnovel@frame
\newif\ifnovel@tombo
\newif\ifnovel@hang \novel@hangtrue
\DeclareOption{sneaker}{\def\novel@preset{sneaker}}
\DeclareOption{a4submit}{\def\novel@preset{a4submit}}
\DeclareOption{showframe}{\novel@frametrue}
\DeclareOption{tombo}{\novel@tombotrue}
\DeclareOption{nohang}{\novel@hangfalse}
\DeclareOption{hiragino}{\def\novel@font{hiragino}}
\DeclareOption{haranoaji}{\def\novel@font{haranoaji}}
\DeclareOption{morisawa}{\def\novel@font{morisawa}}
\DeclareOption{bracket=nibu}{\def\novel@bracket{nibu_tentsuki}}
\DeclareOption{bracket=zenkakunibu}{\def\novel@bracket{zenkakunibu_nibu}}
\DeclareOption*{\PackageWarning{novelbook}{Unknown option `\CurrentOption'}}
\ProcessOptions\relax

%% ---- 版面プリセットを読み込み、jlreq を呼ぶ -----------------------------
%% プリセットは \novel@jlreqopts（jlreq のクラスオプション）と
%% 柱・ノンブル等の設定（\novel@afterclass）を定義する。
\input{presets/\novel@preset.def}
\@ifundefined{novel@hangdefault}{}{\ifnum\novel@hangdefault=0 \novel@hangfalse\fi}  % layout/*.ini の hanging.enabled
\ifnovel@hang \edef\novel@jlreqopts{\novel@jlreqopts,hanging_punctuation}\fi
\edef\novel@jlreqopts{\novel@jlreqopts,open_bracket_pos=\novel@bracket}
\expandafter\LoadClass\expandafter[\novel@jlreqopts]{jlreq}

%% ---- フォント -------------------------------------------------------------
%% 和文: Mac ではヒラギノ明朝 ProN（OS標準）、無ければ原ノ味明朝（TeX Live 同梱）。
%% 欧文: Century 系（docx テンプレートの Century に相当）＝ TeX Gyre Schola（TeX Live 同梱）。
\RequirePackage{luatexja-fontspec}
\def\novel@tmp{auto}
\ifx\novel@font\novel@tmp
  \IfFontExistsTF{HiraMinProN-W3}{\def\novel@font{hiragino}}{\def\novel@font{haranoaji}}
\fi
\def\novel@tmp{hiragino}
\ifx\novel@font\novel@tmp
  \setmainjfont{HiraMinProN-W3}[BoldFont=HiraMinProN-W6]
  \setsansjfont{HiraKakuProN-W3}[BoldFont=HiraKakuProN-W6]
\fi
\def\novel@tmp{haranoaji}
\ifx\novel@font\novel@tmp
  \setmainjfont{HaranoAjiMincho-Regular}[BoldFont=HaranoAjiMincho-Bold]
  \setsansjfont{HaranoAjiGothic-Medium}[BoldFont=HaranoAjiGothic-Bold]
\fi
\def\novel@tmp{morisawa}
\ifx\novel@font\novel@tmp % モリサワ（Morisawa Fonts 契約時）。名前は環境に合わせて変更
  \setmainjfont{A-OTF-RyuminPr6N-Regu}[BoldFont=A-OTF-RyuminPr6N-Bold]
  \setsansjfont{A-OTF-ShinGoPr6N-Medium}[BoldFont=A-OTF-ShinGoPr6N-Bold]
\fi
\IfFontExistsTF{TeX Gyre Schola}{\setmainfont{TeX Gyre Schola}}{}
\setsansfont{TeX Gyre Heros}

%% ---- 基本パッケージ --------------------------------------------------------
\RequirePackage{graphicx}
\RequirePackage{xcolor}
\RequirePackage{luatexja-ruby} % \ruby, \kenten
\RequirePackage{tikz}
\RequirePackage{atbegshi}
%% ---- PDFのしおり・目次リンク ------------------------------------------------
%%   hyperref で、章見出しをPDFのしおりに登録し、目次の行から該当ページへ飛べるようにする。
\RequirePackage[hidelinks,unicode,pdfencoding=auto]{hyperref}

%% ---- 作品情報（config/book-info.tex で上書き） ---------------------------
\input{presets/bookinfo-defaults}

%% ---- 本文用マクロ ----------------------------------------------------------
%% ルビ: \ruby{漢字}{かんじ}（グループルビ）／\ruby{漢|字}{かん|じ}（モノルビ）
\ltjsetruby{size=.5, intergap=0pt, naka}  % ルビ: 親文字の半分の大きさ、中付き
%% 傍点（圏点）
\newcommand\bouten[1]{\kenten{#1}}
%% 縦中横（半角2桁の数字や「!?」など）
\newcommand\tcy[1]{\tatechuyoko*{#1}}
%% 場面転換（1行空き）と、記号つき場面転換
\newcommand\scenebreak{\par\vspace{\baselineskip}}
\newcommand\scenemark[1][◇]{\par\vspace{.5\baselineskip}{\centering\noindent#1\par}\vspace{.5\baselineskip}}
%% 全面挿絵: \illustpage{../06_images/illustrations/○○/構図.png}（06_images を直接参照する）
%%   奇数ページに置きたい時は \illustpage[odd]{...}、偶数は [even]
\newcommand\illustpage[2][any]{%
  \par\clearpage
  \def\novel@tmp{#1}\def\novel@tmpb{odd}%
  \ifx\novel@tmp\novel@tmpb\ifodd\c@page\else\null\thispagestyle{empty}\clearpage\fi\fi
  \def\novel@tmpb{even}%
  \ifx\novel@tmp\novel@tmpb\ifodd\c@page\null\thispagestyle{empty}\clearpage\fi\fi
  \novel@fullpageimage{#2}\null\thispagestyle{empty}\clearpage}
\newcommand\novel@fullpageimage[1]{%
  \AddToHookNext{shipout/background}{%
    \put(0,-\paperheight){\IfFileExists{#1}%
      {\includegraphics[width=\paperwidth,height=\paperheight]{#1}}%
      {\novel@placeholder{\paperwidth}{\paperheight}{挿絵：\detokenize{#1}}}}}}
%% 画像が無い時の仮枠
\newcommand\novel@placeholder[3]{%
  \begin{tikzpicture}
    \fill[black!6](0,0)rectangle(#1,#2);
    \draw[black!40,line width=.4pt](0,0)--(#1,#2)(0,#2)--(#1,0);
    \node[fill=white,font=\sffamily\small,align=center]at(.5*#1,.5*#2){\yoko #3};
  \end{tikzpicture}}

%% ---- 段落末尾の句読点のぶら下げ ------------------------------------------------
%% jlreq/LuaTeX-ja のぶら下げ組み（hanging_punctuation）は、行の途中に出てくる「。」「、」にしか効かない。
%% 段落の最後の「。」が 41 文字目に来る行（本文 40 字＋句点）は、TeX が行を組めず、
%% 句点＋直前の 1〜2 文字を次の行に追い出して「40字に満たない 2 行」になってしまう。
%% そこで段落の最後の「。」「、」を幅 0 の箱に入れ、行の外（41 文字目）にぶら下げる。
\ifnovel@hang
  \def\novel@hangend{\directlua{%
    local nest = tex.nest.top
    local t = nest.tail
    if t and t.id == node.id('glyph') and (t.char == 0x3002 or t.char == 0x3001) then
      local prev = t.prev
      if prev then
        prev.next = nil
        nest.tail = prev
        tex.print('\\hbox to 0pt{' .. utf8.char(t.char) .. '\\hss}')
      end
    end}}
  \AddToHook{para/end}{\novel@hangend}
\fi

%% 段落の最後の行が「1文字＋。」になる組みを TeX が避ける（段落末の直前の字の手前に penalty 500 が入る）。
%% Word は「1文字＋。」の最終行を許すので、この penalty を 0 にして Word と同じ折り返しにする。
\directlua{
  local function novel_zero_penalty500(head)
    for n in node.traverse_id(node.id('penalty'), head) do
      if n.penalty == 500 then n.penalty = 0 end
    end
    return true
  end
  luatexbase.add_to_callback('pre_linebreak_filter', novel_zero_penalty500, 'novel.zero500')
}

%% ---- 見出し ---------------------------------------------------------------
%% \chapter{題}       … 改ページして、6行取りの中央に章題（章番号なし）
%% \chapter[柱]{題}   … 柱に出す文字を短くしたい時
%% \section{題}       … 改ページなし、3行取り。短編の「1」「2」等に
%% \section*{}        … 番号だけ自動（漢数字）にしたい時は \numsection を使う
\RenewBlockHeading{chapter}{0}{%
  font={\Large\bfseries}, lines=6, align=center,
  pagebreak=clearpage, number=false}
\RenewBlockHeading{section}{1}{%
  font={\large\bfseries}, lines=3, indent=3\zw, number=false, pagebreak=nariyuki}
\newcounter{numsection}
\newcommand\numsection{\stepcounter{numsection}\section{\kansuji\c@numsection}}

%% ---- 目次・しおり ---------------------------------------------------------
%%   \chapter / \section は自動で目次・しおりに入る。\bookhead のように見出しを自前で組む場合は
%%   \bookentry{題} を見出しの直前に置くと、目次とPDFのしおりに登録される（[1] を付けると1段下げる: \bookentry[1]{題}）。
%%   目次ページは \booktoc を置く場所に出る（2回コンパイルで完成。latexmk なら自動）。クリックでそのページへ飛べる。
\newcounter{bookentry}
\newcommand\bookentry[2][0]{\refstepcounter{bookentry}\phantomsection\ifnum#1>0 \addcontentsline{toc}{subsection}{#2}\else\addcontentsline{toc}{section}{#2}\fi}
\newcommand\booktoc[1][目次]{\par{\noindent\bfseries #1\par}\vspace{\baselineskip}\@starttoc{toc}}

%% ---- プリセット後処理（柱・ノンブル） -------------------------------------
\novel@afterclass

%% ---- 確認用：版面の枠と字詰めグリッド --------------------------------------
\ifnovel@frame
  \AddToHook{shipout/background}{%
    \begin{tikzpicture}[remember picture,overlay]
      \novel@drawframe
    \end{tikzpicture}}
\fi

%% ---- トンボ ----------------------------------------------------------------
\ifnovel@tombo
  \RequirePackage[tombo,bleed_margin=3mm]{jlreq-trimmarks}
\fi

\endinput
