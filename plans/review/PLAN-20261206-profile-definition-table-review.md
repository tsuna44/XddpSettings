# レビュー結果

**文書番号：** REV-PLAN-20261206-profile-definition-table  
**対象工程：** プランレビュー（PLAN）  
**対象成果物：** plans/PLAN-20261206-profile-definition-table.md  
**レビュー実施日：** 2026-12-06  
**レビュアー：** AI（別コンテキスト・独立レビュー） — シニアアーキテクト  
**レビュー回数：** 4回目  
**版数：** 1.3

---

## 1. レビュー概要

| 項目 | 内容 |
|------|------|
| 指摘件数（合計） | 29 |
| 　うち 重大 | 4 |
| 　うち 軽微 | 19 |
| 　うち 提案 | 6 |
| 対応済 | 25 |
| 対応不要（理由あり） | 0 |
| 未対応 | 4 |
| レビュー判定 | ✅ 合格 |

**検証の範囲:** 3回目の #22〜#25 は、改訂後のプラン（§3.2:194-208、§3.4:269・272、§4:372、§4.1:384）で1件ずつ確かめ直した。設定値の受け渡しを「`## CR Resolution` が `PROFILE_*` 13個を全スキルに渡す」から「各スキルが `## Resolve Step Profile`（`xddp_profile.py step --step S`）を呼び、自分の工程の `STEP_*` と判断の変数だけを受け取る」に切り替えたことについて、§3.3 の変数の表（:232-244）と呼び出し元の表（:251-256）を、§3.4・§3.6 で各スキルが参照する変数と1つずつ突き合わせた。実ファイルで確かめた箇所は次のとおり。`ClaudeCode/.claude/` 配下の `CR_PROFILE`・`QUICK_PROFILE`・`quick` の全出現（32ファイル・175件）、`CR_PROFILE = full` の全出現、`xddp-04-specout/SKILL.md` の `CR_PROFILE`/`quick` の全行、`xddp-05-arch/SKILL.md`・`xddp-06-design/SKILL.md`・`xddp-09-test/SKILL.md` の該当行、`xddp-common/procedures/regression-status.md` 全体、`regression-status.md` を apply する全箇所（`xddp-06-design:290, 358, 426, 437`、`xddp-09-test:48`、`xddp-investigate:220`、`xddp-revise:128`、`xddp-feedback:466`）、`agents/xddp-designer-agent.md` の `quick`/`QUICK_PROFILE` の全行、`xddp-common/SKILL.md` の見出し一覧。#1〜#21 は、今回書き直された節（§3.2・§3.3・§3.4・§3.6・§4.1・§4.3）で後退していないことを確かめた（#1・#2・#3・#10・#21 は対応内容の変数名・数の記述を今の設計に合わせて書き直した）。LINT_RESULTS の指摘は 0 件だった。

---

## 2. 指摘事項と対応内容

| # | 重要度 | 場所 | 指摘内容 | 対応内容 | 対応状況 |
|---|--------|------|----------|----------|----------|
| 1 | 🔴 重大 | §1.4 K2・§2・§3.6 | **`specout-doc-levels.md` の入力を変えるのに、それを呼ぶ箇所が §2/§3 に入っていない。** 呼び出し元は3か所（`xddp-04-specout/SKILL.md:112-113`、`xddp-05-arch/SKILL.md:507-508`、`xddp-investigate/SKILL.md:58-59`）。このうち工程5の Step C と `/xddp-investigate` が漏れている。 | §1.4 K2 に呼び出し元3か所が入った。§2 は `xddp-05-arch` を「K2（Step C）・K5」、`xddp-investigate` を「K2（手順5）」にした。4回目の確認: 切替後も §3.4 で、工程4 Step 0.55 は `SPO_DETAIL: {STEP_SPO_DETAIL}`（:285）、工程5 Step C は `SPO_DETAIL: {SPO_DETAIL}`（:289。§3.3 で工程5に ○）、`xddp-investigate` 手順5 は `SPO_DETAIL: {STEP_SPO_DETAIL}`（:292。§3.3 で 4a を呼ぶ）を渡し、3か所とも出どころがある。 | ✅ 対応済 |
| 2 | 🔴 重大 | §3.4 末段・§4.3・§3.1 の検査規則 | **「K1〜K9 は独立した分岐」は事実と違う。** CRS の次の文書は K1×K5×`DEVELOPMENT_MODE` で決まる。 | §3.2 の `CRS_NEXT_DOC` の表（:213-217）をスクリプトが1か所で決める。4回目の確認: §3.3 で `CRS_NEXT_DOC` は工程2・3に ○、§3.4 は 7b（:280）と `xddp-03-req` Step B（:283）を `CRS_NEXT_DOC` に置き換え、`CRS.md:62` の条件を「`NEXT_DOCUMENT_TYPE` が CHD のとき」（:295）に変える。 | ✅ 対応済 |
| 3 | 🔴 重大 | §3.6 `regression-status.md`・§2 | **回帰のキーに入れる値を、手続きがどこから得るかが決まっていない。** | 4回目の確認: §3.6:340-341 で、手続きの手順1が自分で "## Resolve Step Profile"（`STEP: 6a`）を呼び、`STEP_REGRESSION_MAX_DISTANCE` をキーに使うと決めた。§3.3 の呼び出し元の表（:255）とも一致する。呼び出し元の変数を上書きする副作用は #26 に挙げる。 | ✅ 対応済 |
| 4 | 🔴 重大 | §3.4 K8 段落・§3.1 `fit_check` | **独自の定義で K8 と Step D の分岐が壊れる。** | `fit-check` の出力（`triggered`・`defer_step5`・`changes`）を定義し、Step D の3つの分岐の条件を書き切った（:316-321）。Step D の2つ目の分岐は `STEP5_CROSS_ONLY`（§3.3 で 4a に ○）を使い、出どころがある。 | ✅ 対応済 |
| 5 | 🟡 軽微 | §2・§5（CLAUDE.md 必須ドキュメント） | 定義名が `/xddp-set-profile` の第2引数になるため、CR 名に使えない語が増える。 | §3.6「CR 名の禁止」で2か所の After を決め、§3.1 に衝突の ⚠️ を足し、§5 にも挙げた。 | ✅ 対応済 |
| 6 | 🟡 軽微 | §3.1 `base` | `base` の重ね方・`null` の意味・`fit_check: null`・段数の上限が決まっていない。 | §3.1「`base` の展開の規則」で決めた。 | ✅ 対応済 |
| 7 | 🟡 軽微 | §3.1 選べる値・§3.5 | 工程2で `QUICK_PROFILE` を渡している4か所が、何の値で決まるのかわからない。 | §3.1 `merge_crs` の行と §3.4 の表（:270）で決めた。 | ✅ 対応済 |
| 8 | 🟡 軽微 | §3.6 `xddp_progress.py set-profile`・`xddp-set-profile`・`xddp-01-init` | (a)〜(d) 名前の検査・切替先の値の取得が決まっていない。 | (a)〜(d) とも §3.6 で決まった。切替先の工程5の扱いは、写しを書いた後に "## Resolve Step Profile"（`STEP: 5`）で得る（:352）。 | ✅ 対応済 |
| 9 | 🟡 軽微 | §2・§4.1（棚卸しの漏れ） | 状態の文字列・テンプレート・本文の「quick」・description 等が棚卸しから漏れている。 | §3.6・§2・§1.4・§3.4・§3.5・§4.1 で扱った。`CR_PROFILE = full` の到達条件の注記の残りは #28 に挙げる。 | ✅ 対応済 |
| 10 | 🟡 軽微 | §3.3・§2 `xddp-common/SKILL.md` | `## CR Resolution` の Output と各スキルの Returns の注記の扱いが決まっていない。 | 4回目の確認: `## CR Resolution` は今までどおり `CR_PROFILE` だけを返すので Returns の注記は変えない（:223-224）。工程ごとの変数の表は「## Resolve Step Profile」の Output 節の1か所だけに置く（:230）。 | ✅ 対応済 |
| 11 | 🟡 軽微 | §3.1・§4.3（再現性） | CR の途中で定義ファイルを書き換える・消すと、CR の動きが黙って変わる。 | CR の写し `{CR_PATH}/profile.json` を導入した。 | ✅ 対応済 |
| 12 | 🟡 軽微 | §3.4「同じ要領で置き換える」 | 決まった形にならない箇所の After が無い。 | §3.4 に置き換えの表と「場所 → 後の条件」の表が入った。 | ✅ 対応済 |
| 13 | 🔵 提案 | §5 ドキュメント | `tools/README.md:162`・`tools/harness/smoke_config.md:165`・`ADR-0027:37` に古い名前が残る。 | §2 と §5 に入った。 | ✅ 対応済 |
| 14 | 🔵 提案 | §3.6 `specout_bfs.py` | `drop_note_prefix` に古い文言も残す。 | §3.6 で新旧両方の文言を入れ、テストも直すと決めた。 | ✅ 対応済 |
| 15 | 🔵 提案 | §3.1 `spo_detail`・§4.1 | `spo_detail: brief` で決まる3つを書く。K9 が定義の値ではないことを書く。 | §3.1・§1.3 に書かれた。 | ✅ 対応済 |
| 16 | 🟡 軽微 | §3.2 サブコマンド表・§3.4 Step 1.X の行・§3.6 | **`resolve` などに渡す引数が、§3.2 の書き方と呼び出し例で合わない。** | 4回目の確認: §3.2 の全サブコマンド（:191-197）が `--workspace-root W` を取り、`step` は `DEVELOPMENT_MODE` を `{W}/xddp.config.md` から読む（:205）。呼び出し例（§3.3:223・229、§3.4:297、§3.6:350-358）もすべて `--workspace-root` 付きで一致する。 | ✅ 対応済 |
| 17 | 🟡 軽微 | §3.6 `xddp-set-profile` Step 1・Step 4 | (a) 同じ名前のとき何で比べるかが決まっていない。(b) Step 4 の `describe --compare` は、写しを上書きした後に旧プロファイルを名前で探し直す。 | (a) `snapshot --dry-run` の `{old_name, same, changes}`（§3.2:194、§3.6:351）。(b) Step 4 は `PROFILE_CHANGES` を使う（§3.6:354）。 | ✅ 対応済 |
| 18 | 🟡 軽微 | §3.4 K8 段落・§3.1 `fit_check` の検査規則 | `fit-check` が `suggest` の定義を実行時に名前で探すため、書き換え・削除・誤りで判定がずれ、`full` に fallback する。 | `snapshot` が `suggest` の定義を写しの `fit_check.suggest_profile` に入れ、`fit-check` は写しがあれば写しだけを読む（§3.2:194, 196）。 | ✅ 対応済 |
| 19 | 🟡 軽微 | §3.4「利用者向けの文言」・§4.1 の残りの検査 | 工程2 Step A-profile の `:156`・`:179`・`:202` と `xddp-04-specout:985` に「1ラウンド」「quick」が直に書かれている。 | §3.4:272・273 に After、§4.1:384 に語「quick」の列挙テストが入った。 | ✅ 対応済 |
| 20 | 🔵 提案 | §2・§5（開発リポジトリのシード） | smoke のシードの設定ファイルのコメントにも古い名前が残る。 | §2:93 に入った。 | ✅ 対応済 |
| 21 | 🔵 提案 | §4.3・§3.3 | §4.3 の変数の数が §3.3 の表と合わない。 | 4回目の確認: 設計の切替で §4.3:395 は「1つのスキルが見る変数は多くて5個（工程6）」になった。§3.3 の表で数え直すと、工程6a は `STEP_REVIEW_ROUNDS`・`STEP_LIGHT_REVIEW`・`STEP_LIGHT_DOC`・`STEP_REGRESSION_MAX_DISTANCE`・`PROFILE_WARNINGS` の5個、工程4a も `STEP_REVIEW_ROUNDS`・`STEP_LIGHT_REVIEW`・`STEP_SPO_DETAIL`・`STEP5_CROSS_ONLY`・`PROFILE_WARNINGS` の5個で、他の工程は5個以下。「多くて5個」は正しい（例に挙げたのが工程6だけである点は誤りではない）。 | ✅ 対応済 |
| 22 | 🟡 軽微 | §3.4（工程2 Step A-profile の文言の After） | **After の `{max_rounds}` と `{実施したラウンド数}` に出どころが無い。** | §3.4:272 で、After を「AIレビュー中（{CR_PROFILE}）」・「（{CR_PROFILE}, round {round}）」・「AIレビュー」にし、ラウンド数を書かないことにした。理由（`review-loop.md` はラウンド数を返さない、`:156` はレビューの前に書く行）も添えられ、出どころの無い変数は無くなった。`{CR_PROFILE}` は `## CR Resolution` の Output、`{round}` は今の `:179` の AUTHOR_NOTE が既に使っている値である。 | ✅ 対応済 |
| 23 | 🟡 軽微 | §3.1 検査の規則・§3.2 `snapshot`/`resolve`/`fit-check` | **写し `profile.json` の書式と、`resolve` が写しをどう検査するかが決まっていない。** | §3.2:199-201 に写しの書式（`base` を展開した `name`・`description`・`steps`・`fit_check`、`base` を持たない、`fit_check.suggest_profile` は入れ子にしない）と、写しに当てる検査（キー・値の規則と `fit_check` の向きの規則だけ。ファイル名と `name` の一致・CR フォルダとの衝突は当てない。`suggest_profile` は写しでだけ許す）が入った。§4.1:382 の「`snapshot` の写しを読むこと」のテストと合わせ、全 CR が fallback する誤りは防げる。 | ✅ 対応済 |
| 24 | 🟡 軽微 | §3.2 `fit-check`・§3.6・§4 | **写しの無い CR（今ある CR）で `fit-check` がどう動くかが決まっておらず、§4 の記述と食い違う。** | §3.2:196 で、写しが無い CR では CR の定義と `suggest` の定義をどちらも名前で探すと決めた。§3.2:194 で、写しが無いとき `same` は常に false とし、同じ名前で `/xddp-set-profile` を実行すれば写しを作れると決めた。§4:372 も「`step`・`name`・`fit-check` とも名前で解決し、今と同じ設定値・判定になる」と一致した。 | ✅ 対応済 |
| 25 | 🟡 軽微 | §3.4（`MAX_ROUNDS_OVERRIDE` の置き換え）・§4.1 | **工程2の `MAX_ROUNDS_OVERRIDE: 1`（`xddp-02-analysis/SKILL.md:167`）が、置き換えの表の「今」の形と合わず、§4.1 の残りの検査でも拾えない。** | §3.4:269 に「`xddp-02-analysis:167` の前置きの無い `MAX_ROUNDS_OVERRIDE: 1` → `（STEP_REVIEW_ROUNDS が空でない場合のみ追加）MAX_ROUNDS_OVERRIDE: {STEP_REVIEW_ROUNDS}`」が入り、§4.1:384 に定数の `MAX_ROUNDS_OVERRIDE: \`1\`` が `skills/` に残っていないことを確かめる検査が入った。`STEP_REVIEW_ROUNDS` は §3.3 で工程2に ○ がある。 | ✅ 対応済 |
| 26 | 🟡 軽微 | §3.3 Process（:229）・§3.6 `regression-status.md`（:339-343）・§1.2（:28） | **`regression-status.md` の中で "## Resolve Step Profile"（`STEP: 6a`）を呼ぶと、呼び出し元のスキルが自分の工程で受け取った `STEP_*` を上書きする。** Process は「出力の JSON の各キーを同じ名前の変数にする」で、`STEP_*` はどの工程でも同じ名前である（:246）。`xddp-09-test` は `CR_PATH` を作った直後に `STEP: 9` で `STEP_LIGHT_REVIEW` を得る（:253）が、その後 `xddp-09-test/SKILL.md:48` で Regression Status を apply し（実ファイルで確かめた）、手続きの中で `STEP: 6a` の `STEP_LIGHT_REVIEW` に置き換わる。その後のレビュー（`xddp-09-test/SKILL.md:214, 249`）は工程6a の値で `LIGHT_REVIEW` を渡すことになる。組み込みの2つは工程6a と工程9の `light_review` が同じ（quick は両方 true、full は両方 false）なので今の動きは変わらないが、`steps.6a.light_review` と `steps.9.light_review` が違う独自の定義では、工程9のレビューの基準が黙って変わる。§1.2:28 の「調整を足しても関係のない工程には届かない」とも食い違う。§4.1 のスクリプトのテストでは拾えない（LLM が実行する手続きの変数の扱いのため）。`xddp-investigate:220`（4a の値に `PROFILE_WARNINGS` 等が混ざる）・`xddp-revise:128`・`xddp-feedback:466`（使わない `STEP_*` が入る）も同じ経路を通る。直し方の例: §3.6 の `regression-status.md` 手順1を「`xddp_profile.py step --step 6a` を Bash で実行し、出力の `STEP_REGRESSION_MAX_DISTANCE` だけを `REGRESSION_MAX_DISTANCE` として使う（他のキーは変数にしない）」にする。または「## Resolve Step Profile」に、受け取る変数を絞る入力（例: `KEYS`）を足す。 | （空） | ⬜ 未対応 |
| 27 | 🟡 軽微 | §3.2（:207-208）・§3.3 Process（:229）・Output の表（:244） | **`step` の出力のキー名と、受け取る変数名が合わない。** §3.2:207-208 は `step`・`name` が `fallback: true` と `warnings` を付けるとする。§3.3 の Process は「出力の JSON の各キーを同じ名前の変数にする」なので、変数は `warnings`・`fallback` になるが、Output の表と Process の後半は `PROFILE_WARNINGS` を使う。また `fallback` は Output の表に無い変数で、:230「表のうち `STEP` の列に ○ のある変数だけ」と食い違う。実装する人が、スクリプトのキーを `PROFILE_WARNINGS` にするか、手続きで読み替えるかを決めることになる。直し方の例: §3.2 の `step` の出力のキーを `PROFILE_WARNINGS`（と `PROFILE_FALLBACK`）と書き、Output の表に `PROFILE_FALLBACK` を足すか、Process に「`warnings` を `PROFILE_WARNINGS` にする。`fallback` は変数にしない」と書く。`name` の出力（Step 1.X が使う `warnings`）も同じ書き方にそろえる。 | （空） | ⬜ 未対応 |
| 28 | 🟡 軽微 | §3.4「決まった形にならない箇所」の表・§4.1:383 | **`CR_PROFILE = full` を到達条件として書いた注記が、置き換えの対象にも残りの検査にも入っていない。** 実ファイルで確かめた箇所: `xddp-02-analysis/SKILL.md:209`「Else（`CR_PROFILE` = `full`）:」、`xddp-03-req/SKILL.md:41`「（`CR_PROFILE` = `full` の場合のみ到達）」、`xddp-05-arch/SKILL.md:108`「（`CR_PROFILE` = `full` の場合のみ到達）」。分岐の条件は `STEP_MERGE_CRS`・`STEP_CROSS_ONLY` に変わる（§3.4:279・282・288）が、これらの注記は残る。独自の定義（例 `quick-strict-review`）では `CR_PROFILE` が `full` でなくてもこの先へ進むので、注記が分岐の条件と食い違い、実行する LLM が「full でないので到達しない」と読み違えるおそれがある。§4.1:383 の検査は「`CR_PROFILE` = `quick` の条件」を対象とし、`= full` は拾わない（`xddp-04-specout:1174` は K8 の段落、`xddp-investigate:242-247` は §3.4:293 で扱われている）。直し方: §3.4 の表に3か所を足し（例:「（`STEP_MERGE_CRS` = false の場合のみ到達）」「（`STEP_CROSS_ONLY` = false の場合のみ到達）」）、§4.1 の検査の対象を「`CR_PROFILE` を `quick`/`full` と比べる条件」に広げる。`xddp-05-arch/SKILL.md:65` の見出し「## Step -1: CR_PROFILE Check」も、見出しの名前を変えるかを決めておくとよい（変えるなら refcheck 検査I の確認対象になる）。 | （空） | ⬜ 未対応 |
| 29 | 🔵 提案 | §3.3 Output の表（:234）・:246 | **`STEP_MERGE_CRS` を工程3にも出すのは、:246 の名前の規則と合わない。** :246 は「`STEP_*` はその工程自身の設定、`STEP_` の付かない変数は他の工程の設定から決まる判断」とする。`STEP_MERGE_CRS` は `steps.2.merge_crs` で、工程3にとっては工程2の設定である。工程5の K5 を工程4に渡す `STEP5_CROSS_ONLY`、工程4a の K2 を工程5に渡す `SPO_DETAIL` は規則どおり `STEP_` を付けていないので、工程3だけが例外になる。動きは変わらないが、次のプランで工程の調整を足す人が規則を読み違えるもとになる。工程3には `MERGED_INTO_STEP2`（判断）等の別名で出すか、:246 に工程3の例外を書く。 | （空） | ⬜ 未対応 |

### 重要度の定義

| 記号 | 重要度 | 定義 |
|------|--------|------|
| 🔴 | 重大 | 仕様の誤り・抜け漏れ・矛盾など、そのまま進めると手戻りが発生するもの |
| 🟡 | 軽微 | 表現の不明確さ・整合性の甘さなど、修正が望ましいもの |
| 🔵 | 提案 | 品質向上のための改善提案。対応は任意 |

---

## 3. 修正確認（再レビュー結果）

> 重大・軽微の指摘に対する修正が適切に反映されているかを確認する

| # | 指摘# | 修正確認結果 | コメント |
|---|-------|-------------|---------|
| 1 | #1 | ✅ 適切に修正済 | 切替後も3か所の `SPO_DETAIL` の出どころがある（4a は `STEP_SPO_DETAIL`、工程5は判断の `SPO_DETAIL`） |
| 2 | #2 | ✅ 適切に修正済 | `CRS_NEXT_DOC` が工程2・3に出る |
| 3 | #3 | ✅ 適切に修正済 | 手続きが自分で `STEP: 6a` を解決する。副作用は #26 |
| 4 | #4 | ✅ 適切に修正済 | Step D の `STEP5_CROSS_ONLY` は 4a に出る |
| 5 | #5〜#9, #11〜#15 | ✅ 適切に修正済 | 後退なし。#9 の残りは #28 |
| 6 | #10 | ✅ 適切に修正済 | Returns の注記は変えない。表は Resolve Step Profile の Output の1か所 |
| 7 | #16〜#20 | ✅ 適切に修正済 | 後退なし |
| 8 | #21 | ✅ 適切に修正済 | 「多くて5個」を §3.3 の表で数え直して一致 |
| 9 | #22 | ✅ 適切に修正済 | ラウンド数を文言に書かないことにした |
| 10 | #23 | ✅ 適切に修正済 | 写しの書式と写しに当てる検査が §3.2 に入った |
| 11 | #24 | ✅ 適切に修正済 | `fit-check` も名前で解決、`same` は写しが無ければ false |
| 12 | #25 | ✅ 適切に修正済 | §3.4 の行と §4.1 の定数の検査が入った |

---

## 4. 総評

3回目の #22〜#25 は、すべて改訂で直ったことをプラン本文で確かめた。

設定値の受け渡しを工程ごとの `STEP_*` に切り替えたことについては、依頼のあった3点を次のとおり確かめた。

- **今まで `PROFILE_*` を使っていた場所すべてに出どころがあるか:** §3.4・§3.6 で参照される変数（`STEP_MERGE_CRS`・`STEP_REVIEW_ROUNDS`・`STEP_LIGHT_REVIEW`・`STEP_LIGHT_DOC`・`STEP_SPO_DETAIL`・`STEP_CROSS_ONLY`・`STEP_REGRESSION_MAX_DISTANCE`・`CRS_NEXT_DOC`・`STEP5_CROSS_ONLY`・`SPO_DETAIL`・`PROFILE_WARNINGS`）は、いずれも参照するスキルの工程の列に ○ がある。プラン本文に旧名（`PROFILE_SPO_DETAIL` 等の13個・`resolve`）は残っていない。ただし `PROFILE_WARNINGS` はスクリプトの出力のキー名と合っていない（#27）。
- **§3.3 の呼び出し元の表の各行が、使う変数を受け取るか:** 工程2・3・4a・5・6a・9、`xddp-investigate`（4a: `STEP_SPO_DETAIL`・`STEP5_CROSS_ONLY`）、`regression-status.md`（6a: `STEP_REGRESSION_MAX_DISTANCE`）、`xddp-set-profile`（5: `STEP_CROSS_ONLY`）とも受け取る。
- **工程が出さない変数を参照するスキルが無いか:** 見つからなかった。ただし逆向きの問題として、`regression-status.md` が手続きの中で `STEP: 6a` を解決すると、呼び出し元（特に `xddp-09-test`）が受け取った自分の工程の `STEP_*` を上書きする（#26）。組み込みの2つでは値が同じなので今の動きは変わらないが、「関係のない工程には届かない」という設計の狙いに反し、独自の定義で工程9のレビューの基準が黙って変わる。スクリプトのテストでは拾えないので、承認の前に §3.6 の手順1を直すことを勧める。

ほかに、`CR_PROFILE = full` を到達条件として書いた注記3か所の取り残し（#28）と、`STEP_MERGE_CRS` の名前の規則の例外（#29）を挙げた。

重大の指摘が残っていないため ✅ 合格とする。#26〜#28 の軽微3件は承認の前に扱うことを勧める（いずれもプランの1〜2行の追記で直る）。

---

## 5. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-06 | AI | 初回レビュー |
| 1.1 | 2026-12-06 | AI | 修正後の再レビュー。1回目の15件をすべて対応済と確認。改訂で生じた6件（軽微4・提案2）を追加 |
| 1.2 | 2026-12-06 | AI | 3回目のレビュー。#16〜#21 をすべて対応済と確認。改訂で生じた4件（軽微4）を #22〜#25 として追加 |
| 1.3 | 2026-12-06 | AI | 4回目のレビュー。#22〜#25 をすべて対応済と確認。設定値の受け渡しを工程ごとの `STEP_*` に切り替えたことを受けて #1〜#21 を確かめ直し、#1・#2・#3・#10・#21 の対応内容を今の設計に合わせて書き直した。切替で生じた4件（軽微3・提案1）を #26〜#29 として追加 |

⚠️ 最大ラウンド数（3）+ ボーナスラウンド後も未解決のCritical指摘または残指摘事項あり。人間の確認が必要です。

> 補足（ループ終了後、メインのセッションが記録）: #26〜#29 は、ボーナスラウンドの後にプランへ反映した（#26: regression-status はスクリプトを直接呼び、別名の変数で受け取る／#27: 出力のキーを変数名と同じにする／#28: `CR_PROFILE = full` の到達条件の注記3か所を置き換えの表と §4.1 の検査に追加／#29: 工程3は判断の変数 `MERGED_INTO_2` を受け取る）。AI レビューでの再確認はしていない。
