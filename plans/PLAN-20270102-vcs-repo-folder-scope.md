# PLAN-20270102-vcs-repo-folder-scope

作成日: 2027-01-02  
ステータス: **実装完了**

---

## 1. 背景・目的

### 1.1. 起きていること

`REPOS:` には、git リポジトリのルートより下のフォルダを書ける（例: 1つの git リポジトリに `svc/` と `other/` があり、
`repo-a: ./mono/svc` と書く）。このとき `VCS_TYPE: git` と明示すると、`xddp_vcs.py` は git の操作を行うが、
一部の操作が「repo のフォルダ」でなく「git リポジトリ全体」を相手にする。

| # | 起きること | 場所（2a9f15a の時点） | 確かめ方 |
|---|---|---|---|
| P1 | **`revert` が、隣のフォルダの未コミットの変更を消す**（`git reset --hard HEAD` はリポジトリ全体に効く）。戻せない | `xddp_vcs.py` `git_revert` | 使い捨てのリポジトリで再現した（`svc` を指定して `other/o` の変更が消えた） |
| P2 | `commit` が、隣のフォルダの変更・未追跡のファイルまでコミットする（`git add -A` はリポジトリ全体に効く） | `git_commit` | 再現した（`other/o`・`other/new` がコミットに入った） |
| P3 | `status` が、隣のフォルダだけの変更で `dirty` を返す（`--ignore-path` が無いときと、渡したパスがすべて repo のフォルダの外のとき）。工程7 の始めに `dirty` になると `base-commit.json` が書かれず、検証を飛ばす判定・レビューに渡す変更前のコード・消えた SP のコードの戻し先が使えない | `git_status` | `status` の結果は、どちらの場合も再現した。その先の影響はコードと手順を読んで確かめた |
| P4 | `changed-files`・`other-ref-files` が、git のルートから数えたパス（`svc/a.c`）を返す。docstring は「repo のルートからの相対パス」 | `git_changed_files`・`git_other_ref_files` | 再現した |
| P4a | P4 のため、`/xddp-01-req-assist` の一時的な変更の照合が誤る。台帳に書いた変更が「記録なし」になり、**片付け漏れ（済なのに変更が残る）が見つからない**。片付けていないものが「片付けたかもしれない」になる | `xddp_req_assist.py` `_compute_changes` | 再現した（1.2） |
| P4b | P4 のため、CHD のレビューに渡す変更前のコードで、変更前からあるファイルが `new`（変更前に無い）になる | `review_context.py` `base_source` | 再現した（`svc/tests_a.c` が `new`） |
| P5 | coder が変更前の内容を読むコマンド `git show {BASE_COMMIT}:{変更ファイル}` が失敗する（`:` の後のパスは git のルートから数える） | `xddp-coder-agent.md`「### Revert mode」 | git の動きを確かめた（`path 'svc/a' exists, but not 'a'`）。失敗を「変更前に無かった」と読むと、coder が変更前からあるファイルを消すおそれがある（手順は、変更前に無いファイルは消すと決めている）。coder を動かしては確かめていない |

`VCS_TYPE: auto`（既定）では起きない。`{repo}/.git` が無いので `none` になり、git の操作をしないため。
repo のフォルダが git のルートのとき（通常の構成）も起きない。

### 1.2. P4a の再現

`a.c` を台帳に「未」、`b.c` を「済」と書き、`a.c`・`b.c`・`c.c` を変更したまま `changes` を実行した。

| | 記録なし | 片付け漏れ | 片付けたかもしれない |
|---|---|---|---|
| 今 | `svc/a.c`・`svc/b.c`・`svc/c.c` | なし | `a.c` |
| 直した写し | `c.c` | `b.c` | なし |

### 1.3. 目的

`REPOS:` に書いたフォルダを「repo」とし、`xddp_vcs.py` が読む・変える・返す範囲をそのフォルダに揃える。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_vcs.py` | 修正 | P1〜P4。docstring も |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_vcs.py` | 修正 | 下のフォルダの repo のテストを足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_review_context.py` | 修正 | P4b のテスト |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/scripts/tests/test_xddp_req_assist.py` | 修正 | P4a のテスト |
| `ClaudeCode/.claude/skills/xddp-07-code/SKILL.md` | 修正 | `changed-files` のパスの説明（P4 に合わせる） |
| `ClaudeCode/.claude/agents/xddp-coder-agent.md` | 修正 | P5 |
| `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md` | 修正 | 自動コミットの範囲の説明 |
| `docs/adr/ADR-0011-vcs-abstraction.md` | 修正 | 決定を1つ足す（Decision 21） |
| `docs/adr/README.md` | 修正 | ADR-0011 の行の件数・要約 |
| `README.md` | 修正 | `xddp_vcs.py` の行に「範囲は repo のフォルダ」を足す |

`review_context.py`・`xddp_req_assist.py` は変えない（P4 を直せば正しくなる）。

---

## 3. 変更内容

### 3.1. `xddp_vcs.py`

**(a) 接頭辞を取る関数を切り出す**

`keep_patterns` の中の `rev-parse --show-prefix` を `_prefix(repo)` に切り出し、両方から使う。
戻り値は git のルートから repo までのパス（末尾は `/`。repo がルートなら空）。取れないときは `RuntimeError`。

**(b) `git_revert`（P1）**

- repo が git のルートのとき（接頭辞が空）: 今のまま `reset --hard HEAD`。
- 下のフォルダのとき、次の順に行う。`reset --hard` と同じ結果を、このフォルダに限って出す。
  1. インデックスにあって HEAD に無いファイルを控える（`ls-files -- .` と `ls-tree -r HEAD` の差）。
  2. `reset -q HEAD -- .` でインデックスを HEAD に戻す。
  3. 1. で控えたファイルを消す（既に無ければ飛ばす）。
  4. `restore --worktree -- .` でファイルを戻す。
  - 消すのは必ず戻す前に行う。後にすると、大文字・小文字を区別しないファイルシステムで `A.c` を `a.c` に変えていたときに、
    戻した `A.c` を消してしまう。ファイルとフォルダを置き換えていたときは、消す所でエラーになる（どちらも確かめた）。
  - HEAD にこのフォルダのファイルが無ければ 4. を、1. で控えたものも無ければ 2. も飛ばす（`.` に当たるものが無いと git がエラーを返すため）。
  - `restore --source=HEAD --staged --worktree -- .` の1回で済ませないのは、merge の途中で「自分の側で消し、相手の側で変えた」ファイルがあると
    `path '…' is unmerged` で失敗し、何も戻らないため（確かめた）。
- `clean -fd` は、もともと実行したフォルダの下だけに効く。変えない。

ルートのときも上の手順に揃えない理由: `reset --hard` は merge の途中の状態も取り消すが、上の手順は取り消さない。通常の構成の動きを変えないため、分ける。

**(c) `git_commit`（P2）**

下のフォルダのときだけ、`status --short`・`add -A`・`commit -m` に `-- .` を付ける。
`commit -- .` にするのは、利用者が隣のフォルダで `git add` しておいたものを、このコミットに入れないため（そのまま `git add` 済みで残る）。
merge の途中では、git が `commit -- .` を断る（`cannot do a partial commit during a merge`。確かめた）。そのときは今の失敗と同じく終了コード 1 と stderr を返す。

**(d) `git_status`（P3）**

`--ignore-path` の有無・場所に関わらず、いつも `-- .` を付ける（ルートなら結果は同じ）。

**(e) `git_changed_files`・`git_other_ref_files`（P4）**

| git のコマンド | 変更前 | 変更後 |
|---|---|---|
| `status --porcelain -z` | 返ったパスをそのまま使う | `_prefix(repo)` を先頭から外す（`status` に相対パスにする指定は無い） |
| `diff --name-only` | 指定なし | `--relative` を足す |
| `ls-files --others` | `--full-name` | `--full-name` を外す |
| `log --name-only` | 指定なし | `--relative` を足す |

**(f) docstring**

先頭に1文を足す:「repo は `--repo` のフォルダ。git のルートの下のフォルダでもよく、読む・変える・返すのはそのフォルダの下だけ（ブランチの作成・切替は git リポジトリ全体に効く）」。
`git_changes_with_renames` の「（`git_changed_files` と違い、…）」は消す（同じになるため）。

### 3.2. `xddp-07-code/SKILL.md`（Step B の `CHECK_KEY`）

**変更前:**
```
    （`git -C {REPOS_MAP[repo]} rev-parse --show-toplevel` のフォルダからの相対パス。絶対パスにして渡す）
```

**変更後:**
```
    （`{REPOS_MAP[repo]}` からの相対パス。絶対パスにして渡す）
```

### 3.3. `xddp-coder-agent.md`（P5）

**変更前:** `git -C {REPO_PATH} show {BASE_COMMIT}:{変更ファイル}`

**変更後:** `git -C {REPO_PATH} show {BASE_COMMIT}:./{変更ファイル}`

`./` を付けると、`-C` のフォルダから数える。repo がルートのときも同じ結果になる。

### 3.4. `xddp.config.md` テンプレート（「## 6. バージョン管理設定」の自動コミットの ℹ️）

次の1項を足す:

```
> ℹ️ `REPOS:` に git リポジトリのルートより下のフォルダを書き、`VCS_TYPE: git` にしたとき、状態の確認・
> 自動コミット・巻き戻しはそのフォルダの下だけに効きます。ブランチの作成・切替は git リポジトリ全体に効きます。
> この構成で `XDDP_DIR`・`DOCS_DIR` が `REPOS:` のフォルダの外にあるとき、CR の成果物は自動コミットに入りません。
> 人がコミットしてください。
```

すぐ上の ℹ️（「リポジトリ配下の全変更を取り込むため」）の「リポジトリ」は `REPOS:` のフォルダを指すと読めるよう、
「`REPOS:` のフォルダ配下の全変更を取り込むため、`XDDP_DIR`・`DOCS_DIR` をそのフォルダの中に置く構成では」に直す。

### 3.5. ADR-0011・README

- ADR-0011 に Decision 21「操作の範囲は `REPOS:` のフォルダに揃える」を足す。書くこと: P1 の理由（隣の変更を消すと戻せない）、
  ルートのときは `reset --hard` のままにする理由、ブランチだけは全体に効くこと、
  Decision 12 との関係（成果物がコミットに入るのは `REPOS:` のフォルダの中にあるときだけ）、`commit -- .` が部分コミットになること（4章）。
- `docs/adr/README.md` の ADR-0011 の行: 「dirtyゲート適用範囲 等、20件の決定」→「dirtyゲート適用範囲・操作の範囲を `REPOS:` のフォルダに揃えること 等、21件の決定」
- `README.md` の `xddp_vcs.py` の行: 「VCS 種別ごとの関数群＋ディスパッチ構成」の前に「読む・変える・返す範囲は `REPOS:` のフォルダの下だけ（ブランチの作成・切替は git リポジトリ全体）。」を足す

---

## 4. 影響範囲

- 影響する構成: `REPOS:` が git のルートより下のフォルダで、`VCS_TYPE: git` のときだけ。通常の構成では、git に渡す引数が `-- .`・`--relative` の分だけ変わるが、結果は同じ。
- 影響するスキル: `/xddp-01-req-assist`（照合）、`/xddp-07-code`・`/xddp-08-verify`・`/xddp-10-test-run`（コミット・巻き戻しの案内・検証を飛ばす判定）、`/xddp-close`・`/xddp-abort`（状態の確認）、CHD のレビュー、CRS から消えた SP のコードの戻し（共通プロシージャ「## Propagate CRS Changes」→ coder の Revert mode）。
- **`REPOS:` のフォルダの外にある CR の成果物が、自動コミットに入らなくなる。** 例: git のルートに `xddp/`・`baseline_docs/`・`svc/` が並び、`repo-a: ./svc` とする構成。
  今は `git add -A` が全体に効くため、工程7・工程10・`/xddp-close` のコミットに成果物も入る。直すと入らず、`status` も `clean` になるので、コミットしていないことの警告も出ない。人がコミットする（3.4 で案内する）。
- 工程7 の始めに、隣のフォルダの変更だけでは `dirty` にならず、`base-commit.json` が記録されるようになる。
- merge の途中の工程7・工程10 のコミットは、今は成功しうるが、直すと失敗して止まる。
- 2つの repo が同じ git リポジトリの別のフォルダのとき: 今は最初の repo のコミットに両方の変更が入る。直すと repo ごとに分かれる。
- 途中の CR: この構成で `/xddp-01-req-assist` の調査の開始時の記録（`baseline-changes.json`）を作っていた CR は、記録のパスの形が変わるため、開始前からの変更が「記録なし」に出る。工程7 の `CHECK_KEY` は絶対パスで作るので変わらない（repo のパスにシンボリックリンクがあるときだけ変わり、検証が1回やり直しになる）。後方互換は保証しない方針のため、移行の手当てはしない。

**残る弱点**

- ブランチの作成・切替は git リポジトリ全体に効く。git の仕組みのためで、避けられない。
- 下のフォルダの repo で merge の途中に `revert` すると、このフォルダのファイルは戻るが、merge の途中の状態は残る（隣のフォルダの merge の結果を消さないため）。両方が変えた衝突・相手の側が消した衝突・自分の側が消した衝突のどれでも、ファイルは戻ることを確かめた。
  戻した後にそのまま merge を完了すると、相手の側がこのフォルダで行った変更が、merge 済みの扱いのまま失われる。`git merge --abort` でやめてからやり直すこと（Decision 21 に書く）。
- `commit -- .` は部分コミットなので、整形の結果を `git add` する pre-commit フックがあると、コミットの後のインデックスが今と変わりうる（未確認）。
- `VCS_TYPE: auto` が、下のフォルダの repo を `none` と判定するのは変えない（検出の決まりを変えると、今 `none` で動いている構成で自動コミットが始まるため）。

**対象外（見つけたが、このプランでは扱わない）**

- `xddp-sync-design`・`xddp-feedback` の `git -C {WORKSPACE_ROOT} diff HEAD`（ワークスペースのルートで差分を取る）。別の問題で、この構成でどうなるかは確認していない。
- `xddp-fill-rulebook` の「ADR の調べ方」の `git -C {repo} log --all`。下のフォルダの repo でも隣のフォルダの履歴を返す。読むだけで、害は小さい。

---

## 5. 確認項目

### 5.1. 自動テスト（すべて 0 トークン）

repo が git のルートの下のフォルダのとき:

- [x] `revert --untracked`: 隣のフォルダの変更・`git add` 済みのファイル・未追跡のファイルが残る。このフォルダは、変更・`git add` しただけの新しいファイル・未追跡のファイルが無くなり、消したファイルが戻る
- [x] `revert --keep`: 指定した未追跡のファイルが残る
- [x] `revert`: 追跡ファイルの無いフォルダで終了コード 0
- [x] `revert`: merge の途中で、両方が変えた・相手の側が消した・自分の側が消した衝突のファイルが、どれも HEAD に戻る。隣のフォルダの merge の結果は残る
- [x] `revert`: 大文字・小文字だけの名前の変更、ファイルとフォルダの置き換え（両方の向き）を `git add` した後でも、HEAD の内容に戻る
- [x] `commit`: このフォルダの変更だけが入る。隣のフォルダで `git add` しておいたものは、コミットに入らず `git add` 済みのまま残る
- [x] `status`: 隣だけの変更で `clean`、このフォルダの変更で `dirty`。repo のフォルダの外の `--ignore-path` を付けたときも同じ
- [x] `changed-files`（`--since` の有無の両方）・`other-ref-files`: repo からのパス。日本語・空白のある名前、名前の変更、`--ignore-path` を含む
- [x] P4a: `changes` が 1.2 の「直した写し」の行のとおりになる
- [x] P4b: 変更前からあるファイルが `exported` になる

repo がルートのとき:

- [x] 今あるテストが、変更なしですべて通る（`revert` が merge の途中の状態を取り消すことのテストを1件足す）

全体:

- [x] `make test` が緑（refcheck の warning は今ある2件だけ）
- [x] 特定ドメインへの偏りがない

### 5.2. LLM を使う試験

行わない。変わる動きはスクリプトで決まり、上のテストで確かめられるため。P5 は git のコマンドの結果で確かめる。

### 5.3. 先に写しで試した結果

変更をスクリプトの写しに入れ、使い捨てのリポジトリと今あるテストで確かめた（2027-01-02。リポジトリの中は変えていない）。

- P1〜P3・P4・P4a・P4b: 直った。
- 今あるテスト: `test_xddp_vcs` 79件・`test_review_context` 24件・`test_chd_scope_check` 26件・`test_xddp_req_assist` 97件がすべて通った。
- 3.1 (b) の手順: 隣のフォルダが残ること、`git add` しただけのファイルが消えること、追跡ファイルの無いフォルダで終了コード 0、3種類の衝突（両方が変えた・相手の側が消した・自分の側が消した）で戻ること、大文字・小文字だけの名前の変更と、ファイルとフォルダの置き換えで戻ることを確かめた。
  この手順にした後に `test_xddp_vcs` 79件も通った。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20270102-vcs-repo-folder-scope-review.md](review/PLAN-20270102-vcs-repo-folder-scope-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2027-01-02 |
| 備考 | |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-02 / main / 2a9f15a
- 終わったこと: 承認、実装、`make test` と同じ中身のテストがすべて緑（refcheck errors=0、警告2件は前からのもの）、`setup.sh` で反映
- プランより足したこと: 巻き戻しで、途中のフォルダがシンボリックリンクに変わっていればリンク先を消さない・サブモジュールは残す（テストあり）
- コミット済み（2027-01-02）
- 未確認: coder の Revert mode を動かすこと、smoke
