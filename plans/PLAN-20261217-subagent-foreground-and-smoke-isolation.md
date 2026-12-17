# PLAN-20261217-subagent-foreground-and-smoke-isolation

作成日: 2026-12-17  
ステータス: **実装完了**

---

## 1. 背景・目的

2026-12-17 の `make smoke-full PHASE=04`（single）は、工程4a の Step A（Discovery）の途中で終わった。funcmap が無いので ID の追跡が strict の違反になり、
工程4 のゴールデンを作れない（PLAN-20261213-smoke-pad-check の 3.7 が進まない）。
調べると、smoke の入力が本番の利用者の環境と違う問題も見つかった。人が 2026-12-17 に、これらを1つのプランで直すと決めた。

### 1.1 確かめた事実（2026-12-17・`tools/harness/.debug-runs/` に残った記録）

**サブエージェントの非同期の起動（問題B1）:**
- phase04-single（CLI 2.1.325）の親セッション（`.debug-runs/phase04-single/home/.claude/projects/*/e19c97f1-….jsonl`）は、`xddp-specout-prelim-agent`（06:10:36）と
  `xddp-specout-agent`（06:23:04）を `Agent` で起動した。どちらも `run_in_background` を指定しておらず、結果は「Async agent launched successfully」だった。
- 1つ目の起動の後、親は「完了を待っています。」と書いてターンを終えた（06:11:46）。06:21:03 に完了の通知（task-notification）が届き、親は続きを進めた。
- 2つ目の起動の後も、親は「完了を待っています」と書いてターンを終えた（06:24:12・`end_turn`）。サブエージェントは 06:32:49 に `seed-candidates.md` を書き、06:34:12 に
  「[Request interrupted by user]」で止まった（`subagents/agent-ad737528cc34db560.jsonl`）。親には通知が届かず、`claude -p` はそこで終わった。
- 人は止めていない（2026-12-17 に人に確かめた）。`smoke_full.py` の `_run_claude` の `subprocess.run` はタイムアウトを持たない（`tools/harness/smoke_full.py` 638行）。
  何が止めたのか（CLI が親の終了の後にバックグラウンドのタスクを止めたのか等）は確認できていない。
- `.debug-runs/` に残る15件の smoke の親の記録（`claude -p`）で、`Agent` の指定と結果を数えた:
  - `run_in_background: false` を付けた実行（phase04-single-quick〔2.1.325〕・phase09-single・phase10-single〔2.1.232〕）は、「Async agent launched」が 0 件。
  - 何も付けていない実行は、phase02/03/04/05/06/07/11-single・phase06-multi で非同期になっていた（phase04-multi・phase09-multi・phaseClose-single は 0 件）。
  - phase05-multi は `run_in_background: true` を8回付けていた。
  - 非同期でも、旧 CLI 2.1.232 の実行は通知で最後まで進んでいた。
- このプランを作っている VS Code の拡張機能のセッション（対話の利用）では、`Agent` を `run_in_background: false` で起動しても結果は「Async agent launched」だった
  （`/xddp-plan-review` の reviewer の起動。毎回）。完了の通知で親は続きを進められた。`run_in_background: false` が同期になるかは実行環境によって違う。
- XDDP のスキル・エージェント・共通プロシージャ（`ClaudeCode/.claude/`）には `run_in_background` の指定がどこにも無い（grep で確かめた）。
- CLI 2.1.325 の実行ファイルの中に `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` という環境変数名がある（`strings` で確かめた）。`Agent` の起動に効くか、Agent 以外のどのタスクに効くかは確認していない。

**smoke に開発用・個人用の CLAUDE.md が読み込まれる（問題B2）:**
- 隔離ワークスペースの既定の置き場所は `REPO_ROOT / "tools" / "harness" / ".debug-runs"`（`smoke_full.py` 115行 `DEBUG_RUNS_ROOT`）で、このリポジトリの中にある。
- phase04-single・phase04-single-quick の親の記録のどちらにも、「Contents of /Users/tsuna/Documents/src/git-work/XddpSettings/CLAUDE.md」と
  「Contents of /Users/tsuna/.claude/CLAUDE.md」が入っている。git status（「Recent commits: 274c45b …」）も入っている。
- 隔離 HOME（`.debug-runs/{seed}/home/.claude/`）に CLAUDE.md は無い。本物の `~/.claude/skills/` にだけあるスキル（`spike-conflict-skill`）は smoke の記録に出てこないので、
  skills は隔離 HOME から読まれている。`~/.claude/CLAUDE.md` は、cwd の祖先の `/Users/tsuna` の `.claude/CLAUDE.md` として読まれていると考えられる（CLI の仕組みは確認していない）。
- 本番の利用者のワークスペースでは起きない入力で、トークンも余分に使う。この影響は PLAN-20261107-claude-md-slim のレビュー（`plans/review/PLAN-20261107-claude-md-slim-review.md` の #3）でも挙がっていた。

**母体の VCS の経路が本番と違う（問題B3）:**
- single の seed の母体はステージ時に `{temp}/multi/svc-*` へ写される（`smoke_full.py` 782行 `stage_workspace`・`_copy_multi_motherbase`）。`test-fixtures/scratch-workspace-min/multi/svc-a/` に `.git` は無い。
- `xddp_vcs.py` の `git_detect` は `{repo}/.git` があるかだけを見る（`ClaudeCode/.claude/skills/xddp-common/scripts/xddp_vcs.py` 65〜67行）。seed は `VCS_TYPE` を指定せず既定の `auto` なので、
  今の smoke では母体の VCS は `none` になり、工程7・8・10・close の VCS の操作（ブランチ・コミット・`revert`・`status`）は飛ばされている。本番の母体は git のリポジトリで、経路が違う。
- 工程4 の `specout_bfs.py` の `_git_listed_files`（`ClaudeCode/.claude/skills/xddp-04-specout/scripts/specout_bfs.py` 1517行）は `git -C {母体} ls-files` を使う。
  今の配置では母体が XddpSettings の作業ツリーの中にあるので、XddpSettings の git の追跡の状態でファイルの一覧が決まっている。
- 2026-12-17 の時点で、XddpSettings に smoke が作ったと分かるブランチ・コミットは見つからなかった（`git branch -a`、`git log --all` を CR 番号で grep）。

### 1.2 目的

- スキルがサブエージェントを起動するとき、返答を待つ起動を求めるようにする。`claude -p`（smoke・無人の実行）では、これで同期になる（1.1 の記録）。
  対話の利用で実行環境が非同期にした場合は、完了の通知で親が続きを進める（今のまま）。
- smoke でも、非同期の起動で手順が切れないよう実行環境で止める（B1）。
- smoke の入力を本番の利用者の環境に近づける（B2: 開発用・個人用の CLAUDE.md と git status を読ませない。B3: 母体を独立した git のリポジトリにする）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | 冒頭に、サブエージェントを `run_in_background: false` で起動する規則の節 `## Agent Launch` を足す（3.1） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/invoke-reviewer.md` | 修正 | reviewer の起動に `run_in_background: false` を書く（3.2） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/ripple-wave-loop.md` | 修正 | b-1 の「起動のタイミングを2〜3秒ずらす」の代わりの手を消す（3.8） |
| `tools/harness/smoke_full.py` | 修正 | 隔離ワークスペースの置き場所を決める関数と、祖先の CLAUDE.md の検査（3.3.1）。写した母体を git のリポジトリにする（3.3.2）。3.6 で効くと分かれば `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`（3.3.3） |
| `tools/harness/tests/test_smoke_full.py` | 修正 | 3.3 の unittest（0トークン）（3.4） |
| `tools/README.md` | 修正 | 隔離ワークスペースの置き場所・祖先の CLAUDE.md の検査・母体の git の記述（3.5） |
| `docs/adr/ADR-0046-subagent-foreground-launch.md` | 追加 | サブエージェントを同期で起動すると決めた理由（3.7） |

`.gitignore` の `/tools/harness/.debug-runs/` は変えない（古い実行がリポジトリに残っており、人が消すまで追跡させないため）。
`README.md` は 2026-12-17 の grep で `.debug-runs`・隔離ワークスペースの置き場所の記述が無いことを確かめた。実装の後にもう一度確かめる（5.）。

---

## 3. 変更内容

### 3.1. `xddp-common/SKILL.md` に `## Agent Launch` を足す

**変更前（7〜9行）:**
```
# XDDP Common Logic

## Load Config
```

**変更後:**
```
# XDDP Common Logic

## Agent Launch

このファイルを Read したスキル・共通プロシージャは、どの見出しを apply する場合も、Agent ツールでサブエージェントを起動するときは
`run_in_background: false` を指定する（返答を受け取ってから次の手順へ進む）。
「並列起動」「並列呼び出し」とある手順では、1つの応答に Agent ツールの呼び出しを並べ、それぞれに `run_in_background: false` を指定する。

## Load Config
```

**理由:**
- エージェントを起動するファイル21件（`subagent_type` は55か所）は、どれも `xddp-common/SKILL.md` を Read するスキルか、そのスキルが apply する共通プロシージャである
  （1回目のレビューで確かめた。`agents/*.md` の `tools:` に Agent・Task は無い）。例外の `xddp-plan-review` は 3.2 で手当てする。起動する場所に1つずつ書くより、1か所に書くほうが漏れない。
- 「どの見出しを apply する場合も」と書くのは、スキルが「apply "## CR Resolution"」等で特定の見出しだけを使うため。
- 設計の根拠は ADR-0046 に書き、実行時のファイルには書かない（CLAUDE.md「実行時ファイルへの設計根拠・履歴の混入禁止」）。

### 3.2. `invoke-reviewer.md` の reviewer の起動

**変更前（34行）:**
```
2. **Agent tool** `subagent_type=xddp-reviewer`:
```

**変更後:**
```
2. **Agent tool** `subagent_type=xddp-reviewer`（`run_in_background: false`）:
```

**理由:** `xddp-plan-review` は `xddp-common/SKILL.md` を Read せず、この手順で reviewer を起動する（`xddp-plan-review/SKILL.md` に `xddp-common/SKILL.md` の参照が無いことを grep で確かめた）。

### 3.3. `tools/harness/smoke_full.py`

約束事（関数の中の細部は実装のときにテストで決める）:

#### 3.3.1. 隔離ワークスペースの置き場所と祖先の CLAUDE.md の検査（B2）

- 置き場所を決める関数 `resolve_debug_runs_root(env, repo_root, home, temp_root) -> Path` を足し（`temp_root` は既定で `tempfile.gettempdir()`。テストで差し替えられるよう引数にする）、`DEBUG_RUNS_ROOT` はその戻り値にする。
  - 環境変数 `SMOKE_DEBUG_RUNS_ROOT` があればその値。
  - 無ければ `{OS の一時ディレクトリ（tempfile.gettempdir()）}/xddp-smoke/debug-runs`。
  - 値がリポジトリの中（`repo_root` の下）か、利用者のホーム（`home`。`Path.home()`）の下になるときは、⚠️ を stderr に出して既定へ戻す（設定の誤りで止めない）。
  - 既定そのもの（`TMPDIR` がホームの下を指す等）がリポジトリ・ホームの下になるときは、⚠️ を stderr に出してそのまま使う（ほかに選べる場所が無いため。祖先の検査が読み込まれる CLAUDE.md を知らせる）。
  - 「下にある」の判定は、`expanduser()`・`resolve()` した実パスどうしで行う（macOS の `/var` は `/private/var` へのリンク。相対パスの指定もありうる）。
- 祖先の検査 `find_ancestor_memory_files(path) -> list[Path]` を足す。隔離ワークスペースの `ws` を `resolve()` した実パスから根まで、各ディレクトリの `CLAUDE.md`・`CLAUDE.local.md`・`.claude/CLAUDE.md` を探す。
  `run_phase`・`run_harvest_chain` は `stage_workspace` の直後に呼び、見つかれば「smoke に読み込まれる CLAUDE.md がある: {パス}」の ⚠️ を stderr に出し、結果の `advisories` にも入れる（止めない）。
- `SMOKE_NO_KEEP_TMP=1` の使い捨て（`tempfile.mkdtemp`）は今のまま（OS の一時ディレクトリ）。祖先の検査は同じく行う。
- `tools/harness/.debug-runs/` に残っている古い実行は消さない（人の調査用。消すかは人が決める）。
- 置き場所の説明（`smoke_full.py` 111〜114行のコメント「system /tmp は OS が随時掃除するため使わない」、`run_phase` の docstring 1409〜1411行）を新しい既定に合わせて直す。

**理由:**
- リポジトリの外に置いても、利用者のホームの下では `~/.claude/CLAUDE.md` が祖先から読まれうる（1.1）。ホームの外の OS の一時ディレクトリを既定にする。
  macOS の一時ディレクトリの下（`/var/folders/…/T/xddp-smoke/debug-runs/…`）の祖先10階層に `CLAUDE.md`・`CLAUDE.local.md`・`.claude/CLAUDE.md` が無いことを確かめた（2026-12-17）。
- 置き場所は環境で変わるので、読み込まれないことを推測ではなく機械で確かめ、人に見えるようにする。
- 今の「system の `/tmp` を使わない」（OS が随時消す）の方針を変えることになる。消されても次の実行で作り直され、残したいときは `SMOKE_DEBUG_RUNS_ROOT` で置き場所を選べる（7. で人が決める）。
- 副次の効果: `tools/harness` の中に smoke のスキル・テストの写しが残らなくなり、`tools/harness` を grep したときに写しが当たらなくなる。

#### 3.3.2. 写した母体を git のリポジトリにする（B3）

- `stage_workspace` で、母体のディレクトリごとに git のリポジトリを作る:
  - single: `{temp}/multi/svc-*`。
  - multi: seed の `xddp.config.md` の `REPOS:` の値を `{temp}/ws` 基準で解いたディレクトリのうち、`{temp}/ws` の下にあり、`{temp}/ws` 自体ではないものだけ。それ以外の値（`.`・ws の外）は ⚠️ を出して飛ばす。
  - 既に `.git` があるディレクトリは飛ばす。
  - single は seed の有無・設定によらず、写した `{temp}/multi/svc-*` を必ず git のリポジトリにする。
  - multi で seed に `xddp.config.md` か `REPOS:` が無いときは何もしない。
- git の操作は利用者の設定から切り離す: 環境変数 `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1`・`HOME={temp}/home` で、
  `git init -b main`、`git -c user.name=xddp-smoke -c user.email=xddp-smoke@example.invalid -c commit.gpgsign=false commit --no-verify` を使う。
  リポジトリのローカルの設定に `user.name=xddp-smoke`・`user.email=xddp-smoke@example.invalid` を書く（smoke の中で工程7 等がコミットするため）。
- 母体を写すときに `__pycache__/` は写さない。
- git が無い・失敗したときは、⚠️ を stderr に出し、git の無い母体のまま続ける（スキルは `detect` で `none` を扱える）。
  `git init` の後の手順（設定・`add`・`commit`）が失敗したら、作りかけの `.git` を消してから続ける（`git_detect` は `.git` があるだけで git と判定するので、コミットの無いリポジトリを残さない）。

**理由:** 本番の母体は独立した git のリポジトリで、工程4 のファイルの一覧（`git ls-files`）と、工程7・8・10・close の VCS の操作は git の経路を通る。
今の smoke はこれらを通らない（または XddpSettings の git で決まる）（1.1）。
ブランチ名を `main` にするのは、`--base-ref auto` が `main` → `master` の順で探すため（1回目のレビューで確かめた）。利用者の名前・メールは使わない。

#### 3.3.3. 非同期の起動を止める環境変数（B1。3.6 の確認の結果による）

- 3.6 で `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` を付けると `Agent` の起動が同期になる（または非同期の起動ができなくなる）と確かめられたら、`_build_claude_env` が返す環境変数に足す。
- 確かめられなければ足さず、そのことをプランの備考に書く（3.1・3.2 のスキルの規則だけで防ぐ）。

**理由:** smoke は無人の実行で、モデルが規則を守らなかったとき（長い工程で会話が圧縮され規則が落ちた等）に手順が切れると、ゴールデンを作れず、トークンも無駄になる。
スキルの規則に加え、実行環境でも止める。

### 3.4. `tools/harness/tests/test_smoke_full.py`

- `resolve_debug_runs_root` を直接呼ぶ（モジュールの読み込みの直後に `sf.DEBUG_RUNS_ROOT` を差し替える既存の 19〜22行の影響を受けないように）:
  既定が `repo_root`・`home` の外であること、`SMOKE_DEBUG_RUNS_ROOT` が `repo_root` の下・`home` の下を指すと既定へ戻ること、それ以外の値はそのまま使うこと。
  シンボリックリンク・相対パスを通してリポジトリの下を指す値も既定へ戻ること。
  `temp_root` がホームの下のとき、⚠️ を出して既定（ホームの下）をそのまま使うこと。
- `find_ancestor_memory_files`: 一時ディレクトリの中に `CLAUDE.md`・`.claude/CLAUDE.md` を置いた祖先を作り、見つかること。無ければ空であること。
- `stage_workspace` の後（git が無い環境では skip）:
  - single: `{temp}/multi/svc-a` が git のリポジトリで、ブランチが `main`、コミットが1つ、作業ツリーがきれいで、`__pycache__` が無いこと。
  - multi: `REPOS:` の `./svc-a` 等が git のリポジトリになり、`{temp}/ws` 自体は git のリポジトリにならないこと。`REPOS:` が `.` を指す seed では ⚠️ を出して飛ばすこと。
- `commit` が失敗する状況（失敗するコマンドを差し込む等）で、作りかけの `.git` が残らないこと。
- 3.3.3 を入れた場合: `_build_claude_env` の戻り値に `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` があること。
- 既存の 19〜22行（`sf.DEBUG_RUNS_ROOT` をテスト専用の一時ディレクトリへ差し替える）は保つ。コメントの `tools/harness/.debug-runs/` は新しい既定に合わせる。

### 3.5. ドキュメント

- `tools/README.md` 279〜283行: 隔離ワークスペースの置き場所を `{OS の一時ディレクトリ}/xddp-smoke/debug-runs/{seed}/`（`SMOKE_DEBUG_RUNS_ROOT` で変えられる。
  リポジトリ・ホームの下は使えない）に直す。OS が消しうること、祖先の CLAUDE.md の検査、母体が git のリポジトリとして写されることを足す。
- `README.md`: 実装の後に `.debug-runs`・隔離ワークスペースの記述が無いことを grep で確かめる（あれば直す）。

### 3.6. 確認（少量のトークン。人の了解を得て行う）

順番: 3.3.1・3.3.2・3.4 を実装して `make test` が緑になった後、3.3.3 を入れる前に行う。3.3.1 の置き場所・3.3.2 の作りで隔離 HOME を作り、`claude -p` を小さいモデルで起動し、次を確かめる。結果はプランの備考に書く。
1. `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` を付け、プロンプトで `Agent` を `run_in_background: true` で起動させたとき、結果が「Async agent launched」になるか。
2. `run_in_background: false` の `Agent` の呼び出しを1つの応答に2つ並べたとき、2つが同時に動くか（サブエージェントの記録の時刻が重なるか）。
   重ならなければ、3.1 の並列起動の文を見直す（並列の工程が直列になり時間が延びるため）。
3. 親の記録に「Contents of …CLAUDE.md」が無いこと（`~/.claude/CLAUDE.md`・XddpSettings の CLAUDE.md のどちらも）、git status が無いこと。

### 3.7. ADR-0046

`docs/adr/ADR-0046-subagent-foreground-launch.md` に次を書く:
- 1.1 の事実と `.debug-runs/` の15件の分布。
- 同期で起動すると決めた理由と、並列起動の書き方。
- smoke で環境変数を併せて使う理由と、`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` が Agent 以外のバックグラウンドのタスク（Bash の `run_in_background` 等）にも効きうること。
- 対話の利用では実行環境が非同期にしうること。
- 長い工程で会話が圧縮されると `xddp-common/SKILL.md` の冒頭の規則が落ちうること（本番の対話の利用で残るリスク）。

### 3.8. `ripple-wave-loop.md` b-1

**変更前（153行）:**
```
完了させてから残りのチャンクを並列起動する**（またはバッチ内の起動タイミングを2〜3秒ずらす。コールドスタート時の競合窓対策）。
```

**変更後:**
```
完了させてから残りのチャンクを並列起動する**（コールドスタート時の競合窓対策）。
```

**理由:** 3.1 の規則では、並列起動は1つの応答に Agent ツールの呼び出しを並べるので、バッチ内で起動の時刻をずらせない。
主の手（チャンク0を単独で起動して完了させ、残りを並列起動する）は2つの応答に分かれるので、3.1 の規則のままで行える。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `xddp-common/SKILL.md` を Read してエージェントを起動するすべて
  （`xddp-01-req-assist`・`02`〜`11`・`xddp-close`・`xddp-feedback`・`xddp-investigate`・`xddp-survey`・`xddp-sync-design`・`xddp-review`、
  および共通プロシージャ `build-design-spec-params.md`・`cross-artifact-review.md`・`final-review-pass.md`・`invoke-reviewer.md`・`record-defect-case.md`・`review-loop.md`・
  `ripple-wave-loop.md`・`specout-finish.md`）と `xddp-plan-review`。
- 影響する工程: すべて。返答を待つ起動はもともと同期を前提に書かれているので、手順の意味は変わらない。
- 規則の効き目: `claude -p` では効いた記録がある（1.1）。対話の利用では実行環境が非同期にしうるが、そこでは完了の通知で親が続きを進める。
  長い工程で会話が圧縮されると、`xddp-common/SKILL.md` の冒頭の規則が落ちうる。smoke では 3.3.3 の環境変数で防ぐ。本番の対話の利用では残るリスクとして ADR に書く。
- 並列起動の工程（工程4 の multi の下調べ・波紋調査の classifier・工程9 の multi 等）: 3.6 の 2. で同時に動くと確かめられなければ時間が延びる。
- smoke:
  - 隔離ワークスペースの場所が変わる。古い `tools/harness/.debug-runs/` は残る。OS の一時ディレクトリは OS が消しうる。
  - CLAUDE.md・git status が入力から消えるので、全工程の smoke のトークンが減り、出力の傾向が変わりうる（構造性質のゴールデンとの照合は advisory）。
  - 母体が git のリポジトリになるので、工程4 のファイルの一覧は母体の `git ls-files` で決まり、工程7・8・10・close は VCS の経路（ブランチ・コミット・`changed-files`・`status`）を本番と同じに通る。
    これらの工程のゴールデンとの照合で違いが出たら、ゴールデンの作り直しをユーザーが判断する。
  - 成果物の構造性質の抽出・ID の追跡は成果物のディレクトリだけを走査し、`_snapshot_ws` は single の ws だけを写すので、母体の `.git` は混ざらない（1回目のレビューで確かめた）。
  - 連鎖のハーベスト（`run_harvest_chain`）: 工程7 が母体にコミット・ブランチを作るが、seed に切り出すのは ws だけで、1工程ずつの smoke は母体を最初のコミットから写し直す。
    母体のコードの変更が seed に残らないのは今と同じ。VCS の状態（ブランチ・コミット）も seed に残らない。
- 後方互換性: 考えない（CLAUDE.md）。

---

## 5. 確認項目

- [x] 3.6 の確認の結果をプランの備考に書いた
- [x] `make test` が緑（3.4 を含む）
- [x] refcheck の検査I の warning が出たら、消えた見出しを確かめた
- [x] `ClaudeCode/.claude/` に `run_in_background: true` が無いこと（grep）
- [x] スキルの同期: エージェントを起動するスキルで、`xddp-common/SKILL.md` を Read しないものが `xddp-plan-review` 以外に無いこと（grep）
- [x] CLAUDE.md の記述と整合（「ファイルの置き場所」「開発ルール」に影響が無いこと。`README.md` に `.debug-runs` の記述が無いこと）
- [ ] ユーザー: `make smoke-full PHASE=04` で、親の記録に「Async agent launched」が無く、工程4a が最後まで進むこと。
      親・サブエージェントの記録に「Contents of …CLAUDE.md」（`~/.claude/CLAUDE.md`・XddpSettings の CLAUDE.md）が無いこと。advisory に「smoke に読み込まれる CLAUDE.md がある」が無いこと
- [ ] ユーザー（任意）: 工程7 の smoke で、ブランチ・コミットが写した母体の git にだけ作られ、XddpSettings に作られないこと
- [x] 特定ドメインへの偏りが無いか

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261217-subagent-foreground-and-smoke-isolation-review.md](review/PLAN-20261217-subagent-foreground-and-smoke-isolation-review.md)（1回目: 🔴1件・🟡8件・🔵3件、2回目: 🟡4件・🔵3件、3回目: 🔵2件。すべて反映。4回目〔ボーナス〕: 合格・新しい指摘なし）

---

## 7. 未決事項（人が決める）

- 隔離ワークスペースの既定の置き場所を OS の一時ディレクトリにする（3.3.1）。今の「system の `/tmp` は OS が随時消すので使わない」の方針を変える。
  代わりの案: ホームの外の決まった場所（macOS の `/Users/Shared/xddp-smoke` 等。OS ごとに違う）を既定にする。
  どちらでも 3.3.1 の祖先の検査は行う。

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-17 |
| 備考 | 7. の未決事項はプランの案（OS の一時ディレクトリを既定にする）で承認とした。実装メモ（2026-12-17）: (1) `stage_workspace` の multi の判定を `name.endswith("-multi")` から `-multi(-|$)` に直した（`phase04-multi-quick` 等の multi-quick の seed が single と判定され、`../multi` を写していた既存の不具合。multi-quick の `REPOS:` は `./svc-a` で、3.3.2 の multi の扱いが要るため）。(2) seed の写しでも `__pycache__/` を写さない（multi の母体は seed の中にあるため）。(3) 空の母体でも commit が失敗しないよう `--allow-empty` を付けた。(4) 既存テスト `test_single_variant_stages_ws_home_and_motherbase` の `run.assert_called_once()` を、setup.sh の呼び出しだけを数える形に直した（git の呼び出しも `subprocess.run` を通るため）。(5) refcheck の検査B の warning 2件（`invoke-reviewer.md` 7・8行）は HEAD でも出る既存のもので、今回の変更とは関係ない（変更を戻して確かめた）。検査I の warning は出ていない。3.6 の確認（2026-12-17・CLI 2.1.325・haiku・隔離 HOME と `{OS の一時ディレクトリ}/xddp-smoke/check36/` のワークスペース。4回の起動で計約 $0.018）: 1. 変数なしで `run_in_background: true` → 「Async agent launched」（対照）。`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` では同じ依頼でも親の `Agent` の呼び出しに `run_in_background` が付かず、結果はサブエージェントの返答（同期）。モデルは「スキーマにそのパラメータが無い」と答えた（スキーマそのものは確かめていない）。2. `run_in_background: false` を1つの応答に2つ並べると、変数の有無によらず同時に動いた（`sleep 20` の前後の時刻がどちらも重なった。所要約27秒）。変数ありで `run_in_background: "false"` を付けた呼び出しもエラーにならなかった。3. 4回とも親・サブエージェントの記録に「Contents of …CLAUDE.md」と gitStatus は無い（「CLAUDE.md」の文字列はシステムプロンプトの一般的な文だけ）。→ 3.3.3 を入れた（`_build_claude_env` に `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`、テスト `test_disables_background_tasks`、tools/README.md、ADR-0046 の Consequences）。3.1 の並列起動の文は見直し不要。 |
