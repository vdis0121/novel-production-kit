---
name: core-build-and-proof
description: LaTeX 原稿から PDF（文庫判の本文・カバー・応募原稿）を作り、ページを画像にして版面・改ページ・挿絵・柱・ノンブルの崩れを目で確認する。「PDFにして」「組版を確認して」と頼まれた時に使う。
---

# PDF 化と組版の確認

## 手順
1. `05_manuscript` で `latexmk main.tex`（カバーは `cover.tex`、応募原稿は `submission.tex`）を実行する。まとめて作る時は `bash tools/build_all.sh`。
2. エラーが出たら `05_manuscript/build/<名前>.log` の `!` で始まる行と、`ファイル:行:` の形式の行を読み、原因と直し方を報告する（原稿の直接の修正は頼まれた時だけ）。
3. `pdftoppm -r 100 -png build/main.pdf /tmp/proof` などでページを画像にし、見開き（右綴じなので、偶数ページが右・奇数ページが左）で見る。
4. 確認する点:
   - 1行40字×16行の版面に収まっているか（`showframe` オプションで升目を出すと確実）
   - 行頭・行末の禁則、ぶら下げ、括弧の位置
   - 柱（偶数＝作品名、奇数＝章題）とノンブルの位置、章扉・挿絵ページの隠しノンブル
   - 章の始まり・挿絵の位置・白ページ
   - ルビ・傍点・縦中横の表示、文字化け（豆腐）
5. 結果を `07_reviews/reports/YYYYMMDD_core-build-and-proof.md` に保存し、問題のページ番号と画像の所見を書く。
