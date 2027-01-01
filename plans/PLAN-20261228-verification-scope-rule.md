# PLAN-20261228-verification-scope-rule

作成日: 2026-12-28  
ステータス: **実装完了**

---

## 1. 背景・目的

静的検証（工程8）で、同じ変更への判定が実行のたびに変わるのを直す。あわせて、実装中に設計の誤り・不足に気づいたとき、coder が直して理由を残せるようにする。

### 1.1. 起きたこと（CR-2026-910・Haiku。TEST-VIEWPOINTS 5章の「検証の判定の揺れ」、D24）

1. **設計書に無いテストの変更。** coder が `tests/test_alert_event.py` を変えたことを、通しの回は NG にして取り消し、`d24`・`d35` の回は人の判断・合格にした。通しの回が挙げた理由は、コーディング規約 R4（CHD 外の変更の禁止）である（`~/xddp-eval/views-20261225/rest-s7-5.txt:75`）。
2. **コードではなく文書の手順。** cross の検証が、`d24` の回だけ「CRS に『インタフェース変更内容』の記載が無い」を NG にした。コードと cross の設計書の約束は一致していると、同じ報告に書かれている（`snaps/d24-3/cr/08_code-review/VERIFY-CR-2026-910-cross.md:126-128`）。

### 1.2. 原因

- 1: 設計書に無いテストの変更をどう判定するかが、どこにも決まっていない。
  - verifier の「F. Scope discipline」は「CHD §2 に無いファイルの変更があるか」と問うだけで、NG とするかを決めていない。変更ファイルの一覧も AI が自分で集める。
  - `xddp.coding.rules.md` の R4 は、CHD に無い変更をすべて禁じる。coder と verifier の両方に渡るので、D（規約との照合）で NG になりうる。verifier の B の「unintended additions」も同じ。
  - coder の決まりに、テストの扱いが無い。CHD §3 の実装ガイドに「任意」でテストが書かれていると、足すかどうかが実行ごとに変わる。
- 2: verifier の D が、cross の規約と照らす項目に「インタフェース変更手順」（文書・連絡の手順）を挙げている。coder が直せないものが、コードの検証の NG になる。

### 1.3. 範囲の決定（2027-01-01、人の決定）

- **D1: 設計書に無いテストの追加・変更**は、NG にせず「要確認」として残す。工程7・8 の報告で一覧を示し、残すか消すかを人が決める。工程は止めない。
- **D2: 設計書に無い、テスト以外の変更**も、それだけを理由に NG にせず、工程も止めない。実装して初めて分かる設計の誤り・不足があり、それは上位（CHD・CRS）へ戻すべきものだからである（はじめは「NG にして人が選ぶ」と決めたが、同日に人が見直した）。
  - 仕様（SP）を満たすために要る変更は、coder が直してよい。理由と対応する SP をコーディングメモに書く。
  - 要求（CRS）やリポジトリ間の約束が変わるものは、coder は変えず、「未実施（人の判断が必要）」とメモに書く。工程7 は、全 repo のコーディングの後、検証の前に1回まとめて人に尋ねる。「要求・約束を変える」なら差し戻して止まり、「要求を変えずに、こう実装する」と方針が示されれば、coder が実装して続ける。
  - 仕様に要らない変更（ついでの整理等）は、今までどおり禁止する。
  - 工程7・8 の最後に一覧を示し、「CHD に戻す／取り消す／そのまま残す」を人が選ぶ。答えを待たずに工程は完了する。
- **D4: CHD に載っていないファイルを CHD・CRS へ戻す仕組み**は、別のプラン（`PLAN-20270101-feedback-undesigned-files`）で作る。それまでは、CHD への追記は手作業とする。
- **D5: 工程9 への引き継ぎ（3.8）**を範囲に入れる。「任意」のテストを工程7 で書かなくし、設計書に無い変更も認めるので、その観点が評価から漏れないようにするためである。
- **D3: 工程10 の再検証での照合**は、このプランの範囲から外す（「今後の検討」）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/chd_scope_check.py` | 追加 | 変更ファイルを CHD と照らして分け、コーディングメモの理由を添える。人が選んだファイルの取り消しも行う |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_chd_scope_check.py` | 追加 | テスト |
| `ClaudeCode/.claude/skills/xddp-common/scripts/review_context.py` | 修正 | 共有する処理を、ほかのスクリプトから呼べる関数に切り出す（動きは変えない） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_vcs.py` | 修正 | 変更ファイルと、名前を変えたファイルの元の名前を返す関数を足す（今の関数の動きは変えない） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/check-chd-scope.md` | 追加 | 照合と、報告の一覧の手順（工程7・8 で共通） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | 「## Procedures Index」に足す |
| `ClaudeCode/.claude/skills/xddp-rules/xddp.coding.rules.md` | 修正 | R4・R5 に、設計書に無い変更とテストの扱いを書く |
| `ClaudeCode/.claude/agents/xddp-verifier-agent.md` | 修正 | B・D・F・総合判定、入力 `SCOPE_RESULTS_FILE` |
| `ClaudeCode/.claude/agents/xddp-coder-agent.md` | 修正 | 設計の誤り・不足の直し方と、テストの扱い |
| `ClaudeCode/.claude/skills/xddp-07-code/SKILL.md` | 修正 | Step B・C・D |
| `ClaudeCode/.claude/skills/xddp-08-verify/SKILL.md` | 修正 | Step A・B |
| `ClaudeCode/.claude/agents/xddp-test-writer-agent.md` | 修正 | CHD §3 に書かれたテストと、設計書に無い変更を、テストケースにする |
| `ClaudeCode/.claude/skills/xddp-09-test/SKILL.md`・`xddp-common/procedures/propagate-crs-changes.md` | 修正 | コーディングメモを渡す |
| `ClaudeCode/.claude/skills/xddp-09-test/templates/09_test-specification-template.md` | 修正 | 対応確認項目の「—」を認める |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/TSP.md` | 修正 | 対応確認項目の「—」を認める |
| `ClaudeCode/.claude/skills/xddp-common/scripts/crs_dropped_refs.py`（とそのテスト） | 修正 | 対応確認項目が「—」のテストケースを、§4.1 の SP で判定する |
| `docs/adr/`（新規1件。番号は実装時の空き番号） | 追加 | D1〜D5 の判断 |
| `README.md` | 修正 | スクリプトの表、`/xddp-07-code`・`/xddp-08-verify` の説明と出力、中間ファイルの一覧 |

---

## 3. 変更内容

### 3.1. `chd_scope_check.py`（追加）

**変更前:** なし（変更ファイルは verifier が自分で集める）。

**変更後:** サブコマンドは2つ。

| サブコマンド | 引数 | すること |
|---|---|---|
| `check` | `--cr-path --cr --repo` | 照らして `08_code-review/SCOPE-{CR}-{repo}.md` を書き、JSON を出す |
| `revert` | 同上と `--file`（複数可） | 今の内容を `07_coding/{repo}/work/backup/{日時}/` に写してから、`base-commit.json` のコミットの内容に戻す（そのコミットに無いファイルは消す）。写せなければ戻さない。戻したら、コーディングメモの該当する行の種別に「取り消し済み（{日付}）」と足す（行が無ければ何もしない） |

`check` の JSON は `{"known", "reason", "report", "extra", "extra_test", "not_changed", "pending"}`。`pending` は、メモの種別が「未実施（人の判断が必要）」の行のうち、対応する SP が今の CRS にあるもの（SP が CRS から消えた行は、もう尋ねない。SP の記録が無い行は出す）。`extra`・`extra_test` の各要素は、ファイルと、コーディングメモの「## 設計書に無い変更」（3.5）にあるその行の理由・対応する SP（無ければ null）を持つ。
終了コードは2つとも、0 = 成功（`extra` があっても 0）、1 = 入力の誤り・処理の失敗、2 = 使い方の誤り。
`revert` は、その時点の照合で `extra` か `extra_test` に当たるファイルだけを受け付ける。

変更ファイルは、`07_coding/{repo}/work/base-commit.json` のコミットから今の作業ツリーまでに変わったもの（版管理に入っていないファイルを含む）とする。`git_changed_files()` は名前を変えたファイルの新しい名前しか返さないので、元の名前との組も返す関数を `xddp_vcs.py` に足して使う。組は、インデックスの写しに未追跡のファイルを `git add -N` で足し、`git diff -M` で比べて決める。`git add` やコミットの前でも後でも同じ組になり、利用者のインデックスは変わらない（2027-01-01 に小さなリポジトリで、`git add` していない名前の変更が組になり、`git status` が変わらないことを確かめた）。
CHD の §2・§4 の変更ファイルの読み取り、`{repo}/…` と書かれたパスの直し、repo の場所の解決は、`review_context.py` にある処理を関数に切り出して共有し、作り直さない。CHD が複数のファイルに分かれた repo では、全部の内容ファイルの変更ファイルを合わせて照らす。
`{repo}/…` と書かれたパスは、`{repo}/` を除いたパスが、変更前のコミットか変更ファイルの一覧にあれば直す（今の `review_context.py` は変更前のコミットにあるときだけ直すので、そのままでは、この CR で足したファイルが CHD にあっても `extra` になる）。

名前を変えたファイルは、元の名前と新しい名前を1組で扱う。どちらかが CHD にあれば `in_design` とし、一覧には「元 → 新」と書く。どちらも CHD に無ければ、両方がテストに当たるときだけ `extra_test` とし、片方だけなら `extra` とする。`revert` は、片方を指定されても組の両方に行う。

| 区分 | 条件 | 判定 |
|---|---|---|
| `in_design` | CHD の §2 か §4 にある | —（件数だけ書く） |
| `extra_test` | CHD に無く、テストに当たる | ⚠️ 要確認 |
| `extra` | CHD に無く、テストでもない | ⚠️ 要確認。メモに理由があれば理由と SP を、無ければ「理由の記録なし」と書く |
| `not_changed` | CHD にあるのに変わっていない | ⚠️（漏れかは verifier が B・C で判定する） |

CHD §3 の実装ガイドだけに書かれたファイルは「CHD に無い」とする。

**テストの見分け方**（フォルダ名は大文字と小文字を区別せず、ファイル名は区別する。スクリプトの定数にし、設定キーは足さない）:
1. パスの途中に `vendor`・`node_modules` のフォルダがあれば、テストでない。
2. 途中に `tests`・`test`・`__tests__`・`spec`・`specs`・`__mocks__`・`fixtures`・`testdata` のフォルダか、名前が `.Test`・`.Tests` で終わるフォルダがあれば、テスト。
3. ファイル名（拡張子の前）が `test_` で始まる、`_test`・`_tests`・`_spec`・`.test`・`.spec`・`Test`・`Tests` で終わる、または `conftest.py` なら、テスト。

`SPECOUT_EXCLUDE_PATTERNS` は使わない。利用者が変えられ、生成物や旧コードも入りうるため。

**CHD の無い repo**（`IMPL_ORDER` は、この CR に関係しない repo も含む）: `base-commit.json` があれば、ほかの repo と同じく照らす（変更があれば、すべて CHD に無いものになる）。無ければ `known: false`・`reason: no_chd` を返す。

**照らせないとき:** `base-commit.json` が無い・git でない・git が失敗したときは `known: false` と理由を返し、前の回の `SCOPE-{CR}-{repo}.md` があれば消す（古い結果を渡さないため）。`pending` はコーディングメモだけから分かるので、照らせないときも返す。

**理由:** 一覧と区分を機械で決めれば、同じ変更には同じ判定が出る。取り消しもスクリプトが行い、退避を必ず先にする。

### 3.2. `check-chd-scope.md`（追加。工程7・8 で共通の手順）

**変更前:** なし。

**変更後:** Input は `REPOS`・`CR_PATH`・`CR`。Output は `SCOPE_RESULTS_FILES`（repo → パスか空文字列）・`SCOPE_NOTE`（repo ごとに持つ。手順をやり直した repo の分だけを置き換え、ほかの repo の分は残す）。

1. `REPOS` の全 repo で `check` を実行する。終了コードが 0 でない repo と `known: false` の repo は、`SCOPE_RESULTS_FILES` を空文字列にし、理由を ⚠️ で `SCOPE_NOTE` に足して続ける（止めない）。`reason` が `no_chd` の repo は、⚠️ を出さない。
2. `extra`・`extra_test` の一覧（ファイル・理由・対応する SP）を `SCOPE_NOTE` に足す。`SCOPE_NOTE` に「要確認」が1件でもあれば（呼び出し元が後から足す、verifier の A・B・D・E・F の ⚠️ を含む）、報告のときに次の案内を1回だけ添える。
   > ⚠️ 設計書（CHD）に無い変更か、設計書と違う実装があります。それぞれ、どうするかを決めてください（工程は完了しています）。
   > - CHD に戻す: CHD の §2・§4（設計の内容があれば §3 も）に足し、`/xddp-review {CR} design` でレビューしてから、`/xddp-feedback {CR} design` で CRS に反映する
   > - 取り消す: このチャットでファイル名を伝える（今の内容を退避してから、工程7 を始める前の内容に戻す）。できるのは、CHD に無いファイルとして照合で出たものだけで、ほかは人が直す。戻した後は `/xddp-08-verify {CR}` で確かめる
   > - そのまま残す: 何もしなくてよい
3. 人が「取り消す」と答えたら、そのファイルだけに `revert` を実行する。

AI は、人が選んでいないファイルを取り消さない。

**理由:** 設計の不足を直した変更で工程を止めず、上位へ戻す候補を必ず人に見せる。

### 3.3. `xddp.coding.rules.md`

**変更前（R4）:**
```
| **スコープ外変更の禁止** | CHD に記載されていない変更を実装に含めてはならない |
```

**変更後:**
```
| **スコープ外変更の禁止** | 仕様（SP）に要らない変更（ついでの整理等）を実装に含めてはならない。CHD の誤り・不足のために SP を満たせないときは、要る変更を最小限だけ行い、コーディングメモの「## 設計書に無い変更」に理由と SP を書く。要求（CRS）かリポジトリ間の約束が変わるものは、変えずにメモに書く |
| **設計書に無い変更の判定** | CHD に無いファイルの変更（テストを含む）と、メモに理由と SP がある設計との違いは、それだけを理由に NG にせず「要確認」とする |
```

**変更前（R5「CHD 適合性」）:** `- [ ] CHD のスコープ外の変更が混入していないか`

**変更後:**
```
- [ ] CHD に無いファイルの変更が、コーディングメモに理由と SP とともに書かれているか（無くても、それだけでは NG にせず「要確認」とする）
- [ ] CHD にあるファイルの、設計と違う実装に、コーディングメモの理由と SP があるか（あって SP を満たせば「要確認」、無ければ NG）
```

**ほかの2行にも例外を書く:**

| 行 | 足す文 |
|---|---|
| R4「設計との一致」 | `コーディングメモの「## 設計書に無い変更」に理由と SP がある違いは、CHD ではなく CRS の SP と合っていること` |
| R5「実装が CHD の After コードと一致しているか（エラー経路含む）」 | `（コーディングメモに理由と SP がある違いを除く）` |

**理由:** R4 は coder と verifier の両方に渡る。ここを直さないと、3.4・3.5 と衝突する。

### 3.4. `xddp-verifier-agent.md`

**(1) Optional Inputs に足す:**
```
- `SCOPE_RESULTS_FILE` (optional): `chd_scope_check.py` が変更ファイルを CHD と照らした結果
  (`{CR_PATH}/08_code-review/SCOPE-{CR_NUMBER}-{REPO_NAME}.md`)。Section F に使う。`REPO_NAME: cross` には渡されない。
```

**(2) B の末尾に足す:**
```
Changes in files that the CHD does not list are reported in Section F, not here.
```
**(2a) チェックリストの先頭に足す（A・B・D・E に共通）:**
```
**Recorded design corrections** (applies to A, B, E and the CODING_RULES check in D): if the code differs from the CHD (Section 3, Section 7, or an unplanned edit to the 回帰の候補 code) and the coding memo records the difference in「## 設計書に無い変更」with a reason and an SP, judge the code against that SP in the CRS instead of the CHD.
If it satisfies the SP and does not change a requirement or an inter-repo contract, mark it ⚠️ 要確認, otherwise ❌ NG. A difference without a recorded reason is judged against the CHD as usual.
Rows marked 未実施（人の判断が必要）or 取り消し済み are not corrections.
```

**(3) D（cross）。変更前:** 「…「API バージョニング規約」「インタフェース変更手順」等）.」

**変更後:**
```
（「インタフェース命名規則」「エラーコード・ステータスコード体系」「API バージョニング規約」等、コードを見て確かめられる規約）.
Do not check the code against sections that describe documentation or communication procedures（「インタフェース変更手順」等）.
CODING_RULES のうち CHD に無いファイルの変更に関わる規則は、ここでは判定せず F で判定する。
```

**(4) F。変更前:** `Are there any changes in files NOT listed in CHD Section 2?`

**変更後:**
```
If SCOPE_RESULTS_FILE is provided: copy its classification and judgment as they are. Do not change them and do not collect changed files yourself.
If REPO_NAME is `cross`: write「➖ 対象外（repo ごとの検証で見る）」and do not judge（the cross CHD has no list of changed files）.
If CHD_FILES is empty and SCOPE_RESULTS_FILE is not provided: write「➖ 対象外（CHD が無い）」and do not judge.
Otherwise: find the changed files that neither CHD Section 2 nor Section 4 lists. Mark them ⚠️ 要確認, with the reason and the SP in the coding memo, or「理由の記録なし」.
In every case, a file is not ❌ NG only because the CHD does not list it. Review the contents of the listed files in D, H and I like any other changed file.
```

**(5) 総合判定の説明に足す:**
```
NG にするのは、コードを直せば解消するもの（設計書・規約・検査コマンドとの不一致、バグ、脆弱性）と、
CHD が CRS と食い違うか、設計書どうしが矛盾しているもの（設計の誤り）だけ。
「Recorded design corrections」で ⚠️ 要確認 としたものは、そのどちらにも数えない。J の「無条件に ❌ NG」の決まりは、これより優先する。
CHD に無いファイルの変更は、それだけを理由に NG にせず、F にだけ「⚠️ 要確認」として書く（「気づき・提案メモ」には書かない）。
文書の記載漏れ・連絡の手順は NG にせず、「気づき・提案メモ」に種別「懸念」で書く。
```

**理由:** 判定の基準を1か所（F と総合判定）に決め、B・D から別の理由で NG にならないようにする。CHD に無い変更をメモに書かないのは、メモが `/xddp-close` の改善バックログ・知見ログの入力になるため。

### 3.5. `xddp-coder-agent.md`

**変更前:** Rules は 7 まで。テストの扱いは無い。各モードの文は、適用する規則を Rules 7 までの番号で書いている。

**変更後:** 冒頭の `exactly as specified`・description の `no more and no less` に、「規則9 の場合を除く」を足す。Rules の 1 の末尾に `Rule 9 is the only exception.` を足し、8・9 を足す。
```
8. Tests (this rule also applies in the revert, partial, revise and continue modes):
   - Add a new test only if its file is listed in CHD Section 2 or Section 4. Tests mentioned only in the implementation guide of Section 3, including optional ones, are not written here (process step 10 writes tests from the TSP); record them in the coding memo.
   - If a change required by the CHD makes an existing test fail, change that test minimally even if the CHD does not list it, and record the file and the reason in the coding memo under「## 設計書に無い変更」.
9. Wrong or missing design (this rule also applies in the partial, revise and continue modes):
   - If an SP cannot be satisfied as the CHD is written (a file is missing from it, or its design is wrong), make the smallest change that satisfies the SP, in any file, and record it under「## 設計書に無い変更」.
   - If the change would alter a requirement in the CRS or an inter-repo interface contract, do not make it. Record it there as「未実施（人の判断が必要）」and report it in your reply.
   - If `HUMAN_DECISIONS` is given, implement those rows as the person decided, without changing the requirement or the contract, and replace the 種別 of the row with「設計の不足」or「設計の誤り」and add「人の決定（{TODAY}）」to the reason.
   - Cleanup, refactoring and improvements that no SP needs are still forbidden.
```

Optional Inputs に `HUMAN_DECISIONS`（`/xddp-07-code` だけが渡す。「未実施」の行ごとの、人が決めた実装の方針）を足す。

Coding Memo に節を足す:
```
- `## 設計書に無い変更`: `| ファイル | 種別 | 理由 | 対応する SP |` の表（種別は 設計の不足／設計の誤り／既存のテストの直し／未実施（人の判断が必要））。CHD にあるファイルでも、設計と違う実装をしたら書く。無ければ「なし」と書く。
  This section is one table for the whole memo, in every mode: if it already exists, keep its rows and add new ones (replace「なし」); otherwise create it.
  When the memo is rewritten from the beginning, read the existing memo first and carry its rows over, except those that no longer match the code.
  Remove a「未実施（人の判断が必要）」row once the SP is implemented as the current CHD says; if it is implemented differently from the CHD, change its 種別 instead.
```

各モードの文も、規則8・9 が効くように合わせる（Revert は規則8 だけ）。Continue の既存の節を残す決まりにも「## 設計書に無い変更」を足す。

| モード | 変更前 | 変更後 |
|---|---|---|
| Revert | `This section takes precedence over "### Rules (strictly enforced)" and "### Coding Memo".` | `This section takes precedence over "### Rules (strictly enforced)" (except Rule 8) and "### Coding Memo".` |
| Revert | `Do not change other symbols. If a change breaks a caller that is not a target, record it in the coding memo instead of fixing it.` | 末尾に `Existing tests are the exception: follow Rule 8.` を足す |
| Partial | `Apply Rules 4-6 to those changes.` | `Apply Rules 4-6, 8 and 9 to those changes.` |
| Revise | `Apply Rules 4-6 to those changes.` | `Apply Rules 4-6, 8 and 9 to those changes.` |
| Continue | `Rules 1-7 and "### Coding Memo" still apply` | `Rules 1-9 and "### Coding Memo" still apply` |

**理由:** 設計の誤り・不足は実装して初めて分かることがある。直すことを禁じるより、理由を残させて上位へ戻すほうがよい。「任意」のテストは、足すかどうかを coder の判断に任せると実行ごとに変わる。

### 3.6. `xddp-07-code/SKILL.md`

- **Step A の後（新しい Step A2「未実施の確認」）:** 全 repo のコーディングの後（`code:{repo}` が `done` で飛ばした repo も含む）、`check` の `pending` を見る。1件も無ければ何もしない。あれば、全 repo 分（ファイル・理由・SP）を1回にまとめて示し、答えを待つ。行ごとに次から選ぶ。
  - 要求・約束を変えずに実装する: 人が方針を書く。その repo の coder を `CONTINUE_PARTIAL: true` と `HUMAN_DECISIONS` を付けて呼び（`code:{repo}` は「取り消す範囲」の表のとおり取り消してから `begin` する）、`check` をやり直す。まだ `pending` があれば、もう一度尋ねる。
  - 要求・約束を変える: ほかの行の実装を済ませてから、進捗表の工程7 を 🔁 差し戻しにし、再開の記録を消して止まる。「要求を変えるなら、`03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、変える内容を `⬜ 未対応` の行で足してから `/xddp-revise {CR} req` を実行する（未対応の行が無いと止まるため）。リポジトリ間の約束を変えるなら、cross の DSN の「3. インタフェース設計」（順序が変わるなら「4. 実装依存順序」も）を人が直し、`/xddp-06-design {CR}` で cross の CHD を作り直す（CHD だけを直しても、工程6 が DSN から作り直すと元に戻る）。その後に `/xddp-07-code {CR}` を再実行してください」と、行の一覧を添えて案内する。
- **Step B。変更前:** 照合は無い。**変更後:** Step B の先頭（2つの Progress Update より前）で「## Check CHD Scope」を apply する（`REPOS`: `IMPL_ORDER` の全 repo）。`CHECK_KEY` が同じで検証を飛ばす repo も照らす（0 トークンで、報告の一覧に要るため）。
- **Step B の verifier への引数に足す:** `SCOPE_RESULTS_FILE: {SCOPE_RESULTS_FILES[repo]}（空文字列の場合は省略）`。Step B-cross には渡さない。
- **Step C:** 「実装バグ」を直して Step B をやり直すときは、その repo の照合からやり直す。直すために CHD に無い変更をしたら、コーディングメモの「## 設計書に無い変更」に足す。「未実施」の行の SP の NG は「実装バグ」に分類せず、AI は直さない。ここで初めて出たら Step A2 に戻る。
- **照らせなかった repo の「要確認」:** verifier の報告の F にある ⚠️ を `SCOPE_NOTE` に足す。A・B・D・E の ⚠️（設計と違う実装）は、全 repo 分を足す。検証を飛ばした repo は、前の `VERIFY-{CR}-{repo}.md` から足す。
- **Step D。変更後:** `SCOPE_NOTE` が空でなければ、そのまま示す。

**理由:** 「要確認」が、再開で検証を飛ばした repo も含めて必ず報告に出る。

### 3.7. `xddp-08-verify/SKILL.md`

- **Step A:** 先頭（ループの前）で、3.6 と同じく「## Check CHD Scope」を apply する。verifier への引数も同じ。Step A-cross には渡さない。
- **Step B:** 「要確認」の集め方は 3.6 と同じ。「未実施」の行の SP の NG は、AI が直さず、今の「Design error」と同じく差し戻し、`/xddp-07-code {CR}` の再実行（Step A2 で尋ねる）を案内する。完了の報告（`✅ 静的検証が完了しました`）の後に、`SCOPE_NOTE` が空でなければ示す。

**理由:** 工程8 は人がコードを直した後に使うので、人の変更を AI が取り消さないことが特に大事である。

### 3.8. 工程9 への引き継ぎ（`xddp-test-writer-agent.md`・`xddp-09-test/SKILL.md`）

**変更前:** テストケースは、SP ごとの正常系・異常系・境界値と、CHD §7 の回帰の行から作る。CHD §3 の実装ガイドに書かれたテストをどう扱うかは決まっておらず、コーディングメモは渡されない。

**変更後:** `xddp-09-test` は、全部のテストケースを作るときに（`ADD_SP_IDS`・`REVISE_SP_IDS` で呼ぶ共通プロシージャ「## Propagate CRS Changes」も）、その repo のコーディングメモがあれば `CODING_MEMO` として渡す（cross には渡さない）。test-writer に次を足す。
```
- `CODING_MEMO` (optional): `{CR_PATH}/07_coding/CODING-{CR_NUMBER}-{REPO_NAME}.md`. Read only「## 設計書に無い変更」.

**設計書の §7 に無い観点**:
- CHD Section 3 に書かれたテスト（「任意」を含む）は、3.1〜3.4 のテストケースにする。既にあるテストケースで確かめられるなら足さない。足さないと決めたものは、理由を §5 に書く。
- `CODING_MEMO` の「## 設計書に無い変更」の行（種別が「未実施（人の判断が必要）」のものと「取り消し済み」のもの、対応する SP が今の CRS に無いものを除く）は、変更した振る舞いを確かめるテストケースを、対応する SP の正常系か異常系に入れる。
- どちらも対応確認項目の列には、CHD §7 に対応する行が無ければ「—」と書き、§4.1 では対応する SP の行に ○ を付ける。
- `ADD_SP_IDS` のときも、その SP の CHD §3 に書かれたテストと、`CODING_MEMO` のその SP の行を、同じく扱う（§7 の行が無くても、これらがあればテストケースを足す）。
- `REVISE_SP_IDS` のとき、対応確認項目が「—」のテストケースは、§7 に当たる行が無いことを理由に消さない。今の CHD §3 に合わせて直し、根拠が無くなったと思われるものは、消さずに報告する。`CODING_MEMO` にその SP の行があれば、CHD ではなく、CRS の SP とその行に合わせる（CHD にまだ戻していない設計の誤りに合わせないため）。
```

あわせて次を直す。
- `xddp-09-test/SKILL.md`: 再開の単位 `tsp:{repo}` の入力と、Step B のレビューの `REFERENCE_FILES`（ある場合だけ）に、コーディングメモを足す。
- test-writer の「3.1〜3.4 の対応確認項目は `{CHD のバッチファイル名} #{番号}` で書く」の文と、TSP のテンプレートの同じ文に、「CHD §7 に対応する行が無いテストケースは「—」」と足す。
- `reviewer-checklists/TSP.md` の項目1: CHD §3 か、コーディングメモの「## 設計書に無い変更」から作ったテストケースは、対応確認項目が「—」でもよい（§4.1 に SP の ○ があること）。
- `crs_dropped_refs.py`: 対応確認項目に参照が無いテストケースは、今は見ずに飛ばす。§4.1 の SP がすべて CRS から消えたものなら、ほかのテストケースと同じく消す。

**理由:** coder が「任意」のテストを書かなくなり、設計書に無い変更も認めるようになるので、その観点を工程9 が必ず拾うようにする。

---

## 4. 影響範囲

- 影響する工程: 7・8・9。工程10 の再検証（b-1）には、verifier と R4 の変更だけが効く。
- 後方互換性: なし。
- 新しく止まる所は、工程7 の Step A2 だけ（要求・約束を変えるしかない「未実施」があるとき）。それ以外の設計書に無い変更は、工程の完了の報告に一覧で出る。工程8 を再実行するたびに、残すと決めたファイルも一覧に出る。
- 設計書に無い変更があっても、静的検証は合格になりうる。人が一覧を見て CHD へ戻さないと、CHD とコードがずれたまま次の工程に進む。
- 「任意」のテストは、工程7 では書かれず、工程9 でテストケースになり、工程10 で実行される。工程7・8 の時点では、その観点のテストは動いていない（不具合が見つかるのが工程10 に遅れる）。
- 取り消しの危険: `revert` は人の変更も消しうる。人が選んだファイルだけを対象にし、必ず先に退避する。
- 残る弱点:
  - D・H・I（コード品質・セキュリティ・バグリスク）の判定は AI の意味判断なので、揺れは残る。
  - 照らせない repo と工程10 の再検証では、変更ファイルを今までどおり AI が集めるので、区分の揺れが残る。工程10 で見つけた「要確認」は、報告のファイルだけに残る。
  - coder が「要求が変わらない」と判断して直したものが、実は要求を変えている場合がある。verifier の B と、人が一覧を見ることで補う。
  - 設計書に無い変更の SP が後で CRS から消えても、CHD に戻していなければ、コードは自動では戻らない（戻す対象を CHD §4 の行から作るため）。一覧には出続けるので、人が取り消す。
  - 工程10 の後に `/xddp-08-verify` を実行すると、工程10 が足したテストも「要確認」に出る（工程は止まらない）。
- 範囲外: 規約の手順（CRS への「インタフェース変更内容」の記載）を守らせる仕組み。必要なら工程3・5 の側で扱う。

---

## 5. 確認項目

### 5.1. 実装のとき（0 トークン）

- [x] 4つの区分、名前の変更・削除、版管理に入っていないファイル、`base-commit.json` 無し、git でない repo（古い `SCOPE-` が消えること）
- [x] テストの見分け方: `tests/`・`Tests/`・`App.Tests/`・`foo_test.go`・`foo.spec.ts`・`FooTest.java` は当たり、`vendor/` の下・`latest.py`・`contest.py` は当たらない
- [x] `REPOS:` が git のルートの下のフォルダを指す構成、XDDP の成果物がリポジトリの中にある構成、`{repo}/…` と書かれた CHD のパス（もとからあるファイルと、この CR で足したファイルの両方）
- [x] CHD がインデックスと複数の内容ファイルに分かれた repo: どの内容ファイルに書かれたファイルも `in_design` になる
- [x] 名前を変えたファイル: 新旧のどちらかが CHD にあれば `in_design`。どちらも無く、片方だけがテストなら `extra`。`git add` していない・`git add` した・コミットした、のどれでも同じ区分になり、利用者のインデックスは変わらない。`revert` で元の名前に戻り、新しい名前は消える
- [x] CHD の無い repo: `base-commit.json` の有無の両方
- [x] コーディングメモの理由: 表に行がある・無い・節が無い・「なし」のとき。CHD にあるファイルの行（設計の誤り）で誤って `extra` にならない
- [x] `revert`: 退避してから戻る。同じファイルを2回取り消しても、1回目の退避が残る。もとのコミットに無いファイルは消える。退避に失敗したら戻さない。`extra`・`extra_test` でないファイルは拒む
- [x] 通しの回・`d24`・`d35` の写しで、`tests/test_alert_event.py` が `extra_test` になる（写しにリポジトリの履歴があるものだけ。`d24`・`d35` の終わりの写しで確認。通しの回は、変更が取り消された後の写ししか無く、対象外）
- [x] `review_context.py`・`xddp_vcs.py` の既存のテストが通る
- [x] `make test` が緑、`refcheck` errors=0。README・ADR と合う。特定ドメインへの偏りがない
- [x] `pending`: 「未実施」の行だけが出る。対応する SP が CRS に無い行は出ず、SP の記録が無い行は出る。`revert` の後、メモの行に「取り消し済み」が付き、ほかの行は変わらない
- [x] `crs_dropped_refs.py`: 対応確認項目が「—」のテストケースは、§4.1 の SP が全部消えたときだけ消える。既存のテストが通る
- [x] 工程9 に渡す引数: コーディングメモが無い repo・cross では渡さない。対応確認項目が「—」の行で、TSP の機械検査が誤りを出さない

### 5.2. 動作（トークンを使う。始める前にユーザーに確かめる）

Haiku で `/xddp-08-verify` を1回（`d24` の写し。notify-svc のコーディングメモに、コードに合わせた「設計の誤り」の行を1つ足し、CHD のその箇所をコードと違う内容にしておく）。次の3つを見る。
- notify-svc: `tests/test_alert_event.py` の変更が NG でなく「要確認」になり、報告の一覧に出る
- notify-svc: 足した「設計の誤り」の行の箇所が、NG でなく「要確認」になる
- cross: 規約の手順が NG にならず、F が「➖ 対象外」になる

見ないもの（実装の後も「動作は未確認」と書く）: coder が規則9 で直して理由を残すこと、Step A2 の問い、工程9 への引き継ぎ。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261228-verification-scope-rule-review.md](review/PLAN-20261228-verification-scope-rule-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2027-01-01 |
| 備考 | refcheck の warning 2件は、変更していない `invoke-reviewer.md` の既存のもの |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-02 / main / 2a9f15a（この作業をコミット済み）
- 未コミットのファイル（この作業の分だけ）: このプランの結果の追記だけ
- 終わったこと: 実装、5.1 の確認、`make test` 緑（refcheck errors=0）。レビューの #50・#51 は、承認前の本文（3.1 の `pending`、3.8 の `REVISE_SP_IDS`）に反映済みだった
- プランに無い小さな変更: verifier の `RULEBOOK_CONTEXT` の説明から「F」を外した（F は照合の結果を写すだけになったため）。「## Check CHD Scope」の Output に `PENDING_ITEMS` を足した（工程7 の Step C・工程8 の Step B で使うため）。「## Propagate CRS Changes」の TSP のレビューの参照資料にもコーディングメモを足した
- 動作の試験（5.2）: **3点とも合格**（2027-01-02、`d24v-2`。1回目の `d24v-1` は利用上限で検証の前に止まったので数えない）。ログは `~/xddp-eval/views-20261225/logs/d24v-2.jsonl`
- 不具合: 3点の外で見つかった。文書どうしの食い違いだけで、コードは正しいのに notify-svc・device-svc が NG になり、工程8 が差し戻しになった。直しは PLAN-20270102-verify-doc-mismatch
- 次にすること: 上の直しのプランの承認を待つ
- 未確認: coder が規則9 で直して理由を残すこと、Step A2 の問い、工程9 への引き継ぎ、smoke

---

## 今後の検討

- **工程10 の再検証（b-1）でも `chd_scope_check.py` を使う。** 工程10 が足した・直したテストの除外（TRS の「自動テストのコード」には、もとからあるテストを直した分は書かれない）と、設計書に無い変更が出たときの案内が要る。検討を始める目安: 工程10 の再検証で、同じ変更への判定が変わる例が出たとき。
