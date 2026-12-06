# PLAN-20261206-profile-definition-table

作成日: 2026-12-06  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

### 1.1 解決したい課題

CR プロファイル（`CR_PROFILE`）は `full` と `quick` の2つだけで、quick の中身は各スキル・エージェントに
`CR_PROFILE = quick` の分岐として散らばっている。このため次のことができない。

- quick の一部だけを使う（例: 工程5は飛ばすが、レビューは3ラウンドのままにする）
- 新しい軽さの組み合わせを、スキルを直さずに足す（例: ちょっとした修正向け、ポーティング向け）

### 1.2 目的

プロファイルの中身を **定義ファイル（定義表）** に移し、スキルは「プロファイル名」ではなく
「定義から読んだ設定値」で分岐するようにする。

- `full`・`quick` は組み込みの定義として配る。**移行後も動きは変えない**（同じ定義なら同じ成果物の流れになる）
- 人は、組み込みの定義をもとに独自のプロファイルを定義できる
- 定義はスクリプトで検査する。CR の途中で読んだ定義に誤りがあれば止めずに `full` で続け、⚠️ を残す（「設定の誤りで止めない」方針）。
  人が明示的に名前を指定したとき（`--profile`・`/xddp-set-profile`）は、誤りを伝えて止める
- 調整どうしの組み合わせで決まる分岐（CRS の次の文書・規模の判定）は、スクリプトが1か所で決める
- 各スキルは **自分の工程の設定だけ** をスクリプトから受け取る。どの工程でも同じ名前の変数（`STEP_*`）を使い、調整を足しても関係のない工程には届かない

### 1.3 このプランの範囲と、次のプランに回すもの

| 範囲 | 内容 |
|---|---|
| **このプラン** | 今の quick が持つ調整（§1.4 の K1〜K9）を定義に移す。定義で選べる値は K1〜K8。K9（切替時の progress.md の直し）は定義の値ではなく、新旧の定義の K5 の違いから決まる |
| 次のプラン（別途） | 工程の並び（progress.md の工程の行）と「次のコマンド」の案内を定義から作る。工程の追加（ポーティングの母体差分調査、不具合の原因調査）は、それを土台に PLAN-20260808-port-from-variant・PLAN-20260808-cr-mode-and-defect-flow で扱う |

このプランでは、工程4・6・7などを飛ばす設定は追加しない（§4.4）。

### 1.4 今の quick の調整の一覧（HEAD c7e6e11。2026-12-06 に測った行番号）

| # | 調整 | 今の場所 |
|---|---|---|
| K1 | 工程2で軽い ANA と CRS をまとめて作り、工程3を飛ばす（CRS のレビューは1ラウンド、工程2の人レビューの関門なし） | `xddp-02-analysis/SKILL.md:96-210`（Step A-profile。`QUICK_PROFILE` を渡す場所 `:116, 142, 180, 184`）、`xddp-03-req/SKILL.md:22-38`（Step -1）、`agents/xddp-analyst-agent.md:39-41, 66-79`、`agents/xddp-spec-writer-agent.md:41, 88-96` |
| K2 | 工程4の SPO の記載量を減らす（図は standard まで、シーケンス図は module だけ、§5.2 は代表例） | `xddp-common/procedures/specout-doc-levels.md:15-26`。呼び出し元3か所: `xddp-04-specout/SKILL.md:112-113`（Step 0.55）、`xddp-05-arch/SKILL.md:507-508`（Step C 手順3）、`xddp-investigate/SKILL.md:58-59`。`xddp-04-specout/scripts/specout_bfs.py:4495, 7927`（`BRIEF_NOTE`「quick プロファイルのため代表例のみ記載」）、`xddp-04-specout/templates/04_specout-summary-template.md:196` |
| K3 | AI レビューのラウンド数を1にする（設定で明示的に `0` なら `0`） | 工程2: `xddp-02-analysis/SKILL.md:167`。工程4: `xddp-04-specout/SKILL.md:122-129, 985`。工程6: `xddp-06-design/SKILL.md:475` |
| K4 | レビュアーの合格基準を緩める（網羅性だけ） | `agents/xddp-reviewer.md:149-155`、`reviewer-checklists/SPO.md:36`・`CHD.md:26`・`TSP.md:18`。渡す場所: `xddp-02-analysis/SKILL.md:183-184`、`xddp-04-specout/SKILL.md:1011, 1040`、`xddp-06-design/SKILL.md:480, 526`、`xddp-09-test/SKILL.md:214, 249` |
| K5 | 工程5の repo ごとの方式比較を飛ばす（cross SPO があるときは cross DSN だけ作る） | `xddp-05-arch/SKILL.md:65-104`（Step -1。状態の文字列 `:83`、文言 `:72, 497, 524`）、`xddp-04-specout/SKILL.md:48-65`（DEVELOPMENT_MODE=new の分岐の中）・`:1194-1211`（Step D）、`xddp-02-analysis/SKILL.md:157-162`（7b）、`xddp-03-req/SKILL.md:84-85`、`reviewer-checklists/CRS.md:60-62`、`xddp-common/procedures/review-loop.md:23`、`agents/xddp-designer-agent.md:23` |
| K6 | 工程6で単一の設計案にし、確認項目を絞る | `xddp-06-design/SKILL.md:76-84`（`DESIGN_CALL_SHARED`）、`agents/xddp-designer-agent.md:68, 94-131` |
| K7 | 工程6の回帰の候補を距離1だけにする | `xddp-06-design/SKILL.md:377`（`--max-distance 1`）、キーの記録 `:358, 408`、`xddp-common/procedures/regression-status.md:15-17`（`REGRESSION_PARAMS_KEY` に `CR_PROFILE` を含み、値は手続きが自分で解決する） |
| K8 | 工程4の終わりの規模の判定（quick で5ファイル超なら full を、full で5ファイル以下なら quick を勧める） | `xddp-04-specout/SKILL.md:1149-1182`（Step C5。quick 固有の文言 `:1166-1171, 1180-1181`）、`:1194-1203`（`ESCALATION_SUGGESTED`） |
| K9 | プロファイルを切り替えたときの progress.md の直し（quick→full で工程5の ⏭️ を ⬜ に戻す） | `xddp-set-profile/SKILL.md:29, 38, 41-61`（Step 1・2・2.5）・`:68-80`（Step 4） |

プロファイルの解決と値の検査: `xddp-common/SKILL.md:37-38`（`## CR Resolution` の Output）・`:98-111`（Step 1.X。`full`/`quick` 以外は `full` に戻して警告）、
`xddp-01-init/SKILL.md:3-4, 13, 19-30`（description・argument-hint・`--profile` は `full`/`quick` だけ）、`xddp-set-profile/SKILL.md:3-4, 11`、
`xddp_progress.py:316-342`（`set-profile` は `full`/`quick` だけ）、`xddp_config.py:36, 112`（既定値・`KEY_DOCS`）、
`xddp-01-init/templates/xddp.config.md:25`（CR 名の禁止リスト）・`:67-86`（説明）、`xddp-common/SKILL.md:58`（命名上の注意）。
`xddp-investigate/SKILL.md:242-247` は `CR_PROFILE = full` と工程5の状態で案内を分ける。
各スキル冒頭の Returns の注記（例: `xddp-02-analysis/SKILL.md:18-19`）が `CR_PROFILE` を挙げている。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/profiles/full.json` | 追加 | 組み込みの定義 full |
| `ClaudeCode/.claude/skills/xddp-common/profiles/quick.json` | 追加 | 組み込みの定義 quick（今の quick と同じ設定値） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_profile.py` | 追加 | 定義の解決・検査・CR への写し・説明・規模の判定（§3.2） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_profile.py` | 追加 | 上のテスト（§4.1） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | Step 1.X をスクリプトで解決する。新しい節「## Resolve Step Profile」（§3.3）を足す。命名上の注意にプロファイル名を足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_progress.py`（＋テスト） | 修正 | `set-profile` の値の検査を名前の書式だけにする（§3.6） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_config.py`（＋テスト） | 修正 | `KEY_DOCS` の `CR_PROFILE` の説明 |
| `ClaudeCode/.claude/skills/xddp-01-init/SKILL.md` | 修正 | `--profile` を `validate` で検査し、定義を CR に写す。description・argument-hint |
| `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md` | 修正 | `CR_PROFILE` の説明、独自の定義の置き場所と書き方、CR 名の禁止リスト |
| `ClaudeCode/.claude/skills/xddp-02-analysis/SKILL.md` | 修正 | K1・K3・K4・K5（§3.4 の表） |
| `ClaudeCode/.claude/skills/xddp-03-req/SKILL.md` | 修正 | K1・K5 |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | K2・K3・K4・K5・K8 |
| `ClaudeCode/.claude/skills/xddp-04-specout/scripts/specout_bfs.py`（＋`tests/test_specout_bfs.py`） | 修正 | `BRIEF_NOTE` の文言（§3.6） |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md` | 修正 | §5.2 の注記の「quick」 |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | K2（Step C）・K5（状態の文字列を含む） |
| `ClaudeCode/.claude/skills/xddp-06-design/SKILL.md` | 修正 | K3・K4・K6・K7 |
| `ClaudeCode/.claude/skills/xddp-09-test/SKILL.md` | 修正 | K4 |
| `ClaudeCode/.claude/skills/xddp-set-profile/SKILL.md` | 修正 | 名前の検査・定義の写し・K9（§3.6） |
| `ClaudeCode/.claude/skills/xddp-investigate/SKILL.md` | 修正 | K2（手順5）・工程5の案内の条件 |
| `ClaudeCode/.claude/skills/xddp-common/procedures/specout-doc-levels.md` | 修正 | 入力を `CR_PROFILE` から `SPO_DETAIL` に変える |
| `ClaudeCode/.claude/skills/xddp-common/procedures/review-loop.md` | 修正 | 説明の `QUICK_PROFILE`・`CR_PROFILE: quick` |
| `ClaudeCode/.claude/skills/xddp-common/procedures/regression-status.md` | 修正 | K7 のキー（§3.6） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/cross-artifact-review.md` | 修正 | 例示の `QUICK_PROFILE` |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/CRS.md`・`SPO.md`・`CHD.md`・`TSP.md` | 修正 | 「quick 時」→「軽いレビューのとき」、CRS→CHD の条件 |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | `QUICK_PROFILE` → `LIGHT_REVIEW` |
| `ClaudeCode/.claude/agents/xddp-analyst-agent.md`・`xddp-spec-writer-agent.md`・`xddp-designer-agent.md` | 修正 | `QUICK_PROFILE` → `LIGHT_DOC`、本文の「quick」 |
| `test-fixtures/scratch-workspace-min/seeds/phase06-multi-quick/xddp/CR-2026-991/progress.md` | 修正 | 工程5の状態の文字列（§3.6） |
| `test-fixtures/scratch-workspace-min/seeds/phase04-multi-quick/xddp.config.md:13`・`phase06-multi-quick/xddp.config.md:15` | 修正 | コメントの `QUICK_PROFILE`・状態の文字列 |
| `docs/adr/ADR-0041-cr-profile-definitions.md` | 追加 | 定義表にした理由、選べる調整を K1〜K8 に限る理由、定義を CR に写す理由 |
| `README.md`・`CLAUDE.md`・`tools/README.md`・`tools/harness/smoke_config.md`・`docs/adr/ADR-0027-regression-scope-from-chd.md` | 修正 | §5 のドキュメント更新 |

---

## 3. 変更内容

### 3.1 定義ファイル

置き場所:

- 組み込み: `~/.claude/skills/xddp-common/profiles/{name}.json`（`full`・`quick`）
- 独自: `{WORKSPACE_ROOT}/xddp-profiles/{name}.json`（ワークスペースルート。`xddp.config.md` と並べる）
- CR の写し: `{CR_PATH}/profile.json`（CR を始めたとき・プロファイルを切り替えたときに、`base` を展開した定義を写す。§3.2 `snapshot`）

形式は JSON にする。工程ごとの入れ子の値を標準ライブラリだけで厳密に検査できるためである。

`quick.json`（今の quick と同じ設定値）:

```json
{
  "name": "quick",
  "description": "小規模な変更向け。工程2と3をまとめ、工程5を省き、レビューを1ラウンドにする",
  "steps": {
    "2":  { "merge_crs": true, "review_rounds": 1 },
    "4a": { "spo_detail": "brief", "review_rounds": 1, "light_review": true },
    "5":  { "run": "cross-only" },
    "6a": { "light_doc": true, "review_rounds": 1, "light_review": true, "regression_max_distance": 1 },
    "9":  { "light_review": true }
  },
  "fit_check": { "when": "over", "seed_direct_files": 5, "suggest": "full" }
}
```

`full.json`:

```json
{
  "name": "full",
  "description": "標準の工程をすべて行う",
  "steps": {},
  "fit_check": { "when": "under", "seed_direct_files": 5, "suggest": "quick" }
}
```

独自の定義の例（`base` で他の定義を引き継ぎ、違う値だけを書く）:

```json
{
  "name": "quick-strict-review",
  "base": "quick",
  "description": "quick だがレビューは設定どおりのラウンド数・通常の基準で行う",
  "steps": {
    "4a": { "review_rounds": null, "light_review": false },
    "6a": { "review_rounds": null, "light_review": false }
  }
}
```

選べる値（これ以外のキー・値は誤り）:

| キー | 値 | 既定（full） | 対応 |
|---|---|---|---|
| `steps.2.merge_crs` | `true`/`false` | `false` | K1。`true` なら工程2で ANA と CRS をまとめて作り、工程3を `⏭️ スキップ（工程2に統合）` にする。工程2の analyst・spec-writer には `LIGHT_DOC: true`、CRS のレビュアーには `LIGHT_REVIEW: true` を渡す（今の quick と同じ。CRS のチェックリストには緩める基準が無いので、レビュアーへの効果は今も無い） |
| `steps.2.review_rounds` | 整数 ≥1 または `null` | `null` | K3。`merge_crs: true` のときの CRS のレビューのラウンド数。`merge_crs: false` で書かれていれば ⚠️ を出して無視する（工程2・3はそれぞれの設定どおり） |
| `steps.{4a,6a}.review_rounds` | 整数 ≥1 または `null` | `null` | K3。`null` は設定（`REVIEW_MAX_ROUNDS.*`）どおり。設定が明示的に `0` なら定義に依らず `0` |
| `steps.4a.spo_detail` | `full`/`brief` | `full` | K2。`brief` で3つが決まる: 図は `SPECOUT_DIAGRAM_LEVEL` が `minimal` なら `minimal`・それ以外は `standard`、シーケンス図は `SPECOUT_SEQUENCE_LEVELS` のうち `module` だけ、SPO §5.2 は代表例（`specout-doc-levels.md` の今の quick の規則のまま） |
| `steps.{4a,6a,9}.light_review` | `true`/`false` | `false` | K4 |
| `steps.5.run` | `run`/`cross-only` | `run` | K5。`cross-only` は repo ごとの方式比較を飛ばし、cross SPO があるときは cross DSN だけ作る |
| `steps.6a.light_doc` | `true`/`false` | `false` | K6 |
| `steps.6a.regression_max_distance` | 整数 ≥1 または `null` | `null` | K7。`null` は距離を限らない |
| `fit_check` | `{when, seed_direct_files, suggest}` または `null` | 上の `full.json` | K8。`null` は判定しない |

**`base` の展開の規則:**

- `steps` は工程ごとに **キー単位** で重ねる。キーが無ければ `base` の値を引き継ぎ、`null` を書けば `null` で上書きする（例の `quick-strict-review` は `spo_detail: brief` を引き継ぐ）
- `fit_check` は丸ごと置き換える。キーが無ければ引き継ぎ、`null` なら判定しない
- `name`・`description` は引き継がない。`base` は5段まで。循環は誤り

**検査の規則（`validate`）:**

| 規則 | 誤りのとき |
|---|---|
| 名前は小文字・数字・ハイフンだけ。独自の定義は `full`・`quick` を名乗れない。ファイル名と `name` が一致する | 誤り |
| 上の表に無いキー・値 | 誤り |
| `fit_check.when` は `over`/`under`、`seed_direct_files` は整数 ≥0、`suggest` は存在する定義名で自分自身ではない | 誤り |
| `fit_check.when: over` で、今の定義と `suggest` の定義の `steps.5.run` が同じでない組み合わせは、`suggest` の定義が `run`・今の定義が `cross-only` に限る | 誤り（工程5の扱いが切替で逆向きに変わる組み合わせは通していないため） |
| `{XDDP_DIR}/` 直下に定義名と同じ名前の CR フォルダがある | ⚠️（`/xddp-set-profile {CR} {名前}` の第2引数が CR 番号と取り違えられるおそれ） |
| `steps.2.review_rounds` が `merge_crs: false` で書かれている | ⚠️ |

調整どうしの組み合わせで決まる分岐は、検査で禁じるのではなくスクリプトが決める（§3.2 の `step` の `CRS_NEXT_DOC`、`fit-check`）。
K1〜K8 のどの組み合わせでも、スキルは決まった値を読むだけにする。

### 3.2 スクリプト `xddp_profile.py`

| サブコマンド | 役割 |
|---|---|
| `step --workspace-root W --cr-path C --step S` | CR の定義を解決し（下記）、工程 `S` の設定値（§3.3 の表のうち `S` の列にあるものだけ）を JSON で出す。`S` は `2`・`3`・`4a`・`5`・`6a`・`9` |
| `name --workspace-root W --cr-path C` | CR の定義名（`CR_PROFILE`）と `warnings` だけを出す（`## CR Resolution` の Step 1.X が使う） |
| `validate --workspace-root W [--name N]` | 定義を検査する。誤りがあれば終了コード 1、⚠️ だけなら 0。名前を省くと全部 |
| `snapshot --workspace-root W --cr-path C --name N [--dry-run]` | `validate` を通った定義を `base` を展開して `{C}/profile.json` に書く。`fit_check.suggest` の定義も展開して写しの `fit_check.suggest_profile` に入れる。書く前の写しと比べた結果 `{old_name, same, changes}` を出す（`same` は展開後の定義を正規化した JSON の一致。写しが無いときは `same` を常に false にし、`old_name`・`changes` は progress.md の名前で解決した定義と比べる。これで写しの無い CR でも、同じ名前で `/xddp-set-profile` を実行すれば写しを作れる。`changes` は `describe --compare` と同じ形の行）。`--dry-run` は書かずに比べた結果だけを出す。通らなければ書かずに終了コード 1 |
| `describe --workspace-root W --name N [--compare M]` | 定義の要約を人向けに出す。`--compare` で2つの違いを出す |
| `fit-check --workspace-root W --cr-path C --seed-direct-files X` | K8 の判定（§3.4 の K8）。CR の写しがあれば写しだけを読み、`suggest` の定義も写しの `suggest_profile` を使う（定義ファイルを探し直さない）。写しが無い CR では、CR の定義と `suggest` の定義をどちらも名前で探す（今の CR では組み込みの2つなので、今の判定と同じになる） |
| `list --workspace-root W` | 使える定義の名前と説明 |

**写し `profile.json` の書式:** `base` を展開した後の `name`・`description`・`steps`・`fit_check` を持ち、`base` は持たない。
`fit_check` が `null` でなければ、その中に `suggest_profile`（`suggest` の定義を展開したもの。`steps` と `fit_check` を持ち、その `fit_check` の中には `suggest_profile` を入れない）を持つ。
写しには §3.1 の検査規則のうち、キー・値の規則と `fit_check` の向きの規則だけを当てる（ファイル名と `name` の一致・CR フォルダとの衝突は当てない。`suggest_profile` は写しでだけ許すキー）。

**CR の定義の解決（`step`・`name`・`fit-check` 共通）:** CR の写し `{C}/profile.json` があればそれを使う。無ければ progress.md の `**CRプロファイル：**` の名前（無ければ `xddp.config.md` の `CR_PROFILE`、それも無ければ `full`）の定義を探す（独自→組み込みの順）。

`step` は `DEVELOPMENT_MODE` を `{W}/xddp.config.md` から `xddp_config.py` と同じ解釈で読む（既定 `change`）。呼び出し元から渡さない。

`step`・`name` の出力の JSON のキーは、§3.3 の変数名そのものにする（`step` は表の ○ の変数、`name` は `CR_PROFILE` と `PROFILE_WARNINGS`）。
写しや定義に誤りがある・定義が見つからない場合も **終了コード 0** で `full` の設定値を返し、`PROFILE_WARNINGS` に理由を入れる（誤りが無ければ空）。スキルは ⚠️ を表示して続ける（今の Step 1.X 手順3も `full` に戻して警告している）。
必須の引数が無い等の呼び出しの誤りは終了コード 2。

`step` の `CRS_NEXT_DOC`（CRS を次に受け取る文書）は次の規則で決める（今の3か所の判定を1か所にまとめたもの）:

| `DEVELOPMENT_MODE` | `steps.5.run` | `CRS_NEXT_DOC` | 理由 |
|---|---|---|---|
| `change` | どちらでも | `SPO` | 工程4が CRS を受け取る |
| `new` | `run` | `DSN` | 工程4は飛ばし、工程5が受け取る |
| `new` | `cross-only` | `CHD` | `new` では cross SPO ができないので工程5も丸ごと飛ぶ |

今の quick（`merge_crs: true`・`cross-only`）と full（`false`・`run`）では、今の値（`xddp-02-analysis` 7b、`xddp-03-req:84-85`）と同じになる。

### 3.3 スキルに渡す設定値（工程ごと）

`## CR Resolution` は今までどおり `CR_PROFILE` だけを返す（Step 1.X が `xddp_profile.py name --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}` を呼ぶ。
`PROFILE_WARNINGS` が空でなければ ⚠️ で表示して続ける）。各スキルの Returns の注記は変えない。

プロファイルの設定値は、`xddp-common/SKILL.md` に新しく足す節「## Resolve Step Profile」で受け取る。

- **Input:** `CR_PATH`、`STEP`（`2`・`3`・`4a`・`5`・`6a`・`9`）
- **Process:** `xddp_profile.py step --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --step {STEP}` を実行し、出力の JSON の各キーを同じ名前の変数にする。`PROFILE_WARNINGS` が空でなければ ⚠️ で表示して続ける
- **Output:** 下の表のうち、`STEP` の列に ○ のある変数だけ。**この表は Output 節の1か所だけに置く**

| 変数 | 2 | 3 | 4a | 5 | 6a | 9 | 内容 |
|---|---|---|---|---|---|---|---|
| `STEP_MERGE_CRS` | ○ | | | | | | K1。工程2で CRS まで作るか |
| `MERGED_INTO_2` | | ○ | | | | | 判断。工程3が工程2にまとめられているか。値は工程2の K1 |
| `STEP_REVIEW_ROUNDS` | ○ | | ○ | | ○ | | K3。空なら設定どおり（工程2では `STEP_MERGE_CRS` が true のときの CRS のレビュー） |
| `STEP_LIGHT_REVIEW` | | | ○ | | ○ | ○ | K4 |
| `STEP_LIGHT_DOC` | | | | | ○ | | K6 |
| `STEP_SPO_DETAIL` | | | ○ | | | | K2 |
| `STEP_CROSS_ONLY` | | | | ○ | | | K5 |
| `STEP_REGRESSION_MAX_DISTANCE` | | | | | ○ | | K7。空なら距離を限らない |
| `CRS_NEXT_DOC` | ○ | ○ | | | | | 判断。K1×K5×`DEVELOPMENT_MODE`（§3.2 の表） |
| `STEP5_CROSS_ONLY` | | | ○ | | | | 判断。工程4が工程5の扱い（スキップの記録・次のコマンド）を決めるため。値は工程5の K5 |
| `SPO_DETAIL` | | | | ○ | | | 判断。工程5の Step C が SPO を仕上げ直すため。値は工程4a の K2 |
| `PROFILE_WARNINGS` | ○ | ○ | ○ | ○ | ○ | ○ | 誤りの理由（無ければ空） |

`STEP_*` はその工程自身の設定で、どの工程でも同じ名前を使う。`STEP_` の付かない変数は、他の工程の設定から決まる **判断** で、
スクリプトが決めて返す。工程 `S` の列に無い変数は出力に含めないので、スキルは参照しない。

呼び出す場所:

| スキル・手続き | いつ | `STEP` |
|---|---|---|
| `xddp-02-analysis`・`03-req`・`04-specout`・`05-arch`・`06-design`・`09-test` | `CR_PATH` を作った直後（最初の分岐の前） | 自分の工程（`2`・`3`・`4a`・`5`・`6a`・`9`） |
| `xddp-investigate` | `CR_PATH` を作った直後 | `4a`（`STEP_SPO_DETAIL` と `STEP5_CROSS_ONLY` を使う） |
| `regression-status.md` | 手順1 | 節を apply せず、`xddp_profile.py step --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --step 6a` を直接呼び、`STEP_REGRESSION_MAX_DISTANCE` だけを手続きの変数 `REGRESSION_MAX_DISTANCE` で受け取る（呼び出し元の `STEP_*` を上書きしないため。工程9 は自分の `STEP_LIGHT_REVIEW` を持ったまま Regression Status を呼ぶ） |
| `xddp-set-profile` | Step 2 で写しを書いた後 | `5`（新しい定義の `STEP_CROSS_ONLY`） |

K8 は工程4の終わりだけで使うので変数にせず、`fit-check` を呼ぶ。

### 3.4 スキルの分岐の置き換え

決まった形の行は次のとおり置き換える。

| 今 | 後 |
|---|---|
| `（CR_PROFILE = quick の場合のみ追加）MAX_ROUNDS_OVERRIDE: 1`（工程2・6） | `（STEP_REVIEW_ROUNDS が空でない場合のみ追加）MAX_ROUNDS_OVERRIDE: {STEP_REVIEW_ROUNDS}` |
| `（CR_PROFILE = quick の場合のみ追加）EXTRA_REVIEWER_PARAMS: QUICK_PROFILE: true`（工程4・6・9） | `（STEP_LIGHT_REVIEW = true の場合のみ追加）EXTRA_REVIEWER_PARAMS: LIGHT_REVIEW: true` |
| `（CR_PROFILE = quick の場合のみ追加）QUICK_PROFILE: true`（工程6 `DESIGN_CALL_SHARED`） | `（STEP_LIGHT_DOC = true の場合のみ追加）LIGHT_DOC: true` |
| `xddp-02-analysis:167` の前置きの無い `MAX_ROUNDS_OVERRIDE: 1`（Step A-profile の中） | `（STEP_REVIEW_ROUNDS が空でない場合のみ追加）MAX_ROUNDS_OVERRIDE: {STEP_REVIEW_ROUNDS}` |
| 工程2 Step A-profile の中の `QUICK_PROFILE: true`（`:116, 142, 180`）・`EXTRA_REVIEWER_PARAMS: QUICK_PROFILE: true`（`:183-184`） | `LIGHT_DOC: true`・`LIGHT_REVIEW: true`（Step A-profile に入る条件が `STEP_MERGE_CRS` なので、中では条件を書かない。今の quick と同じく、まとめて作るときは必ず渡す） |
| 利用者向けの「`CR_PROFILE: quick` のため」 | 「CR プロファイル `{CR_PROFILE}` の設定により」 |
| `xddp-02-analysis:156` の DETAIL_STEP「AIレビュー中（quick、最大1ラウンド）」・`:179` の AUTHOR_NOTE「（quick, round {round}）」・`:202` の「1ラウンドのAIレビュー」 | 「AIレビュー中（{CR_PROFILE}）」・「（{CR_PROFILE}, round {round}）」・「AIレビュー」（ラウンド数を書かない。`review-loop.md` はラウンド数を呼び出し元に返さず、`:156` はレビューの前に書く行のため。実施したラウンドはレビューファイルに残る） |
| `xddp-04-specout:985` の「quick 時は `1`（…）、full 時は …」 | 「`STEP_REVIEW_ROUNDS` が空でなければその値（設定が明示的に `0` なら `0`）、空なら `REVIEW_MAX_ROUNDS.SPO`（既定 3）」 |

決まった形にならない箇所の、置き換え後の条件:

| 場所 | 今の条件・内容 | 後 |
|---|---|---|
| `xddp-02-analysis` Step A-profile（`:98`） | `CR_PROFILE = quick` | `STEP_MERGE_CRS = true` |
| 同 7b（`:157-162`） | new なら CHD、それ以外は SPO | `CRS_NEXT_DOCUMENT_TYPE` = `CRS_NEXT_DOC`（7b の手順を1行にする） |
| 同 12b・13（`:198-203`） | 次は `/xddp-04-specout` | 変えない（工程4 Step -1 が new の分岐を持つため） |
| `xddp-03-req` Step -1（`:24`） | `CR_PROFILE = quick` | `MERGED_INTO_2 = true` |
| `xddp-03-req` Step B（`:84-85`） | new なら DSN、それ以外は SPO | `CRS_NEXT_DOCUMENT_TYPE` = `CRS_NEXT_DOC` |
| `xddp-02-analysis:209`・`xddp-03-req:41`・`xddp-05-arch:108` の到達条件の注記 | `CR_PROFILE` = `full` | 各ファイルの Step -1／Step A-profile の否定（`STEP_MERGE_CRS = false`・`MERGED_INTO_2 = false`・`STEP_CROSS_ONLY = false`） |
| `xddp-04-specout` Step -1（`:48-65`。new の分岐の中） | `CR_PROFILE = quick` なら工程5も ⏭️ にし、次は `/xddp-06-design` | `STEP5_CROSS_ONLY = true` なら同じ |
| `xddp-04-specout` Step 0.55（`:112-113, 122-129`） | `CR_PROFILE` を渡す。quick ならラウンド1 | `SPO_DETAIL: {STEP_SPO_DETAIL}` を渡す。`STEP_REVIEW_ROUNDS` が空でなければ（設定が明示的に `0` のときを除き）その値 |
| `xddp-04-specout` Step 0.55 の説明文（`:116-120`） | 「quick でも探索の深さは制限しない」等 | 「プロファイルに依らず」 |
| `xddp-04-specout` Step C5・Step D（`:1149-1211`） | K8 の判定と文言・`ESCALATION_SUGGESTED` | 下の K8 の段落 |
| `xddp-05-arch` Step -1（`:67`） | `CR_PROFILE = quick` | `STEP_CROSS_ONLY = true` |
| `xddp-05-arch` Step C 手順3（`:507-508`） | `CR_PROFILE: {CR_PROFILE}` を渡す | `SPO_DETAIL: {SPO_DETAIL}` |
| `xddp-05-arch:497, 524` の注記 | 「`CR_PROFILE: quick` の Step -1 の経路では」 | 「`STEP_CROSS_ONLY = true` の Step -1 の経路では」 |
| `xddp-06-design` Step A3 手順4（`:377`） | `（CR_PROFILE = quick の場合のみ）--max-distance 1` | `（STEP_REGRESSION_MAX_DISTANCE が空でない場合のみ）--max-distance {STEP_REGRESSION_MAX_DISTANCE}` |
| `xddp-investigate` 手順5（`:58-59`） | `CR_PROFILE: {CR_PROFILE}` を渡す | `SPO_DETAIL: {STEP_SPO_DETAIL}` |
| `xddp-investigate`（`:242-247`） | `CR_PROFILE = full` かつ工程5が ⬜／🔄 | `STEP5_CROSS_ONLY = false` かつ工程5が ⬜／🔄。「または quick」→「または `STEP5_CROSS_ONLY = true`」 |
| `specout-doc-levels.md` | Input `CR_PROFILE`、`If CR_PROFILE = quick` | Input `SPO_DETAIL`、`If SPO_DETAIL = brief`（Process の中身は変えない。冒頭の説明「`CR_PROFILE` から決める」→「`SPO_DETAIL` から決める」） |
| `reviewer-checklists/CRS.md:62` | `CR_PROFILE: quick` かつ `DEVELOPMENT_MODE: new` | 「`NEXT_DOCUMENT_TYPE` が CHD のとき（工程4・5がともに飛ぶ経路）」 |
| `review-loop.md:15-16, 23` | `CR_PROFILE: quick` の説明 | プロファイルの設定値の説明 |
| `xddp-common` Step 1.X（`:98-111`） | progress.md の名前を読み、`full`/`quick` 以外は `full` | `xddp_profile.py name --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}` の `CR_PROFILE` を返す。`PROFILE_WARNINGS` が空でなければ ⚠️ で表示して続ける |

**K8（`xddp-04-specout` Step C5・Step D）:**

`fit-check` は CR の写しの `fit_check` と `suggest_profile` から、次の JSON を返す（写しを作った時点で工程5の向きの制約を検査済みなので、後で定義ファイルが書き換わっても判定は変わらない）。

| キー | 内容 |
|---|---|
| `triggered` | `when: over` で `X > seed_direct_files`、または `when: under` で `X ≤ seed_direct_files` のとき true。`fit_check: null` なら false |
| `when`・`threshold`・`suggest` | 定義の値 |
| `defer_step5` | `triggered` かつ `when: over` かつ今の定義の `steps.5.run` が `cross-only` で `suggest` の定義が `run` のとき true |
| `changes` | `describe --compare` と同じ、今の定義と `suggest` の定義の違い（人向けの行の配列） |

Step C5 は `triggered` のときだけ通知する。

- `when: over` の通知: 「⚠️ シードの直接参照ファイル数（{X}）が CR プロファイル `{CR_PROFILE}` の目安（{threshold} ファイル以下）を超えています。`{suggest}` への切替を勧めます: `/xddp-set-profile {CR} {suggest}`。切り替えると変わること: {changes}」（`suggest` の定義ファイルがその後書き換わっていれば、切替のときに `/xddp-set-profile` が検査して知らせる）。note-add の文は「規模の目安の超過: シードの直接参照ファイル数{X}件（目安{threshold}以下。`{suggest}` を推奨）」
- `when: under` の通知: 「ℹ️ シードの直接参照ファイル数（{X}）は `{suggest}` の目安を満たしています。以降の工程を `{suggest}` で進めることもできます: `/xddp-set-profile {CR} {suggest}`（工程2・3・4は完了済みのためやり直しません。以降に変わること: {changes}）」
- `ESCALATION_SUGGESTED` = `defer_step5`

Step D の分岐は次のとおりにする（今の分岐の順序のまま、条件だけ変える）。

- `ESCALATION_SUGGESTED` = true: 今と同じく工程5のスキップを記録しない。案内は「切り替える場合: `/xddp-set-profile {CR} {suggest}` → `/xddp-05-arch {CR}`／`{CR_PROFILE}` のまま続ける場合: （`HAS_CROSS` = false）`/xddp-06-design {CR}`／（true）`/xddp-05-arch {CR}`」。
  `defer_step5` は今の定義が `cross-only` のときしか立たないので、「続ける場合」の案内は正しい
- それ以外で `STEP5_CROSS_ONLY = true` かつ `HAS_CROSS` = false: 工程5を ⏭️ にし、次は `/xddp-06-design`
- それ以外: 次は `/xddp-05-arch`

組み込みの2つでは、通知の数値・切替先・Step D の分岐は今と同じになる。文言は定義名を埋め込む形に変わる。

### 3.5 エージェントの引数の名前

`QUICK_PROFILE` は「quick のときの動き」を名前に持つため、独自の定義では意味が合わない。次のように分ける。

| 今 | 後 | 対象 |
|---|---|---|
| `QUICK_PROFILE`（レビュアー） | `LIGHT_REVIEW` | `xddp-reviewer`、`reviewer-checklists/SPO.md`・`CHD.md`・`TSP.md`、`cross-artifact-review.md:26` |
| `QUICK_PROFILE`（作成側） | `LIGHT_DOC` | `xddp-analyst-agent`・`xddp-spec-writer-agent`（K1）、`xddp-designer-agent`（K6） |

中身（何を省き、何を省かないか）は変えない。エージェント本文の「quick」（例: `xddp-designer-agent.md:23, 95, 98, 126`）は
「工程5を飛ばすプロファイル」「軽くするとき」に言い換える。

### 3.6 その他

- **`regression-status.md`（K7）:** 15行目の方針（呼び出し元に依存せず、手続きが自分で CR の値を解決する）は保つ。
  手順1 を「`xddp_profile.py step --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --step 6a` の `STEP_REGRESSION_MAX_DISTANCE` を `REGRESSION_MAX_DISTANCE` とする」に変え（§3.3 の呼び出し元の表）、
  `REGRESSION_PARAMS_KEY` の先頭の `{CR_PROFILE}` を `{REGRESSION_MAX_DISTANCE}` に変える（空のときも区切りの `|` は残す。`chd_regression.py` が先頭の空の値を扱えるかを実装時にテストで確かめる）。
  工程6 Step A3 の `--max-distance`（`:377`）も同じスクリプト・同じ `--step 6a` の値で、どちらも CR の写し `profile.json` から来るので食い違わない。
  名前だけ違って距離が同じ定義に切り替えても、回帰の範囲を古いと判定しない
- **CR の写し（`{CR_PATH}/profile.json`）:** `xddp-01-init` と `xddp-set-profile` だけが `snapshot` で書く。以降のスキルは写しを読むので、
  CR の途中で独自の定義ファイルを書き換えても消しても、その CR の動きは変わらない。書き換えた定義を CR に効かせるには
  `/xddp-set-profile {CR} {名前}` を実行する（同じ名前でも写し直す）。写しが無い CR（今ある CR）は名前で解決する
- **`xddp_progress.py set-profile`:** `full`/`quick` の固定の検査をやめ、名前の書式（小文字・数字・ハイフン）だけを検査する（CLI は変えない）。
  定義があるかの検査は、スキルが先に `validate` で行う
- **`xddp-set-profile`:**
  - Step 1: `xddp_profile.py validate --workspace-root {WORKSPACE_ROOT} --name {NEW_PROFILE}` で検査し、終了コード 1 なら誤りを伝えて止める（`:29` の `full`/`quick` の検査を置き換える）。
    続けて `snapshot --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --name {NEW_PROFILE} --dry-run` を呼び、`old_name` が `NEW_PROFILE` と同じで `same` が true なら「既に {NEW_PROFILE} です」と伝えて止める。名前が同じでも `same` が false なら Step 2 へ進む（写し直す）
  - Step 2: `snapshot --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --name {NEW_PROFILE}` で写しを書き、出力の `old_name`（`OLD_PROFILE`）と `changes`（`PROFILE_CHANGES`）を控える。`xddp_progress.py set-profile` でヘッダを書く。続けて "## Resolve Step Profile"（`STEP: 5`）で新しい写しの `STEP_CROSS_ONLY` を得る（`NEW_CROSS_ONLY`）
  - Step 2.5（K9）: 工程5を ⬜ に戻す条件を「`NEW_CROSS_ONLY = false` かつ工程5が `⏭️ スキップ（対象外）` または `⏭️ スキップ（cross DSN のみ生成）`」にする
  - Step 4: 影響の説明は Step 2 の `PROFILE_CHANGES` を使う（古い定義ファイルを探し直さないので、書き換え・削除されていても比べられる）。写しが無い CR では、`snapshot` が古い側を progress.md の名前で解決して比べる
  - description・argument-hint・Arguments の `{full|quick}` → `{プロファイル名}`
- **工程5の状態の文字列:** `⏭️ スキップ（quick: cross DSN のみ生成）` を `⏭️ スキップ（cross DSN のみ生成）` に変える（`xddp-05-arch/SKILL.md:83`、判定側 `xddp-set-profile/SKILL.md:47`、smoke のシード `test-fixtures/.../phase06-multi-quick/.../progress.md`）
- **`xddp-01-init`:** `--profile {名前}` は `validate --workspace-root {WORKSPACE_ROOT} --name {名前}` で検査し、終了コード 1 なら誤りを伝えて止める（今も不正な値は止めている。人が明示した引数のため）。
  `xddp.config.md` の `CR_PROFILE` が誤っていれば `full` で続けて ⚠️（今と同じ）。progress.md を作った後に `snapshot --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --name {CR_PROFILE}` で写しを書く。
  description・argument-hint の `{full|quick}` → `{プロファイル名}`
- **`specout_bfs.py`:** `BRIEF_NOTE` を「> 記載量を減らす設定（spo_detail: brief）のため代表例のみ記載。詳細は discovery-log.md を参照」に変える。
  `drop_note_prefix`（`:7927`）には新旧両方の文言を入れ、既にある SPO を仕上げ直したときに古い注記が残らないようにする（`tests/test_specout_bfs.py` の該当テストも直す）
- **CR 名の禁止:** プロファイル名は `/xddp-set-profile` の CR 番号の後に置く語になる。`xddp-common/SKILL.md:58` の命名上の注意と
  `xddp.config.md:25` の禁止リストの「`full`・`quick`」を「プロファイル名（組み込みの `full`・`quick` と `xddp-profiles/` の定義名）」にする。
  衝突は `validate` が ⚠️ で知らせる（§3.1）

---

## 4. 影響範囲

- 影響するスキル・コマンド: `xddp-01-init`・`02`・`03`・`04`・`05`・`06`・`09`・`xddp-set-profile`・`xddp-investigate`、`xddp-common`（Step 1.X・新しい節「## Resolve Step Profile」・3つの共通プロシージャ・4つのチェックリスト）、レビュアーと作成側の3エージェント、`regression-status` を呼ぶ5スキル（`xddp-06-design`・`09-test`・`investigate`・`revise`・`feedback`。呼び方は変わらない）
- 影響する工程: 2・3・4a・5・6a・9（工程7・8・10・11 は今もプロファイルで分岐していない）
- 後方互換性: 考えない（CLAUDE.md の方針）。既存の CR は写し `profile.json` が無いので、`step`・`name`・`fit-check` とも名前で解決し、今と同じ設定値・判定になる（組み込みの2つしか無いため）。写しを作るには `/xddp-set-profile {CR} {今の名前}` を実行する。
  回帰の範囲の記録はキーが変わるため、既存の CR で工程6の後に Regression Status を見ると「古い」と出る（`/xddp-06-design {CR} regression` でやり直せる）。
  既存の CR の progress.md に残る `⏭️ スキップ（quick: cross DSN のみ生成）` は、`/xddp-set-profile` で full に戻すときに ⬜ へ戻らない（新しい CR では起きない）

### 4.1 動きが変わらないことの確かめ方

- `test_xddp_profile.py`:
  - `quick.json`・`full.json` について、工程ごとの `step` の出力が §1.4 の今の値（K1〜K7 と `CRS_NEXT_DOC` の2×2・`STEP5_CROSS_ONLY`・`SPO_DETAIL`）と一致する
  - `step` が、§3.3 の表で ○ の無い変数を出さない（工程をまたいで値が漏れない）。`STEP` が表に無い値なら終了コード 2
  - `fit-check` が、今の Step C5 の判定（quick で >5、full で ≤5）と `defer_step5`（quick→full で true）を再現する
  - `base` の展開（キー単位の重ね・`null` の上書き・`fit_check` の置き換え・5段・循環）、§3.1 の検査規則の各行、`fallback`、`snapshot` の写しを読むこと
- 置き換えの後、`ClaudeCode/.claude/` 配下に `CR_PROFILE` = `quick`・`CR_PROFILE` = `full` の条件（書き方の揺れを含む）、`QUICK_PROFILE`、`quick:` の状態の文字列が残っていないことを確かめるテストを入れる
  （組み込みの定義 `profiles/quick.json` は除く）。あわせて `skills/`・`agents/` の `.md` に残る語「quick」を全部列挙し、許可する行（組み込みの定義名としての例示・`xddp.config.md` の説明）を表にしてテストで照合する（「1ラウンド」等の直書きの取り残しを拾う）。`skills/` に定数の `MAX_ROUNDS_OVERRIDE: `1`` が残っていないことも確かめる（`xddp-02-analysis:167` は前置きも語「quick」も無いため、上の検査では拾えない）
- `make test` を緑にする。smoke はユーザーが実施する（シードの文字列を直すのは §3.6）

### 4.2 対象外

- 工程の並び・「次のコマンド」の案内を定義から作ること（§1.3 の次のプラン）
- 工程4・6・7・8・9・10・11 を飛ばす設定
- `DEVELOPMENT_MODE`（change/new）。種別の軸として次のプランで扱う（このプランでは `CRS_NEXT_DOC` の入力として読むだけ）

### 4.3 リスク

- 1つのスキルが見る変数は、多くて5個（工程6: `STEP_REVIEW_ROUNDS`・`STEP_LIGHT_REVIEW`・`STEP_LIGHT_DOC`・`STEP_REGRESSION_MAX_DISTANCE`・`PROFILE_WARNINGS`）。
  名前はどの工程でも同じで、工程番号を持たないので取り違えにくい。調整を足しても、その工程の出力だけが増える
- 各スキルに「## Resolve Step Profile」の呼び出しが1つ増える。呼び忘れると変数が無いまま分岐することになるので、
  refcheck の既存の検査（未定義のプレースホルダの検出）で拾えるかを実装時に確かめ、拾えなければ `STEP_*` を使うスキルが呼び出しを持つことをテストで確かめる
- 独自の定義の組み合わせは smoke で通していない。組み合わせで決まる分岐（CRS の次の文書・規模の判定）はスクリプトが決め、
  通していない向きの切替（§3.1 の `fit_check` の規則）は検査で誤りにする。それ以外の K1〜K8 は今もそれぞれ独立した条件の分岐であり、
  組み合わせても後の工程の入力は欠けない（工程3を飛ばすのは CRS を工程2が作るときだけ、工程5を飛ばしても cross DSN は作る）
- 写しを置くことで、定義ファイルを直しても CR に効かないことに人が気づかないおそれがある。`/xddp-status` の表示は変えないが、
  `xddp.config.md` の説明と `/xddp-set-profile` の報告に「書き換えた定義は `/xddp-set-profile` で写し直すまで効かない」と書く

### 4.4 工程を飛ばす設定を足さない理由

今 quick が飛ばす工程は、代わりに成果物を作る工程が決まっている（工程3の CRS は工程2が作る。工程5の cross DSN は残す）。
工程4・6 等を飛ばすと SPO・CHD を受け取る後の工程の入力が欠ける。飛ばせる工程を増やすときは、工程ごとに代わりの成果物と約束を決めるプランを別に立てる。

---

## 5. 確認項目

- [x] スキルの同期（§2 の全ファイルを更新済み）
- [x] §4.1 のテストが通る（今の値との一致・`fit-check`・`base`・検査規則・写し）
- [x] `CR_PROFILE` = `quick` の条件・`QUICK_PROFILE`・`quick:` の状態の文字列の残りが無い（§4.1）
- [x] `make test` 緑（refcheck の検査I の warning があれば、消えた見出しを確かめる）
- [x] README.md: フェーズ説明テーブルの「`quick`:」の注記、`/xddp-01-init`・`/xddp-set-profile` の引数、「決定的処理スクリプト」の表（`xddp_profile.py`）、ファイル構成の図（`profiles/`・`xddp-profiles/`・`{CR}/profile.json`）
- [x] CLAUDE.md:「ファイルの置き場所」の表に `skills/xddp-common/profiles/` を足す。「予約名と設定ファイル」に、プロファイル名を CR 名に使えないことを足す
- [x] `xddp.config.md` テンプレート: `CR_PROFILE` の説明（独自の定義の置き場所・書き方・`base` の規則・`validate` の使い方・写しの扱い）、CR 名の禁止リスト
- [x] `xddp-common/SKILL.md` の命名上の注意
- [x] `tools/README.md:162`・`tools/harness/smoke_config.md:165` の `QUICK_PROFILE` を `LIGHT_REVIEW` に
- [x] `docs/adr/ADR-0027-regression-scope-from-chd.md:37`（R6）: 距離は定義の `regression_max_distance` で決まり、キーもその値になることを追記する
- [x] ADR-0041 を追加
- [x] 実行時ファイルにプランへの参照・変更の経緯を書いていない（refcheck 検査F）
- [x] 特定ドメインへの偏りがない（定義の説明・例）

---

## 6. 人が決めること

1. **独自の定義の置き場所:** 案は `{WORKSPACE_ROOT}/xddp-profiles/`。代わりに `xddp.config.md` の中に書く案もあるが、
   入れ子の値を Markdown から読むと検査が弱くなるため、別ファイルを勧める
2. **このプランに工程の並び・「次のコマンド」の定義化を含めるか:** 案は含めない（§1.3）。含めるとプランが大きくなり、
   動きを変えない移行と、新しい仕組みの導入が混ざるため

---

## 7. レビュー

AIレビュー結果: [plans/review/PLAN-20261206-profile-definition-table-review.md](review/PLAN-20261206-profile-definition-table-review.md)

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-06 |
| 備考 | 2026-12-06 実装完了。`make test` 緑（refcheck の warning 2件〔検査B・invoke-reviewer.md〕は変更前からあるもの。検査I の warning なし）。smoke は未実施（ユーザーが実施）。実装で決めたこと: ①`step` の空の値は `""`（JSON の null にしない。`REGRESSION_PARAMS_KEY` にそのまま埋め込むため）②`PROFILE_WARNINGS` は配列 ③§4.1 の残りの検査は `tools/harness/tests/test_profile_leftovers.py`（`STEP_*` を使う SKILL.md が "## Resolve Step Profile" を呼ぶことも見る。refcheck の既存の検査では呼び忘れを拾えないため）④`xddp-02-analysis` の見出し「## Step A-profile: CR_PROFILE Branch」・`xddp-03-req`／`xddp-05-arch` の「## Step -1: CR_PROFILE Check」は参照を壊さないため名前を変えていない ⑤`xddp-set-profile` の行番号での参照（`xddp-revise/SKILL.md` 35行目）を書き換えのついでに消した |
