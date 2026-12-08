# PLAN-20261206-req-test-requirements-handoff

作成日: 2026-12-06  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

### 1.1 解決したい課題

**課題A：要求書（REQ）の「4. テスト要求」が工程9まで届く保証がない**

REQ のテンプレートには「## 4. テスト要求」「### 4.2 結合テスト」があり、人がテストしたい内容（テスト対象・シナリオ・合否基準・環境）を書く
（`xddp-01-init/templates/01_req-template.md`）。しかし、工程2以降にこれを引き継ぐ決まりが無い（2026-12-07 確認）。

- 「テスト要求」の語は、skills・agents の Markdown のうち `01_req-template.md` にしか現れない（grep。ほかに現れるのはテストコード `xddp-01-req-assist/scripts/tests/test_xddp_req_assist.py` だけ）
- 工程2の analyst は REQ のすべての `.md` を読むが、テスト要求の扱いは決まっていない。決まった手順で拾われなかった記述は、
  手順9c「Any other unrecorded descriptions … record at the best-fit USDM level」で扱われるだけ（`xddp-analyst-agent.md` の「### Analysis Method」の 9. c.）。
  テスト要求が SR/SP になるか、どこにも残らないかは LLM 次第。工程3の spec-writer も REQ を直接読む（`xddp-spec-writer-agent.md`「### Inputs」の `REQUIREMENTS_DIR`）
- 工程9のテスト設計役の入力は CHD・CRS・SPO・VERIFY で、REQ を読まない（`xddp-test-writer-agent.md`「### Inputs」「### Optional Inputs」）。
  テストケースの「対応確認項目」は CHD の確認項目（§7）を指す（`09_test-specification-template.md`「## 3. テストケース一覧」の注記）
- 工程9の AI レビューの参照ファイルにも REQ が無い（`xddp-09-test/SKILL.md`「## Step B」の `REFERENCE_FILES`）。cross の TSP は AI レビューを受けない（同 Step B は `AFFECTED_REPOS` だけを回す）

開発モード `defect`（`PLAN-20260808-cr-mode-and-defect-flow`、実装完了）では、`/xddp-01-req-assist` が REQ の 4.2 に
「#### 対策の確認（再現テスト環境）」を必ず置く（`xddp-01-req-assist/kinds/defect.json` の `req_required`）。
今のままでは、その確認がテスト仕様書（TSP）に入る保証がない。

**課題B：人が実施するテストの結果を工程10で記録する経路がない**

再現テスト環境やシステム全体での確認は、AI が使える環境で行えるとは限らない。確認は人が行ってよいが、その結果を記録する経路が要る。

- 工程10のテスト実行役は、TSP の自動化 ○ のテストケースのテストコードを書いて実行する（`xddp-test-runner-agent.md`「### Phase A: Test Execution」の1.）。
  自動化 ✕ のテストケースを誰が実施するかは決まっていない。`cross` だけ「record outcomes manually if no runnable harness exists」とあるが、誰が記録するかは決まっていない（同 Phase A の1.）
- テスト結果記録（TRS）には結果「未実施」がある（`10_test-results-template.md`「## 1. テスト実施概要」「## 2. テスト結果一覧」）。
  しかし `xddp-10-test-run`「## Step B: Handle Test Results」の分岐は「全 TC 合格」と「NG あり」だけで、未実施のテストケースの扱いが無い
  （`未実施` は `xddp-10-test-run/SKILL.md` に現れない。grep）

**課題C：修正前の版で現象が出ることを、工程10で確かめる仕組みがない**

`xddp_vcs.py` のサブコマンドは `detect`・`branch`・`commit`・`revert`・`status` だけで（2026-12-06 確認）、工程10には修正前の版で実行する仕組みが無い。

### 1.2 目的

- REQ の「4.2 結合テスト」に書いたテスト要求を、工程9が TSP のテストケースに必ず対応づける。漏れはスクリプトで検査し、意味の対応は AI レビューで見る（課題A）
- TSP のすべてのテストケースに実施者（AI／人）を持たせ、人が実施するテストケースの結果を工程10で記録できるようにする。人の NG も AI の NG と同じく原因・影響を記録し、次の案内へ進める（課題B）
- 修正前の版での確認は人が行う前提にする。AI が修正前の版を用意して実行する仕組みは作らない（課題C。3.15）

### 1.3 方針

- **CRS のフォーマットは変えない。** テスト要求はシステムの仕様ではないため、USDM の要求・仕様にしない。工程9が REQ を直接読む（3.1）
- **確認は AI で閉じなくてよい。** 実施者が人のテストケースは、工程10で人が結果を入れる。AI は実施手順と期待結果を示す
- **漏れの検査はスクリプトで行う。** テスト要求の小見出しと TSP のテストケースの対応は機械的に照合できる。意味の対応はレビューで見る
- **テスト要求は人の依頼として扱う。** AI が CRS・CHD との関係を確かめられなくても落とさない。CRS との食い違いは人に尋ねる（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」）
- **すべての開発モードに効く。** 不具合修正の CR に限らない

### 1.4 設計判断の一覧

| # | 判断 | 節 |
|---|---|---|
| D1 | 工程9が REQ の 4.2 を直接読む（CRS・CHD を経由しない） | 3.1 |
| D2 | 漏れの検査は小見出しの単位でスクリプトが行い、項目の単位はレビューで見る | 3.7 |
| D3 | 人の確認は工程10の「## Step A2」で受ける。人の NG はテスト実行役が分析だけを行い、NG の種別で次の案内を分ける | 3.13 |
| D4 | cross の TSP にも AI レビューのループを回す | 3.8 |
| D5 | TSP の 3.1〜3.5 のすべてのテストケースに実施者を持たせる（3.16 の案A） | 3.4・3.16 |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-01-init/templates/01_req-template.md` | 修正 | 4.2 の記入ガイド（小見出し・項目の分け方、確認する人、書く場所）（3.2） |
| `ClaudeCode/.claude/agents/xddp-analyst-agent.md` | 修正 | 手順2・9で REQ の「4. テスト要求」を USDM にしない。振る舞いの要求の候補は手順6（§4）と §3 の「要確認」の行に記録（3.3） |
| `ClaudeCode/.claude/skills/xddp-02-analysis/SKILL.md` | 修正 | Step B1.5・手順13・Step D の未回答の案内に、テスト要求を要求にするかの行は Section 5 だけに載ることを足す（3.3） |
| `ClaudeCode/.claude/agents/xddp-spec-writer-agent.md` | 修正 | 見出し「### Test Requirements in REQ (all modes)」を足し、すべてのモードで REQ の「4. テスト要求」から UR/SR/SP を作らない。候補は ANA §3 の回答に従う。MODE=create の手順1・MODE=fix の手順3 から参照する（3.3） |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/ANA.md` | 修正 | #1 の対象からテスト要求を外す（3.3） |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/CRS.md` | 修正 | #7 の対象からテスト要求を外す。#9 に、テスト要求を要求にするかの未回答の行は Section 5 だけでよいという例外を足す（3.3） |
| `ClaudeCode/.claude/skills/xddp-09-test/templates/09_test-specification-template.md` | 修正 | 3.1〜3.4 に「実施者」の列、3.4 に前提条件・操作・期待結果の列、「3.5 要求書のテスト要求」「4.4 テスト要求網羅」、注記の例外（3.4） |
| `ClaudeCode/.claude/agents/xddp-test-writer-agent.md` | 修正 | 入力 `REQ_FILE`・`REQ_COVERAGE_FIXES`、`REPO_PATH` の説明、修正のときのテスト方式の検出の省略、3.5・4.4・実施者の規則、規則のラベルの変更（3.5） |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/TSP.md` | 修正 | #1・#7 の例外、テスト要求・人のテストケース・CRS との食い違いの項目（3.6） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/md_sections.py` | 追加 | Markdown の節・小見出し・プレースホルダーの解析（`xddp_req_assist.py` から移す）（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_md_sections.py` | 追加 | 上のスクリプトのテスト |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py` | 修正 | 節の解析を `md_sections.py` から使う（振る舞いは変えない）（3.7） |
| `ClaudeCode/.claude/skills/xddp-09-test/scripts/tsp_req_coverage.py` | 追加 | REQ の 4.2 のテスト要求と、CR の全 TSP（cross を含む）の 3.5 の対応を照合する（3.7） |
| `ClaudeCode/.claude/skills/xddp-09-test/scripts/tests/test_tsp_req_coverage.py` | 追加 | 上のスクリプトのテスト |
| `ClaudeCode/.claude/skills/xddp-09-test/SKILL.md` | 修正 | `REQ_FILE` の受け渡し、「## Step A2」網羅の検査、Step B の REQ の参照と cross の TSP のレビュー、Step B2（3.8） |
| `ClaudeCode/.claude/skills/xddp-review/SKILL.md` | 修正 | `test` の `REFERENCE_FILES` に REQ を足す（3.9） |
| `ClaudeCode/.claude/skills/xddp-10-test-run/templates/10_test-results-template.md` | 修正 | 結果の値「人の確認待ち」、件数の行、「確認者」の列・行、「NG の種別」の行（3.10） |
| `ClaudeCode/.claude/agents/xddp-test-runner-agent.md` | 修正 | 実施者が人のテストケースは実行しない。`MODE: analyze-human-ng` で人の NG を分析する。NG の種別を書く（3.11） |
| `ClaudeCode/.claude/skills/xddp-10-test-run/scripts/trs_human.py` | 追加 | 人の確認待ち・未実施のテストケースの一覧と、人の結果の TRS への記入（3.12） |
| `ClaudeCode/.claude/skills/xddp-10-test-run/scripts/tests/test_trs_human.py` | 追加 | 上のスクリプトのテスト |
| `ClaudeCode/.claude/skills/xddp-10-test-run/SKILL.md` | 修正 | Step -1 の再開の判定、「## Step A2: Human Confirmation」、Step B の未実施・NG の種別の分岐（3.13） |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | `test` の対象から TSP 3.5 を外す（3.14） |
| `README.md` | 修正 | 決定的処理スクリプトの表（`md_sections.py`・`tsp_req_coverage.py`・`trs_human.py`）、工程9・10の説明（3.17） |
| `docs/adr/ADR-{NNNN}-req-test-requirements-handoff.md` | 追加 | D1〜D5 の設計根拠。番号は実装時に空いている番号（3.17） |
| `docs/adr/README.md` | 修正 | 上の ADR の行を一覧に足す（3.17） |

---

## 3. 変更内容

### 3.1. 引き継ぎの経路（設計判断 D1）

**工程9のテスト設計役が REQ の「4.2 結合テスト」を直接読む。** CRS・CHD を経由しない。

| 経路の案 | 得失 |
|---|---|
| **工程9が REQ を直接読む（採用）** | 変える所が工程9に集まる。CRS のフォーマットを変えない。REQ は工程1の完了時に人が確定させている |
| CRS に「テスト要求」の節を足し、工程2・3で写す | CRS のフォーマット・analyst・spec-writer・レビューのチェックリスト・`xddp-md2excel` 等に及ぶ。テスト要求は USDM の要求・仕様ではない |
| 工程6の設計役が CHD §7 に写す | CHD はリポジトリ・バッチごとで、システム全体の確認の置き場所に合わない |

採用案の弱点: 工程3以降に要求が変わっても REQ は書き換わらない（`/xddp-feedback` は CRS を直す）。テスト要求が古いままになり得る。
このため、TSP のレビューに REQ を参照ファイルとして渡し（3.8・3.9）、チェックリストに「テスト要求が CRS の今の要求と食い違っていないか」を足す。
食い違いは人に尋ねる形で示す（3.6 の #13）。

**理由:** テスト要求は「何をどう確かめたいか」という人の依頼で、システムの振る舞いの仕様ではない。USDM に混ぜると CRS の網羅・TM の対象が濁る。
工程9だけが使うものを工程9が読めば、途中の工程の約束を変えずに済む。

### 3.2. REQ のテンプレート（4.2 の記入ガイド）

**変更前:**
```
> テストしたい内容を自由に記述する。以下は参考の観点であり、必要な項目だけ触れればよい
> （すべて埋める必要はない。詳細に書きたい場合は項目を増やしてよい）。
> 参考の観点：テスト対象、確認したい組み合わせ・シナリオ、合否基準、環境・自動化方針（必要な場合のみ）
```

**変更後:**
```
> テストしたい内容を自由に記述する。以下は参考の観点であり、必要な項目だけ触れればよい
> （すべて埋める必要はない。詳細に書きたい場合は項目を増やしてよい）。
> 参考の観点：テスト対象、確認したい組み合わせ・シナリオ、合否基準、環境・自動化方針（必要な場合のみ）、確認する人（AI／人）
> 確かめたいことが複数ある場合は、1つずつ `####` 小見出しにする。工程9は小見出しごとにテストケースを対応づけ、漏れを検査する。
> 1つの小見出しに複数の確認（例: 箇所ごとの確認）を書く場合は、箇条書きで1項目ずつ分ける。工程9は項目ごとにテストケースを作る。
> 確認を AI が使えない環境で行う場合は、確認する人を「人」と書く（工程10で人が結果を入れる）。
> テスト要求はこのファイル（REQ-{CR}.md）の 4.2 に書く。`01_requirements/` の他のファイルに書いたテスト要求は、工程9の漏れの検査の対象にならない。
```

小見出しが無い 4.2 も扱う（4.2 全体を1つのテスト要求とみなす。3.7）。

**理由:** 小見出しは機械で照合できる単位になる（D2）。項目の箇条書きは、1つの小見出しに複数の確認を書く `defect` の REQ（「対策の確認（再現テスト環境）」に修正後の確認・修正前の再現・横展開の箇所の確認が入る。`rca-template.md` の「『対策の確認（再現テスト環境）』に書く項目」）でも、レビューが項目ごとの TC の有無を見られるようにする。
書く場所の制約は、`REQ_FILE` が `REQ-{CR}.md` だけであること（3.5）を人に伝えるため。（必要な場合のみ）は変更前と同じく「環境・自動化方針」にかける。

### 3.3. 工程2・3（テスト要求を USDM にしない）

**`xddp-analyst-agent.md`「### Analysis Method」の手順2**

変更前:
```
2. For each requirement item in the requirements document, determine its **USDM level** using the criteria below.
   Then record it in ANA Section 2 with the classification and rationale.
```

変更後:
```
2. For each requirement item in the requirements document, determine its **USDM level** using the criteria below.
   Then record it in ANA Section 2 with the classification and rationale.
   Exclude the descriptions under「## 4. テスト要求」of `REQ-{CR_NUMBER}.md`: they are test requests (what to confirm and how),
   not requirements of the system. Process step 9 reads them directly. Do not record them in §2 as UR/SR/SP.
   If a description there states a behavior of the system that the other sections do not state
   (e.g.「この条件では〜しないこと」), record it in step 6 as
   「テスト要求に書かれた要求の候補: {要約}（REQ 4.2 {小見出し}）」, and add a row to §3 (step 5):
   該当UR `—`, 曖昧な点「REQ 4.2 {小見出し} の『{記述}』を要求にするか」, 想定される解釈A「要求にする（{要約}）」,
   想定される解釈B「要求にしない（テスト要求のまま）」, 確認要否 `要確認`, 回答 `未回答`. A human decides whether to raise it to a requirement.
```

**同 手順9**

変更前:
```
9. **Full-document residual check (coverage guard):** Check whether any descriptions in each CR file remain unrecorded in §2 beyond what was covered in steps 1–8. Process in this order:
```

変更後:
```
9. **Full-document residual check (coverage guard):** Check whether any descriptions in each CR file remain unrecorded in §2 beyond what was covered in steps 1–8. Descriptions excluded in step 2 (「## 4. テスト要求」of `REQ-{CR_NUMBER}.md`) are not part of this check. Process in this order:
```

**`xddp-spec-writer-agent.md`**: 「### Status Rules (all modes)」の後（「### MODE=create」の前）に見出しを足す。すべてのモード（create・update・update-design・fix）に効かせる

```
### Test Requirements in REQ (all modes)
- Do not derive UR/SR/SP from「## 4. テスト要求」of `REQ-{CR_NUMBER}.md` (process step 9 reads it directly).
  This applies in every mode, including MODE=fix even when a review finding asks for it (MODE=fix step 3); leave such a finding as it is and report it.
- For the ANA §3 rows「REQ 4.2 {小見出し} の『…』を要求にするか」: write UR/SR/SP only when the 回答 is `解釈A` or a sentence saying to make it a requirement.
  If the 回答 is `未回答`, do not write UR/SR/SP; add one row to Section 5 (項目＝要求にするか未決のテスト要求の記述、内容＝REQ 4.2 {小見出し}).
  For these rows this rule takes precedence over MODE=create step 8.
```

同 「### MODE=create」の手順1

変更前:
```
1. Read requirements files and ANA.
```

変更後:
```
1. Read requirements files and ANA. Apply "### Test Requirements in REQ (all modes)".
```

同 「### MODE=fix」の手順3

変更前:
```
3. Do not add new UR/SR/SP unless a finding explicitly requires it.
```

変更後:
```
3. Do not add new UR/SR/SP unless a finding explicitly requires it. Even then, apply "### Test Requirements in REQ (all modes)".
```

**`reviewer-checklists/CRS.md`** の Primary Checklist の 7.・9.

変更前:
```
7. New edge cases and error specifications are present
...
   - 「回答」が `未回答` の行: 該当の項目が `❓ 未決` で、「5. 未決事項」に行があるか。
```

変更後:
```
7. New edge cases and error specifications are present（REQ の「## 4. テスト要求」はテスト要求で、CRS の要求・仕様にしないため、そこにだけ書かれた振る舞いが CRS に無いことを指摘しない。要求にするかは ANA §3 の行で人が決める〔9. を見る〕）
...
   - 「回答」が `未回答` の行: 該当の項目が `❓ 未決` で、「5. 未決事項」に行があるか。
     ただし曖昧な点が「REQ 4.2 {小見出し} の『…』を要求にするか」の行は、未回答なら UR/SR/SP を作らず
     「5. 未決事項」にだけ行があればよい（該当の項目が無いことを指摘しない。解釈B を断りなく採用したとみなさない）。
```

**`xddp-02-analysis/SKILL.md`** の Step B1.5 の 5. の案内

変更前:
```
   > 未回答の {UNANSWERED_COUNT} 件は、変更要求仕様書で「❓ 未決」になり、「5. 未決事項」に1行ずつ載ります。
```

変更後:
```
   > 未回答の {UNANSWERED_COUNT} 件は、変更要求仕様書で「❓ 未決」になり、「5. 未決事項」に1行ずつ載ります
   > （テスト要求を要求にするかの行は、要求を書かずに「5. 未決事項」にだけ載ります）。
```

同じ案内が残る2か所（STEP_MERGE_CRS の経路の手順13、「## Step D」）にも、同じ断りを添える。

変更前:
```
     `UNANSWERED_COUNT` が 1 以上なら、「確認が必要な点のうち未回答: {UNANSWERED_COUNT} 件（CRS で ❓ 未決になっています）」を1行添える。
...
If `UNANSWERED_COUNT` ≥ 1, add one line: 「確認が必要な点のうち未回答: {UNANSWERED_COUNT} 件（変更要求仕様書で ❓ 未決になります）」.
```

変更後:
```
     `UNANSWERED_COUNT` が 1 以上なら、「確認が必要な点のうち未回答: {UNANSWERED_COUNT} 件（CRS で ❓ 未決になっています。テスト要求を要求にするかの行は「5. 未決事項」にだけ載ります）」を1行添える。
...
If `UNANSWERED_COUNT` ≥ 1, add one line: 「確認が必要な点のうち未回答: {UNANSWERED_COUNT} 件（変更要求仕様書で ❓ 未決になります。テスト要求を要求にするかの行は「5. 未決事項」にだけ載ります）」.
```

**`reviewer-checklists/ANA.md`** の Primary Checklist の1.

変更前:
```
1. All URs from source requirements doc are listed in the UR table
```

変更後:
```
1. All URs from source requirements doc are listed in the UR table（REQ の「## 4. テスト要求」は UR/SR/SP にしないため対象外。そこに書かれた振る舞いの要求は §4 に「テスト要求に書かれた要求の候補」として挙がっているかを見る）
```

**理由:** analyst だけを直しても、spec-writer が REQ を直接読んで SR/SP を作る経路、ANA のレビューが「UR が足りない」と指摘する経路、CRS のレビュー（`REFERENCE_FILES` に REQ と ANA が入る。`xddp-03-req/SKILL.md`）が「該当の `❓ 未決` の項目が無い」「REQ の振る舞いが CRS に無い」と指摘し、修正役（spec-writer の MODE=fix は指摘が求めれば UR/SR/SP を足す）がテスト要求から項目を作る経路が残る。同じ原因の4か所（analyst・spec-writer・ANA のチェックリスト・CRS のチェックリスト）を揃える。
spec-writer の禁止を MODE=create の手順1ではなく全モードに効く見出しに置くのは、MODE=fix・update・update-design にも効かせるため。CRS のレビューがこの行を指摘し続けると、修正役が直せずループがラウンドを使い切る（3.6 の #13 で避けたのと同じ形）。
案内（Step B1.5・手順13・Step D）は、未回答の件数のうちテスト要求の行だけ `❓ 未決` にならないことを人に伝えるため、3か所を同じに直す。
テスト要求に書かれた振る舞いの要求は、落とさずに人に判断を返す（1.3）。ANA §4 には人の答えを書く欄が無く、工程2が人に尋ねるのは §3 の「要確認」の行だけ（`xddp-02-analysis/SKILL.md`）のため、§3 にも行を書いて既存の質問の手順に乗せる。
未回答のときに `❓ 未決` の項目を作らず Section 5 にだけ書くのは、要求にするかがまだ決まっていない記述を CRS の要求として書かないため。

### 3.4. TSP のテンプレート

**「## 3. テストケース一覧」の注記**

変更前:
```
> 対応確認項目は、どの節でも `{CHD のバッチファイル名} #{番号}` で書く（CHD の # はバッチファイルごとに振られるため、ファイル名を付ける）。
```

変更後:
```
> 3.1〜3.4 の対応確認項目は `{CHD のバッチファイル名} #{番号}` で書く（CHD の # はバッチファイルごとに振られるため、ファイル名を付ける）。
> 3.5 は対応確認項目を持たず、「対応するテスト要求」に REQ の 4.2 を書く。
> 実施者は AI／人。自動化 ○ のテストケースは AI。人のテストケースは、人がそのまま実施できる粒度で前提条件・操作・期待結果を書く。
```

**3.1・3.2・3.3 の表**（3つとも同じ変更。3.1 を例に示す）

変更前:
```
| TC番号 | テスト項目 | 対応確認項目 | 前提条件 | 操作・入力 | 期待結果 | 自動化 |
|--------|-----------|------------|----------|-----------|---------|--------|
| TC-001 | {テスト名} | {CHD のバッチファイル名} #{番号} | {前提} | {入力値・操作} | {期待する出力・動作} | ○／✕ |
```

変更後:
```
| TC番号 | テスト項目 | 対応確認項目 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|--------|-----------|------------|----------|-----------|---------|--------|-------|
| TC-001 | {テスト名} | {CHD のバッチファイル名} #{番号} | {前提} | {入力値・操作} | {期待する出力・動作} | ○／✕ | AI／人 |
```

**3.4 の表**

変更前:
```
| TC番号 | テスト項目 | 対応確認項目 | 確認意図 | 自動化 |
|--------|-----------|------------|----------|--------|
| TC-901 | {既存機能の確認項目} | {CHD のバッチファイル名} #{番号} | {変更による影響がないことの確認} | ○／✕ |
```

変更後:
```
| TC番号 | テスト項目 | 対応確認項目 | 確認意図 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|--------|-----------|------------|----------|----------|-----------|---------|--------|-------|
| TC-901 | {既存機能の確認項目} | {CHD のバッチファイル名} #{番号} | {変更による影響がないことの確認} | {前提} | {入力値・操作} | {既存と同じ出力・動作} | ○／✕ | AI／人 |
```

**「### 3.5 要求書のテスト要求」を足す**（3.4 の後）

```
### 3.5 要求書のテスト要求

> REQ の「4.2 結合テスト」のテスト要求ごとに、それを確かめるテストケースを書く。テスト要求が無ければ表を消して「なし」と書く。
> 「対応するテスト要求」は `REQ 4.2 {小見出し}`（小見出しが無ければ `REQ 4.2`）。1つの小見出しに複数の確認の項目があれば、項目ごとにテストケースを分け、テスト項目に項目を書く。
> 確認環境は、§1 のテスト環境と違う場合に書く（同じなら `§1 と同じ`）。修正前の版で確かめる場合は前提条件にそう書く。
> この節のテストケースは 4.1 SP 網羅マトリックスと TM の対象に入れない。

| TC番号 | テスト項目 | 対応するテスト要求 | 確認環境 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|--------|-----------|------------------|---------|----------|-----------|---------|--------|-------|
| TC-501 | {テスト名} | REQ 4.2 {小見出し} | {環境} | {前提} | {手順} | {観測する値・出力} | ○／✕ | AI／人 |
```

**「## 4. 網羅性マトリックス」の注記**

変更前:
```
> テスト対象の性質に応じて、該当するサブセクションのみ作成する。不要なサブセクションは削除してよい。
```

変更後:
```
> 4.1・4.4 は常に作る。4.2・4.3 はテスト対象の性質に応じて、該当する場合のみ作成する（不要なら削除してよい）。
```

**「### 4.4 テスト要求網羅（REQ 4.2 × TC）」を足す**（4.3 の後）

```
### 4.4 テスト要求網羅（REQ 4.2 × TC）

> 行 = REQ の 4.2 のテスト要求、列 = 3.5 のテストケース番号。3.5 の「対応するテスト要求」から作る（食い違えば 3.5 が正）。
> 3.5 が「なし」なら、この節も「なし」と書く。

| テスト要求 | TC-501 | TC-502 | *(列を必要数追加)* | 網羅状況 |
|-----------|:------:|:------:|:-----------------:|---------|
| REQ 4.2 {小見出し} | ○ | | | ✅ 1件 |
| REQ 4.2 {小見出し} | | | | ❌ 未カバー |
```

**理由:** 3.5 は REQ を指すため、「対応確認項目は CHD を指す」という既存の注記に例外を書かないと、レビューが毎回 3.5 を指摘する（指摘#6）。
実施者の列は、人が実施するテストケースを工程10が機械的に見分けるため（D5）。3.4 に前提条件・操作・期待結果を足すのは、実施者が人の回帰テストを人が実施できるようにするため（指摘#5）。
4.4 はスクリプトが読まない人向けの一覧のため、3.5 を正とする（指摘#16）。

### 3.5. テスト設計役（`xddp-test-writer-agent.md`）

**「### Inputs」に足す**（`CRS_FILE` の後）

```
- `REQ_FILE`: `{CR_PATH}/01_requirements/REQ-{CR_NUMBER}.md`. Read only「### 4.2 結合テスト」. If the file or the section does not exist, treat it as having no test requirements and write「なし」in §3.5 and §4.4.
```

**「### Optional Inputs」に足す**（`ADDITIONAL_FIXES` の後）

```
- `REQ_COVERAGE_FIXES` (optional): 網羅の検査（`tsp_req_coverage.py`）の結果から呼び出し元が作る一覧（1行に1件）。
  `MISSING | {テスト要求}`（例: `MISSING | REQ 4.2 対策の確認（再現テスト環境）`）: §3.5 にそのテスト要求のテストケースを足す。
  `UNKNOWN_REF | {TC番号} | {参照}`: その TC の「対応するテスト要求」を REQ にある小見出しに直す。直せなければ TC を消さずに、§5 に「質問」として書く。
  If provided, **skip full TC generation**: read OUTPUT_FILE and REQ_FILE, apply only these entries, and update §4.4. Keep TC numbering.
```

**「### Optional Inputs」の `REPO_PATH` の説明**

変更前:
```
- `REPO_PATH` (optional): absolute path to the repository root. Used for auto-detecting test framework when `TEST_FRAMEWORK` is `auto`.
```

変更後:
```
- `REPO_PATH` (optional): absolute path to the repository root. Used for auto-detecting test framework when `TEST_FRAMEWORK` is `auto`, and for deciding 実施者 (the **実施者** rule below).
```

**「### Test Framework Selection」**

変更前:
```
If the effective `TEST_FRAMEWORK` is `auto` and `REPO_PATH` is provided:
```

変更後:
```
If `REVIEW_FILE` or `REQ_COVERAGE_FIXES` is provided (fix only) and Section 1 of OUTPUT_FILE records a framework: do not detect; use that framework.
Otherwise, if the effective `TEST_FRAMEWORK` is `auto` and `REPO_PATH` is provided:
```

**「### Test Case Generation Rules」の冒頭**

変更前:
```
対応確認項目は、どの節でも `{CHD のバッチファイル名} #{番号}` で書く（CHD の # はバッチファイルごとに振られるため）。
```

変更後:
```
3.1〜3.4 の対応確認項目は `{CHD のバッチファイル名} #{番号}` で書く（CHD の # はバッチファイルごとに振られるため）。
3.5 は対応確認項目を持たず、「対応するテスト要求」に REQ を書く（下の **3.5 要求書のテスト要求**）。
```

**同 3.4 回帰テストの第2項目の中の表の説明**

変更前:
```
  意味は変わるが、テンプレート Section 3.4「回帰テスト」のテーブル構造（TC番号・テスト項目・対応確認項目・確認意図・
  自動化）はそのまま流用し、
```

変更後:
```
  意味は変わるが、テンプレート Section 3.4「回帰テスト」のテーブル構造（TC番号・テスト項目・対応確認項目・確認意図・
  前提条件・操作・入力・期待結果・自動化・実施者）はそのまま流用し、
```

**同 規則のラベル**

変更前:
```
**3.5 プロジェクト規約の適用**: If `RULEBOOK_CONTEXT` is provided, ensure generated test case
```

変更後:
```
**プロジェクト規約の適用**: If `RULEBOOK_CONTEXT` is provided, ensure generated test case
```

**同 規約の適用の後に足す**

```
**3.5 要求書のテスト要求**: REQ_FILE の「### 4.2 結合テスト」のテスト要求を、§3.5 のテストケースにする。
- テスト要求の単位: 4.2 の節の中の見出しのうち、最も浅い段の見出し（ふつうは `####`）ごとに1件。見出しが無く、プレースホルダー（`{…}`）・引用・空行・水平線・HTML コメント・コードフェンスの行・「なし」以外の本文があれば 4.2 全体で1件（`tsp_req_coverage.py` の `REQUIREMENTS` と同じ規則）。
- 1つのテスト要求に箇条書きで複数の確認があれば、項目ごとにテストケースを分ける（例: 修正後の確認・修正前の再現・横展開の箇所ごとの確認）。
- テスト要求は人の依頼のため、CRS・CHD との関係を確かめられなくても書く。CRS の今の要求と食い違うと思われる場合は、REQ のとおりに書いたうえで §5 に「質問」として書く（どちらに合わせるかは人が決める）。
- どの TSP に書くか: `REPO_NAME` がリポジトリなら、そのリポジトリで確かめられるテスト要求を書く（シングルリポジトリでは全件）。`REPO_NAME` が `cross` なら、複数のリポジトリにまたがって確かめるテスト要求を書く。1つのテスト要求を複数の TSP に書いてよい。
- 修正前の版での確認: REQ に「入力の時点で確かめ済み」とあれば、テストケースにせず §2 に記録への参照を書く。確かめていなければ、前提条件「修正前の版」・実施者「人」のテストケースにする。

**実施者**（3.1〜3.5 のすべてのテストケース）:
- 自動化 ○ のテストケースは AI。
- 3.5 のテストケースで、REQ に確認する人が書かれていればそれに従う。
- それ以外は、確認に使う環境・手順を工程10のテスト実行役が使えるかで決める（リポジトリの TSP: `REPO_PATH` でコマンドとして実行できれば AI。cross の TSP: ワークスペースで実行できる手順があれば AI）。使えない・使えるか分からなければ人とし、§2 テスト方針にテストケースごとの理由を書く。
```

**同 末尾の自動化の行**

変更前:
```
Mark each TC automatable (○) or manual (✕) based on whether it can be written as a unit test.
```

変更後:
```
Mark each TC automatable (○) or manual (✕) based on whether it can be written as a unit test, and set 実施者 per the rule above.
```

**「### Coverage Matrices (Section 4)」の冒頭**

変更前:
```
Section 4 contains up to three optional sub-sections. **Determine which to generate by inspecting CHD_FILES (all entries) and CRS_FILE before writing.**
```

変更後:
```
Section 4.1 and 4.4 are always generated. 4.2 and 4.3 are conditional. **Determine which to generate by inspecting CHD_FILES (all entries) and CRS_FILE before writing.**
§3.5 の TC は 4.1 の列に入れない。
```

**同 4.3 の後に足す**

```
#### 4.4 REQ Test Requirement Coverage (always generate)

1. Rows = the test requirements found by the **3.5 要求書のテスト要求** rule; columns = §3.5 TCs.
2. Mark ○ where the TC's「対応するテスト要求」is the row. 網羅状況: ✅ {n}件 if ≥1, else ❌ 未カバー.
3. Build it from §3.5 (if they differ, §3.5 is correct). If §3.5 is「なし」, write「なし」.
4. A ❌ row is allowed only when this TSP is not the place for that test requirement (it belongs to another repo's TSP or cross); then write the reason in §2.
```

**理由:** 入力に REQ が無ければテスト要求を TSP に入れられない。`REQ_COVERAGE_FIXES` は、網羅の検査で見つけた漏れを全体の作り直しなしで足すための入力（指摘#9）。
規則のラベル「3.5 プロジェクト規約の適用」は TSP の節番号 3.5 と取り違えるため番号を外す（指摘#7）。
cross に書くのは複数のリポジトリにまたがるテスト要求だけにし、リポジトリ内で AI が確かめられる要求まで人の確認になることを避ける（指摘#13）。
`REPO_PATH` の説明を直すのは、実施者の規則が `REPO_PATH` を使うため。修正役にも `REPO_PATH` を渡す（3.8）ため、修正のたびに「## Detect Test Framework」が走らないよう、修正のときは §1 に記録したテスト方式を使う（生成のときに §1 に記録している）。

### 3.6. TSP のレビューのチェックリスト（`reviewer-checklists/TSP.md`）

**1.**

変更前:
```
1. Every 確認項目 in CHD Section 7（確認項目（テスト観点）） maps to at least one TC, and every TC's 対応確認項目 is written as `{CHD のバッチファイル名} #{番号}`（バッチファイル名を含む）
```

変更後:
```
1. Every 確認項目 in CHD Section 7（確認項目（テスト観点）） maps to at least one TC, and every TC in §3.1〜§3.4 has 対応確認項目 written as `{CHD のバッチファイル名} #{番号}`（バッチファイル名を含む）。§3.5 の TC は対応確認項目を持たず REQ を指すため、この項目の対象外
```

**7.**

変更前:
```
7. TC → SP/SR/UR traceability is complete in Section 4
```

変更後:
```
7. TC → SP/SR/UR traceability is complete in Section 4（§3.5 の TC は 4.1 の対象外。REQ との対応は 11. で見る）
```

**足す項目**

```
11. REFERENCE_FILES に REQ が含まれる場合: REQ の「4.2 結合テスト」のテスト要求（節の中の最も浅い段の見出し。見出しが無ければ、プレースホルダー〔`{…}`〕・引用・空行・水平線・HTML コメント・コードフェンスの行・「なし」以外の本文がある場合に 4.2 全体）のうち、この TSP の §3.5 に TC があるものについて、TC が要求の意味を確かめているか。
    1つのテスト要求に箇条書きで複数の確認があれば、項目ごとに TC があるか（欠落は 🔴）。合否基準が観測できる形（観測する値・出力）か。§4.4 が §3.5 と一致しているか。
    テスト要求（見出し）がどの TSP にも無いかは網羅の検査のスクリプトが見るため、この TSP に TC が無いテスト要求を欠落として指摘しない（どの TSP に書くかは人が工程9の Step A2 で決めることがある）
12. 実施者が人の TC は、前提条件・操作・入力・期待結果が、人がそのまま実施できる粒度で書かれているか。自動化 ○ の TC の実施者が AI か。実施者が人の TC の理由が §2 にあるか（REQ に確認する人が書かれた TC を除く）
13. REQ の 4.2 のテスト要求が、CRS の今の要求（SP の After 等）と食い違っていないか。食い違いがあり、TSP の §5 に人への「質問」として書かれていなければ 🟡 とし、§5 に質問を書くことを求める（TSP 側で REQ のテスト要求を消す・変える修正を求めない）。§5 に質問として書かれていれば指摘しない（どちらに合わせるかは人が Step B2 で決める）
```

**理由:** 3.5 の TC が既存の #1・#7 で毎回指摘されないようにする（指摘#6）。#11 は小見出しより細かい項目の単位の漏れを見る（スクリプトは小見出しの単位まで。指摘#12）。この TSP に TC が無いテスト要求を指摘しないのは、レビュアーは他の TSP と人が選んだ行き先を見られず、人の選択を AI の判断で上書きしないため（D2 の分担どおり）。
#13 は D1 の弱点（REQ が古くなり得る）への対策。テスト要求は人の依頼のため、食い違いを AI が直さず人に返す（1.3）。
§5 に質問があれば指摘しないのは、修正役が食い違いを解消できず、`review-loop.md` が毎回ラウンドを使い切って「⚠️ 未解決の重大指摘あり」を出すのを防ぐため（修正役が質問を書けば次のラウンドで ✅ 対応済になる）。

### 3.7. 網羅の検査（設計判断 D2）と節の解析の共通化

**`xddp-common/scripts/md_sections.py`（標準ライブラリだけ）を足す。** `xddp_req_assist.py` の `_headings`・`_section_range`・`_placeholders`・`_norm` と、
それが使う `HEADING_RE`・`PLACEHOLDER_RE`・`CODE_SPAN_RE` を、名前の先頭の `_` を外して移す。`xddp_req_assist.py` はそれを import して使う（振る舞いは変えない）。
import の方法は、`xddp_req_assist.py` が既に `xddp-common/scripts` から `xddp_config` を import している方法に合わせる。

**`xddp-09-test/scripts/tsp_req_coverage.py`（標準ライブラリだけ）を足す。** 節の解析は `md_sections.py` を使い、`check-draft` と同じ規則で 4.2 を見つける。

```
python3 tsp_req_coverage.py check --cr-path {CR_PATH} --cr {CR}
→ {"REQUIREMENTS": [...], "TSP_FILES": [...], "MISSING": [...], "UNKNOWN_REFS": [...], "WARNINGS": [...]}
終了コード: 0 = MISSING・UNKNOWN_REFS がともに空（WARNINGS はあってよい）／1 = どちらかが空でない／2 = 使用法エラー（argparse 既定）
```

| 値 | 内容 |
|---|---|
| `REQUIREMENTS` | `{CR_PATH}/01_requirements/REQ-{CR}.md` の、見出しの文字列（`norm` 後）が `4.2 結合テスト` の節（`check-draft` と同じ見つけ方）の中の見出しのうち、最も浅い段の見出しの一覧。値は `REQ 4.2 {小見出し}`。見出しが無く、プレースホルダー（`placeholders` の規則）・引用・空行・水平線（`---`・`***`・`___`）・HTML コメント・コードフェンスの行・「なし」以外の本文があれば `REQ 4.2` の1件。それも無ければ空 |
| `TSP_FILES` | 照合した TSP。`{CR_PATH}/09_test-spec/{dir}/TSP-{CR}.md`（`{dir}` は `cross` 以外のサブディレクトリ）と `{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md` のうち、あるもの |
| `MISSING` | `REQUIREMENTS` のうち、どの `TSP_FILES` の「3.5 要求書のテスト要求」の表の「対応するテスト要求」列にも現れないもの（`norm` で比べる） |
| `UNKNOWN_REFS` | `[{"tsp_file", "tc", "ref"}]`。3.5 の「対応するテスト要求」のうち、`REQUIREMENTS` に無いもの |
| `WARNINGS` | REQ が無い・4.2 の節が無い・TSP が1つも無い・TSP に 3.5 の節が無い・3.5 に「対応するテスト要求」の列が無い等。止めずに ⚠️ を返す |

| 漏れの検査の案（D2） | 得失 |
|---|---|
| **小見出しの単位でスクリプトが照合し、項目の単位はレビューで見る（採用）** | 小見出しは機械で確実に照合できる。項目（箇条書き）の書き方は人によって揺れるため、意味の対応はレビュー（3.6 の #11）に任せる |
| 項目（箇条書き）の単位までスクリプトで照合する | 箇条書きの粒度・入れ子が REQ ごとに違い、項目と TC の対応を機械で決められない。誤った MISSING が出る |
| スクリプトを使わずレビューだけで見る | 漏れの検出が LLM 次第になる（CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」に反する） |

最も浅い段の見出しをテスト要求の単位にするのは、`#####` だけで書いた REQ も扱い、入れ子の見出し（`####` の下の `#####`）を別のテスト要求として数えないため。
`check-draft` は必須の小見出しを節の中のどの深さでも探すが、`defect` の REQ の「対策の確認（再現テスト環境）」は `####` で書く決まり（`rca-template.md`）のため、ふつうは食い違わない。

**理由:** cross の TSP はファイル名が `TSP-{CR}-cross.md` で、`*/TSP-{CR}.md` には一致しない（`xddp-09-test/SKILL.md`「## Step A」の cross の `OUTPUT_FILE`、指摘#1）。
REQ の 4.2 の解析を `check-draft` と別に作ると、`check-draft` は通るのに網羅の検査では小見出しを認識しない、という食い違いが起こり得る。
`xddp-common/scripts` に置くのは、2つのスキルのスクリプトが使う基盤のため（CLAUDE.md「スキル配下のファイル」。指摘#11 (c)）。
`UNKNOWN_REFS` を終了コード 1 にするのは、存在しないテスト要求を指す TC は、そのテスト要求の漏れを隠すため（指摘#9 (c)）。

### 3.8. `xddp-09-test/SKILL.md`（設計判断 D4）

**`WRITER_CALL_SHARED` に足す**

変更前:
```
Let `WRITER_CALL_SHARED` =
  CR_NUMBER: {CR}
  TODAY: {TODAY}
  MIN_COVERAGE: {MIN_COVERAGE}
  TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
```

変更後:
```
Let `WRITER_CALL_SHARED` =
  CR_NUMBER: {CR}
  TODAY: {TODAY}
  MIN_COVERAGE: {MIN_COVERAGE}
  TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  REQ_FILE: {CR_PATH}/01_requirements/REQ-{CR}.md
```
括弧書き「（{repo} に依存しないため、Step A per-repo・Step A cross・Step B FIXER_PARAMS の3箇所から…）」は「（{repo} に依存しないため、テスト設計役のすべての呼び出し〔Step A の per-repo・cross、Step A2 の補充、Step B の per-repo・cross の `FIXER_PARAMS`〕がこの1箇所の定義を展開する。REPO_NAME・REPO_PATH は呼び出し箇所ごとに値が異なるため各呼び出し箇所に書く）」に直す。
Step A の per-repo・cross の呼び出しの `CRS_FILE: …` の行は、`WRITER_CALL_SHARED` に入ったため消す。

Step B の per-repo の `FIXER_PARAMS` に `REPO_PATH: {REPOS_MAP[repo]}` を足す（変更前は REPO_NAME・TEST_FRAMEWORK・RULEBOOK_CONTEXT・OUTPUT_FILE・REVIEW_FILE だけ）。
（すべての呼び出しに `CRS_FILE`・`REQ_FILE` が渡り、リポジトリの呼び出しには `REPO_PATH` が渡る。修正・補充で足す TC も、生成のときと同じ規則で実施者を決め、CRS との食い違いを確かめられる）

**「## Step A2: Check Test Requirement Coverage」を足す**（「## Step A」の後、「## Step B」の前）

```
## Step A2: Check Test Requirement Coverage

Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-09-test/scripts/tsp_req_coverage.py check --cr-path {CR_PATH} --cr {CR}` → `COVERAGE`.
終了コードが 0・1 以外（スクリプトが無い・実行時エラー）なら、⚠️ で人に伝えてこの Step を飛ばす（`REQ_COVERAGE_REMAINS` = 「網羅の検査を実行できませんでした: {エラー}」）。
`COVERAGE.WARNINGS` は ⚠️ で人に伝える。

終了コードが 1 なら、TSP ごとに `REQ_COVERAGE_FIXES` を作る（1回だけ）:
- `UNKNOWN_REFS` の各件: その `tsp_file` に `UNKNOWN_REF | {tc} | {ref}`。
- `MISSING` の各件の行き先:
  - `IS_MULTI` が偽: 唯一のリポジトリの TSP。
  - `IS_MULTI` が真: 人に1回だけ尋ねる（> 次のテスト要求がどの TSP にもありません: {MISSING}。それぞれをどの TSP に足しますか（`AFFECTED_REPOS` のリポジトリ名／`HAS_CROSS` なら cross／足さない）？）。「足さない」は足さない。
  行き先の TSP に `MISSING | {テスト要求}`。
行がある TSP ごとに **Agent tool** `subagent_type=xddp-test-writer-agent`（`WRITER_CALL_SHARED` を展開し、REPO_NAME・REPO_PATH（リポジトリのときだけ `{REPOS_MAP[repo]}`）・RULEBOOK_CONTEXT・TEST_FRAMEWORK・OUTPUT_FILE は Step A のその TSP の呼び出しと同じ。`REQ_COVERAGE_FIXES` を足す）。
その後、もう一度スクリプトを実行する。まだ `MISSING`・`UNKNOWN_REFS` があれば、⚠️ で一覧を示し `REQ_COVERAGE_REMAINS` とする（止めない）。
```

**「## Step 0.5: Mark In-Progress」の cross の行**

変更前:
```
（cross行の「レビュー」列を `—` に固定するのは、cross TSP に対する自動AIレビューループが
存在しないため。6aのcross行は逆に「設計」列を `—` に固定しており、これは6aが「即時生成・
レビューに時間がかかる」のに対し、9は「生成に時間がかかる・自動レビューが存在しない」という
非対称な構造のためである）
...
{if HAS_CROSS: | cross | ⏳ 未着手 | — | - |}
```

変更後（括弧書きを消し、cross の行の「レビュー」列を他の行と同じにする。Step A の cross の進捗の更新も「レビュー」列を `⏳ 未着手` にする）:
```
{if HAS_CROSS: | cross | ⏳ 未着手 | ⏳ 未着手 | - |}
```

**「## Step B」の Review Loop**

変更前:
```
  REFERENCE_FILES: [{CHD_CONTENT_FILES を展開}, {CR_PATH}/03_change-requirements/CRS-{CR}.md, （{CR_PATH}/04_specout/{repo}/SPO-{CR}.md が存在する場合のみ追加）{CR_PATH}/04_specout/{repo}/SPO-{CR}.md]
```

変更後:
```
  REFERENCE_FILES: [{CHD_CONTENT_FILES を展開}, {CR_PATH}/03_change-requirements/CRS-{CR}.md, （{CR_PATH}/04_specout/{repo}/SPO-{CR}.md が存在する場合のみ追加）{CR_PATH}/04_specout/{repo}/SPO-{CR}.md, （{CR_PATH}/01_requirements/REQ-{CR}.md が存在する場合のみ追加）{CR_PATH}/01_requirements/REQ-{CR}.md]
```

**「## Step B」に cross のレビューを足す**（per-repo のループの後）

```
If `HAS_CROSS`:
Update per-repo progress table: `| cross | ✅ 完了 | 🔄 進行中 | - |`
Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}, INCLUDE_CROSS: true（`REPO_NAME` は渡さない）
→ let `CROSS_RULEBOOK_CONTEXT`.
Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: TSP
  CONFIG_KEY: REVIEW_MAX_ROUNDS.TSP
  TARGET_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md
  REFERENCE_FILES: [{CR_PATH}/06_design/cross/CHD-{CR}-cross.md, {CR_PATH}/03_change-requirements/CRS-{CR}.md, （存在する場合のみ追加）{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md, （存在する場合のみ追加）{CR_PATH}/01_requirements/REQ-{CR}.md]
  REVIEW_OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md
  FIXER_AGENT: xddp-test-writer-agent
  FIXER_PARAMS:
    {WRITER_CALL_SHARED を展開}
    REPO_NAME: cross
    TEST_FRAMEWORK: {TEST_FRAMEWORK}
    RULEBOOK_CONTEXT: {CROSS_RULEBOOK_CONTEXT}
    OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md
    REVIEW_FILE: {CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 9
  METRICS_TARGET: cross
  EXTRA_REVIEWER_PARAMS: {per-repo と同じ}
Update per-repo progress table: `| cross | ✅ 完了 | ✅ 完了 | {TODAY} |`

After all review loops: run `tsp_req_coverage.py check` again（補充はしない）。`MISSING`・`UNKNOWN_REFS` があれば `REQ_COVERAGE_REMAINS` をその一覧に置き換える（無ければ空にする）。
```
（レビュー結果のパスは、`xddp-review`・`xddp-revise` の `test` の cross の行が既に使っているもの）

**「## Step B2: Human Review Gate」**

変更前:
```
{if HAS_CROSS:}
- cross: `{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md`
```

変更後:
```
{if HAS_CROSS:}
- cross: `{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md`
  - AIレビュー: `{CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md`
{if REQ_COVERAGE_REMAINS is not empty:}
- ⚠️ 要求書のテスト要求の漏れ: {REQ_COVERAGE_REMAINS}
```
`If CHANGED:` の Final Review Pass は、per-repo に加えて `HAS_CROSS` なら cross の TSP にも行う（REFERENCE_FILES・OUTPUT_FILE は上の cross のレビューと同じ）。per-repo の REFERENCE_FILES は「Step B と同一」のままで REQ を含む。
Final Review Pass の後に `tsp_req_coverage.py check` をもう一度実行し、`MISSING`・`UNKNOWN_REFS` があれば ⚠️ で人に示す（止めない。人の修正で §3.5 が変わり得るため）。

| cross の TSP のレビューの案（D4） | 得失 |
|---|---|
| **per-repo と同じ `## Review Loop`（修正役は test-writer）（採用）** | TSP には専用の修正役（test-writer）があり、cross の TSP も同じエージェントが作る。ラウンドの上限・未解決の扱いが per-repo と揃う |
| `cross-artifact-review.md`（1パス・スキルがその場で直す） | 専用の修正役が無い cross の SPO・DSN・CHD のための手順。TSP では修正役があるのにスキルが直すことになり、3.5 の規則（`REQ_COVERAGE_FIXES` 等）を修正役と二重に持つことになる |
| cross の TSP はレビューしない（今のまま） | 複数のリポジトリにまたがるテスト要求と、実施者が人になりやすい cross の TC が、レビューされない |

**理由:** レビューに REQ を渡さないと、3.6 の #11・#13 を判定できない（指摘#2 (a)）。cross の TSP は今 AI レビューを受けず、複数のリポジトリにまたがるテスト要求がレビューされない（指摘#2 (b)）。
cross のレビューのループは per-repo と同じプロシージャを使うため、新しい約束は増えない。網羅の検査は全 TSP ができた後に行う（cross の TSP を含めて照合するため）。補充は1回だけにし、レビューの後と人の修正の後には検査だけを実行し直す（機械検査でトークンを使わない）。
`MISSING` の行き先をマルチリポジトリで人に尋ねるのは、cross が受け持つのは複数のリポジトリにまたがるテスト要求だけ（3.5）で、どのリポジトリで確かめられるかを AI が決められないため。

### 3.9. `xddp-review/SKILL.md`（`test` の参照ファイル）

「## 1. Resolve document mapping」の表の `test` の行の REFERENCE_FILES の、cross の場合とそれ以外の場合の両方の末尾に
`{CR_PATH}/01_requirements/REQ-{CR}.md` (if exists) を足す。

**理由:** 単体のレビューでも、3.6 の #11・#13 が同じ判定をできるようにする。`xddp-revise {CR} test` は TSP を自分で直し、テスト設計役を起動しない（`xddp-revise/SKILL.md` に `subagent_type` が無い）ため変えない。

### 3.10. TRS のテンプレート（`10_test-results-template.md`）

**ヘッダ**

変更前:
```
**実施者：** AI／{氏名}  
```

変更後:
```
**実施者：** AI（xddp-test-runner-agent）。人が結果を入れたテストケースは「## 2. テスト結果一覧」の確認者が人  
```

**「## 1. テスト実施概要」**

変更前:
```
| NG | {件} |
| 未実施 | {件} |
```

変更後:
```
| NG | {件} |
| 未実施 | {件} |
| 人の確認待ち | {件} |
```

**「## 2. テスト結果一覧」**

変更前:
```
| TC番号 | テスト項目 | 結果 | NGの場合の現象 |
|--------|-----------|------|----------------|
| TC-001 | {テスト名} | OK／NG／未実施 | |
| TC-101 | {テスト名} | OK／NG／未実施 | {NGの場合のみ記述} |
```

変更後:
```
> 結果: OK／NG／未実施（実施者が AI のテストケースを実行できなかった）／人の確認待ち（実施者が人のテストケースで、人の結果がまだ無い）。
> 確認者: 結果を出したのが AI か人か。人の結果を前回の実行から引き継いだ場合は `人（{実施回数}回目から引き継ぎ）`。

| TC番号 | テスト項目 | 確認者 | 結果 | NG の現象・未実施の理由・人の観測値 |
|--------|-----------|-------|------|----------------|
| TC-001 | {テスト名} | AI | OK／NG／未実施 | |
| TC-501 | {テスト名} | 人 | 人の確認待ち／OK／NG | {人が入れた観測値} |
```

**「## 3. NG詳細」**

変更前:
```
| 対応確認項目 | {CHD のバッチファイル名} #{番号} |
...
| 原因分析 | {推定される原因} |
```

変更後:
```
| 確認者 | AI／人 |
| 対応確認項目 | {CHD のバッチファイル名} #{番号}（TSP 3.5 の TC は `REQ 4.2 {小見出し}`） |
...
| 原因分析 | {推定される原因} |
| NG の種別 | 実装の誤り（修正済み）／実装の誤り（未修正）／設計の誤り／要求の誤り／期待結果の誤り／原因未特定 |
```

**理由:** ヘッダの実施者は TRS を作った者とし、テストケースごとの確認者（AI／人）と分ける（TSP の「実施者」は予定、TRS の「確認者」は実際に結果を出した者）。
人の確認待ちを「未実施」と分けるのは、未実施（AI が実行できなかった）と人の結果待ちで次の手が違うため（指摘#10）。
「NG の種別」は、人の NG のようにコードを直していない NG を Step B が見分け、同じ所を回らないようにするため（指摘#3）。
既存の「is this a code bug / design error / requirements error / wrong expected result?」（`xddp-test-runner-agent.md` Phase B）を、読める行にする。

### 3.11. テスト実行役（`xddp-test-runner-agent.md`）

**「### Optional Inputs」に足す**

```
- `MODE` (optional): `analyze-human-ng` のときは、テストを実行しない。`HUMAN_NG_TCS` の各 TC について、OUTPUT_FILE（既にある TRS）の
  「## 3. NG詳細」の NG の表の「原因分析」「NG の種別」「変更設計書への影響」「変更要求仕様書への影響」「対応優先度」を埋める（Phase B の Section 3 と Phase D の規則）。
  原因は、TSP の手順・期待結果、人が入れた実際の結果、CHD・コードを読んで考える。実装の誤りで `REPO_PATH` があれば Phase C の 1.・2. を行い（3. の再実行はしない。修正後の確認は次の実行で人が行う）、
  NG の種別を `実装の誤り（修正済み）` とする。`REPO_PATH` が無い・直せなければ `実装の誤り（未修正）`。原因を特定できなければ `原因未特定` とし、原因分析に調べたことと足りない情報を書く。
- `HUMAN_NG_TCS` (`MODE: analyze-human-ng` のときだけ): 分析する TC 番号の一覧。
```

**「### Phase A: Test Execution」**

変更前:
```
1. Write and run automated test code for all TCs marked ○ in TSP Section 3.
   - All test execution uses `REPO_PATH` as the working directory.
   - For `REPO_NAME: cross`: execute integration test steps described in TSP; record outcomes manually if no runnable harness exists.
```

変更後:
```
1. Write and run automated test code for all TCs marked ○ in TSP Section 3 (3.1〜3.5).
   - All test execution uses `REPO_PATH` as the working directory.
   - TCs whose 実施者 is AI and 自動化 is ✕: carry out the steps with commands you can run (for `REPO_NAME: cross`, from the workspace root).
     If you cannot run them, record 未実施 with the reason.
   - TCs whose 実施者 is 人: do not execute. Record 結果「人の確認待ち」and 確認者「人」.
```

**「### Phase B: Record Results」**

変更前:
```
- Section 1: environment (REPO_NAME, REPO_PATH if applicable), total/OK/NG/not-executed counts, and C0% / C1% ...
...
  - is this a code bug / design error / requirements error / wrong expected result?
...
  - 「対応確認項目」の行: `{CHD のバッチファイル名} #{番号}`（TSP の TC の対応確認項目と同じ値）
```

変更後:
```
- Section 1: environment (REPO_NAME, REPO_PATH if applicable), total/OK/NG/未実施/人の確認待ち counts, and C0% / C1% ...
...
  - 「NG の種別」の行: 実装の誤り（修正済み）／実装の誤り（未修正）／設計の誤り／要求の誤り／期待結果の誤り／原因未特定 のどれか1つ（Phase C で直した実装の誤りは「修正済み」）
...
  - 「対応確認項目」の行: `{CHD のバッチファイル名} #{番号}`（TSP の TC の対応確認項目と同じ値）。TSP 3.5 の TC は `REQ 4.2 {小見出し}`（「対応するテスト要求」と同じ値）
  - 「確認者」の行: AI
```

**理由:** 実施者が人のテストケースを AI が実行・記録しないことを明記する（課題B）。`cross` の「record outcomes manually」の誰が記録するか分からない記述をなくす。
人の NG の原因・影響を誰も書かないと、Step B の `DESIGN_IMPACT_REPOS` が空になり、同じ所を回る（指摘#3）。分析だけの入口を設け、AI の NG と同じ記録の形にそろえる。

### 3.12. `xddp-10-test-run/scripts/trs_human.py`（標準ライブラリだけ）

```
python3 trs_human.py pending --cr-path C --cr CR [--include-not-run]
→ {"RUN_NO": "02", "ITEMS": [...], "UNANALYZED_NGS": [...], "TSP_NEWER": [...], "WARNINGS": [...]}   終了コード: 0 = 成功（0件を含む）／1 = TRS を読めない／2 = 使用法エラー

python3 trs_human.py record --cr-path C --cr CR --input F [--input F2 ...]
→ {"ok": true, "updated": [...], "ng_added": [{"trs_file", "tc", "ng"}], "errors": []}   終了コード: 0 = 成功／1 = 入力の誤り（何も書かない）／2 = 使用法エラー
```

**`pending`**
- `RUN_NO`: `{CR_PATH}/10_test-results/*/TRS-{CR}-{数字列}.md` の最大の実施回数（`xddp-10-test-run`「## Step A」の採番と同じ読み方）。
- `ITEMS`: その実施回数の各 TRS（リポジトリ・cross）の「## 2. テスト結果一覧」で結果が `人の確認待ち` の行（`--include-not-run` なら `未実施` も）。
  各件は `{"trs_file", "repo", "tc", "result", "test_item", "env", "precondition", "steps", "expected", "prev"}`。`env`〜`expected` は対応する TSP の §3 の表の行から列名で取る（`env` は 3.5 の確認環境、それ以外は空）。
  `prev` は、1つ前の実施回数の同じリポジトリの TRS で、同じ TC の確認者が人で結果が OK／NG だった場合の `{"run_no", "result", "observed"}`（無ければ null）。
- `UNANALYZED_NGS`: その実施回数の各 TRS の「## 3. NG詳細」の NG のうち、確認者が人で、「NG の種別」がテンプレートのまま（`／` を含む）または行が無いもの。各件は `{"trs_file", "repo", "tc", "ng"}`。
- `TSP_NEWER`: その実施回数の TRS より更新時刻が新しい TSP のパス（TSP を直した後の再開を見分けるため）。

**`record`**
- `--input` は JSON の配列: `[{"trs_file", "tc", "result": "OK"|"NG", "observed": "…", "carried_from": "01"（任意）}]`。中間ファイルは `{CR_PATH}/10_test-results/{repo}/work/human-results-{RUN_NO}.json` に置く。
- 各件: §2 の行の確認者を `人`（`carried_from` があれば `人（{carried_from}回目から引き継ぎ）`）、結果、観測値を書く。§1 の OK・NG・未実施・人の確認待ちの件数を §2 から数え直す。
  NG なら §3 に `### NG-{次の番号}（{tc}）` の表を足す（確認者 人、テスト項目・期待結果・再現手順は TSP から、実際の結果は `observed`、原因分析・NG の種別・影響・優先度はテンプレートの値のまま。3.11 の分析で埋める）。
- 入力の誤り（TRS・TC が無い、その行の結果が `人の確認待ち`・`未実施` でない、結果の値が OK／NG でない、NG で `observed` が空）が1件でもあれば、何も書かずに終了コード 1。`errors` に件と理由。

**理由:** 表のセルと件数の更新、前回の結果の照合、TSP の更新時刻の比較は決定的処理のため、スクリプトで行う（CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」）。約束（引数・出力・終了コード）はプランで決め、内部の細部は実装時にテストで決める（指摘#10）。

### 3.13. `xddp-10-test-run/SKILL.md`（設計判断 D3）

**「## Step -1」に 3. を足す**

```
3. **人の確認の再開:** progress.md の工程10a が `⏸ 中断` で、詳細ステップが `人の確認待ち` で始まる場合:
   詳細ステップが `未実施を含む` を含めば `INCLUDE_NOT_RUN` = true（Step A2 にそのまま渡す）、含まなければ false。
   Run `trs_human.py pending --cr-path {CR_PATH} --cr {CR}`（`INCLUDE_NOT_RUN` なら `--include-not-run`）→ `PENDING`.
   - `PENDING.TSP_NEWER` が空: `RUN_NO` = `PENDING.RUN_NO` とし（Step A の採番は行わない）、Progress Update（STEP_NUM: 10a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: 人の確認`）をして、Step A を飛ばして「## Step A2」へ進む。
   - `PENDING.TSP_NEWER` が空でない: 「TSP が前回のテスト結果より新しいため、テストを最初から実行します」と伝え、Step A へ進む（新しい実施回数で実行する）。
```

**`RUNNER_CALL_SHARED` の定義を「## Step A」の前に移す**

「## Step -1」と「## Step A」の間に見出し「## Shared Definitions」を新しく作り（今の `xddp-10-test-run/SKILL.md` にこの見出しは無い）、「## Step A」の中の `Let RUNNER_CALL_SHARED = …`（CR_NUMBER・CRS_FILE・RESULTS_TEMPLATE・TODAY・RUN_NUMBER）と括弧書きをそこに移す。
`RUN_NUMBER: {RUN_NO}` の `RUN_NO` は、Step A の採番か Step -1 の 3. で決まる（展開は呼び出しの時点）。Step A・Step A2 の両方がこれを展開する。

**「## Step A」の末尾**

変更前:
```
Read all TRS files.
```

変更後:
```
Read all TRS files. Then go to Step A2.
```

**「## Step A2: Human Confirmation」を足す**（Step A の後、Step B の前）

```
## Step A2: Human Confirmation

Step A2 は `INCLUDE_NOT_RUN`（既定 false。Step B の未実施の分岐 A からは true）で動く。

1. Run `trs_human.py pending --cr-path {CR_PATH} --cr {CR}`（`INCLUDE_NOT_RUN` なら `--include-not-run`）→ `PENDING`. `PENDING.ITEMS` が空なら 3. へ。
2. 一覧を示し、1回だけ尋ねる:
   > 次のテストケースは人の確認が必要です（{n}件）。
   > | TC | リポジトリ | テスト項目 | 確認環境 | 前提条件 | 手順 | 期待結果 | 前回の人の結果 |
   > 1. 今入れる（テストケースごとに OK／NG と観測値。前回の人の結果がある TC は「前回のまま」も選べる）
   > 2. 後で入れる
   - 1: 答えを `{CR_PATH}/10_test-results/{repo}/work/human-results-{RUN_NO}.json` に書き、`trs_human.py record` で TRS に書く（「前回のまま」は `carried_from` を付ける）。
     終了コード 1 なら `errors` を示して答え直してもらう。答えなかった TC が残れば、3. の後に 2 と同じに扱う。
   - 2: 3. の後に止める（4. の「止める」）。
3. **人の NG の分析:** `trs_human.py pending` をもう一度実行し、`UNANALYZED_NGS`（確認者が人で、NG の種別が未記入の NG。前回の中断の前に入れた NG も含む）がある TRS ごとに **Agent tool** `subagent_type=xddp-test-runner-agent`:
   `{RUNNER_CALL_SHARED を展開}`。REPO_NAME: その TRS のリポジトリ（または cross）。REPO_PATH: `{REPOS_MAP[repo]}`（cross では渡さない）。
   TSP_FILE: Step A と同じパス。CHD_FILES: リポジトリなら「## Discover CHD Files」を apply して得る。cross なら `[{CR_PATH}/06_design/cross/CHD-{CR}-cross.md]`。
   OUTPUT_FILE: その TRS。MODE: analyze-human-ng。HUMAN_NG_TCS: その TRS の `UNANALYZED_NGS` の TC。
4. 人の確認待ち（`INCLUDE_NOT_RUN` なら未実施も）が残っていれば: Progress Update（STEP_NUM: 10a, STATE: ⏸ 中断, DETAIL_STEP: `人の確認待ち（{残りの件数}件）`。`INCLUDE_NOT_RUN` なら `人の確認待ち（未実施を含む・{残りの件数}件）`）。
   「確認が終わったら `/xddp-10-test-run {CR}` を再実行してください。AI のテストは実行し直さず、人の結果の入力から続けます」と伝えて止める。
   残っていなければ Step B へ。
```

**「## Step B」の全 TC 合格の判定**

変更前:
```
**If all TCs pass and MEASURED_COVERAGE ≥ COV_THRESHOLD% (all repos + cross/ if applicable):**
```

変更後:
```
「全 TC 合格」は、この実施回数のすべての TRS の §1 で NG・未実施・人の確認待ちがどれも 0 件であることとする。

**If NG が 0 件で、未実施が 1 件以上:**（人の確認待ちは Step A2 で 0 件になっている）
- `trs_human.py pending --include-not-run` の未実施の一覧（理由つき）を示し、尋ねる:
  > A（人が実施して結果を入れる）: Step A2 を `INCLUDE_NOT_RUN: true` で行う（人の NG の分析を含む）。その後 Step B をやり直す
  > B（未実施のまま進む）: 理由を入力してください。TRS の「## 4. テスト実施の所見」に理由を書き、全 TC 合格と同じ扱いで進む（DETAIL_STEP: `未実施 {n}件（人承認済み）`）
  > C（環境を直して再実行する）: 工程10a を ⏸ 中断（DETAIL_STEP: `Step B: 未実施あり`）にして止める。直した後に `/xddp-10-test-run {CR}` を再実行する
- B を選んだ後は、下のカバレッジの判定（全 TC 合格の2つの分岐）に進む。カバレッジ未達で人が A を選んだときの DETAIL_STEP は `未実施 {n}件・カバレッジ目標未達（人承認済み）` とし、両方の承認を残す

**If all TCs pass and MEASURED_COVERAGE ≥ COV_THRESHOLD% (all repos + cross/ if applicable):**
```

**「**If any NG:**」の b-1 の対象**

変更前:
```
- Re-run static verification for each `{repo}` in `AFFECTED_REPOS` whose
  `{CR_PATH}/10_test-results/{repo}/TRS-{CR}-{RUN_NO}.md`「## 1. テスト実施概要」の `NG` 件数が
  1件以上であったもの（`DESIGN_IMPACT_REPOS` に含まれる repo も、Phase C が実装バグ部分を
  修正している可能性があるため対象から除外しない。
```

変更後:
```
- Re-run static verification for each `{repo}` in `AFFECTED_REPOS` whose
  `{CR_PATH}/10_test-results/{repo}/TRS-{CR}-{RUN_NO}.md`「## 3. NG詳細」に、「NG の種別」が `実装の誤り（修正済み）` の NG、
  または「NG の種別」がテンプレートのまま（`／` を含む）・行が無い NG があるもの（`DESIGN_IMPACT_REPOS` に含まれる repo も、Phase C が実装バグ部分を
  修正している可能性があるため対象から除外しない。
```
「Read TRS Section 3 for each `{repo}` …」（`DESIGN_IMPACT_REPOS` を作るために Section 3 を読む対象）は今のまま「NG 件数が1件以上の repo と cross」とする。
その括弧書き「（b-1 の判定基準と同一の基準を用いる）」は「（b-1 の静的検証の対象とは別。設計の誤り・要求の誤りだけの repo も読む）」に直す。

**b-4 を足し、b-3 の条件を変える**

変更前:
```
**b-3: 実装バグのみだった場合の案内（`DESIGN_IMPACT_REPOS` が空の場合のみ）**
If `DESIGN_IMPACT_REPOS` is empty:
- Instruct user to run `/xddp-10-test-run {CR}`.
```

変更後:
```
Let `HOLD_NGS` = この実施回数の全 TRS（cross を含む）の NG のうち、「NG の種別」が `期待結果の誤り`・`原因未特定`・`実装の誤り（未修正）` のもの。

**b-4: コードを直していない NG の案内（`HOLD_NGS` が空でない場合のみ）**
If `HOLD_NGS` is not empty:
- Tell the user, listing each NG（TRS・NG 番号・TC・確認者・NG の種別・原因分析の要旨）:
  > ❌ 次の NG はコードが直っていないため、このまま再実行しても同じ結果になります。
  > - 期待結果の誤り: `/xddp-revise {CR} test` で TSP を直してから `/xddp-10-test-run {CR}` を再実行してください。
  > - 原因未特定: TRS の原因分析を見て、原因を調べてください。コードを直したら `/xddp-feedback {CR} code`、設計を直すなら `/xddp-revise {CR} design` を実行してから再実行してください。人の確認結果の誤りなら、再実行して入れ直してください。
  > - 実装の誤り（未修正）: 原因分析の箇所を直してから再実行してください。

**b-3: 実装バグのみだった場合の案内（`DESIGN_IMPACT_REPOS`・`HOLD_NGS` がともに空の場合のみ）**
If `DESIGN_IMPACT_REPOS` and `HOLD_NGS` are both empty:
- Instruct user to run `/xddp-10-test-run {CR}`.
```
（共通の Progress Update〔10a を 🔁 差し戻し〕は b-2〜b-4 の後に1回だけ行う、のまま）

| 人の NG の扱いの案（D3） | 得失 |
|---|---|
| **テスト実行役に分析だけをさせ、NG の種別で b-1〜b-4 を分ける（採用）** | 人の NG も AI の NG と同じ記録の形（原因・影響・種別）になり、Step B の今の流れ（b-2 の設計影響の案内）を使える。原因が分からなければ b-4 で人に返す |
| 原因・影響を人に尋ねる | 人は現象を見ただけで、コードを読まずに原因・影響を答えるのは難しい。結果を入れる手間が大きくなる |
| 人の NG はすべて b-2 相当の案内に直接回す | 実装の誤りでも設計書の修正の案内が出る。AI が直せる実装の誤りを直さない |

**理由:** 人の確認の受け取りを Step B の前に置くと、人の NG も AI の NG と同じ Step B の流れで扱える（D3）。
再開の条件を progress.md の状態と詳細ステップにし、TSP の更新時刻も見るのは、`/xddp-revise {CR} test` で TSP を直した後に AI のテストを飛ばさないため（指摘#8）。
再開時に Step A の採番（`run_number = N + 1`）をしないのは、人の確認待ちの TRS に結果を書くため。コードが変わった再実行では人の結果を自動で引き継がず、前回の結果を示して人が選ぶ（引き継ぐかの要否は人が決める。CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」）。
b-1 を「コードを直した repo」に絞るのは、人の NG だけの repo で静的検証を回し直さないため。種別が書かれていない NG は直した可能性があるとみなす（デグレードを避ける）。
b-4 は、コードを直していない NG で b-3 の「再実行」に進み同じ所を回ることを防ぐ（指摘#3）。Section 3 を読む対象を変えないのは、設計の誤り・要求の誤りの NG だけの repo を `DESIGN_IMPACT_REPOS` から落とさないため。
分析の対象を TRS の状態（`UNANALYZED_NGS`）で決めるのは、一部だけ答えて中断した場合や未実施の分岐 A でも、入れた NG を必ず分析するため。未実施の分岐は課題Bの「未実施の扱いが無い」を塞ぐ（指摘#10）。

### 3.14. `xddp-feedback/SKILL.md`（`test` の対象）

「**DOC_TYPE = test の場合（対象範囲を以下に限定する）:**」の段落の末尾に足す:
```
TSP §3.5（要求書のテスト要求）の TC は対象外とする（REQ のテスト要求は USDM の要求・仕様にしない。そこに書かれた振る舞いの要求の候補は、工程2の ANA §4 と §3 の「要確認」の行に挙がり、人が要求に上げるかを工程2で答える）。
```

**理由:** 3.5 の前提条件・期待結果から追加の UR/SR/SP を提案すると、D1（テスト要求を USDM にしない）と食い違う（指摘#14 (a)）。

### 3.15. 修正前の版での確認（課題C）

AI が修正前の版を用意して実行する仕組みは作らない。修正前の版で現象が出ることは、次のどちらかで人が確かめる。

- 工程1の入力の時点で確かめ済み（不具合報告 `01_requirements/req-assist/DEF-{CR}.md` の「## 5. 再現テスト環境」の「修正前の版での再現」に記録。REQ の「対策の確認（再現テスト環境）」の「修正前の再現」がそれを参照する）。TSP には §2 に記録への参照を書き、テストケースにしない
- 確かめていなければ、TSP 3.5 に前提条件「修正前の版」・実施者「人」のテストケースを作る。人は修正前の版（例: 修正を入れる前のリリース物）で実施し、工程10の Step A2 で結果を入れる

**理由:** 修正前の版の用意（ビルド・配置・実機への書き込み等）はドメインと環境によって大きく違い、汎用の仕組みにできない。人が確かめた結果を記録する経路（3.12・3.13）があれば足りる。

### 3.16. 自動化 ✕ のテストケースの扱い（設計判断 D5）

課題Bの穴は、TSP 3.1〜3.4 の自動化 ✕ のテストケースにもある（実施者が決まっていない）。

| 案 | 内容 |
|---|---|
| **A（採用）** | 3.1〜3.4 のテストケースにも実施者の列を持たせ（3.4）、実施者が人のテストケースを 3.5 と同じ人の確認の流れ（3.11〜3.13）に入れる。3.4 に前提条件・操作・期待結果の列を足す |
| B | 本プランは 3.5 だけを扱う。3.1〜3.4 の自動化 ✕ は今のまま（別途記録する） |

案A では、実施者が AI で自動化 ✕ のテストケースは、テスト実行役がコマンドで手順を実行する（できなければ未実施。3.11）。

**理由:** 実施者の列は 3.5 のために足すもので、3.1〜3.4 に足しても約束は1つで済む。`trs_human.py` は §3 の表を列名で読むため、節によって扱いを分けずに済む。
案B では、3.1〜3.4 の自動化 ✕ のテストケースの実施者が決まらないまま残る。
案A は plan-review（FIX_STRATEGY: ideal）が選んだ。承認時に案B へ戻す場合は、3.4 の 3.1〜3.4 の表の変更、3.5 の「実施者」の規則の対象、3.12 の `ITEMS` の対象を 3.5 だけにする。

### 3.17. README・ADR

- `README.md`「### 決定的処理スクリプト」の表に3行を足す:
  `md_sections.py`（Markdown の節の解析。呼び出し元: `xddp_req_assist.py`・`tsp_req_coverage.py`）、
  `tsp_req_coverage.py`（REQ の 4.2 と TSP 3.5 の照合。呼び出し元: `xddp-09-test` Step A2）、
  `trs_human.py`（人の確認待ちの一覧・人の結果の記入。呼び出し元: `xddp-10-test-run` Step -1・Step A2・Step B）
- `README.md` の工程9・10の説明に、要求書のテスト要求・cross の TSP のレビュー・人の確認を足す
- `docs/adr/ADR-{NNNN}-req-test-requirements-handoff.md` に D1〜D5 の採用案・不採用の案・理由を書く（3.1・3.7・3.8・3.13・3.16 の案の表と理由から）。
  番号は実装時に `docs/adr/` で空いている番号を使う（`PLAN-20261206-defect-investigation-dialogue` も ADR-0043・0044 を予定しており、先に入った方が若い番号を使う）。`docs/adr/README.md` の一覧に行を足す

**理由:** CLAUDE.md「実装後の関連ドキュメント更新」と「重要な設計判断は ADR で記録」に従う。

---

## 4. 影響範囲

### 4.1. 影響するスキル・コマンド・スクリプト

| 対象 | 影響 |
|---|---|
| `xddp-01-init` | REQ テンプレートの記入ガイドだけ |
| `xddp-01-req-assist` | `xddp_req_assist.py` の節の解析を `md_sections.py` へ移す（振る舞いは変えない。既存の unittest で確かめる） |
| `xddp-02-analysis`（analyst）・ANA のレビュー | REQ の「4. テスト要求」を USDM にしない。振る舞いの要求の候補は §4 と §3 の「要確認」の行に出て、既存の §3 の質問の手順で人に尋ねる（スキルは未回答の案内の文〔Step B1.5・手順13・Step D の3か所〕だけを変える） |
| `xddp-03-req`（spec-writer）・CRS のレビュー | REQ の「4. テスト要求」から UR/SR/SP を作らない（spec-writer のすべてのモード。工程4b・`xddp-feedback` の CRS 更新、CRS のレビューの修正にも効く）。候補は ANA §3 の回答が「要求にする」のときだけ要求にし、未回答なら Section 5 に1行。CRS のレビュー（`reviewer-checklists/CRS.md`）はその行に `❓ 未決` の項目が無いことを指摘しない。CRS のフォーマットは変わらない |
| `xddp-09-test` | `REQ_FILE` の受け渡し、TSP 3.5・4.4・実施者、網羅の検査（Step A2）、cross の TSP の AI レビュー（工程9の時間とトークンが cross の分だけ増える） |
| `xddp-review`（`test`） | REFERENCE_FILES に REQ |
| `xddp-revise`（`test`） | 変更なし（TSP を自分で直し、テスト設計役を起動しない） |
| `xddp-feedback`（`test`） | TSP 3.5 を対象外にする |
| `xddp-10-test-run` | 人の確認（Step A2）、中断と再開、未実施の分岐、NG の種別による b-1・b-3・b-4 |
| `xddp-status` | 詳細ステップ `人の確認待ち（{n}件）`・`Step B: 未実施あり` が出るだけ（`xddp_progress.py update --detail` は自由な文字列を書く） |
| `xddp-close`（`collect_insights.py`・`promote.py`） | 変更なし（TRS は「気づき・提案メモ」とパスだけを読む） |
| `cochange_knowledge.py` | 変更なし（TRS の NG詳細を行の名前で読み、足した行は読まない。「対応確認項目」が `REQ 4.2 …` の NG は (c) の表示にそのまま出る） |
| `artifact_lint.py` | 変更なし（表の列数の検査はヘッダと本体の列数の一致だけで、テンプレートの列は揃えて足す） |

### 4.2. 影響する工程

- 工程1：REQ テンプレートの記入ガイド
- 工程2・3：テスト要求を USDM にしない
- 工程9：TSP に 3.5・4.4・実施者。網羅の検査。cross の TSP の AI レビュー
- 工程10：人の確認、未実施の分岐、NG の種別による案内
- 工程4〜8・11：変更なし

### 4.3. 確認した事実（2026-12-07）

- `xddp-revise/SKILL.md` に `subagent_type` は無く、TSP を直すときにテスト設計役を起動しない → `REQ_FILE` を渡す必要は無い
- `xddp-review/SKILL.md` の `test` の行の REFERENCE_FILES に REQ は無い → 3.9 で足す
- `collect_insights.py` は TRS から「気づき・提案メモ」の節だけを抽出する（docstring）→ 結果の値の追加で壊れない
- `xddp_progress.py update` は `--detail` の文字列をそのまま書く → 詳細ステップ `人の確認待ち（{n}件）` を扱える
- `artifact_lint.py` の表の検査はヘッダと本体の列数の一致だけ → テンプレートの列を揃えて足せば壊れない
- `cochange_knowledge.py` は TRS の NG詳細を「項目」の名前で読む（`TRS_ITEM_CONFIRM` 等）→ 行の追加で壊れない
- TSP の §3 の列を読むスクリプトは無い（scripts の grep で `確認意図`・TSP の列名は現れない）
- `xddp-01-req-assist/kinds/defect.json` の `req_required` は `{"section": "4.2 結合テスト", "heading": "対策の確認（再現テスト環境）"}` → 3.7 の 4.2 の見つけ方と一致する

### 4.4. デグレードのリスク（実装者が気をつけること）

- **b-1 の対象の変更（3.13）:** 「NG の種別」を書き忘れた NG は、直した可能性があるとみなして静的検証を回す（今の動作と同じ側に倒す）。テスト実行役が種別を書かないと b-4 に入らず b-3 に進むため、TSP・TRS の smoke で種別が書かれることを確かめる
- **`md_sections.py` への移動（3.7）:** `xddp_req_assist.py` の振る舞いを変えない。既存の `test_xddp_req_assist.py` が緑であることで確かめる
- **cross の TSP のレビュー（3.8）:** 工程9の時間・トークンが増える。`STEP_LIGHT_REVIEW` は per-repo と同じに効く
- **TSP の列の追加（3.4）:** 既存の TSP には実施者の列が無い。後方互換性は保証しない（4.5）
- **spec-writer の禁止を全モードに置く（3.3）:** MODE=update（SPO の反映事項）・update-design・fix でも REQ の「4. テスト要求」から項目を作らなくなる。SPO・DSN 等から来る反映事項は対象外のため、今の動作は変わらない。CRS のレビューの指摘が REQ 4.2 から項目を作ることを求めた場合、修正役はその指摘を直さずに残す。チェックリスト（`CRS.md` の #7・#9）の例外で、その指摘自体が出ないようにする
- **修正のときのテスト方式の検出の省略（3.5）:** §1 にテスト方式の記録が無い TSP では、今までどおり検出する（記録がある場合だけ省く）

### 4.5. 後方互換性

CLAUDE.md「後方互換性ポリシー」により保証しない。既存の TSP には実施者・3.5・4.4 が無く、既存の TRS には人の確認待ち・NG の種別が無いため、工程9からやり直す。

---

## 5. 確認項目

- [ ] スキルの同期（関連する複数スキルがある場合はすべて更新済み）
- [ ] sample-project / sample-multiproject で動作確認
- [ ] CLAUDE.md の記述と整合
- [ ] README.md（決定的処理スクリプトの表・工程9・10の説明）・ADR（`docs/adr/README.md` の一覧を含む）
- [ ] 特定ドメイン（Web・業務・組み込み）への偏りがないか（CLAUDE.md「適用ドメインの中立性」参照）
- [ ] `make test`（refcheck ＋ unittest）が緑。`test_xddp_req_assist.py` が変更なしで緑
- [ ] `make smoke-full PHASE=09`・`PHASE=10`（smoke はユーザーが実施）
- [ ] REQ の 4.2 に小見出しが2つある CR で、TSP 3.5 に両方が対応づき、`tsp_req_coverage.py check` が 0 で終わること。片方を消した TSP で 1 になり `MISSING` に出ること
- [ ] REQ の 4.2 がテンプレートのまま（プレースホルダーだけ）の CR で、TSP 3.5・4.4 が「なし」になり、検査が 0 で終わること
- [ ] 3.5 が REQ に無い小見出しを指すと `UNKNOWN_REFS` に出て 1 で終わること
- [ ] `HAS_CROSS` 真の CR で、テスト要求が cross の TSP（`TSP-{CR}-cross.md`）だけにあるとき、検査が 0 で終わること。どの TSP にも無いとき `MISSING` に出ること
- [ ] マルチリポジトリの CR（`HAS_CROSS` の真・偽とも）で、`MISSING` の行き先を人に尋ねること（真なら選択肢に cross を含む）
- [ ] 工程9の Step B で、repo・cross の両方の TSP のレビューの REFERENCE_FILES に REQ が入ること。cross の TSP のレビュー結果が `09_test-spec-cross-review.md` に出ること
- [ ] 工程2の ANA §2（手順2のレベルの判定を含む）・工程3の CRS に、REQ の 4.2 のテスト要求が UR/SR/SP として入らないこと。振る舞いの要求を含むテスト要求が ANA §4 に候補として出ること
- [ ] 実施者が人のテストケースがある CR で、工程10が人の結果を受け取り TRS に書くこと。「後で入れる」で中断し、再実行で AI のテストを繰り返さずに同じ実施回数で続くこと
- [ ] 中断の後に `/xddp-revise {CR} test` で TSP を直して再実行すると、テストを新しい実施回数で最初から実行すること
- [ ] 人の NG だけの CR で、テスト実行役が分析して NG の種別を書き、原因未特定なら b-4 に進み、b-3 の「再実行」に進まないこと
- [ ] AI の未実施があり NG が無い CR で、Step B が A／B／C を尋ねること。A で入れた人の NG が分析されること。A で「後で入れる」を選んで再実行すると、未実施の TC が一覧に出て A／B／C を再び尋ねないこと
- [ ] 工程9の Step A2 の補充・Step B の修正で足した per-repo の TC の実施者が、Step A の生成と同じ規則（`REPO_PATH` で実行できれば AI）で決まること
- [ ] Step A2 で人がテスト要求を repo B に足すと決めたとき、repo A の TSP のレビューがそのテスト要求の欠落を指摘しないこと
- [ ] NG の種別が `設計の誤り` の NG だけを持つ repo で、b-2 の案内が出ること。その repo で b-1 の静的検証が回らないこと
- [ ] 人の確認の一部だけを入れて中断し、再実行したとき、前回入れた人の NG が分析されること。再開後の 10a が 🔄 進行中になること
- [ ] REQ の 4.2 で CRS と食い違うテスト要求がある CR で、TSP の §5 に質問が書かれ、TSP のレビューのループが「⚠️ 未解決の重大指摘あり」を出さずに終わること
- [ ] REQ の 4.2 に振る舞いの要求を含むテスト要求がある CR で、ANA §3 に「要確認」の行が出て、工程2で人に尋ねられること。未回答なら CRS の Section 5 にだけ行が出て、工程3の CRS のレビューのループがその行（該当の `❓ 未決` の項目が無いこと・REQ 4.2 の振る舞いが CRS に無いこと）を指摘せずに終わること。工程2の未回答の案内（Step B1.5・手順13・Step D）に、テスト要求の行は「5. 未決事項」にだけ載る旨が出ること
- [ ] 開発モード `defect`（`--mode defect`）の CR で、REQ の「対策の確認（再現テスト環境）」の各項目（修正後の確認・修正前の再現・横展開の箇所の確認）が TSP 3.5 の TC になり、工程10で人の確認を受けること

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261206-req-test-requirements-handoff-review.md](review/PLAN-20261206-req-test-requirements-handoff-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（2026-12-09 の会話で承認） |
| 承認日 | 2026-12-09 |
| 備考 | `PLAN-20260808-cr-mode-and-defect-flow`（実装完了）の 3.7 から分けたプラン。開発モード `defect` の REQ の「対策の確認（再現テスト環境）」を工程9・10へ引き継ぐ（本プランは REQ の 4.2 の小見出しを一般に扱う）。3.16 の案は plan-review（FIX_STRATEGY: ideal）が案A を選んだ。案B に戻す場合の変更点は 3.16 に書いた。<br>**実装メモ（2026-12-09）:** `make test` 緑（refcheck errors=0、warnings=2 は `invoke-reviewer.md` の既存の検査B）。smoke（`PHASE=09`・`PHASE=10`）は未実施。ADR は空いていた ADR-0043 を使った（`PLAN-20261206-defect-investigation-dialogue` は実装時に空いている番号を使う）。プランで決めていなかった点: `md_sections.py` に表の解析（`find_section`・`split_row`・`join_row`・`tables`）を足した。`xddp-09-test` Step A2 の補充の呼び出しは refcheck 検査B が引数を照合できるよう、定型の引数ブロックで書いた。`xddp-test-runner-agent.md` の Phase B の Section 2 に確認者の記入を足した（テンプレートの列に合わせるため）。`xddp-10-test-run` Step B の未実施の分岐 B でカバレッジを満たす場合、10a の DETAIL_STEP を `未実施 {n}件（人承認済み）` とする旨を書いた。`trs_human.py pending` は TRS が1件も無いと終了コード 1（`RUN_NO: null`）。`prev` は同じリポジトリの1つ前の既存の実施回数から取る |
