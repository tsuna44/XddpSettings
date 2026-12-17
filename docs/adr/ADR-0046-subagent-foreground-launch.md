# ADR-0046: スキルがサブエージェントを返答を待つ起動（`run_in_background: false`）で呼び、smoke の入力を本番の利用者の環境に近づける理由

Status: Accepted
Date: 2026-12-17

経緯: PLAN-20261217-subagent-foreground-and-smoke-isolation。

## Context

- 2026-12-17 の `make smoke-full PHASE=04`（single・CLI 2.1.325）は、工程4a の Step A の途中で終わった。親セッションは
  `xddp-specout-prelim-agent` と `xddp-specout-agent` を `Agent` で起動し、`run_in_background` を指定していなかったが、
  結果はどちらも「Async agent launched successfully」だった。親は「完了を待っています」と書いてターンを終え、
  1つ目は完了の通知で続きを進めたが、2つ目は通知が届かないまま `claude -p` が終わった（サブエージェントは
  「[Request interrupted by user]」で止まっていた。人は止めていない。何が止めたのかは確認できていない）。
- `tools/harness/.debug-runs/` に残る15件の smoke の親の記録（`claude -p`）の分布:
  - `run_in_background: false` を付けた実行（phase04-single-quick〔2.1.325〕・phase09-single・phase10-single〔2.1.232〕）は「Async agent launched」が 0 件。
  - 何も付けていない実行は、phase02/03/04/05/06/07/11-single・phase06-multi で非同期になっていた（phase04-multi・phase09-multi・phaseClose-single は 0 件）。
  - phase05-multi は `run_in_background: true` を8回付けていた。
  - 非同期でも、旧 CLI 2.1.232 の実行は通知で最後まで進んでいた。
- 対話の利用（VS Code の拡張機能）では、`run_in_background: false` を付けても結果は「Async agent launched」になり、完了の通知で親が続きを進めた。
  `run_in_background: false` が同期になるかは実行環境によって違う。
- XDDP のスキル・エージェント・共通プロシージャには `run_in_background` の指定が無かった。手順はどれも、サブエージェントの返答を受け取ってから次へ進む前提で書かれている。
- smoke の隔離ワークスペースは、このリポジトリの中（`tools/harness/.debug-runs/`）に置かれていた。親の記録には、このリポジトリの `CLAUDE.md`、
  利用者の `~/.claude/CLAUDE.md`（cwd の祖先 `/Users/{user}` の `.claude/CLAUDE.md` として読まれたと考えられる）、git status が入っていた。本番の利用者の環境では起きない入力である。
- smoke の写した母体に `.git` が無く、`xddp_vcs.py` の `git_detect` は母体の VCS を `none` にしていた（工程7・8・10・close の VCS の操作が飛ばされていた）。
  工程4 の `git ls-files` は、母体を含む XddpSettings の作業ツリーの追跡の状態で決まっていた。

## Decision

1. **同期の起動を規則にする:** `xddp-common/SKILL.md` の冒頭に `## Agent Launch` を置き、このファイルを Read したスキル・共通プロシージャは、
   どの見出しを apply する場合も、Agent ツールでサブエージェントを起動するときに `run_in_background: false` を指定すると書く。
   エージェントを起動するファイルはどれも `xddp-common/SKILL.md` を Read するスキルか、そのスキルが apply する共通プロシージャなので、1か所に書く。
   `xddp-common/SKILL.md` を Read しない `xddp-plan-review` は、reviewer の起動の手順 `invoke-reviewer.md` に `run_in_background: false` を書いて手当てする。
2. **並列起動の書き方:** 「並列起動」「並列呼び出し」の手順は、1つの応答に Agent ツールの呼び出しを並べ、それぞれに `run_in_background: false` を指定する。
   そのため、バッチ内で起動の時刻をずらす手（`ripple-wave-loop.md` b-1 にあった代わりの手）は使えず、消した。
   主の手（チャンク0を単独で起動して完了させ、残りを並列起動する）は2つの応答に分かれるので、この規則のままで行える。
3. **smoke の置き場所:** 隔離ワークスペースの既定の置き場所を `{OS の一時ディレクトリ}/xddp-smoke/debug-runs` にする（`SMOKE_DEBUG_RUNS_ROOT` で変えられる）。
   リポジトリ・利用者のホームの下は使わない（⚠️ を出して既定へ戻す）。置き場所は環境で変わるので、ステージの直後に祖先の
   `CLAUDE.md`・`CLAUDE.local.md`・`.claude/CLAUDE.md` を機械で検査し、見つかれば advisory にする。
   OS が一時ディレクトリを消しうることは受け入れる（次の実行で作り直され、残したいときは置き場所を選べる）。
4. **smoke の母体:** 写した母体を、利用者の git の設定から切り離した独立の git のリポジトリにする（ブランチ `main`・コミット1つ・作者 `xddp-smoke`）。
   ブランチ名を `main` にするのは `--base-ref auto` が `main` → `master` の順で探すため。

## Consequences

- `claude -p`（smoke・無人の実行）では、`run_in_background: false` で同期の起動になった記録がある。対話の利用では実行環境が非同期にしうるが、
  そこでは完了の通知で親が続きを進める。
- 規則は `xddp-common/SKILL.md` の冒頭の1か所にあるので、長い工程で会話が圧縮されると規則が落ちうる。本番の対話の利用ではこのリスクが残る。
- smoke では、規則を守らなかったときに手順が切れるとゴールデンを作れずトークンも無駄になるので、実行環境の側でも止める。
  `smoke_full.py` は `claude -p` に `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` を渡す。2026-12-17 に CLI 2.1.325・haiku で確かめた:
  この変数なしで `run_in_background: true` を指定すると「Async agent launched」になり、変数ありでは同じ依頼でも親の `Agent` の呼び出しに
  `run_in_background` が付かず、結果はサブエージェントの返答（同期）だった。
  この変数は Agent 以外のバックグラウンドのタスク（Bash の `run_in_background` 等）にも効きうる（確かめていない）。
- 並列起動: `run_in_background: false` の `Agent` の呼び出しを1つの応答に2つ並べると、変数の有無によらず2つは同時に動いた
  （どちらも `sleep 20` の開始と終了の時刻が重なった。2026-12-17・CLI 2.1.325）。
- smoke から開発用・個人用の CLAUDE.md と git status が入力から消えるので、全工程の smoke のトークンが減り、出力の傾向が変わりうる。
- smoke の工程4 のファイルの一覧は母体の `git ls-files` で決まり、工程7・8・10・close は本番と同じ VCS の経路を通る。ゴールデンとの照合で違いが出たら作り直しを人が判断する。
