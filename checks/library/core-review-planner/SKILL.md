---
name: core-review-planner
description: 「チェックして」「見直して」「提出前に確認して」など、どの確認をするか決まっていない依頼を受けた時に、依頼に合うチェックだけを選んで実行し、未確認の重要観点を知らせる。チェックの選び方・進め方の司令塔。
---

# チェックの選び方（司令塔）

毎回すべてのチェックを行うのは負担が大きい。作者の依頼に合うものだけを選び、**何をまだ見ていないか**を見える状態にして、選択は作者に任せる。

## 手順
1. 依頼の内容から、見たい観点を特定する。下の対応表と `checks/profiles.md` を使う。
   - 「世界観が」→ `core-world-check`、「キャラが」→ `core-character-check`、「話の流れ」→ `core-plot-flow-check` のように、依頼の言葉に合うチェックを選ぶ。
   - 観点が曖昧な時（「全体的に見て」など）は、候補を2〜4個示して1つだけ質問する。待てない時は `checks/profiles.md` の「初稿直後」を選び、選んだ理由を1行で書く。
2. **範囲**を決める。指定がなければ、直近に更新された章。「全部」と言われたら章ごとに順に行い、最後に `core-balance-review` で全体を見る。
3. 選んだチェックの `SKILL.md` だけを読み、章（または節）単位で実行する。報告書は `07_reviews/reports/` に、`YYYYMMDD_<チェック名>_<章名>.md` の名前で保存する。
4. 終わったら `python3 tools/checks.py status --pending` を実行し、**今回見ていない重要な観点**を最大3つ、1行ずつ提案する（「〇〇は未実施。提出前に見ることを勧めます」の形）。実行は強制しない。
5. 原稿が報告書の後で更新されている場合（`status` で「要再確認」と出る）は、その旨を伝える。

## 依頼の言葉とチェックの対応
| 依頼の例 | 使うチェック |
|---|---|
| 世界観・設定の穴 | `core-world-check` |
| キャラの口調・動機 | `core-character-check`（二次創作は `fanwork-character-voice-check` も） |
| 話の流れ・構成 | `core-plot-flow-check`、全体の釣り合いは `core-balance-review` |
| 設定・伏線の矛盾 | `core-continuity-check` |
| 科学・技術／歴史・文化 | `core-science-check`／`core-history-check` |
| 誤字脱字・表記 | `core-proofread` |
| 視点・会話文 | `core-dialogue-pov-check` |
| 文体のぶれ | `core-style-consistency-check` |
| テンポ・読みやすさ・描写 | `core-pacing-readability-check` |
| 冒頭・章末の引き | `core-opening-hook-check` |
| ページ末・めくり | `core-page-turn-check` |
| テーマ・感情の流れ・読後感 | `core-theme-arc-check` |
| タイトル・あらすじ | `core-title-synopsis-check` |
| 権利・規約・配慮 | `core-rights-safety-check`（二次創作は `fanwork-guideline-check`） |
| 原作・アニメと合っているか | `fanwork-canon-check`、作品固有は `series-*` |
| アニメ勢・原作勢で読んで | `fanwork-three-viewpoint-review` |
| 応募・入稿の条件 | `core-submission-check` |
| PDF の見た目 | `core-build-and-proof` |
| 総合的にどう？ | `core-editor-review`（章ごと）→ `core-balance-review`（全体） |

## してはいけないこと
- 頼まれていないチェックを勝手に実行しない（提案にとどめる）。
- 有効でない（`checks/active.md` で `[ ]` の）チェックは使わず、必要なら有効化を提案する。
- 「全部確認した」と言わない。見たものと見ていないものを、`status` の結果で区別して伝える。
