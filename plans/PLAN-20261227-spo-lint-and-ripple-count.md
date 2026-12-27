# PLAN-20261227-spo-lint-and-ripple-count

作成日: 2026-12-27  
ステータス: **実装完了**

---

## 1. 背景・目的

PLAN-20261226-specout-cross-steps-split の動作確認（CR-2026-910、Haiku）で AI が報告した3つの問題を直す。どれも分割の前からある。進み具合の記録漏れは PLAN-20261227-specout-resume-record で扱う。

### 1.1. cross SPO の機械検査（不具合）

`artifact_lint.py` は、cross SPO にも S1〜S5（§4.1・§4.2・§5.5・§5.6・§5.7 があるか）を当てる。cross のテンプレート（`04_specout-cross-repo-template.md`）は §1〜§12 で、これらの節が無い。§4 は「共有インタフェース一覧」、データフロー図は §9 である。
そのため、テンプレートどおりに書いた cross SPO に、必ず error 2件と warning 3件が出る。1回目の試験ではレビューの 🔴 3件のうち2件がこれだった。2回目では、レビュアーが対象外と判断して外した。

### 1.2. 「CRS が無い」の警告（不具合）

`_spo_find_crs` は、渡されたパスの親を3つたどって CRS を探す。`04_specout/` に移動して `--file device-svc/SPO-….md` のように呼ぶと、親が足りず「見つからない」になる。
同じファイルで、CR フォルダより上から呼ぶと警告は出ず、`04_specout/` か `device-svc/` から呼ぶと出ることを確かめた。このとき、funcmap が CRS の SP をすべて含むかの検査（F1）は行われない。

### 1.3. §5.0 の件数（件数は正しい。表示の問題）

2回目の試験の AI は「§5.0 で『うち資料に無い』が 8 と表示される（実際は 2）」と報告した。これは読み違いである。
列の見出しは「シードの直接参照（うち資料に無い）」で、値の `8` は直接参照の数を表す。資料の無いファイルがあれば `8（⚠️2）` と出る。`src/calibration.py`・`src/device_registry.py` は「関係なし」と判断した記録（`work/prelim-gap-reviewed.md`）があるので、数えないのが正しい。
ただし、2件を判断して外したことが表から分からないため、読み違えやすい。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | cross で S1〜S5 を行わない。cross の見分け方を直す。CRS を絶対パスで探す。冒頭の説明文と `_lint_spo` の説明文も合わせる |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 修正 | 上の3つのテスト。`test_cross_skips_f_checks` は `checks_skipped` を完全一致で比べているので、期待値に S1〜S5 を足す |
| `ClaudeCode/.claude/skills/xddp-04-specout/scripts/specout_bfs.py` | 修正 | 「関係なしと判断」の数を数えて出す。`ripple-digest.md` の注記 |
| `ClaudeCode/.claude/skills/xddp-04-specout/scripts/tests/test_specout_bfs.py` | 修正 | 数え方と表示のテスト |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md` | 修正 | §5.0 の注記 |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | S1〜S5 はリポジトリごとの SPO だけ、と書く |
| `ClaudeCode/.claude/agents/xddp-architect-agent.md` | 修正 | §5.0 の列の読み方に「関係なしと判断」を足す |
| `docs/specout-discovery-guide.md` | 修正 | 同上（§5.0 の列の説明） |
| `README.md` | 修正 | `artifact_lint.py` の説明。cross/ の対象外に S1〜S5 を足す |

---

## 3. 変更内容

### 3.1. cross SPO に S1〜S5 を当てない（`artifact_lint.py`）

cross では S1〜S5 も `checks_skipped` に入れる（理由:「cross/ のテンプレートにこの節は無い」）。図の置き換え忘れ（`{SIDE_EFFECTS_DFD_PLACEHOLDER}`）の検査も S2 の一部なので外れる。cross のテンプレートはこの目印を使っていないので、困らない。

cross かどうかの見分け方も直す。今は、絶対パスのどこかに `/cross/` があれば cross とみなす。CR より上に `cross` という名前のフォルダがあると、リポジトリごとの SPO でも F1〜F4・S6・S7 が外れ、この変更の後は S1〜S5 まで外れてしまう。

| | cross とみなす条件 |
|---|---|
| 今 | 絶対パスに `/cross/` を含む |
| 変更後 | 絶対パスにした SPO の、直接の親フォルダの名前が `cross`（`_cross_gate` と同じ） |

### 3.2. CRS を絶対パスで探す（`artifact_lint.py`）

`_spo_find_crs` の始めで `path` を `resolve()` してから、親を3つたどる。直すのはこの関数だけとする。同じように親をたどる `_cross_gate` と `_id_context`（ID の検査）は、既に `resolve()` している。

### 3.3. 「関係なし」の数を出す（`specout_bfs.py`・テンプレート）

| 状態 | 今 | 変更後 |
|---|---|---|
| 資料の無いものが無い | `8` | `8` |
| 「関係なし」と判断したものが2件 | `8` | `8（関係なしと判断 2）` |
| 資料の無いものが1件、「関係なし」が2件 | `8（⚠️1）` | `8（⚠️1・関係なしと判断 2）` |

**数え方:** モジュールごとに、シードの直接参照のうち、判断の記録（`work/prelim-gap-reviewed.md`）にあり、台帳に無いファイルを数える。判断の後に依頼調査で資料ができたファイルは数えない。

| 関数 | 変更 |
|---|---|
| `cmd_ripple_summary` | 上の数を、要約の JSON のモジュールごとに `gap_reviewed_count` として足す（`prelim_gap_count` の隣） |
| `_summary_row` | `gap_reviewed_count` を `_seed_direct_cell` に渡す。前の版が作った JSON などでキーが無ければ 0 とみなす |
| `_seed_direct_cell` | 上の表のとおりに書く。直接参照が0件なら今と同じ `—` |

列の見出しは変えない。`xddp-investigate/SKILL.md`・`xddp-architect-agent.md`・`docs/specout-discovery-guide.md` などが見出しの文言を引用しているため、値と注記で分かるようにする。

テンプレートの §5.0 の注記を、次のように書き換える。

- 今: 「シードの直接参照」の ⚠️ は、シードが直接参照するのに資料の無いファイルの数。
- 変更後: 「シードの直接参照」の数は、直接参照のファイルの数。⚠️ はそのうち資料の無いファイルの数。「関係なしと判断」は、追加下調べで関係なしと判断し、資料を作らなかったファイルの数（⚠️ に含まない。理由は `ripple-summary.md` にある）。

`ripple-digest.md` の注記と、2章の2つの文書の列の説明にも、「関係なしと判断」の意味を足す。

---

## 4. 影響範囲

- 影響するスキル: `/xddp-04-specout`、SPO をレビューする `/xddp-review`、SPO を仕上げ直す `/xddp-investigate`・`/xddp-05-arch`
- 影響する工程: 4a、5。3.3 の表示は、§5.0 のほか、人が読む `ripple-summary.md` と、工程5 の方式検討エージェントが読む `ripple-digest.md` でも変わる。エージェントは列の説明を読んで解釈するので、3.3 で説明も直す。
- 後方互換性:
  - 同じ SPO の機械検査の結果が変わる。3.2 では、今まで行われなかった F1 が動き、本当の漏れが新しく error になることがある。
  - 作成済みの SPO を仕上げ直すと、§5.0 の表は新しい表示になるが、テンプレートから写した注記は前のまま残る。
- 残る弱点: cross SPO の節がそろっているかを見る仕組みは無い（機械検査にも、レビュー用チェックリスト `SPO.md` にも無い）。今の S1〜S5 も cross の節は見ていないので、悪くはならない。足すなら別のプランにする。
- 変えないもの: `/xddp-investigate` の `suggest` の表。§5.0 と同じ見出しの列があるが、別の関数（`cmd_doc_suggest`）が数えているので、「関係なしと判断」の数は出ない。
- 範囲外: `_relative_to_latest_specs`（SPEC 用）も、`latest-specs/` の中から相対パスで呼ぶと結果が変わりうる。SPO とは関係しないので、ここでは直さない。
- 前提: 工程4 の分割（`d7ff312`）が入った `main` を元にする（マージ済み）。
- PLAN-20261227-specout-resume-record と、`artifact_lint.py`・`specout_bfs.py`・その2つのテスト・`xddp-reviewer.md`・`README.md` が重なる。直す箇所は別で、このプランはもう一方に依存しない。並行せず、こちらを先に行う。

---

## 5. 確認項目

- [x] テンプレートどおりの cross SPO で S1〜S5 が出ない。リポジトリごとの SPO では今までどおり出る
- [x] CR より上に `cross` という名前のフォルダがあっても、リポジトリごとの SPO で F1〜F4・S1〜S7 が行われる
- [x] `04_specout/`・`{repo}/` から相対パスで呼んだ結果が、絶対パスと同じ
- [x] 3.3 の表の3つの表示。直接参照が0件なら `—`
- [x] 判断の記録にあり、後で資料ができたファイルは数えない。直接参照でないファイルも数えない
- [x] `gap_reviewed_count` の無い JSON でも `ripple-digest` と仕上げが動く
- [x] 前からある SPO を仕上げ直しても、§5.0 の表が1つだけ残る
- [x] 試験の成果物の写し（`~/xddp-eval/split-20261226/snaps/t1-4`・`t2-4`）で、cross の S1〜S5 と、`04_specout/` から呼んだときの F1 の「CRS が無い」の警告が消える。写しの CR フォルダの名前は `cr` で、そのままだと ID の検査（I3）が別の警告を出すので、フォルダ名を `CR-2026-910` にした写しで確かめる
- [x] `make test` が緑。トークンを使う試験は行わない（主にスクリプトの変更で、エージェントの変更は列の説明の追加だけのため）
- [x] README・エージェント・ガイドの記述と合う
- [x] 特定ドメイン（Web・業務・組み込み）への偏りがない

---

## 6. レビュー

AIレビュー結果: [PLAN-20261227-spo-lint-and-ripple-count-review.md](review/PLAN-20261227-spo-lint-and-ripple-count-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで承認） |
| 承認日 | 2026-12-27 |
| 備考 | AI レビューは3回目で合格。プッシュと `main` へのマージは承認の範囲に含まない。2026-12-27 に `main` のフォルダで実装し、承認を得て `feature/spo-lint-and-ripple-count` にコミット（`~/.claude/` へは未反映）。全 unittest（2303件）と refcheck は緑。5章は、試験の写しでの確認も含めてすべて確認済み。`make smoke-full` は行っていない（5章のとおり、トークンを使う試験は対象外） |
