# layout（版面の条件）フォルダ

出版社・レーベルごとの**版面（はんづら）の条件**を置く場所。ここの数値が LaTeX の組版設定のもとになる。

| ファイル | 役割 |
|---|---|
| `sneaker.ini` | 角川スニーカー文庫の版面の条件（用紙・字詰め・行数・字送り・余白・ぶら下げ・柱）。**微調整はここを直す** |
| `make_preset.py` | `*.ini` を LaTeX の設定 `05_manuscript/presets/<名前>.def` に変換する |
| `sneaker_計算結果.md` | 変換時に出る検算（1行の長さ・本文領域に入る字数と行数・余白）。数値が噛み合わない時は警告が出る |
| `角川スニーカー文庫書籍テンプレート.docx` | 元にした Word テンプレート（設定値の出典） |
| `アノマリーの追憶_試し読み_bookwalker/` | 実際の組版の見本（スクリーンショット） |

## 使い方

1. `sneaker.ini` の数値を直す（例: `chars_per_line`, `lines_per_page`, `char_pitch_pt`, `head_mm`）
2. 作品フォルダで実行する（Python 3 があればよい。追加のインストールは不要）

   ```
   python3 layout/make_preset.py layout/sneaker.ini            # presets/sneaker.def を作り直す
   python3 layout/make_preset.py layout/sneaker.ini --check    # 検算だけ見る（何も書き換えない）
   ```
3. PDF を作り直して確認する（`05_manuscript` で `latexmk main.tex`）。`main.tex` を `\documentclass[sneaker,showframe]{novelbook}` にすると、版面の枠と升目が出る。

`05_manuscript/presets/sneaker.def` は自動生成。手で直しても、次に `make_preset.py` を実行すると上書きされる。

## 別のレーベルを足すとき

`sneaker.ini` をコピーして `[meta] name = ` を新しい名前にし、数値を書き換えて `make_preset.py` を実行する。`main.tex` の `\documentclass[sneaker]{novelbook}` の `sneaker` をその名前に変える（応募用の A4 は `presets/a4submit.def` を手書きで持っている）。

## 組版エンジン側で決めていること（ini では変えない）

- 行末の「。」「、」のぶら下げ（41文字目まで）。段落の最後の「。」も `novelbook.cls` で41文字目にぶら下げる（`[hanging] enabled = 0` で止められる）
- 全面挿絵の頁は奇偶を問わない（本文の流れのまま。白紙ページを足さない）
- 約物・禁則は jlreq（日本語組版処理の要件）どおり


## ebook.ini ― 電子書籍HTML の既定値
`tools/make_ebook.py` が HTML を作るとき、このファイルの値を HTML の中へ組み込みます（レシピ①②で自動）。
- `flip_seconds`（ページめくりの秒数。0 でアニメーションなし。既定 0.3）／`view`（auto・spread・single）／`binding`／`protect`
- `font_ja`・`font_latin`: 開いたときの和文・欧文フォント（layoutの指定どおり＝ヒラギノ明朝／和文と同じ）。選べる一覧は `[fonts_ja]` `[fonts_latin]` に 1 行ずつ。足したいフォントは 1 行足すだけ
- HTML を開いたあとは、画面下の「⚙ 設定」で読者が変えられる（そのブラウザに保存。「layoutの既定値に戻す」もある）
- 本文の頁は PDF から 1 文字ごとの位置を取って HTML の文字として描き直すので、フォントを替えても行・頁の切れ目はTeXの組版のまま
