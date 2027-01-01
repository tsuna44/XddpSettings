# PLAN-20270101-feedback-undesigned-files

作成日: 2027-01-01  
ステータス: **実装完了**（2027-01-02）

---

## 1. 背景・目的

実装中に設計の誤り・不足が分かって直したコードを、`/xddp-feedback {CR} code` の1回で CHD・CRS・TM へ戻せるようにする。

### 1.1. 前提

`PLAN-20261228-verification-scope-rule`（実装完了。2a9f15a、ADR-0060）の次のものを使う。
- `chd_scope_check.py`: CHD に無いファイルの変更を、工程7 を始める前のコミットと比べて見つける
- コーディングメモの「## 設計書に無い変更」: ファイル・種別・理由・対応する SP

### 1.2. 今の穴

`xddp-feedback/SKILL.md` と `xddp-chd-sync-agent.md` を読んで確かめた。動かしてはいない。

1. **CHD に載っていないファイルを戻せない。** どの CHD の §4 にも無いファイルは「設計外の変更である可能性があります」と示すだけで終わる（Step 1-code-b・1-code-e）。`xddp-chd-sync-agent` も、§4 に既にあるファイルだけを受け取る。
2. **コミットした後の変更を拾えない。** 差分を `git diff HEAD` で取る（Step 1-code-a）。工程7 が完了時に自動でコミットすると、差分は空になる。
3. **新しいファイルを拾えない。** `git diff HEAD` は、まだ `git add` していないファイルを出さない。

### 1.3. 範囲の決定（2027-01-01、人の決定）

- **範囲:** `/xddp-feedback code` だけを直す。`/xddp-sync-design` は変えない。
- **D1: 戻す対象**は、まだコミットしていない変更に、「CHD に無い」と出たファイルと、コーディングメモに「設計の誤り」か「設計の不足」と書かれたファイルを足したものとする（「設計の不足」は、AI レビューの指摘を受けて同日に人が足した。CHD にあるファイルの「設計の不足」の行が漏れるため）。工程7 を始める前からの全部の変更にはしない（CHD のほぼ全部が作り直しの対象になり、レビューの量が増えるため）。
- **D2: どの SP にも当たらない変更**（新しい要求に当たるもの）は、このコマンドでは足さない。先に CRS へ SP を足すよう案内する。
- **D3: 「戻さない」の答えを残す仕組み**は、このプランに入れない（「今後の検討」）。
- **D4: 名前を変えたファイル**を CHD へ戻す処理は、範囲に残す（AI レビューで外す案も示し、人が残すと決めた）。
- **D5: 差分の基点**（2027-01-02、人の決定）は、CHD に載っているファイルでも `base`（工程7 の始めのコミット）とし、範囲に残す。`base` からの差分が空なら HEAD から取る（3.2 (1)）。
- **D6: 工程7 の始めの状態に戻ったファイルの行を CHD から自動で除く処理**（2027-01-02、人の決定）は、このプランに入れない（「今後の検討」）。
- **D7: メモに「元 → 新」と書かれた名前の変更を1つの組として扱う処理**（2027-01-02、人の決定）は、範囲に残す。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/chd_scope_check.py` | 修正 | サブコマンド `assign`・`mark-synced` を足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_chd_scope_check.py` | 修正 | テスト |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | Step 1-code-a〜1-code-c・1-code-e、Step 8 |
| `ClaudeCode/.claude/agents/xddp-chd-sync-agent.md` | 修正 | §2・§3・§4 への追加を認める |
| `ClaudeCode/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md` | 修正 | §4 の注記に、名前だけを変えたファイルの書き方を足す |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/CHD.md` | 修正 | 同じ書き方を指摘しないようにする |
| `ClaudeCode/.claude/agents/xddp-coder-agent.md` | 修正 | コーディングメモの表に「CHD への反映」の列を足す |
| `ClaudeCode/.claude/agents/xddp-verifier-agent.md` | 修正 | CHD に戻した行を「設計と違ってよい理由」に数えない |
| `ClaudeCode/.claude/agents/xddp-test-writer-agent.md` | 修正 | CHD に戻した行の SP は、CHD に合わせて直す |
| `ClaudeCode/.claude/skills/xddp-rules/xddp.coding.rules.md` | 修正 | R4 の2行で、CHD に戻した行を除く |
| `ClaudeCode/.claude/skills/xddp-common/procedures/check-chd-scope.md` | 修正 | 「CHD に戻す」の案内を変える |
| `docs/adr/`（新規1件。番号は実装時の空き番号） | 追加 | D1〜D7 の判断 |
| `docs/adr/ADR-0060-undesigned-changes.md` | 修正 | D4 の「CHD への追記は手作業とする」に、新しい ADR で仕組みを作ったことを書き足す |
| `docs/adr/README.md` | 修正 | ADR の一覧に足す |
| `README.md` | 修正 | `/xddp-feedback` の説明、`xddp-chd-sync-agent` の説明、スクリプトの表 |

---

## 3. 変更内容

### 3.1. `chd_scope_check.py`

**変更前:** `check`・`revert` だけ。

**変更後:** 2つ足す。終了コードは `check` と同じ。

| サブコマンド | 引数 | すること |
|---|---|---|
| `assign` | `--cr-path --cr --repo`、`--sp {ファイル}={SP-ID}[,{SP-ID}…]`（任意・複数可） | 戻す候補のファイルごとに、戻す先の CHD の内容ファイルを決めて JSON を出す。`--sp` を付けると、候補かどうかに関わらず、そのファイルだけを、指定された SP で決める |
| `mark-synced` | `--cr-path --cr --repo`、`--file`（複数可） | コーディングメモの該当する行の「CHD への反映」に日付を書く（日付は `revert` と同じくスクリプトが入れる） |

**`assign` の候補:** `check` の `extra`・`extra_test` と、コーディングメモの種別に「設計の誤り」か「設計の不足」を含み、「CHD への反映」が空の行。種別に「未実施」か「取り消し済み」を含む行は除く（変更が無いため。今の `Memo.done_rows()` と同じ見分け方）。照らせるときは、`base` から変わっていないファイルも除く。1行に複数のファイルがあれば、ファイルごとの候補に分ける。ただし「元 → 新」と書かれた組は1つの候補（`file` が新、`old` が元、`change` は `renamed`）にし、`check` が新旧を別々に出したときも、この1つにまとめる。元の名前が今の作業ツリーにある組は、名前の変更と見なさず、別々のファイルとして扱う。新しい名前が今の作業ツリーに無い組（メモに書いた後に、さらに名前を変えた・消した）も、組として扱わない。その行の候補は、元の名前が同じ git の組があればその組、無ければ元の名前の削除とする。同じファイルの行が複数あれば、1つの候補にまとめる（SP は合わせる）。

**`assign` の JSON:** `{"known", "reason", "base", "renames", "items"}`。`base` は `base-commit.json` のコミット（無ければ null）。
`renames` は、`base` から今までに名前を変えたファイルの全部の組（`{"file", "old", "chds"}`。`file` が新しい名前。候補かどうかに関わらず出す）。メモに「元 → 新」と書かれた組も、git が名前の変更と見なさないとき・照らせないときを含めて、同じ形で入れる（元の名前が今の作業ツリーにある組と、新しい名前が今の作業ツリーに無い組と、種別に「未実施」か「取り消し済み」を含む行の組は除く。「CHD への反映」に日付のある行の組は入れる。反映した後に、元の名前を別の変更として尋ねないため）。`chds` は、名前を直す必要がある CHD の内容ファイル、つまり、その §4 に元の名前があり、同じ §4 に新しい名前が無いものの一覧。CHD の内容ファイルごとに見るので、一部の CHD だけを承認した後でも、残りの CHD が出る。`items` の各要素は次のとおり。

| キー | 内容 |
|---|---|
| `file`・`old` | 今の名前と、名前を変えたときの元の名前（変えていなければ null） |
| `change` | `added`・`modified`・`deleted`・`renamed`・`unknown`（照らせないとき） |
| `test`・`kind`・`reason`・`sps` | テストに当たるか。メモの種別・理由・SP（記録が無ければ null。`check` の `extra` と同じ） |
| `targets` | 戻す先。`{"chd", "sps", "missing_sps"}` の一覧。`sps` は、候補の SP のうち、その CHD の §4 にあるもの。`missing_sps` は、そのうち、§4 にこのファイル（元の名前を含む）の行が無いもの |
| `unresolved_sps` | どの CHD の §4 にも無い SP |

`base-commit.json` が無い等で照らせないときは、メモの行だけで候補を作り、`known: false` と理由を返す。

**`mark-synced`:** 書くのは、`assign` がメモから候補にする行だけ。1行に複数のファイルがあり、その一部だけを戻したときは、`revert` と同じく行を分け、戻したファイルの行にだけ日付を書く。「元 → 新」の組は分けず、どちらの名前を渡されても両方を戻したものとし、行を分けるときも `元 → 新` の形を残す。ただし、元の名前が今の作業ツリーにあり、`assign` が別々のファイルとして扱う行は、`mark-synced` でもファイルごとに分け、渡されたファイルの行にだけ日付を書く。メモ・節・該当する行が無いファイルは、何もせずに `skipped` に入れて成功とする（人が SP を指定したファイル等、メモに行が無いことは正常に起こるため）。表はあるのに「CHD への反映」の列が無いときは、メモを変えずに終了コード 1。

ファイルの状態（`change`）は、今の `check` が持たないので、工程7 の始めのコミットと作業ツリーの有無から決める。§4 のファイルと照らすときは、`check` と同じく `{repo}/…` と書かれたパスを直す。

**理由:** SP から CHD を決めるのは決定的処理なので、スクリプトで行う。CHD ごとに「足りない SP」まで決めておけば、既にある行に重ねて足すことがない。

### 3.2. `xddp-feedback/SKILL.md`

**(1) Step 1-code-a。変更前:** `git -C {WORKSPACE_ROOT} diff HEAD` の結果だけを使う。空なら、続行するかを尋ねる。

**変更後:** repo ごとに、次の2つを合わせて `CHANGED_FILES_MAP[{repo}]` とする。`renames` の組のうち、`chds` が空でなく、新しい名前がこの中にあるものを `RENAMED_MAP[{repo}]` とし、その元の名前も `CHANGED_FILES_MAP[{repo}]` に足す（§4 は元の名前で書かれているので、足さないとどの CHD にも当たらないため）。
- まだコミットしていない変更: `xddp_vcs.py changed-files --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --since HEAD --ignore-path {WORKSPACE_ROOT}/{XDDP_DIR} --ignore-path {WORKSPACE_ROOT}/{DOCS_DIR}` の `files`（`git add` していない新しいファイルを含む）
- `chd_scope_check.py assign` の候補（`ASSIGN_MAP[{repo}]` に残す）

`REPO_DIFF_MAP[{repo}]` は、`CHANGED_FILES_MAP[{repo}]` のファイルごとに `git -C {REPOS_MAP[{repo}]} diff --relative {基点} -- {ファイル}` で取る。
- 基点は、`assign` の `base` があれば `base`、無ければ HEAD とする。候補でないファイルも同じにする（HEAD からの差分だけを見て §4 の行を書き直すと、コミット済みの変更のシンボルが §4 から消えうるため）。対象のファイルは増えないので、D1 は変わらない
- `base` からの差分が空なら HEAD から取る（コミット済みの変更を元に戻した、この CR で足したファイルを消した等。差分が空のままだと、変更がエージェントに伝わらないため）
- `RENAMED_MAP` の組は、元の名前と新しい名前を1回の `diff` に並べて渡す
- 差分を取れないもの（`git add` していない新しいファイル、どちらの基点でも差分が空のもの、`VCS_TYPE: none` の repo、`diff` が失敗したもの）: 差分の代わりに「差分なし（全文を読む）」と書く

失敗したときは止めずに、得られたほうだけで続け、⚠️ で理由を示す（Step 8 の報告にも出す）。
- `assign` の終了コードが 0 でない: 「CHD に無いファイルを確かめられませんでした」
- `assign` が `known: false`: 「コーディングメモに書かれたファイルだけを候補にしました」（CHD の無い repo は、今の「CHDが見つかりません」の案内だけにする）
- `changed-files` の終了コードが 0 でない・`known: false`: 「コミットしていない変更を確かめられませんでした」

`AFFECTED_REPOS` は、`CHANGED_FILES_MAP[{repo}]` が空でない repo に絞る。全部空なら、今と同じく報告して止める。取得方法・空のときの動き・絞り込みを `xddp-sync-design` と「同一」とする注記は消す（違うものになるため）。「続行しますか？」の問いは無くす（コミット済みの変更は `assign` が拾い、空のまま続けても戻すものが無いため）。

**(2) Step 1-code-b。変更前:** §4 に無いファイルは、ファイル名が一致する候補か `UNMATCHED_FILES_MAP` に分ける。

**変更後:** §4 にあるファイルを `AFFECTED_CHD_FILES_MAP` に入れる処理は変えない。ただし `NORMALIZE` に「先頭の `{repo}/` を除いたファイルが変更ファイルの一覧にあれば、除いた値にする」を足す（まだコミットしていないだけの変更も、同じ理由で漏れうるため）。その後、`ASSIGN_MAP` の候補を `targets` ごとに見る。

| `missing_sps` | 扱い |
|---|---|
| 空 | §4 に行があるので、`{chd}` を `AFFECTED_CHD_FILES_MAP[{repo}]` に、ファイル（`RENAMED_MAP` にあるものは元の名前）を `CONFIRMED_PROBABLE_MAP[{repo}][{chd}]` に足す（`CHANGED_FILES` に入る）。今の突き合わせの結果によらず足す。スクリプトは `{repo}/…` と書かれたパスを直して照らすが、`NORMALIZE` にはその決まりが無く、漏れうるため |
| あり・テストでない | `ADDED_FILES_MAP[{repo}][{chd}]` に、ファイル・元の名前・`change`・`missing_sps`・理由を入れ、`{chd}` を `AFFECTED_CHD_FILES_MAP[{repo}]` に足す |
| あり・テスト | (3) で尋ねる |

`targets` が空の候補と、`unresolved_sps` がある候補は、(3) で尋ねる。ここで割り当てたファイルと (3) で尋ねるファイルと、`RENAMED_MAP` の新しい名前は、ファイル名が一致する候補・`UNMATCHED_FILES_MAP` には入れない（`RENAMED_MAP` の組は、元の名前が §4 に当たるので、尋ねずに行を直す）。`renames` の全部の組の元の名前も、§4 に無ければ入れない（`git add` していない名前の変更では、`changed-files` が元の名前も返す。新しい名前と同じ変更なので、別に尋ねると二重に足してしまう）。`assign` の候補でないファイルは、今の分け方のまま (3) で尋ねる。
repo を飛ばす条件・全体を止める条件は、`AFFECTED_CHD_FILES_MAP` と、(3) で尋ねるファイルがともに空のとき、とする。

**(3) Step 1-code-b2。変更前:** ファイル名が一致した候補だけを確かめる。

**変更後:** (2) で「尋ねる」としたファイル、ファイル名が一致した候補、`UNMATCHED_FILES_MAP` のファイルを、1つの表（repo・ファイル・理由・メモの SP・候補の CHD）にまとめて1回で尋ねる。尋ねるものが無ければ飛ばす。ファイルごとに次から選ぶ。
- 候補の CHD に含める（ファイル名が一致した候補だけ）: 今と同じく `CONFIRMED_PROBABLE_MAP` に入れる
- SP を指定する: `assign --sp` で戻す先を決め、(2) の表と同じに扱う（テストでも足す）
- 新しい要求に当たる: このコマンドでは足さない。最後の報告で、`03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、足す仕様を `⬜ 未対応` の行で足してから `/xddp-revise {CR} req` を実行する（未対応の行が無いと止まるため）。その SP の設計が CHD に入った後に、このコマンドをもう一度実行する、と案内する（D2）
- 戻さない: 最後の報告に一覧で残す（§4 に別の SP の行が既にあるファイルでは、その行は今と同じく更新される。足さないのは新しい SP の行だけであることを、問いの文に書く）

指定された SP が `unresolved_sps` に出たら、「{SP} はどの CHD の §4 にもありません」と伝え、そのファイルだけもう一度尋ねる（CRS にあって CHD に無い SP なら、先に `/xddp-06-design {CR}` で設計に入れるよう案内する）。
答えの後、`AFFECTED_CHD_FILES_MAP` が全 repo で空なら、選んだ結果の一覧と D2 の案内を示して止める（承認の問いと Step 2 以降には進まない）。

AI は、コードを読んで当たりそうな SP があれば根拠を添えて示す。決めるのは人とする。根拠を挙げられなければ示さない。

**(4) Step 1-code-c。変更前:** `FILE_CHANGED_SET` は「§4 にあるもの」と「人が確かめた候補」だけで、`FILE_DIFF` はそれに当たる差分だけを取り出す。

**変更後:** `FILE_CHANGED_SET` は変えない。`FILE_DIFF` は、`FILE_CHANGED_SET` と `ADDED_FILES_MAP[{repo}][{file}]` のファイル（名前を変えたものは、元と新しい名前の両方）の差分を取り出す。エージェントへの引数に次を足す。
- `ADDED_FILES: {ADDED_FILES_MAP[{repo}][{file}]}（空なら省略）`
- `RENAMED_FILES: {RENAMED_MAP[{repo}] のうち、chds に {file} がある組}（空なら省略）`

`CHANGE_SUMMARY` の自動生成は、`GIT_DIFF` の一覧の代わりに、`FILE_CHANGED_SET` と `ADDED_FILES` のファイルの一覧から作る（`GIT_DIFF` は無くなるため）。

**(5) Step 1-code-e。変更前:** 承認の表は repo・同期済みファイル・レビュー判定の3列。`UNMATCHED_FILES_MAP` のファイルを「設計外の変更である可能性があります」と示す。

**変更後:** 承認の表に、CHD ごとの「足したファイル」（SP を添える）の列を加える。警告は、(3) で「戻さない」「新しい要求に当たる」を選んだファイルの一覧に変える。
承認された後、`ASSIGN_MAP` の候補のうち、戻す先の CHD がすべて承認され、戻していない SP が残らず、エージェントが「足さなかった」と報告していないファイルに `mark-synced` を実行する。「戻していない SP」は、人が (3) で SP を指定したファイルではメモの SP でなく指定された SP で、それ以外ではメモの SP で見る（メモの SP で見ると、人が別の SP を指定して戻したファイルに日付が入らず、次の実行でも尋ねるため）。失敗したら ⚠️ で示して続ける（CHD への反映は終わっているため）。

**(6) Step 8。変更前:** `UNMATCHED_FILES_MAP` に該当ファイルがあれば併記する。

**変更後:** 次を併記する。
- CHD に足したファイル（CHD・SP）
- 「戻さない」を選んだファイル
- 「新しい要求に当たる」を選んだファイルと、D2 の案内
- エージェントが足さなかったファイルと理由
- (1) の ⚠️

**理由:** 戻す先がメモから決まるものは尋ねず、決まらないものだけを人が決める。CRS・TM への反映（Step 2〜7）は変えない。

### 3.3. `xddp-chd-sync-agent.md`

**(1) Inputs。変更前:** `CHANGED_FILES` は §4 にあるファイルだけ。`REPO_DIFF` は `CHANGED_FILES` の差分だけ。

**変更後:** `CHANGED_FILES` の説明の末尾に `Files without a row for an SP are passed in ADDED_FILES instead.` を足す。`REPO_DIFF` の説明を `git diff output, filtered to CHANGED_FILES and ADDED_FILES. 「差分なし（全文を読む）」 means that only the current file shows the change.` にする。次を足す。
```
- `ADDED_FILES` (optional): changed files that have no row in Section 4 for the SP-IDs given with them. Each entry has the file, its old name (only if renamed),
  the kind of change (added / modified / deleted / renamed / unknown), the SP-IDs and the recorded reason (may be empty).
  A file may also be in CHANGED_FILES when Section 4 lists it for another SP.
- `RENAMED_FILES` (optional): pairs of old and new names. CHANGED_FILES has the old name, which Section 4 still uses.
```

**(2) Process 2。変更前:** `Read each file in CHANGED_FILES in full.`

**変更後:** `Read each file in CHANGED_FILES and ADDED_FILES in full. For a deleted file, use REPO_DIFF instead. For a file in RENAMED_FILES, read the new name.`

**(3) Process 5。変更前:** `CHANGED_FILES` の行の更新だけをする。

**変更後:** 既存の箇条書きは変えず、次を足す。
```
   - For each entry of `ADDED_FILES`:
     - The SP-IDs must already be in this file's Section 4. Do not add an entry whose SP-ID is not there; report it.
     - Section 2: add a row if the file has none（変更種別 is 追加／変更／削除; for a renamed file, write 削除 for the old name and 追加 for the new name）. If it has one, add the SP-IDs to that row. Update 変更ファイル数 in Section 1.
     - Section 4: for each SP-ID, add one row per identifier actually added, changed or removed, in the notation of the template note. Use the new name for a renamed file.
       If no identifier changed (for example, only the file name changed), write `-` in 変更シンボル, 種別 and 変更の内容.
     - Section 3: describe the Before and After in that SP's section, with the recorded reason if there is one.
   - For each pair in `RENAMED_FILES`: replace the old name with the new name in its Section 4 rows, and re-derive those rows from the new file. Keep a row whose identifier still exists in the new file, even if REPO_DIFF shows no change to it. In Section 2, write 削除 for the old name and 追加 for the new name. Do not treat it as a deletion of the symbols.
```

**(4) Process 8。変更後:** 報告に `which ADDED_FILES were added, and which were not, with the reason` を足す。

扱う SP の範囲を変えない決まり（Process 1）は、そのまま残す。

**理由:** 足すのは「既にある SP を満たすために要ったファイル」だけにし、CHD の範囲が知らないうちに広がらないようにする。

**(5) §4 を `-` と書く行の例外**（CHD のレビューで 🟡 にならないようにする）

| ファイル | 変更前 | 変更後 |
|---|---|---|
| CHD のテンプレートの第4章の注記 | `-` は、変える要素が決まっていないときの書き方だけ | 箇条書き「未決が残るとき」の後に足す: `名前だけを変えたファイル（変えたシンボルが無い）: 変更ファイルに新しい名前を書き、「変更シンボル」「種別」「変更の内容」を - とする。第2章に元の名前を「削除」、新しい名前を「追加」で書く（未決ではないので、第8章には書かない）` |
| `reviewer-checklists/CHD.md` の項目7 | 「識別子を持たないファイル（文書・設定等）の行も指摘しない」 | 「識別子を持たないファイル（文書・設定等）の行と、第2章に元の名前の「削除」と新しい名前の「追加」がある、名前だけを変えたファイルの行も指摘しない」 |

### 3.4. `xddp-coder-agent.md`

**変更前:** `| ファイル | 種別 | 理由 | 対応する SP |`

**変更後:** `| ファイル | 種別 | 理由 | 対応する SP | CHD への反映 |`（coder は空にする。`/xddp-feedback code` が日付を書く。coder は、日付のある行を書き換えず、新しい変更は行を足す）

**理由:** CHD に既にあるファイルの行は、印が無いと、戻した後も毎回候補に出る。

### 3.5. `check-chd-scope.md`

**変更前:** CHD に手で足し、`/xddp-review {CR} design` と `/xddp-feedback {CR} design` を実行するよう案内する。

**変更後:**
> - CHD に戻す: `/xddp-feedback {CR} code` を実行する（CHD に足し、承認の後に CRS・TM へ反映する）

**理由:** 手で CHD に足す作業が要らなくなる。

### 3.6. 日付の入った行の読み方（`xddp-verifier-agent.md`・`xddp-test-writer-agent.md`・`xddp.coding.rules.md`）

| ファイル・場所 | 変更前 | 変更後 |
|---|---|---|
| verifier「Recorded design corrections」 | `Rows marked 未実施（人の判断が必要）or 取り消し済み are not corrections.` | `Rows marked 未実施（人の判断が必要）or 取り消し済み, and rows with a date in「CHD への反映」（already written back to the CHD）, are not corrections.` |
| test-writer「設計書の §7 に無い観点」の `REVISE_SP_IDS` の項目 | `CODING_MEMO` にその SP の行があれば、CHD ではなく、CRS の SP とその行に合わせる | `CODING_MEMO` に、その SP の行で「CHD への反映」が空のものがあれば、CHD ではなく、CRS の SP とその行に合わせる（括弧の理由は変えない） |
| コーディング規約 R4「設計との一致」 | `コーディングメモの「## 設計書に無い変更」に理由と SP がある違いは、CHD ではなく CRS の SP と合っていること。` | `コーディングメモの「## 設計書に無い変更」に理由と SP があり、「CHD への反映」が空の違いは、CHD ではなく CRS の SP と合っていること。`（前後の文は変えない） |
| コーディング規約 R4「設計書に無い変更の判定」 | `メモに理由と SP がある設計との違いは` | `メモに理由と SP があり、「CHD への反映」が空の設計との違いは` |

test-writer が、メモの行から変更した振る舞いを確かめるテストケースを作る決まりは、日付のある行にも今のまま効かせる（`xddp-chd-sync-agent` は CHD §7 に確認項目を足さないので、外すと観点が漏れるため）。

**理由:** CHD に戻した行は反映済みなので、CHD が正になる。規約は coder と verifier の両方が読むので、同じ決まりにそろえる。古い行を残したまま読むと、その後に CHD を直したとき、コードが追いついていなくても NG にならず、テストケースも古い行に合ってしまう。

---

## 4. 影響範囲

- 影響するスキル: `/xddp-feedback` の `code` だけ。`arch`・`design`・`test` は変えない。
- `xddp-chd-sync-agent` を呼ぶのは `/xddp-feedback` だけである。`ADDED_FILES`・`RENAMED_FILES` が無いときの動きは、今と同じ。ただし、渡す差分は、`base` があれば HEAD でなく `base` からになる（3.2 (1)）。
- メモの表に列が増えても、今の `check`・`revert` は動く（列を見出しの名前で読む。2027-01-02 に小さなリポジトリで確かめた）。
- 静的検証（工程7・8・10 の再検証）: CHD に戻した後は、その箇所のコードを CHD と照らすので、CHD と違えば NG になる。ただし、文書どうしが食い違う箇所は、今の決まり（verifier の「Document mismatches」）のとおり、コードが仕様を満たすかで判定する。
- cross の CHD は、今と同じく対象外。
- CHD のテンプレートとチェックリストの例外は、名前だけを変えたファイルの行にだけ効く。§4 を読むスクリプトは `-` を値なしとして扱う（`chd_regression.py` の `NO_VALUE`）。この行は、工程6 の Step A3 の報告（`NO_SYMBOL_NOTE`）に「変更シンボルが「-」の行」として出るが、工程は止まらず、直す必要も無い。
- 後方互換性: なし。
- 残る弱点:
  - 人が直してコミットした変更のうち、CHD に載っているファイルで、コーディングメモに「設計の誤り」「設計の不足」として書かれていないものは拾えない（D1 の限界）。コミットの前に実行すれば拾える。
  - `VCS_TYPE: none` の構成では、コーディングメモの行しか候補にならない。
  - `base-commit.json` が無い repo では、メモに「元 → 新」の記録が無い名前の変更を見分けられず、元の名前の削除と新しい名前の追加として扱う。
  - この CR で新しく作ったファイル（`base` に無いもの）の名前を変え、メモに「元 → 新」の記録が無いと、`renames` に組が出ない。新しい名前は CHD に無いファイルとして扱い、元の名前の §2・§4 の行は CHD に残りうる。元の名前は、静的検証で書く `SCOPE-{CR}-{repo}.md` の「設計書にあるのに変わっていないファイル」に出るので、人が CHD の行を直す。
  - 工程7 の始めの状態に戻ったファイル（変更を元に戻した、この CR で足したファイルを消した等）の §2・§4 の行は、CHD に残ることがある。承認のときに人が直す（D6）。
  - 「戻さない」「新しい要求に当たる」の答えは残らない。CHD に無いファイルのままなら、`/xddp-feedback {CR} code` のたびにまた尋ねる（D3）。

---

## 5. 確認項目

### 5.1. 実装のとき（0 トークン）

- [x] 実装を始める前に、3 の「変更前」を今のファイルともう一度照らす（2027-01-02 に照らして合っていた。ただし `check-chd-scope.md`・`xddp-verifier-agent.md`・`xddp-coder-agent.md`・`xddp.coding.rules.md`・`xddp_vcs.py` には、別の作業のコミットしていない変更があった）。違えばプランを直し、承認を取り直す
- [x] `assign`: SP が1つ・複数・無い・どの CHD にも無い。CHD が複数の内容ファイルに分かれた repo（SP が別々の CHD にあるとき、CHD ごとに SP が分かれる）。照らせないとき
- [x] `assign`: 「設計の誤り」「設計の不足」の行が候補に出て、`mark-synced` の後は出ない。「既存のテストの直し」「未実施（人の判断が必要）」の行と、「取り消し済み」が付いた行は、メモからは候補にならない
- [x] `assign`: §4 に同じ SP の行があれば `missing_sps` は空、別の SP の行だけならその SP が入る
- [x] `assign`: 足した・変えた・消した・名前を変えたファイル。`--sp` で指定した SP が CHD にある・無い
- [x] `assign`: `renames` に、名前を変えた組が出る（`git add` していない・した・コミットした、のどれでも）。`chds` に、元の名前だけが §4 にある CHD が入り、新しい名前も §4 にある CHD は入らない。同じファイルが2つの CHD にあり、片方だけ直した後は、残りの CHD だけが入る
- [x] `git add` していない名前の変更で、新旧とも CHD に無いときと、同期した後にもう一度実行したときに、元の名前を尋ねる手順になっていない（SKILL.md を読んで確かめる）
- [x] `REPO_DIFF_MAP` の差分が、候補でないファイルでも `base` から取る手順になっている。`base` が無い・`VCS_TYPE: none`・`diff` の失敗では「差分なし（全文を読む）」になり、止まらない（SKILL.md を読んで確かめる）
- [x] この CR で新しく作ったファイルの名前を変えてコミットしたとき、`check` の `not_changed` に元の名前が出る
- [x] CHD の §4 で、名前だけを変えたファイルの `-` の行が、`chd_regression.py`・`chd_cochange.py` の書式の誤りにならない
- [x] `assign`・`mark-synced`: メモの1行に複数のファイルがあるとき、候補がファイルごとに分かれ、一部だけを戻すと行が分かれて、残りのファイルは次も候補に出る
- [x] `assign`・`mark-synced`: メモに「元 → 新」と書かれた行は1つの候補になる。新しい名前だけを渡しても行は分かれずに日付が入り、次は候補に出ない。組と別のファイルが同じ行にあるときも、組は分かれない
- [x] `assign`: メモの「元 → 新」の組が、`base-commit.json` が無いとき・中身を大きく変えて git が名前の変更と見なさないときも `renames` に `chds` とともに出て、候補は1つになる。日付を入れた後も `renames` には出て、`chds` は空になる。元の名前のファイルが残っている組は出ない
- [x] `assign`: メモに `a → b` と書いた後に、`b` を `c` に変えたときは、`a → c` の組だけが出て候補は `c` の1つになる。`b` を消したときは、`a` の削除が候補になる。どちらも `b` は `renames` にも候補にも出ない
- [x] `mark-synced`: メモに「元 → 新」と書かれ、元のファイルも残っているとき、片方だけを渡すと行が分かれ、もう片方は次も候補に出る
- [x] `assign`: メモに行があっても、`base` から変わっていないファイルは候補にならない
- [x] コミット済みの変更を、コミットせずに元に戻した・この CR で足したファイルを消したとき、HEAD からの差分が渡る手順になっている（SKILL.md を読んで確かめる）
- [x] `assign`: CHD の §4 に `{repo}/…` と書かれたファイルも、行があると見る
- [x] `mark-synced`: 列が無いときはメモを壊さずに誤りを返す。該当する行・節・メモが無いときは `skipped` で成功する
- [x] `/xddp-feedback` の手順で、人がメモと違う SP を指定して戻したファイルにも `mark-synced` が実行される（SKILL.md を読んで確かめる）
- [x] 列を足したメモでも、`check`・`revert` のテストが通る
- [x] `make test` が緑、`refcheck` errors=0。README・ADR と合う。特定ドメインへの偏りがない

### 5.2. 動作（トークンを使う。始める前にユーザーに確かめる）

次の3つを入れた CR の写しで、`/xddp-feedback {CR} code` を1回。
- CHD に無いファイルを直し、SP と理由をメモに書いて、コミットしたもの
- `git add` していない新しいファイル（メモに記録なし）。問いには「SP を指定する」と答える
- CHD に載っているファイルの名前を変え、コミットしていないもの

次を見る。
- 2つ目だけを尋ねられる
- 1つ目と2つ目は、その SP の CHD の §2・§3・§4 に、行の重複なく足される
- 3つ目は、§4 の行が新しい名前になり、元からあったシンボルの行が残り、シンボルの削除とは書かれない
- 承認の後に TM に反映され、1つ目のメモの行に日付が入る

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20270101-feedback-undesigned-files-review.md](review/PLAN-20270101-feedback-undesigned-files-review.md)

最後のレビューで残った #25・#26 は、2027-01-02 に本文（3.2 (5)・3.6）へ反映した。同じ日に、実装済みの前提のプランのファイルと照らし直して、3.1・3.2 (2)・3.6 等を直した。これらを反映した後の本文を同じ日にもう一度 AI レビューし、出た #27〜#34 を 1.3・2・3.1・3.2 (1)・3.3・4・5・今後の検討 へ反映した。最後のレビューで残った #35・#36 は、3.1・5.1 へ反映した。この2件を反映した後の本文は、AI レビューをしていない。

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna |
| 承認日 | 2027-01-02 |
| 備考 | |

---

## 8. 作業状況

- 更新日時 / ブランチ: 2027-01-02 / main
- 終わったこと: 3 の全部。`make test` 緑（refcheck errors=0。warning 2件は `invoke-reviewer.md` の検査B で、この作業では変えていないファイル）
- 動作の試験（5.2）: **4点とも合格**（Haiku で1回・3ターン。`~/xddp-eval/views-20261225/` の `fbk1-1`〜`fbk1-3`、作業場所は `iso/fbk1`）。問いに notify-svc の変更が混ざらないよう、コマンドに `device-svc` を付けた。同期の後に `assign` をもう一度実行し、候補が0件になることも確かめた
- 次にすること: なし。`make smoke-full` は未実施（ユーザーが行う）
- 試験で見つかった、この範囲の外の問題（直していない）: `xddp-chd-sync-agent` は CHD §7 の確認項目を原則そのまま残すので、足したファイルについて古い記述が残る。試験では、§7 に「`event_bus.py` は変更しない」が残って §3・§4 と矛盾し、足した `source_types.py` の確認項目も無かった。AI レビューは2件とも 🔴 として示した
- 本文に無い補足: coder のメモの書き方に「名前を変えたファイルは `元 → 新` と書く」を足した（D7 の組は、この書き方が前提のため）。`git diff` に `--literal-pathspecs` を付けた（`[` 等を含むファイル名のため）。メモの組と git の組が同じ元の名前で食い違うときは、メモを優先する

---

## 今後の検討

- **`/xddp-sync-design` を廃止するか。** このプランの後に残る役割は、方式そのものが変わったときに DSN をコードに合わせることだけになる。検討を始める目安: このプランを実際の CR で使い、`/xddp-sync-design` の出番があるかが分かったとき。
- **「戻さない」の答えを残すか。** コーディングメモの「CHD への反映」の列に「戻さない（日付）」と書き、次から尋ねないようにする案がある（メモに行が無いファイルは行を足す）。検討を始める目安: 同じファイルについて、2回以上「戻さない」と答える例が出たとき。
- **工程7 の始めの状態に戻ったファイルの行を、CHD から自動で除くか。** SP の最後の行まで消えると、その SP をこのコマンドで戻せなくなるので、`-` の行を残して第8章に「実装が元に戻された」と書き、承認の前に警告する案がある。検討を始める目安: 元に戻した変更の行が CHD に残り、後の工程で困った例が出たとき。
