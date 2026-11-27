# チェックの組み合わせ（プロファイル）

毎回すべてを行うのではなく、**今のタイミングで必要なものだけ**を選ぶための目安。
依頼で「初稿直後の見直しをして」「提出前チェックをして」のように言えば、対応する組み合わせを使う。ここは自由に書き換えてよい。
有効でない（`checks/active.md` で `[ ]` の）ものは使わない。二次創作では `fanwork-*` と該当の `series-*` を必ず足す。

| 場面 | 組み合わせ | 進め方 |
|---|---|---|
| 初稿直後（構成を固める） | `core-plot-flow-check` → `core-continuity-check` → `core-character-check` → `core-opening-hook-check` → `core-theme-arc-check` | 章ごと → 最後に `core-balance-review` |
| 推敲（読み味を整える） | `core-pacing-readability-check` → `core-dialogue-pov-check` → `core-style-consistency-check` | 章ごと → 最後に `core-balance-review` |
| 事実・設定の確認 | `core-world-check`、`core-science-check`、`core-history-check`（必要なものだけ） | 事実に関わる章だけ |
| 二次創作の仕上げ | `fanwork-canon-check`、`fanwork-character-voice-check`、`fanwork-three-viewpoint-review`、`series-*` | 章ごと |
| 本にする（ページ設計） | `core-page-turn-check` → `core-build-and-proof` | PDF を作ってから |
| 提出・頒布の直前 | `core-proofread` → `core-rights-safety-check`（二次創作は `fanwork-guideline-check`）→ `core-title-synopsis-check` → `core-submission-check` | 全章 |

## 「全部やらないとチェックにならない」を避けるために
- どの章にどのチェックをいつ行ったかは、`python3 tools/checks.py status` で見られる（報告書の名前から集計）。
  `✓` 実施済み／`△` 原稿がその後で更新された（要再確認）／`－` 未実施。
- 提出・頒布の直前には、`python3 tools/checks.py status --pending` で、未実施・要再確認のものを確認する。
  見ないと決めたものは、見ないままでよい（その判断を作者が持てるようにするための一覧）。
