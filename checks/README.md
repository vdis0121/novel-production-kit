# チェック（Claude に頼む確認作業）の仕組み

小説ごとに確認したい点は違う（世界観・ジャンル・二次創作の原作など）。
そこで、チェックを **1つ1つの手順書（SKILL.md）** にして、作品ごとに「使うもの」を選べるようにしてある。

```
checks/
  active.md            この作品で使うチェックの一覧（[x]=有効）  ← 作品ごとに編集する
  library/             チェックの置き場（全部ここ）
    core-*             全作品共通（世界観／キャラ／プロット／科学／歴史／誤字脱字／ページめくり ほか）
    fanwork-*          二次創作用（原作準拠／3視点レビュー／キャラらしさ／ガイドライン）
    genre-*            ジャンル別（なろう・カクヨムのジャンル＋一般文芸、計14種）
    series-*           作品（原作）固有。例: series-konosuba-check
    _template/         新しいチェックを作る時の雛形
.claude/skills/        ← active.md で有効にしたものだけがコピーされる（Claude が読む場所。直接は編集しない）
```

## 使い方

| やりたいこと | コマンド（作品フォルダで） |
|---|---|
| 一覧を見る | `python3 tools/checks.py list` |
| 作品の種類・ジャンルで一括設定 | `python3 tools/checks.py init --type fanwork --genre comedy-gag,mystery --series konosuba` |
| 1つ有効／無効にする | `python3 tools/checks.py enable genre-romance` ／ `disable genre-romance` |
| 新しいチェックを作る | `python3 tools/checks.py new series-〇〇-check`（雛形から作られ、有効になる） |
| active.md を手で直したあと反映 | `python3 tools/checks.py sync` |

Claude に頼んでもよい。「〇〇作品用のチェックを作って。観点は…」と頼めば `new` で作って観点を書き込む。
Claude に頼む時は「世界観チェックして」「ページ末チェックして」のように言えば、対応する有効なチェックの手順書どおりに作業し、
報告書を `07_reviews/reports/` に保存する。

## 毎回すべてを行わないために
- 依頼で「世界観を見て」「提出前チェックして」のように言えば、合うチェックだけが使われる（司令塔: `core-review-planner`）。
  場面ごとの組み合わせの目安は `profiles.md`（初稿直後／推敲／事実確認／二次創作の仕上げ／ページ設計／提出直前）。
- 確認は章ごと。最後に `core-balance-review` で全体のバランス（章の長さ・テンポ・感情曲線・見せ場・伏線の配置）を見る。
- 何をいつ見たかは `python3 tools/checks.py status` で一覧できる（報告書の名前から集計）。原稿が報告書より新しい章は「要再確認」になる。
  提出前に `status --pending` を見れば、未実施・要再確認が分かる。見ないと決めたものは、見なくてよい。
- 文体は作者が決めるもの。`01_setting/文体メモ.md` に書いた方針（未定でも可）に対する「ぶれ」だけを見る。

## 新しい作品を始める時
1. テンプレートを複製する（README.md 参照）。
2. `python3 tools/checks.py init --type original|fanwork --genre ジャンル名`（ジャンル名は `list` の `genre-` の後ろ）。
3. 二次創作なら、原作の `series-〇〇-check` を作る（`new`）。観点は、原作の人物の口調・お約束・用語・時系列・アニメ／原作の範囲。
4. 「確認の基準」になる資料（口調表・用語集・年表）を `01_setting/` に置く。チェックは毎回それと照らし合わせる。

## 作品の種類について
- **original（オリジナル）**: `core-*` を使う。
- **fanwork（二次創作）**: `core-*` に加えて `fanwork-*` を必ず使う。原作・アニメに実在する設定かの確認（`fanwork-canon-check`）と、
  編集者／アニメ勢／原作勢の3視点（`fanwork-three-viewpoint-review`）は常に行う。

## チェックの書き方（SKILL.md）
- 先頭の `description` に「何を確認するか」と「頼み方の例」を書く（Claude がこれで使うものを選ぶ）。
- 「読むもの」「見る観点（5〜8個）」「手順」「報告」「してはいけないこと」の順。雛形は `library/_template/SKILL.md`。
- 観点は「何がどうなっていれば合格か」を1行で。曖昧な観点（「面白いか」）は具体化する。
