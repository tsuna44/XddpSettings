# ADR-0039: 波紋調査のやり直しを2種類に分け、同じシードのやり直しは調査の行を残して探索の状態だけを退避する理由

Status: Accepted
Date: 2026-11-29

経緯: PLAN-20261129-specout-handoff-contracts（診断 [docs/specout-handoff-diagnosis-2026-11.md](../specout-handoff-diagnosis-2026-11.md) の B#1・B#2・B#5）。

## Context

波紋調査（`ripple/{run}/`）をやり直す手段は `specout_bfs.py run-remove` だけだった。`run-remove` は `runs.json` の行を消し、
探索の状態を `ripple/_removed/` へ移す。行に記録していたシード・由来・`entry_identity` も消える。
件数の不一致・判定エンジンの切り替え・状態ファイルの破損・一般語のシードの5か所の案内は、どれも
「`run-remove` で取り除き、`{RERUN_COMMAND}` を再実行」の同じ文だった。

確かめると、この案内どおりにやり直せるのは `initial`（Step A-Seed で作り直される）と `cross-*`（伝播の記録が `deferred` に戻り再投入される）だけだった。

- `callslot`: 行が無いと、工程4a の続きの経路は「人が取り除いた」と区別できず、作り直さない。
- `arch-*`: `xddp-investigate` の名前の規則で、シンボル付きでは作れない。
- 人の調査: `{RERUN_COMMAND}`（`/xddp-investigate … ripple --name {NAME}`）はシンボルを求めて止まる。

また、やり直しには理由が2種類ある。件数の不一致・判定エンジン・状態の破損は**同じシード**でやり直せばよい。
一般語のシード・投入シンボル0件は**シードを変えて**やり直す必要がある。今の案内はこの2つを区別していなかった。

## Decision

1. `specout_bfs.py run-reset` を足す。`runs.json` の行（シード・由来・`entry_identity`）は残し、探索の状態だけを
   `ripple/_removed/` へ退避して空の `ripple/{run}/` を作る（`run-list` の `state` は `not-started`）。採用は取り消す。
   やり直し前に採用していれば `adopted_before_reset` を書き、`unadopted_by`（人・工程5 の取り消し）は残す。
   `run-adopt` は採用するときに `unadopted_by`・`adopted_before_reset` を消し、`run-unadopt` はやり直し中の調査の
   `adopted_before_reset` を消す（どちらも人・工程の最新の判断なので、前の印を残さない）。
   `initial`・`cross-*` は作り直す仕組みが別にあるので `run-reset` では扱わない（行を残すと二重になる）。
2. 共通プロシージャ「## Ripple Redo」（`xddp-common/procedures/ripple-redo.md`）が、調査の種類・やり直しの理由（`same-seeds`／`new-seeds`）・
   採用の有無・工程4a の状態から、人に示す退避のコマンドと再実行のコマンドを決める。5つのプロシージャの案内はこれに一本化する。
   工程4a の初回の調査に付けていた追記の文（`SEED_GATE_NOTE` 等）は、`initial` の行から文が決まるので要らない。

## Consequences

- 同じシードのやり直しは、どの種類の調査でも案内どおりに行える。人が取り消した `callslot` は、やり直しても採用し直さない
  （続きの経路が `unadopted_by` を見る）。
- `cross-*` をシードを変えてやり直す手段は今も無い。Ripple Redo は、手段が無いこと・`SPECOUT_CROSS_PROPAGATE: false` で
  同じシンボルの再試行を止める道・人の調査として作る道だけを示す。手段を足すときは別に判断する。
- 退避した探索の状態は `ripple/_removed/` に残り続ける（`run-remove` と同じ）。消すのは人が判断する。
