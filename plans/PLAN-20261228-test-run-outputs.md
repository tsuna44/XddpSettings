# PLAN-20261228-test-run-outputs

作成日: 2026-12-28  
ステータス: **実装完了**（5.2 に未確認の項目あり）

---

## 1. 背景・目的

工程10 の成果物が、実行のたびに違う形・違う場所にならないようにする。

### 1.1. 起きたこと（CR-2026-910・Haiku。TEST-VIEWPOINTS 5章の「観点の外（工程10）」「観点の外（工程10 の TM・確認用の資料）」）

写しの場所: `/Users/tsuna/xddp-eval/views-20261225/snaps/`（以下 `snaps/`）。TRS は `snaps/w-after-10/xddp/CR-2026-910/10_test-results/{repo}/` にある。

1. **自動テストの置き場所が3通りになった**（写し `snaps/w-after-10`）。
   - notify-svc: リポジトリの `tests/`（コミットされた）
   - cross: `10_test-results/cross/`
   - device-svc: リポジトリの外の一時フォルダ。後で同じテストを実行できない。TRS にも「消えうる」と書かれている（`device-svc/TRS-CR-2026-910-01.md:99`）
2. **TM のテストケース列で、どの TSP の TC か分からない。** device-svc の行に、別の TSP の TC も番号だけで並ぶ。同じ状態から始めたもう1回は、AI が `device-svc/TC-001` の形で書いた。
3. **CRS の確認用 Excel・HTML を、作り直す回と直さない回がある。**

### 1.2. 原因

| 件 | 原因 |
|---|---|
| 1 | `xddp-test-runner-agent.md:39` は「テストコードを書いて実行する」だけで、置き場所を決めていない |
| 2 | `xddp-10-test-run/SKILL.md:389` が、全 TSP の TC を repo 名なしで1つにまとめる。一方、TM を直すスクリプトは「TC はその行の repo のもの」とみなす（`crs_rewritten_refs.py:676`・`crs_dropped_refs.py:788`）。そのため、別の repo の TC が消える・同じ番号の TC と取り違える可能性がある（コードを読んだ結果で、起きたことは確認していない） |
| 3 | 工程10 は CRS を書き換えて版を上げるが（`SKILL.md:400`）、「## Regenerate CRS Excel」を呼ぶ手順が無い |

### 1.3. 範囲の決定（2026-12-31、人が決定）

| 件 | 決定 |
|---|---|
| D1: 自動テストの置き場所 | **(a) 対象のリポジトリの、既存のテストの置き場所**。cross だけは置けるリポジトリが無いので `{CR_PATH}/10_test-results/cross/tests/`。次の CR でも回帰テストに使え、コードと一緒に版が管理される。短所は、人のリポジトリに AI のテストが入ることと、未コミットのテストが NG の後の取り消しで消えること（後のほうは 3.6・3.7 で防ぐ）。選ばなかった案は (b) すべて `10_test-results/{repo}/tests/`（CR が終わると使われなくなる。CR フォルダをリポジトリの中に置く構成では、(b) でも取り消しで消える） |
| 置き場所の検査（`trs_human.py pending`） | **残す** |
| 工程6 の Step C'・`/xddp-feedback` での `sync` | **外す（後に回す）**。「今後の検討」に書く |
| TM の更新に失敗した後、Step C だけを再開する入口 | **外す（後に回す）**。「今後の検討」に書く |
| レビューで見つけた既存の問題3件（`xddp-06-design/SKILL.md:787` の説明の誤り、`xddp-feedback` と `xddp-06-design` の Step D で古い Excel が残る） | **このプランに入れて直す**（3.12〜3.14） |

---

## 2. 変更対象ファイル

`T` = `ClaudeCode/.claude/skills/xddp-10-test-run`、`S` = `ClaudeCode/.claude/skills/xddp-common`

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/agents/xddp-test-runner-agent.md` | 修正 | 置き場所の決まり（3.1）。行にはパスだけを書く（3.15） |
| `T/templates/10_test-results-template.md` | 修正 | §1 に「自動テストのコード」の行（3.2・3.15） |
| `T/scripts/trs_human.py` | 修正 | `pending` の `WARNINGS` に、置き場所の誤りを足す。引数 `--repo-path`（3.3）。パスの後ろの説明を見分ける（3.15） |
| `T/scripts/tm_tests.py` | 追加 | TSP §4.1 から、TM のテストケース列と CRS §3.1 のテスト列を書く（3.4） |
| `T/SKILL.md` | 修正 | Step C をスクリプトにし、Excel・HTML を作り直す（3.5）。Step A2 で `--repo-path` を渡す（3.3）。b-2 の取り消しの案内で `--keep` を渡す（3.7・3.15）。警告を必ず人に伝える（3.15） |
| `S/scripts/xddp_vcs.py` | 修正 | `revert` に `--keep`（3.6） |
| `S/scripts/crs_rewritten_refs.py` | 修正 | `keep_tcs` が `{repo}/TC-001` の形を読む（3.8） |
| `S/scripts/crs_dropped_refs.py` | 修正 | `_tm` が `{repo}/TC-001` の形を消す（3.9） |
| `ClaudeCode/.claude/skills/xddp-06-design/templates/06_tm-template.md` | 修正 | テストケース列の書き方の注記（3.10） |
| `ClaudeCode/.claude/skills/xddp-06-design/SKILL.md` | 修正 | テストケース列を更新する工程の説明を直す（3.12）。Step D で Excel・HTML を必ず作り直す（3.14） |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | Step 5 だけが CRS を変えたときも Excel・HTML を作り直す（3.13） |
| `T/scripts/tests/test_trs_human.py`、`S/scripts/tests/test_crs_rewritten_refs.py`・`test_crs_dropped_refs.py`・`test_xddp_vcs.py` | 修正 | 上の変更のテスト |
| `T/scripts/tests/test_tm_tests.py` | 追加 | `tm_tests.py` のテスト |
| `S/scripts/md_tables.py` | 修正 | docstring の呼び出し元の一覧に `xddp-10-test-run/scripts/tm_tests.py` を足す（動きは変えない） |
| `README.md`・`CLAUDE.md` | 修正 | 工程10 の説明・スクリプトの表・置き場所（3.11） |

---

## 3. 変更内容

### 3.1. `xddp-test-runner-agent.md`（Phase A の 1.）

**変更前:**
```
1. Write and run automated test code for all TCs marked ○ in TSP Section 3 (3.1〜3.5).
   - All test execution uses `REPO_PATH` as the working directory.
```

**変更後:**
```
1. Write and run automated test code for all TCs marked ○ in TSP Section 3 (3.1〜3.5).
   - All test execution uses `REPO_PATH` as the working directory.
   - テストコードは次の場所に置く。それ以外（一時フォルダ・リポジトリの外）には置かない。
     - `REPO_PATH` があるとき: 既存のテストと同じ場所・同じ名前の付け方。既存のテストが無ければ、テストフレームワークの標準の場所
     - `REPO_NAME: cross` のとき: `OUTPUT_FILE` と同じフォルダの `tests/`
   - CHD §2 の変更対象は工程7 の範囲。CHD がテストの置き場所を変更対象外としていても、工程10 で新しいテストのファイルを足すことは妨げない。
     既存のテストのファイルは、TSP が求めるときだけ変える。
   - `OUTPUT_FILE` と同じフォルダに前の実施回数の TRS があれば、その §1「自動テストのコード」のファイルを使い、
     足りない分・TSP が変わった分だけを直す。TSP から消えた TC のテストは、その行のファイルの中のものだけを消す。
   - AI が足したテストのファイル（前の実行で足して、今回も使ったものを含む）を、TRS §1 の「自動テストのコード」に書く。
     もとからあるテストのファイルは、直した場合も書かない。
```

**理由:** 置き場所の決まりが無いことが 1.2 の件1 の原因。device-svc で外に置かれたのは、CHD が `tests/` を変更対象外としていたため（`device-svc/TRS-CR-2026-910-01.md:99`）。場所も前の TRS も、今ある入力（`REPO_PATH`・`OUTPUT_FILE`）から決まるので、呼び出し元から新しい引数を渡さない。

### 3.2. `10_test-results-template.md`（§1 の表）

**変更前:**
```
| カバレッジ C1 | {N}%／未計測（{理由}） |
```

**変更後:**
```
| カバレッジ C1 | {N}%／未計測（{理由}） |
| 自動テストのコード | {リポジトリのルートからの相対パス。cross は CR フォルダから。複数なら `, ` で区切る}／なし（{理由}） |
```

**理由:** 人・検査（3.3）・次の実行・取り消しの案内（3.7）が、置いた場所を1か所で確かめられるようにする。

### 3.3. `trs_human.py`（`pending` の `WARNINGS`）と、呼び出し元

**変更前:** `pending --cr-path C --cr CR [--include-not-run]`。`WARNINGS` は、TSP が無い・TSP に TC が無い・§2 の表が無い 等だけ。

**変更後:** `pending --cr-path C --cr CR [--include-not-run] [--repo-path {repo}={path} ...]`。`--repo-path` が1つ以上あるときだけ、最新の実施回数の各 TRS の §1「自動テストのコード」を見て、次のとき `WARNINGS` に1件ずつ足す。終了コードは変えない。

| 行の値 | 扱い |
|---|---|
| `なし` で始まる値（`なし（{理由}）`。理由が無い `なし` も同じ） | 何も出さない |
| 行が無い・空・`{` を含む（テンプレートのまま） | 「自動テストのコードの置き場所が書かれていません」。§2 に、確認者が AI で結果が OK／NG の行があるときだけ出す |
| パス（`, ` 区切り。バッククォートは外す） | ファイルごとに、置いてよい場所の外（絶対パス・`..` を含む形も、解決した後の場所で見る）、またはファイルが無いときに出す。置いてよい場所は、repo は `--repo-path` の中、cross は `{CR_PATH}/10_test-results/cross/tests/` の中。`--repo-path` に無い repo は見ない |

`--repo-path` の値に `=` が無いときは、使用法エラー（終了コード 2）。docstring の Usage と `WARNINGS` の説明（`:7`・`:22`）も直す。

`T/SKILL.md` の Step A2 の 1. だけを変える（`WARNINGS` を人に伝えるのがここだけのため。Step -1 の 3.・Step B の未実施の一覧は変えない）:

**変更前:**
```
… trs_human.py pending --cr-path {CR_PATH} --cr {CR}`（`INCLUDE_NOT_RUN` なら `--include-not-run` を付ける）→ `PENDING`.
```

**変更後:**
```
… trs_human.py pending --cr-path {CR_PATH} --cr {CR} {AFFECTED_REPOS の各 repo について --repo-path "{repo}={REPOS_MAP[repo]}"}`（`INCLUDE_NOT_RUN` なら `--include-not-run` を付ける）→ `PENDING`.
```

`WARNINGS` は、今の手順のとおり ⚠️ で人に伝える。工程は止めない。

**理由:** 決まりが守られなかったときに人が気づけるようにする。

### 3.4. `tm_tests.py`（新規）

**変更前:** なし（Step C で LLM が手作業で書いていた）。

**変更後:** `tm_tests.py sync --cr-path C --cr CR --repos r1,r2[,cross] --today D`。標準ライブラリと `S/scripts/md_tables.py` だけを使う。

- 読む: 各 repo の `09_test-spec/{repo}/TSP-{CR}.md`（cross は `cross/TSP-{CR}-cross.md`）の §4.1。SP の行で ○ の付いた TC の列を取る。
- TM §1 のテストケース列: その SP の TC を、**すべて `{repo}/TC-001` の形**で `, ` 区切りで書く。並びは、行の repo → `--repos` の順のほかの repo（cross は最後）。同じ repo の中は §4.1 の列の順。TC が無ければ `-`。リポジトリが1つの CR でも同じ形にする（読む側を1通りにするため）。
- ○ の判定は、セルが `○` を含むこと（`crs_dropped_refs.py:654` と同じ）。
- CRS §3.1 のテスト列: どれかの TSP に TC があれば ✅、無ければ ⬜。
- TM・CRS は、それぞれ列の内容が変わったときだけ書き、`md_tables.add_history` で版数を 0.1 上げて変更履歴を1行足す。もう一度実行しても変わらない。変更履歴の文は、TM が `テストケース列を更新（TSP-{CR}より）`、CRS が `TM更新に伴い Section 3.1 のテスト列を更新`。
- 出力（stdout の JSON）: `{"ok", "tm_changed", "crs_changed", "uncovered": [CRS §3.1 の SP のうち、どの TSP にも TC の無いもの], "missing_tsp": [TSP の無い repo], "errors": [理由]}`
- 終了コード: 0 = 成功（TSP の無い repo は飛ばして `missing_tsp` に入れる）／1 = TM・CRS が無い、TSP が1つも無い、ある TSP に §4.1 の表が無い、TM・CRS に対象の表・列が無い（どれも、何も書かない）／2 = 使用法エラー

**理由:** 決まった処理なので、LLM の手作業をスクリプトに替え、実行ごとの形の違いを無くす。

### 3.5. `T/SKILL.md`（Step C）

**変更前:** `TC_MAP` = {} から CRS の変更履歴の追記までの手順（全 repo の TC を repo 名なしでまとめ、TM・CRS を LLM が書く）。CRS の Excel・HTML を作り直す手順は無い。

**変更後:**（「TM が無ければ skip」の行と、後ろの Progress Update・報告は残し、間を次に替える。後ろの Progress Update〔10c を ✅ 完了〕には `NEXT_COMMAND: /xddp-11-specs {CR}` を足す）
```
Let `TM_REPOS` = `AFFECTED_REPOS` をカンマ区切りにしたもの（`HAS_CROSS` なら `,cross` を足す）。
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-10-test-run/scripts/tm_tests.py sync --cr-path {CR_PATH} --cr {CR} --repos {TM_REPOS} --today {TODAY}` → `TM_SYNC`.
終了コードが 0 でなければ、TM・CRS を手作業で書かず、次を行って止める:
- Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 10c, STATE: ⏸ 中断, DETAIL_STEP: `Step C: TM の更新に失敗`, NEXT_COMMAND: `/xddp-10-test-run {CR}`
- `errors`（無ければ stderr）を示し、次を伝える:
  > ❌ TM と CRS のテスト列を更新できませんでした（TM・CRS は変えていません）。テストの結果は TRS に残っています。
  > 原因を直したら、このチャットで「工程10 の Step C をやり直して」と伝えてください。
  > `/xddp-10-test-run {CR}` を再実行した場合は、テストを最初からやり直します。

Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}, CR: {CR}
```
報告の ⚠️（TC の無い SP）の条件は `TM_SYNC.uncovered` が空でないこととし、その SP を並べる。

**理由:** Step B は、Step C より前に 10c を ✅ 完了・次のコマンドを `/xddp-11-specs` にしている（`SKILL.md:203-205`）ので、失敗したら戻す。やり直しが成功したら、次のコマンドを `/xddp-11-specs` に直す（`NEXT_COMMAND` は渡したときだけ書き換わるため）。Excel・HTML は、CRS が今回変わったかに関わらず作り直す。`sync` の後で止まったときも、再実行で新しくなる。

### 3.6. `xddp_vcs.py`（`revert`）

**変更前:** `revert --repo REPO [--vcs-type …] [--untracked]`。`--untracked` は、追跡されていないファイルを `git clean -fd` ですべて消す。

**変更後:** `revert --repo REPO [--vcs-type …] [--untracked] [--keep PATH ...]`

- `--keep` は、追跡されていないファイルのうち残すもの（repo のルートからの相対パス。1つの `--keep` に1つ書き、複数回指定できる）。`git clean` の dry-run と本番の両方に `-e` で渡す。`-e` の `/` で始まるパターンは、実行したフォルダでなく作業ツリーのルートから当たる。そのため `/` ＋ `git rev-parse --show-prefix` の値（`--repo` がルートなら空）＋パスの形にし、`.gitignore` の書式で特別な意味を持つ文字（`\`・`*`・`?`・`[`・`]`・行末の空白）はエスケープする。
- 絶対パスか、解決した後に repo の外になるパスは、何も戻さずに終了コード 2 と stderr。ファイルが無いパスは無視する。
- `--untracked` が無いときは、`--keep` は何もしない（追跡されていないファイルは、もともと消えない）。
- `--keep` が無いときの動きは、今と同じ。追跡されているファイルは、`--keep` に書いても `git reset --hard` で戻る。
- docstring の Usage も直す。

**理由:** 退避して戻す手順を足さずに、テストコードをその場に残せる。`git clean -fd -e /{パス}` が指定したファイルだけを残すことは、git 2.54.0 の一時リポジトリで確かめた（追跡されていないフォルダの中、空白・`[`・`]` を含むパスを含む）。作業ツリーの下のフォルダで実行すると、`--show-prefix` の値を付けないパターンでは消え、付けると残ることも確かめた（こちらは dry-run）。

### 3.7. `T/SKILL.md`（Step B の b-2 の取り消しの案内）

**変更前:**
```
  > - `{repo}`: `… xddp_vcs.py revert --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --untracked`
  > VCS_TYPE: none の場合はこの操作はスキップされます。
```

**変更後:**
```
  > - `{repo}`: `… xddp_vcs.py revert --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --untracked {その repo の TRS §1「自動テストのコード」の各ファイルについて --keep "{パス}"}`
  > `--keep` のファイル（工程10 で足した自動テスト）は、まだコミットしていなければ残ります。コミット済みのテストと、もとからあるテストに工程10 で加えた修正は、ほかのコードと同じく最後のコミットの内容に戻ります。
  > VCS_TYPE: none の場合はこの操作はスキップされます。
```
「自動テストのコード」の行が無い・値が `なし` で始まる repo は、`--keep` を付けない。

**理由:** 取り消したいのは、テスト実行役がコードに当てた修正。テストコードまで消えると、次の実行で前回のテストを使えない。

### 3.8. `crs_rewritten_refs.py`（`tm_sync` の `keep_tcs`・`_tsp_tcs`）

**変更前:** 行の repo の TSP（`TSP-{cr}.md`）にある TC だけを残す。`TC-\d+` に一致しない値（`{repo}/TC-001`）は常に残る。`repos` から cross を外している。

**変更後:**
- `{repo}/TC-001` は、付いている repo の TSP に TC があれば残し、無ければ外す。その repo の TSP が無ければ残す。
- repo 名の無い `TC-001`（この変更より前の TM）は、今と同じく行の repo のものとして扱う。
- `_tsp_tcs` は、repo が `cross` のとき `TSP-{cr}-cross.md` を見る。repo の TSP は `keep_tcs` が必要になったときに読む（`repos` に無い repo・cross も見るため）。`repos` から cross を外す処理は変えない。
- docstring の `tm-sync` の説明（`:68-70`。TC を外す条件）も、上の動きに合わせて直す。

**理由:** そのままでは、消えた TC が `{repo}/TC-001` の形で残り続ける。

### 3.9. `crs_dropped_refs.py`（`_tm`）

**変更前:** 行の repo の `deleted_tcs` だけを `remove_tc` で外す。`remove_tc` は repo 名を見ないので、`device-svc/TC-001` からは `TC-001` だけが外れて `device-svc/` が残り、別の repo の同じ番号の TC も外れる。

**変更後:** TM の列だけに使う関数 `remove_repo_tc(text, row_repo, deleted_tcs)` を足す。列の値を区切りで分け、repo 名の付いた項目はその repo の、repo 名の無い項目は行の repo の `deleted_tcs` にあるものを、項目ごと外す。`_tm` は、すべての repo（cross を含む）の `deleted_tcs` を渡す。`remove_tc` は変えない（TSP §4.2・§4.3 の repo 名の無い TC に使われている。`:724`）。

**理由:** 1.2 の件2 の取り違えを無くす。

### 3.10. `06_tm-template.md`（§1 の注記）

**変更前:**
```
> テストケース列は工程10c（テスト実行の後の TM 更新。`/xddp-10-test-run` の Step C）で記入する。
```

**変更後:**
```
> テストケース列は工程10c（テスト実行の後の TM 更新。`/xddp-10-test-run` の Step C）で記入する。  
> 書き方は `{リポジトリ}/TC-001`（リポジトリ間のテストは `cross/TC-001`）。複数なら `, ` で区切る。
```

**理由:** どの TSP の TC かを、人が読んで分かるようにする。

### 3.11. `README.md`・`CLAUDE.md`

**変更前:** テストコードの置き場所・`tm_tests.py`・`revert --keep` の記載が無い。

**変更後:**
- `README.md` の `/xddp-10-test-run` の行: 説明に「自動テストのコードは対象のリポジトリの既存のテストの置き場所に置く（cross は `10_test-results/cross/tests/`）。TM のテストケース列は `{repo}/TC-001` の形で書き、CRS の Excel・HTML を作り直す」を足す。
- `README.md` のスクリプトの表:
  - `trs_human.py` の行: `pending` の説明に「自動テストのコードの置き場所の誤り」を足す。
  - `xddp_vcs.py` の行: `revert` に「`--keep` で、追跡されていないファイルの一部を残せる」を足す。
  - 行を足す: `xddp-10-test-run/scripts/tm_tests.py` ／ TSP §4.1 から TM のテストケース列と CRS §3.1 のテスト列を書く（`sync`）／ `/xddp-10-test-run` Step C
- `CLAUDE.md`「スキル配下のファイル」の箇条書きに足す: 「工程10 の自動テストのコードは、対象のリポジトリの既存のテストの置き場所に置く。cross は `10_test-results/cross/tests/`」

**理由:** 文書をコードと合わせる（CLAUDE.md「実装後の関連ドキュメント更新」）。

### 3.12. `xddp-06-design/SKILL.md`（Step C' の `:787`）

**変更前:**
```
  テストケース列 → `-`（工程9完了後に更新）
```

**変更後:**
```
  テストケース列 → `-`（工程10c で更新。`/xddp-10-test-run` の Step C）
```

**理由:** 実際に更新するのは工程10c（`06_tm-template.md:15` の注記とも合わせる）。動きは変えない。

### 3.13. `xddp-feedback/SKILL.md`（Step 2・3・6・7・8）

**変更前:**
```
（Step 2 の空のときの分岐）Step 3・Step 4・Step 6・Step 7 をスキップし Step 5 へ直接進む
（Step 3 の全項目除外の分岐）Step 4・Step 6・Step 7 をスキップし Step 5 へ直接進む
（Step 6）Step 4 で CRS が更新された場合のみ、Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`,
（Step 7）Step 4 で CRS が更新された場合のみ実行する（Step 6 と同一のガード条件。Step 3 で全項目除外され
`FEEDBACK_ITEMS` が空になった場合はStep 4自体がスキップされるため、その場合はStep 6同様
Step 7も実行しない）。
（Step 2・Step 3 の案内。2か所）CHD→TM再生成・CRS Section 3.1 の更新のみ実行します
（Step 8）- 更新後の CRS バージョン（Step 4 が実行された場合のみ）
```

**変更後:**
```
（Step 2 の空のときの分岐）Step 3・Step 4・Step 7 をスキップし Step 5 へ直接進む（Step 6 は Step 5 の後に行う）
（Step 3 の全項目除外の分岐）Step 4・Step 7 をスキップし Step 5 へ直接進む（Step 6 は Step 5 の後に行う）
（Step 6）Step 4 または Step 5 で CRS が更新された場合に、Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`,
（Step 7）Step 4 で CRS が更新された場合のみ実行する（Step 3 で全項目除外され `FEEDBACK_ITEMS` が空になった場合は
Step 4 自体がスキップされるため、Step 7 も実行しない。Step 5 だけが CRS を更新した場合も実行しない）。
（Step 2・Step 3 の案内。2か所）CHD→TM再生成・CRS Section 3.1 の更新と、確認用の Excel・HTML の作り直しのみ実行します
（Step 8）- 更新後の CRS バージョン（Step 4 または Step 5 が実行された場合）
```

**理由:** Step 5 は CRS §3.1 を書き換えて版を上げるが（`xddp-06-design/SKILL.md:816-822`）、Step 4 を飛ばすと Excel・HTML が前の版のまま残る。1.1 の 3 と同じ種類の問題。Step 7 の AI レビューの条件は変えない（§3.1 の列の更新だけでは、レビューする文章が増えないため）。

### 3.14. `xddp-06-design/SKILL.md`（Step D）

**変更前:**
```
Run only if CRS was updated in Step C（`ENTRY_ACTION` が `start` でないときは必ず行う）.
```

**変更後:**
```
必ず行う（Step C で CRS が変わらなくても、Step C' が CRS Section 3.1 を書き換えて版を上げるため）.
```

**理由:** 3.13 と同じ問題。手順を読んだ結果で、実際に起きたことは確認していない。

---

### 3.15. 5.2 の実行で見つかった不具合（2027-01-01、人が修正を承認。AI レビューは受けていない）

(1) TRS の行に説明が付くと、実在するファイルを「ありません」と警告する:
- `xddp-test-runner-agent.md`（Phase A の 1.）: 「書くのはパスだけ。後ろに括弧書きなどの説明を付けない（スクリプトがパスとして読むため。説明が要るなら TRS §5 に書く）」を足す。
- `10_test-results-template.md`: 行の説明に「パスだけを書き、説明を付けない」を足す。
- `trs_human.py`: 名前のままではファイルが無く、括弧から後ろを除くとファイルがあるときは、「パスだけ（…）に直してください」と警告する（「ありません」とは言わない）。括弧の中の `, ` では区切らない。括弧を含む名前の実在するファイルは、今と同じく警告しない。
- `T/SKILL.md`（b-2 の取り消しの案内）: `--keep` にはパスだけを入れる（行のパスの後ろに説明が付いていれば除く）。

(2) `pending` の警告が人に伝わらない:
- `T/SKILL.md`（Step A2 の 1.）: `WARNINGS` の全件を、2. で尋ねるメッセージの先頭と、4. で止めるときの報告の先頭に必ず載せる。`ITEMS` が空のときは、この後の最初の報告の先頭に載せる。

**理由:** 5.2 の工程10 の実行結果（device-svc・notify-svc の TRS）。

---

## 4. 影響範囲

- 影響する工程: 10（10a・10c）、6b（Step D。Step C で CRS が変わらないときも Excel・HTML を作り直す）、CRS の変更の派生（「## Propagate CRS Changes」での TM の行の作り直し・TC の削除）。
- `/xddp-feedback {CR} design`・`code`: CRS に反映する項目が無いときも、Excel・HTML・未決の一覧を作り直す。`arch`・`test` の動きは今と同じ。
- `xddp_vcs.py revert` を案内するほかのスキル（`xddp-07-code`・`xddp-08-verify`・`xddp-abort`）は、`--keep` を渡さないので、今と同じ動き。
- 後方互換性:
  - repo 名の無い TC が書かれた TM は、工程10 の Step C か `tm_tests.py sync` で新しい形になる。それまでは、今と同じく行の repo の TC として扱う。
  - この変更より前の TRS には「自動テストのコード」の行が無いので、人の確認の再開（Step -1 の 3.）から続けると、Step A2 で ⚠️ が1回出る。工程は止まらない。
  - 前の実行で決まりの外に置かれたテストは、自動では動かさない。
- 残る弱点:
  - 既存のテストの置き場所を選ぶのは AI。間違えても、リポジトリの中であれば ⚠️ は出ない。
  - 足したテストは、次の自動コミット（設定 `VCS_COMMIT_ON_STEP`。既定は `7,10`）でコミットされる。工程10 で全 TC が合格したときのほか、NG の後に `/xddp-07-code` をやり直したときの工程7 のコミットにも入る（`git add -A`）。それまでの間に、工程7・8 の取り消しの案内（`xddp-07-code/SKILL.md:399`・`xddp-08-verify/SKILL.md:236`）をそのまま実行すると消える。消えたときは、次の工程10 で TSP から書き直す。
  - NG の後に設計を直すと、残したテストが新しいコードと合わなくなることがある。そのため、工程7・8 の静的検証（設定した lint・ビルド・型検査）が、テストの側の誤りで NG になりうる。テストは次の工程10 で TSP に合わせて直すので、先に進めないときは、人がそのテストを外すか直す。
  - 足したテストは CHD に無いので、`/xddp-feedback {CR} code` が「設計外の変更である可能性があります」に挙げることがある（`xddp-feedback/SKILL.md:289`）。知らせるだけで、止まらない。
  - CR フォルダをリポジトリの中に置く構成（`XDDP_DIR: repo-A/xddp` 等）では、未コミットの TRS・cross のテストが取り消しで消える（TRS は今もある問題）。
- 範囲外:
  - カバレッジの測り方、テストの粒度。

---

## 5. 確認項目

### 5.1. 実装のとき（0 トークン）

`tm_tests.py sync`:
- [x] `snaps/w-after-10` のコピーで実行: 全 TC に repo 名が付き、件数が TSP §4.1 の ○ と合う。2回目は何も変わらず、版も上がらない
- [x] TSP の無い repo は `missing_tsp` に入る。cross の無い CR、repo が1つの CR、○ の無い SP（TM は `-`、CRS は ⬜、`uncovered` に入る）
- [x] TM が無い・TSP が1つも無い・§4.1 が無い: 終了コード 1 で、TM・CRS が変わらない
- [x] TM と CRS で SP がそろっていないとき、`uncovered` は CRS §3.1 の SP で数える

読む側:
- [x] `tm-sync`: `{repo}/TC-001` と `cross/TC-001` は、それぞれの TSP に TC があれば残り、無ければ外れる。`--repos` に無い repo の TC も同じ。repo 名の無い TC は今と同じ動き
- [x] 消えた SP の派生: 同じ番号の TC が2つの repo にあっても、片方だけが repo 名ごと外れる。cross の TC を消すと `cross/TC-…` だけが外れる。TSP §4.2・§4.3 の結果は今と同じ

`trs_human.py pending`:
- [x] repo の正しい場所（1つ・複数）、cross の `10_test-results/cross/tests/`、`なし（理由）`、理由の無い `なし` は出ない。外の一時フォルダ・`..` で外に出るパス・cross の `tests/` の外・ファイルが無い・行が無い・テンプレートのままは出る。全 TC が人の確認待ちの TRS で行が無いときは出ない
- [x] （3.15）パスの後ろに説明が付いた行: 全角・半角の括弧、バッククォート、説明の中の `, `、複数のパスで、「パスだけに直してください」が1件ずつ出る。括弧を含む名前の実在するファイルには出ない。ファイルが無い・場所の外は、説明が付いていても元の警告が出る
- [x] （3.15）5.2 の実行で作られた TRS（device-svc・notify-svc）で、「ありません」の代わりに「パスだけ（tests/test_source_type.py）に直してください」が出る。cross には何も出ない
- [x] `--repo-path` が無いときは、今と同じ結果。`=` の無い値は終了コード 2

`xddp_vcs.py revert`:
- [x] `--untracked --keep`: 指定したファイルだけが残り、ほかの追跡されていないファイルは消え、追跡されているファイルは戻る。追跡されていないフォルダの中・空白・`[` を含むパス・同じ名前の別のフォルダのファイル（消える）も見る
- [x] `--repo` に作業ツリーの下のフォルダを渡しても（`--vcs-type git`）、`--keep` のファイルが残る
- [x] repo の外のパスは終了コード 2 で、何も戻さない。`--keep` が無いときは今と同じ

全体:
- [x] Step C の後に Excel・HTML・未決の一覧が新しくなる（Step C のコマンドを、写しのコピーで順に実行して確かめる）
- [x] `sync` が失敗したとき: 進捗の更新のコマンドで 10c が ⏸ 中断になり、次のコマンドが `/xddp-10-test-run` になる。やり直しが成功した後は、10c が ✅ 完了、次のコマンドが `/xddp-11-specs` になる
- [x] `/xddp-feedback` の手順を読み通す: design・code で項目が無い・全項目除外のとき、Step 5 → Step 6 と進み、Step 7 は行わない。案内の文と Step 8 の CRS の版の報告も、この動きに合う。arch・test は今と同じところで終わる
- [x] `xddp-06-design` の手順を読み通す: Step C で反映する項目が無いときも、Step C' → Step D と進んで Excel・HTML を作り直す
- [x] `make test` が緑、`refcheck` errors=0。README と合う
- [x] 特定ドメインへの偏りがない（置き場所を特定の言語・フレームワークに決めていない）

### 5.2. 動作（トークンを使う。始める前にユーザーに確かめる）

- [ ] `make smoke-full PHASE=10` と `PHASE=06`（CLAUDE.md「ツール修正後のハーネス実行」）→ **未実施。人がスキップと決めた（2026-12-31）**。認証用の環境変数が無く、起動しなかった
- [ ] `/xddp-feedback {CR} design` を、反映する項目の無い写しのコピーで1回: Excel・HTML が CRS の新しい版になる（`smoke-full` は工程の番号で動かすので、`/xddp-feedback` は対象にならない） → **未実施**（2026-12-31。工程10 の1回だけを行うと人が決めた）
- [x] Haiku で工程10 を1回（`snaps/w-after-9` のコピーから）: 3つのテストの置き場所・TRS の行が決まりどおり（CHD が `tests/` を変更対象外としている device-svc を含む） → **1回目は TRS の行が不合格（2026-12-31）。3.15 で直した後の2回目で合格（2027-01-01）**
  - 1回目（2026-12-31）:
    - 実行の仕方: 写しのコピーに新しい版の `.claude/` を置き、`--setting-sources project` で実行した（`~/.claude/` は変えていない）。始めに、工程9 の未解決の 🔴 について続行するかを聞かれて止まったので、「続行」と答えた。人の確認待ち3件（TC-007・TC-903・TC-904）で 10a が `⏸ 中断` になったところで終えた。10b・10c は動いていない
    - 置き場所（合格）: device-svc・notify-svc は `tests/test_source_type.py`、cross は `10_test-results/cross/tests/test_cross_source_type.py`。両 repo とも、増えたのはこの1ファイルだけで、既存のファイルは変わっていない
    - TRS の行（不合格）: 3件とも行はあり、場所も合っている。cross はパスだけ。device-svc・notify-svc はパスの後ろに `（AI 追加。…）` などの説明が付いた。このため `trs_human.py pending` が、実在するファイルを「自動テストのコードのファイルがありません」と2件警告した
    - 警告の伝達（決まりどおりでない）: `pending` の結果に警告が出ていたのに、最後の報告で人に伝えていない（Step A2 の 1. は ⚠️ で伝える決まり）
  - 2回目（2027-01-01。3.15 の修正後。同じ写しから作った新しいコピーで、実行の仕方は1回目と同じ。続行の確認では止まらず、人の確認待ち3件で 10a が `⏸ 中断` になったところで終えた。NG は 0 件で、10b・10c は動いていない）:
    - 置き場所（合格）: device-svc は `tests/test_source_type_payload.py`・`test_source_type_paths.py`・`test_source_type_regression.py`、notify-svc は `tests/test_source_type.py`、cross は `10_test-results/cross/tests/test_cross_source_type_integration.py`。両 repo の既存のファイルは変わっていない
    - TRS の行（合格）: 3件ともパスだけで、実際に足したファイルと一致する。`pending` の警告は 0 件
    - 警告の伝達（**確かめられなかった**）: 警告が出なかったので、3.15 の (2) に AI が従うかは見られていない
- [ ] 上の結果に NG を1件作り、b-2 の取り消しコマンドを実行してから工程10 を再実行: 案内に `--keep` が付き、テストコードが残り、前回のテストコードが使われる → **未実施**（2026-12-31。同上）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261228-test-run-outputs-review.md](review/PLAN-20261228-test-run-outputs-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2026-12-31 |
| 備考 | チャットで承認（この表とステータスは AI が記録） |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-01 / test-run-outputs（main の 1e75c47 から作成） / このプランを含むコミット
- 未コミットのファイル（この作業の分だけ）: なし
- 終わったこと: 2 の表の実装、5.2 の Haiku での工程10 の1回（置き場所は合格、TRS の行は不合格）、見つかった不具合2件の修正（3.15）、修正後の Haiku での2回目（置き場所・TRS の行とも合格）、修正後の 5.1 の確認（全 unittest 14組が成功、`make test` は rc=0、refcheck errors=0。警告2件は前からある invoke-reviewer.md のもの）
- 次にすること: main への取り込みと、`setup.sh` での `~/.claude/` への反映（どちらも人の指示を待つ）
- 不具合: 分かっているものは無い。`pending` の警告が人に伝わるか（3.15 の (2)）は、2回目で警告が出なかったため確かめていない
- 決まったこと / 人の判断待ち: `make smoke-full` はスキップ、Haiku での工程10 は修正の前後に1回ずつ、5.2 の未実施の項目（`make smoke-full`・`/xddp-feedback` の1回・NG を作っての再実行）と警告の伝達の未確認を残して「実装完了」にする（2027-01-01。いずれも人が決定）

---

## 今後の検討

### TM を作り直したときに、テストケース列を保つ

- 内容: 工程6 の Step C'（`/xddp-feedback` も使う）は、TM を作り直すとテストケース列を `-` に戻す。作り直した後に `tm_tests.py sync` を実行して、列を書き戻す。
- 外した理由: 1.1 の3件に対応しない。工程10 をやり直せば列は書き直される。そのまま足すと、テストを実行していない SP のテスト列が ✅ になり、`/xddp-feedback` で repo を絞ったときに、ほかの repo の TC が落ちる。
- 検討を始める目安: 設計の修正の後に工程10 をやり直さず、TM のテストケース列が `-` のまま次へ進んだ実例が出たとき。
- 検討するときに決めること: `--repos` には常に全 repo と cross を渡す。CRS のテスト列は、工程10 が終わっているときだけ書く。

### TM の更新に失敗した後、Step C だけを再開する

- 内容: `/xddp-10-test-run` の再実行で、10c が `⏸ 中断`（`Step C: TM の更新に失敗`）なら、テストをやり直さずに Step C から続ける。
- 外した理由: 必要になった実例が無い。失敗したときは、同じチャットで Step C のやり直しを頼めば足りる。
- 検討を始める目安: TM の更新に失敗し、別のチャットで続ける必要が出た実例が出たとき。
