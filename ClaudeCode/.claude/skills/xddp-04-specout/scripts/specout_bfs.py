"""
specout_bfs.py — Discovery BFS 帳簿エンジン（段階3）

`xddp-specout-agent.md` の Step 2（BFS ループ）が担っていた帳簿処理（visited/frontier 管理・
複合 grep コマンド組み立てと実行・コマンドID採番・件数記録・SYMBOL_ORIGIN_MAP・HIGH/MEDIUM
交差ルール・同名 MEDIUM 異スコープのケースA/B/C分岐・高ノイズシンボル判定・
discovery-log.md/BFS 状態ファイルの書き出し）を機械化する。

真実は `--path` で渡す bfs-state.json（波紋調査1回＝1フォルダ。`{OUTPUT_DIR}/ripple/{調査}/work/bfs-state.json`。
checkpoint.json は段階1で廃止・本ファイルに統合）。調査の記録 `{OUTPUT_DIR}/ripple/runs.json`（名前・由来・シード・
採用の有無）は run-add / run-adopt / run-unadopt / run-remove だけが書き、SPO の仕上げ（doc-targets・ripple-summary・
funcmap-counts・assemble-spo の `--repo-dir`）は採用した調査を合わせて使う。
同じディレクトリの `bfs-state.md` は本スクリプトが状態から再生成する人可読ビュー（表示フォーマットは
段階1 `specout_checkpoint.py` と互換）。discovery-log.md はテンプレート
（`04_specout-discovery-log-template.md`）と同一の見出し・テーブル列構成で生成する。

波ループのプロトコル（波ループの実行主体は SKILL 側オーケストレータ）:
  0. Step A-Seed で `seed-preview` が候補表（work/seed-candidates.md）の採用シンボルのヒット数を試算し、
     人が採否を確定する
  1. `init --seed-candidates` で BFS を開始（Wave 0 の初期シンボル・ENTRY_POINTS・由来テーブルは
     候補表の採用行から決定的に作る。`--symbols` による直接指定も可）。判定エンジン（slice / rule）・
     予算・波数上限は init の値を state に保存し、再開を含むその CR の判定の単一情報源にする
  2. オーケストレータ（SKILL）が `search` で現波の frontier を検索する（既定は識別子索引 `index`）。
     dedup・保守的フィルタ・1波の予算（hit-budget / llm-budget）を適用し、`wave-{N}-hits.json` と、
     判定先ごとのチャンク（スライス用 `wave-{N}-hits-chunk-S.json`〔常に1件〕と、関数の範囲を決定的に
     取れない言語の LLM 用 `wave-{N}-hits-chunk-{K}.json`〔0件可〕）を出力する。state の
     `seed_summary_pending` が空でなければ検索せずに終了コード 6 で止まる。探索の起点の波から数えた波数が
     上限に達したら、残りを打ち切り記録に残して complete にする
  3. スライス用チャンクを `specout_slice.py classify` が判定し、LLM 用チャンクを classifier サブエージェント
     （チャンク単位・並列起動）が意味判定する（`wave-{N}-chunk-{S|K}-class.json`）
  4. `merge_classification.py` がチャンク結果を検証・結合して `wave-{N}-class.json`（および
     grep未対応パターン `wave-{N}-unsupported.json`）を作る
  5. `commit-wave` が classification を検証し、帳簿（打ち切り記録・要約・関数か値か・再訪を含む）を
     更新して discovery-log.md に書き出す
  6. frontier が尽きるか波数上限に達するまで 2〜5 を繰り返す。`status --brief` で再開判定を確認する
  7. 波ループ終了時に `prelim-metrics` が件数系計測（prelim_summary）を metrics.jsonl へ記録する。
     SPO の仕上げでは、`doc-targets --auto-assign` が、どのモジュールにも属さない確定ファイルを親ディレクトリへ割り当て、
     `ripple-summary` が波紋調査の結果を機能（モジュール）単位に要約する（人向けの全量と assemble-spo の入力の JSON）。
     シードの直接参照のうち台帳に無いファイルがあれば、`doc-targets --only seed-direct` と
     `assemble-spo --layout-only --only seed-direct` が追加下調べの対象と書き先を決める（下調べのエージェントが資料を書く）。
     `verify-sweep` が検証スイープを行い、`assemble-spo` が SPO のスクリプトが書く欄・モジュール資料の「波紋調査の結果」・
     版の確定を書いて、document agent に渡す ENTRY_POINTS と入力の指紋を返す。document agent の成功の後に
     `commit-assemble-inputs` が指紋を保存する。最後に `ripple-trace` が人向けの伝播グラフ（モジュール単位）と
     関数単位の階層表を書く（LLM には渡さない）。`ripple-summary`・`ripple-digest`・`verify-sweep`・`ripple-trace` は
     調査ごと（`--path`）にも実行し、`ripple-digest` が方式検討エージェント向けの上限つきの要約を書く

Usage:
  python3 specout_bfs.py write-seed-candidates --input SEED_INPUT_JSON --out CANDIDATES_MD
      --unsupported-out UNSUPPORTED_JSON
      (--append | [--template TEMPLATE_MD --cr CR --repo REPO [--stale-ref FILE]])
  python3 specout_bfs.py seed-preview --seed-candidates CANDIDATES_MD --repo-path REPO_PATH
      [--exclude PATTERNS] [--include-ext EXTS] [--backend NAME] [--hit-filter MODE]
      [--max-files-per-module N] [--ledger LEDGER_MD] [--wave-hit-budget N] [--slice-engine slice|rule]
  python3 specout_bfs.py init --path STATE_JSON --repo-path REPO_PATH --discovery-log LOG_MD
      (--seed-candidates CANDIDATES_MD | --symbols SYMS [--entry-point-symbols SYMS] [--entry-identity resolved|name-only])
      --today TODAY --cr CR --repo REPO [--exclude PATTERNS] [--include-ext EXTS]
      [--max-wave N] [--max-files-per-module N] [--module-catalog FILE]
      [--unsupported-patterns JSON] [--wave-hit-budget N] [--llm-hit-budget N]
      [--slice-engine slice|rule] [--probe-file PROBE_JSON] [--use-probe-warning]
      [--slice-ignore-calls-file TXT] [--slice-h-as auto|c|cpp]
  python3 specout_bfs.py search --path STATE_JSON (--hits-out HITS_JSON | --hits-dir DIR)
      [--chunk-size N]
  python3 specout_bfs.py commit-wave --path STATE_JSON --hits HITS_JSON --classification CLASS_JSON --today TODAY
      [--chunk-count N] [--batch-count N] [--parallelism N] [--chunk-mtime-min EPOCH]
      [--unsupported-patterns FILE]
  python3 specout_bfs.py status --path STATE_JSON [--brief]
  python3 specout_bfs.py extend --path STATE_JSON --max-wave N --today TODAY
  python3 specout_bfs.py switch-engine --path STATE_JSON --to rule --today TODAY
  python3 specout_bfs.py merge-frontier --path STATE_JSON --symbols SYMS
      [--summaries-file SUMMARIES_JSON] [--as-seed-globals]
  python3 specout_bfs.py set-state --path STATE_JSON --state STATE
  python3 specout_bfs.py import --path STATE_JSON --from CHECKPOINT_MD
  python3 specout_bfs.py run-add --repo-dir OUTPUT_DIR --run NAME --origin ORIGIN --today TODAY [--meta-file META_JSON]
  python3 specout_bfs.py run-adopt|run-unadopt --repo-dir OUTPUT_DIR --run NAME --by BY --today TODAY
  python3 specout_bfs.py run-remove --repo-dir OUTPUT_DIR --run NAME --today TODAY
  python3 specout_bfs.py run-reset --repo-dir OUTPUT_DIR --run NAME --today TODAY
  python3 specout_bfs.py run-list --repo-dir OUTPUT_DIR
  python3 specout_bfs.py finish-record --repo-dir OUTPUT_DIR --status running|ok --today TODAY
      [--resume-cr-path CR_PATH --resume-scope document|propagation]
  python3 specout_bfs.py finish-needed --repo-dir OUTPUT_DIR
  python3 specout_bfs.py doc-targets (--path STATE_JSON | --repo-dir OUTPUT_DIR [--repo-path REPO_PATH])
      [--ledger LEDGER_MD] [--memo MEMO_MD]
      [--module-assignments JSON] [--auto-assign] [--gap-reviewed GAP_MD] [--only seed-direct --max-files N]
  python3 specout_bfs.py ripple-summary (--path STATE_JSON --discovery-log LOG_MD [--waves-dir DIR]
      | --repo-dir OUTPUT_DIR [--repo-path REPO_PATH]) [--ledger LEDGER_MD]
      [--module-assignments JSON] [--gap-reviewed GAP_MD] [--max-files N] --out SUMMARY_MD --json SUMMARY_JSON
  python3 specout_bfs.py ripple-digest --path STATE_JSON --summary-json SUMMARY_JSON --runs RUNS_JSON --run NAME
      [--ledger LEDGER_MD | --ledger-asof DATETIME] --out DIGEST_MD
  python3 specout_bfs.py funcmap-counts (--discovery-log LOG_MD | --repo-dir OUTPUT_DIR) --out COUNTS_MD
  python3 specout_bfs.py ripple-trace --path STATE_JSON --discovery-log LOG_MD --summary-json SUMMARY_JSON
      --graph-out GRAPH_MD --tree-out TREE_MD
  python3 specout_bfs.py verify-sweep --path STATE_JSON --discovery-log LOG_MD
      [--exclude-patterns P] [--include-extensions E]
  python3 specout_bfs.py assemble-spo --repo-dir OUTPUT_DIR --repo-path REPO_PATH --repo REPO --output-dir OUTPUT_DIR
      --summary-template TEMPLATE --module-template TEMPLATE --max-files-per-module N
      [--detail-level standard|brief] --cr CR --today TODAY
      (--layout-only (--only seed-direct --max-files N | --only requested --files-file REQUEST_JSON)
       | --crs-file CRS_MD --entry-points EPS [--exclude PATTERNS] [--metrics METRICS_JSONL]
         [--hypotheses-section-file SECTION_MD] [--hypotheses-file HYPOTHESES_MD])
  python3 specout_bfs.py doc-request --repo-dir OUTPUT_DIR --repo-path REPO_PATH --targets-file TXT
      [--exclude PATTERNS] [--include-ext EXTS] --soft-limit N --batch-size N [--append-file TXT] --out REQUEST_JSON
  python3 specout_bfs.py doc-suggest --repo-dir OUTPUT_DIR [--exclude PATTERNS] [--limit N]
  python3 specout_bfs.py doc-append-check snapshot --repo-dir OUTPUT_DIR --files-file REQUEST_JSON --layout LAYOUT_JSON
      --batch I
  python3 specout_bfs.py doc-append-check verify --repo-dir OUTPUT_DIR [--restore]
  python3 specout_bfs.py doc-append-check restore|discard --repo-dir OUTPUT_DIR
  python3 specout_bfs.py doc-request-record --repo-dir OUTPUT_DIR --files-file REQUEST_JSON --done-file TXT
      [--focus-file TXT] --today TODAY
  python3 specout_bfs.py commit-assemble-inputs --output-dir OUTPUT_DIR --fingerprint SHA256
  python3 specout_bfs.py regression-candidates --repo-dir OUTPUT_DIR --repo REPO --repo-path REPO_PATH
      --elements-file ELEMENTS_JSON --design-dir DESIGN_DIR [--max-distance N] [--code-changed]
      [--backend NAME] [--exclude PATTERNS] [--include-ext EXTS] [--hit-filter MODE] [--slice-h-as auto|c|cpp]
      --out-dir OUT_DIR --human-out HUMAN_MD
  python3 specout_bfs.py prelim-metrics --path STATE_JSON --seed-candidates CANDIDATES_MD
      [--ledger LEDGER_MD] [--callslot-file CALLSLOT_SEEDS_JSON] --seed-gate true|false

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
        失敗時は exit code 非0 + stderr にメッセージ。
        search は投入シンボルが0件（1波もコミットしていない状態で frontier が空）のときは終了コード 4
        （EXIT_EMPTY_SEED）、シード要約の取り込みが済んでいない（seed_summary_pending が空でない）ときは
        終了コード 6（EXIT_SEED_SUMMARY_PENDING）で終了する。
        init は --seed-candidates と --symbols / --entry-point-symbols の併用で終了コード 2（EXIT_USAGE）。
        seed-preview・init・doc-targets・prelim-metrics は候補表・台帳・観察メモの書式不正と台帳の整合違反で
        終了コード 1（stderr に原因ファイルのパスを含める）。doc-targets は --module-assignments の組の不正で
        終了コード 5（EXIT_ASSIGNMENTS_INVALID）。doc-targets --auto-assign は自動で付けたモジュール名が
        異なるディレクトリで衝突したとき終了コード 1。verify-sweep は未記録ヒットがあるとき終了コード 7
        （EXIT_UNRECORDED_SWEEP。specout_verify_counts.py の件数不一致〔3〕とは別の値）。
        ripple-trace は discovery-log の行のファイルが ripple-summary.json に無いとき終了コード 1。
        ripple-summary はどのモジュールにも属さない確定ファイルがあるとき、doc-targets・ripple-summary・assemble-spo は
        追加下調べの判断の記録（prelim-gap-reviewed.md）の書式不正で終了コード 1。assemble-spo・doc-targets は
        引数の組み合わせの誤りで終了コード 2（EXIT_USAGE。--path と --repo-dir の両方・どちらも無い場合を含む）。
        init は --seed-candidates と --entry-identity name-only の併用で終了コード 2。
        run-add は名前の書式・予約・由来の違反・同じ名前の行で、run-adopt は調査が無い・完了していないとき、
        run-unadopt・run-remove は調査が無いとき、run-reset は調査が無い・名前が initial・cross-* のとき、run-list は runs.json が壊れているとき終了コード 1。
        --repo-dir の各サブコマンドは、採用した調査の状態ファイルが無い・壊れている、または repo_path・cr・repo が
        調査どうしで食い違うとき終了コード 1。funcmap-counts --repo-dir は採用したどの調査の第0波も数えられないとき
        終了コード 1。assemble-spo は `{repo-dir}/work/ripple-summary.json` が無いとき、統合パスの下書きの抜き出しの後に
        §2.A… が変わったとき（work/module-drafts/.source-sha256.json との不一致）終了コード 1。
        doc-request は SPO の仕上げが途中（work/specout-finish.json が running）・対象がリポジトリの外・--append-file に
        台帳に無いファイル・新しいモジュール名の衝突で終了コード 1。doc-append-check は snapshot で前回の写しが残っているとき
        終了コード 4、verify で検査を満たさない（または --restore）とき元に戻して終了コード 3、restore で写しの後に台帳・
        SPO の仕上げが変わっているとき終了コード 1。doc-request-record は --done-file に対象外のファイルがあるとき終了コード 1。
        regression-candidates は変更シンボルの一覧の不正・候補の書き先の CHD のバッチファイルが無いとき終了コード 1、
        --max-distance が 1 未満のとき終了コード 2。
"""

import argparse
import collections
import datetime
import difflib
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specout_log_values as LV  # noqa: E402
import specout_macros as MAC  # noqa: E402
import specout_verify_counts as VC  # noqa: E402 — 件数一致の表の読み方を共有する（regression-candidates）

VALID_STATES = {"in-progress", "complete"}
MEDIUM_RE = re.compile(r"^(?P<symbol>.+)\[MEDIUM:(?P<scope>.+)\]$")
# そのファイルの中でしか参照できない名前（static 等）。MEDIUM（LLM 分類の「引数として伝播」）とは別のエントリ。
FILE_RE = re.compile(r"^(?P<symbol>.+)\[FILE:(?P<scope>.+)\]$")
# C++ のメソッド・メンバー変数（クラス ClassName のもの）。C++ として解析するファイルを素の名前で検索し、判定でクラスを絞る。
# ClassName は名前空間をまたいで同じ名前のクラスがあれば `ns::ClassName`（名前空間に属さないクラスは `::ClassName`）。
CLASS_RE = re.compile(r"^(?P<symbol>[^\[\]]+)\[CLASS:"
                      r"(?P<scope>(?:::)?[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)*)\]$")
SCOPE_MEDIUM = "MEDIUM"
SCOPE_FILE = "FILE"
SCOPE_CLASS = "CLASS"
# symbol_kinds の値のうち値シンボル（関数でないもの）。variable は §ヒット側の除外（member-name 等）の対象。
VALUE_KINDS = {"value", "variable", "macro"}
# 同じ素名に複数の種類が付いたときの優先順位（左ほど優先。variable 以外が混ざれば変数向けの除外を適用しない）。
KIND_PRIORITY = ("function", "value", "macro", "variable")
CLASS_VALUES = {
    "false-positive",
    "propagation-direct",
    "propagation-argument",
    "propagation-return",
    "out-of-scope-discard",
}
CONFIDENCE_FOR_CLASS = {
    "false-positive": "—",
    "propagation-direct": "HIGH",
    "propagation-argument": "MEDIUM",
    "propagation-return": "HIGH",
    "out-of-scope-discard": "—",
}
NO_PROPAGATION_CLASSES = {"false-positive", "out-of-scope-discard"}
CONFIDENCE_RANK = {"HIGH": 2, "MEDIUM": 1}

# PLAN-20260806 Phase 3 Stage 1 §4.5(d): classify_wall_ms は「search → commit-wave 間の壁時計」であり
# LLM の実行時間そのものではなくその上界（規定外の手動操作では人の待ち時間が丸ごと混入する）。
# 閾値超過は汚染の疑いとして metrics に併記し、ゲート判定の集計から除外できるようにする。
# 暫定値であり実測分布が得られた時点で見直す（固定閾値ではなく中央値の N 倍という相対基準も選択肢）。
CLASSIFY_WALL_MS_SUSPECT_THRESHOLD_MS = 1800000  # 30分

# PLAN-20260806 Phase 3 Stage 2 §4.5(e): discovery-log ヘッダ部の見出し文字列。
# `_discovery_log_header` の生成側と `_append_unsupported_patterns` の挿入側で同一定数を参照し、
# 見出し文言のドリフトによる「セクション不在（no-op）」の再発を防ぐ。
GREP_UNSUPPORTED_HEADING = "## grep未対応パターン（手動確認必要）"

# Wave 0 ブロックの境界検出（`_wave0_block_span`）と `_upsert_confirmed_files_section` が共有する見出し。
CONFIRMED_FILES_HEADING = "## 確定した波及ファイル一覧（Documentation チェックリスト）"
# ヒットがすべて false-positive だったファイルの節。確定ファイルの節の後ろに置く（`_wave0_block_span` の境界より後）。
FALSE_POSITIVE_FILES_HEADING = "## 判定で関係なしとしたファイル（false-positive のみ）"
WAVE_HEADING_RE = re.compile(r"^## Wave \d+", re.MULTILINE)

# ⚠️ この見出しは絶対に `## Wave ` で始めてはならない。
# `WAVE_HEADING_RE`（`^## Wave \d+`・行末アンカーなし）と `_wave0_block_span()` の
# `"## Wave 0"` 文字列検索はいずれも前方一致であり、`## Wave 0 未ヒット…` のような
# 見出しを Wave セクションとして誤検出して Wave 0 ブロックの境界を壊す
# （`_wave0_block_span` は `cmd_funcmap_counts` が使う）。
# 本書式は `## ` の直後が `未` であるため、`"## Wave 0"` を部分文字列として含まない。
ZERO_HIT_HEADING_FMT = "## 未ヒット投入シンボル（Wave {n}）"
ZERO_HIT_HEADING_PREFIX = "## 未ヒット投入シンボル（Wave "

# この見出しは `## Wave ` で始めてはならない（WAVE_HEADING_RE と _wave0_block_span の前方一致に誤検出されるため）。
NOISY_SEED_HEADING_FMT = "## ヒット過多の投入シンボル（Wave {n}）"

# search が「投入シンボルが0件」を呼び出し元へ区別して伝えるための終了コード。
EXIT_EMPTY_SEED = 4
# search が「シード要約の取り込みが済んでいない（seed_summary_pending が空でない）」を伝える終了コード。
EXIT_SEED_SUMMARY_PENDING = 6

# この見出しは `## Wave ` で始めてはならない（WAVE_HEADING_RE と _wave0_block_span の前方一致に誤検出されるため）。
BUDGET_SEED_HEADING_FMT = "## 予算で打ち切った投入シンボル（Wave {n}）"
REVISIT_HEADING_FMT = "## 要約の拡大による再訪（Wave {n}）"
TRUNCATION_HEADING = "## 打ち切り記録"
LEGEND_HEADING = "## 凡例"
ENGINE_SWITCH_HEADING_FMT = "## 判定エンジンの切り替え（Wave {n} から rule）"
EXTEND_HEADING_FMT = "## 探索の延長（上限 {old} → {new}）"
SEARCH_SETTINGS_HEADING = "## 探索設定"

# 判定エンジン（specout_slice.py）。slice は tree-sitter、rule は標準ライブラリのみ。
SLICE_ENGINES = ("slice", "rule")
# .h を C++ として解析する手がかりになる拡張子（SPECOUT_SLICE_H_AS: auto）。言語が cpp の拡張子（specout_macros）。
CPP_SOURCE_EXTS = MAC.CPP_EXTS
# 識別子索引で引けるシンボル（識別子・識別子2つを `.` でつないだ root.field）。
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
ROOT_FIELD_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*$")

# 投入シンボルの由来テーブル。全9行は init --seed-candidates が候補表から書き、ENTRY_POINTS 行は
# 人の指定が和集合で追記される（PLAN-20260927-specout-prelim-phase）。セル書式をここで固定する:
# 各シンボルをバッククォートで囲み `, ` で連結する。値が無い場合は空セル記号を置く。
ORIGIN_HEADING = "## 投入シンボルの由来"
ORIGIN_ROW_ENTRY_POINTS = "ENTRY_POINTS（人が明示指定）"
ORIGIN_ROW_CRS = "CRS SP項目"
ORIGIN_ROW_PRELIM = "下調べ（Step A-Prelim）"
ORIGIN_ROW_CODE = "母体コードから補完"
ORIGIN_ROW_INHERIT = "継承展開"
ORIGIN_ROW_HUMAN_ADDED = "確認時に人が追加"
ORIGIN_ROW_HUMAN_REMOVED = "確認時に人が除外"
ORIGIN_ROW_UNRESOLVED_EP = "解決できなかった ENTRY_POINT"
ORIGIN_ROW_UNKNOWN = "シンボル不明"
ORIGIN_EMPTY_CELL = "（指定なし）"   # ENTRY_POINTS 行専用（人が指定しなかった）
ORIGIN_NONE_CELL = "（なし）"        # ENTRY_POINTS 行以外の8行
ORIGIN_UNKNOWN_CELL = "（特定できず）"  # シンボル不明行（識別子を特定できなかった振る舞いがある）
# 表の行順は ENTRY_POINTS 行 → ORIGIN_OTHER_ROWS の順（テンプレートの由来テーブルと一致させる）。
ORIGIN_OTHER_ROWS = (ORIGIN_ROW_CRS, ORIGIN_ROW_PRELIM, ORIGIN_ROW_CODE, ORIGIN_ROW_INHERIT,
                     ORIGIN_ROW_HUMAN_ADDED, ORIGIN_ROW_HUMAN_REMOVED, ORIGIN_ROW_UNRESOLVED_EP,
                     ORIGIN_ROW_UNKNOWN)

# シード候補表（work/seed-candidates.md）の書式。seed-preview・init・prelim-metrics が共有する。
SEED_SECTION_CANDIDATES = "## 候補"
SEED_SECTION_UNRESOLVED_EP = "## 解決できなかった ENTRY_POINT"
SEED_SECTION_UNKNOWN = "## 識別子を特定できなかった振る舞い"
SEED_CANDIDATE_COLUMNS = ("採否", "シンボル", "由来", "根拠", "ヒット（ファイル数）", "警告", "除外理由")
SEED_UNRESOLVED_EP_COLUMNS = ("指定値", "理由")
SEED_UNKNOWN_COLUMNS = ("振る舞い（CRS）", "調べた範囲")
SEED_ADOPTED = "☑"
SEED_REJECTED = "☐"
SEED_ORIGIN_ENTRY_POINTS = "ENTRY_POINTS"
SEED_ORIGIN_CRS = "CRS SP項目"
SEED_ORIGIN_PRELIM = "下調べ"
SEED_ORIGIN_CODE = "母体コードから補完"
SEED_ORIGIN_INHERIT = "継承展開"
SEED_ORIGIN_HUMAN_ADDED = "人が追加"
SEED_ORIGINS = (SEED_ORIGIN_ENTRY_POINTS, SEED_ORIGIN_CRS, SEED_ORIGIN_PRELIM, SEED_ORIGIN_CODE,
                SEED_ORIGIN_INHERIT, SEED_ORIGIN_HUMAN_ADDED)
SEED_WARN_ZERO_HIT = "未ヒット"
SEED_WARN_ZERO_AFTER_FILTER = "フィルタ後0件"
SEED_WARN_NOISY = "ヒット過多"
SEED_WARN_OVER_BUDGET = "予算超過"
SEED_WARN_SEP = "・"
# seed-preview が候補表の「## 候補」の表の直前に書く注記行の先頭（再試算で置き換える）。
SEED_TOTAL_NOTE_PREFIXES = ("> 採用シンボルの合計ヒット数:", "> ⚠️ 採用シンボルの合計ヒット数:")

# 文書化済みファイル台帳（work/documented-files.md）と累積観察メモ（work/observation-memo.md）の書式。
# seed-preview・doc-targets・prelim-metrics が同じ解析関数を共有する。
LEDGER_COLUMNS = ("ファイルパス", "モジュール", "モジュールディレクトリ", "工程", "関係する振る舞い（CRS）")
LEDGER_PHASE_PRELIM = "下調べ"
LEDGER_PHASE_ADDITIONAL = "追加下調べ"
# 人の依頼による資料の追加（/xddp-investigate document）。追加下調べの累計の上限には数えない。
LEDGER_PHASE_REQUESTED = "依頼調査"
LEDGER_PHASES = (LEDGER_PHASE_PRELIM, LEDGER_PHASE_ADDITIONAL, LEDGER_PHASE_REQUESTED)
# 依頼調査で CRS の変更対象の振る舞いとの関係を確かめられなかったファイルの「関係する振る舞い（CRS）」の値。
LEDGER_BEHAVIOR_UNCONFIRMED = "確認できず"
OBS_MEMO_SECTIONS = ("## 外部副作用", "## テスト可能性", "## 非機能特性", "## 入力源", "## 制約照合")
OBS_MEMO_FILE_COLUMN = "ファイルパス"
MODULE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")

# doc-targets が module-assignments.json の組の不正を、台帳・観察メモ由来の exit 1 と区別して返す終了コード。
EXIT_ASSIGNMENTS_INVALID = 5
# init の --seed-candidates と --symbols / --entry-point-symbols の併用（argparse の使用法エラーと同じ値）。
EXIT_USAGE = 2


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(1)


def _file_mtime(path: Path):
    """ファイルの mtime（エポック秒）。取得できない場合は None を返す。

    PLAN-20260806 Phase 3 Stage 1 §4.5(d) の「再利用波の判定」専用。計測専用の値であり
    correctness に関与しないため、取得失敗を例外として伝播させず判定不能（None）に落とす。
    """
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def _drop_classify_timer(data: dict) -> None:
    """PLAN-20260806 Phase 3 Stage 1 §4.5(c): 分類区間の開始時刻2キーを state から取り除く。

    用途は2つ。(1) commit-wave の消費後破棄、(2) search を経ない状態遷移
    （extend / set-state / 波数上限の早期 return）の後に古い開始時刻が
    残らないようにする二次防御。一次防御は commit-wave 側の波一致検証（classify_started_wave == wave）。
    """
    data.pop("classify_started_at", None)
    data.pop("classify_started_wave", None)


def _md_cell(value) -> str:
    r"""Markdown テーブルのセル値をエスケープする。

    セル内の生の `|` は列区切りと解釈され、テーブルの列数を壊す。
    ソースコード（C のビット OR `a |= b`）や正規表現の選択（`(A|B|C)`）は
    discovery-log.md のセルへ日常的に入るため、書き出し側で必ずエスケープする。
    改行も同様にセルを壊すため空白へ畳む。

    前提（読み側 _split_row との契約）: 呼び出し側は列区切りを必ず ` | ` と
    空白でパディングする。セル値の末尾が `\` の場合でも、区切りの `|` の直前は
    空白になるため、読み側の「直前が `\` でない `|` を区切りとみなす」判定が
    誤らない。この前提を崩す（パディング無しで連結する）書き出しを追加しないこと。
    """
    s = "" if value is None else str(value)
    return s.replace("|", r"\|").replace("\n", " ").replace("\r", " ")


def _split_row(line: str) -> list:
    r"""Markdown テーブル行をセルへ分割する（`_md_cell` の逆変換）。

    `specout_verify_counts.py` の同名関数と同一規約：直前が `\` でない `|` のみを区切りとみなし、
    分割後にエスケープを戻す。PLAN-20260913 で `funcmap-counts`（discovery-log.md の Wave 0
    ヒットテーブルの読み取り）用に導入。
    """
    if "|" not in line:
        return []
    cells = re.split(r"(?<!\\)\|", line)[1:-1]
    return [c.strip().replace(r"\|", "|") for c in cells]


def _split_csv(raw: str) -> list:
    if not raw:
        return []
    return [s.strip() for s in raw.split(",") if s.strip()]


def _parse_entry(entry: str):
    """エントリ文字列を (素名, スコープ) にする。スコープは MEDIUM・FILE ではファイル、CLASS ではクラス名。"""
    m = MEDIUM_RE.match(entry) or FILE_RE.match(entry) or CLASS_RE.match(entry)
    if m:
        return m.group("symbol"), m.group("scope")
    return entry, None


def _entry_scope_kind(entry: str):
    """エントリのスコープの種別（`SCOPE_MEDIUM` / `SCOPE_FILE` / `SCOPE_CLASS` / None＝修飾なし）。"""
    if MEDIUM_RE.match(entry):
        return SCOPE_MEDIUM
    if FILE_RE.match(entry):
        return SCOPE_FILE
    if CLASS_RE.match(entry):
        return SCOPE_CLASS
    return None


def _is_qualified_entry(entry: str) -> bool:
    return bool(MEDIUM_RE.match(entry) or FILE_RE.match(entry) or CLASS_RE.match(entry))


def summary_key(entry: str) -> str:
    """要約（symbol_summaries・next_symbol_summaries 等）と種類（symbol_kinds）の表の鍵。`[CLASS:…]` のエントリは
    エントリ文字列、それ以外（修飾なし・`[FILE:…]`・`[MEDIUM:…]`）は素名。specout_slice.py もこの関数を使う。"""
    if CLASS_RE.match(entry):
        return entry
    return _parse_entry(entry)[0]


def resolve_h_as(value: str, repo_path: str, exclude_patterns: list) -> str:
    """SPECOUT_SLICE_H_AS（`.h` の解析言語）の解決。`auto` は C++ のソースがあれば `cpp`、無ければ `c`。"""
    value = (value or "auto").strip()
    if value != "auto":
        return value
    return "cpp" if any(f.endswith(CPP_SOURCE_EXTS) for f in list_repo_files(repo_path, exclude_patterns)) else "c"


def is_cpp_file(rel: str, h_as: str) -> bool:
    """`[CLASS:…]` のエントリを検索するファイル（C++ として解析するファイル）か。"""
    return MAC.c_cxx_lang(rel, h_as) == "cpp"


def _format_entry(symbol: str, scope, kind: str = SCOPE_MEDIUM) -> str:
    return f"{symbol}[{kind}:{scope}]" if scope else symbol


def _validate_frontier_format(symbols: list) -> None:
    for s in symbols:
        if "[" in s or "]" in s:
            if not _is_qualified_entry(s):
                _err(f"Frontier のシンボル形式が不正です: {s!r}"
                     "（MEDIUM形式は symbol[MEDIUM:filepath]、FILE形式は symbol[FILE:filepath]、"
                     "CLASS形式は symbol[CLASS:ClassName]"
                     "〔名前空間をまたいで同じ名前のクラスがあれば symbol[CLASS:ns::ClassName]〕）")


def _kind_rank(kind) -> int:
    return KIND_PRIORITY.index(kind) if kind in KIND_PRIORITY else len(KIND_PRIORITY)


def _raise_identity(identity: dict, entry: str, value: str) -> None:
    """entry_identity を更新する。resolved は下げない。"""
    if value == LV.IDENTITY_RESOLVED:
        identity[entry] = LV.IDENTITY_RESOLVED
    else:
        identity.setdefault(entry, LV.IDENTITY_NAME_ONLY)


def _set_input_identity(data: dict, symbols: list, resolved: set, name_only: set = frozenset()) -> None:
    """外から入るエントリの同一性: `resolved` に入るものは resolved（`name_only` に入るものを除く）、
    それ以外は既存の値を保ち、無ければ name-only（由来が分からないものを resolved にしない）。"""
    identity = data.setdefault("entry_identity", {})
    for e in symbols:
        _raise_identity(identity, e, LV.IDENTITY_RESOLVED if (e in resolved and e not in name_only)
                        else LV.IDENTITY_NAME_ONLY)


def escape_symbol(sym: str) -> str:
    """Phase 0「シンボル名の正規表現エスケープ」規則。既にエスケープ済みの `\\.` は二重エスケープしない。"""
    specials = set(".+*?[](){}|^$\\")
    out = []
    i = 0
    while i < len(sym):
        c = sym[i]
        if c == "\\" and i + 1 < len(sym) and sym[i + 1] in specials:
            out.append(sym[i : i + 2])
            i += 2
            continue
        if c in specials:
            out.append("\\" + c)
        else:
            out.append(c)
        i += 1
    return "".join(out)


# 保守的事前フィルタ（PLAN-20260804 Phase 1b）用の行コメントマーカー表。
# コメントマーカーは「共通集合」ではなく拡張子から言語別に解決する（PLAN §3.2・指摘#10）。
# 理由: `#` は Python/Ruby/Shell では行コメントだが C/C++ では前処理指令（#define/#include/#ifdef）で
# 真の参照。共通集合に入れると silent に漏らす。曖昧さのない拡張子のみ登録し、未登録・曖昧拡張子
# （.m＝Objective-C(//)/Matlab(%) 等）は除外しない（安全側）。C/C++ 系は `//` のみで `#` を登録しない。
LINE_COMMENT_BY_EXT = {
    ".py": ("#",), ".rb": ("#",), ".sh": ("#",), ".bash": ("#",),
    ".yaml": ("#",), ".yml": ("#",), ".toml": ("#",),
    ".c": ("//",), ".h": ("//",), ".cpp": ("//",), ".hpp": ("//",), ".cc": ("//",),
    ".java": ("//",), ".js": ("//",), ".ts": ("//",), ".go": ("//",),
    ".rs": ("//",), ".swift": ("//",), ".kt": ("//",), ".scala": ("//",),
    ".sql": ("--",), ".lua": ("--",), ".hs": ("--",),
    ".lisp": (";",), ".el": (";",), ".clj": (";",),
    ".tex": ("%",),
}


def _is_pure_line_comment(content: str, symbol: str, ext: str) -> bool:
    """`content`（grep/rg の単一行）が「行全体が行コメントで、シンボルがコメント本文中にのみ現れる」
    かを判定する（PLAN-20260804 Phase 1b）。コメントマーカーは拡張子から言語別に解決し、未登録・
    曖昧拡張子は常に False（除外しない＝安全側）。ブロックコメント/文字列リテラルは単一行からは
    確実に判定できないため対象外（初期スコープ外）。"""
    markers = LINE_COMMENT_BY_EXT.get(ext)
    if not markers:
        return False
    stripped = content.lstrip()
    if not stripped.startswith(markers):
        return False
    marker_pos = min((content.find(m) for m in markers if m in content), default=-1)
    code_part = content[:marker_pos] if marker_pos >= 0 else ""
    # マーカー以前（コード部）にシンボルが現れないこと＝コメント本文中のみ
    return not _symbol_regex(symbol).search(code_part)


def _is_word_char(ch: str) -> bool:
    """単語文字（[A-Za-z0-9_]）なら True。`\\b` の有無を決めるために使う。"""
    return ch.isalnum() or ch == "_"


def _word_boundary(sym: str) -> str:
    """語境界付き単一シンボル正規表現（rg patternfile の1行に対応）。
    先頭・末尾が非単語文字の場合はその側の `\\b` を省略し、無音 0 ヒットを防ぐ。
    """
    esc = escape_symbol(sym)
    prefix = r"\b" if _is_word_char(sym[0]) else ""
    suffix = r"\b" if _is_word_char(sym[-1]) else ""
    return prefix + esc + suffix


def _grep_symbol_pattern(sym: str) -> str:
    """grep -E / rg に渡す1シンボル分のパターン。

    `root.field` 形式は `root.field` / `root->field`（間の空白を許す）に一致する
    `\\broot[[:space:]]*(\\.|->)[[:space:]]*field\\b` にする（索引の `_FIELD_PAIR_RE` と同じ行に一致する）。
    それ以外は `_word_boundary` と同じ。
    戻り値は POSIX の文字クラスを含むため、Python の `re` には渡さない（Python 内の判定は `_symbol_regex`）。
    """
    if ROOT_FIELD_RE.match(sym):
        root, field = sym.split(".", 1)
        return (r"\b" + escape_symbol(root) + r"[[:space:]]*(\.|->)[[:space:]]*" + escape_symbol(field) + r"\b")
    return _word_boundary(sym)


def _grep_compound(syms: list) -> str:
    """複数シンボルを1本にまとめた grep 形式の複合パターン `(A|B|C)`。
    各シンボルのパターンは `_grep_symbol_pattern` で個別に解決する。
    """
    return "(" + "|".join(_grep_symbol_pattern(s) for s in syms) + ")"


def _grep_compound_repr(syms: list) -> str:
    """複合パターンの人間可読な表示形式（ログ・pattern_repr 用）。

    全シンボルが単語文字（[A-Za-z0-9_]）で囲まれている場合は旧形式
    `\\b(alpha|beta)\\b` を返し、過去の discovery-log 表記との一貫性を保つ。
    非単語文字端シンボルや `root.field` 形式のシンボルが含まれる場合は、各シンボルのパターンを個別に表現した
    `(A|B|C)` を返し、実際の一致の範囲を表す。
    単一シンボルの場合はグループ化しない。
    """
    if not syms:
        return "()"
    if len(syms) == 1:
        return _grep_symbol_pattern(syms[0])
    # 全シンボルが両端単語文字で root.field を含まないなら旧形式を維持
    if all(_is_word_char(s[0]) and _is_word_char(s[-1]) and not ROOT_FIELD_RE.match(s) for s in syms):
        return r"\b(" + "|".join(escape_symbol(s) for s in syms) + r")\b"
    # それ以外は個別表示
    return "(" + "|".join(_grep_symbol_pattern(s) for s in syms) + ")"


# ---------------------------------------------------------------------------
# State load/save
# ---------------------------------------------------------------------------

def _default_state() -> dict:
    return {
        "state": "in-progress",
        "repo_path": "",
        "discovery_log": "",
        "cr": "",
        "repo": "",
        "backend": "auto",
        "backend_effective": "",
        "backend_fallback_logged": False,
        "current_wave": 0,
        "last_completed_wave": -1,
        "wave_write_complete": True,
        "visited": [],
        "frontier": [],
        "low_priority_frontier": [],
        "confirmed_file_count": 0,
        "exclude_patterns": [],
        "include_extensions": [],
        # 起点の波（wave_origin）から数えて調べる波の数。current_wave - wave_origin が上限に達した search で
        # 残りを打ち切り記録に残して complete にする。
        "max_wave_depth": 6,
        "wave_origin": 0,
        "max_files_per_module": 10,
        "module_catalog_file": "",
        "module_priority_map": {},
        "module_priority_computed": False,
        "module_priority_mode": "",  # "catalog" / "simple"（PLAN-20260806 Phase 2B）
        "symbol_module": {},
        "symbol_origin_map": {},
        "high_noise_symbols": [],
        "confirmed_files": {},
        # PLAN-20260804 Phase 1a: 分類済みロケーション（cross-wave dedup 用）。
        # キー形式は "{symbol}\x00{file}\x00{line_no}\x00{scope_class}"（scope_class は HIGH または MEDIUM スコープ文字列）。
        # JSON にはソート済みリストで永続化し、in-memory では set として扱う。
        "classified_locations": [],
        # PLAN-20260804 Phase 1b: 保守的事前フィルタのモード（conservative / off）。
        "hit_filter": "conservative",
        # PLAN-20260829: classifier の out-of-scope-discard 判定用スコープ要約（CRS 全文の代替）。
        # init 時に --scope-summary-file の内容を1回だけ保存し、search が毎波・毎チャンクへ複製配布する
        # （known_symbols と同一の配布パターン）。
        "scope_summary": "",
        # 人が明示指定した投入シンボル（init の --entry-point-symbols・候補表の ENTRY_POINTS／人が追加）。
        # search の未ヒット投入シンボル検出で、wave 1 以降の検出対象を伝播由来の frontier から区別する。
        "entry_point_symbols": [],
        # 1波の予算（dedup・フィルタの後のヒット数。0 は無制限）と、LLM 分類に回すヒットの上限。
        "wave_hit_budget": 10000,
        "llm_hit_budget": 160,
        # 判定エンジン（slice / rule）と、その判定に使う設定。init の値で固定する（switch-engine を除く）。
        "slice_engine": "rule",
        "engine_exts": [],
        "slice_ignore_calls": "",
        "slice_h_as": "c",
        # 打ち切り記録 [{wave, reason, symbol, hits, from?}]（「## 打ち切り記録」の単一情報源）。
        "truncated": [],
        # 関数シンボルの要約 {symbol: {returns, out, globals, side, closure}} と、シンボルが関数か値か。
        "symbol_summaries": {},
        "symbol_kinds": {},
        # シード関数が書くグローバル（シードの診断に混ぜない）と、要約の取り込みが済んでいないシード。
        "seed_globals": [],
        # シードのグローバルのうち、投入済みのシードでもあるもの（派生元は seed-global(X) になるので、別に残す）。
        "seed_globals_also_seed": [],
        "seed_summary_pending": [],
        # シードが偽陽性・out-of-scope-discard 以外でヒットしたファイル（CR の規模の判定に使う）と、
        # そのファイルごとのヒット行数（追加下調べの対象を上限で絞るときの順序に使う）。
        "seed_direct_files": [],
        "seed_direct_hits": {},
        # ヒットがすべて false-positive だったため確定ファイルにしなかったファイル（{ファイル: 最初に現れた波}）。
        "false_positive_files": {},
        # エントリの同一性 {エントリ: resolved | name-only}（値の無いエントリは name-only とみなす）。
        "entry_identity": {},
    }


def _md_path_for(json_path: Path) -> Path:
    return json_path.with_suffix(".md") if json_path.suffix == ".json" else json_path.parent / "checkpoint.md"


def _render_md(data: dict) -> str:
    lines = [
        "# BFS Checkpoint",
        "",
        "> このファイルは `specout_bfs.py` が `bfs-state.json` から生成する人可読ビューです。",
        "> 直接編集せず `merge-frontier`/`extend`/`switch-engine` 等の専用サブコマンドを使用してください。",
        "",
        f"**状態：** {data['state']}",
        f"**現在 Wave 番号：** {data['current_wave']}",
        f"**最終完了 Wave：** {data['last_completed_wave']}",
        f"**Wave 書き込み完了：** {'true' if data['wave_write_complete'] else 'false'}",
        f"**確定ファイル数：** {data['confirmed_file_count']}",
        f"**除外パターン：** {','.join(data['exclude_patterns'])}",
        f"**投入シンボル（ENTRY_POINTS）：** {','.join(data.get('entry_point_symbols') or [])}",
        f"**最大波数：** {data.get('max_wave_depth', 6)}",
        f"**探索の起点の波：** {data.get('wave_origin', 0)}",
        f"**1波の予算：** {data.get('wave_hit_budget', 0)}",
        f"**LLM 分類の上限：** {data.get('llm_hit_budget', 0)}",
        f"**判定エンジン：** {data.get('slice_engine') or 'rule'}",
        f"**判定エンジンの対象拡張子：** {','.join(data.get('engine_exts') or [])}",
        f"**影響なしとみなす呼び出し（参考表示。import は slice-ignore-calls.txt から復元）：** "
        f"{data.get('slice_ignore_calls') or ''}",
        f"**.h の解析言語：** {data.get('slice_h_as') or 'c'}",
        f"**シードのグローバル：** {','.join(data.get('seed_globals') or [])}",
        f"**シードのグローバルのうち投入シンボル：** {','.join(data.get('seed_globals_also_seed') or [])}",
        f"**シード要約の取り込み待ち：** {','.join(data.get('seed_summary_pending') or [])}",
        f"**打ち切り記録の件数：** {len(data.get('truncated') or [])}",
        f"**シードの直接参照ファイル数：** {len(data.get('seed_direct_files') or [])}",
        f"**判定で関係なしとしたファイル数：** {len(data.get('false_positive_files') or {})}",
        f"**名前の一致のみの確定ファイル数：** {_name_only_file_count(data)}",
        "",
        "## Visited",
        "",
    ]
    lines.extend(data["visited"] if data["visited"] else ["(なし)"])
    lines.append("")
    lines.append("## Frontier")
    lines.append("")
    lines.extend(data["frontier"] if data["frontier"] else ["(なし)"])
    lines.append("")
    if data.get("low_priority_frontier"):
        lines.append("## Low Priority Frontier（MODULE_PRIORITY_LOW 退避分）")
        lines.append("")
        lines.extend(data["low_priority_frontier"])
        lines.append("")
    return "\n".join(lines)


def _name_only_file_count(data: dict) -> int:
    return sum(1 for info in (data.get("confirmed_files") or {}).values()
               if info.get("identity") != LV.IDENTITY_RESOLVED)


def _write_state(json_path: Path, data: dict) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    md_path = _md_path_for(json_path)
    with open(md_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(_render_md(data))


def _load_state(json_path: Path) -> dict:
    if not json_path.exists():
        _err(f"bfs-state.json が見つかりません: {json_path}（init を実行してください）")
    return json.loads(json_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# discovery-log.md rendering
# ---------------------------------------------------------------------------

def _format_origin_cell(symbols: list, empty: str) -> str:
    return ", ".join(f"`{_md_cell(s)}`" for s in symbols) if symbols else empty


def _origin_section_skeleton(entry_point_symbols: list, filled: dict = None) -> str:
    """`ORIGIN_HEADING` セクション（9行）。ENTRY_POINTS 行は `entry_point_symbols` で埋め、他の行は
    `ORIGIN_NONE_CELL` とする。`filled`（{行名: (シンボル欄, 備考欄)}。`_origin_rows_from_seeds` の戻り値）を
    渡すと、その行を上書きする（init --seed-candidates）。"""
    cells = {ORIGIN_ROW_ENTRY_POINTS: (_format_origin_cell(entry_point_symbols, ORIGIN_EMPTY_CELL), "—")}
    cells.update({name: (ORIGIN_NONE_CELL, "—") for name in ORIGIN_OTHER_ROWS})
    cells.update(filled or {})
    rows = [f"| {name} | {cells[name][0]} | {cells[name][1]} |"
            for name in (ORIGIN_ROW_ENTRY_POINTS,) + ORIGIN_OTHER_ROWS]
    return (f"{ORIGIN_HEADING}\n\n| 由来 | シンボル | 備考 |\n|---|---|---|\n"
            + "\n".join(rows) + "\n\n")


LEGEND_BODY = """> 本ログの表のセルに書く種別・派生元・判定の値の意味。

| 箇所 | 値 | 意味 |
|---|---|---|
| ヒット表「伝播種別」 | `false-positive` | 偽陽性（コメント・文字列の中・goto のラベル名・プロトタイプ宣言の引数名等）。伝播しない。この判定だけのファイルは確定ファイルにせず、「## 判定で関係なしとしたファイル（false-positive のみ）」に記録する。スライス判定の偽陽性のうち、名前が同じだけの別の名前と構文・言語の規則で決まったものは判定の注記（classification の note）に理由を書く: `member-name`＝構造体のメンバー名・属性名（C と Python。変数のシンボル）／`shadowed-local`＝同じ名前のローカル変数・引数のある関数の中（変数のシンボル）／`param-name`＝引数の宣言子の名前（変数のシンボル）／`other-static`＝ヒットしたファイル自身の static 等（内部リンケージ）の同じ名前（修飾なしのエントリ。シードを除く）／`other-class`＝C++ の `name[CLASS:X]` のエントリで、受け手のクラスが X と関係の無いクラス（兄弟・無関係のクラス・リポジトリの外の型）と決まった出現、メソッドのエントリで変数・引数の名前（宣言子・同じ名前のローカル変数・呼ばずに参照するデータメンバー）の出現、またはメソッド・メンバー変数になりえない出現（名前空間・列挙・`::` で修飾した名前、修飾子・名前空間・列挙子の名前、自由関数の宣言・定義の名前、メソッドでない関数の中の修飾なしの名前） |
| ヒット表「伝播種別」 | `propagation-direct` | LLM 分類: 制御フロー・データフロー（含む関数・代入先等を次の波で追う） |
| ヒット表「伝播種別」 | `propagation-argument` | LLM 分類: 呼ばれる側の引数として伝播（スコープ限定で追う） |
| ヒット表「伝播種別」 | `propagation-return` | LLM 分類: 戻り値・外部公開として伝播 |
| ヒット表「伝播種別」 | `out-of-scope-discard` | LLM 分類: CR のスコープ外として廃棄 |
| ヒット表「伝播種別」 | `slice(escape=…)` | スライス判定: 影響が関数の外へ出る経路。`return`・`exception`・`out`（出力引数・this/self）・`heap`・`state`（static ローカル）・`unknown`（解析不能）・`closure` は呼び出し元（含む関数）を、`global` は書き込んだグローバル変数（`root.field`）の読み手を次の波で追う |
| ヒット表「伝播種別」 | `slice(file-scope=…)` | スライス判定: 関数の外のヒットから値を伝播させる。`macro-def`＝マクロ定義の本体（マクロ名を追う）／`global-init`＝グローバル変数の初期化子（変数名を追う）／`module/class-assign`＝Python のモジュール・クラス本体の代入（代入先を追う） |
| ヒット表「伝播種別」 | `slice(none=…)` | スライス判定: 伝播しない。`no-escape`＝影響が関数内で閉じる／`write-only`＝上書きされて読まれない／`self-def`＝関数の定義そのもの（宣言部）／`file-scope`＝関数の外の宣言／`neutralized-macro`＝構文解析の前に置き換えたマクロ（宣言を飾るマクロ・名前空間マクロ・空にした組のマクロ）自体の使用箇所（ファイルを確定し、次の波へは送らない） |
| ヒット表「伝播種別」 | `rule(enclosing)` | 規則判定: ヒット行を含む関数を次の波で追う |
| ヒット表「伝播種別」 | `rule(none=…)` | 規則判定: 伝播しない（`self-def`＝関数の宣言部／`file-scope`＝関数の外） |
| ヒット表「同一性」 | `resolved` | シードから名前の解決（static・`extern`・定義が1件。C++ の `name[CLASS:X]` は受け手のクラスが X・その派生クラス・virtual の基底クラスと決まった。X は名前空間をまたいで同じ名前のクラスがあれば `名前空間::X`〔名前空間に属さないクラスは `::X`〕）で区別できた経路でたどり着いたヒット |
| ヒット表「同一性」 | `name-only` | 名前の一致のみ（同名の定義が複数・規則判定・LLM 分類・`extern` の見えない定義・受け手のクラスを決められない出現を経由した）。別物の可能性がある。到達は削除しない |
| ヒット表「同一性」 | `—` | 偽陽性 |
| ヒット表「派生元」 | `seed(X)` | 第0波でシードとして投入したシンボル X のヒット |
| ヒット表「派生元」 | `seed-global(X)` | シード関数が書くグローバル X のヒット（スライス判定の要約から求めた） |
| ヒット表「派生元」 | `W{n}-R{m}` | このシンボルを次の波へ送った前の波の行ID |
| ヒット表「派生元」 | `unknown-origin` | 派生元を特定できない（人が直接 frontier に加えた等） |
| 実行コマンド一覧「種別」 | `HIGH-compound` | 全域を検索する複合コマンド（スコープ〔ファイル〕を限定した検索の種別は確信度の値をそのまま書く） |
| 実行コマンド一覧「種別」 | `FILE` | `symbol[FILE:filepath]`（そのファイルの中でしか参照できない static 等の名前）を、そのファイルの中だけで検索するコマンド。確定ファイルの確信度は HIGH |
| 実行コマンド一覧「種別」 | `CLASS` | `symbol[CLASS:ClassName]`（C++ のメソッド・メンバー変数。ClassName は名前空間をまたいで同じ名前のクラスがあれば `ns::ClassName`〔名前空間に属さないクラスは `::ClassName`〕）を、C++ として解析するファイルで素の名前で検索するコマンド（同じ素の名前のエントリは1回の検索の結果をエントリごとに複製する）。判定でクラスを絞る。確定ファイルの確信度は HIGH |
| 実行コマンド一覧・件数一致検証「ヒット行数（生）」列 | 件数 | 1行に検索したシンボルが複数あれば、シンボルごとに1件と数える（ヒット表の行も同じ） |
| 件数一致検証「一致」 | `✅` / `✅ excluded(…)` | 生ヒット＝記録＋dedup除外＋フィルタ除外＋noise-collapse除外（括弧内は除外の内訳） |
| 件数一致検証「一致」 | `⚠️ mismatch(raw=…,recorded=…,excluded=…)` | 件数が一致しない（記録の欠落の疑い） |
| 件数一致検証「一致」 | `➖ discarded(case-a)` | 同名シンボル・異スコープのケースA で廃棄したコマンド（照合の対象外） |
| 件数一致検証「フィルタ除外」列 | 件数 | 保守的フィルタ（行コメント）と、1波の予算（`hit-budget` / `llm-budget`）で除いた件数の合計。予算で除いた行は「## フィルタ除外一覧」ではなく「## 打ち切り記録」にシンボル単位で記録する |
| 同名シンボル・異スコープ重複ログ「ケース」 | `case-a` / `case-b` / `case-c` | HIGH へ昇格／どのスコープにもヒットなし／スコープ内の参照のみ |
| 同名シンボル・異スコープ重複ログ「処置」 | `promote-high; discard=…` / `manual-check` / `keep-visited` | HIGH へ昇格して列挙したスコープの検索結果を廃棄／手動確認を推奨／両エントリを visited に保持（伝播なし） |
| 打ち切り記録「理由」 | `hit-budget` | 1波の予算（`SPECOUT_WAVE_HIT_BUDGET`）を超えたため、優先順位の低いシンボルの判定を打ち切った |
| 打ち切り記録「理由」 | `llm-budget` | LLM 分類の上限（`SPECOUT_LLM_HIT_BUDGET`）を超えたため、LLM 分類に回るヒットを打ち切った |
| 打ち切り記録「理由」 | `wave-limit` | 波数上限（`SPECOUT_MAX_WAVE_DEPTH`）に達したため、残りのシンボルを検索しなかった |
| grep未対応パターン「パターン種別」 | `parse-artifact` | スライス判定・規則判定: 構文解析の誤りで言語の予約語（`namespace`・`class` 等）が含む関数・次の波のシンボルになった箇所。予約語は次の波へ送らない（含む関数の本当の呼び出し元を追えていない可能性がある）。ファイルと予約語の組ごとに1行、注記に件数 |
"""


def _backend_desc(effective: str) -> str:
    if effective == "index":
        delegate = "rg" if shutil.which("rg") else "grep"
        return f"index（識別子索引。索引で引けないシンボルは {delegate}）"
    if effective == "grep":
        return "grep -rn -E"
    return effective or "(未解決)"


def _engine_desc(engine: str, engine_exts: list) -> str:
    exts = ",".join(engine_exts) if engine_exts else "(なし)"
    label = "slice（スライス判定・tree-sitter）" if engine == "slice" else "rule（規則判定・標準ライブラリ）"
    return f"{label}: {exts}／LLM 分類: 上記以外の拡張子"


def _preprocess_line(engine: str, preprocess) -> str:
    """「## 探索設定」の置き換えたマクロの行（判定エンジンが slice のときは state の preprocess の件数）。"""
    if engine != "slice" or not preprocess:
        return "- 置き換えたマクロ: —（規則判定では置き換えない）"
    return (f"- 置き換えたマクロ: {preprocess.get('neutralized_macros', 0)} 件"
            f"（名前空間 {preprocess.get('namespace', 0)}・宣言を飾る {preprocess.get('decorator', 0)}"
            f"・空にした組 {preprocess.get('empty_pair', 0)}）")


def _discovery_log_header(cr: str, repo: str, today: str, exclude_patterns: list,
                           include_extensions: list, max_wave_depth: int, initial_symbols: list,
                           entry_point_symbols: list = None, origin_rows: dict = None,
                           backend_effective: str = "", slice_engine: str = "rule",
                           engine_exts: list = None, warnings: list = None, preprocess: dict = None) -> str:
    excl = ",".join(exclude_patterns) if exclude_patterns else "(なし)"
    incl = ",".join(include_extensions) if include_extensions else "(全ファイル対象)"
    # 由来は独立セクション `## 投入シンボルの由来` に記録する（--seed-candidates 指定時は候補表から全行、
    # 未指定時は ENTRY_POINTS 行のみ）。初期シンボルの一覧には由来を併記しない。
    symbol_lines = "\n".join(f"  - `{s}`" for s in initial_symbols) or "  - （未設定）"
    warning_lines = "".join(f"> ⚠️ {w}\n" for w in (warnings or []))
    return (
        f"# Discovery Log — {cr} / {repo}\n\n"
        f"{SEARCH_SETTINGS_HEADING}\n"
        f"- 開始日時: {today}\n"
        f"- 検索ツール: {_backend_desc(backend_effective)}\n"
        "- 検索対象: プロダクションコードのみ\n"
        f"- 除外パターン: {excl}\n"
        f"- 検索拡張子: {incl}（空の場合は全ファイル対象）\n"
        f"- 最大波数: {max_wave_depth}（探索の起点の波から数えて {max_wave_depth} 波。"
        "上限到達時は打ち切り記録を残して自動完了）\n"
        f"- 判定先: {_engine_desc(slice_engine, engine_exts or [])}\n"
        f"{_preprocess_line(slice_engine, preprocess)}\n"
        "- ⚠️ MEDIUM スコープ限定の既知制約: `param[MEDIUM:src/process.py]` は指定ファイル内のみ検索する。\n"
        "  同スコープ外でインポート・再利用されている同名シンボルは検出されない。\n"
        "  MEDIUM ヒットファイルが他ファイルへ公開 API としてエクスポートしている場合は手動確認すること。\n"
        "- `name[FILE:src/a.c]` はそのファイルの中でしか参照できない名前（static・無名名前空間・そのファイルで定義した\n"
        "  マクロ、extern の宣言が見えない定義）であり、指定ファイルの中だけを検索する。\n"
        "- `name[CLASS:X]` は C++ のクラス X（名前空間をまたいで同じ名前のクラスがあれば `名前空間::X`）のメソッド・メンバー変数であり、C++ として解析するファイルを素の名前で検索し、\n"
        "  判定で受け手のクラスが X と関係するものだけを残す。\n"
        "- 初期シンボル（Wave 0）:\n"
        f"{symbol_lines}\n\n"
        f"{warning_lines + chr(10) if warning_lines else ''}"
        r"> **セル記法:** 本ログのテーブルのセル値に含まれる `|` は、Markdown の列区切りと" "\n"
        r"> 衝突するため `\|` にエスケープして記録されている（`specout_bfs.py` の `_md_cell()`）。" "\n"
        r"> セル値を他の成果物へ転記する際は `\|` を `|` に戻すこと。" "\n"
        r"> `\|` は元のソースコード／正規表現では単なる `|` である。" "\n\n"
        f"{LEGEND_HEADING}\n\n{LEGEND_BODY}\n"
        f"{_origin_section_skeleton(entry_point_symbols or [], origin_rows)}"
        f"{GREP_UNSUPPORTED_HEADING}\n"
        "| パターン種別 | 根拠（CRS/コードより） | 確認状況 |\n"
        "|---|---|---|\n"
    )


def _append_to_file(path: Path, text: str) -> None:
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    if existing and not existing.endswith("\n"):
        existing += "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(existing + text)


def _truncate_wave_section(log_path: Path, wave: int) -> None:
    """再開時、書きかけの Wave セクション以降を切り捨てる（クラッシュ再開の重複防止）。"""
    if not log_path.exists():
        return
    text = log_path.read_text(encoding="utf-8")
    heading = f"## Wave {wave}"
    idx = text.find(heading)
    if idx == -1:
        return
    with open(log_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text[:idx].rstrip("\n") + "\n")


def _split_hits_into_chunks(hits: list, chunk_size: int) -> list:
    """PLAN-20260806 Phase 3 Stage 2 §4.5(b): ファイル単位グルーピング＋貪欲詰めでチャンク分割する。
    同一ファイルのヒットは同一チャンクに入れる（1ファイルのヒット数が chunk_size を超える場合は
    当該ファイル単独でチャンク化する）。全 line_id はちょうど1チャンクに属する（重複・欠落なし）。
    分割条件を満たさない場合（chunk_size <= 0 または len(hits) <= chunk_size）も
    必ず1件（空でも1件）返す＝呼び出し側に分岐を作らない統一契約。"""
    if chunk_size <= 0 or len(hits) <= chunk_size:
        return [hits]
    file_order = []
    group_by_file = {}
    for h in hits:
        key = h["file"]
        if key not in group_by_file:
            group_by_file[key] = []
            file_order.append(key)
        group_by_file[key].append(h)
    chunks = []
    current = []
    for key in file_order:
        group = group_by_file[key]
        if current and len(current) + len(group) > chunk_size:
            chunks.append(current)
            current = []
        current.extend(group)
    if current:
        chunks.append(current)
    return chunks or [[]]


def _append_unsupported_patterns(log_path: Path, entries: list) -> None:
    """PLAN-20260806 Phase 3 Stage 2 §4.5(e): `GREP_UNSUPPORTED_HEADING` 直下のテーブル末尾
    （次の `## ` 見出しまたは `---` の手前）へ、classifier が報告した grep未対応パターンを
    重複なく挿入する。書き手を commit-wave（単一）に集約するための「セクション内挿入」ヘルパであり、
    `_upsert_confirmed_files_section`（末尾へ再構築する方式）とは異なりヘッダ部の位置を保つ。
    `entries`: [{"pattern", "location", "note"(optional)}, ...]。重複判定キーは (pattern, location)。"""
    if not entries:
        return
    text = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    idx = text.find(GREP_UNSUPPORTED_HEADING)
    if idx == -1:
        return  # 旧形式ログ等でセクション自体が無ければ no-op（安全側）
    search_from = idx + len(GREP_UNSUPPORTED_HEADING)
    next_heading = text.find("\n## ", search_from)
    next_dash = text.find("\n---", search_from)
    boundaries = [b for b in (next_heading, next_dash) if b != -1]
    end = min(boundaries) if boundaries else len(text)
    section_text = text[idx:end]
    existing_keys = set()
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or stripped.startswith("|---"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) == 3 and cells[0] != "パターン種別":
            # 根拠列は "{location}（{note}）" 形式で note が連結されているため、
            # location のみを dedup キーへ用いる。location は "（" を含まない想定:
            # init 経由（seed-unsupported.json）は write-seed-candidates が正規化した値で、形式は種別により
            # 識別子・ファイルパス・要求 ID。commit-wave 経由は classifier またはスライス判定（specout_slice.py）が
            # 報告する {file}:{line}（正規化しない）。
            existing_keys.add((cells[0], cells[1].split("（")[0]))
    new_lines = []
    seen = set()
    for e in entries:
        pattern = e["pattern"]
        location = e["location"]
        note = e.get("note") or ""
        key = (_md_cell(pattern), location)
        if key in existing_keys or key in seen:
            continue
        seen.add(key)
        evidence = f"{location}（{note}）" if note else location
        new_lines.append(f"| {_md_cell(pattern)} | {_md_cell(evidence)} | ⬜ 未確認 |")
    if not new_lines:
        return
    text = text[:end] + "\n" + "\n".join(new_lines) + text[end:]
    with open(log_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _section_end(text: str, start: int) -> int:
    """`start` 以降で次の `\\n## ` または `\\n---` の位置（無ければ末尾）。
    `_append_unsupported_patterns` と同じ境界規則。"""
    boundaries = [b for b in (text.find("\n## ", start), text.find("\n---", start)) if b != -1]
    return min(boundaries) if boundaries else len(text)


def _upsert_section(log_path_str: str, heading: str, body: str) -> None:
    """discovery-log.md の `heading` セクションを `body` で置換する（冪等な upsert）。

    - `log_path_str` が空文字列、またはファイルが存在しない場合は no-op。
      引数を `Path` で受けないのは、`Path("")` が `Path(".")` へ正規化されて `.exists()` が
      True になり、`read_text()` が `IsADirectoryError` になるため。
    - セクションが既にある場合: `heading` 行から次の `\\n## ` または `\\n---` の手前までを置換する。
    - セクションが無い場合: `GREP_UNSUPPORTED_HEADING` の直前に挿入する。同見出しが無い旧形式ログでは no-op。
    - `body` が空文字列の場合: 当該セクションを削除する。

    EOF へ追記しないのは、`cmd_search` が同一波で EOF へ書くバックエンド警告・パース不能ヒット警告を
    次回の置換で巻き込んで消さないため。append ではなく upsert とするのは、再 search を冪等に保つため。
    """
    if not log_path_str:
        return
    log_path = Path(log_path_str)
    if not log_path.is_file():
        return
    text = log_path.read_text(encoding="utf-8")
    section = heading + "\n\n" + body.strip("\n") + "\n" if body else ""
    idx = text.find(heading + "\n")
    if idx == -1 and text.endswith(heading):
        idx = len(text) - len(heading)
    if idx != -1:
        end = _section_end(text, idx + len(heading))
        if section:
            new_text = text[:idx] + section + text[end:]
        else:
            rest = text[end:].lstrip("\n")
            new_text = text[:idx] + rest if rest else text[:idx].rstrip("\n") + "\n"
    else:
        if not section:
            return
        anchor = text.find(GREP_UNSUPPORTED_HEADING)
        if anchor == -1:
            return
        new_text = text[:anchor] + section + "\n" + text[anchor:]
    if new_text != text:
        with open(log_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)


def _zero_hit_heading(wave: int) -> str:
    """波ごとに独立した見出しを返す。

    `cmd_search` は state に対して読み取り専用であり検出結果を state へ持ち越せないため、
    単一見出しにすると後続波の upsert が前の波の記録を消してしまう。見出しを分ければ
    各波の upsert は互いに独立で、同一波の再 search に対してのみ冪等に上書きされる。
    """
    return ZERO_HIT_HEADING_FMT.format(n=wave)


def _zero_hit_section_body(zero_raw: list, zero_after_filter: list, entry_syms: set) -> str:
    """未ヒットが1件もない場合は空文字列を返す（＝ _upsert_section がセクションを削除する）。

    データ行・注記のいずれにも `MEDIUM` の語を書かない（`xddp_review_brief.py` の
    `_extract_markers` が全行の `MEDIUM` を確信度マーカーとして計上するため）。"""
    if not zero_raw and not zero_after_filter:
        return ""

    def _origin(sym: str) -> str:
        return "ENTRY_POINTS" if sym in entry_syms else "CRS等"

    lines = [
        "> この波で投入されたシンボルのうち、母体コードにヒットしなかったものの一覧。",
        "> CRS の識別子の誤字・旧名称、マクロ／リフレクション経由の参照、または本当に不要な",
        "> シンボルのいずれかである。工程は停止しない。",
        "> 「フィルタ後0件」には、同名シンボルがスコープ限定エントリとしても投入されていた場合に",
        "> その除外分が混入することがある。",
        "",
        "| 投入シンボル | 由来 | 区分 | 想定される原因 |",
        "|---|---|---|---|",
    ]
    for sym in zero_raw:
        cause = "母体に当該名称が存在しない（誤字・旧名称）／マクロ・リフレクション経由"
        if sym in entry_syms:
            cause += "。由来が ENTRY_POINTS かつマルチリポジトリの場合は他リポジトリ向けの指定である可能性がある"
        lines.append(f"| `{_md_cell(sym)}` | {_origin(sym)} | 生ヒット0件 | {cause}（要確認） |")
    for sym in zero_after_filter:
        lines.append(
            f"| `{_md_cell(sym)}` | {_origin(sym)} | フィルタ後0件 | 生ヒットはあったが全件が行コメント除外・"
            f"過去波 dedup で除外された（`## フィルタ除外一覧` を参照）（要確認） |"
        )
    return "\n".join(lines) + "\n"


def _noisy_seed_heading(wave: int) -> str:
    """波ごとに独立した見出しを返す（未ヒット投入シンボルと同じく、後続波の upsert が前の波の記録を消さないため）。"""
    return NOISY_SEED_HEADING_FMT.format(n=wave)


def _noisy_seed_section_body(noisy: list, all_noisy: bool, entry_syms: set, limit: int) -> str:
    """ヒット過多が1件もない場合は空文字列を返す（＝ _upsert_section がセクションを削除する）。

    見出し行は _upsert_section が付けるため含めない。データ行・注記のいずれにも `MEDIUM` の語を書かない
    （`xddp_review_brief.py` の `_extract_markers` が全行の `MEDIUM` を確信度マーカーとして計上するため）。"""
    if not noisy:
        return ""
    lines = [
        f"> この波で投入されたシンボルのうち、ヒットしたファイル数が上限（{limit}）を超えたもの（多数のファイルに",
        "> ヒットした）の一覧。一般語（識別子ではない語）がシードに混入している可能性がある。",
        "> LLM 分類に回るヒット（関数の範囲を決定的に取れない言語）は代表行に縮退され、代表行以外の行を起点とする",
        "> 次の波への伝播は起きない（ヒットしたファイル自体は確定ファイル一覧に記録される）。工程は停止しない。",
        "> 「由来」列の「CRS等」は ENTRY_POINTS 以外（CRS・母体からの補完・継承展開）を指す。"
        "内訳は `## 投入シンボルの由来` を参照。",
        "",
    ]
    if all_noisy:
        lines += ["> ⚠️ 投入シンボルの全件がヒット過多です。この探索は変更対象を特定できていない可能性が高い（要確認）。", ""]
    lines += ["| 投入シンボル | 由来 | ヒットファイル数 | 想定される原因 |", "|---|---|---|---|"]
    for n in noisy:
        origin = "ENTRY_POINTS" if n["symbol"] in entry_syms else "CRS等"
        lines.append(f"| `{_md_cell(n['symbol'])}` | {origin} | {n['file_count']} | "
                     "一般語・汎用名のためシードとして機能していない／本当に広く使われる識別子（要確認） |")
    return "\n".join(lines) + "\n"


def _confidence_label(kind: str) -> str:
    return "HIGH" if kind in (LV.KIND_HIGH, LV.KIND_FILE, LV.KIND_CLASS) else "MEDIUM"


def _upsert_truncation_section(log_path_str: str, data: dict) -> None:
    """「## 打ち切り記録」を state の truncated から作り直す（state が単一情報源。0件ならセクションを消す）。"""
    entries = data.get("truncated") or []
    if not entries:
        _upsert_section(log_path_str, TRUNCATION_HEADING, "")
        return
    lines = [
        "> 波数上限・1波の予算・検索ツールの制約で、判定・検索を打ち切ったシンボルの一覧（理由は「## 凡例」）。",
        "> `wave-limit` は `SPECOUT_MAX_WAVE_DEPTH` を上げて `/xddp-04-specout {CR}` を再実行すると続きから探索する。",
        "> `hit-budget` / `llm-budget` のシンボルを追う場合は `/xddp-investigate {CR} ripple --adopt {シンボル}` で新しい調査として追う。",
        "",
    ]
    lines += ["| 波 | 理由 | シンボル | ヒット数 |", "|---|---|---|---|"]
    for t in entries:
        hits = "-" if t.get("hits") is None else str(t["hits"])
        lines.append(f"| Wave {t.get('wave')} | {_md_cell(t.get('reason'))} | `{_md_cell(t.get('symbol'))}` | {hits} |")
    _upsert_section(log_path_str, TRUNCATION_HEADING, "\n".join(lines) + "\n")


def _budget_seed_section_body(items: list, all_truncated: bool, entry_syms: set, budget: int) -> str:
    """予算で丸ごと打ち切った投入シンボルの一覧。無ければ空文字列（＝セクションを消す）。"""
    if not items:
        return ""
    lines = [
        f"> この波で投入されたシンボルのうち、1波の予算（{budget}）に収まらず判定を丸ごと打ち切ったものの一覧。",
        "> CR の変更対象そのものが一度も追われないまま探索が進んでいる可能性がある。工程は停止しない。",
        "> 追う場合は `SPECOUT_WAVE_HIT_BUDGET` を上げて状態ファイルから作り直すか、より具体的なシンボルを",
        "> `/xddp-investigate {CR} ripple --adopt {シンボル}` で新しい調査として追う。",
        "",
    ]
    if all_truncated:
        lines += ["> ⚠️ 投入シンボルの全件が打ち切られました。この探索は変更対象を追えていない可能性が高い（要確認）。", ""]
    lines += ["| 投入シンボル | 由来 | ヒット数 |", "|---|---|---|"]
    for it in items:
        origin = "ENTRY_POINTS" if it["symbol"] in entry_syms else "CRS等"
        lines.append(f"| `{_md_cell(it['symbol'])}` | {origin} | {it['hits']} |")
    return "\n".join(lines) + "\n"


def _rebuild_tail_section(log_path: Path, heading: str, section: list) -> None:
    """見出し `heading` の節を（あれば）取り除き、ファイルの末尾へ作り直す。見出しは行頭の行全体で探す
    （凡例などの文中に同じ見出しの文字列が現れるため）。"""
    text = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    m = re.search(r"(?m)^" + re.escape(heading) + r"[ \t]*$", text)
    if m:
        idx = m.start()
        end = text.find("\n## ", m.end())
        end_dash = text.find("\n---", m.end())
        boundaries = [b for b in (end, end_dash) if b != -1]
        end = min(boundaries) if boundaries else len(text)
        text = text[:idx] + text[end:].lstrip("\n")
    with open(log_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n\n" + "\n".join(section) + "\n")


def _upsert_confirmed_files_section(log_path: Path, data: dict) -> None:
    """Step 3「確定ファイル一覧の書き出し」相当。commit-wave のたびに全体を末尾へ再構築する。"""
    section = [CONFIRMED_FILES_HEADING, "",
               f"> ヒットがすべて `false-positive` のファイルは含めない（「{FALSE_POSITIVE_FILES_HEADING}」に記録する）。",
               "",
               r"> **セル記法:** 本ログのテーブルのセル値に含まれる `|` は、Markdown の列区切りと",
               r"> 衝突するため `\|` にエスケープして記録されている（`specout_bfs.py` の `_md_cell()`）。",
               r"> セル値を他の成果物へ転記する際は `\|` を `|` に戻すこと。",
               r"> `\|` は元のソースコード／正規表現では単なる `|` である。",
               "",
               "> 「同一性」が `name-only` のファイルは名前の一致のみでたどり着いた（別物の可能性がある）。",
               "",
               "| ファイル | 発見波 | 最高確信度 | 同一性 | ドキュメント化 |", "|---|---|---|---|---|"]
    for path_, info in sorted(data["confirmed_files"].items()):
        section.append(f"| {_md_cell(path_)} | Wave {info['wave']} | {info['confidence']} | "
                       f"{info.get('identity') or LV.IDENTITY_NAME_ONLY} | ⬜ 未 |")
    section.append("")
    _rebuild_tail_section(log_path, CONFIRMED_FILES_HEADING, section)


def _upsert_false_positive_files_section(log_path: Path, data: dict) -> None:
    """ヒットがすべて false-positive だったファイルの節。確定ファイルの節の後に呼び、その後ろへ再構築する。"""
    section = [FALSE_POSITIVE_FILES_HEADING, "",
               "> ヒットがすべて `false-positive`（コメント・文字列の中等）だったため、確定ファイルにしなかったファイル。",
               "> 後の波で `false-positive` 以外の判定でヒットしたファイルは、確定した波及ファイル一覧へ移る。",
               ""]
    fp_files = data.get("false_positive_files") or {}
    if fp_files:
        section += ["| ファイル | 波 |", "|---|---|"]
        section += [f"| {_md_cell(path_)} | Wave {w} |" for path_, w in sorted(fp_files.items())]
    else:
        section.append("なし")
    section.append("")
    _rebuild_tail_section(log_path, FALSE_POSITIVE_FILES_HEADING, section)


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------

def cmd_init(args) -> None:
    seed_mode = getattr(args, "seed_candidates", None) is not None
    if seed_mode and (args.symbols is not None or getattr(args, "entry_point_symbols", None) is not None):
        print("--seed-candidates は --symbols・--entry-point-symbols と併用できません"
              "（初期シンボルと ENTRY_POINTS は候補表から導出します）", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    entry_identity = getattr(args, "entry_identity", None) or LV.IDENTITY_RESOLVED
    if seed_mode and entry_identity != LV.IDENTITY_RESOLVED:
        print("--seed-candidates では --entry-identity に resolved 以外を指定できません"
              "（候補表のシードは名前を解決したもの）", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    json_path = Path(args.path)
    if json_path.exists():
        _err(f"bfs-state.json が既に存在します: {json_path}（同じシードでやり直す場合は run-reset〔initial・cross-* は run-remove〕で探索の状態を退避してください）")
    origin_rows = None
    if seed_mode:
        # 状態ファイル・discovery-log を書く前に候補表・未対応パターンをすべて検証する（途中で失敗して
        # 片方だけが残ると、次回の init が「既に存在」で止まるため）。
        if Path(args.discovery_log).exists():
            _err(f"discovery-log.md が既に存在します: {args.discovery_log}"
                 "（--seed-candidates は新規の discovery-log にのみ由来テーブルを書けます。"
                 "前回の残骸を削除してから init を実行してください）")
        seeds = _parse_seed_candidates(Path(args.seed_candidates))
        symbols = _seed_adopted_symbols(seeds)
        if not symbols:
            _err(f"シード候補表で採用（{SEED_ADOPTED}）された候補が0件です: {args.seed_candidates}")
        entry_point_symbols = _seed_adopted_symbols(seeds, (SEED_ORIGIN_ENTRY_POINTS, SEED_ORIGIN_HUMAN_ADDED))
        origin_rows = _origin_rows_from_seeds(seeds)
    else:
        symbols = _split_csv(args.symbols or "")
        _validate_frontier_format(symbols)
        entry_point_symbols = _split_csv(getattr(args, "entry_point_symbols", None) or "")
    unsupported_entries = _load_unsupported_patterns(getattr(args, "unsupported_patterns", None))
    # 判定エンジンの設定（自由文はファイルで受け取る。シェルの引用規則に依存しないため）。
    slice_engine = getattr(args, "slice_engine", None) or "rule"
    probe = {}
    if getattr(args, "probe_file", None):
        pp = Path(args.probe_file)
        if not pp.is_file():
            _err(f"--probe-file が見つかりません: {pp}")
        try:
            probe = json.loads(pp.read_text(encoding="utf-8"))
        except ValueError as e:
            _err(f"--probe-file を JSON として読めません: {pp}（{e}）")
    ignore_calls = ""
    if getattr(args, "slice_ignore_calls_file", None):
        ip = Path(args.slice_ignore_calls_file)
        if not ip.is_file():
            _err(f"--slice-ignore-calls-file が見つかりません: {ip}")
        ignore_calls = _read_ignore_calls(ip)
        if ignore_calls:
            try:
                re.compile(ignore_calls)
            except re.error as e:
                _err(f"影響なしとみなす呼び出しの正規表現が不正です（{e}）: {ignore_calls}")
    exclude_patterns = _split_csv(args.exclude)
    include_extensions = _split_csv(args.include_ext)
    h_as = resolve_h_as(getattr(args, "slice_h_as", None), args.repo_path, exclude_patterns)
    header_warnings = []
    if getattr(args, "use_probe_warning", False) and probe.get("warning"):
        header_warnings.append(f"スライス判定エンジン警告: {probe['warning']}（規則判定で実行）")
    if exclude_patterns:
        all_files = list_repo_files(args.repo_path, [])
        for pat in exclude_patterns:
            if not any(_is_excluded(f, [pat]) for f in all_files):
                header_warnings.append(f"除外パターン警告: {pat} に一致するファイルがありません")
    data = _default_state()
    scope_summary = ""
    scope_summary_missing = False
    if args.scope_summary_file:
        p = Path(args.scope_summary_file)
        if p.exists():
            scope_summary = p.read_text(encoding="utf-8").strip()
        if not scope_summary:
            scope_summary_missing = True
    data.update({
        "repo_path": args.repo_path,
        "discovery_log": args.discovery_log,
        "cr": args.cr,
        "repo": args.repo,
        "backend": (args.backend or "auto").strip() or "auto",
        "frontier": symbols,
        "exclude_patterns": exclude_patterns,
        "include_extensions": include_extensions,
        "max_wave_depth": args.max_wave,
        "wave_origin": 0,
        "wave_hit_budget": args.wave_hit_budget,
        "llm_hit_budget": args.llm_hit_budget,
        "slice_engine": slice_engine,
        "engine_exts": list(probe.get("engine_exts") or []),
        "slice_ignore_calls": ignore_calls,
        "slice_h_as": h_as,
        "max_files_per_module": args.max_files_per_module,
        "module_catalog_file": args.module_catalog or "",
        "hit_filter": (getattr(args, "hit_filter", None) or "conservative").strip() or "conservative",
        "scope_summary": scope_summary,
        "entry_point_symbols": entry_point_symbols,
    })
    if slice_engine == "slice":
        # スライス判定の前処理で置き換えるマクロの数（specout_slice.py は同じ関数で同じ表を作る）
        data["preprocess"] = MAC.table_counts(MAC.neutralize_table(args.repo_path))
    # 第0波のシードは resolved（他の repo から来たシンボル等、名前でしか特定できない場合は --entry-identity name-only）
    _set_input_identity(data, symbols, set(symbols) if entry_identity == LV.IDENTITY_RESOLVED else set())
    _mark_seed_summary_pending(data, symbols)
    data["backend_effective"] = resolve_backend(data)[1]
    _write_state(json_path, data)

    log_path = Path(args.discovery_log)
    if not log_path.exists():
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(_discovery_log_header(
                args.cr, args.repo, args.today, data["exclude_patterns"],
                data["include_extensions"], data["max_wave_depth"], symbols,
                data["entry_point_symbols"], origin_rows,
                backend_effective=data["backend_effective"], slice_engine=slice_engine,
                engine_exts=data["engine_exts"], warnings=header_warnings,
                preprocess=data.get("preprocess"),
            ))
    # discovery-setup が見つけた grep 未対応パターン（ファイル不在・空配列は no-op）。
    _append_unsupported_patterns(log_path, unsupported_entries)
    result = {"ok": True, "current_wave": 0, "frontier_count": len(symbols), "slice_engine": slice_engine,
              "slice_h_as": h_as, "seed_summary_pending_count": len(data["seed_summary_pending"])}
    if header_warnings:
        result["header_warnings"] = header_warnings
    if scope_summary_missing:
        # PLAN-20260829 レビュー指摘#4: scope_summary の生成漏れが誰にも気づかれず
        # out-of-scope-discard が機能しない状態が継続するのを防ぐ（cmd_import の warnings パターンを踏襲）。
        warning = ("scope_summary が空です（--scope-summary-file 未指定またはファイル不在/空）。"
                   "out-of-scope-discard 判定は機能せず、保守的フォールバックにより全ヒットが通常の"
                   "伝播種別判定へ回ります。")
        result["warnings"] = [warning]
        _append_to_file(log_path, "\n> ⚠️ " + warning + "\n")
    print(json.dumps(result, ensure_ascii=False))


# ---------------------------------------------------------------------------
# module priority
# ---------------------------------------------------------------------------

def _catalog_dir(raw: str) -> str:
    """catalog の「ディレクトリ」の値（`REPO_PATH` 相対）を比べる形にする（`./`・末尾の `/` を除く。直下は `.`）。"""
    s = raw.strip().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    s = s.rstrip("/")
    return s or "."


def _parse_module_catalog(text: str):
    """module-catalog-template.md の構造を読む。
    戻り値: (dir_of[module_name], deps[module_dir], rdeps[module_dir], symbol_to_module[symbol])
    """
    lines = text.split("\n")
    dir_of = {}
    deps = {}
    rdeps = {}
    symbol_to_module = {}

    # ## 2. モジュール一覧: "### {name}/ — ..." に続くブレット
    i = 0
    n = len(lines)
    while i < n and lines[i].strip() != "## 2. モジュール一覧":
        i += 1
    if i < n:
        i += 1
        current_name = None
        while i < n and not lines[i].strip().startswith("## "):
            line = lines[i].strip()
            # 見出し `### {name}/ — {役割}`。名前は `/` を含みうる（入れ子のディレクトリ `src/auth/`）
            m = re.match(r"^###\s+(\S+)/(?:\s|$)", line)
            if m:
                current_name = m.group(1)
            elif current_name:
                dm = re.match(r"^-\s*\*\*ディレクトリ：?\*\*\s*`([^`]+)`", line)
                if dm:
                    dir_of[current_name] = _catalog_dir(dm.group(1))
                depm = re.match(r"^-\s*\*\*依存先モジュール：?\*\*\s*(.*)$", line)
                if depm:
                    deps[current_name] = [
                        d.strip("` ") for d in depm.group(1).split(",")
                        if d.strip("` ") and d.strip("` ") != "なし"
                    ]
                rdepm = re.match(r"^-\s*\*\*被依存元モジュール：?\*\*\s*(.*)$", line)
                if rdepm:
                    rdeps[current_name] = [
                        d.strip("` ") for d in rdepm.group(1).split(",")
                        if d.strip("` ") and d.strip("` ") != "なし"
                    ]
            i += 1

    # ## 3. シンボル索引: table "| シンボル名 | モジュールディレクトリ |"
    i = 0
    while i < n and lines[i].strip() != "## 3. シンボル索引":
        i += 1
    if i < n:
        i += 1
        while i < n and not lines[i].strip().startswith("## "):
            line = lines[i].strip()
            if line.startswith("|") and "シンボル名" not in line and "---" not in line:
                # GFM ではセル内の `|` を `\|` でエスケープできる（本ファイルの `_md_cell()` と同一規約）。
                # エスケープを区切りとして数えると以降の列がずれるため、否定後読みで分割し値を戻す。
                cells = [c.strip().replace(r"\|", "|") for c in re.split(r"(?<!\\)\|", line)[1:-1]]
                if len(cells) >= 2:
                    sym = cells[0].strip("` ")
                    mod = _catalog_dir(cells[1].strip("` "))
                    if sym:
                        symbol_to_module[sym] = mod
            i += 1

    # 名前 → ディレクトリの解決（deps/rdeps は名前ベースなので、ディレクトリキーへ変換する）
    deps_by_dir = {dir_of.get(name, name): [dir_of.get(d, d) for d in dlist] for name, dlist in deps.items()}
    rdeps_by_dir = {dir_of.get(name, name): [dir_of.get(d, d) for d in dlist] for name, dlist in rdeps.items()}
    all_dirs = set(dir_of.values())
    return all_dirs, deps_by_dir, rdeps_by_dir, symbol_to_module


def _compute_module_priority(catalog_text: str, entry_modules: set) -> dict:
    all_dirs, deps, rdeps, _ = _parse_module_catalog(catalog_text)
    high = set(entry_modules)
    for e in entry_modules:
        high.update(deps.get(e, []))
        high.update(rdeps.get(e, []))
    medium = set()
    for h in high:
        medium.update(deps.get(h, []))
        medium.update(rdeps.get(h, []))
    medium -= high
    priority = {}
    for d in all_dirs:
        if d in high:
            priority[d] = "HIGH"
        elif d in medium:
            priority[d] = "MEDIUM"
        else:
            priority[d] = "LOW"
    return priority


def _module_dir_for_file(repo_path: str, file_path: str) -> str:
    # confirmed_files/hits の file はいずれもリポジトリ相対パス（_rel_file 出力）で既に格納されている
    # ため、絶対パスの場合のみ relpath 変換する（_dir_for_file と同一の防御。相対パスへ再度 relpath を
    # 適用すると cwd 起点で誤って解決される）。
    if os.path.isabs(file_path):
        try:
            rel = os.path.relpath(file_path, repo_path)
        except ValueError:
            rel = file_path
    else:
        rel = file_path
    parts = Path(rel).parts
    if len(parts) <= 1:
        return "_root"
    return parts[0]


def _catalog_module_for_file(repo_path: str, file_path: str, catalog_dirs) -> str:
    """catalog の優先度の計算で使うファイルのモジュール: catalog のディレクトリにディレクトリ境界で前方一致する
    最長のもの（入れ子の `src/auth`・`src/db` を区別する。`.` は直下のファイルだけに一致）。
    どれにも一致しなければ `_module_dir_for_file`（パスの第1要素）。"""
    rel = os.path.relpath(file_path, repo_path) if os.path.isabs(file_path) else file_path
    rel = rel.replace(os.sep, "/")
    best, best_len = None, -1
    for d in catalog_dirs:
        hit = ("/" not in rel) if d == "." else (rel == d or rel.startswith(d + "/"))
        length = 0 if d == "." else len(d)
        if hit and length > best_len:
            best, best_len = d, length
    return best if best is not None else _module_dir_for_file(repo_path, file_path)


# ---------------------------------------------------------------------------
# 2B: module-catalog 不在時の簡易近傍優先（PLAN-20260806-specout-phase2-noise-priority.md §3.2）
# ---------------------------------------------------------------------------

def _dir_for_file(repo_path: str, file_path: str) -> str:
    """ファイルの直接の親ディレクトリ（リポジトリ相対）を返す。`_module_dir_for_file`（トップ階層のみ）とは
    異なり、簡易近傍優先（`_simple_neighbor_priority`）の module granularity として使う。
    `confirmed_files`/hits の `file` はいずれもリポジトリ相対パス（`_rel_file` 出力）で既に格納されている
    ため、絶対パスの場合のみ relpath 変換する（相対パスへ再度 relpath を適用すると cwd 起点で誤って
    解決される）。"""
    rel = os.path.relpath(file_path, repo_path) if os.path.isabs(file_path) else file_path
    parent = str(Path(rel).parent)
    return "_root" if parent in (".", "") else parent


def _parent_dir(d: str) -> str:
    if d == "_root":
        return "_root"
    parent = str(Path(d).parent)
    return "_root" if parent in (".", "") else parent


def _simple_neighbor_priority(repo_path: str, base_dirs: set) -> dict:
    """module-catalog 不在時、entryシンボルのファイルのディレクトリ近傍（同一・親・子、深度1固定）を
    HIGH とする簡易 module_priority_map を構築する。キーの粒度は `_dir_for_file` と同一（ファイルの
    直接の親ディレクトリ）。マップに無いディレクトリは LOW 扱い（cmd_search 側で mode="simple" 時の
    既定値を LOW とする。§3.2 参照。捨てるわけではなく low_priority_frontier へ退避され後続波で処理される）。"""
    high = set()
    for d in base_dirs:
        high.add(d)
        high.add(_parent_dir(d))
        child_base = Path(repo_path) if d == "_root" else Path(repo_path) / d
        if child_base.is_dir():
            for entry in os.scandir(child_base):
                if entry.is_dir():
                    child_rel = entry.name if d == "_root" else os.path.join(d, entry.name)
                    high.add(child_rel)
    return {d: "HIGH" for d in high}


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------

def _is_excluded(rel_path: str, patterns: list) -> bool:
    """`SPECOUT_EXCLUDE_PATTERNS` の判定（バックエンドによらず同じ意味）。`rel_path` はリポジトリ相対。
    - `/` で終わり途中に `/` を含まない（`tests/`）: パスのどの階層でも、その名前のディレクトリの配下を除く
    - `/` で終わり途中に `/` を含む（`lib/legacy/`）: ルートからのパスがそのディレクトリの配下なら除く
    - `/` で終わらない（`*.pb.c`・`gen/*.c`）: `/` を含まなければファイル名、含めばルートからのパスに対する glob"""
    rel = rel_path.replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    parts = rel.split("/")
    for raw in patterns:
        p = (raw or "").strip().replace("\\", "/")
        if not p:
            continue
        if p.endswith("/"):
            d = p.rstrip("/")
            while d.startswith("./"):
                d = d[2:]
            if not d:
                continue
            if "/" not in d:
                if d in parts[:-1]:
                    return True
            elif rel.startswith(d + "/"):
                return True
        elif "/" in p:
            if fnmatch.fnmatchcase(rel, p.lstrip("./") if p.startswith("./") else p):
                return True
        elif fnmatch.fnmatchcase(parts[-1], p):
            return True
    return False


def _git_listed_files(repo_path: str):
    """git 管理下なら追跡ファイルと未追跡（.gitignore 対象外）のファイルを返す。git でなければ None。"""
    try:
        proc = subprocess.run(["git", "-C", repo_path, "ls-files", "-co", "--exclude-standard", "-z"],
                              capture_output=True)
    except OSError:
        return None
    if proc.returncode != 0 or not proc.stdout:
        return None
    return [p for p in proc.stdout.decode("utf-8", "surrogateescape").split("\0") if p]


def list_repo_files(repo_path: str, exclude_patterns: list, include_extensions: list = None) -> list:
    """リポジトリ相対パス（`/` 区切り）の昇順。git 管理下なら `git ls-files`（.gitignore を尊重）、
    そうでなければ隠しディレクトリを除いて走査する。除外パターンは `_is_excluded`、拡張子は `include_extensions`。
    識別子索引（index バックエンド）・判定エンジン（specout_slice.py）・init の除外パターン警告が共有する。"""
    root = Path(repo_path)
    listed = _git_listed_files(repo_path)
    if listed is None:
        listed = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            for fn in filenames:
                listed.append(os.path.relpath(os.path.join(dirpath, fn), root).replace(os.sep, "/"))
    out = []
    for rel in listed:
        if include_extensions and not any(rel.endswith(ext) for ext in include_extensions):
            continue
        if _is_excluded(rel, exclude_patterns):
            continue
        if not (root / rel).is_file():
            continue
        out.append(rel)
    return sorted(set(out))


def _build_exclude_include_grep(exclude_patterns: list, include_extensions: list) -> list:
    # 速度のための前段。パスで書いたエントリ（途中に `/` を含む）は grep の --exclude-dir / --exclude が
    # 名前でしか比べないため出さず、結果を `_is_excluded` で後段フィルタする。
    opts = []
    for p in exclude_patterns:
        if "/" in p.rstrip("/"):
            continue
        if p.endswith("/"):
            opts.append(f"--exclude-dir={p.rstrip('/')}")
        else:
            opts.append(f"--exclude={p}")
    for ext in include_extensions:
        opts.append(f"--include=*{ext}")
    return opts


def _build_exclude_include_rg(exclude_patterns: list, include_extensions: list) -> list:
    opts = []
    for p in exclude_patterns:
        name = p.rstrip("/")
        opts.append("-g")
        opts.append(f"!{name}")
    for ext in include_extensions:
        opts.append("-g")
        opts.append(f"*{ext}")
    return opts


_HIT_LINE_RE = re.compile(r"^(?P<file>.+?):(?P<line>\d+):(?P<content>.*)$")


def _rel_file(file_path: str, repo_path: str) -> str:
    try:
        return os.path.relpath(file_path, repo_path)
    except ValueError:
        return file_path


def _resolve_scope_target(scope, repo_path: str) -> str:
    """MEDIUM スコープの scope（hits.json の `file` と同じリポジトリ相対パス、または絶対パス）を
    grep/rg に渡せる実パスへ解決する。"""
    if not scope:
        return repo_path
    return scope if os.path.isabs(scope) else os.path.join(repo_path, scope)


def _run_grep_batch(pattern: str, scope, exclude_opts_grep, repo_path: str) -> tuple:
    """`grep -rn -H -E pattern [scope|repo_path]` を実行し (rows, unparsed_count) を返す。
    unparsed_count は `_HIT_LINE_RE` にマッチしなかった非空行数（無言破棄の可視化用）。"""
    target = _resolve_scope_target(scope, repo_path)
    cmd = ["grep", "-rn", "-H", "-E"] + (exclude_opts_grep if not scope else []) + [pattern, target]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode not in (0, 1):
        _err(f"grep 実行に失敗しました: {' '.join(cmd)}\n{proc.stderr}")
    rows = []
    unparsed_count = 0
    for line in proc.stdout.split("\n"):
        if not line:
            continue
        m = _HIT_LINE_RE.match(line)
        if m:
            rows.append((m.group("file"), int(m.group("line")), m.group("content")))
        else:
            unparsed_count += 1
    return rows, unparsed_count


def _run_rg_patternfile(patterns: list, scope, exclude_opts_rg, repo_path: str) -> tuple:
    """`rg -n --no-heading --with-filename -f patternfile [scope|repo_path]` を実行し
    (rows, unparsed_count) を返す。unparsed_count は `_HIT_LINE_RE` にマッチしなかった非空行数。"""
    with tempfile.NamedTemporaryFile("w", suffix=".patterns", delete=False, encoding="utf-8") as tf:
        tf.write("\n".join(patterns) + "\n")
        patternfile = tf.name
    try:
        target = _resolve_scope_target(scope, repo_path)
        cmd = ["rg", "-n", "--no-heading", "--with-filename"] + (exclude_opts_rg if not scope else []) + ["-f", patternfile, target]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode not in (0, 1):
            _err(f"rg 実行に失敗しました: {' '.join(cmd)}\n{proc.stderr}")
        rows = []
        unparsed_count = 0
        for line in proc.stdout.split("\n"):
            if not line:
                continue
            m = _HIT_LINE_RE.match(line)
            if m:
                rows.append((m.group("file"), int(m.group("line")), m.group("content")))
            else:
                unparsed_count += 1
        return rows, unparsed_count
    finally:
        os.unlink(patternfile)


def _batch_symbols(symbols: list) -> list:
    """grep フォールバック時の ARG_MAX 対処（50件ずつ、平均長 > 50 文字なら20件ずつ）。"""
    if not symbols:
        return []
    avg_len = sum(len(s) for s in symbols) / len(symbols)
    batch_size = 20 if avg_len > 50 else 50
    return [symbols[i : i + batch_size] for i in range(0, len(symbols), batch_size)]


# ---------------------------------------------------------------------------
# 参照解決バックエンド（Backend 抽象）
# ---------------------------------------------------------------------------
#
# 参照解決（「シンボル群が scope 内で参照されている箇所の列挙」）を差し替え可能な Backend として
# 抽象化する。cmd_search は command_id/line_id 採番・シンボル帰属・帳簿構築を担い、バックエンドは
# 「参照箇所を下位ツールの1回実行に対応するコマンド単位で列挙する」ことだけに責務を絞る。
#
# SearchCommand は「1回の下位ツール実行（grep 1バッチ / rg 1 patternfile / 将来のタグDB1問い合わせ）」を表す:
#   - pattern_repr: discovery-log のコマンド表に出すパターン表現
#   - rows: [(file, line_no, content)]
#   - candidates: そのコマンドが探索した候補シンボルの部分集合（_attributor の帰属範囲）
# grep 経路は _batch_symbols で HIGH を複数コマンドに割るため、返却単位をフラットな Hit ではなく
# SearchCommand とすることで「複数コマンド」構造と跨バッチのシンボル帰属を現行どおり保つ。

SearchCommand = collections.namedtuple("SearchCommand", ["pattern_repr", "rows", "candidates"])

# 段階2以降で実装予定の静的解析バックエンド名（現時点では未実装 → grep フォールバック）。
STATIC_BACKENDS = {"ctags", "global", "lsp"}


def _drop_excluded_rows(rows: list, repo_path: str, exclude_patterns: list) -> list:
    """grep / rg の結果のうち `_is_excluded` に当たる行を捨てる（除外した行は生ヒットに数えない）。"""
    if not exclude_patterns:
        return rows
    return [r for r in rows if not _is_excluded(_rel_file(r[0], repo_path).replace(os.sep, "/"), exclude_patterns)]


class GrepBackend:
    """`grep -rn -E` による参照探索。HIGH は _batch_symbols で複数コマンドへ分割（現行 grep 経路の再現）。"""

    name = "grep"

    def __init__(self, exclude_patterns: list, include_extensions: list, repo_path: str):
        self.exclude_opts = _build_exclude_include_grep(exclude_patterns, include_extensions)
        self.exclude_patterns = list(exclude_patterns)
        self.repo_path = repo_path
        self.unparsed_count = 0

    def _rows(self, pattern: str, scope) -> list:
        rows, unparsed = _run_grep_batch(pattern, scope, self.exclude_opts, self.repo_path)
        self.unparsed_count += unparsed
        return rows if scope else _drop_excluded_rows(rows, self.repo_path, self.exclude_patterns)

    def search(self, symbols: list, scope) -> list:
        if scope is None:
            commands = []
            for batch in _batch_symbols(symbols):
                rows = self._rows(_grep_compound(batch), None)
                commands.append(SearchCommand(_grep_compound_repr(batch), rows, list(batch)))
            return commands
        rows = self._rows(_grep_compound(symbols), scope)
        return [SearchCommand(_grep_compound_repr(symbols), rows, list(symbols))]


class RgBackend:
    """ripgrep patternfile による参照探索。HIGH/MEDIUM とも単一コマンドへ集約（現行 rg 経路の再現）。"""

    name = "rg"

    def __init__(self, exclude_patterns: list, include_extensions: list, repo_path: str):
        self.exclude_opts = _build_exclude_include_rg(exclude_patterns, include_extensions)
        self.exclude_patterns = list(exclude_patterns)
        self.repo_path = repo_path
        self.unparsed_count = 0

    def search(self, symbols: list, scope) -> list:
        patterns = [_grep_symbol_pattern(s) for s in symbols]
        rows, unparsed = _run_rg_patternfile(patterns, scope, self.exclude_opts, self.repo_path)
        self.unparsed_count += unparsed
        if not scope:
            rows = _drop_excluded_rows(rows, self.repo_path, self.exclude_patterns)
        pattern_repr = _grep_compound_repr(symbols)
        return [SearchCommand(pattern_repr, rows, list(symbols))]


# 識別子（直前が単語文字でないもの。grep の \b と同じ境界）と root.field の組。索引と帰属判定が共有する。
_TOKEN_RE = re.compile(rb"(?<![A-Za-z0-9_])[A-Za-z_][A-Za-z0-9_]*")
_FIELD_PAIR_RE = re.compile(rb"(?=(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*(?:\.|->)\s*([A-Za-z_][A-Za-z0-9_]*))")
_TOKEN_STR_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z_][A-Za-z0-9_]*")
_FIELD_PAIR_STR_RE = re.compile(r"(?=(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*(?:\.|->)\s*([A-Za-z_][A-Za-z0-9_]*))")


def _is_indexable(symbol: str) -> bool:
    return bool(IDENT_RE.match(symbol) or ROOT_FIELD_RE.match(symbol))


class IndexBackend:
    """識別子索引（識別子と `root.field` の転置インデックス）による参照探索。起動のたびに作る（キャッシュしない）。
    索引で引けないシンボル（識別子・root.field 以外）は `delegate`（rg があれば rg・無ければ grep）に委譲し、
    別のコマンドとして返す。HIGH は索引で引くシンボルを複合1コマンド、MEDIUM はスコープ（ファイル）ごと。"""

    name = "index"

    def __init__(self, exclude_patterns: list, include_extensions: list, repo_path: str, delegate):
        self.repo_path = repo_path
        self.exclude_patterns = list(exclude_patterns)
        self.include_extensions = list(include_extensions)
        self.delegate = delegate
        self.unparsed_count = 0
        self.build_ms = 0
        self._files = None
        self._idx = None
        self._lines = {}

    def _build(self) -> None:
        if self._idx is not None:
            return
        t0 = time.monotonic()
        self._files = list_repo_files(self.repo_path, self.exclude_patterns, self.include_extensions)
        idx = {}
        for fid, rel in enumerate(self._files):
            try:
                data = (Path(self.repo_path) / rel).read_bytes()
            except OSError:
                continue
            if b"\0" in data[:8192]:
                continue
            for ln, line in enumerate(data.split(b"\n"), 1):
                seen = set(_TOKEN_RE.findall(line))
                if b"." in line or b"->" in line:
                    for m in _FIELD_PAIR_RE.finditer(line):
                        seen.add(m.group(1) + b"." + m.group(2))
                key = (fid << 24) | ln
                for t in seen:
                    a = idx.get(t)
                    if a is None:
                        idx[t] = a = array("Q")
                    a.append(key)
        self._idx = idx
        self.build_ms = int((time.monotonic() - t0) * 1000)

    def _line_text(self, fid: int, ln: int) -> str:
        rel = self._files[fid]
        lines = self._lines.get(rel)
        if lines is None:
            text = (Path(self.repo_path) / rel).read_bytes().decode("utf-8", "replace")
            lines = text.split("\n")
            self._lines[rel] = lines
        return lines[ln - 1].rstrip("\r") if 0 < ln <= len(lines) else ""

    def _scope_rows(self, symbols: list, scope) -> list:
        path = Path(_resolve_scope_target(scope, self.repo_path))
        if not path.is_file():
            return []
        text = path.read_bytes().decode("utf-8", "replace")
        rx = [_symbol_regex(s) for s in symbols]
        rows = []
        for ln, line in enumerate(text.split("\n"), 1):
            line = line.rstrip("\r")
            if any(r.search(line) for r in rx):
                rows.append((str(path), ln, line))
        return rows

    def search(self, symbols: list, scope) -> list:
        indexable = [s for s in symbols if _is_indexable(s)]
        others = [s for s in symbols if not _is_indexable(s)]
        commands = []
        if indexable:
            if scope is not None:
                rows = self._scope_rows(indexable, scope)
            else:
                self._build()
                keys = set()
                for sym in indexable:
                    keys.update(self._idx.get(sym.encode("utf-8"), ()))
                rows = [(os.path.join(self.repo_path, self._files[k >> 24]), k & ((1 << 24) - 1),
                         self._line_text(k >> 24, k & ((1 << 24) - 1)))
                        for k in sorted(keys, key=lambda k: (self._files[k >> 24], k & ((1 << 24) - 1)))]
            commands.append(SearchCommand(_grep_compound_repr(indexable), rows, list(indexable)))
        if others:
            commands.extend(self.delegate.search(others, scope))
            self.unparsed_count = self.delegate.unparsed_count
        return commands


def resolve_backend(data: dict):
    """`data["backend"]` から Backend 実装を解決する。既定 `auto` は `index`（識別子索引。索引で引けない
    シンボルは rg があれば rg・無ければ grep に委譲）。`grep` / `rg` を明示すると索引を使わない。

    戻り値: (backend, effective_name, warning)。warning は grep への非明示フォールバックが
    起きた場合の説明文字列（無音縮退の禁止＝警告を discovery-log/bfs-state.json に記録するため）。
    """
    repo_path = data["repo_path"]
    excl = data.get("exclude_patterns") or []
    incl = data.get("include_extensions") or []
    name = (data.get("backend") or "auto").strip().lower() or "auto"
    have_rg = shutil.which("rg") is not None

    def _grep():
        return GrepBackend(excl, incl, repo_path)

    def _rg():
        return RgBackend(excl, incl, repo_path)

    if name == "grep":
        return _grep(), "grep", None
    if name == "rg":
        if have_rg:
            return _rg(), "rg", None
        return _grep(), "grep", (
            "SPECOUT_BACKEND=rg が指定されましたが rg（ripgrep）が見つかりません。grep にフォールバックしました。")
    if name in ("auto", "index"):
        return IndexBackend(excl, incl, repo_path, _rg() if have_rg else _grep()), "index", None
    if name in STATIC_BACKENDS:
        return _grep(), "grep", (
            f"SPECOUT_BACKEND={name} は段階2以降で実装予定の静的解析バックエンドです（未実装）。"
            "grep にフォールバックしました。")
    return _grep(), "grep", (
        f"SPECOUT_BACKEND={name} は未知のバックエンド値です。grep にフォールバックしました。")


def _symbol_regex(sym: str):
    """行内の出現判定の正規表現。`root.field` は `root.field` / `root->field` に一致させる。"""
    if ROOT_FIELD_RE.match(sym):
        root, fld = sym.split(".", 1)
        return re.compile(r"\b%s\s*(?:\.|->)\s*%s\b" % (re.escape(root), re.escape(fld)))
    # 検索パターンと同じ境界（両端が単語文字でない側は \b を付けない。`$var`・`Foo::bar` 等）
    return re.compile(_word_boundary(sym))


def _attributor(candidates: list):
    """ヒット行の帰属シンボル（行に現れる候補の全部。候補の順のリスト）を、1コマンドの全行に対して速く求める関数を返す。
    1つも現れなければ候補の先頭の1つだけのリスト。識別子・root.field の候補は行の識別子の集合との照合で、それ以外の候補
    （`$var`・`Foo::bar` 等）は正規表現で判定する。search・seed-preview・verify-sweep が共有する。"""
    pos = {}
    for i, sym in enumerate(candidates):
        pos.setdefault(sym, i)
    plain = [(pos[sym], _symbol_regex(sym)) for sym in pos if not _is_indexable(sym)]
    has_pairs = any(ROOT_FIELD_RE.match(sym) for sym in pos)
    fallback = candidates[:1] or [""]

    def match(content: str) -> list:
        found = {pos[tok] for tok in _TOKEN_STR_RE.findall(content) if tok in pos}
        if has_pairs and ("." in content or "->" in content):
            pairs = (m.group(1) + "." + m.group(2) for m in _FIELD_PAIR_STR_RE.finditer(content))
            found.update(pos[p] for p in pairs if p in pos)
        found.update(i for i, rx in plain if i not in found and rx.search(content))
        return [candidates[i] for i in sorted(found)] or list(fallback)
    return match


def _summary_norm(summ: dict) -> str:
    """要約の正規形（`_summary_growth` が比べる returns・side・ソートした out）。dedup の鍵に使う。"""
    out = ",".join(sorted(str(o) for o in (summ.get("out") or ())))
    return f"returns={int(bool(summ.get('returns')))};side={int(bool(summ.get('side')))};out={out}"


def _summary_growth(old: dict, new: dict) -> list:
    """new が old より広がった項目（`returns`・`side`・`out+=[…]`）。広がらなければ空。"""
    grown = []
    if new.get("returns") and not old.get("returns"):
        grown.append("returns")
    if new.get("side") and not old.get("side"):
        grown.append("side")
    added = sorted({str(o) for o in (new.get("out") or ())} - {str(o) for o in (old.get("out") or ())})
    if added:
        grown.append(f"out+=[{','.join(added)}]")
    return grown


def _merge_summary(old: dict, new: dict) -> dict:
    def _union(key):
        merged = {}
        for v in list(old.get(key) or ()) + list(new.get(key) or ()):
            merged.setdefault(str(v), v)
        return [merged[k] for k in sorted(merged)]
    return {"returns": bool(old.get("returns") or new.get("returns")), "out": _union("out"),
            "globals": _union("globals"), "side": bool(old.get("side") or new.get("side")),
            "closure": _union("closure"), "name_only": _union("name_only")}


def _complete_at_wave_limit(data: dict, state_path: Path) -> dict:
    """波数上限に達した search: 残りのエントリを打ち切り記録に残し、frontier を空にして complete にする。"""
    wave = data["current_wave"]
    truncated = data.setdefault("truncated", [])
    count = 0
    for src, key in (("frontier", "frontier"), ("low", "low_priority_frontier")):
        for entry in data.get(key) or []:
            truncated.append({"wave": wave, "reason": LV.TRUNC_WAVE_LIMIT, "symbol": entry, "hits": None,
                              "from": src})
            count += 1
        data[key] = []
    data["state"] = "complete"
    _drop_classify_timer(data)
    _write_state(state_path, data)
    _upsert_truncation_section(data.get("discovery_log") or "", data)
    return {"ok": True, "complete": True, "truncated": True, "truncated_count": count, "wave": wave}


def _budget_order(entries: dict, kinds: dict) -> list:
    """予算で採る順: 関数シンボル → 値シンボル、各群の中ではヒットの少ない順、同数ならシンボル名の順。"""
    return sorted(entries, key=lambda e: (kinds.get(summary_key(e)) in VALUE_KINDS, entries[e], e))


def _seed_entries(entries, wave: int, seed_globals: set, entry_syms: set) -> set:
    """その波でシードとみなすエントリ（エントリ文字列）。第0波は全エントリ、第1波以降は人が入れたもの
    （`entry_point_symbols` の要素が修飾なしなら素名で、修飾つきならエントリ文字列で照合する）。シードのグローバルは
    エントリ文字列で除く。"""
    plain = {s for s in entry_syms if not _is_qualified_entry(s)}
    out = set()
    for e in entries:
        if e in seed_globals:
            continue
        if wave == 0 or e in entry_syms or _parse_entry(e)[0] in plain:
            out.add(e)
    return out


def cmd_search(args) -> None:
    # --hits-out / --hits-dir は相互排他。両方未指定・両方指定はいずれも明示エラーとし、暗黙の優先順位を作らない。
    if (args.hits_out is None) == (args.hits_dir is None):
        _err("--hits-out と --hits-dir はどちらか一方のみを指定してください（同時未指定・同時指定はエラー）")
    state_path = Path(args.path)
    data = _load_state(state_path)
    if data["state"] == "complete":
        _err("BFS は既に complete 状態です（search 不要）")
    if data["state"] not in VALID_STATES:
        _err(f"不正な状態です: {data['state']}（状態ファイルを退避・削除して最初から探索してください）")
    if data["current_wave"] <= data.get("last_completed_wave", -1):
        # 完了済みの波へ state だけを戻した状態（set-state in-progress / 不整合 checkpoint の import）。
        # このまま search すると commit-wave が条件3 で fail-loud するため、search と
        # 分類のトークンが丸ごと無駄になる。判定は整数2つの比較で決定的に行えるため
        # スクリプト側で前倒しに止める（CLAUDE.md「決定的処理はスクリプト」）。
        _err(
            f"current_wave={data['current_wave']} は last_completed_wave={data['last_completed_wave']} 以下です"
            f"（完了済みの波へ戻った状態）。search は実行できません。"
            f"set-state で完了済みの波へ戻さないでください（{args.path}）。"
            f"戻した場合は run-reset（initial・cross-* は run-remove）で探索の状態を退避してやり直してください"
        )

    # シード要約の取り込みが済んでいなければ検索しない（波数上限の判定より前。取り込み前のシードを打ち切らない）。
    pending = data.get("seed_summary_pending") or []
    if pending:
        print(f"シード要約の取り込みが済んでいません（{len(pending)} 件）", file=sys.stderr)
        sys.exit(EXIT_SEED_SUMMARY_PENDING)

    if data["current_wave"] - data.get("wave_origin", 0) >= data["max_wave_depth"]:
        print(json.dumps(_complete_at_wave_limit(data, state_path), ensure_ascii=False))
        return

    module_map = data.get("module_priority_map") or {}
    symbol_module = data.get("symbol_module") or {}
    frontier = list(data["frontier"])
    low = list(data.get("low_priority_frontier") or [])

    if data.get("module_priority_computed") and module_map:
        # catalog モードは未知モジュールを HIGH（既存挙動不変）、simple モード（module-catalog 不在）は
        # 未知ディレクトリを LOW とする（捨てず低優先で退避）。
        default_unlisted = "LOW" if data.get("module_priority_mode") == "simple" else "HIGH"
        this_wave, new_low = [], []
        for entry in frontier:
            module = symbol_module.get(entry)
            prio = module_map.get(module, default_unlisted) if module else "HIGH"
            (new_low if prio == "LOW" else this_wave).append(entry)
        low.extend(new_low)
        if not this_wave and low:
            this_wave, low = low, []
    else:
        this_wave = frontier

    if not this_wave:
        if data.get("last_completed_wave", -1) < 0:
            # まだ1波もコミットしていない状態で frontier が空＝discovery-setup がシードを1件も得られなかった。
            # 呼び出し元がこの場合だけを区別して人へ案内できるよう、専用の終了コードで返す。
            print("frontier が空です（投入シンボルが0件のため Wave 0 を開始できません）", file=sys.stderr)
            sys.exit(EXIT_EMPTY_SEED)
        _err("frontier が空です（search 対象がありません）")

    wave = data["current_wave"]
    repo_path = data["repo_path"]
    log_path_str = data.get("discovery_log") or ""
    backend, effective_backend, backend_warning = resolve_backend(data)
    data["backend_effective"] = effective_backend
    if backend_warning and not data.get("backend_fallback_logged"):
        _append_to_file(Path(data["discovery_log"]), f"\n> ⚠️ バックエンド警告: {backend_warning}\n")
        data["backend_fallback_logged"] = True

    high_symbols = [e for e in this_wave if _parse_entry(e)[1] is None]
    scoped_entries = [_parse_entry(e) + (_entry_scope_kind(e),) for e in this_wave
                      if _parse_entry(e)[1] is not None and _entry_scope_kind(e) != SCOPE_CLASS]
    medium_entries = [(sym, scope) for sym, scope, kind in scoped_entries if kind == SCOPE_MEDIUM]
    # `[CLASS:…]` のエントリは同じ素の名前ごとに1回だけ検索し、ヒット行をエントリごとに複製する。
    class_entries_by_base = {}
    for e in this_wave:
        if _entry_scope_kind(e) == SCOPE_CLASS:
            class_entries_by_base.setdefault(_parse_entry(e)[0], []).append(e)
    h_as = data.get("slice_h_as") or "c"

    budget_truncated = []
    # スコープを限定する検索は (種別, ファイル) ごとに1コマンド（同じファイルでも MEDIUM と FILE は別のコマンド）。
    scoped_by_key = {}
    for symbol, scope, kind in scoped_entries:
        scoped_by_key.setdefault((kind, scope), []).append(symbol)

    engine_exts = set(data.get("engine_exts") or [])
    summaries = data.get("symbol_summaries") or {}
    kinds = data.get("symbol_kinds") or {}
    classified_set = set(data.get("classified_locations") or [])  # cross-wave dedup（scope_class 込み）
    hit_filter = data.get("hit_filter", "conservative")
    metrics = {"wave": wave, "search_ms": 0, "raw_hits": 0, "dedup_removed": 0, "filter_removed": 0,
               "noise_collapse_removed": 0, "hit_budget_removed": 0, "llm_budget_removed": 0,
               "index_build_ms": 0, "slice_hits": 0, "llm_hits": 0}
    filtered_out = []  # discovery-log 記録用: {file, line_no, symbol, reason}
    commands = []
    cmd_meta = {}
    candidates = []    # フィルタを通ったヒット（line_id は予算の適用後に振る）
    cmd_n = 0

    def _next_cmd_id():
        nonlocal cmd_n
        cmd_n += 1
        return f"W{wave}-C{cmd_n}"

    def _route(rel: str) -> str:
        return "slice" if os.path.splitext(rel)[1] in engine_exts else "llm"

    def _summary_suffix(key: str) -> str:
        # 要約のある関数シンボルは要約の正規形を鍵に含める（要約が広がった再訪で呼び出し元を判定し直すため）。
        # key は summary_key（`[CLASS:…]` はエントリ文字列、それ以外は素名）。
        if key in summaries and kinds.get(key) not in VALUE_KINDS:
            return "#" + _summary_norm(summaries[key])
        return ""

    def _scope_class(sym: str, scope, scope_kind) -> str:
        # HIGH（要約付きは HIGH#{正規形}）／MEDIUM はスコープ文字列／FILE は FILE:{スコープ}・CLASS は CLASS:{クラス名}
        # （要約付きは #{正規形}）。
        if scope is None:
            return "HIGH" + _summary_suffix(sym)
        if scope_kind == SCOPE_FILE:
            return f"FILE:{scope}" + _summary_suffix(sym)
        if scope_kind == SCOPE_CLASS:
            return f"CLASS:{scope}" + _summary_suffix(_format_entry(sym, scope, SCOPE_CLASS))
        return scope

    def _loc_key(sym: str, rel_file: str, line_no, scope_class: str) -> str:
        return "\x00".join([sym, rel_file, str(line_no), scope_class])

    def _consume(sc, kind: str, scope, scope_kind=None) -> None:
        cmd_id = _next_cmd_id()
        attribute = _attributor(sc.candidates)
        # CLASS のスコープはクラス名（検索はファイルを限定しない。ヒットの scope_file は None）。
        display_scope = "全域" if scope is None else (f"CLASS:{scope}" if scope_kind == SCOPE_CLASS else scope)
        # 1行に複数の候補が現れれば、候補ごとに1件のヒットにする（生ヒットもこの件数で数える）。
        attributed = [(row, sym) for row in sc.rows for sym in attribute(row[2])]
        meta = {"command_id": cmd_id, "kind": kind, "pattern": sc.pattern_repr,
                "scope": display_scope, "hit_count": len(attributed),
                "dedup_removed": 0, "filter_removed": 0, "noise_collapse_removed": 0, "budget_removed": 0}
        cmd_meta[cmd_id] = meta
        commands.append(meta)
        for (file_, line_no, content), sym in attributed:
            metrics["raw_hits"] += 1
            rel = _rel_file(file_, repo_path)
            scls = _scope_class(sym, scope, scope_kind)
            entry = _format_entry(sym, scope, scope_kind or SCOPE_MEDIUM)
            if _loc_key(sym, rel, line_no, scls) in classified_set:  # 過去波で同一スコープ種別で分類済み
                metrics["dedup_removed"] += 1
                meta["dedup_removed"] += 1
                filtered_out.append({"file": rel, "line_no": line_no, "symbol": sym, "entry": entry, "reason": "dedup"})
                continue
            ext = os.path.splitext(file_)[1].lower()
            if hit_filter == "conservative" and _is_pure_line_comment(content, sym, ext):
                metrics["filter_removed"] += 1
                meta["filter_removed"] += 1
                filtered_out.append({"file": rel, "line_no": line_no, "symbol": sym, "entry": entry,
                                     "reason": "line-comment"})
                continue
            candidates.append({"command_id": cmd_id, "symbol": sym,
                               "scope_file": None if scope_kind == SCOPE_CLASS else scope, "file": rel,
                               "line_no": line_no, "matched_text": content, "loc_scope_class": scls,
                               "route": _route(rel), "entry": entry})

    if high_symbols:
        t0 = time.monotonic()
        for sc in backend.search(high_symbols, None):
            _consume(sc, LV.KIND_HIGH, None)
        metrics["search_ms"] += int((time.monotonic() - t0) * 1000)
    for scope_kind, scope in sorted(scoped_by_key.keys(), key=lambda k: (k[1], k[0])):
        t0 = time.monotonic()
        for sc in backend.search(scoped_by_key[(scope_kind, scope)], scope):
            _consume(sc, LV.KIND_FILE if scope_kind == SCOPE_FILE else LV.KIND_MEDIUM, scope, scope_kind)
        metrics["search_ms"] += int((time.monotonic() - t0) * 1000)
    for base in sorted(class_entries_by_base):
        # 素の名前ごとに1回（違う素の名前を1回の呼び出しにまとめない＝行の帰属が素の名前に閉じる）。C++ 以外の行は捨てる
        # （生ヒットにもどの除外にも数えない）。行はエントリごとに複製し、エントリごとに1コマンドとして記録する。
        t0 = time.monotonic()
        cmds = backend.search([base], None)
        metrics["search_ms"] += int((time.monotonic() - t0) * 1000)
        for e in sorted(class_entries_by_base[base]):
            for sc in cmds:
                rows = [r for r in sc.rows if is_cpp_file(_rel_file(r[0], repo_path), h_as)]
                _consume(sc._replace(rows=rows), LV.KIND_CLASS, _parse_entry(e)[1], SCOPE_CLASS)
    metrics["index_build_ms"] = getattr(backend, "build_ms", 0)

    # 投入シンボルごとのフィルタの後のファイル数（判定先によらない。ヒット過多の投入シンボルの判定に使う）。
    seed_files = {}
    for c in candidates:
        if _entry_scope_kind(c["entry"]) != SCOPE_MEDIUM:
            seed_files.setdefault(c["entry"], set()).add(c["file"])

    # 前倒し縮退: LLM 分類に回る HIGH のヒットだけ、ファイル数が上限を超えるシンボルを代表行に縮退する。
    pre_noisy = set()
    module_files = {}   # {symbol: [file, ...]}（縮退したシンボルの全ファイル。confirmed_files 網羅維持用）
    by_symbol = {}
    for i, c in enumerate(candidates):
        if c["scope_file"] is None and c["route"] == "llm" and _entry_scope_kind(c["entry"]) is None:
            by_symbol.setdefault(c["symbol"], []).append(i)
    removed = set()
    for sym, idxs in by_symbol.items():
        files = sorted({candidates[i]["file"] for i in idxs})
        if len(files) <= data["max_files_per_module"]:
            continue
        pre_noisy.add(sym)
        module_files[sym] = files
        # 代表サブセット: ファイルパス昇順で先頭 max_files_per_module 件・各ファイル最大1行（ファイル内最小行番号）。
        first_index_by_file = {}
        for i in idxs:
            first_index_by_file.setdefault(candidates[i]["file"], i)
        rep_indices = {first_index_by_file[f] for f in files[: data["max_files_per_module"]]}
        for i in idxs:
            if i in rep_indices:
                continue
            removed.add(i)
            c = candidates[i]
            filtered_out.append({"file": c["file"], "line_no": c["line_no"], "symbol": c["symbol"],
                                 "reason": "noise-collapse"})
            cmd_meta[c["command_id"]]["noise_collapse_removed"] += 1
    metrics["noise_collapse_removed"] = len(removed)
    candidates = [c for i, c in enumerate(candidates) if i not in removed]

    # 1波の予算（dedup・フィルタ・縮退の後の件数）。エントリ単位で、関数 → 値、ヒットの少ない順に採る。
    # 複数のエントリに当たる行は1回だけ数える（すでに採ったエントリと同じ行は、残りの予算から引かない）。
    def _apply_budget(limit: int, reason: str, route=None) -> None:
        nonlocal candidates
        counts = collections.Counter()
        lines_of = {}
        for c in candidates:
            if route is None or c["route"] == route:
                counts[c["entry"]] += 1
                lines_of.setdefault(c["entry"], set()).add((c["file"], c["line_no"]))
        if limit <= 0 or len(set().union(*lines_of.values())) <= limit:
            return
        used = set()
        dropped = set()
        for e in _budget_order(counts, kinds):
            if len(used | lines_of[e]) <= limit:
                used |= lines_of[e]
            else:
                dropped.add(e)
                budget_truncated.append({"wave": wave, "reason": reason, "symbol": e, "hits": counts[e]})
        kept = []
        for c in candidates:
            if c["entry"] in dropped and (route is None or c["route"] == route):
                cmd_meta[c["command_id"]]["budget_removed"] += 1
                metrics["hit_budget_removed" if reason == LV.TRUNC_HIT_BUDGET else "llm_budget_removed"] += 1
                continue
            kept.append(c)
        candidates = kept

    _apply_budget(int(data.get("wave_hit_budget") or 0), LV.TRUNC_HIT_BUDGET)
    _apply_budget(int(data.get("llm_hit_budget") or 0), LV.TRUNC_LLM_BUDGET, route="llm")

    hits = []
    for n, c in enumerate(candidates, 1):
        hits.append({"line_id": f"W{wave}-R{n}", "command_id": c["command_id"], "symbol": c["symbol"],
                     "scope_file": c["scope_file"], "entry": c["entry"], "file": c["file"], "line_no": c["line_no"],
                     "matched_text": c["matched_text"], "route": c["route"],
                     "loc_scope_class": c["loc_scope_class"]})
    slice_hits = [h for h in hits if h["route"] == "slice"]
    llm_hits = [h for h in hits if h["route"] == "llm"]
    metrics["slice_hits"] = len(slice_hits)
    metrics["llm_hits"] = len(llm_hits)

    if backend.unparsed_count > 0:
        _append_to_file(Path(data["discovery_log"]),
                        f"\n> ⚠️ パース不能なヒット行が {backend.unparsed_count} 件検出されました"
                        "（_HIT_LINE_RE 不一致により無言破棄。grep/rg 出力形式が想定外の可能性があります）。\n")

    frontier_medium_scopes = {}
    for symbol, scope in medium_entries:
        frontier_medium_scopes.setdefault(symbol, []).append(scope)

    # シードとみなすエントリ: 第0波はその波で検索するエントリ（シードのグローバルを除く）、第1波以降は人が入れたもの。
    # シードのグローバル・人が入れたシンボルとの照合は _seed_entries（エントリ文字列で引く）。
    seed_globals = set(data.get("seed_globals") or [])
    entry_syms = set(data.get("entry_point_symbols") or [])
    searched_bases = {_parse_entry(e)[0] for e in this_wave}
    searched_keys = {summary_key(e) for e in this_wave}
    seed_entries = _seed_entries(this_wave, wave, seed_globals, entry_syms)
    seed_symbols = sorted(seed_entries)
    seed_keys = sorted({summary_key(e) for e in seed_entries})
    # 投入シンボルの検出の対象（MEDIUM はケースB が扱うため除く）。照合と報告はエントリ文字列。
    seed_high = {e for e in seed_entries if _entry_scope_kind(e) != SCOPE_MEDIUM}

    function_summaries = {key: summaries[key] for key in sorted(searched_keys)
                          if key in summaries and kinds.get(key) not in VALUE_KINDS}
    hits_payload = {
        "wave": wave,
        "commands": commands,
        "hits": hits,
        "frontier_medium_scopes": frontier_medium_scopes,
        "searched_frontier": this_wave,
        "metrics": metrics,            # commit-wave で classified 数を足して確定
        "filtered_out": filtered_out,  # discovery-log 監査記録用
        "pre_noisy": sorted(pre_noisy),   # commit-wave の noisy_keys 拡張入力（LLM 分類に回るヒットのみ）
        "module_files": module_files,     # confirmed_files 網羅維持用
        # LOW 退避の結果は search が state へ書き戻さず commit-wave（フロンティア状態の単一書き手）へ渡す。
        "deferred_low": low,
        # 予算・検索ツールの制約で打ち切ったエントリ（commit-wave が state の truncated に追記する）。
        "budget_truncated": budget_truncated,
        # その波でシードとみなすシンボル（派生元 seed(X) とシードの直接参照ファイル数に使う）。
        "seed_symbols": sorted(seed_symbols),
        # 「戻り値代入/ジェネレータ受信」ルールの参照集合を素名正規化して全チャンクへ複製配布する。
        "known_symbols": {
            "visited": sorted({_parse_entry(e)[0] for e in data["visited"]}),
            "searched_frontier": sorted(searched_bases),
            "current_wave": sorted({h["symbol"] for h in hits}),
        },
        # init 時に1回だけ合成された値を毎波そのまま複製する（波・チャンクをまたいで不変）。
        "scope_summary": data.get("scope_summary", ""),
    }
    if args.hits_dir is not None:
        out_path = Path(args.hits_dir) / f"wave-{wave}-hits.json"
    else:
        out_path = Path(args.hits_out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(hits_payload, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # チャンク: スライス用（常に1件。ヒット0件でも書く）と LLM 用（LLM に回るヒットがあるときだけ）。
    # 書き出し前に当該波の既存チャンクを削除し、チャンク数が減る再 search で旧ランのファイルが残らないようにする。
    for stale in sorted(out_path.parent.glob(f"{out_path.stem}-chunk-*.json")):
        stale.unlink()
    commands_by_id = {c["command_id"]: c for c in commands}

    def _write_chunk(chunk_id: str, suffix: str, chunk_hits: list, extra: dict = None) -> str:
        cmd_ids = sorted({h["command_id"] for h in chunk_hits})
        payload = {
            "chunk_id": chunk_id, "wave": wave, "hits": chunk_hits,
            "known_symbols": hits_payload["known_symbols"], "scope_summary": hits_payload["scope_summary"],
            "commands": [commands_by_id[cid] for cid in cmd_ids if cid in commands_by_id],
        }
        payload.update(extra or {})
        path = out_path.parent / f"{out_path.stem}-chunk-{suffix}.json"
        with open(path, "w", encoding="utf-8", newline="\n") as cf:
            json.dump(payload, cf, ensure_ascii=False, indent=2)
            cf.write("\n")
        return str(path)

    slice_chunk = _write_chunk(f"W{wave}-KS", "S", slice_hits, {
        "frontier_summaries": function_summaries,
        # 検索したシンボルの種類（素名 → symbol_kinds の値）とその波のシード（判定のヒット側の除外に使う）。
        "frontier_kinds": {key: kinds[key] for key in sorted(searched_keys) if key in kinds},
        "seed_keys": seed_keys,
    })
    chunk_paths = []
    if llm_hits:
        for idx, chunk_hits in enumerate(_split_hits_into_chunks(llm_hits, args.chunk_size)):
            chunk_paths.append(_write_chunk(f"W{wave}-K{idx}", str(idx), chunk_hits))

    # --- 未ヒット投入シンボルの検出 ---
    # 検出対象は「人または CRS が投入したシード」（seed_high）であり、伝播で生成された frontier と
    # シードのグローバルは含めない。予算・検索ツールの制約で打ち切ったシンボルは打ち切り記録に残るため数えない。
    # MEDIUM エントリのスコープ内0件は cmd_commit_wave のケースB が既に扱うため対象外。
    zero_raw: list = []
    zero_after_filter: list = []
    wave0_seed_count = len([e for e in this_wave if e not in seed_globals]) if wave == 0 else 0
    truncated_syms = {t["symbol"] for t in budget_truncated}
    if seed_high:
        hit_symbols = {h["entry"] for h in hits}
        filtered_symbols = {f.get("entry") or f["symbol"] for f in filtered_out if f.get("symbol")}
        missing = seed_high - hit_symbols - truncated_syms
        zero_raw = sorted(missing - filtered_symbols)
        zero_after_filter = sorted(missing & filtered_symbols)
        _upsert_section(log_path_str, _zero_hit_heading(wave),
                        _zero_hit_section_body(zero_raw, zero_after_filter, entry_syms))

    # --- ヒット過多の投入シンボルの検出（フィルタの後のファイル数。判定先によらない）---
    noisy_seeds: list = []
    all_seeds_noisy = False
    budget_seeds: list = []
    all_seeds_budget_truncated = False
    if seed_high:
        noisy_seeds = [{"symbol": s, "file_count": len(seed_files[s])} for s in sorted(seed_high)
                       if len(seed_files.get(s, ())) > data["max_files_per_module"]]
        all_seeds_noisy = len(noisy_seeds) == len(seed_high)
        _upsert_section(log_path_str, _noisy_seed_heading(wave),
                        _noisy_seed_section_body(noisy_seeds, all_seeds_noisy, entry_syms, data["max_files_per_module"]))
        # --- 予算で丸ごと打ち切った投入シンボル ---
        budget_seeds = [{"symbol": t["symbol"], "hits": t["hits"]} for t in budget_truncated
                        if t["reason"] == LV.TRUNC_HIT_BUDGET and t["symbol"] in seed_high]
        all_seeds_budget_truncated = len(budget_seeds) == len(seed_high)
        _upsert_section(log_path_str, BUDGET_SEED_HEADING_FMT.format(n=wave),
                        _budget_seed_section_body(budget_seeds, all_seeds_budget_truncated, entry_syms,
                                                  int(data.get("wave_hit_budget") or 0)))

    data["wave_write_complete"] = False
    # 分類区間（search と commit-wave の"間"）の開始時刻を2キー対で記録する。search と commit-wave は別プロセスで
    # あり time.monotonic() は基準点がプロセス間で保証されないため time.time()（エポック秒）を用いる。
    data["classify_started_at"] = time.time()
    data["classify_started_wave"] = wave
    _write_state(state_path, data)

    print(json.dumps({
        "ok": True, "wave": wave, "hits_file": str(out_path), "hit_count": len(hits),
        "raw_hits": metrics["raw_hits"], "dedup_removed": metrics["dedup_removed"],
        "filter_removed": metrics["filter_removed"], "search_ms": metrics["search_ms"],
        "index_build_ms": metrics["index_build_ms"],
        "noise_collapse_removed": metrics["noise_collapse_removed"], "pre_noisy": sorted(pre_noisy),
        "hit_budget_removed": metrics["hit_budget_removed"], "llm_budget_removed": metrics["llm_budget_removed"],
        "slice_hit_count": len(slice_hits), "llm_hit_count": len(llm_hits),
        "commands": [{"command_id": c["command_id"], "hit_count": c["hit_count"]} for c in commands],
        "slice_chunk": slice_chunk, "chunks": chunk_paths, "chunk_count": len(chunk_paths),
        "zero_hit_symbols": zero_raw, "zero_after_filter_symbols": zero_after_filter,
        "wave0_seed_count": wave0_seed_count,
        "noisy_seed_symbols": noisy_seeds, "all_seeds_noisy": all_seeds_noisy,
        "budget_truncated_seed_symbols": budget_seeds, "all_seeds_budget_truncated": all_seeds_budget_truncated,
    }, ensure_ascii=False))


# ---------------------------------------------------------------------------
# commit-wave
# ---------------------------------------------------------------------------

def cmd_commit_wave(args) -> None:
    state_path = Path(args.path)
    data = _load_state(state_path)
    hits_payload = json.loads(Path(args.hits).read_text(encoding="utf-8"))
    classification = json.loads(Path(args.classification).read_text(encoding="utf-8"))

    wave = hits_payload["wave"]
    hits = hits_payload["hits"]
    commands = hits_payload["commands"]
    frontier_medium_scopes = hits_payload.get("frontier_medium_scopes", {})
    searched_frontier = hits_payload.get("searched_frontier", [])
    wave_metrics = hits_payload.get("metrics", {})           # PLAN-20260804 Phase 0
    filtered_out = hits_payload.get("filtered_out", [])      # PLAN-20260804 Phase 1a/1b（監査記録）
    pre_noisy = set(hits_payload.get("pre_noisy", []))        # PLAN-20260806 Phase 2A（search 側で前倒し判定済み）
    module_files = hits_payload.get("module_files", {})       # PLAN-20260806 Phase 2A（confirmed_files 網羅維持用）
    budget_truncated = hits_payload.get("budget_truncated", [])
    seed_symbols = set(hits_payload.get("seed_symbols", []))

    # --- コミット妥当性の fail-loud（PLAN-20260806 Phase 3 Stage 1 §4.5(g)）---
    # 検証位置は「hits_payload 読み込み直後・_truncate_wave_section より前」。_truncate_wave_section は
    # hits 由来の wave で discovery-log を破壊的に切り捨てるため、後置すると確定済みログを失ってから
    # エラー終了することになり、ガードが守るはずの誤操作で被害が拡大する。
    if wave != data["current_wave"]:
        # 条件1: 渡された hits が現在の波と異なる（古い hits の誤投入）。
        # §4.5(g) 適用後は deferred_low が LOW フロンティアを古い波の値で上書きするため、
        # 消費済みエントリの復活・現在の繰り越し分の消失を招く。
        _err(f"hits の wave が現在の波と一致しません: hits={wave} / current_wave={data['current_wave']}")
    if data["state"] == "complete":
        # 条件2: 既に BFS が完了している。当該波の search 実行後に set-state complete を実行した state では
        # wave_write_complete: false かつ wave > last_completed_wave のまま complete になるため
        # 条件1・3 では捕捉できない。
        # set-state は current_wave を進めないため、続く search が完了済みの波番号で走り確定済み Wave セクションを
        # 破壊する（PLAN-20260808 不具合2）。追加の探索は新しい調査（run-add）で行う。
        _err("BFS は既に complete 状態です（commit-wave は実行できません。シンボルを足して調べる場合は"
             "/xddp-investigate {CR} ripple --adopt {シンボル} で新しい調査を作ってください）")
    if wave <= data.get("last_completed_wave", -1):
        # 条件3: 正常終了済みの波の再コミット（discovery-log・metrics.jsonl の二重追記）。
        # `wave_write_complete` を連言に含めてはならない: cmd_search が同キーを False にするため、
        # 「set-state で in-progress へ戻す → search → commit-wave」という現実の再開経路では
        # 必ず不成立になり、ガードが素通りして確定済み Wave セクションが切り捨てられる
        # （PLAN-20260808 不具合2）。
        # クラッシュ再開（search 済み・commit 未完）は wave == current_wave > last_completed_wave
        # となり本条件に掛からないため、正当な再コミットを妨げない。
        _err(
            f"Wave {wave} は既に正常終了済みです（last_completed_wave={data['last_completed_wave']}）。"
            f"二重コミットはできません。set-state で完了済みの波へ戻さないでください（{args.path}）。"
            f"戻した場合は run-reset（initial・cross-* は run-remove）で探索の状態を退避してやり直してください"
        )

    # PLAN-20260806 Phase 3 Stage 1 §4.5(g): search が判定した LOW 退避結果をここで state へ反映する。
    # 適用位置を discovery-log 生成部より前に固定するのは、complete 判定（not next_frontier and not
    # low_priority_frontier）だけでなく frontier 行の生成（「探索終了」/「MODULE_PRIORITY_LOW 分へ移行」）も
    # low_priority_frontier を参照するためで、後置すると discovery-log と bfs-state.json が食い違う。
    # キー欠損時（旧形式 hits）は既存値を変更しない（安全側の既定）。
    if "deferred_low" in hits_payload:
        data["low_priority_frontier"] = list(hits_payload["deferred_low"])

    hit_ids = {h["line_id"] for h in hits}
    class_by_id = {}
    for c in classification:
        lid = c.get("line_id")
        cls = c.get("classification")
        if cls not in CLASS_VALUES:
            _err(f"未知の classification 値です: {cls!r}（行 {lid}）")
        class_by_id[lid] = c
    class_ids = set(class_by_id.keys())
    if hit_ids != class_ids:
        missing = hit_ids - class_ids
        extra = class_ids - hit_ids
        _err(f"hits と classification の line_id が一致しません。missing={sorted(missing)} extra={sorted(extra)}")

    log_path = Path(data["discovery_log"])
    if not data["wave_write_complete"]:
        _truncate_wave_section(log_path, wave)

    def _entry_key(hit) -> str:
        return hit.get("entry") or _format_entry(hit["symbol"], hit["scope_file"])

    def _is_llm(hit) -> bool:
        return hit.get("route", "llm") == "llm"

    # 高ノイズシンボル判定（1パス目）。LLM 分類に回るヒットだけが対象（スライス判定・規則判定は予算が代わりを担う）。
    files_by_key = {}
    for h in hits:
        if _is_llm(h):
            files_by_key.setdefault(_entry_key(h), set()).add(h["file"])
    # pre_noisy（search 側の代表サブセット化でファイル数を過小計上しうる）を union することで、
    # 代表サブセット化後も伝播抑止条件（noisy_keys）が等価に保たれる。
    noisy_keys = {k for k, files in files_by_key.items() if len(files) > data["max_files_per_module"]} | pre_noisy

    # 同名 MEDIUM シンボル・異スコープ重複グループの特定
    multi_scope_symbols = {sym: scopes for sym, scopes in frontier_medium_scopes.items() if len(set(scopes)) >= 2}
    case_rows = []
    case_a_symbols = {}  # symbol -> (trigger_scope, discarded_scopes)
    for sym, scopes in multi_scope_symbols.items():
        scopes = sorted(set(scopes))
        sym_hits = [h for h in hits if h["symbol"] == sym and h["scope_file"] in scopes
                    and _entry_scope_kind(_entry_key(h)) == SCOPE_MEDIUM]
        total_hits = len(sym_hits)
        trigger_scope = None
        for h in sym_hits:
            cls = class_by_id[h["line_id"]]
            if cls.get("is_external_api") and cls["classification"] not in NO_PROPAGATION_CLASSES:
                trigger_scope = h["scope_file"]
                break
        if trigger_scope:
            discarded = [s for s in scopes if s != trigger_scope]
            case_a_symbols[sym] = (trigger_scope, discarded)
            case_rows.append((sym, scopes, LV.CASE_A, LV.action_promote_high(discarded)))
        elif total_hits == 0:
            case_rows.append((sym, scopes, LV.CASE_B, LV.ACTION_MANUAL_CHECK))
        else:
            case_rows.append((sym, scopes, LV.CASE_C, LV.ACTION_KEEP_VISITED))

    discarded_command_ids = set()
    for sym, (trigger_scope, discarded) in case_a_symbols.items():
        for c in commands:
            if c["kind"] == "MEDIUM" and c["scope"] in discarded:
                discarded_command_ids.add(c["command_id"])

    # 派生元の解決: シードのグローバル → その波のシード → 派生元の行ID → unknown-origin
    # シードのグローバルはエントリ文字列で持つため、ヒットのエントリで照合する。
    seed_globals = set(data.get("seed_globals") or [])

    def _origin_text(hit) -> str:
        if _entry_key(hit) in seed_globals:
            return LV.origin_seed_global(_entry_key(hit))
        if _entry_key(hit) in seed_symbols:
            return LV.origin_seed(hit["symbol"])
        origins = data["symbol_origin_map"].get(_entry_key(hit))
        if origins:
            return ", ".join(origins)
        return LV.ORIGIN_UNKNOWN

    # 同一性: ヒット1件の値（スライス判定が付けた identity。LLM 分類・値の無いものは name-only）と、検索したエントリの
    # 同一性（entry_identity。値の無いエントリは name-only）がともに resolved なら、経路の同一性は resolved。
    entry_identity = data.setdefault("entry_identity", {})

    def _path_identity(hit) -> str:
        cls = class_by_id[hit["line_id"]]
        if cls["classification"] == "false-positive":
            return LV.IDENTITY_NONE
        own = cls.get("identity") or LV.IDENTITY_NAME_ONLY
        if own == LV.IDENTITY_RESOLVED and entry_identity.get(_entry_key(hit)) == LV.IDENTITY_RESOLVED:
            return LV.IDENTITY_RESOLVED
        return LV.IDENTITY_NAME_ONLY

    path_identity = {h["line_id"]: _path_identity(h) for h in hits}

    rows = []
    next_candidates = []  # list of (entry_string, [origin_line_ids])
    new_symbol_origin = {}
    next_identity = {}    # 次の波のエントリの同一性（送り手の経路の1つでも resolved なら resolved）

    for h in hits:
        cls = class_by_id[h["line_id"]]
        cls_value = cls["classification"]
        key = _entry_key(h)
        enclosing = cls.get("enclosing_function") or "-"
        origin_text = _origin_text(h)
        next_syms = cls.get("next_symbols") or []
        noisy_stop = _is_llm(h) and key in noisy_keys
        if cls_value not in NO_PROPAGATION_CLASSES and not noisy_stop and not _is_discarded_scope(h, case_a_symbols):
            name_only_syms = set(cls.get("name_only_symbols") or [])
            for ns in next_syms:
                next_candidates.append((ns, h["line_id"]))
                new_symbol_origin.setdefault(ns, []).append(h["line_id"])
                resolved = path_identity[h["line_id"]] == LV.IDENTITY_RESOLVED and ns not in name_only_syms
                if resolved:
                    next_identity[ns] = LV.IDENTITY_RESOLVED
                else:
                    next_identity.setdefault(ns, LV.IDENTITY_NAME_ONLY)
        display_next = ", ".join(f"`{s}`" for s in next_syms) if (next_syms and cls_value not in NO_PROPAGATION_CLASSES) else "—"
        rows.append([
            h["line_id"], h["command_id"], f"`{key}`", h["file"], str(h["line_no"]),
            f"`{h['matched_text']}`",
            f"`{enclosing}`" if enclosing != "-" else "-",
            LV.propagation_label(cls_value, cls.get("slice")),
            CONFIDENCE_FOR_CLASS.get(cls_value, "-"),
            path_identity[h["line_id"]],
            display_next, origin_text,
        ])

    # ケースA: symbol(HIGH) を候補へ追加
    for sym, (trigger_scope, discarded) in case_a_symbols.items():
        inherited = []
        for s in set([trigger_scope] + discarded):
            inherited.extend(data["symbol_origin_map"].get(_format_entry(sym, s), []))
        next_candidates.append((sym, None))
        next_identity.setdefault(sym, LV.IDENTITY_NAME_ONLY)   # LLM 分類の is_external_api による昇格
        new_symbol_origin.setdefault(sym, [])
        new_symbol_origin[sym] = list(dict.fromkeys(new_symbol_origin[sym] + inherited))
        # ケースAトリガーとなった sym[MEDIUM:*] 自体の再追加は行わない
        next_candidates = [(e, o) for e, o in next_candidates if not (MEDIUM_RE.match(e) and _parse_entry(e)[0] == sym)]

    # visited 更新
    visited = set(data["visited"])
    for entry in searched_frontier:
        visited.add(entry)

    # シンボルの種類（予算の優先順位・ヒット側の除外に使う）: スライス判定・規則判定のエントリの next_symbol_kinds を
    # summary_key で登録する（同じ鍵に複数の種類が付いたら KIND_PRIORITY の順）。next_symbol_kinds が無いエントリは
    # enclosing_function と同じものを function、それ以外を value とする。LLM 分類の next_symbols は登録しない。
    kinds = data.setdefault("symbol_kinds", {})
    for h in hits:
        cls = class_by_id[h["line_id"]]
        if not cls.get("slice"):
            continue
        given = cls.get("next_symbol_kinds") or {}
        for ns in cls.get("next_symbols") or []:
            base = _parse_entry(ns)[0]
            key = summary_key(ns)
            if ns in given:
                kind = given[ns]
            else:
                kind = "function" if base == cls.get("enclosing_function") else "value"
            if key not in kinds or _kind_rank(kind) < _kind_rank(kinds[key]):
                kinds[key] = kind

    # 要約の拡大による再訪: スライス判定の next_symbol_summaries をシンボルごとにマージし、マージ前の要約より
    # 広がった visited 済みの関数シンボルを次の frontier に戻す（dedup の鍵が変わるため呼び出し元を判定し直す）。
    summaries = data.setdefault("symbol_summaries", {})
    merged_new = {}
    for h in hits:
        cls = class_by_id[h["line_id"]]
        for sym, summ in (cls.get("next_symbol_summaries") or {}).items():
            merged_new[sym] = _merge_summary(merged_new[sym], summ) if sym in merged_new else _merge_summary({}, summ)
    revisits = []
    # 再訪は summary_key で判定する（`f[FILE:p]` の関数シンボルも素名で再訪する。`[CLASS:…]` はそのクラスのエントリだけ。
    # MEDIUM のエントリは対象外）。
    visited_bases = {summary_key(e) for e in visited if _entry_scope_kind(e) != SCOPE_MEDIUM}
    for sym in sorted(merged_new):
        old = summaries.get(sym)
        new = _merge_summary(old, merged_new[sym]) if old else merged_new[sym]
        if old and sym in visited_bases and kinds.get(sym) == "function":
            grown = _summary_growth(old, new)
            if grown:
                revisits.append((sym, grown))
        summaries[sym] = new
    revisit_syms = {sym for sym, _ in revisits}

    # HIGH/MEDIUM 交差ルール + dedup
    seen = set()
    next_frontier = []
    high_visited = {e for e in visited if _parse_entry(e)[1] is None}
    for entry, _origin in next_candidates:
        if entry in seen:
            continue
        symbol, _scope = _parse_entry(entry)
        scope_kind = _entry_scope_kind(entry)
        # 交差ルールは MEDIUM だけ（`[FILE:…]` は同名の修飾なしのエントリとは別物）
        if scope_kind == SCOPE_MEDIUM and symbol in high_visited:
            continue
        if entry in visited and not (scope_kind != SCOPE_MEDIUM and summary_key(entry) in revisit_syms):
            continue
        seen.add(entry)
        next_frontier.append(entry)

    # 次の波のエントリの同一性（visited のエントリも、resolved の経路が届けば entry_identity だけを上げる。下げない）
    for entry, value in next_identity.items():
        _raise_identity(entry_identity, entry, value)

    # symbol_origin_map 更新
    for k, v in new_symbol_origin.items():
        existing = data["symbol_origin_map"].get(k, [])
        merged = list(dict.fromkeys(existing + v))
        data["symbol_origin_map"][k] = merged

    # confirmed_files 更新。false-positive のヒットだけでは確定せず、false_positive_files に記録する
    # （後の波で false-positive 以外の判定でヒットすれば、その波で確定して false_positive_files から外す）。
    # out-of-scope-discard は参照の事実を否定しない判定のため確定する。
    # 同一性（identity）は確信度とは独立に更新する（name-only → resolved に上げ、下げない）。
    fp_files = data.get("false_positive_files") or {}

    def _confirm(path_: str, conf: str, identity: str) -> None:
        existing = data["confirmed_files"].get(path_)
        if existing is None:
            data["confirmed_files"][path_] = {"wave": wave, "confidence": conf, "identity": identity}
            return
        if CONFIDENCE_RANK.get(conf, 0) > CONFIDENCE_RANK.get(existing["confidence"], 0):
            existing.update({"wave": wave, "confidence": conf})
        if identity == LV.IDENTITY_RESOLVED:
            existing["identity"] = LV.IDENTITY_RESOLVED
        else:
            existing.setdefault("identity", LV.IDENTITY_NAME_ONLY)

    for c in commands:
        conf = _confidence_label(c["kind"])
        for h in hits:
            if h["command_id"] != c["command_id"]:
                continue
            if class_by_id[h["line_id"]]["classification"] == "false-positive":
                if h["file"] not in data["confirmed_files"]:
                    fp_files.setdefault(h["file"], wave)
                continue
            fp_files.pop(h["file"], None)
            _confirm(h["file"], conf, path_identity[h["line_id"]])

    # PLAN-20260806 Phase 2A: pre-noisy シンボルの全ファイル（module_files）を confirmed_files へ反映する。
    # 非代表ファイルは hits に現れないためここで補う（confirmed_files 網羅の維持＝漏れゼロの要。全 pre-noisy シンボルは
    # HIGH のため confidence=HIGH）。module_files は代表ファイルも含み、代表行以外は判定していないため、代表行が
    # false-positive でも保守的に確定させる（縮退ありの確定ファイルは縮退なしの上位集合になる）。
    for files in module_files.values():
        for f in files:
            fp_files.pop(f, None)
            _confirm(f, "HIGH", LV.IDENTITY_NAME_ONLY)
    data["false_positive_files"] = fp_files

    # モジュール優先度の初期構築（Wave 0 完了時のみ）
    if data.get("module_catalog_file") and not data.get("module_priority_computed") and wave == 0:
        catalog_path = Path(data["module_catalog_file"])
        if catalog_path.exists():
            catalog_dirs, _, _, symbol_to_module = _parse_module_catalog(catalog_path.read_text(encoding="utf-8"))
            confirmed_modules = {_catalog_module_for_file(data["repo_path"], f, catalog_dirs)
                                 for f in data["confirmed_files"]}
            for entry in searched_frontier:
                sym, _scope = _parse_entry(entry)
                if sym in symbol_to_module:
                    confirmed_modules.add(symbol_to_module[sym])
            data["module_priority_map"] = _compute_module_priority(catalog_path.read_text(encoding="utf-8"), confirmed_modules)
            data["module_priority_computed"] = True
            data["module_priority_mode"] = "catalog"
    # PLAN-20260806 Phase 2B: module_catalog_file 不在時の簡易近傍優先（既存の catalog 経路は不変）。
    elif not data.get("module_catalog_file") and not data.get("module_priority_computed") and wave == 0:
        base_dirs = {_dir_for_file(data["repo_path"], f) for f in data["confirmed_files"]}
        if base_dirs:
            data["module_priority_map"] = _simple_neighbor_priority(data["repo_path"], base_dirs)
            data["module_priority_computed"] = True
            data["module_priority_mode"] = "simple"

    # 次波シンボルの module 記録（優先度マップがある場合の次波振り分けに使用）
    if data.get("module_priority_computed"):
        if data.get("module_priority_mode") == "simple":
            dir_fn = _dir_for_file
        else:
            catalog_path = Path(data.get("module_catalog_file") or "")
            catalog_dirs = (_parse_module_catalog(catalog_path.read_text(encoding="utf-8"))[0]
                            if catalog_path.is_file() else set())

            def dir_fn(repo_path, file_path, _dirs=catalog_dirs):
                return _catalog_module_for_file(repo_path, file_path, _dirs)
        for entry in next_frontier:
            if entry in data["symbol_module"]:
                continue
            for h in hits:
                if any(ns == entry for ns in (class_by_id[h["line_id"]].get("next_symbols") or [])):
                    data["symbol_module"][entry] = dir_fn(data["repo_path"], h["file"])
                    break

    # 高ノイズシンボルの記録
    newly_noisy = [k for k in noisy_keys if k not in data["high_noise_symbols"]]
    data["high_noise_symbols"].extend(newly_noisy)

    # --- discovery-log.md への書き出し ---
    log_lines = [f"## Wave {wave}", "", "### 実行コマンド一覧",
                 "| コマンドID | 種別 | パターン/対象シンボル | 対象スコープ | ヒット行数（生） |",
                 "|---|---|---|---|---|"]
    for c in commands:
        log_lines.append(
            f"| {_md_cell(c['command_id'])} | {_md_cell(c['kind'])} | `{_md_cell(c['pattern'])}` "
            f"| {_md_cell(c['scope'])} | {c['hit_count']} |"
        )
    log_lines.append("")
    excl = ",".join(data["exclude_patterns"]) if data["exclude_patterns"] else "(なし)"
    log_lines.append(f"**除外:** {excl}")
    log_lines.append("")
    # 注記の直後には必ず空行を置く（GFM の lazy continuation でテーブルが引用平文に吸収されるのを防ぐ）。
    log_lines.append(r"> セル内の \| はエスケープされた | である。")
    log_lines.append("")
    log_lines.append("| 行ID | コマンドID | 検索シンボル | ファイル | 行 | マッチ内容 | 含む関数/クラス | "
                      "伝播種別 | 確信度 | 同一性 | Wave {} 追加シンボル | 派生元 |".format(wave + 1))
    log_lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for row in rows:
        log_lines.append("| " + " | ".join(_md_cell(cell) for cell in row) + " |")
    log_lines.append("")
    if next_frontier:
        log_lines.append(f"→ Wave {wave + 1} frontier: " + ", ".join(
            f"`{_parse_entry(e)[0]}`[{_frontier_tag(e)}]" for e in next_frontier
        ))
    else:
        log_lines.append("→ 空。新規発見なし。探索終了。" if not data.get("low_priority_frontier") else
                          f"→ Wave {wave + 1} frontier: (MODULE_PRIORITY_LOW 分へ移行)")
    log_lines.append("")

    # 見出しの後の空行は specout_verify_counts.py が書き直す表と同じ形にするため（再検証で見出しが重複しない）。
    log_lines.append("### 件数一致検証")
    log_lines.append("")
    log_lines.append("| コマンドID | ヒット行数（生） | dedup除外 | フィルタ除外 | noise-collapse除外 | 記録行数 | 一致 |")
    log_lines.append("|---|---|---|---|---|---|---|")
    for c in commands:
        recorded = sum(1 for h in hits if h["command_id"] == c["command_id"])
        d = c.get("dedup_removed", 0)
        # 「フィルタ除外」列は保守的フィルタと予算による除外の合計（列の構成と照合式は変えない）。
        f = c.get("filter_removed", 0) + c.get("budget_removed", 0)
        nc = c.get("noise_collapse_removed", 0)
        # 生 = 記録 + dedup除外 + フィルタ除外 + noise-collapse除外
        mark = LV.verify_mark(c["hit_count"], recorded, d, f, nc,
                              discarded=c["command_id"] in discarded_command_ids)
        log_lines.append(f"| {_md_cell(c['command_id'])} | {c['hit_count']} | {d} | {f} | {nc} | {recorded} | {_md_cell(mark)} |")
    log_lines.append("")

    if newly_noisy:
        log_lines.append("## 高ノイズシンボル（上限超過のため波及停止）")
        log_lines.append("| シンボル | 発見波 | 発見ファイル数 | 備考 |")
        log_lines.append("|---|---|---|---|")
        for k in newly_noisy:
            sym, scope = _parse_entry(k)
            if k in pre_noisy:
                # PLAN-20260806 Phase 2A: search 側で前倒し縮退済み。真のファイル数は module_files
                # （全ファイル）にあり、files_by_key（代表サブセットのみ反映）より正確。
                file_count = len(module_files.get(k, files_by_key.get(k, set())))
                note = "前倒し縮退（代表行のみ分類、全ファイルはconfirmed_filesへ記録済み）"
            else:
                file_count = len(files_by_key.get(k, set()))
                note = "手動確認推奨"
            log_lines.append(f"| `{_md_cell(sym)}` | Wave {wave} | {file_count} | {_md_cell(note)} |")
        log_lines.append("")

    if case_rows:
        log_lines.append("## 同名 MEDIUM シンボル・異スコープ重複ログ（発生時のみ記録）")
        log_lines.append("| Wave | シンボル | 検出スコープ一覧 | ケース | 処置 |")
        log_lines.append("|---|---|---|---|---|")
        for sym, scopes, case_label, action in case_rows:
            scope_cell = ", ".join("`" + _md_cell(s) + "`" for s in scopes)
            log_lines.append(f"| Wave {wave} | `{_md_cell(sym)}` | {scope_cell} | {_md_cell(case_label)} | {_md_cell(action)} |")
        log_lines.append("")

    # PLAN-20260804 Phase 1a/1b: 除外行の監査記録（無音縮退の禁止）。dedup＝過去波で分類済みの再出現、
    # line-comment＝行全体が行コメント（拡張子で言語別解決）。人が漏れを検知できるよう全件記録する。
    if filtered_out:
        log_lines.append("## フィルタ除外一覧（Wave {}・監査用）".format(wave))
        log_lines.append("| ファイル | 行 | シンボル | 除外理由 |")
        log_lines.append("|---|---|---|---|")
        for fo in filtered_out:
            reason = {"dedup": "分類済み再出現（dedup）", "line-comment": "行コメント（保守的フィルタ）"}.get(fo["reason"], fo["reason"])
            log_lines.append(f"| {_md_cell(fo['file'])} | {fo['line_no']} | `{_md_cell(fo.get('entry') or fo['symbol'])}` "
                             f"| {_md_cell(reason)} |")
        log_lines.append("")

    _append_to_file(log_path, "\n".join(log_lines))

    # 打ち切り記録（予算・検索ツールの制約）。state の truncated が単一情報源。
    if budget_truncated:
        data.setdefault("truncated", []).extend(budget_truncated)
    _upsert_truncation_section(str(log_path), data)

    # 要約の拡大による再訪の記録。
    _upsert_section(str(log_path), REVISIT_HEADING_FMT.format(n=wave),
                    ("| シンボル | 広がった項目 |\n|---|---|\n"
                     + "\n".join(f"| `{_md_cell(sym)}` | {_md_cell(', '.join(grown))} |" for sym, grown in revisits)
                     + "\n") if revisits else "")

    # シードの直接参照ファイル（シードが偽陽性・out-of-scope-discard 以外でヒットしたファイル）。
    seed_direct = set(data.get("seed_direct_files") or [])
    seed_direct_hits = dict(data.get("seed_direct_hits") or {})
    for h in hits:
        if _entry_key(h) in seed_symbols and class_by_id[h["line_id"]]["classification"] not in NO_PROPAGATION_CLASSES:
            seed_direct.add(h["file"])
            seed_direct_hits[h["file"]] = seed_direct_hits.get(h["file"], 0) + 1
    data["seed_direct_files"] = sorted(seed_direct)
    data["seed_direct_hits"] = dict(sorted(seed_direct_hits.items()))

    # PLAN-20260806 Phase 3 Stage 2 §4.5(e): 並列 classifier が discovery-log.md を各自 Edit すると
    # 書き込み競合が起きるため、書き手を commit-wave（単一）に集約する。ファイル未指定時は
    # 何もしない（既存呼び出しと完全に同一挙動＝後方互換）。
    if args.unsupported_patterns:
        unsupported_entries = json.loads(Path(args.unsupported_patterns).read_text(encoding="utf-8"))
        _append_unsupported_patterns(log_path, unsupported_entries)

    # 当該波で分類した (symbol,file,line,scope_class) を classified_locations へ登録する。鍵のスコープ種別は
    # search が検索した時点の値（loc_scope_class。要約付きの関数シンボルは HIGH#{要約の正規形}）をそのまま使う。
    classified_set = set(data.get("classified_locations") or [])
    for h in hits:
        sc_class = h.get("loc_scope_class") or ("HIGH" if h["scope_file"] is None else h["scope_file"])
        classified_set.add("\x00".join([h["symbol"], h["file"], str(h["line_no"]), sc_class]))
    data["classified_locations"] = sorted(classified_set)
    # 肥大対策（PLAN-20260804 §3.1・指摘#6）: サイズを metrics に記録し、閾値超で discovery-log へ一度だけ警告。
    # （confirmed_files 由来キーの自動退避は「最も再ヒットしやすい確定ファイルの dedup 効果を失わせる」ため
    #  既定では行わず、サイズ監視＋警告で肥大を可視化する方針とした。詳細は PLAN §3.1 実装メモ参照。）
    cl_size = len(classified_set)
    CLASSIFIED_LOCATIONS_WARN = 200000
    if cl_size > CLASSIFIED_LOCATIONS_WARN and not data.get("classified_locations_warned"):
        _append_to_file(log_path, f"\n> ⚠️ classified_locations が {cl_size} 件に到達（dedup 用集合の肥大）。"
                                   "state ファイルの load/write コスト増に注意。\n")
        data["classified_locations_warned"] = True

    # PLAN-20260806 Phase 3 Stage 1 §4.5(c)(d): 分類区間の壁時計を算出する。
    # 一次防御は波一致検証（α＝開始時刻の波不一致なら null）。算出の成否によらず2キーは消費後破棄する。
    classify_started_at = data.get("classify_started_at")
    classify_started_wave = data.get("classify_started_wave")
    classify_wall_ms = None
    classify_wall_ms_reused = None
    if classify_started_at is not None and classify_started_wave == wave:
        # 再利用波の判定（過小計測の防止）: §4.7 の再開手順は既存 classification の再利用を許容するため、
        # 再利用波の classify_wall_ms は実際の分類所要時間ではなく数秒〜数十秒の過小値になる。
        # classification ファイルの mtime が再 search より古ければ再利用と機械判定する
        # （LLM の自己申告に依存しない）。mtime が取得できない異常時は判定不能（null）とし、
        # 計測専用の値のため commit-wave 自体は失敗させない。
        # 既知の限界（BUG-005, PLAN-20260901）: NTP補正等でシステム時刻が調整されると、mtime と
        # classify_started_at の前後関係が実態と逆転する可能性があり、本ロジックはこの逆転を
        # 検出しない（両者とも過去時刻のまま相対順序だけが入れ替わるケースは reused の判定を
        # 誤りうる）。完全に検出するには単調クロックの併用や内容ハッシュ化が必要だが、この値は
        # metrics.jsonl の計測専用フィールドでありデータの正しさ（line_id 照合等）には影響しない
        # ため、対応は見送る。
        # PLAN-20260806 Phase 3 Stage 2 §4.5(d)「判定方法〔S2〕」: --classification は
        # merge_classification.py が毎波その場で生成するため OS mtime では再利用を検出できない。
        # --chunk-mtime-min（merge_classification.py が集めたチャンク OUT_FILE mtime の最小値）が
        # 指定されていればその値を優先し、未指定なら従来どおりファイル mtime を用いる（S1 呼び出しは不変）。
        reuse_mtime = args.chunk_mtime_min if args.chunk_mtime_min is not None else _file_mtime(Path(args.classification))
        if reuse_mtime is not None:
            classify_wall_ms_reused = reuse_mtime < classify_started_at
        if not classify_wall_ms_reused:
            classify_wall_ms = int((time.time() - classify_started_at) * 1000)
    _drop_classify_timer(data)
    # 値なし（null）と閾値内（false）を集計側で区別できるよう、null の場合は false ではなく null とする。
    classify_wall_ms_suspect = (
        None if classify_wall_ms is None else classify_wall_ms > CLASSIFY_WALL_MS_SUSPECT_THRESHOLD_MS
    )

    # PLAN-20260804 Phase 0: per-wave metrics を bfs-state.json と同じディレクトリの metrics.jsonl へ1行追記。
    # 時間値（search_ms・classify_wall_ms）は非決定のため metrics 専用とし state 判定には持ち込まない
    # （再開の決定性保持）。
    # slice_classify_ms: スライス用チャンクの判定時間（specout_slice.py classify の elapsed_ms）。
    # classify_wall_ms は「スライス判定・規則判定と LLM 分類の合計」であり、LLM 分類の所要時間を見る場合は
    # llm_hits > 0 の波について classify_wall_ms - slice_classify_ms を使う（波ループで b-0 が b-1 より先に順に走る）。
    slice_classify_ms = None
    slice_class_path = Path(args.hits).parent / f"wave-{wave}-chunk-S-class.json"
    if slice_class_path.is_file():
        try:
            slice_classify_ms = json.loads(slice_class_path.read_text(encoding="utf-8")).get("elapsed_ms")
        except ValueError:
            slice_classify_ms = None
    route_hits = {"slice": 0, "llm": 0}
    for h in hits:
        route_hits["llm" if _is_llm(h) else "slice"] += 1
    engine = data.get("slice_engine") or "rule"
    metrics_line = {
        "wave": wave,
        "search_ms": wave_metrics.get("search_ms", 0),
        "index_build_ms": wave_metrics.get("index_build_ms", 0),
        "raw_hits": wave_metrics.get("raw_hits", 0),
        "dedup_removed": wave_metrics.get("dedup_removed", 0),
        "filter_removed": wave_metrics.get("filter_removed", 0),
        "noise_collapse_removed": wave_metrics.get("noise_collapse_removed", 0),
        "classified": len(hits),
        "hit_budget_removed": wave_metrics.get("hit_budget_removed", 0),
        "llm_budget_removed": wave_metrics.get("llm_budget_removed", 0),
        "slice_hits": route_hits["slice"] if engine == "slice" else 0,
        "rule_hits": route_hits["slice"] if engine != "slice" else 0,
        "llm_hits": route_hits["llm"],
        "slice_classify_ms": slice_classify_ms,
        "revisit_count": len(revisits),
        "classified_locations_size": cl_size,
        "next_frontier": len(next_frontier),
        # PLAN-20260806 Phase 3 Stage 1 §4.5(d)
        "classify_wall_ms": classify_wall_ms,
        "classify_wall_ms_reused": classify_wall_ms_reused,
        "classify_wall_ms_suspect": classify_wall_ms_suspect,
        "chunk_count": args.chunk_count,
        "batch_count": args.batch_count,       # 観測値（呼び出し側が実際に起動したバッチ数）
        "parallelism": args.parallelism,       # 設定値（実際の並列起動数の観測値ではない）
    }
    metrics_path = Path(args.path).parent / "metrics.jsonl"
    with open(metrics_path, "a", encoding="utf-8", newline="\n") as mf:
        mf.write(json.dumps(metrics_line, ensure_ascii=False) + "\n")

    # --- 状態更新 ---
    data["visited"] = sorted(visited)
    data["frontier"] = next_frontier
    data["last_completed_wave"] = wave
    data["wave_write_complete"] = True
    data["confirmed_file_count"] = len(data["confirmed_files"])

    if not next_frontier and not data.get("low_priority_frontier"):
        data["state"] = "complete"
    else:
        data["current_wave"] = wave + 1

    _upsert_confirmed_files_section(log_path, data)
    _upsert_false_positive_files_section(log_path, data)
    _write_state(state_path, data)

    print(json.dumps({
        "ok": True, "wave": wave, "state": data["state"], "next_frontier_count": len(next_frontier),
        "high_noise_symbols": newly_noisy, "case_a_promoted": list(case_a_symbols.keys()),
        "dedup_removed": metrics_line["dedup_removed"], "filter_removed": metrics_line["filter_removed"],
        "noise_collapse_removed": metrics_line["noise_collapse_removed"],
        "classified_locations_size": cl_size, "revisit_count": len(revisits),
        "truncated_count": len(budget_truncated),
    }, ensure_ascii=False))


def _frontier_tag(entry: str) -> str:
    """frontier の行の表示: 修飾なしは HIGH、MEDIUM は MEDIUM、FILE・CLASS はスコープ込み（FILE:path・CLASS:ClassName）。"""
    kind = _entry_scope_kind(entry)
    if kind in (SCOPE_FILE, SCOPE_CLASS):
        return f"{kind}:{_parse_entry(entry)[1]}"
    return "MEDIUM" if kind == SCOPE_MEDIUM else "HIGH"


def _is_discarded_scope(hit, case_a_symbols) -> bool:
    """ケースA の破棄（MEDIUM のヒットだけ。同じファイルの `[FILE:…]` のヒットは破棄しない）。"""
    sym = hit["symbol"]
    scope = hit["scope_file"]
    entry = hit.get("entry") or _format_entry(sym, scope)
    if sym in case_a_symbols and scope is not None and _entry_scope_kind(entry) == SCOPE_MEDIUM:
        _trigger, discarded = case_a_symbols[sym]
        return scope in discarded
    return False


# ---------------------------------------------------------------------------
# status / set-state / merge-frontier / import
# ---------------------------------------------------------------------------

def cmd_status(args) -> None:
    data = _load_state(Path(args.path))
    if getattr(args, "brief", False):
        # PLAN-20260806 Phase 3 Stage 2 §4.5(f): remaining_frontier_count は commit-wave の complete 判定
        # （not next_frontier and not low_priority_frontier）と同じ集合＝frontier + low_priority_frontier。
        # bfs-state.json に next_frontier というフィールドは存在しない（state 由来でないことが名前から
        # 分かるよう remaining_frontier_count とする）。
        remaining = len(data.get("frontier") or []) + len(data.get("low_priority_frontier") or [])
        print(json.dumps({
            "ok": True,
            "state": data["state"],
            "current_wave": data["current_wave"],
            "wave_write_complete": data["wave_write_complete"],
            "remaining_frontier_count": remaining,
            "confirmed_file_count": data.get("confirmed_file_count", 0),
            "max_wave_depth": data.get("max_wave_depth", 6),
            "truncated_wave_limit_count": sum(1 for t in data.get("truncated") or []
                                              if t.get("reason") == LV.TRUNC_WAVE_LIMIT),
            "slice_engine": data.get("slice_engine") or "rule",
            "seed_direct_file_count": len(data.get("seed_direct_files") or []),
            "seed_budget_truncated_count": len(_seed_budget_truncated(data)),
            "name_only_file_count": _name_only_file_count(data),
        }, ensure_ascii=False))
        return
    print(json.dumps({"ok": True, **data}, ensure_ascii=False))


def _seed_budget_truncated(data: dict) -> list:
    """予算（hit-budget）で丸ごと打ち切った投入シンボル（第0波のシード・人が入れたシンボル。シードのグローバルを除く）。"""
    seed_globals = set(data.get("seed_globals") or [])
    entry_syms = set(data.get("entry_point_symbols") or [])
    out = []
    for t in data.get("truncated") or []:
        if t.get("reason") != LV.TRUNC_HIT_BUDGET:
            continue
        e = t.get("symbol") or ""
        if _seed_entries([e], int(t.get("wave") or 0), seed_globals, entry_syms):
            out.append(e)
    return sorted(set(out))


def cmd_set_state(args) -> None:
    if args.state not in VALID_STATES:
        _err(f"不正な状態です: {args.state}（有効値: {', '.join(sorted(VALID_STATES))}）")
    state_path = Path(args.path)
    data = _load_state(state_path)
    data["state"] = args.state
    _drop_classify_timer(data)  # PLAN-20260806 Phase 3 Stage 1 §4.5(c)（search を経ない状態遷移）
    _write_state(state_path, data)
    print(json.dumps({"ok": True, "state": data["state"]}, ensure_ascii=False))


def cmd_merge_frontier(args) -> None:
    state_path = Path(args.path)
    data = _load_state(state_path)
    symbols = _split_csv(args.symbols)
    _validate_frontier_format(symbols)
    added = [s for s in symbols if s not in data["frontier"]]
    data["frontier"].extend(added)
    result = {"ok": True, "added": added, "frontier_count": len(data["frontier"])}
    payload = None
    if getattr(args, "summaries_file", None):
        p = Path(args.summaries_file)
        if not p.is_file():
            _err(f"--summaries-file が見つかりません: {p}")
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            _err(f"--summaries-file を JSON として読めません: {p}（{e}）")
        if not isinstance(payload, dict) or not isinstance(payload.get("targets"), list) \
                or not isinstance(payload.get("summaries"), dict):
            _err(f"--summaries-file の形式が不正です（{{targets: [...], summaries: {{...}}}}）: {p}")
    # 同一性: シードのグローバルは resolved（シードの要約で extern の宣言が見えない定義として解決したもの
    # 〔--summaries-file の name_only〕は name-only）。それ以外は既存の値を保つ。
    resolved = set(symbols) if getattr(args, "as_seed_globals", False) else set()
    _set_input_identity(data, list(symbols), resolved,
                        set((payload or {}).get("name_only") or []))
    if getattr(args, "as_seed_globals", False) and symbols:
        # シード関数が書くグローバル: シードの診断（未ヒット・ヒット過多・予算）に混ぜず、変数シンボルとして扱う。
        existing = list(data.get("seed_globals") or [])
        data["seed_globals"] = existing + [s for s in symbols if s not in existing]
        # シード要約の取り込みは第0波の検索の前に行うので、このとき frontier にあるのは投入済みのシードだけ
        also = list(data.get("seed_globals_also_seed") or [])
        data["seed_globals_also_seed"] = also + [s for s in symbols
                                                 if s not in added and s not in existing and s not in also]
        kinds = data.setdefault("symbol_kinds", {})
        for sym in symbols:
            key = summary_key(sym)
            if key not in kinds or _kind_rank("variable") < _kind_rank(kinds[key]):
                kinds[key] = "variable"
    if payload is not None:
        summaries = data.setdefault("symbol_summaries", {})
        for sym, summ in payload["summaries"].items():
            summaries[sym] = _merge_summary(summaries[sym], summ) if sym in summaries else _merge_summary({}, summ)
        done = set(payload["targets"])
        data["seed_summary_pending"] = [s for s in data.get("seed_summary_pending") or [] if s not in done]
        result["summaries_merged"] = len(payload["summaries"])
        result["seed_summary_pending_count"] = len(data["seed_summary_pending"])
    _write_state(state_path, data)
    print(json.dumps(result, ensure_ascii=False))


def _mark_seed_summary_pending(data: dict, entries: list) -> None:
    """判定エンジンが slice なら、人が入れたシンボルを「シード要約の取り込み待ち」に加える（search が exit 6 で検出する）。
    `x[FILE:p]`・`x[CLASS:X]` はエントリ文字列のまま記録する（seed-summary が p から呼べる定義・X の定義で要約する）。
    それ以外は素名。"""
    if (data.get("slice_engine") or "rule") != "slice":
        return
    pending = list(data.get("seed_summary_pending") or [])
    for e in entries:
        sym = e if _entry_scope_kind(e) in (SCOPE_FILE, SCOPE_CLASS) else _parse_entry(e)[0]
        if sym and sym not in pending:
            pending.append(sym)
    data["seed_summary_pending"] = pending


def cmd_extend(args) -> None:
    """探索の延長: max_wave_depth を引き上げ、波数上限で打ち切ったエントリを frontier に戻す（状態によらない）。"""
    state_path = Path(args.path)
    data = _load_state(state_path)
    old = int(data.get("max_wave_depth", 6))
    if args.max_wave <= old:
        print(json.dumps({"ok": True, "extended": False, "max_wave_depth": old, "state": data["state"]},
                         ensure_ascii=False))
        return
    data["max_wave_depth"] = args.max_wave
    restored = []
    if data["state"] == "complete":
        keep = []
        for t in data.get("truncated") or []:
            if t.get("reason") == LV.TRUNC_WAVE_LIMIT:
                restored.append(t)
            else:
                keep.append(t)
        if restored:
            data["truncated"] = keep
            for t in restored:
                key = "low_priority_frontier" if t.get("from") == "low" else "frontier"
                if t["symbol"] not in data.setdefault(key, []):
                    data[key].append(t["symbol"])
            data["state"] = "in-progress"
            data["wave_write_complete"] = True
    _drop_classify_timer(data)
    _write_state(state_path, data)
    lines = [f"- {args.today}: 波数上限を {old} → {args.max_wave} に引き上げた（状態: {data['state']}）"]
    if restored:
        lines.append("- 波数上限で打ち切ったところから探索を続けるシンボル: "
                     + ", ".join(f"`{t['symbol']}`" for t in restored))
    _append_to_file(Path(data["discovery_log"]),
                    "\n" + EXTEND_HEADING_FMT.format(old=old, new=args.max_wave) + "\n\n" + "\n".join(lines) + "\n")
    _upsert_truncation_section(data.get("discovery_log") or "", data)
    print(json.dumps({"ok": True, "extended": True, "restored_count": len(restored), "state": data["state"],
                      "max_wave_depth": args.max_wave}, ensure_ascii=False))


def cmd_switch_engine(args) -> None:
    """判定エンジンを rule に切り替える（tree-sitter を使えなくなり、人が規則判定で続けると選んだ場合だけ）。"""
    state_path = Path(args.path)
    data = _load_state(state_path)
    if args.to != "rule":
        _err(f"switch-engine は rule への切り替えだけを行います（--to {args.to}）")
    before = data.get("slice_engine") or "rule"
    if before == "rule":
        print(json.dumps({"ok": True, "switched": False}, ensure_ascii=False))
        return
    wave = data["current_wave"]
    data["slice_engine"] = "rule"
    data["seed_summary_pending"] = []   # 規則判定は要約を使わない（search の exit 6 を解消する）
    data.pop("preprocess", None)        # 規則判定はマクロを置き換えない
    _write_state(state_path, data)
    log_path = data.get("discovery_log") or ""
    _append_to_file(Path(log_path), "\n" + ENGINE_SWITCH_HEADING_FMT.format(n=wave) + "\n\n"
                    f"- {args.today}: 判定エンジンを {before} から rule に切り替えた（理由: tree-sitter unavailable）。"
                    f"Wave {wave} 以降はグローバル変数の読み手・関数の外のヒットの値を追わず、要約を使った判定と再訪をしない。\n")
    _replace_engine_line(log_path, data)
    print(json.dumps({"ok": True, "switched": True, "wave": wave}, ensure_ascii=False))


def _replace_engine_line(log_path_str: str, data: dict) -> None:
    """「## 探索設定」の判定先の行と置き換えたマクロの行を state の値で書き直す。"""
    if not log_path_str or not Path(log_path_str).is_file():
        return
    p = Path(log_path_str)
    text = p.read_text(encoding="utf-8")
    new_line = f"- 判定先: {_engine_desc(data.get('slice_engine') or 'rule', data.get('engine_exts') or [])}"
    new_text = re.sub(r"(?m)^- 判定先: .*$", lambda m: new_line, text, count=1)
    pre_line = _preprocess_line(data.get("slice_engine") or "rule", data.get("preprocess"))
    new_text = re.sub(r"(?m)^- 置き換えたマクロ: .*$", lambda m: pre_line, new_text, count=1)
    if new_text != text:
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)


def _read_ignore_calls(path: Path) -> str:
    """slice-ignore-calls.txt を読む: UTF-8、末尾の改行1つ（\\n または \\r\\n）だけを除く。複数行は exit 1。"""
    value = path.read_bytes().decode("utf-8")
    if value.endswith("\r\n"):
        value = value[:-2]
    elif value.endswith("\n"):
        value = value[:-1]
    if "\n" in value or "\r" in value:
        _err(f"影響なしとみなす呼び出しのファイルは1行で書いてください: {path}")
    return value


def cmd_import(args) -> None:
    state_path = Path(args.path)
    md_path = Path(args.__dict__["from"]) if args.__dict__.get("from") else _md_path_for(state_path)
    if not md_path.exists():
        _err(f"インポート元の checkpoint.md が見つかりません: {md_path}")
    text = md_path.read_text(encoding="utf-8")
    # _default_state() から再構築し checkpoint.md に記載のあるラベルのみを復元する方式のため、
    # classify_started_at / classify_started_wave（PLAN-20260806 Phase 3 Stage 1 §4.5(c)）は
    # 自動的に消える。**この2キーを復元対象に加えてはならない**（計測専用であり、
    # 復元すると別の波の開始時刻から差分が算出されて classify_wall_ms が汚染される）。
    data = _default_state()
    for line in text.split("\n"):
        m = re.match(r"^\*\*(?P<label>[^*]+?)：\*\*\s*(?P<value>.*)$", line.strip())
        if not m:
            continue
        label, value = m.group("label"), m.group("value").strip()
        if label == "状態":
            data["state"] = value
        elif label == "現在 Wave 番号":
            data["current_wave"] = int(value) if value.lstrip("-").isdigit() else 0
        elif label == "最終完了 Wave":
            data["last_completed_wave"] = int(value) if value.lstrip("-").isdigit() else -1
        elif label == "Wave 書き込み完了":
            data["wave_write_complete"] = value.lower() == "true"
        elif label == "確定ファイル数":
            data["confirmed_file_count"] = int(value) if value.isdigit() else 0
        elif label == "除外パターン":
            data["exclude_patterns"] = _split_csv(value)
        elif label == "投入シンボル（ENTRY_POINTS）":
            data["entry_point_symbols"] = _split_csv(value)
        elif label == "最大波数" and value.isdigit():
            data["max_wave_depth"] = int(value)
        elif label == "探索の起点の波" and value.isdigit():
            data["wave_origin"] = int(value)
        elif label == "1波の予算" and value.isdigit():
            data["wave_hit_budget"] = int(value)
        elif label == "LLM 分類の上限" and value.isdigit():
            data["llm_hit_budget"] = int(value)
        elif label == "判定エンジン" and value in SLICE_ENGINES:
            data["slice_engine"] = value
        elif label == "判定エンジンの対象拡張子":
            data["engine_exts"] = _split_csv(value)
        elif label == ".h の解析言語" and value in ("c", "cpp"):
            data["slice_h_as"] = value
        elif label == "シードのグローバル":
            data["seed_globals"] = _split_csv(value)
        elif label == "シードのグローバルのうち投入シンボル":
            data["seed_globals_also_seed"] = _split_csv(value)
        elif label == "シード要約の取り込み待ち":
            data["seed_summary_pending"] = _split_csv(value)

    def _section(heading: str) -> list:
        lines = text.split("\n")
        try:
            start = lines.index(heading) + 1
        except ValueError:
            return []
        items = []
        for line in lines[start:]:
            stripped = line.strip()
            if stripped.startswith("## "):
                break
            if stripped and stripped != "(なし)":
                items.append(stripped)
        return items

    data["visited"] = _section("## Visited")
    data["frontier"] = _section("## Frontier")
    if args.repo_path:
        data["repo_path"] = args.repo_path
    if args.discovery_log:
        data["discovery_log"] = args.discovery_log
    # 影響なしとみなす呼び出し（正規表現）は人可読ビューから読み戻さず、Step A-Seed が書いたファイルから復元する
    # （バッククォートや前後の空白があっても値が変わらないようにするため）。
    ignore_path = state_path.parent / "slice-ignore-calls.txt"
    ignore_missing = not ignore_path.is_file()
    if not ignore_missing:
        data["slice_ignore_calls"] = _read_ignore_calls(ignore_path)
    _write_state(state_path, data)
    warnings = [
        "checkpoint.md からの import は人可読ビューに含まれる情報のみを復元します。",
        "confirmed_files, false_positive_files, symbol_origin_map, classified_locations, module_priority_map, "
        "low_priority_frontier, symbol_module, scope_summary, truncated, symbol_summaries, symbol_kinds, "
        "seed_direct_files, seed_direct_hits, entry_identity は初期化されるため、既存の探索履歴が失われます"
        "（scope_summary が失われると classifier の out-of-scope-discard 判定が機能しなくなり、"
        "保守的フォールバックにより全ヒットが通常の伝播種別判定へ回ります。truncated が失われると"
        "「## 打ち切り記録」は次の書き出しで空から作り直されます）。",
        "完全な状態を復元する場合は bfs-state.json のバックアップから復元してください（同じシードでやり直す場合は run-reset〔initial・cross-* は run-remove〕で探索の状態を退避する）。",
    ]
    if ignore_missing:
        warnings.append(f"{ignore_path} が無いため、slice_ignore_calls（影響なしとみなす呼び出し）は空にしました。")
    log_path_str = data.get("discovery_log") or ""
    if log_path_str:
        log_path = Path(log_path_str)
        if log_path.exists():
            _append_to_file(log_path, "\n> ⚠️ import 警告:\n" + "\n".join("> " + w for w in warnings) + "\n")
    print(json.dumps({"ok": True, "state": data["state"], "imported_from": str(md_path),
                      "warnings": warnings}, ensure_ascii=False))


def _wave0_block_span(text: str):
    """discovery-log.md 全文から Wave 0 ブロックの境界（開始・終了の文字オフセット）を求める。

    `cmd_funcmap_counts`（funcmap 直接呼び出し元数の機械算出）が使う境界検出。
    '## Wave 0' が見つからない場合は (None, None) を返す（呼び出し側が fail-loud する）。
    """
    wave0_heading = "## Wave 0"
    wave0_idx = text.find(wave0_heading)
    if wave0_idx == -1:
        return None, None
    wave1_idx = text.find("## Wave 1", wave0_idx)
    confirmed_idx = text.find(CONFIRMED_FILES_HEADING, wave0_idx)
    boundaries = [b for b in (wave1_idx, confirmed_idx) if b != -1]
    wave0_end = min(boundaries) if boundaries else len(text)
    return wave0_idx, wave0_end


# 第0波のシードの行（派生元 `seed(X)`）だけを数える。シードのグローバル（`seed-global(X)`）は一致しない。
_FUNCMAP_ORIGIN_RE = re.compile(r"^seed\((.+)\)$")
_FUNCMAP_SEED_GLOBAL_RE = re.compile(r"^seed-global\((.+)\)$")


class _FuncmapError(Exception):
    """discovery-log の Wave 0 のヒット表を数えられない（書式・データ行なし）。"""


def _funcmap_count(text: str, label: str) -> dict:
    """discovery-log の本文の Wave 0 ヒット表から {"symbol_files", "n_rows", "skipped", "false_positive_rows"} を求める。
    数えられない場合は _FuncmapError（メッセージに `label`）。"""
    wave0_idx, wave0_end = _wave0_block_span(text)
    if wave0_idx is None:
        raise _FuncmapError(f"'## Wave 0' 見出しが見つかりません（discovery-log.md 未生成または旧形式）: {label}")

    block_lines = text[wave0_idx:wave0_end].split("\n")

    header_idx = None
    header_cells = None
    for i, line in enumerate(block_lines):
        cells = _split_row(line)
        if cells and cells[0] == "行ID" and "ファイル" in cells and "派生元" in cells and "伝播種別" in cells:
            header_idx = i
            header_cells = cells
            break
    if header_idx is None:
        raise _FuncmapError(f"Wave 0 のヒットテーブルのヘッダ列が期待と不一致です（discovery-log.md 未生成または旧形式）: {label}")

    file_col = header_cells.index("ファイル")
    origin_col = header_cells.index("派生元")
    label_col = header_cells.index("伝播種別")
    n_cols = len(header_cells)

    data_start = header_idx + 2  # ヘッダ行の次はセパレータ行（|---|...|）
    data_end = data_start
    while data_end < len(block_lines) and block_lines[data_end].strip().startswith("|"):
        data_end += 1

    n_rows = data_end - data_start
    if n_rows == 0:
        raise _FuncmapError(f"Wave 0 のヒットテーブルにデータ行が1件もありません: {label}")

    symbol_files: dict = {}
    skipped: list = []
    seed_global_rows = 0
    false_positive_rows = 0
    for i in range(data_start, data_end):
        cells = _split_row(block_lines[i])
        if len(cells) != n_cols:
            raise _FuncmapError(
                f"Wave 0 ヒットテーブルの行の列数がヘッダと不一致です"
                f"（ヘッダ{n_cols}列/データ{len(cells)}列）: {block_lines[i][:120]}"
            )
        line_id = cells[0]
        file_cell = cells[file_col]
        origin_cell = cells[origin_col]
        if _FUNCMAP_SEED_GLOBAL_RE.match(origin_cell):
            # シードのグローバルの行は数えず、書式不一致の行にも入れない（書式エラーのように見せないため）。
            seed_global_rows += 1
            continue
        m = _FUNCMAP_ORIGIN_RE.match(origin_cell)
        if not m:
            skipped.append((line_id, origin_cell))
            continue
        files = symbol_files.setdefault(m.group(1), set())
        if cells[label_col] == "false-positive":
            # コメント・文字列の中等のヒットは呼び出し元として数えない（書式は解析済みのためスキップにも入れない）。
            false_positive_rows += 1
            continue
        files.add(file_cell)

    if len(skipped) == n_rows - seed_global_rows:
        raise _FuncmapError(
            f"Wave 0 ヒットテーブルの全 {n_rows - seed_global_rows} 行（シードのグローバルの行を除く）が"
            f"派生元の書式不一致でスキップされました（『seed(...)』形式に一致する行が0件）: {label}"
        )
    return {"symbol_files": symbol_files, "n_rows": n_rows, "skipped": skipped,
            "false_positive_rows": false_positive_rows}


def cmd_funcmap_counts(args) -> None:
    """PLAN-20260913: discovery-log.md の Wave 0 ヒットテーブルから、初期シンボルごとの
    直接呼び出し元数（Wave 0 発見ユニークファイル数。伝播種別が `false-positive` の行は数えない）を機械的に算出する。
    `seed(X)` の行がすべて `false-positive` の X は 0 件の行を出す（測定済みで 0 件。行が無いと未測定と区別できない）。

    `--repo-dir` は採用した各調査の第0波を数える。数えられない調査は除き（stdout の `skipped_runs` と出力の注記）、
    全部の調査で数えられなければ exit 1。同じシンボルの値が調査どうしで違えば、表のセルには最大の整数を書き、
    表の後の「## 値の食い違い」節に調査ごとの値を書く。

    従来 xddp-specout-document-agent（funcmap 生成）と reviewer-checklists/SPO.md
    （チェック項目4の再集計）が同じ計数を LLM で2回独立に行っていたのを解消し、本コマンドの
    出力を単一情報源（オラクル）とする。CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」に従う。
    """
    out_path = Path(args.out)

    def _fail(msg: str) -> None:
        # 失敗時に陳腐化した既存 --out を残すと、Step A2 側の「存在確認のみ」ロジックが
        # 古い成功実行の counts ファイルを新鮮なオラクルと誤認してしまう（オラクルの陳腐化防止）。
        if out_path.exists():
            out_path.unlink()
        _err(msg)

    if bool(args.discovery_log) == bool(args.repo_dir):
        print("funcmap-counts: --discovery-log と --repo-dir のどちらか一方を指定してください", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    results, skipped_runs = [], []
    if args.discovery_log:
        log_path = Path(args.discovery_log)
        if not log_path.exists():
            _fail(f"discovery-log.md が見つかりません: {log_path}")
        try:
            results.append(("", str(log_path), _funcmap_count(log_path.read_text(encoding="utf-8"), str(log_path))))
        except _FuncmapError as e:
            _fail(str(e))
    else:
        repo_dir = Path(args.repo_dir)
        reg = _load_runs(repo_dir)
        adopted = _adopted_names(reg)
        if not adopted:
            _fail(f"採用した波紋調査がありません: {_runs_path(repo_dir)}")
        for run in adopted:
            log_path = _run_log_path(repo_dir, run)
            if not log_path.is_file():
                skipped_runs.append({"run": run, "reason": f"discovery-log.md が見つかりません: {log_path}"})
                continue
            try:
                results.append((run, str(log_path),
                                _funcmap_count(log_path.read_text(encoding="utf-8"), str(log_path))))
            except _FuncmapError as e:
                skipped_runs.append({"run": run, "reason": str(e)})
        if not results:
            _fail("採用したどの調査の第0波も数えられませんでした: "
                  + "; ".join(f"{x['run']}: {x['reason']}" for x in skipped_runs))

    values: dict = {}   # シンボル → [(調査, ファイル集合)]
    for run, _p, r in results:
        for symbol, files in r["symbol_files"].items():
            values.setdefault(symbol, []).append((run, files))
    n_rows = sum(r["n_rows"] for _r, _p, r in results)
    skipped = [x for _r, _p, r in results for x in r["skipped"]]
    false_positive_rows = sum(r["false_positive_rows"] for _r, _p, r in results)
    skipped_count = len(skipped)

    sources = ", ".join(p for _r, p, _x in results)
    out_lines = [
        "# funcmap 直接呼び出し元数（機械算出）",
        "",
        f"> 生成元: {sources} / Wave 0 ブロック",
        "> 本ファイルは `specout_bfs.py funcmap-counts` が生成する中間ファイル（昇格対象外）。",
        "",
        "| 初期シンボル | 直接呼び出し元数 | 発見ファイル |",
        "|---|---|---|",
    ]
    conflicts = []
    for symbol in sorted(values):
        best_run, files = max(values[symbol], key=lambda x: len(x[1]))
        files = sorted(files)
        files_cell = ", ".join(f"`{_md_cell(f)}`" for f in files) if files else "（なし）"
        out_lines.append(f"| `{_md_cell(symbol)}` | {len(files)} | {files_cell} |")
        if len({len(fs) for _r, fs in values[symbol]}) > 1:
            conflicts.append((symbol, values[symbol]))
    out_lines.append("")
    out_lines.append(f"- 解析行数: {n_rows}")
    out_lines.append(f"- 書式不一致でスキップした行数: {skipped_count}")
    out_lines.append(f"- false-positive で除いた行数: {false_positive_rows}")
    for x in skipped_runs:
        out_lines.append(f"- 数えられなかった調査: {x['run']}（{x['reason']}）")
    if conflicts:
        out_lines += ["", "## 値の食い違い", "",
                      "> 同じシンボルの直接呼び出し元数が調査どうしで異なる。表のセルは最大の値。", "",
                      "| 初期シンボル | 調査ごとの値 |", "|---|---|"]
        for symbol, vals in conflicts:
            out_lines.append(f"| `{_md_cell(symbol)}` | " + ", ".join(f"{r}: {len(fs)}" for r, fs in vals) + " |")
    if skipped_count > 0:
        out_lines.append("")
        out_lines.append("## スキップされた行（書式不一致）")
        out_lines.append("")
        out_lines.append("| 行ID | 派生元（生テキスト） |")
        out_lines.append("|---|---|")
        for line_id, raw in skipped:
            out_lines.append(f"| `{_md_cell(line_id)}` | `{_md_cell(raw)}` |")
    out_lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(out_lines), encoding="utf-8")
    result = {"ok": True, "symbols": len(values), "n_rows": n_rows, "skipped_rows": skipped_count,
              "false_positive_rows": false_positive_rows}
    if args.repo_dir:
        result["skipped_runs"] = skipped_runs
    print(json.dumps(result, ensure_ascii=False))


# ---------------------------------------------------------------------------
# 下調べ・シード確認・SPO の仕上げ（PLAN-20260927-specout-prelim-phase）
#   seed-preview / init --seed-candidates / doc-targets / prelim-metrics が
#   候補表・台帳・観察メモの解析と集合演算を共有する。
# ---------------------------------------------------------------------------

def _strip_code(cell: str) -> str:
    """セル値の前後空白と、値全体を囲むバッククォートを外す。"""
    s = (cell or "").strip()
    if len(s) >= 2 and s.startswith("`") and s.endswith("`"):
        s = s[1:-1].strip()
    return s


def _norm_path(raw: str, repo_path: str = "") -> str:
    """台帳・観察メモ・bfs-state のパスを比較用に正規化する（REPO_PATH 相対・`/` 区切り）。
    リポジトリ直下（`.`・`./`・空文字列）は `.` とする。"""
    s = _strip_code(raw).replace("\\", "/")
    if repo_path and os.path.isabs(s):
        s = _rel_file(s, repo_path).replace("\\", "/")
    s = posixpath.normpath(s) if s else s
    return "." if s in ("", ".") else s


def _file_under(file_path: str, module_dir: str) -> bool:
    """`file_path` が `module_dir` の下にあるか（ディレクトリ境界。`src/a` は `src/ab/x.c` に一致しない）。
    モジュールディレクトリ `.`（リポジトリ直下のファイルからなるモジュール）は、ディレクトリ部分を持たない
    ファイル（`main.c` 等）にだけ一致する。サブディレクトリのファイルには一致しない（全体の受け皿にしない）。"""
    if module_dir == ".":
        return file_path != "." and "/" not in file_path
    return file_path.startswith(module_dir + "/")


def _longest_module(file_path: str, pairs: dict):
    """`pairs`（{モジュール名: モジュールディレクトリ}）のうち、`file_path` にディレクトリ境界で前方一致する
    最長のモジュールディレクトリの組を返す。一致が無ければ ("", "")。"""
    best = ("", "")
    best_len = -1
    for name, d in pairs.items():
        if _file_under(file_path, d):
            length = 0 if d == "." else len(d)
            if length > best_len:
                best, best_len = (name, d), length
    return best


def _md_section_ranges(lines: list, heading: str) -> list:
    """`heading` 行のすべての一致について、次の行から次の `## `（または `# `）見出しの手前までの (start, end)。"""
    out = []
    for i, line in enumerate(lines):
        if line.strip() == heading:
            end = i + 1
            while end < len(lines) and not lines[end].startswith(("## ", "# ")):
                end += 1
            out.append((i + 1, end))
    return out


def _md_section_range(lines: list, heading: str):
    """`heading` 行の最初の一致の節の (start, end)。無ければ None。"""
    ranges = _md_section_ranges(lines, heading)
    return ranges[0] if ranges else None


def _md_table_in(lines: list, start: int, end: int):
    """lines[start:end] の最初の Markdown テーブルを読む。戻り値: (ヘッダのセル, [(行インデックス, セル)])。
    テーブルが無ければ (None, [])。ヘッダ直後の区切り行（|---|）は読み飛ばし、続く連続した `|` 行をデータ行とする。"""
    i = start
    while i < end and not lines[i].strip().startswith("|"):
        i += 1
    if i >= end:
        return None, []
    header = _split_row(lines[i].strip())
    i += 1
    if i < end and re.match(r"^\|\s*:?-{3,}", lines[i].strip()):
        i += 1
    rows = []
    while i < end and lines[i].strip().startswith("|"):
        rows.append((i, _split_row(lines[i].strip())))
        i += 1
    return header, rows


def _md_row(cells: list) -> str:
    return "| " + " | ".join(_md_cell(c) for c in cells) + " |"


def _parse_seed_candidates(path: Path) -> dict:
    """シード候補表を解析する。書式不正は exit 1（stderr に候補表のパスを出す。台帳の書式不正と区別するため、
    メッセージに他のファイルのパスを含めない）。
    戻り値: {"lines", "candidates": [{"index","cells","adopted","symbol","origin","basis","warning","reason"}],
             "unresolved_entry_points": [{"value","reason"}], "unknown_behaviors": [{"behavior","scope"}]}"""
    if not path.is_file():
        _err(f"シード候補表が見つかりません: {path}")
    lines = path.read_text(encoding="utf-8").split("\n")

    def _fail(msg: str) -> None:
        _err(f"シード候補表の書式が不正です: {path}\n{msg}")

    def _table(heading: str, columns: tuple) -> list:
        rng = _md_section_range(lines, heading)
        if rng is None:
            _fail(f"見出し `{heading}` がありません")
        header, rows = _md_table_in(lines, *rng)
        if header is None or tuple(header) != columns:
            _fail(f"`{heading}` の表の見出し行が `| {' | '.join(columns)} |` ではありません")
        for idx, cells in rows:
            if len(cells) != len(columns):
                _fail(f"{idx + 1}行目: 列数が {len(cells)} です（{len(columns)} 列であること）: {lines[idx].strip()}")
        return rows

    candidates = []
    for idx, cells in _table(SEED_SECTION_CANDIDATES, SEED_CANDIDATE_COLUMNS):
        mark, symbol, origin = cells[0].strip(), _strip_code(cells[1]), _strip_code(cells[2])
        if mark not in (SEED_ADOPTED, SEED_REJECTED):
            _fail(f"{idx + 1}行目: 採否が {SEED_ADOPTED} / {SEED_REJECTED} ではありません: {lines[idx].strip()}")
        if not symbol:
            _fail(f"{idx + 1}行目: シンボルが空です: {lines[idx].strip()}")
        if origin not in SEED_ORIGINS:
            _fail(f"{idx + 1}行目: 由来が {' / '.join(SEED_ORIGINS)} のいずれでもありません: {lines[idx].strip()}")
        if mark == SEED_ADOPTED and ("[" in symbol or "]" in symbol) and not _is_qualified_entry(symbol):
            _fail(f"{idx + 1}行目: シンボル形式が不正です（MEDIUM形式は symbol[MEDIUM:filepath]、"
                  f"FILE形式は symbol[FILE:filepath]、CLASS形式は symbol[CLASS:ClassName]"
                  f"〔名前空間をまたいで同じ名前のクラスがあれば symbol[CLASS:ns::ClassName]〕）: {lines[idx].strip()}")
        candidates.append({"index": idx, "cells": cells, "adopted": mark == SEED_ADOPTED, "symbol": symbol,
                           "origin": origin, "basis": cells[3], "warning": cells[5], "reason": cells[6]})
    unresolved = [{"value": _strip_code(c[0]), "reason": c[1]}
                  for _, c in _table(SEED_SECTION_UNRESOLVED_EP, SEED_UNRESOLVED_EP_COLUMNS) if any(c)]
    unknown = [{"behavior": c[0], "scope": c[1]}
               for _, c in _table(SEED_SECTION_UNKNOWN, SEED_UNKNOWN_COLUMNS) if any(c)]
    return {"lines": lines, "candidates": candidates,
            "unresolved_entry_points": unresolved, "unknown_behaviors": unknown}


def _seed_adopted_symbols(seeds: dict, origins: tuple = None) -> list:
    """採否 ☑ の行のシンボル（表の順・重複なし）。`origins` 指定時はその由来の行に限る。"""
    return list(dict.fromkeys(c["symbol"] for c in seeds["candidates"]
                              if c["adopted"] and (origins is None or c["origin"] in origins)))


def _origin_rows_from_seeds(seeds: dict) -> dict:
    """候補表から由来テーブルの全行（ENTRY_POINTS 行を含む）を {行名: (シンボル欄, 備考欄)} で決定的に作る。"""
    cands = seeds["candidates"]

    def _syms(rows: list) -> list:
        return list(dict.fromkeys(c["symbol"] for c in rows))

    def _adopted(origin: str) -> list:
        return [c for c in cands if c["adopted"] and c["origin"] == origin]

    def _notes(pairs: list) -> str:
        text = "; ".join(f"`{_md_cell(k)}`: {_md_cell(v.strip())}" for k, v in pairs if v and v.strip())
        return text or "—"

    def _row(rows: list, empty: str, note_key: str = None) -> tuple:
        note = _notes([(c["symbol"], c[note_key]) for c in rows]) if note_key else "—"
        return _format_origin_cell(_syms(rows), empty), note

    rejected = [c for c in cands if not c["adopted"]]
    unresolved = seeds["unresolved_entry_points"]
    unknown = seeds["unknown_behaviors"]
    return {
        ORIGIN_ROW_ENTRY_POINTS: _row(_adopted(SEED_ORIGIN_ENTRY_POINTS), ORIGIN_EMPTY_CELL),
        ORIGIN_ROW_CRS: _row(_adopted(SEED_ORIGIN_CRS), ORIGIN_NONE_CELL),
        ORIGIN_ROW_PRELIM: _row(_adopted(SEED_ORIGIN_PRELIM), ORIGIN_NONE_CELL, "basis"),
        ORIGIN_ROW_CODE: _row(_adopted(SEED_ORIGIN_CODE), ORIGIN_NONE_CELL, "basis"),
        ORIGIN_ROW_INHERIT: _row(_adopted(SEED_ORIGIN_INHERIT), ORIGIN_NONE_CELL),
        ORIGIN_ROW_HUMAN_ADDED: _row(_adopted(SEED_ORIGIN_HUMAN_ADDED), ORIGIN_NONE_CELL, "basis"),
        ORIGIN_ROW_HUMAN_REMOVED: _row(rejected, ORIGIN_NONE_CELL, "reason"),
        ORIGIN_ROW_UNRESOLVED_EP: (
            _format_origin_cell(list(dict.fromkeys(u["value"] for u in unresolved if u["value"])), ORIGIN_NONE_CELL),
            _notes([(u["value"], u["reason"]) for u in unresolved])),
        ORIGIN_ROW_UNKNOWN: (
            (ORIGIN_UNKNOWN_CELL, "; ".join(_md_cell(u["behavior"]) for u in unknown) + "（要確認）")
            if unknown else (ORIGIN_NONE_CELL, "—")),
    }


def _load_unsupported_patterns(path_str) -> list:
    """init --unsupported-patterns の JSON（[{"pattern","location","note"?}]）。未指定・ファイル不在は []。"""
    if not path_str:
        return []
    path = Path(path_str)
    if not path.is_file():
        return []
    try:
        entries = json.loads(path.read_text(encoding="utf-8") or "[]")
    except ValueError as e:
        _err(f"grep 未対応パターンのファイルを JSON として読めません: {path}（{e}）")
    if not isinstance(entries, list) or not all(
            isinstance(e, dict) and isinstance(e.get("pattern"), str) and isinstance(e.get("location"), str)
            for e in entries):
        _err(f"grep 未対応パターンのファイルの形式が不正です（[{{\"pattern\",\"location\",\"note\"}}] の配列）: {path}")
    return entries


def _parse_ledger(path, repo_path: str = "") -> list:
    """文書化済みファイル台帳を解析する。未指定・ファイル不在は []（「不在なら空／0」）。
    書式不正（見出し行不在・列数不一致・空セル・工程の値）は exit 1（stderr に台帳のパスと該当行）。
    戻り値: [{"line","raw","file","module","module_dir","phase","behavior"}]（パスは `_norm_path` で正規化済み）"""
    if path is None or not Path(path).is_file():
        return []
    path = Path(path)
    lines = path.read_text(encoding="utf-8").split("\n")

    def _fail(msg: str) -> None:
        _err(f"文書化済みファイル台帳の書式が不正です: {path}\n{msg}")

    header, rows = _md_table_in(lines, 0, len(lines))
    if header is None or tuple(header) != LEDGER_COLUMNS:
        _fail(f"表の見出し行 `| {' | '.join(LEDGER_COLUMNS)} |` がありません")
    entries = []
    for idx, cells in rows:
        raw = lines[idx].strip()
        if len(cells) != len(LEDGER_COLUMNS):
            _fail(f"{idx + 1}行目: 列数が {len(cells)} です（{len(LEDGER_COLUMNS)} 列であること）: {raw}")
        file_, module, module_dir, phase = (_strip_code(c) for c in cells[:4])
        if not file_ or not module:
            _fail(f"{idx + 1}行目: ファイルパスまたはモジュールが空です: {raw}")
        if phase not in LEDGER_PHASES:
            _fail(f"{idx + 1}行目: 工程が {' / '.join(f'`{v}`' for v in LEDGER_PHASES)} ではありません: {raw}")
        entries.append({"line": idx + 1, "raw": raw, "file": _norm_path(file_, repo_path), "module": module,
                        "module_dir": _norm_path(module_dir, repo_path), "phase": phase,
                        "behavior": cells[4].strip()})
    return entries


def _check_ledger(entries: list, path) -> dict:
    """台帳の組の矛盾と行ごとの整合を検査し、{モジュール名: モジュールディレクトリ} を返す。
    違反は exit 1（stderr に台帳のパスと該当行・矛盾する組）。seed-preview と doc-targets が共有する。
    - モジュールディレクトリが台帳のファイルのパス（1件でもあれば、これだけを報告して止まる）
    - 同じモジュール名に異なるディレクトリ／同じディレクトリに異なるモジュール名
    - 行のファイルがモジュールディレクトリの下に無い／台帳の組だけで作った対応表での最長前方一致の結果と行のモジュールが異なる"""
    files = {e["file"] for e in entries}
    errors = [f"{e['line']}行目: モジュールディレクトリにファイルのパスが書かれています。ディレクトリ "
              f"`{posixpath.dirname(e['module_dir']) or '.'}` を書き、同じディレクトリのファイルは1つのモジュールに"
              f"まとめてください: {e['raw']}" for e in entries if e["module_dir"] in files]
    if errors:
        _err(f"文書化済みファイル台帳の整合違反: {path}\n" + "\n".join(errors))
    by_name, by_dir = {}, {}
    for e in entries:
        by_name.setdefault(e["module"], {}).setdefault(e["module_dir"], []).append(e["line"])
        by_dir.setdefault(e["module_dir"], {}).setdefault(e["module"], []).append(e["line"])

    def _fmt(group: dict) -> str:
        return ", ".join(f"`{k}`（{', '.join(str(n) for n in v)}行目）" for k, v in group.items())

    for name, dirs in by_name.items():
        if len(dirs) > 1:
            errors.append(f"モジュール `{name}` に異なるモジュールディレクトリがあります: {_fmt(dirs)}")
    for d, names in by_dir.items():
        if len(names) > 1:
            errors.append(f"モジュールディレクトリ `{d}` に異なるモジュール名があります: {_fmt(names)}")
    if not errors:
        pairs = {e["module"]: e["module_dir"] for e in entries}
        for e in entries:
            if not _file_under(e["file"], e["module_dir"]):
                errors.append(f"{e['line']}行目: ファイル `{e['file']}` がモジュールディレクトリ "
                              f"`{e['module_dir']}` の下にありません: {e['raw']}")
                continue
            name, d = _longest_module(e["file"], pairs)
            if name != e["module"]:
                errors.append(f"{e['line']}行目: ファイル `{e['file']}` は台帳の最長前方一致ではモジュール `{name}`"
                              f"（`{d}`）に属します（行のモジュールは `{e['module']}`）: {e['raw']}")
    if errors:
        _err(f"文書化済みファイル台帳の整合違反: {path}\n" + "\n".join(errors))
    return {e["module"]: e["module_dir"] for e in entries}


def _parse_obs_memo(path, repo_path: str = ""):
    """累積観察メモを解析する。未指定・ファイル不在は None。5セクションの見出し不在・表の見出し行に
    「ファイルパス」列が無い・列数不一致は exit 1（stderr に観察メモのパスと該当行）。
    戻り値: {"path", "lines", "rows": [(行インデックス, ファイルパス列の値)]}"""
    if path is None or not Path(path).is_file():
        return None
    path = Path(path)
    lines = path.read_text(encoding="utf-8").split("\n")

    def _fail(msg: str) -> None:
        _err(f"累積観察メモの書式が不正です: {path}\n{msg}")

    rows = []
    for heading in OBS_MEMO_SECTIONS:
        rng = _md_section_range(lines, heading)
        if rng is None:
            _fail(f"見出し `{heading}` がありません")
        header, table_rows = _md_table_in(lines, *rng)
        if header is None or OBS_MEMO_FILE_COLUMN not in header:
            _fail(f"`{heading}` の表の見出し行に `{OBS_MEMO_FILE_COLUMN}` 列がありません")
        col = header.index(OBS_MEMO_FILE_COLUMN)
        for idx, cells in table_rows:
            if len(cells) != len(header):
                _fail(f"{idx + 1}行目: 列数が {len(cells)} です（{len(header)} 列であること）: {lines[idx].strip()}")
            rows.append((idx, cells[col]))
    return {"path": path, "lines": lines, "rows": rows}


def _prune_obs_memo(memo: dict, ledger_files: set, repo_path: str = "") -> int:
    """ファイルパス列が台帳に無い行（前回の中断で台帳に記録される前に書かれた行）を除去して書き戻し、除去件数を返す。"""
    drop = set()
    for idx, raw in memo["rows"]:
        value = _strip_code(raw).replace("\\", "/")
        if _norm_path(value, repo_path) not in ledger_files:
            drop.add(idx)
    if drop:
        kept = [line for i, line in enumerate(memo["lines"]) if i not in drop]
        with open(memo["path"], "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(kept))
    return len(drop)


_ASSIGNED_KEY = "\0assigned"


def _rewritten_rows(ledger_rows, ledger_pairs: dict, d: str) -> list:
    """台帳の組に割り当てのディレクトリ `d` を加えた対応表での最長前方一致が、行のモジュールと異なる（帰属を書き換える）
    台帳の行。`ledger_rows` は `file`・`module` を持つ dict の列。"""
    pairs = {**ledger_pairs, _ASSIGNED_KEY: d}
    return [e for e in ledger_rows if _longest_module(e["file"], pairs)[0] == _ASSIGNED_KEY]


def _check_module_assignments(path: Path, ledger_pairs: dict, repo_path: str = "", ledger_rows=()) -> dict:
    """module-assignments.json（[{"module","module_dir"}]）を検査し、台帳と完全に一致しない組を
    {モジュール名: モジュールディレクトリ} で返す。ファイル不在は {}。違反は exit 5（stderr に該当する組）。
    台帳の組と名前・ディレクトリが完全に一致する組（台帳へ書き込み済みの組）は検査しない。
    台帳のモジュールディレクトリの配下・祖先の割り当ては、台帳の行（`ledger_rows`）の帰属を書き換える場合だけ違反とする。"""
    if not path.is_file():
        return {}

    def _fail(msgs: list) -> None:
        print(f"module-assignments.json の組が不正です: {path}\n" + "\n".join(msgs), file=sys.stderr)
        sys.exit(EXIT_ASSIGNMENTS_INVALID)

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _fail([f"JSON として読めません（{e}）"])
    if not isinstance(raw, list) or not all(
            isinstance(x, dict) and isinstance(x.get("module"), str) and isinstance(x.get("module_dir"), str)
            for x in raw):
        _fail(['[{"module": ..., "module_dir": ...}] の配列ではありません'])
    errors = []
    checked = []
    ledger_dirs = set(ledger_pairs.values())
    for item in raw:
        name = item["module"].strip()
        label = f'{{"module": "{item["module"]}", "module_dir": "{item["module_dir"]}"}}'
        d = _norm_path(item["module_dir"], repo_path)
        if ledger_pairs.get(name) == d or (name, d) in checked:
            continue
        if not MODULE_NAME_RE.match(name):
            errors.append(f"{label}: モジュール名に使えない文字があります（英数字・`-`・`_` のみ）")
        if d in ledger_dirs:
            errors.append(f"{label}: 台帳のモジュールディレクトリと同じです")
        else:
            rewritten = _rewritten_rows(ledger_rows, ledger_pairs, d)
            for e in rewritten[:5]:
                errors.append(f"{label}: 台帳の行 `{e['file']}`（モジュール `{e['module']}`）の帰属を書き換えます")
            if len(rewritten) > 5:
                errors.append(f"{label}: ほか {len(rewritten) - 5} 行の帰属を書き換えます")
        if name in ledger_pairs:
            errors.append(f"{label}: 台帳のモジュール `{name}`（`{ledger_pairs[name]}`）と名前が同じでディレクトリが異なります")
        checked.append((name, d))
    by_name, by_dir = {}, {}
    for name, d in checked:
        by_name.setdefault(name, set()).add(d)
        by_dir.setdefault(d, set()).add(name)
    for name, dirs in by_name.items():
        if len(dirs) > 1:
            errors.append(f"モジュール `{name}` に異なるモジュールディレクトリがあります: {', '.join(sorted(dirs))}")
    for d, names in by_dir.items():
        if len(names) > 1:
            errors.append(f"モジュールディレクトリ `{d}` に異なるモジュール名があります: {', '.join(sorted(names))}")
    if errors:
        _fail(errors)
    return dict(checked)


def _confirmed_files(data: dict) -> dict:
    """bfs-state の確定ファイル（正規化済み）を {ファイル: 確信度} で返す。"""
    repo_path = data.get("repo_path") or ""
    return {_norm_path(f, repo_path): info["confidence"]
            for f, info in (data.get("confirmed_files") or {}).items()}


def _preview_seed_hits(symbols: list, search_conf: dict) -> tuple:
    """`search` と同じバックエンド・同じ帰属（`_attributor`）・同じ保守的フィルタで投入シンボルを検索する。
    状態ファイルは作らない。戻り値: (生ヒットのあったエントリの集合, {エントリ: フィルタ後のファイル集合},
    {エントリ: フィルタ後のヒット行数}, フィルタ後のヒット行の異なり数, バックエンド警告)"""
    backend, _effective, warning = resolve_backend(search_conf)
    repo_path = search_conf["repo_path"]
    hit_filter = search_conf.get("hit_filter", "conservative")
    raw_entries = set()
    files = {}
    line_counts = collections.Counter()
    hit_rows = set()

    def _consume(results: list, scope, kind=SCOPE_MEDIUM) -> None:
        for sc in results:
            attribute = _attributor(sc.candidates)
            for file_, line_no, content in sc.rows:
                ext = os.path.splitext(file_)[1].lower()
                rel = _rel_file(file_, repo_path)
                for sym in attribute(content):
                    key = _format_entry(sym, scope, kind)
                    raw_entries.add(key)
                    if hit_filter == "conservative" and _is_pure_line_comment(content, sym, ext):
                        continue
                    files.setdefault(key, set()).add(rel)
                    line_counts[key] += 1
                    hit_rows.add((rel, line_no))

    high = [s for s in symbols if _parse_entry(s)[1] is None]
    scoped = {}
    class_by_base = {}
    for s in symbols:
        sym, scope = _parse_entry(s)
        if _entry_scope_kind(s) == SCOPE_CLASS:
            class_by_base.setdefault(sym, []).append(scope)
        elif scope is not None:
            scoped.setdefault((_entry_scope_kind(s), scope), []).append(sym)
    if high:
        _consume(backend.search(high, None), None)
    for kind, scope in sorted(scoped, key=lambda k: (k[1], k[0])):
        _consume(backend.search(scoped[(kind, scope)], scope), scope, kind)
    # CLASS 形式: 素の名前ごとに C++ として解析するファイルを検索し、行をエントリごとに数える（search と同じ）。
    h_as = search_conf.get("slice_h_as") or "c"
    for base in sorted(class_by_base):
        results = [sc._replace(rows=[r for r in sc.rows if is_cpp_file(_rel_file(r[0], repo_path), h_as)])
                   for sc in backend.search([base], None)]
        for cls in sorted(set(class_by_base[base])):
            _consume(results, cls, SCOPE_CLASS)
    return raw_entries, files, line_counts, len(hit_rows), warning


def _load_seed_input(path: Path) -> dict:
    """write-seed-candidates の入力 JSON を検証して返す。違反は exit 1（stderr に入力ファイルのパスと原因）。"""
    if not path.is_file():
        _err(f"シード候補の入力 JSON が見つかりません: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"シード候補の入力を JSON として読めません: {path}（{e}）")

    def _fail(msg: str) -> None:
        _err(f"シード候補の入力が不正です: {path}\n{msg}")

    if not isinstance(data, dict):
        _fail("トップレベルがオブジェクトではありません")
    shapes = {"entry_points": None, "crs": None, "inherit": None,
              "prelim": ("symbol", "evidence"), "code_derived": ("symbol", "evidence"),
              "unresolved_entry_points": ("value", "reason"), "unknown_behaviors": ("behavior", "scope")}
    for key, fields in shapes.items():
        if key not in data or not isinstance(data[key], list):
            _fail(f"キー `{key}` がない、または配列ではありません")
        for i, item in enumerate(data[key]):
            if fields is None:
                if not isinstance(item, str):
                    _fail(f"`{key}[{i}]` が文字列ではありません")
            elif not isinstance(item, dict) or not all(isinstance(item.get(f), str) for f in fields):
                _fail(f"`{key}[{i}]` が {{{', '.join(fields)}}}（いずれも文字列）の形ではありません")
    for key in ("entry_points", "crs", "inherit", "prelim", "code_derived"):
        for item in data[key]:
            sym = item if isinstance(item, str) else item["symbol"]
            if not sym.strip():
                _fail(f"`{key}` に空のシンボルがあります")
            if re.search(r"\s", sym):
                _fail(f"`{key}` のシンボルに空白が含まれています（自然文の注記は根拠に書く）: {sym!r}")
            if _is_qualified_entry(sym):
                _fail(f"`{key}` のシンボルに MEDIUM 形式・FILE 形式・CLASS 形式は使えません（識別子のみ）: {sym!r}")
    if "unsupported_patterns" not in data or not isinstance(data["unsupported_patterns"], list):
        _fail("キー `unsupported_patterns` がない、または配列ではありません")
    for i, item in enumerate(data["unsupported_patterns"]):
        if not isinstance(item, dict) or not all(isinstance(item.get(f), str) for f in ("pattern", "location")):
            _fail(f"`unsupported_patterns[{i}]` が {{pattern, location}}（いずれも文字列）の形ではありません")
        if item.get("note") is not None and not isinstance(item["note"], str):
            _fail(f"`unsupported_patterns[{i}].note` が文字列ではありません（無ければキーごと省略する）")
    return data


UNSUPPORTED_NOTE_SEP = "; "


def _unsupported_note_items(note: str) -> list:
    return [s.strip() for s in note.split(UNSUPPORTED_NOTE_SEP) if s.strip()]


def _normalize_unsupported_patterns(entries: list) -> tuple:
    """write-seed-candidates の `unsupported_patterns` を seed-unsupported.json の要素に正規化する。
    前後の空白を除き、location の最初の全角 `（` 以降（末尾の `）` を除く）を注記として note の前へ連結し、
    pattern・location が空の要素は読み飛ばす。(pattern, location) の重複は最初の要素に畳み、後の要素の注記のうち
    `; ` で分けた項目と完全一致しないものだけを末尾へ連結する。戻り値: (要素の配列, 読み飛ばした件数)"""
    result, by_key, skipped = [], {}, 0
    for e in entries:
        pattern = e["pattern"].strip()
        location = e["location"].strip()
        note = (e.get("note") or "").strip()
        if "（" in location:
            location, split_note = location.split("（", 1)
            location = location.strip()
            if split_note.endswith("）"):
                split_note = split_note[:-1]
            note = UNSUPPORTED_NOTE_SEP.join(n for n in (split_note.strip(), note) if n)
        if not pattern or not location:
            skipped += 1
            continue
        key = (pattern, location)
        if key in by_key:
            cur = by_key[key]
            items = _unsupported_note_items(cur.get("note", ""))
            for n in _unsupported_note_items(note):
                if n not in items:
                    items.append(n)
            if items:
                cur["note"] = UNSUPPORTED_NOTE_SEP.join(items)
            continue
        entry = {"pattern": pattern, "location": location}
        if note:
            entry["note"] = note
        by_key[key] = entry
        result.append(entry)
    return result, skipped


def _insert_table_rows(lines: list, heading: str, columns: tuple, rows: list, source: Path) -> list:
    """`heading` 節の最初の表の末尾へ行を足した新しい行リストを返す。見出し・表の見出し行が
    `columns` と一致しなければ exit 1（stderr に source のパス）。既存の行は変更しない。"""
    rng = _md_section_range(lines, heading)
    header, _ = _md_table_in(lines, *rng) if rng else (None, [])
    if header is None or tuple(header) != columns:
        _err(f"シード候補表の書式が不正です: {source}\n見出し `{heading}` と表の見出し行 `| {' | '.join(columns)} |` が必要です")
    i = rng[0]
    while not lines[i].strip().startswith("|"):
        i += 1
    i += 1
    if i < rng[1] and re.match(r"^\|\s*:?-{3,}", lines[i].strip()):
        i += 1
    while i < rng[1] and lines[i].strip().startswith("|"):
        i += 1
    return lines[:i] + [_md_row(r) for r in rows] + lines[i:]


def cmd_write_seed_candidates(args) -> None:
    """discovery-setup が渡した由来別のシンボルと根拠から、シード候補表を決定的に書く。
    採否は常に ☑。同一シンボルは ENTRY_POINTS ＞ CRS SP項目 ＞ 下調べ ＞ 母体コードから補完 ＞ 継承展開 で1行に畳む。
    --append は既存行を変えず、足りない行だけを追記する。同じ入力の unsupported_patterns から grep 未対応パターンの記録
    （--unsupported-out）も書く（--append は既存の要素を変えず、(pattern, location) が無い要素だけを足す）。
    検証と既存ファイルの読み込みをすべて済ませてから一時ファイル経由で書き、失敗したらどちらのファイルも変更しない。"""
    data = _load_seed_input(Path(args.input))
    out = Path(args.out)
    unsupported_out = Path(args.unsupported_out)
    dash = "—"
    new_unsupported, unsupported_skipped = _normalize_unsupported_patterns(data["unsupported_patterns"])
    existing_unsupported = _load_unsupported_patterns(str(unsupported_out)) if args.append else []

    if args.append:
        seeds = _parse_seed_candidates(out)
        lines = seeds["lines"]
        by_symbol = {c["symbol"]: c for c in seeds["candidates"]}
        excluded, add_rows, seen = [], [], set()
        for origin, syms in ((SEED_ORIGIN_ENTRY_POINTS, data["entry_points"]), (SEED_ORIGIN_INHERIT, data["inherit"])):
            for sym in syms:
                if sym in by_symbol:
                    cur = by_symbol[sym]
                    if origin == SEED_ORIGIN_ENTRY_POINTS and not cur["adopted"]:
                        excluded.append({"symbol": sym, "reason": cur["reason"]})
                elif sym not in seen:
                    seen.add(sym)
                    add_rows.append([SEED_ADOPTED, sym, origin, dash, "", "", ""])
        have = {u["value"] for u in seeds["unresolved_entry_points"]}
        add_unresolved = []
        for u in data["unresolved_entry_points"]:
            if u["value"] not in have:
                have.add(u["value"])
                add_unresolved.append([u["value"], u["reason"]])
        if add_rows:
            lines = _insert_table_rows(lines, SEED_SECTION_CANDIDATES, SEED_CANDIDATE_COLUMNS, add_rows, out)
        if add_unresolved:
            lines = _insert_table_rows(lines, SEED_SECTION_UNRESOLVED_EP, SEED_UNRESOLVED_EP_COLUMNS, add_unresolved, out)
        text, appended = "\n".join(lines), len(add_rows)
    else:
        for opt in ("template", "cr", "repo"):
            if not getattr(args, opt):
                _err(f"--{opt} が必要です（--append なしの新規作成）")
        if out.exists():
            if not args.stale_ref or not Path(args.stale_ref).is_file():
                _err(f"シード候補表が既に存在します: {out}\n上書きするには更新時刻の基準になる --stale-ref（下調べ索引または CRS）が必要です。"
                     "人が編集した候補表なら --append を付けてください")
            if out.stat().st_mtime >= Path(args.stale_ref).stat().st_mtime:
                _err(f"シード候補表が {args.stale_ref} より新しいため上書きしません: {out}\n"
                     "人が編集した候補表なら --append を付けるか、候補表を退避してから再実行してください")
        tpl = Path(args.template)
        if not tpl.is_file():
            _err(f"シード候補表のひな形が見つかりません: {tpl}")
        lines = tpl.read_text(encoding="utf-8").replace("{CR}", args.cr).replace("{repo}", args.repo).split("\n")
        rows, seen = [], set()
        for origin, items in ((SEED_ORIGIN_ENTRY_POINTS, data["entry_points"]), (SEED_ORIGIN_CRS, data["crs"]),
                              (SEED_ORIGIN_PRELIM, data["prelim"]), (SEED_ORIGIN_CODE, data["code_derived"]),
                              (SEED_ORIGIN_INHERIT, data["inherit"])):
            for item in items:
                sym, basis = (item, dash) if isinstance(item, str) else (item["symbol"], item["evidence"].strip() or dash)
                if origin in (SEED_ORIGIN_ENTRY_POINTS, SEED_ORIGIN_CRS, SEED_ORIGIN_INHERIT):
                    basis = dash
                if sym not in seen:
                    seen.add(sym)
                    rows.append([SEED_ADOPTED, sym, origin, basis, "", "", ""])
        unresolved, have = [], set()
        for u in data["unresolved_entry_points"]:
            if u["value"] not in have:
                have.add(u["value"])
                unresolved.append([u["value"], u["reason"]])
        unknown = [[u["behavior"], u["scope"]] for u in data["unknown_behaviors"]]
        lines = _insert_table_rows(lines, SEED_SECTION_CANDIDATES, SEED_CANDIDATE_COLUMNS, rows, tpl)
        lines = _insert_table_rows(lines, SEED_SECTION_UNRESOLVED_EP, SEED_UNRESOLVED_EP_COLUMNS, unresolved, tpl)
        lines = _insert_table_rows(lines, SEED_SECTION_UNKNOWN, SEED_UNKNOWN_COLUMNS, unknown, tpl)
        text, appended = "\n".join(lines), 0
        excluded = []

    have_keys = {(e["pattern"], e["location"]) for e in existing_unsupported}
    unsupported = existing_unsupported + [e for e in new_unsupported if (e["pattern"], e["location"]) not in have_keys]

    out.parent.mkdir(parents=True, exist_ok=True)
    unsupported_out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    utmp = unsupported_out.with_name(unsupported_out.name + ".tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        result = _parse_seed_candidates(tmp)
        utmp.write_text(json.dumps(unsupported, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, out)
        os.replace(utmp, unsupported_out)
    finally:
        for t in (tmp, utmp):
            if t.exists():
                t.unlink()
    by_origin = dict(collections.Counter(c["origin"] for c in result["candidates"]))
    print(json.dumps({"candidate_count": len(result["candidates"]), "by_origin": by_origin,
                      "appended_count": appended, "excluded_entry_points": excluded,
                      "unresolved_count": len(result["unresolved_entry_points"]),
                      "unknown_count": len(result["unknown_behaviors"]),
                      "unsupported_count": len(unsupported),
                      "unsupported_appended_count": len(unsupported) - len(existing_unsupported),
                      "unsupported_skipped_count": unsupported_skipped}, ensure_ascii=False))


def cmd_seed_preview(args) -> None:
    """Step A-Seed: 候補表の採用シンボルのヒット数を試算し、「ヒット（ファイル数）」「警告」列を書き換える。"""
    cand_path = Path(args.seed_candidates)
    seeds = _parse_seed_candidates(cand_path)
    ledger_counts = None
    if args.ledger is not None:
        ledger = _parse_ledger(Path(args.ledger), args.repo_path)
        _check_ledger(ledger, args.ledger)
        prelim = [e for e in ledger if e["phase"] == LEDGER_PHASE_PRELIM]
        ledger_counts = {"prelim_module_count": len({e["module"] for e in prelim}),
                         "prelim_file_count": len({e["file"] for e in prelim})}
    adopted = _seed_adopted_symbols(seeds)
    search_conf = {
        "repo_path": args.repo_path, "backend": args.backend,
        "exclude_patterns": _split_csv(args.exclude), "include_extensions": _split_csv(args.include_ext),
        "hit_filter": (args.hit_filter or "conservative").strip() or "conservative",
        "slice_h_as": resolve_h_as(args.slice_h_as, args.repo_path, _split_csv(args.exclude)),
    }
    raw_entries, files, line_counts, adopted_total_hits, backend_warning = (
        _preview_seed_hits(adopted, search_conf) if adopted else (set(), {}, collections.Counter(), 0, None))

    limit = args.max_files_per_module
    budget = int(args.wave_hit_budget or 0)
    warning_of = {}
    zero_hit, zero_after_filter, noisy, over_budget = [], [], [], []
    for s in adopted:
        count = len(files.get(s, ()))
        words = []
        if _entry_scope_kind(s) == SCOPE_MEDIUM:
            # MEDIUM 形式のエントリは search と同じく未ヒット・ヒット過多・予算超過の検出対象外。
            warning_of[s] = ""
            continue
        if s not in raw_entries:
            words.append(SEED_WARN_ZERO_HIT)
            zero_hit.append(s)
        elif count == 0:
            words.append(SEED_WARN_ZERO_AFTER_FILTER)
            zero_after_filter.append(s)
        elif count > limit:
            words.append(SEED_WARN_NOISY)
            noisy.append({"symbol": s, "file_count": count})
        # 予算超過はヒット過多と独立に判定する（未ヒット・フィルタ後0件はヒット数0のため当たらない）。
        if budget > 0 and line_counts.get(s, 0) > budget:
            words.insert(0, SEED_WARN_OVER_BUDGET)
            over_budget.append({"symbol": s, "hits": line_counts[s]})
        warning_of[s] = SEED_WARN_SEP.join(words)
    over_budget_total = budget > 0 and adopted_total_hits > budget

    lines = seeds["lines"]
    for c in seeds["candidates"]:
        cells = list(c["cells"])
        if c["adopted"]:
            cells[4] = str(len(files.get(c["symbol"], ())))
            cells[5] = warning_of[c["symbol"]]
        else:
            cells[4] = cells[5] = ""
        lines[c["index"]] = _md_row(cells)
    # 採用シンボルの合計ヒット数の注記行（表の行の書き換えの後に削除・挿入して、解析時の行番号をずらさない）。
    rng = _md_section_range(lines, SEED_SECTION_CANDIDATES)
    if rng is not None:
        start, end = rng
        header_i = next((i for i in range(start, end) if lines[i].strip().startswith("|")), None)
        if header_i is not None:
            keep = []
            skip_blank = False
            for i, line in enumerate(lines):
                if start <= i < header_i and line.startswith(SEED_TOTAL_NOTE_PREFIXES):
                    skip_blank = True
                    continue
                if skip_blank and start <= i < header_i and not line.strip():
                    skip_blank = False
                    continue
                skip_blank = False
                keep.append((i, line))
            new_lines = []
            for i, line in keep:
                if i == header_i and budget > 0:
                    has_class = any(_entry_scope_kind(s) == SCOPE_CLASS for s in adopted)
                    new_lines += [_seed_total_note(adopted_total_hits, budget, args.slice_engine, has_class), ""]
                new_lines.append(line)
            lines = new_lines
    new_text = "\n".join(lines)
    if new_text != cand_path.read_text(encoding="utf-8"):
        with open(cand_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)

    noisy_symbols = {n["symbol"] for n in noisy}
    flagged = noisy_symbols | {o["symbol"] for o in over_budget}
    result = {
        "ok": True, "adopted_count": len(adopted), "zero_hit": zero_hit, "zero_after_filter": zero_after_filter,
        "noisy": noisy, "all_adopted_noisy": bool(adopted) and all(s in noisy_symbols for s in adopted),
        "over_budget": over_budget,
        "all_adopted_noisy_or_over_budget": bool(adopted) and all(s in flagged for s in adopted),
        "adopted_total_hits": adopted_total_hits, "over_budget_total": over_budget_total,
    }
    if ledger_counts is not None:
        result.update(ledger_counts)
    if backend_warning:
        result["backend_warning"] = backend_warning
    print(json.dumps(result, ensure_ascii=False))


def _seed_total_note(total: int, budget: int, slice_engine: str, has_class: bool = False) -> str:
    """候補表の「## 候補」の表の直前に書く1行の注記（採用シンボルの合計ヒット数。同じ行は1回だけ数える）。"""
    tail = ("（シードが書くグローバルは試算に含まれないため、実際の第0波の合計はこれより多くなることがあります）"
            if slice_engine == "slice" else "")
    if has_class:
        tail += "（`名前[CLASS:クラス名]` の行の件数は、クラスで絞る前の件数です）"
    if total <= budget:
        return f"{SEED_TOTAL_NOTE_PREFIXES[0]} {total}（1波の予算 {budget} 以内）{tail}"
    return (f"{SEED_TOTAL_NOTE_PREFIXES[1]} {total}（1波の予算 {budget} を超えています）。第0波で、優先順位の低い"
            "シンボルから打ち切られます。採用するシンボルを分けて実行する（一部の採否を「除外」にして実行し、"
            "残りを /xddp-investigate {CR} ripple --adopt {シンボル} で新しい調査として追う）ことを検討してください。" + tail)


def _warning_words(cell: str) -> list:
    return [w.strip() for w in (cell or "").split(SEED_WARN_SEP) if w.strip()]


def cmd_doc_targets(args) -> None:
    """SPO の仕上げ: 文書化対象・モジュールの割り当て・配置を決定的に求める。
    `--only seed-direct` は対象をシードの直接参照のうち台帳・追加下調べの判断の記録（`--gap-reviewed`）に無いファイルに絞り、
    `--max-files`（repo ごとの累計の上限）を超えた分を `over_limit_files` に返す（追加下調べの対象）。
    `--path` は調査1つ、`--repo-dir` は採用した調査の合算。`--repo-dir --auto-assign` は自動の割り当て（`"auto": true`）を
    いったん外してから合算の確定ファイルで割り当て直す（人が書いた要素・台帳のモジュールは変えない）。
    処理順: (1) 台帳・観察メモ・判断の記録の書式検査と台帳の検査（exit 1）→ (2) --module-assignments の検査（exit 5）
    → (3) 観察メモの行の除去と書き戻し。前段を通った場合にだけ後段を行う。"""
    if args.only and args.max_files is None:
        print("doc-targets: --only seed-direct には --max-files が必要です", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    if args.max_files is not None and not args.only:
        print("doc-targets: --max-files は --only seed-direct と併用してください", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    data, merged = _state_or_adopted(args)
    repo_path = data.get("repo_path") or ""
    if merged is not None and args.auto_assign and args.module_assignments:
        _strip_auto_assignments(Path(args.module_assignments))
    # (1)
    ledger = _parse_ledger(args.ledger, repo_path)
    memo = _parse_obs_memo(args.memo, repo_path)
    reviewed = _parse_gap_reviewed(args.gap_reviewed, repo_path)
    ledger_pairs = _check_ledger(ledger, args.ledger)
    # (2)
    assigned_pairs = (_check_module_assignments(Path(args.module_assignments), ledger_pairs, repo_path, ledger)
                      if args.module_assignments else {})
    # (3)
    ledger_files = {e["file"] for e in ledger}
    memo_pruned = _prune_obs_memo(memo, ledger_files, repo_path) if memo is not None else 0

    pairs = {**ledger_pairs, **assigned_pairs}
    confirmed_hm = _confirmed_files(data)
    confirmed_all = set(confirmed_hm)
    over_limit = []
    if args.only:
        candidates, over_limit = _seed_direct_gap(data, ledger, reviewed, args.max_files)
    else:
        candidates = sorted(set(confirmed_hm) - ledger_files)

    def _targets_for(pairs_: dict) -> tuple:
        found, missing = [], []
        for f in sorted(candidates):
            module, module_dir = _longest_module(f, pairs_)
            found.append({"file": f, "confidence": confirmed_hm.get(f, ""), "module": module, "module_dir": module_dir})
            if not module:
                missing.append(f)
        return found, missing

    doc_targets, unassigned = _targets_for(pairs)
    auto_assigned = {}
    if args.auto_assign and unassigned:
        if args.module_assignments:
            assign_file = Path(args.module_assignments)
        elif merged is not None:
            assign_file = Path(args.repo_dir) / "work" / "module-assignments.json"
        else:
            assign_file = Path(args.path).parent / "module-assignments.json"
        auto_assigned = _auto_assign_modules(unassigned, pairs, assign_file, auto_mark=merged is not None)
        pairs = {**pairs, **auto_assigned}
        doc_targets, unassigned = _targets_for(pairs)
    counts = {}
    for f in ledger_files | {t["file"] for t in doc_targets if t["module"]}:
        module, _d = _longest_module(f, pairs)
        if module:
            counts[module] = counts.get(module, 0) + 1

    # 調査1つの bfs-state.json は {調査のディレクトリ}/work/ に置かれる（SPO は repo のディレクトリ）。
    if merged is not None:
        out_dir = Path(args.repo_dir)
    else:
        state_path = Path(args.path)
        out_dir = state_path.parent.parent if state_path.parent.name == "work" else state_path.parent
    if not (out_dir / f"SPO-{data.get('cr', '')}.md").is_file():
        layout = "none"
    elif (out_dir / "modules").is_dir():
        layout = "split"
    else:
        layout = "integrated"

    print(json.dumps({
        "ok": True,
        "doc_targets": doc_targets,
        "over_limit_files": over_limit,
        "documented_confirmed": sorted(ledger_files & confirmed_all),
        "unconfirmed_documented": sorted(ledger_files - confirmed_all),
        "unassigned": unassigned,
        "module_file_counts": dict(sorted(counts.items())),
        "current_layout": layout,
        "memo_pruned": memo_pruned,
        "auto_assigned": [{"module": n, "module_dir": d} for n, d in sorted(auto_assigned.items())],
    }, ensure_ascii=False))


def _seed_total_from_note(lines: list):
    """候補表の注記行から採用シンボルの合計ヒット数を読む（注記が無ければ None）。"""
    for line in lines:
        if line.startswith(SEED_TOTAL_NOTE_PREFIXES):
            m = re.search(r"合計ヒット数: (\d+)", line)
            if m:
                return int(m.group(1))
    return None


def _callslot_metrics(path) -> dict:
    """同じ呼び出し口の関数の選択（work/callslot-seeds.json。specout_slice.py callslot-choose が書く）の計測値。
    ファイルが無い・読めなければ 0・none。"""
    rec = {}
    if path:
        try:
            rec = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rec = {}
    if not isinstance(rec, dict):
        rec = {}
    choice = rec.get("choice") if rec.get("choice") in ("none", "recommended", "selected") else "none"
    return {"callslot_candidate_count": int(rec.get("candidate_count") or 0),
            "callslot_recommended_count": int(rec.get("recommended_count") or 0),
            "callslot_choice": choice,
            "callslot_seed_count": len(rec.get("symbols") or []) if choice != "none" else 0}


def cmd_prelim_metrics(args) -> None:
    """波紋調査完了時の件数系計測（prelim_summary）を bfs-state.json と同じディレクトリの metrics.jsonl へ
    1行追記する。既に prelim_summary があれば追記しない（初回の完了時の値だけを記録する）。"""
    state_path = Path(args.path)
    metrics_path = state_path.parent / "metrics.jsonl"
    if metrics_path.is_file():
        for line in metrics_path.read_text(encoding="utf-8").splitlines():
            try:
                if json.loads(line).get("event") == "prelim_summary":
                    print(json.dumps({"ok": True, "skipped": "already_recorded"}, ensure_ascii=False))
                    return
            except (ValueError, AttributeError):
                continue
    data = _load_state(state_path)
    repo_path = data.get("repo_path") or ""
    seeds = _parse_seed_candidates(Path(args.seed_candidates))
    ledger = _parse_ledger(args.ledger, repo_path)

    cands = seeds["candidates"]
    adopted = [c for c in cands if c["adopted"]]
    prelim_files = {e["file"] for e in ledger if e["phase"] == LEDGER_PHASE_PRELIM}
    confirmed_hm = _confirmed_files(data)
    confirmed_all = set(confirmed_hm)
    line = {
        "event": "prelim_summary",
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "seed_gate": args.seed_gate == "true",
        "prelim_file_count": len(prelim_files),
        "prelim_seed_count": sum(1 for c in cands if c["origin"] == SEED_ORIGIN_PRELIM),
        "prelim_seed_adopted_count": sum(1 for c in adopted if c["origin"] == SEED_ORIGIN_PRELIM),
        "human_added_count": sum(1 for c in cands if c["origin"] == SEED_ORIGIN_HUMAN_ADDED),
        "human_removed_count": sum(1 for c in cands if not c["adopted"]),
        "adopted_zero_hit_count": sum(1 for c in adopted
                                      if {SEED_WARN_ZERO_HIT, SEED_WARN_ZERO_AFTER_FILTER} & set(_warning_words(c["warning"]))),
        "adopted_noisy_count": sum(1 for c in adopted if SEED_WARN_NOISY in _warning_words(c["warning"])),
        "adopted_over_budget_count": sum(1 for c in adopted if SEED_WARN_OVER_BUDGET in _warning_words(c["warning"])),
        "adopted_total_hits": _seed_total_from_note(seeds["lines"]),
        "confirmed_file_count": len(confirmed_hm),
        "bfs_only_file_count": len(set(confirmed_hm) - prelim_files),
        "prelim_only_file_count": len(prelim_files - confirmed_all),
        **_callslot_metrics(args.callslot_file),
    }
    with open(metrics_path, "a", encoding="utf-8", newline="\n") as mf:
        mf.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(json.dumps({"ok": True, **line}, ensure_ascii=False))


# ---------------------------------------------------------------------------
# SPO の仕上げ: モジュールの自動割り当て・波紋調査の要約・検証スイープ・SPO の組み立て
#   doc-targets / ripple-summary / verify-sweep / assemble-spo / commit-assemble-inputs
# ---------------------------------------------------------------------------

# verify-sweep が「未記録ヒットあり」を、成功（0）・実行エラー（1）・件数不一致（specout_verify_counts.py の 3）と
# 区別して返す終了コード。
EXIT_UNRECORDED_SWEEP = 7

NO_FUNCTION_LABEL = "（関数の外）"
# SPO §5.0（波紋調査の要約）とモジュール資料の「波紋調査の結果」の行数の上限（超えた分は1行にまとめる）。
SUMMARY_MAX_ROWS = 30
MODULE_RIPPLE_MAX_ROWS = 30
SUMMARY_COLUMNS = ["機能（モジュール）", "確定ファイル数", "うち名前の一致のみ", "最も浅い到達波",
                   "シードの直接参照（うち資料に無い）", "資料", "影響の経路の代表"]
MODULE_RIPPLE_COLUMNS = ["ファイル", "主な関数", "発見波", "同一性", "シードの直接参照", "資料に記載", "影響の経路の代表"]
MODULE_RIPPLE_HEADING = "## 波紋調査の結果"
# 依頼調査の追記の節（人が「追記が必要」と答えたファイル）。分割パスは §2 の末尾の `### 2.7`、統合パスは `### 2.X.10`。
APPEND_TITLE = "追加調査（依頼調査）"
APPEND_SUB_SPLIT = 7
APPEND_SUB_INTEGRATED = 10
APPEND_HEADING_SPLIT_RE = re.compile(r"^###\s+2\.7\s+" + re.escape(APPEND_TITLE))
APPEND_HEADING_INTEGRATED_RE = re.compile(r"^###\s+2\.[A-Z]+\.10\s+" + re.escape(APPEND_TITLE))
# 統合パスの下書きの抜き出し元の節の SHA-256 の記録（work/module-drafts/ の中。スクリプトだけが書く）。
DRAFT_SOURCE_RECORD = ".source-sha256.json"
MODULE_RIPPLE_TITLE = "波紋調査の結果"
NO_RIPPLE_TEXT = "波紋調査を行っていない（人の判断）"
NOT_REACHED_TEXT = "波紋調査はこのモジュールのファイルに届いていない"
# 波紋調査を行わないと人が決めた印（{OUTPUT_DIR}/work/no-ripple.json）・追加下調べが関係なしと判断したファイルの記録・
# document agent の入力の指紋・document agent に渡す ENTRY_POINTS の累積。いずれも {OUTPUT_DIR}/work/ に置く。
NO_RIPPLE_MARK = "no-ripple.json"
# 判定エンジンの確認が失敗し、工程4a が初回の波紋調査を作らずに SPO を仕上げた印（{OUTPUT_DIR}/work/ripple-unavailable.json）。
# 環境が直った工程4a の実行が消す。
RIPPLE_UNAVAILABLE_MARK = "ripple-unavailable.json"
GAP_REVIEWED_FILE = "prelim-gap-reviewed.md"
GAP_REVIEWED_COLUMNS = ("ファイルパス", "判断", "理由")
GAP_REVIEWED_UNRELATED = "関係なし"
ASSEMBLE_INPUTS_FILE = "assemble-inputs.json"
DOC_ENTRY_POINTS_FILE = "doc-entry-points.json"
# prelim_gap_files の理由（追加下調べの累計の上限で外した／追加下調べの対象だったが資料が無い）。
GAP_OVER_LIMIT = "over-limit"
GAP_NOT_WRITTEN = "not-written"
SWEEP_HEADING = "## 検証スイープ結果"
SWEEP_LIMIT_NOTE = "⚠️ **限界事項**: このスイープはファイル単位の漏れを検出します。伝播パスの正しさは保証しません。"
SWEEP_FP_LIMIT_NOTE = ("判定で関係なし（false-positive のみ）としたファイルは、ファイル単位で突き合わせ済みにします"
                       "（別のシンボルの再検索でヒットしても突き合わせ済みになります）。")
SWEEP_FP_COUNT_FMT = ("判定で関係なし（false-positive のみ）として突き合わせ済みにしたファイル: {n} 件"
                      "（表の「帳簿の記録」の ✅ には、これらのファイルも含む。"
                      "一覧は「" + FALSE_POSITIVE_FILES_HEADING + "」）")
SWEEP_TABLE_HEADER = "| シンボル | grep ヒット（プロダクションコード） | 帳簿の記録 | 状態 |"
CASE_DUP_HEADING = "## 同名 MEDIUM シンボル・異スコープ重複ログ"
AUTO_NOTE_PREFIX = "[自動転記]"
# SPO §9 の document agent が書く行の、内容列の接頭辞（SPO の仕上げで document agent を起動するときにスクリプトが消し、agent が作り直す）
DOC_AGENT_NOTE_PREFIXES = ("❓ 影響仮説 ", "⚠️ 影響仮説の機械検査で残った不足", "⚠️ 非機能特性の懸念")
WRITER_SCRIPT_COMMENT = "<!-- 書き手: スクリプト（specout_bfs.py assemble-spo）。手で直さない（再実行で上書きされる） -->"
# §5.5 は人の修正を残すため専用の文言にする（テンプレートの §5.5 の書き手のコメントもこれと一字一句同じにする）。
WRITER_SCRIPT_KEEP_COMMENT = ("<!-- 書き手: スクリプト（specout_bfs.py assemble-spo）。観察メモに行のあるファイルの値は再実行で"
                              "観察メモの値に置き換わる。それ以外の行の人の修正は再実行で残る（値が `未確認` の行は備考も作り直す） -->")
TESTABILITY_UNCONFIRMED = "未確認"
TESTABILITY_NOTE_UNREAD = "下調べ・追加下調べ・依頼調査で読んでいないファイル（波紋調査で到達）"
TESTABILITY_NOTE_REVIEWED = "追加下調べで読み、関係なしと判断（理由は work/prelim-gap-reviewed.md）。資料は作っていない"
TESTABILITY_NOTE_NO_MEMO = "累積観察メモにテスト可能性の行が無い"
BRIEF_NOTE = "> 記載量を減らす設定（spo_detail: brief）のため代表例のみ記載。詳細は discovery-log.md を参照"
# 以前の注記の書き出し。既にある SPO を仕上げ直したときに残さないよう、置き換えの対象に含める
BRIEF_NOTE_PREFIXES = ("> 記載量を減らす設定（spo_detail: brief）のため代表例のみ記載", "> quick プロファイルのため代表例のみ記載")
BRIEF_REPRESENTATIVES = 5
# §5.0・§5.2 の表の直後にスクリプトが置く注記（再実行で置き換えるため、テンプレートの注記と重ならない書き出しにする）。
NO_RIPPLE_NOTE = "> ※ 波紋調査は行っていない（人の判断。`work/no-ripple.json`）。"
SCOPE_52_NOTE = "> ※ 資料のあるモジュールのファイルだけを載せる。資料の無いモジュールへの波及は §5.0 と `ripple-summary.md` を参照"
# 「波紋調査なし」の4種類（優先順位の順。_ripple_none_kind）
NONE_KIND_NO_RIPPLE = "no-ripple"
NONE_KIND_UNAVAILABLE = "unavailable"
NONE_KIND_INCOMPLETE = "incomplete"
NONE_KIND_NO_ADOPTED = "no-adopted"
RIPPLE_UNAVAILABLE_TEXT = "波紋調査を実行できなかった（判定エンジンの確認が失敗）"
RIPPLE_UNAVAILABLE_NOTE = ("> ⚠️ 初回の波紋調査を実行できなかった（判定エンジンの確認が失敗。`work/ripple-unavailable.json`）。"
                           "下調べの範囲外は未確認。環境を直した後、`/xddp-investigate {cr} ripple --adopt --repo {repo} {{シンボル…}}` で"
                           "波紋調査を足せる（`/xddp-04-specout {cr}` の再実行は、工程4b の後なら下調べからやり直しになる）。")
RIPPLE_UNAVAILABLE_PARTIAL_NOTE = ("> ⚠️ 初回の波紋調査を実行できなかった（判定エンジンの確認が失敗。`work/ripple-unavailable.json`）。"
                                   "表と影響機能は、他に採用した調査の結果と下調べの資料だけ。")
RIPPLE_UNAVAILABLE_SCOPE = "波紋調査: 未実施（判定エンジンを確認できず）"
INITIAL_INCOMPLETE_TEXT = "初回の波紋調査が途中（`ripple/initial`）"
INITIAL_INCOMPLETE_NOTE = "> ⚠️ 初回の波紋調査が途中（状態: {state}）のため、その結果を含まない。下調べの範囲外は未確認。"
INITIAL_INCOMPLETE_PARTIAL_NOTE = "> ⚠️ 初回の波紋調査が途中（状態: {state}）。表と影響機能は、他に採用した調査の結果と下調べの資料だけ。"
INITIAL_INCOMPLETE_SCOPE = "波紋調査: 初回の調査が途中（状態: {state}）"
SUMMARY_NOTE_PREFIXES = ("> ※ ", "> ⚠️ 初回の波紋調査")
SPO_PRELIM_NOTICE_PREFIX = "> ⚠️ 波紋調査前の資料です。"
AUTHOR_PRELIM = "AI（xddp-specout-prelim-agent）"
AUTHOR_BOTH = "AI（xddp-specout-prelim-agent, xddp-specout-document-agent）"
# 版の確定・波紋調査の有無の変化で変更履歴に足す行の変更者と変更内容。
AUTHOR_SCRIPT = "specout_bfs.py assemble-spo"
HISTORY_FINAL_RIPPLE = "確定（波紋調査の結果を反映）"
HISTORY_FINAL_NO_RIPPLE = "確定（波紋調査なし）"
HISTORY_CHANGE_RIPPLE = "波紋調査の結果を反映"
HISTORY_CHANGE_NO_RIPPLE = "波紋調査なしで作り直し"
HISTORY_MOVED = "確定（統合パスから移し替え）"
HISTORY_INDEX = "確定（サブディレクトリ分割の索引）"
HISTORY_PRELIM = "下調べ（波紋調査前）"
# 変更内容 → 波紋調査ありか（版 1.0 以上の SPO で、波紋調査の有無が変わったかの判定に使う）。
HISTORY_RIPPLE_KIND = {HISTORY_FINAL_RIPPLE: True, HISTORY_CHANGE_RIPPLE: True,
                       HISTORY_FINAL_NO_RIPPLE: False, HISTORY_CHANGE_NO_RIPPLE: False}


def _is_sep_row(line: str) -> bool:
    return bool(re.match(r"^\|\s*:?-{3,}", line.strip()))


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _auto_module_name(module_dir: str) -> str:
    """親ディレクトリから作る既定のモジュール名。`/` を `-` に置き換える（リポジトリ直下 `.` は `root`）。
    台帳・module-assignments.json の名前の文字種（英数字・`-`・`_`）に収めるため、他の文字も `-` にする。"""
    if module_dir == ".":
        return "root"
    return re.sub(r"[^A-Za-z0-9_-]", "-", module_dir.replace("/", "-"))


def _plan_auto_assign(unassigned: list, pairs: dict, assign_path: Path) -> dict:
    """どのモジュールにも属さないファイルの親ディレクトリを新しいモジュールディレクトリとする組を決める（書かない）。
    足す組を {名前: ディレクトリ} で返す。
    - 親ディレクトリが既存の組（台帳の組・module-assignments.json の組・今回追加した組）のディレクトリと同じ場合は
      新しい組を作らない（同名のモジュール名を重複させない）。
    - 置換後の名前が、異なるディレクトリの既存の組・今回追加した組と衝突する場合は exit 1（`assign_path` は案内の文言に使う）。"""
    all_pairs = dict(pairs)
    added = {}
    for f in unassigned:
        d = posixpath.dirname(f) or "."
        if d in all_pairs.values():
            continue
        name = _auto_module_name(d)
        if name in all_pairs and all_pairs[name] != d:
            _err(f"モジュール名 `{name}` が衝突します: ディレクトリ `{d}` と `{all_pairs[name]}` の自動割り当てが同じ名前になります。"
                 f"{assign_path} に `{{\"module\": ..., \"module_dir\": ...}}` を人が書いて名前を分け、再実行してください")
        all_pairs[name] = d
        added[name] = d
    return added


def _auto_assign_modules(unassigned: list, pairs: dict, assign_path: Path, auto_mark: bool = False) -> dict:
    """`_plan_auto_assign` で決めた組を module-assignments.json に追記する（`auto_mark` なら要素に `"auto": true` を付ける）。
    追記した組を {名前: ディレクトリ} で返す。"""
    added = _plan_auto_assign(unassigned, pairs, assign_path)
    if added:
        current = []
        if assign_path.is_file():
            try:
                current = json.loads(assign_path.read_text(encoding="utf-8"))
            except ValueError as e:
                _err(f"module-assignments.json を JSON として読めません: {assign_path}（{e}）")
        current = list(current) + [{"module": n, "module_dir": d, **({"auto": True} if auto_mark else {})}
                                   for n, d in sorted(added.items())]
        _write_text(assign_path, json.dumps(current, ensure_ascii=False, indent=2) + "\n")
    return added


def _doc_plan(data: dict, ledger_path, assign_path) -> tuple:
    """doc-targets・ripple-summary・assemble-spo が共有する、台帳と module-assignments.json からの割り当て。
    書式不正は `_parse_ledger` / `_check_ledger`（exit 1）・`_check_module_assignments`（exit 5）。
    戻り値: (台帳の行, {モジュール名: ディレクトリ}, doc_targets, 台帳のファイル集合)。"""
    repo_path = data.get("repo_path") or ""
    ledger = _parse_ledger(ledger_path, repo_path)
    ledger_pairs = _check_ledger(ledger, ledger_path)
    assigned = _check_module_assignments(Path(assign_path), ledger_pairs, repo_path, ledger) if assign_path else {}
    pairs = {**ledger_pairs, **assigned}
    ledger_files = {e["file"] for e in ledger}
    hm = _confirmed_files(data)
    targets = []
    for f in sorted(set(hm) - ledger_files):
        module, module_dir = _longest_module(f, pairs)
        targets.append({"file": f, "confidence": hm[f], "module": module, "module_dir": module_dir})
    return ledger, pairs, targets, ledger_files


def _parse_gap_reviewed(path, repo_path: str = "") -> list:
    """追加下調べが関係なしと判断したファイルの記録（work/prelim-gap-reviewed.md）を解析する。
    未指定・ファイル不在は []。書式不正（表の見出し行不在・列数不一致・空のファイルパス・判断が `関係なし` 以外）は
    exit 1（stderr に記録のパスと該当行）。戻り値: [{"file", "reason"}]（パスは `_norm_path` で正規化済み）"""
    if path is None or not Path(path).is_file():
        return []
    path = Path(path)
    lines = path.read_text(encoding="utf-8").split("\n")

    def _fail(msg: str) -> None:
        _err(f"追加下調べの判断の記録の書式が不正です: {path}\n{msg}")

    header, rows = _md_table_in(lines, 0, len(lines))
    if header is None or tuple(header) != GAP_REVIEWED_COLUMNS:
        _fail(f"表の見出し行 `| {' | '.join(GAP_REVIEWED_COLUMNS)} |` がありません")
    out = []
    for idx, cells in rows:
        raw = lines[idx].strip()
        if len(cells) != len(GAP_REVIEWED_COLUMNS):
            _fail(f"{idx + 1}行目: 列数が {len(cells)} です（{len(GAP_REVIEWED_COLUMNS)} 列であること）: {raw}")
        file_, judge = _strip_code(cells[0]), cells[1].strip()
        if not file_:
            _fail(f"{idx + 1}行目: ファイルパスが空です: {raw}")
        if judge != GAP_REVIEWED_UNRELATED:
            _fail(f"{idx + 1}行目: 判断が `{GAP_REVIEWED_UNRELATED}` ではありません: {raw}")
        out.append({"file": _norm_path(file_, repo_path), "reason": cells[2].strip()})
    return out


def _seed_direct_gap(data: dict, ledger: list, reviewed: list, max_files) -> tuple:
    """シードの直接参照のうち、台帳にも追加下調べの判断の記録にも無いファイルを、追加下調べの順
    （同一性 resolved → シードのヒット行数の多い順 → パス）に並べ、repo ごとの累計の上限で (採る, 外す) に分ける。
    今回採れる件数 = max(0, max_files −（台帳の工程 `追加下調べ` の行数 ＋ 判断の記録の行数）)。max_files が None なら上限なし。
    doc-targets・assemble-spo --layout-only・ripple-summary が同じ state・台帳・判断の記録から同じ結果を得る。"""
    repo_path = data.get("repo_path") or ""
    ledger_files = {e["file"] for e in ledger}
    reviewed_files = {r["file"] for r in reviewed}
    identity = {_norm_path(f, repo_path): (info or {}).get("identity")
                for f, info in (data.get("confirmed_files") or {}).items()}
    hits = {}
    for f, n in (data.get("seed_direct_hits") or {}).items():
        k = _norm_path(f, repo_path)
        hits[k] = hits.get(k, 0) + int(n or 0)
    gap = {_norm_path(f, repo_path) for f in (data.get("seed_direct_files") or [])} - ledger_files - reviewed_files
    order = sorted(gap, key=lambda f: (0 if identity.get(f) == LV.IDENTITY_RESOLVED else 1, -hits.get(f, 0), f))
    if max_files is None:
        return order, []
    used = sum(1 for e in ledger if e["phase"] == LEDGER_PHASE_ADDITIONAL) + len(reviewed)
    room = max(0, int(max_files) - used)
    return order[:room], order[room:]


# -- 調査の記録（ripple/runs.json）と採用した調査の合算 ------------------------------------------
# 波紋調査は1回＝1フォルダ（`{repo_dir}/ripple/{名前}/`）の独立した記録とし、`ripple/runs.json` に名前・由来・シード・
# 採用の有無を記録する（書くのはこのスクリプトだけ）。SPO の波紋調査の欄は「採用した調査」を合わせて作る。

RIPPLE_DIR = "ripple"
RUNS_FILE = "runs.json"
REMOVED_DIR = "_removed"
RUN_INITIAL = "initial"
RUN_CALLSLOT = "callslot"   # 工程4a の同じ呼び出し口の関数の調査（予約名。完全一致だけ）
RUN_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
RUN_ORIGIN_SPECOUT = "specout"
RUN_ORIGIN_HUMAN = "human"
RUN_ORIGIN_ARCHITECT = "architect-agent"
RUN_ORIGIN_CROSS = "cross-propagation"
RUN_ORIGIN_CALLSLOT = "callslot"
RUN_ORIGINS = (RUN_ORIGIN_SPECOUT, RUN_ORIGIN_HUMAN, RUN_ORIGIN_ARCHITECT, RUN_ORIGIN_CROSS, RUN_ORIGIN_CALLSLOT)
RUN_ADOPTED_BY = ("specout", "step5", "cross-propagation", "human")
RUN_ORIGIN_LABELS = {RUN_ORIGIN_SPECOUT: "工程4a の初回", RUN_ORIGIN_HUMAN: "人",
                     RUN_ORIGIN_ARCHITECT: "方式検討エージェント", RUN_ORIGIN_CROSS: "クロスリポジトリ伝播",
                     RUN_ORIGIN_CALLSLOT: "同じ呼び出し口の関数（人の選択）"}
RUN_STATUS_NOT_STARTED = "not-started"
RUN_STATUS_MISSING = "missing"
FINISH_RECORD_FILE = "specout-finish.json"
LEDGER_FILE = "documented-files.md"
MEMO_FILE = "observation-memo.md"
DOC_REQUEST_LOG_FILE = "doc-request-log.md"
CROSS_PROPAGATION_LOG = ("cross", "work", "cross-propagation-log.json")   # 04_specout からの相対
NO_ADOPTED_TEXT = "採用した波紋調査が無い（人の判断）"
NO_ADOPTED_NOTE = "> ※ 採用した波紋調査が無い（人の判断。`ripple/runs.json`）。"
NO_RIPPLE_SCOPE = "波紋調査: 未実施（人の判断）"
NO_ADOPTED_SCOPE = "波紋調査: 採用なし（人の判断）"
MIN_WAVE_NOTE = "> ※ 最も浅い到達波は、採用した調査ごとの波（その調査のシードからの距離）の最小。"
RUN_COLUMNS = ["調査", "由来", "シード", "実行した波数／波数上限", "1波の予算／LLM 分類の上限",
               "打ち切ったシンボル数（理由別）", "ヒット数の多い順の主なシンボル"]
CONFIDENCE_RANK = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}


def _now_seconds() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def _runs_path(repo_dir: Path) -> Path:
    return repo_dir / RIPPLE_DIR / RUNS_FILE


def _run_dir(repo_dir: Path, run: str) -> Path:
    return repo_dir / RIPPLE_DIR / run


def _run_state_path(repo_dir: Path, run: str) -> Path:
    return _run_dir(repo_dir, run) / "work" / "bfs-state.json"


def _run_log_path(repo_dir: Path, run: str) -> Path:
    return _run_dir(repo_dir, run) / "discovery-log.md"


def _expected_origin(run: str) -> str:
    """名前から決まる由来（`initial`＝工程4a、`callslot`＝工程4a の同じ呼び出し口の関数、`cross-*`＝クロスリポジトリ伝播、
    `arch-*`＝方式検討エージェント、他＝人）。"""
    if run == RUN_INITIAL:
        return RUN_ORIGIN_SPECOUT
    if run == RUN_CALLSLOT:
        return RUN_ORIGIN_CALLSLOT
    if run.startswith("cross-"):
        return RUN_ORIGIN_CROSS
    if run.startswith("arch-"):
        return RUN_ORIGIN_ARCHITECT
    return RUN_ORIGIN_HUMAN


def _load_runs(repo_dir: Path) -> dict:
    """`ripple/runs.json` を読む。無ければ調査0件の記録（cr・repo は repo_dir の位置から決める）。壊れていれば exit 1。"""
    path = _runs_path(repo_dir)
    if not path.is_file():
        return {"cr": repo_dir.parent.parent.name, "repo": repo_dir.name, "runs": []}
    try:
        reg = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"調査の記録を JSON として読めません: {path}（{e}）")
    if not isinstance(reg, dict) or not isinstance(reg.get("runs"), list) or not all(
            isinstance(r, dict) and isinstance(r.get("run"), str) for r in reg["runs"]):
        _err(f'調査の記録の形式が不正です（{{"cr", "repo", "runs": [{{"run": ...}}]}}）: {path}')
    return reg


def _save_runs(repo_dir: Path, reg: dict) -> None:
    path = _runs_path(repo_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".runs-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, path)


def _find_run(reg: dict, run: str):
    return next((r for r in reg["runs"] if r.get("run") == run), None)


def _require_run(reg: dict, run: str, repo_dir: Path) -> dict:
    row = _find_run(reg, run)
    if row is None:
        _err(f"調査 `{run}` が記録にありません: {_runs_path(repo_dir)}")
    return row


def _read_run_state(repo_dir: Path, run: str):
    """調査の state（読めなければ None）。"""
    path = _run_state_path(repo_dir, run)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _run_status(repo_dir: Path, run: str) -> tuple:
    """(状態, state)。状態は state の値（in-progress／complete）・not-started・missing。"""
    rdir = _run_dir(repo_dir, run)
    if not rdir.is_dir():
        return RUN_STATUS_MISSING, None
    data = _read_run_state(repo_dir, run)
    if data is not None:
        return data.get("state") or RUN_STATUS_MISSING, data
    if _run_state_path(repo_dir, run).exists() or _run_log_path(repo_dir, run).exists():
        return RUN_STATUS_MISSING, None
    return RUN_STATUS_NOT_STARTED, None


def _adopted_names(reg: dict) -> list:
    return [r["run"] for r in reg["runs"] if r.get("adopted") is True]


def _ripple_none_kind(repo_dir: Path, work: Path) -> tuple:
    """(「波紋調査なし」の種類, 初回の調査の状態)。上から先に当たったもの: `work/no-ripple.json`（人の判断）→
    `work/ripple-unavailable.json`（判定エンジンの確認の失敗）→ 初回の調査の行があり complete でない（途中）→ それ以外（採用0件）。
    状態は途中のときだけ入れる（それ以外は空文字列）。"""
    if (work / NO_RIPPLE_MARK).is_file():
        return NONE_KIND_NO_RIPPLE, ""
    if (work / RIPPLE_UNAVAILABLE_MARK).is_file():
        return NONE_KIND_UNAVAILABLE, ""
    if _find_run(_load_runs(repo_dir), RUN_INITIAL) is not None:
        status, _data = _run_status(repo_dir, RUN_INITIAL)
        if status != "complete":
            return NONE_KIND_INCOMPLETE, status
    return NONE_KIND_NO_ADOPTED, ""


def _ripple_none_texts(kind: str, state: str, cr: str, repo: str) -> dict:
    """種類ごとの文言。text: §5.0・モジュール資料の文言（採用0件のとき）、note: 採用0件の注記、scope: §1 の調査範囲、
    partial: 他に採用した調査があるときの注記（2・3 だけ。それ以外は空）、auto: §9 の自動転記の内容（2・3 だけ）。"""
    if kind == NONE_KIND_NO_RIPPLE:
        return {"text": NO_RIPPLE_TEXT, "note": NO_RIPPLE_NOTE, "scope": NO_RIPPLE_SCOPE, "partial": "", "auto": ""}
    if kind == NONE_KIND_UNAVAILABLE:
        note = RIPPLE_UNAVAILABLE_NOTE.format(cr=cr, repo=repo)
        return {"text": RIPPLE_UNAVAILABLE_TEXT, "note": note, "scope": RIPPLE_UNAVAILABLE_SCOPE,
                "partial": RIPPLE_UNAVAILABLE_PARTIAL_NOTE, "auto": note[len("> "):]}
    if kind == NONE_KIND_INCOMPLETE:
        note = INITIAL_INCOMPLETE_NOTE.format(state=state)
        return {"text": INITIAL_INCOMPLETE_TEXT, "note": note, "scope": INITIAL_INCOMPLETE_SCOPE.format(state=state),
                "partial": INITIAL_INCOMPLETE_PARTIAL_NOTE.format(state=state), "auto": note[len("> "):]}
    return {"text": NO_ADOPTED_TEXT, "note": NO_ADOPTED_NOTE, "scope": NO_ADOPTED_SCOPE, "partial": "", "auto": ""}


def cmd_run_add(args) -> None:
    """調査を記録に加え、`ripple/{名前}/` を作る。approach・reason・seeds・entry_identity は --meta-file（JSON）から読む。"""
    repo_dir = Path(args.repo_dir)
    run, origin = args.run, args.origin
    if not RUN_NAME_RE.match(run):
        _err(f"調査の名前 `{run}` は `^[a-z0-9][a-z0-9-]{{0,39}}$` に一致しません")
    if _expected_origin(run) != origin:
        _err(f"調査の名前 `{run}` は由来 `{_expected_origin(run)}` だけが使えます（指定: `{origin}`）")
    reg = _load_runs(repo_dir)
    if _find_run(reg, run) is not None:
        _err(f"調査 `{run}` は既に記録にあります（同じシードでやり直す場合は run-reset、取り除く場合は run-remove）")
    rdir = _run_dir(repo_dir, run)
    leftovers = [p for p in (_run_state_path(repo_dir, run), _run_log_path(repo_dir, run)) if p.exists()]
    if leftovers:
        _err(f"調査のディレクトリに前の調査の残骸があります: {', '.join(str(p) for p in leftovers)}"
             f"（{rdir} を退避・削除してから再実行してください）")
    meta = {}
    if args.meta_file:
        mp = Path(args.meta_file)
        if not mp.is_file():
            _err(f"--meta-file が見つかりません: {mp}")
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
        except ValueError as e:
            _err(f"--meta-file を JSON として読めません: {mp}（{e}）")
        if not isinstance(meta, dict):
            _err(f"--meta-file の形式が不正です（オブジェクト）: {mp}")
    seeds = meta.get("seeds") or []
    if not isinstance(seeds, list) or not all(isinstance(x, str) for x in seeds):
        _err("--meta-file の seeds は文字列の配列であること")
    seeds = [s.strip() for s in seeds if s.strip()]
    _validate_frontier_format(seeds)
    identity = meta.get("entry_identity") or LV.IDENTITY_RESOLVED
    if identity not in (LV.IDENTITY_RESOLVED, LV.IDENTITY_NAME_ONLY):
        _err(f"--meta-file の entry_identity が不正です: {identity}")
    row = {"run": run, "origin": origin, "created": _now_seconds(), "approach": meta.get("approach"),
           "reason": meta.get("reason"), "seeds": seeds, "entry_identity": identity,
           "adopted": False, "adopted_by": None, "adopted_on": None}
    rdir.mkdir(parents=True, exist_ok=True)
    reg["runs"].append(row)
    _save_runs(repo_dir, reg)
    print(json.dumps({"ok": True, "run": run, "run_dir": str(rdir), "created": row["created"]}, ensure_ascii=False))


def _clear_marks(row: dict, keys: tuple) -> bool:
    """行から印（`unadopted_by` 等）を消す。消したものがあれば True。"""
    hit = False
    for k in keys:
        if row.get(k) not in (None, False, ""):
            hit = True
        row.pop(k, None)
    return hit


def cmd_run_adopt(args) -> None:
    """調査を採用する（冪等。採用済みなら採用者を変えない）。状態が complete の調査だけを採用できる。
    採用は人・工程の最新の判断なので、前の取り消しの印（unadopted_by・unadopted_on）と run-reset の印（adopted_before_reset）を消す。"""
    repo_dir = Path(args.repo_dir)
    reg = _load_runs(repo_dir)
    row = _require_run(reg, args.run, repo_dir)
    status, _data = _run_status(repo_dir, args.run)
    if status != "complete":
        _err(f"調査 `{args.run}` は完了していないため採用できません（状態: {status}）")
    changed = row.get("adopted") is not True
    marks = _clear_marks(row, ("unadopted_by", "unadopted_on", "adopted_before_reset"))
    if changed:
        row.update({"adopted": True, "adopted_by": args.by, "adopted_on": args.today})
    if changed or marks:
        _save_runs(repo_dir, reg)
    print(json.dumps({"ok": True, "run": args.run, "changed": changed, "adopted_by": row.get("adopted_by")},
                     ensure_ascii=False))


def cmd_run_unadopt(args) -> None:
    """調査の採用を取り消す（冪等）。run-reset でやり直し中の調査（adopted が false で adopted_before_reset が true）も対象にし、
    印を消して取り消しの印を書く（reset_mark_cleared = true。完了後に採用し直す案内を出さないため）。"""
    repo_dir = Path(args.repo_dir)
    reg = _load_runs(repo_dir)
    row = _require_run(reg, args.run, repo_dir)
    was_adopted = row.get("adopted") is True
    reset_mark_cleared = (not was_adopted) and row.get("adopted_before_reset") is True
    changed = was_adopted or reset_mark_cleared
    if changed:
        row.pop("adopted_before_reset", None)
        row.update({"adopted": False, "adopted_by": None, "adopted_on": None,
                    "unadopted_by": args.by, "unadopted_on": args.today})
        _save_runs(repo_dir, reg)
    print(json.dumps({"ok": True, "run": args.run, "changed": changed, "reset_mark_cleared": reset_mark_cleared},
                     ensure_ascii=False))


def _reset_propagation_log(repo_dir: Path, run: str) -> int:
    """伝播の記録（`04_specout/cross/work/cross-propagation-log.json`）のうち `run` がこの調査の組を `deferred` に戻す。"""
    path = repo_dir.parent.joinpath(*CROSS_PROPAGATION_LOG)
    if not path.is_file():
        return 0
    try:
        log = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"cross-propagation-log.json を JSON として読めません: {path}（{e}）")
    if not isinstance(log, list):
        return 0
    n = 0
    for item in log:
        if isinstance(item, dict) and item.get("run") == run and item.get("repo") in (None, repo_dir.name):
            item["status"] = "deferred"
            item.pop("run", None)
            n += 1
    if n:
        _write_text(path, json.dumps(log, ensure_ascii=False, indent=2) + "\n")
    return n


def _move_run_dir(repo_dir: Path, run: str):
    """`ripple/{run}/` があれば `ripple/_removed/{run}-{日時}/` へ移し、移した先を返す（無ければ None）。"""
    rdir = _run_dir(repo_dir, run)
    if not rdir.is_dir():
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    dest = repo_dir / RIPPLE_DIR / REMOVED_DIR / f"{run}-{stamp}"
    k = 1
    while dest.exists():
        k += 1
        dest = repo_dir / RIPPLE_DIR / REMOVED_DIR / f"{run}-{stamp}-{k}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(rdir), str(dest))
    return str(dest)


def cmd_run_reset(args) -> None:
    """同じシードでやり直す準備: 行（シード・由来・entry_identity）は残し、採用を取り消し、ディレクトリを
    `ripple/_removed/{名前}-{日時}/` へ移して空の `ripple/{名前}/` を作る（run-list の state は not-started になる）。
    やり直し前に採用していれば adopted_before_reset を書く。unadopted_by は残す。initial・cross-* は拒む。"""
    repo_dir = Path(args.repo_dir)
    run = args.run
    if run == RUN_INITIAL or run.startswith("cross-"):
        _err("`initial`・`cross-*` は `run-remove` で取り除いて再実行する")
    reg = _load_runs(repo_dir)
    row = _require_run(reg, run, repo_dir)
    was_adopted = row.get("adopted") is True
    if was_adopted or row.get("adopted_before_reset") is True:
        row["adopted_before_reset"] = True
    row.update({"adopted": False, "adopted_by": None, "adopted_on": None})
    moved_to = _move_run_dir(repo_dir, run)
    _run_dir(repo_dir, run).mkdir(parents=True, exist_ok=True)
    _save_runs(repo_dir, reg)
    print(json.dumps({"ok": True, "run": run, "was_adopted": was_adopted, "moved_to": moved_to}, ensure_ascii=False))


def cmd_run_remove(args) -> None:
    """調査を取り除く: 採用を取り消し、行を消し、ディレクトリを `ripple/_removed/{名前}-{日時}/` へ移す。
    クロスリポジトリ伝播の調査なら、伝播の記録の該当組を `deferred` に戻す。"""
    repo_dir = Path(args.repo_dir)
    reg = _load_runs(repo_dir)
    row = _require_run(reg, args.run, repo_dir)
    was_adopted = row.get("adopted") is True
    reg["runs"] = [r for r in reg["runs"] if r.get("run") != args.run]
    moved_to = _move_run_dir(repo_dir, args.run)
    _save_runs(repo_dir, reg)
    reset = _reset_propagation_log(repo_dir, args.run) if row.get("origin") == RUN_ORIGIN_CROSS else 0
    print(json.dumps({"ok": True, "run": args.run, "was_adopted": was_adopted, "moved_to": moved_to,
                      "propagation_reset": reset}, ensure_ascii=False))


def cmd_run_list(args) -> None:
    """調査ごとの状態と、採用した調査の合算の件数を返す。`runs.json` が無ければ調査0件。"""
    repo_dir = Path(args.repo_dir)
    reg = _load_runs(repo_dir)
    runs = []
    readable = []
    for row in reg["runs"]:
        status, data = _run_status(repo_dir, row["run"])
        item = {k: row.get(k) for k in ("run", "origin", "created", "approach", "reason", "seeds", "entry_identity",
                                        "adopted", "adopted_by", "adopted_on", "unadopted_by")}
        item["adopted"] = row.get("adopted") is True
        item["adopted_before_reset"] = row.get("adopted_before_reset") is True
        item["state"] = status
        item["run_dir"] = str(_run_dir(repo_dir, row["run"]))
        if data is not None:
            truncated = data.get("truncated") or []
            item.update({
                "last_completed_wave": data.get("last_completed_wave", -1),
                "confirmed_file_count": len(data.get("confirmed_files") or {}),
                "name_only_file_count": _name_only_file_count(data),
                "truncated_count": len(truncated),
                "truncated_wave_limit_count": sum(1 for t in truncated if t.get("reason") == LV.TRUNC_WAVE_LIMIT),
                "max_wave_depth": data.get("max_wave_depth", 6),
                "slice_engine": data.get("slice_engine") or "rule",
            })
            if item["adopted"]:
                readable.append((row["run"], data))
        runs.append(item)
    adopted = _adopted_names(reg)
    confirmed, seed_direct, budget_truncated = set(), set(), set()
    for run, data in readable:
        repo_path = data.get("repo_path") or ""
        confirmed |= {_norm_path(f, repo_path) for f in (data.get("confirmed_files") or {})}
        seed_direct |= {_norm_path(f, repo_path) for f in (data.get("seed_direct_files") or [])}
        budget_truncated |= {(run, e) for e in _seed_budget_truncated(data)}
    print(json.dumps({
        "ok": True, "cr": reg.get("cr"), "repo": reg.get("repo"), "runs": runs, "adopted_runs": adopted,
        "adopted_unreadable": sorted(set(adopted) - {r for r, _d in readable}),
        "seed_direct_file_count": len(seed_direct), "confirmed_file_count": len(confirmed),
        "seed_budget_truncated_count": len(budget_truncated),
    }, ensure_ascii=False))


def _finish_record_path(repo_dir: Path) -> Path:
    return repo_dir / "work" / FINISH_RECORD_FILE


def _file_sha256(path: Path) -> str:
    """ファイルの SHA-256（無ければ空文字列）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def _docs_sha256(repo_dir: Path) -> dict:
    """SPO の仕上げの入力のうち、資料の追加で変わるもの（台帳・依頼調査の記録）の SHA-256。"""
    work = repo_dir / "work"
    return {"ledger": _file_sha256(work / LEDGER_FILE), "request_log": _file_sha256(work / DOC_REQUEST_LOG_FILE)}


def _read_finish_record(repo_dir: Path) -> dict:
    """SPO の仕上げの記録（無い・読めなければ空の dict）。"""
    try:
        record = json.loads(_finish_record_path(repo_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def _resume_call(label: str, func):
    """工程4a の再開の記録（xddp_resume.py）を扱う。失敗しても仕上げは止めず、⚠️ を stderr に出して None を返す。"""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))
    import xddp_resume as XR
    try:
        return func(XR)
    except (XR.ResumeError, XR.UsageError, OSError, ValueError) as e:
        print(f"⚠️ 再開の記録の{label}に失敗しました（SPO の仕上げは続けます）: {e}", file=sys.stderr)
        return None


def _mark_llm_rewrite(repo_dir: Path) -> None:
    """仕上げの途中（running）なら、LLM の欄を書き直すことを残す（finish-record の ok が、取り消す単位を決めるのに使う）。"""
    record = _read_finish_record(repo_dir)
    if record.get("status") == "running" and not record.get("llm_rewrite"):
        _write_text(_finish_record_path(repo_dir), json.dumps({**record, "llm_rewrite": True}, ensure_ascii=False) + "\n")


def cmd_finish_record(args) -> None:
    """SPO の仕上げの開始（running）と成功（ok。採用した調査の名前の集合と、台帳・依頼調査の記録の SHA-256 も）を
    `work/specout-finish.json` に書く。
    `--resume-cr-path`（工程4a だけが渡す）があれば、再開の記録の `spo:{repo}` も扱う。running は、人が直した SPO を
    `resume_changed` に残す（前の仕上げが途中なら、前の値と合わせ、`llm_rewrite` を引き継ぐ）。ok は、取り消しと記録を行い、
    結果を stdout の `resume` に返す（失敗したら空）。再開の記録を先に保存し、その後に ok にする（間で止まってもやり直せる）。"""
    if bool(args.resume_cr_path) != bool(args.resume_scope):
        print("finish-record: --resume-cr-path と --resume-scope は組で渡してください", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    repo_dir = Path(args.repo_dir)
    prev = _read_finish_record(repo_dir)
    prev = prev if prev.get("status") == "running" else {}
    record = {"status": args.status, "date": args.today}
    extra = {}
    if args.resume_cr_path and args.status == "running":
        changed = _resume_call("確認", lambda XR: XR.specout_changed(args.resume_cr_path, repo_dir.resolve().name)) or []
        record["resume_changed"] = sorted({*changed, *(prev.get("resume_changed") or [])})
        if prev.get("llm_rewrite"):
            record["llm_rewrite"] = True
    elif args.resume_cr_path:
        extra["resume"] = _resume_call("更新", lambda XR: XR.finish_spo(
            args.resume_cr_path, repo_dir.resolve().name, args.resume_scope, prev.get("resume_changed") or [],
            bool(prev.get("llm_rewrite")))) or {}
    if args.status == "ok":
        record["adopted_runs"] = sorted(_adopted_names(_load_runs(repo_dir)))
        record["docs_sha256"] = _docs_sha256(repo_dir)
    _write_text(_finish_record_path(repo_dir), json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps({"ok": True, **record, **extra}, ensure_ascii=False))


def cmd_finish_needed(args) -> None:
    """SPO の仕上げが必要か（記録が無い・ok でない・採用した調査の集合が記録と違う・台帳か依頼調査の記録が記録と違う）。
    `reason_code` は no-record / not-ok / adopted-changed / docs-changed（不要なら空）。
    `adopted_runs`・`docs_sha256` は、前回の記録ではなく今の値。"""
    repo_dir = Path(args.repo_dir)
    current = sorted(_adopted_names(_load_runs(repo_dir)))
    docs = _docs_sha256(repo_dir)
    path = _finish_record_path(repo_dir)
    record = None
    if path.is_file():
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            record = None
    if not isinstance(record, dict):
        needed, code, reason = True, "no-record", "SPO の仕上げの記録がありません"
    elif record.get("status") != "ok":
        needed, code, reason = True, "not-ok", f"前回の SPO の仕上げが完了していません（{record.get('status')}）"
    elif sorted(record.get("adopted_runs") or []) != current:
        needed, code, reason = True, "adopted-changed", "採用した調査が前回の SPO の仕上げから変わっています"
    elif record.get("docs_sha256") != docs:
        needed, code, reason = True, "docs-changed", "台帳または依頼調査の記録が前回の SPO の仕上げから変わっています"
    else:
        needed, code, reason = False, "", ""
    print(json.dumps({"ok": True, "needed": needed, "reason": reason, "reason_code": code, "adopted_runs": current,
                      "docs_sha256": docs}, ensure_ascii=False))


def _is_line_id(origin: str) -> bool:
    return not origin.startswith(("seed(", "seed-global(")) and origin != LV.ORIGIN_UNKNOWN


def _prefix_rows(rows: list, prefix: str) -> list:
    """ヒット行の行IDと、行IDを指す派生元に調査の名前を付ける（複数の調査の行を区別する）。"""
    if not prefix:
        return rows
    for r in rows:
        r["line_id"] = prefix + r["line_id"]
        r["origins"] = [prefix + o if _is_line_id(o) else o for o in r["origins"]]
    return rows


def _run_seeds(row: dict, rows: list) -> list:
    """調査のシード（表示用）: runs.json の seeds、無ければ discovery-log の `seed(X)` の派生元。"""
    if row.get("seeds"):
        return list(row["seeds"])
    return sorted({o[5:-1] for r in rows for o in r["origins"] if o.startswith("seed(") and o.endswith(")")})


def _load_adopted(repo_dir: Path, repo_path: str = "") -> dict:
    """採用した調査の state・discovery-log を読み、合算を返す。採用した調査の状態ファイルが無い・壊れている、
    または repo_path・cr・repo が調査どうしで食い違う場合は exit 1（黙って除くと影響範囲が狭まるため）。
    戻り値: {"data": 合算の state 相当, "rows": ヒット行, "ranges": 関数の範囲, "hit_classes": 関数の属するクラス, "hit_defines": 定義の種類, "unsupported": grep 未対応パターンの行,
            "runs": 調査ごとの情報, "log_texts": [(名前, discovery-log の本文)], "registry": runs.json,
            "states": {名前: その調査の state}}"""
    reg = _load_runs(repo_dir)
    adopted = [r for r in reg["runs"] if r.get("adopted") is True]
    cr = reg.get("cr") or repo_dir.parent.parent.name
    loaded = []
    for row in adopted:
        data = _read_run_state(repo_dir, row["run"])
        if data is None:
            _err(f"採用した調査 `{row['run']}` の状態ファイルが無いか壊れています: {_run_state_path(repo_dir, row['run'])}。"
                 f"`/xddp-investigate {cr} unadopt --name {row['run']}` か `remove --name {row['run']}` で外してから再実行してください")
        loaded.append((row, data))
    for key in ("repo_path", "cr", "repo"):
        values = {d.get(key) for _r, d in loaded}
        if len(values) > 1:
            _err(f"採用した調査どうしで {key} が食い違います: "
                 + ", ".join(f"{r['run']}={d.get(key)}" for r, d in loaded))
    multi = len(loaded) > 1
    base_repo_path = (loaded[0][1].get("repo_path") if loaded else "") or repo_path
    merged = {"repo_path": base_repo_path, "cr": loaded[0][1].get("cr") if loaded else cr,
              "repo": loaded[0][1].get("repo") if loaded else reg.get("repo") or repo_dir.name,
              "confirmed_files": {}, "seed_direct_files": [], "seed_direct_hits": {}, "truncated": [],
              "entry_point_symbols": [], "seed_globals_also_seed": []}
    confirmed = merged["confirmed_files"]
    seed_direct, hits = set(), {}
    rows_all, ranges_all, classes_all, defines_all, unsupported, runs_info, log_texts = [], {}, {}, {}, [], [], []
    states = {}
    for row, data in loaded:
        name = row["run"]
        states[name] = data
        rp = data.get("repo_path") or ""
        for f, info in (data.get("confirmed_files") or {}).items():
            k = _norm_path(f, rp)
            info = info or {}
            cur = confirmed.get(k)
            if cur is None:
                cur = confirmed[k] = {**info, "runs": []}
            else:
                cur["wave"] = min(int(cur.get("wave", 0)), int(info.get("wave", 0)))
                if CONFIDENCE_RANK.get(info.get("confidence"), 0) > CONFIDENCE_RANK.get(cur.get("confidence"), 0):
                    cur["confidence"] = info.get("confidence")
                if info.get("identity") == LV.IDENTITY_RESOLVED:
                    cur["identity"] = LV.IDENTITY_RESOLVED
            cur["runs"].append(name)
        seed_direct |= {_norm_path(f, rp) for f in (data.get("seed_direct_files") or [])}
        run_hits = {}
        for f, n in (data.get("seed_direct_hits") or {}).items():
            k = _norm_path(f, rp)
            run_hits[k] = run_hits.get(k, 0) + int(n or 0)
        for k, n in run_hits.items():
            hits[k] = max(hits.get(k, 0), n)
        merged["truncated"] += [{**t, "run": name} for t in (data.get("truncated") or [])]
        for e in (data.get("entry_point_symbols") or []):
            if e not in merged["entry_point_symbols"]:
                merged["entry_point_symbols"].append(e)
        merged["seed_globals_also_seed"] += data.get("seed_globals_also_seed") or []
        log_path = _run_log_path(repo_dir, name)
        text = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
        log_texts.append((name, text))
        prefix = f"{name}:" if multi else ""
        rows = _prefix_rows(_parse_log_hits(text, rp), prefix)
        rows_all += rows
        for lid, rng in _load_class_ranges(_run_dir(repo_dir, name) / "work" / "waves",
                                           {r["wave"] for r in rows}).items():
            ranges_all[prefix + str(lid)] = rng
        for key, into in (("enclosing_class", classes_all), ("defines", defines_all)):
            for lid, v in _load_hit_field(_run_dir(repo_dir, name) / "work" / "waves", {r["wave"] for r in rows}, key).items():
                into[prefix + str(lid)] = v
        for cells in _unsupported_pattern_rows(text):
            if cells not in unsupported:
                unsupported.append(cells)
        runs_info.append({"run": name, "origin": row.get("origin"), "approach": row.get("approach"),
                          "reason": row.get("reason"), "seeds": _run_seeds(row, rows),
                          "entry_point_symbols": list(data.get("entry_point_symbols") or []),
                          "last_completed_wave": data.get("last_completed_wave", -1),
                          "max_wave_depth": data.get("max_wave_depth", "—"),
                          "wave_hit_budget": int(data.get("wave_hit_budget") or 0),
                          "llm_hit_budget": int(data.get("llm_hit_budget") or 0),
                          "truncated": list(data.get("truncated") or []),
                          "confirmed_file_count": len(data.get("confirmed_files") or {}),
                          "name_only_file_count": _name_only_file_count(data)})
    merged["seed_direct_files"] = sorted(seed_direct)
    merged["seed_direct_hits"] = hits
    merged["confirmed_file_count"] = len(confirmed)
    return {"data": merged, "rows": rows_all, "ranges": ranges_all, "hit_classes": classes_all, "hit_defines": defines_all, "unsupported": unsupported, "runs": runs_info,
            "log_texts": log_texts, "registry": reg, "states": states}


def _origin_label(info: dict) -> str:
    label = RUN_ORIGIN_LABELS.get(info.get("origin") or "", info.get("origin") or "—")
    return f"{label}（案{info['approach']}）" if info.get("approach") else label


def _run_row(info: dict) -> list:
    """SPO §1.x・ripple-digest の調査ごとの1行。"""
    summ = _truncation_summary(info.get("truncated") or [])
    wb, lb = info.get("wave_hit_budget") or 0, info.get("llm_hit_budget") or 0
    return [info["run"], _origin_label(info), ", ".join(f"`{s}`" for s in info.get("seeds") or []) or "—",
            f"{int(info.get('last_completed_wave', -1)) + 1} ／ {info.get('max_wave_depth', '—')}",
            f"{wb or '無制限'} ／ {lb or '無制限'}",
            "／".join(f"{r}: {c}" for r, c, _t in summ) or "なし",
            " ".join(t for _r, _c, top in summ for t in top[:3]) or "なし"]


def _summary50_rows(mods: list, documented: set) -> list:
    """SPO §5.0・ripple-digest の機能（モジュール）一覧の行（上限 SUMMARY_MAX_ROWS 行と、超えた分のまとめの1行）。"""
    order = _summary_order(mods)
    shown = [m for m in order if m.get("in_summary", True)][:SUMMARY_MAX_ROWS]
    rest = [m for m in order if m not in shown]
    rows = [_summary_row({**m, "documented": m["name"] in documented}) for m in shown]
    if rest:
        rows.append(_overflow_row(f"ほか {len(rest)} モジュール・{sum(m['confirmed_count'] for m in rest)} ファイル"
                                  "（`ripple-summary.md` を参照）", len(SUMMARY_COLUMNS)))
    return rows


def _strip_auto_assignments(path: Path) -> int:
    """module-assignments.json から自動の割り当て（`"auto": true`）を外す（合算で割り当て直すため）。外した数を返す。"""
    if not path.is_file():
        return 0
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"module-assignments.json を JSON として読めません: {path}（{e}）")
    if not isinstance(raw, list):
        return 0
    kept = [x for x in raw if not (isinstance(x, dict) and x.get("auto") is True)]
    if len(kept) != len(raw):
        _write_text(path, json.dumps(kept, ensure_ascii=False, indent=2) + "\n")
    return len(raw) - len(kept)


def _state_or_adopted(args, need_log: bool = False) -> tuple:
    """`--path`（調査1つ）か `--repo-dir`（採用した調査の合算）から (data, merged or None) を返す。
    両方・どちらも無い場合は exit 2。"""
    path, repo_dir = getattr(args, "path", None), getattr(args, "repo_dir", None)
    if bool(path) == bool(repo_dir):
        print(f"{args.command}: --path と --repo-dir のどちらか一方を指定してください", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    if repo_dir:
        merged = _load_adopted(Path(repo_dir), getattr(args, "repo_path", None) or "")
        return merged["data"], merged
    if need_log and not getattr(args, "discovery_log", None):
        print(f"{args.command}: --path には --discovery-log が必要です", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    return _load_state(Path(path)), None


# -- discovery-log のヒット表の読み取り -----------------------------------------

def _log_symbol_base(cell: str) -> str:
    s = _strip_code(cell)
    return _parse_entry(s)[0]


def _parse_log_hits(text: str, repo_path: str) -> list:
    """discovery-log.md の各 `## Wave N` のヒット表を読む（行ID・波・コマンドID・検索シンボル〔素名 `symbol` とエントリ文字列 `entry`〕・
    ファイル・行・含む関数・伝播種別・確信度・同一性・派生元）。書式の異なる表・他の節は読まない。
    同一性は「同一性」列が `resolved` の行だけ `resolved`、それ以外（列が無い旧形式・偽陽性の `—` を含む）は `name-only`。"""
    rows = []
    wave = None
    header = None
    idx = {}
    for line in text.split("\n"):
        m = re.match(r"^## Wave (\d+)\s*$", line)
        if m:
            wave, header = int(m.group(1)), None
            continue
        if line.startswith("## "):
            wave, header = None, None
            continue
        if wave is None:
            continue
        s = line.strip()
        if not s.startswith("|"):
            if s:
                header = None
            continue
        cells = _split_row(s)
        if cells and cells[0] == "行ID" and "ファイル" in cells and "派生元" in cells:
            header = cells
            idx = {"sym": cells.index("検索シンボル") if "検索シンボル" in cells else None,
                   "cmd": cells.index("コマンドID") if "コマンドID" in cells else None,
                   "file": cells.index("ファイル"), "line": cells.index("行") if "行" in cells else None,
                   "func": next((i for i, c in enumerate(cells) if c.startswith("含む関数")), None),
                   "label": cells.index("伝播種別") if "伝播種別" in cells else None,
                   "conf": cells.index("確信度") if "確信度" in cells else None,
                   "ident": cells.index("同一性") if "同一性" in cells else None,
                   "origin": cells.index("派生元")}
            continue
        if header is None or _is_sep_row(s) or len(cells) != len(header):
            continue

        def _cell(key):
            i = idx.get(key)
            return cells[i] if i is not None else ""

        func = _strip_code(_cell("func"))
        try:
            line_no = int(_cell("line"))
        except ValueError:
            line_no = 0
        rows.append({
            "line_id": cells[0], "wave": wave, "command_id": _cell("cmd"), "symbol": _log_symbol_base(_cell("sym")),
            "entry": _strip_code(_cell("sym")),
            "file": _norm_path(_cell("file"), repo_path), "line": line_no,
            "func": "" if func in ("", "-", "—") else func,
            "label": _cell("label"), "confidence": _cell("conf"),
            "identity": LV.IDENTITY_RESOLVED if _cell("ident") == LV.IDENTITY_RESOLVED else LV.IDENTITY_NAME_ONLY,
            "origins": [o.strip() for o in _cell("origin").split(",") if o.strip()],
        })
    return rows


def _load_class_ranges(waves_dir: Path, waves: set) -> dict:
    """work/waves/wave-{N}-class.json の enclosing_range を {行ID: [開始行, 終了行]} で返す（無ければ空）。"""
    ranges = {}
    for w in sorted(waves):
        p = waves_dir / f"wave-{w}-class.json"
        if not p.is_file():
            continue
        try:
            entries = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(entries, dict):
            entries = entries.get("classification", [])
        for e in entries if isinstance(entries, list) else []:
            rng = e.get("enclosing_range") if isinstance(e, dict) else None
            if isinstance(rng, list) and len(rng) == 2 and all(isinstance(n, int) for n in rng):
                ranges[e.get("line_id")] = rng
    return ranges


def _load_hit_field(waves_dir: Path, waves: set, key: str) -> dict:
    """work/waves/wave-{N}-class.json の文字列の欄 key（enclosing_class・defines）を {行ID: 値} で返す（空・無いものは含めない）。"""
    values = {}
    for w in sorted(waves):
        p = waves_dir / f"wave-{w}-class.json"
        if not p.is_file():
            continue
        try:
            entries = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(entries, dict):
            entries = entries.get("classification", [])
        for e in entries if isinstance(entries, list) else []:
            v = e.get(key) if isinstance(e, dict) else None
            if isinstance(v, str) and v:
                values[e.get("line_id")] = v
    return values


def _hit_path(row: dict, by_id: dict) -> str:
    """シードからこのヒットまでの経路（`seed(X) → 経由シンボル… → 第N波`）。最初の派生元だけをたどる。"""
    parts, cur, label, seen = [], row, None, set()
    while True:
        if cur["line_id"] in seen:
            break
        seen.add(cur["line_id"])
        origin = cur["origins"][0] if cur["origins"] else ""
        if origin.startswith(("seed(", "seed-global(")):
            label = origin
            break
        parent = by_id.get(origin)
        parts.insert(0, cur["symbol"])
        if parent is None:
            label = origin or LV.ORIGIN_UNKNOWN
            break
        cur = parent
    return " → ".join([label or LV.ORIGIN_UNKNOWN] + parts + [f"第{row['wave']}波"])


def _is_none_label(label: str) -> bool:
    return label == "false-positive"


def _aggregate_functions(rows: list, ranges: dict, module_of: dict, hit_classes: dict, hit_defines: dict, seeds: set) -> list:
    """ヒット行を (ファイル, 関数) ごとにまとめる。偽陽性の行は含めない。`classes` は関数の属するクラス（分かるものだけ）。
    第0波の、関数の外にあるシードの定義は、関数とは別に (ファイル, シンボル) ごとの要素にし、`defines` に種類を入れる。"""
    by_id = {r["line_id"]: r for r in rows}
    funcs = {}
    for r in rows:
        if r["file"] not in module_of or _is_none_label(r["label"]):
            continue
        defines = hit_defines.get(r["line_id"], "") if r["wave"] == 0 and not r["func"] and r["symbol"] in seeds else ""
        name = r["symbol"] if defines else r["func"]
        key = (r["file"], name, bool(defines))
        f = funcs.get(key)
        if f is None:
            f = funcs[key] = {"file": r["file"], "name": name, "defines": defines, "range": None, "lines": set(), "waves": set(),
                              "labels": [], "hit_count": 0, "seed_def": False, "classes": set(), "_best": None}
        f["lines"].add(r["line"])
        f["waves"].add(r["wave"])
        if r["label"] and r["label"] not in f["labels"]:
            f["labels"].append(r["label"])
        f["hit_count"] += 1
        if r["wave"] == 0 and "self-def" in r["label"]:
            f["seed_def"] = True   # 第0波のシード自身の定義（変更対象）
        if r["func"] and hit_classes.get(r["line_id"]):
            f["classes"].add(hit_classes[r["line_id"]])
        rng = ranges.get(r["line_id"])
        if rng and r["func"] and (f["range"] is None or rng[1] - rng[0] > f["range"][1] - f["range"][0]):
            f["range"] = list(rng)
        if f["_best"] is None or r["wave"] < f["_best"]["wave"]:
            f["_best"] = r
    out = []
    for f in funcs.values():
        best = f.pop("_best")
        f["min_wave"] = min(f["waves"])
        f["waves"] = sorted(f["waves"])
        f["lines"] = sorted(f["lines"])
        f["classes"] = sorted(f["classes"])
        f["path"] = _hit_path(best, by_id)
        f["origin"] = best["origins"][0] if best["origins"] else LV.ORIGIN_UNKNOWN
        out.append(f)
    return sorted(out, key=lambda x: (x["file"], x["range"][0] if x["range"] else (x["lines"][0] if x["lines"] else 0),
                                      x["name"]))


# -- ripple-summary -------------------------------------------------------------

def _truncation_summary(truncated: list) -> list:
    """打ち切り記録の理由別の件数と、ヒット数の多い順の主なシンボル。[(理由, 件数の表記, [シンボル(ヒット数)])]"""
    by_reason = {}
    for t in truncated:
        by_reason.setdefault(t.get("reason") or "", []).append(t)
    rows = []
    for reason in sorted(by_reason):
        items = by_reason[reason]
        n_sym = len({t.get("symbol") for t in items})
        count = str(n_sym) if n_sym == len(items) else f"{n_sym}（記録 {len(items)} 件）"
        top = sorted(items, key=lambda t: -(t.get("hits") or 0))[:5]
        rows.append((reason, count, [f"`{t.get('symbol')}`" + (f"（{t['hits']}）" if t.get("hits") is not None else "")
                                     for t in top]))
    return rows


def _unsupported_pattern_rows(log_text: str) -> list:
    """discovery-log の「## grep未対応パターン」の表のデータ行（例の行〔`（例）` で始まる〕は除く）。"""
    lines = log_text.split("\n")
    rng = _md_section_range(lines, GREP_UNSUPPORTED_HEADING)
    if rng is None:
        return []
    _h, rows = _md_table_in(lines, *rng)
    return [cells for _i, cells in rows if cells and not cells[0].startswith("（例）")]


def _identity_label(identity: str) -> str:
    return "resolved" if identity == LV.IDENTITY_RESOLVED else "name-only（名前の一致のみ）"


def _fmt_wave_range(waves: list) -> str:
    return "—" if not waves else (str(waves[0]) if waves[0] == waves[-1] else f"{waves[0]}〜{waves[-1]}")


def _seed_direct_cell(count: int, gap: int, reviewed: int = 0) -> str:
    """シードの直接参照の数。資料の無いファイルの数（⚠️）と、追加下調べで関係なしと判断した数を添える（0 なら書かない）。"""
    if not count:
        return "—"
    notes = [text for n, text in ((gap, f"⚠️{gap}"), (reviewed, f"関係なしと判断 {reviewed}")) if n]
    return f"{count}（{'・'.join(notes)}）" if notes else str(count)


def _summary_row(m: dict) -> list:
    """SPO §5.0・ripple-summary.md の機能（モジュール）の1行。"""
    return [m["name"], m["confirmed_count"], m["name_only_count"], m["min_wave"],
            _seed_direct_cell(m["seed_direct_count"], m["prelim_gap_count"], m.get("gap_reviewed_count", 0)),
            "あり" if m["documented"] else "なし", m["path"]]


def _summary_order(mods: list) -> list:
    """§5.0 の並び: 最も浅い到達波 → （確定ファイル数 − 名前の一致のみ）の多い順 → 確定ファイル数の多い順 → 名前。"""
    return sorted(mods, key=lambda m: (m["min_wave"], -(m["confirmed_count"] - m["name_only_count"]),
                                       -m["confirmed_count"], m["name"]))


def _overflow_row(text: str, width: int) -> list:
    return [text] + ["—"] * (width - 1)


def cmd_ripple_summary(args) -> None:
    """波紋調査の結果の要約。機能（モジュール）単位の集計を、人向けの全量（--out。上限なし。LLM には渡さない）と
    スクリプト向けの JSON（--json。assemble-spo が SPO §5.0・§5.1・§5.2・§5.5・§9 とモジュール資料の
    「波紋調査の結果」を書く入力）に書く。どのモジュールにも属さない確定ファイルがあれば exit 1。
    `--path` は調査1つ、`--repo-dir` は採用した調査の合算（全量に「届いた調査」列を加える。採用した調査が0件なら
    全量は「採用した波紋調査なし」、JSON は `modules: []`）。"""
    data, merged = _state_or_adopted(args, need_log=True)
    repo_path = data.get("repo_path") or ""
    if merged is None:
        state_path = Path(args.path)
        log_path = Path(args.discovery_log)
        if not log_path.is_file():
            _err(f"discovery-log.md が見つかりません: {log_path}")
        log_text = log_path.read_text(encoding="utf-8")
        rows = _parse_log_hits(log_text, repo_path)
        waves_dir = Path(args.waves_dir) if args.waves_dir else state_path.parent / "waves"
        ranges = _load_class_ranges(waves_dir, {r["wave"] for r in rows})
        hit_classes, hit_defines = (_load_hit_field(waves_dir, {r["wave"] for r in rows}, k) for k in ("enclosing_class", "defines"))
        unsupported = _unsupported_pattern_rows(log_text)
    else:
        rows, ranges, unsupported = merged["rows"], merged["ranges"], merged["unsupported"]
        hit_classes, hit_defines = merged["hit_classes"], merged["hit_defines"]
    ledger, pairs, targets, ledger_files = _doc_plan(data, args.ledger, args.module_assignments)
    bad = [t["file"] for t in targets if not t["module"]]
    if bad:
        _err("どのモジュールにも属さない確定ファイルがあります（doc-targets --auto-assign を先に実行してください）: "
             + ", ".join(bad[:10]) + (f" ほか{len(bad) - 10}件" if len(bad) > 10 else ""))
    reviewed = _parse_gap_reviewed(args.gap_reviewed, repo_path)
    taken, over = _seed_direct_gap(data, ledger, reviewed, args.max_files)
    gap_reason = {**{f: GAP_NOT_WRITTEN for f in taken}, **{f: GAP_OVER_LIMIT for f in over}}
    seed_direct = {_norm_path(f, repo_path) for f in (data.get("seed_direct_files") or [])}
    # 判断の後に依頼調査で資料ができたファイルは数えない
    gap_reviewed = {r["file"] for r in reviewed} - ledger_files
    hm = _confirmed_files(data)
    module_of = {}
    for f in hm:
        name, _d = _longest_module(f, pairs)
        if name:
            module_of[f] = name

    seeds = {o[5:-1] for r in rows for o in r["origins"] if o.startswith("seed(") and o.endswith(")")}
    seeds |= {_parse_entry(e)[0] for e in data.get("seed_globals_also_seed") or []}
    funcs = _aggregate_functions(rows, ranges, module_of, hit_classes, hit_defines, seeds)
    ledger_modules = {e["module"] for e in ledger}
    prelim_modules = {e["module"] for e in ledger if e["phase"] == LEDGER_PHASE_PRELIM}

    by_file = {}
    for fn in funcs:
        by_file.setdefault(fn["file"], []).append(fn)
    mods = {name: {"name": name, "dir": d, "files": [], "functions": []} for name, d in pairs.items()}
    confirmed_info = {_norm_path(k, repo_path): v for k, v in (data.get("confirmed_files") or {}).items()}
    for f in sorted(module_of):
        info = confirmed_info.get(f) or {}
        fns = sorted(by_file.get(f, []), key=lambda x: (x["min_wave"], -x["hit_count"], x["name"]))
        mods[module_of[f]]["files"].append({
            "file": f, "wave": info.get("wave", 0), "confidence": hm[f],
            "identity": info.get("identity") or LV.IDENTITY_NAME_ONLY,
            "documented": f in ledger_files, "seed_direct": f in seed_direct,
            "functions": list(dict.fromkeys(fn["name"] or NO_FUNCTION_LABEL for fn in fns)),
            "path": fns[0]["path"] if fns else "—",
            **({"runs": list(info.get("runs") or [])} if merged is not None else {})})
    for fn in funcs:
        mods[module_of[fn["file"]]]["functions"].append(fn)
    mods = {n: m for n, m in mods.items() if m["files"]}
    for m in mods.values():
        waves = sorted({fe["wave"] for fe in m["files"]})
        m["min_wave"], m["max_wave"] = waves[0], waves[-1]
        m["direct"] = any(fe["wave"] == 0 for fe in m["files"])
        m["confirmed_count"] = len(m["files"])
        m["name_only_count"] = sum(1 for fe in m["files"] if fe["identity"] != LV.IDENTITY_RESOLVED)
        m["prelim"] = m["name"] in prelim_modules
        m["documented"] = m["name"] in ledger_modules
        m["hit_count"] = sum(fn["hit_count"] for fn in m["functions"])
        m["seed_direct_count"] = sum(1 for fe in m["files"] if fe["seed_direct"])
        m["prelim_gap_count"] = sum(1 for fe in m["files"] if fe["file"] in gap_reason)
        m["gap_reviewed_count"] = sum(1 for fe in m["files"] if fe["seed_direct"] and fe["file"] in gap_reviewed)
        reps = sorted(m["functions"], key=lambda x: (x["min_wave"], -x["hit_count"], x["file"]))
        m["path"] = reps[0]["path"] if reps else "—"
    order = _summary_order(list(mods.values()))
    for k, m in enumerate(order):
        m["in_summary"] = k < SUMMARY_MAX_ROWS

    gap_files = [{"file": f, "reason": gap_reason[f], "module": module_of.get(f, "")} for f in [*taken, *over]]
    direct_modules = sorted(m["name"] for m in mods.values() if m["direct"])

    # 人向けの全量（上限なし）
    adopted_runs = [i["run"] for i in merged["runs"]] if merged is not None else None
    out = [f"# 波紋調査の結果（全量） — {data.get('cr', '')} / {data.get('repo', '')}", "",
           "> 人向けの全量（上限なし）。LLM には渡さない。SPO §5.0 はこの表の上位 "
           f"{SUMMARY_MAX_ROWS} 行の要約。件数はスクリプトが数えた値。", RIPPLE_TRACE_NOTE]
    if adopted_runs is not None:
        out.append(f"> 採用した調査: {', '.join(adopted_runs)}（最も浅い到達波・発見波は、調査ごとの波の最小）。"
                   if adopted_runs else "> 採用した波紋調査なし。")
    out += ["", "## 1. 機能（モジュール）の一覧", ""]
    out += _table_lines(SUMMARY_COLUMNS, [_summary_row(m) for m in order]) if order else ["なし"]
    out += ["", "## 2. 調査の打ち切り", ""]
    summ = _truncation_summary(data.get("truncated") or [])
    if summ:
        out += _table_lines(["理由", "シンボル数", "主なシンボル（ヒットの多い順）"],
                            [[r, c, ", ".join(top)] for r, c, top in summ])
    else:
        out.append("なし")
    out += ["", "## 3. 下調べに無いシードの直接参照", ""]
    if gap_files:
        out += _table_lines(["ファイル", "モジュール", "状態"], [[
            g["file"], g["module"] or "—",
            "上限超過（追加下調べの累計の上限 `SPECOUT_MAX_AFFECTED_FILES` を超えたため追加下調べしない）"
            if g["reason"] == GAP_OVER_LIMIT else "資料なし（追加下調べで書けなかった、または未実施）"] for g in gap_files])
    else:
        out.append("なし")
    out += ["", "### 追加下調べが関係なしと判断したファイル", ""]
    out += (_table_lines(["ファイル", "理由"], [
        [r["file"], r["reason"] + ("（依頼調査で資料あり）" if r["file"] in ledger_files else "")] for r in reviewed])
        if reviewed else ["なし"])
    out += ["", "## 4. grep 未対応パターン", ""]
    out += (_table_lines(["パターン種別", "根拠（CRS/コードより）", "確認状況"], unsupported) if unsupported else ["なし"])
    out += ["", "## 5. モジュールごとのファイル一覧"]
    for m in order:
        out += ["", f"### {m['name']}（{m['dir']}）", ""]
        files = sorted(m["files"], key=lambda fe: (fe["wave"], 0 if fe["identity"] == LV.IDENTITY_RESOLVED else 1,
                                                   fe["file"]))
        cols = ["ファイル", "主な関数", "発見波", "同一性", "シードの直接参照", "資料にした", "影響の経路の代表"]
        out += _table_lines(cols + (["届いた調査"] if merged is not None else []), [[
            fe["file"], ", ".join(fe["functions"][:3]) or "—", fe["wave"], _identity_label(fe["identity"]),
            "●" if fe["seed_direct"] else "—", "あり" if fe["documented"] else "—", fe["path"],
            *([", ".join(fe.get("runs") or []) or "—"] if merged is not None else [])] for fe in files])
    _write_text(Path(args.out), "\n".join(out).rstrip("\n") + "\n")

    summary = {
        "cr": data.get("cr", ""), "repo": data.get("repo", ""), "seeds": sorted(seeds),
        "seed_direct_file_count": len(seed_direct), "confirmed_file_count": len(hm),
        "direct_modules": direct_modules, "prelim_gap_files": gap_files, "gap_reviewed_files": reviewed,
        "modules": [m for m in sorted(mods.values(), key=lambda m: m["name"])],
    }
    if merged is not None:
        summary["adopted_runs"] = adopted_runs
    _write_text(Path(args.json), json.dumps(summary, ensure_ascii=False, indent=1, default=list) + "\n")
    print(json.dumps({
        "ok": True, "seed_direct_file_count": len(seed_direct), "confirmed_file_count": len(hm),
        "module_count": len(mods), "summary_rows": min(len(mods), SUMMARY_MAX_ROWS), "direct_modules": direct_modules,
        "prelim_gap_files": gap_files, "out": str(args.out), "json": str(args.json),
    }, ensure_ascii=False))


def cmd_ripple_digest(args) -> None:
    """調査1つの LLM 向けの要約（上限つき。方式検討エージェントが読む）。冒頭の表に名前・由来・理由・シード・確定ファイル数・
    波数・予算・打ち切りと「資料」列の時点、続けて SPO §5.0 と同じ列・並び・上限の機能（モジュール）一覧を書く。"""
    data = _load_state(Path(args.path))
    summary_path = Path(args.summary_json)
    if not summary_path.is_file():
        _err(f"ripple-summary の JSON が見つかりません（ripple-summary を先に実行してください）: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    runs_path = Path(args.runs)
    reg = _load_runs(runs_path.parent.parent) if runs_path.is_file() else {"runs": []}
    row = _find_run(reg, args.run) or {"run": args.run}
    adopted = row.get("adopted") is True
    mods = summary.get("modules") or []
    info = {"run": args.run, "origin": row.get("origin"), "approach": row.get("approach"),
            "seeds": row.get("seeds") or summary.get("seeds") or [],
            "last_completed_wave": data.get("last_completed_wave", -1), "max_wave_depth": data.get("max_wave_depth", "—"),
            "wave_hit_budget": int(data.get("wave_hit_budget") or 0), "llm_hit_budget": int(data.get("llm_hit_budget") or 0),
            "truncated": data.get("truncated") or []}
    run_row = _run_row(info)
    asof = args.ledger_asof
    if not asof and args.ledger and Path(args.ledger).is_file():
        asof = datetime.datetime.fromtimestamp(Path(args.ledger).stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    confirmed = summary.get("confirmed_file_count", len(data.get("confirmed_files") or {}))
    name_only = sum(m.get("name_only_count", 0) for m in mods)
    documented = {m["name"] for m in mods if m.get("documented")}
    out = [f"# 波紋調査の要約 — {args.run} / {data.get('repo', '')}",
           "<!-- 書き手: スクリプト（specout_bfs.py ripple-digest）。編集しない -->",
           f"> 採用: {'あり（SPO に反映済み）' if adopted else 'なし（SPO に入っていない）'}。"
           "全量は同じディレクトリの `ripple-summary.md`（人向け）。", ""]
    out += _table_lines(["項目", "内容"], [
        ["名前・由来", f"{args.run}・{run_row[1]}"],
        ["理由", _md_cell(row.get("reason")) if row.get("reason") else "—"],
        ["シード", run_row[2]],
        ["確定ファイル数", f"{confirmed}（うち名前の一致のみ {name_only}）"],
        ["実行した波数／波数上限", run_row[3]],
        ["1波の予算／LLM 分類の上限", run_row[4]],
        ["打ち切ったシンボル数（理由別）", run_row[5]],
        ["「資料」列の時点", f"{asof or '—'}（台帳の更新日時）"]])
    out += ["", "## 影響する機能（モジュール）一覧", ""]
    rows = _summary50_rows(mods, documented)
    out += _table_lines(SUMMARY_COLUMNS, rows) if rows else ["なし"]
    out += ["", "> 「資料」は SPO のモジュール資料の有無。⚠️ はシードが直接参照するのに資料の無いファイルの数。"
            "「関係なしと判断」は、追加下調べで関係なしと判断し、資料を作らなかった直接参照のファイルの数（⚠️ に含まない）。",
            MIN_WAVE_NOTE.replace("採用した調査ごとの波", "この調査の波")]
    _write_text(Path(args.out), "\n".join(out) + "\n")
    print(json.dumps({"ok": True, "out": str(args.out), "adopted": adopted, "module_count": len(mods),
                      "summary_rows": min(len(mods), SUMMARY_MAX_ROWS)}, ensure_ascii=False))


# -- ripple-trace ----------------------------------------------------------------
# 伝播グラフ（モジュール単位。ripple-graph.md）と関数単位の階層表（ripple-tree.md）。どちらも人向けで LLM には渡さない。
# discovery-log のヒット表を唯一の情報源とし、モジュールの割り当ては ripple-summary.json から取る。

# Mermaid で描くモジュール・辺の上限（Mermaid の maxEdges の既定 500 より小さくする）。全量は ripple-graph.md の §2 の表。
RIPPLE_GRAPH_MAX_MODULES = 60
RIPPLE_GRAPH_MAX_EDGES = 400
RIPPLE_TRACE_NOTE = "> モジュール間の伝播は `ripple-graph.md`、関数単位の経路は `ripple-tree.md`（SPO の仕上げの最後に作る）。"
RIPPLE_TREE_COLUMNS = ["階層", "関数", "ファイル:行", "モジュール", "届いたシンボル", "伝播種別", "同一性", "波", "行ID",
                       "他の派生元"]
RIPPLE_EDGE_COLUMNS = ["送り元", "送り先", "関数の組の数", "うち resolved", "うち name-only"]
RIPPLE_ROWLESS_COLUMNS = ["ファイル", "モジュール", "発見波", "同一性"]
RIPPLE_OTHER_ORIGINS_SHOWN = 3
# 階層表の「関数」列の罫線（自分の印・祖先ごとの印）。GFM の表はセルの先頭の半角空白を取り除くため、字下げは全角空白で行う。
TREE_GUIDE_MID, TREE_GUIDE_LAST = "├ ", "└ "
TREE_GUIDE_PIPE, TREE_GUIDE_BLANK = "│ ", "\u3000"
RIPPLE_GRAPH_CLASSDEFS = ("    classDef doc fill:#5b8fd1,stroke:#2f5d8a,color:#ffffff",
                          "    classDef nodoc fill:#8f99a3,stroke:#56616b,color:#ffffff",
                          "    classDef wave0 stroke-width:3px")


def _no_identity_note(engine: str) -> str:
    return (f"> ⚠️ resolved の行が1行も無い（判定エンジン: {engine}）。原因の候補: 規則判定・LLM 分類のヒットだけ（同一性を付けない）／"
            "スライス判定でも名前の解決で同じ定義と確かめられなかった／「同一性」列の無い旧形式のログ。"
            "すべての辺が点線・name-only になり、線種では誤った到達を見分けられない")


def _root_order(label: str) -> tuple:
    """起点の並び: seed(…) 名前の順 → seed-global(…) 名前の順 → unknown-origin。"""
    if label.startswith("seed("):
        return (0, label)
    if label.startswith("seed-global("):
        return (1, label)
    return (2, label)


def _is_root_origin(origin: str) -> bool:
    return origin == LV.ORIGIN_UNKNOWN or (origin.startswith(("seed(", "seed-global(")) and origin.endswith(")"))


def _pair_identity(sender, row: dict) -> str:
    """行の組（派生元の行 → 受け手の行）の同一性。派生元が起点（sender が None）なら受け手の行の同一性。"""
    if sender is None:
        return row["identity"]
    if sender["identity"] == LV.IDENTITY_RESOLVED and row["identity"] == LV.IDENTITY_RESOLVED:
        return LV.IDENTITY_RESOLVED
    return LV.IDENTITY_NAME_ONLY


def _entry_display(entry: str) -> str:
    """届いたシンボルの表示。`[FILE:…]`・`[CLASS:…]` はそのまま、スコープを限った引数のエントリは「（引数・スコープ）」と書く
    （確信度の語を出力に書かない。xddp_review_brief.py が確信度マーカーとして数えるため）。"""
    m = MEDIUM_RE.match(entry)
    if m:
        return f"`{m.group('symbol')}`（引数・`{m.group('scope')}`）"
    return f"`{entry}`" if entry else "—"


def _mermaid_text(s: str) -> str:
    """Mermaid のラベルのエスケープ（エンティティ表記。`#` を最初に置き換える）。"""
    for a, b in (("#", "#35;"), ('"', "#quot;"), ("<", "#lt;"), (">", "#gt;"), ("&", "#amp;")):
        s = s.replace(a, b)
    return s


def _ripple_trace_data(rows: list, file_mod: dict) -> dict:
    """discovery-log の行（偽陽性を除く）から、ノード（ファイル, 関数）・階層表の親・他の派生元・辺を組み立てる。"""
    by_id = {r["line_id"]: r for r in rows}
    nodes = {}
    for r in rows:
        key = (r["file"], r["func"])
        n = nodes.get(key)
        if n is None:
            n = nodes[key] = {"key": key, "rows": [], "rep": r}
        n["rows"].append(r)
        if r["wave"] < n["rep"]["wave"]:
            n["rep"] = r   # 波が最も小さく、同じ波ではログの出現順で先の行（_aggregate_functions と同じ）
    unresolved = 0

    def _ref(origin: str):
        """派生元の要素 → (参照, 送り手の行)。参照は ("n", ノードのキー) か ("r", 起点の文字列)。"""
        nonlocal unresolved
        sender = by_id.get(origin)
        if sender is not None:
            return ("n", (sender["file"], sender["func"])), sender
        if _is_root_origin(origin):
            return ("r", origin), None
        unresolved += 1   # ログに無い行ID（偽陽性の行を指すものを含む）
        return ("r", LV.ORIGIN_UNKNOWN), None

    pair_ident = {}   # (送り手の参照, 受け手のノードのキー) → 同一性（行の組の1つでも resolved なら resolved）
    for n in nodes.values():
        refs = []
        for r in n["rows"]:
            for i, origin in enumerate(r["origins"] or [LV.ORIGIN_UNKNOWN]):
                ref, sender = _ref(origin)
                ident = _pair_identity(sender, r)
                if r is n["rep"] and i == 0:   # 階層表の親は代表行の最初の派生元
                    n["parent"], n["tree_identity"] = ref, ident
                if ref not in refs:
                    refs.append(ref)
                k = (ref, n["key"])
                if pair_ident.get(k) != LV.IDENTITY_RESOLVED:
                    pair_ident[k] = ident
        n["refs"] = refs

    # 親子の循環の防止（親の代表行の波は子の代表行の波より小さいため起きない。起きたら起点の直下に置く）
    cycle_guard = 0
    color = {}
    for start in sorted(nodes):
        path, cur = [], start
        while cur is not None and cur not in color:
            color[cur] = 1
            path.append(cur)
            parent = nodes[cur]["parent"]
            if parent[0] != "n":
                break
            if color.get(parent[1]) == 1:
                nodes[cur]["parent"] = ("r", LV.ORIGIN_UNKNOWN)
                nodes[cur]["tree_identity"] = nodes[cur]["rep"]["identity"]
                cycle_guard += 1
                break
            cur = parent[1]
        for k in path:
            color[k] = 2

    for n in nodes.values():
        n["others"] = [ref for ref in n["refs"] if ref != n["parent"] and ref != ("n", n["key"])]
        lines = {r["line"] for r in n["rows"]}
        n["extra_lines"] = len(lines - {n["rep"]["line"]})
        n["module"] = file_mod[n["key"][0]]
    return {"nodes": nodes, "pair_ident": pair_ident, "unresolved": unresolved, "cycle_guard": cycle_guard}


def _ripple_tree_text(trace: dict, rows_by_file: dict, summary: dict, identity_available: bool, engine: str) -> tuple:
    """ripple-tree.md の本文と、描いたノードの数・経路の行が無い確定ファイルの数。"""
    nodes = trace["nodes"]
    children = {}
    for n in nodes.values():
        children.setdefault(n["parent"], []).append(n)

    def _child_key(n):
        return (n["rep"]["wave"], 0 if n["tree_identity"] == LV.IDENTITY_RESOLVED else 1, n["key"][0], n["key"][1])

    roots = sorted((ref[1] for ref in children if ref[0] == "r"), key=_root_order)
    # 1回目: 番号・罫線と出力の順（他の派生元の参照は後ろのノードも指すため、先に振る）。
    # 罫線は節の直下には付けず、その子から「祖先ごとの印 + 自分の印（兄弟の最後なら └─）」を付ける。
    order, number, section_of, guide = [], {}, {}, {}
    for root in roots:
        stack = [(n, str(i + 1), "", "") for i, n in enumerate(sorted(children[("r", root)], key=_child_key))][::-1]
        while stack:
            n, num, own, anc = stack.pop()
            number[n["key"]], section_of[n["key"]], guide[n["key"]] = num, root, own
            order.append((root, n))
            kids = sorted(children.get(("n", n["key"]), []), key=_child_key)
            items = []
            for i, c in enumerate(kids):
                last = i == len(kids) - 1
                items.append((c, f"{num}.{i + 1}", anc + (TREE_GUIDE_LAST if last else TREE_GUIDE_MID),
                              anc + (TREE_GUIDE_BLANK if last else TREE_GUIDE_PIPE)))
            stack.extend(items[::-1])
    pos = {n["key"]: i for i, (_r, n) in enumerate(order)}

    def _ref_text(ref, root):
        if ref[0] == "r":
            return f"`{ref[1]}`"
        sec = section_of[ref[1]]
        return number[ref[1]] if sec == root else f"`{sec}`: {number[ref[1]]}"

    def _others(n, root):
        refs = sorted(n["others"], key=lambda ref: (0,) + _root_order(ref[1]) if ref[0] == "r" else (1, pos[ref[1]]))
        if not refs:
            return "—"
        shown = "、".join(_ref_text(ref, root) for ref in refs[:RIPPLE_OTHER_ORIGINS_SHOWN])
        rest = len(refs) - RIPPLE_OTHER_ORIGINS_SHOWN
        return f"{len(refs)}（{shown}" + (f"…ほか {rest}" if rest > 0 else "") + "）"

    out = [f"# 波紋調査の経路（関数単位の階層表） — {summary.get('cr', '')} / {summary.get('repo', '')}", "",
           "> 人向け（LLM には渡さない）。`specout_bfs.py ripple-trace` が作る。手で直さない（再実行で上書きされる）。",
           "> 各関数（ファイル, 関数）を1回だけ、最初に届いた経路（最も浅い波の行の最初の派生元）の下に置く。"
           "ほかの経路は「他の派生元」列にある。",
           "> 行ID は discovery-log.md のヒット表の行ID。「同一性」は親から届いた辺の同一性"
           "（自分の行の最初の派生元の行と自分の行がともに resolved なら resolved）。",
           "> 「関数」列の罫線（├ └ │）は親子と兄弟を表す（「階層」列の番号と同じ関係）。", ""]
    if not identity_available:
        out += [_no_identity_note(engine), ""]
    out += ["## 1. 起点ごとの経路"]
    if not roots:
        out += ["", "なし"]
    current = None
    for root, n in order:
        if root != current:
            current = root
            out += ["", f"### {root}", "", "| " + " | ".join(RIPPLE_TREE_COLUMNS) + " |",
                    "|" + "---|" * len(RIPPLE_TREE_COLUMNS)]
        rep = n["rep"]
        loc = f"`{rep['file']}:{rep['line']}`" + (f"（ほか {n['extra_lines']} 行）" if n["extra_lines"] else "")
        func = f"`{rep['func']}`" if rep["func"] else NO_FUNCTION_LABEL
        out.append(_md_row([number[n["key"]], guide[n["key"]] + func, loc,
                            n["module"], _entry_display(rep["entry"]), rep["label"] or "—", n["tree_identity"],
                            rep["wave"], rep["line_id"], _others(n, root)]))
    rowless = sorted(((fe, m["name"]) for m in summary.get("modules") or [] for fe in m.get("files") or []
                      if fe["file"] not in rows_by_file), key=lambda x: (x[0].get("wave", 0), x[0]["file"]))
    out += ["", "## 2. 経路の行が無い確定ファイル", ""]
    if rowless:
        out += _table_lines(RIPPLE_ROWLESS_COLUMNS, [[f"`{fe['file']}`", name, fe.get("wave", 0),
                                                      fe.get("identity") or LV.IDENTITY_NAME_ONLY]
                                                     for fe, name in rowless])
    else:
        out.append("なし")
    return "\n".join(out).rstrip("\n") + "\n", len(order), len(rowless)


def _module_trace_waves(summary: dict, rows_by_file: dict) -> dict:
    """モジュール → (ファイルごとの波の最小, 確定の波から来たか)。ファイルの波は行の最小の波と state の確定の波の小さい方。"""
    out = {}
    for m in summary.get("modules") or []:
        row_waves, waves = [], []
        for fe in m.get("files") or []:
            state_wave = fe.get("wave", 0)
            rw = rows_by_file.get(fe["file"])
            if rw is not None:
                row_waves.append(rw)
                waves.append(min(rw, state_wave))
            else:
                waves.append(state_wave)
        w = min(waves) if waves else m.get("min_wave", 0)
        out[m["name"]] = (w, not row_waves or w < min(row_waves))
    return out


def _ripple_graph_text(trace: dict, summary: dict, mod_waves: dict, identity_available: bool, engine: str) -> tuple:
    """ripple-graph.md の本文と stdout の件数。"""
    nodes = trace["nodes"]
    modules = {m["name"]: m for m in summary.get("modules") or []}
    # モジュールの組ごとの関数の組の数と内訳
    pairs = {}
    for (ref, dst), ident in trace["pair_ident"].items():
        src = ("r", ref[1]) if ref[0] == "r" else ("m", nodes[ref[1]]["module"])
        p = pairs.setdefault((src, ("m", nodes[dst]["module"])), [0, 0])
        p[0 if ident == LV.IDENTITY_RESOLVED else 1] += 1
    roots = sorted({src[1] for src, _d in pairs if src[0] == "r"}, key=_root_order)
    mod_order = sorted(modules, key=lambda name: (mod_waves[name][0], name))
    ids = {("r", r): f"S{i + 1}" for i, r in enumerate(roots)}
    ids.update({("m", name): f"M{i + 1}" for i, name in enumerate(mod_order)})

    def _src_key(src):
        return (0, roots.index(src[1])) if src[0] == "r" else (1, mod_waves[src[1]][0])

    table = sorted(pairs.items(), key=lambda kv: (_src_key(kv[0][0]), -sum(kv[1]), kv[0][0][1], kv[0][1][1]))

    drawn_mods = mod_order
    notes = []
    if len(modules) > RIPPLE_GRAPH_MAX_MODULES:
        drawn_mods = sorted(modules, key=lambda name: (0 if mod_waves[name][0] == 0 else 1, mod_waves[name][0],
                                                       -modules[name].get("confirmed_count", 0), name))
        drawn_mods = [name for name in mod_order if name in set(drawn_mods[:RIPPLE_GRAPH_MAX_MODULES])]
        notes.append(f"> ⚠️ モジュールが {len(modules)} 個あるため、{RIPPLE_GRAPH_MAX_MODULES} 個だけを描いた"
                     "（全モジュールは `ripple-summary.md`、全組は §2）")
    drawn_set = {("m", name) for name in drawn_mods} | {("r", r) for r in roots}
    inter = [kv for kv in table if kv[0][0] != kv[0][1]]
    candidates = [kv for kv in inter if kv[0][0] in drawn_set and kv[0][1] in drawn_set]
    drawn_edges = candidates
    if len(candidates) > RIPPLE_GRAPH_MAX_EDGES:
        top = sorted(candidates, key=lambda kv: (0 if kv[0][0][0] == "r" else 1, -kv[1][0], -sum(kv[1]),
                                                 kv[0][0][1], kv[0][1][1]))[:RIPPLE_GRAPH_MAX_EDGES]
        keep = {kv[0] for kv in top}
        drawn_edges = [kv for kv in candidates if kv[0] in keep]
        notes.append(f"> ⚠️ 辺が {len(candidates)} 本あるため、上位 {RIPPLE_GRAPH_MAX_EDGES} 本だけを描いた（全量は §2）")

    g = ["```mermaid", "flowchart LR"]
    for r in roots:
        g.append(f'    {ids[("r", r)]}(["{_mermaid_text(r)}"])')
    for name in drawn_mods:
        m = modules[name]
        wave, from_state = mod_waves[name]
        label = "<br/>".join([_mermaid_text(name),
                              f"ファイル {m.get('confirmed_count', 0)}（名前の一致のみ {m.get('name_only_count', 0)}）",
                              f"第{wave}波〜" + ("（確定の波）" if from_state else "")
                              + " ・" + ("資料あり" if m.get("documented") else "資料なし")])
        g.append(f'    {ids[("m", name)]}["{label}"]:::' + ("doc" if m.get("documented") else "nodoc"))
    for (src, dst), (res, nam) in drawn_edges:
        arrow = "-->" if res else "-.->"
        g.append(f'    {ids[src]} {arrow}|"resolved {res}・name-only {nam}"| {ids[dst]}')
    g += list(RIPPLE_GRAPH_CLASSDEFS)
    wave0 = [ids[("m", name)] for name in drawn_mods if mod_waves[name][0] == 0]
    if wave0:
        g.append(f"    class {','.join(wave0)} wave0")
    g.append("```")

    out = [f"# 波紋調査の伝播グラフ（モジュール単位） — {summary.get('cr', '')} / {summary.get('repo', '')}", "",
           "> 人向け（LLM には渡さない）。`specout_bfs.py ripple-trace` が discovery-log.md と ripple-summary.json から作る。"
           "手で直さない（再実行で上書きされる）。",
           "> 実線＝名前の解決で同じ定義と確かめた伝播（resolved）を含む／点線＝名前の一致のみ（name-only）。"
           "関数単位の経路は `ripple-tree.md`、ファイルの一覧は `ripple-summary.md`。",
           "> 辺の数は「関数の組」の数（シンボルの送り手の関数 × そのシンボルが届いた関数）で、呼び出しの数ではない。", "",
           "## 1. グラフ", ""]
    if not identity_available:
        out += [_no_identity_note(engine), ""]
    for note in notes:
        out += [note, ""]
    out += g + ["", "## 2. モジュール間の伝播（全量）", ""]
    if table:
        out += _table_lines(RIPPLE_EDGE_COLUMNS, [[src[1], dst[1], res + nam, res, nam]
                                                  for (src, dst), (res, nam) in table])
    else:
        out.append("なし")
    counts = {"module_count": len(modules), "drawn_module_count": len(drawn_mods),
              "omitted_module_count": len(modules) - len(drawn_mods), "module_edge_count": len(table),
              "drawn_edge_count": len(drawn_edges), "omitted_edge_count": len(inter) - len(drawn_edges)}
    return "\n".join(out).rstrip("\n") + "\n", counts


def cmd_ripple_trace(args) -> None:
    """波紋調査の伝播グラフ（--graph-out）と関数単位の階層表（--tree-out）を書く（人向け。LLM には渡さない）。
    discovery-log の行のファイルが ripple-summary.json に無ければ exit 1。失敗時に前回の出力を残さないため、
    入力を読む前に両ファイルを消す。"""
    graph_out, tree_out = Path(args.graph_out), Path(args.tree_out)
    for p in (graph_out, tree_out):
        if p.is_file():
            p.unlink()
    data = _load_state(Path(args.path))
    repo_path = data.get("repo_path") or ""
    engine = data.get("slice_engine") or "—"
    log_path, summary_path = Path(args.discovery_log), Path(args.summary_json)
    if not log_path.is_file():
        _err(f"discovery-log.md が見つかりません: {log_path}")
    if not summary_path.is_file():
        _err(f"ripple-summary の JSON が見つかりません（ripple-summary を先に実行してください）: {summary_path}")
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        file_mod = {fe["file"]: m["name"] for m in summary["modules"] for fe in m["files"]}
    except (ValueError, KeyError, TypeError) as e:
        _err(f"ripple-summary の JSON の書式が不正です: {summary_path}（{e}）")
    rows = [r for r in _parse_log_hits(log_path.read_text(encoding="utf-8"), repo_path)
            if not _is_none_label(r["label"])]
    missing = sorted({r["file"] for r in rows} - set(file_mod))
    if missing:
        _err(f"discovery-log の行のファイルが ripple-summary.json に無い（{len(missing)} 件）: "
             + ", ".join(missing[:10]) + (f" ほか {len(missing) - 10} 件" if len(missing) > 10 else "")
             + "\n原因の候補: discovery-log が ripple-summary.json より新しい（ripple-summary を再実行する）／"
               "state の confirmed_files が discovery-log と食い違っている（import で初期化した state 等。"
               "ripple-summary の再実行では直らないため、discovery-log と state の組み合わせを確かめる）")
    rows_by_file = {}
    for r in rows:
        rows_by_file[r["file"]] = min(r["wave"], rows_by_file.get(r["file"], r["wave"]))
    identity_available = any(r["identity"] == LV.IDENTITY_RESOLVED for r in rows)
    trace = _ripple_trace_data(rows, file_mod)
    tree_text, tree_nodes, rowless = _ripple_tree_text(trace, rows_by_file, summary, identity_available, engine)
    graph_text, counts = _ripple_graph_text(trace, summary, _module_trace_waves(summary, rows_by_file),
                                            identity_available, engine)
    _write_text(tree_out, tree_text)
    _write_text(graph_out, graph_text)
    print(json.dumps({
        "ok": True, **counts, "tree_node_count": tree_nodes, "rowless_file_count": rowless,
        "unresolved_origin_count": trace["unresolved"], "cycle_guard_count": trace["cycle_guard"],
        "identity_available": identity_available, "graph": str(graph_out), "tree": str(tree_out),
    }, ensure_ascii=False))


# -- regression-candidates（工程6 Step A3） ---------------------------------------

REGRESSION_DIGEST_MAX_ROWS = 30      # バッチごとの確認対象の候補の上限（設定キーにしない）
REGRESSION_PATH_MAX_STEPS = 3        # 要約の代表の経路に書く送り手の連鎖の段数
REGRESSION_DIGEST_MAX_LINES = 5      # 要約に書く直接検索のヒット行番号の数
REGRESSION_CANDIDATES_FILE = "regression-candidates.json"
REGRESSION_DIGEST_PREFIX = "regression-digest-"
REGRESSION_UNDETERMINED = "未判定"
REGRESSION_KINDS = ("関数", "データ構造", "変数", "定数", "インタフェース")
REGRESSION_CHANGES = ("追加", "振る舞い", "シグネチャ", "削除")
REGRESSION_CHANGE_ADDED = "追加"
REGRESSION_CHANGE_DELETED = "削除"
REGRESSION_TRACED = "traced"
REGRESSION_HIT_ONLY = "hit-only"
REGRESSION_ABSENT = "absent"
REGRESSION_CLASS_LABELS = {REGRESSION_TRACED: "波紋調査でたどった", REGRESSION_HIT_ONLY: "含む関数としてだけ現れる",
                           REGRESSION_ABSENT: "波紋調査に現れない"}
SELF_DEF_LABELS = ("slice(none=self-def)", "rule(none=self-def)")
ENGINE_SWITCH_RE = re.compile(r"^## 判定エンジンの切り替え（Wave (\d+) から rule）\s*$", re.MULTILINE)


def _split_top_level(s: str) -> int:
    """`<…>`・`(…)` の外にある最後の `::` の位置（無ければ -1）。"""
    depth, last, i = 0, -1, 0
    while i < len(s):
        c = s[i]
        if c in "<(":
            depth += 1
        elif c in ">)":
            depth = max(0, depth - 1)
        elif depth == 0 and s.startswith("::", i):
            last = i
            i += 2
            continue
        i += 1
    return last


def _strip_template_args(s: str) -> str:
    out, depth = [], 0
    for c in s:
        if c == "<":
            depth += 1
        elif c == ">":
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(c)
    return "".join(out).strip()


def regression_name_parts(symbol: str) -> tuple:
    """変更シンボルを、`<…>`・`(…)` の外の最後の `::` で修飾 Q と名前 N に分ける（Q からテンプレート引数を除く）。
    `.` を含むシンボル（グローバル変数のフィールド `root.field`）は分けない。戻り値 (Q または None, N)。"""
    s = symbol.strip()
    if "." in s and ROOT_FIELD_RE.match(s):
        return None, s
    pos = _split_top_level(s)
    if pos < 0:
        return None, s
    q, n = _strip_template_args(s[:pos]), s[pos + 2:].strip()
    return (q if q.strip(":") else None), n


def _qual_parts(q: str) -> list:
    return [p for p in q.lstrip(":").split("::") if p]


def regression_entry_matches(entry: str, q, n: str, elem_file: str) -> bool:
    """検索したエントリと変更シンボル（Q・N・ファイル）が一致するか。"""
    base, scope = _parse_entry(entry)
    kind = _entry_scope_kind(entry)
    if kind is None:
        if base == n:
            return True
        return bool(ROOT_FIELD_RE.match(base)) and base.split(".", 1)[0] == n
    if base != n:
        return False
    if kind == SCOPE_FILE:
        return _norm_path(scope) == elem_file
    if kind == SCOPE_CLASS:
        if not q:
            return False
        kparts, qparts = _qual_parts(scope), _qual_parts(q)
        if scope.startswith("::"):
            return kparts == qparts
        short, long_ = sorted((kparts, qparts), key=len)
        return bool(short) and long_[-len(short):] == short
    return False   # MEDIUM（呼ばれる側の引数）は変更シンボルの検索ではない


def _internal_linkage(path: Path, name: str) -> bool:
    """C/C++ のファイルで、名前 `name` のファイルスコープの宣言が内部リンケージ（`static` 指定子・無名名前空間）か。
    コメント・文字列・プリプロセッサ指令の中は見ない（specout_macros.lex）。字句による近似で、構文解析はしない。"""
    if MAC.c_cxx_lang(path.name, "cpp") is None:
        return False
    try:
        src = path.read_bytes()
    except OSError:
        return False
    lx = MAC.lex(src)
    masked = bytearray(src)
    for s, e in list(lx.spans) + list(lx.directives):
        masked[s:e] = b" " * (e - s)
    text = masked.decode("utf-8", "replace")
    stack, boundary = [], 0
    word = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|[{};]")
    for m in word.finditer(text):
        tok = m.group(0)
        if tok == "{":
            head = text[boundary:m.start()]
            if re.search(r"\bnamespace\s*$", head):
                stack.append("anon")
            elif re.search(r"\bnamespace\s+[A-Za-z_][\w:]*\s*$", head) or re.search(r"\bextern\s*$", head):
                stack.append("ns")
            else:
                stack.append("block")
            boundary = m.end()
        elif tok == "}":
            if stack:
                stack.pop()
            boundary = m.end()
        elif tok == ";":
            boundary = m.end()
        elif tok == name and all(k != "block" for k in stack):
            head = text[boundary:m.start()]
            if "=" in head or "(" in head:
                continue
            if "anon" in stack or re.search(r"\bstatic\b", head):
                return True
    return False


def _load_regression_elements(path: Path) -> list:
    if not path.is_file():
        _err(f"変更シンボルの一覧が見つかりません: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"変更シンボルの一覧を JSON として読めません: {path}（{e}）")
    items = raw.get("elements") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        _err(f'変更シンボルの一覧の形式が不正です（{{"elements": [...]}}）: {path}')
    out = []
    for i, e in enumerate(items):
        keys = ("repo", "batch_name", "sp", "file", "symbol", "kind", "change")
        if not isinstance(e, dict) or not all(isinstance(e.get(k), str) and e.get(k) for k in keys):
            _err(f"変更シンボルの一覧の {i + 1} 件目に {', '.join(keys)} のいずれかが無い: {path}")
        if e["kind"] not in REGRESSION_KINDS or e["change"] not in REGRESSION_CHANGES:
            _err(f"変更シンボルの一覧の {i + 1} 件目の種別・変更の内容が不正です（{e['kind']}・{e['change']}）: {path}")
        out.append({**{k: e[k] for k in keys}, "file": _norm_path(e["file"])})
    return out


def _engine_switch_wave(log_text: str):
    m = ENGINE_SWITCH_RE.search(log_text or "")
    return int(m.group(1)) if m else None


def _noise_collapsed_commands(log_text: str) -> set:
    """各 `## Wave N` の件数一致の表で「noise-collapse除外」が 1 以上のコマンドID。"""
    lines = (log_text or "").split("\n")
    out, start = set(), 0
    while True:
        _h, sec_start, sec_end = VC._find_section(lines, lambda s: bool(re.match(r"^## Wave \d+\s*$", s)), start=start)
        if sec_start is None:
            break
        hdr, data_start, data_end = VC._find_table(
            lines, sec_start, sec_end, lambda c: c[0] == "コマンドID" and "noise-collapse除外" in c)
        if hdr is not None:
            header = VC._split_row(lines[hdr])
            ci, ni = header.index("コマンドID"), header.index("noise-collapse除外")
            for i in range(data_start, data_end):
                cells = VC._split_row(lines[i])
                if len(cells) == len(header):
                    try:
                        if int(cells[ni]) > 0:
                            out.add(cells[ci])
                    except ValueError:
                        pass
        start = sec_end
    return out


class _RegressionRuns:
    """採用した調査の行・送り手の表（`symbol_origin_map` の反転）・同一性の判定を持つ。"""

    def __init__(self, merged: dict):
        self.names = [r["run"] for r in merged["runs"]]
        self.multi = len(self.names) > 1
        self.states = merged.get("states") or {}
        self.entry_identity = {r["run"]: (r.get("entry_identity") or LV.IDENTITY_RESOLVED)
                               for r in (merged.get("registry") or {}).get("runs", [])}
        texts = dict(merged.get("log_texts") or [])
        self.rows = [r for r in merged["rows"] if not _is_none_label(r["label"])]
        self.by_id = {r["line_id"]: r for r in self.rows}
        self.by_entry = {}
        for r in self.rows:
            self.by_entry.setdefault((self.run_of(r), r["entry"]), []).append(r)
        self.sent_by, self.senders = {}, {}
        self.truncated, self.high_noise, self.case_a, self.switch, self.collapsed = {}, {}, {}, {}, {}
        for name in self.names:
            st = self.states.get(name) or {}
            pfx = f"{name}:" if self.multi else ""
            for entry, origins in (st.get("symbol_origin_map") or {}).items():
                ids = [pfx + o for o in origins or [] if _is_line_id(o)]
                self.senders[(name, entry)] = ids
                for lid in ids:
                    self.sent_by.setdefault(lid, [])
                    if entry not in self.sent_by[lid]:
                        self.sent_by[lid].append(entry)
            self.truncated[name] = {}
            for t in st.get("truncated") or []:
                self.truncated[name].setdefault(t.get("symbol"), t.get("reason") or "")
            self.high_noise[name] = set(st.get("high_noise_symbols") or [])
            text = texts.get(name, "")
            self.case_a[name] = _case_a_symbols(text)
            self.switch[name] = _engine_switch_wave(text)
            self.collapsed[name] = _noise_collapsed_commands(text)
        self._undetermined = {}

    def run_of(self, row: dict) -> str:
        if self.multi:
            return row["line_id"].split(":", 1)[0]
        return self.names[0] if self.names else ""

    def engine_at(self, run: str, wave: int) -> str:
        k = self.switch.get(run)
        if k is not None:
            return "rule" if wave >= k else "slice"
        return (self.states.get(run) or {}).get("slice_engine") or "rule"

    def _unjudged_row(self, row: dict) -> bool:
        """規則判定か LLM 分類の行（同一性を判定していない行）。"""
        run = self.run_of(row)
        if row["label"].startswith("rule(") or self.engine_at(run, row["wave"]) == "rule":
            return True
        exts = set((self.states.get(run) or {}).get("engine_exts") or [])
        return os.path.splitext(row["file"])[1] not in exts

    def undetermined(self, lid: str) -> bool:
        """行の `name-only` が、経路のどこかで同一性を判定していないことによるものか（行を検索した時点の値で決める）。"""
        if lid in self._undetermined:
            return self._undetermined[lid]
        self._undetermined[lid] = False    # 循環の防止（送り手は必ず前の波なので通常は起きない）
        row = self.by_id[lid]
        result = False
        if row["identity"] != LV.IDENTITY_RESOLVED:
            run, entry = self.run_of(row), row["entry"]
            if self._unjudged_row(row):
                result = True
            elif _entry_scope_kind(entry) is None and entry in self.case_a.get(run, set()):
                result = True
            else:
                earlier = [s for s in self.senders.get((run, entry), [])
                           if s in self.by_id and self.by_id[s]["wave"] < row["wave"]]
                if not earlier:
                    result = self.entry_identity.get(run) == LV.IDENTITY_NAME_ONLY
                elif any(self.by_id[s]["identity"] == LV.IDENTITY_RESOLVED for s in earlier):
                    result = False
                else:
                    result = any(self.undetermined(s) for s in earlier)
        self._undetermined[lid] = result
        return result

    def rows_of_entry(self, run: str, entry: str) -> list:
        rows = self.by_entry.get((run, entry))
        if rows:
            return rows
        if _entry_scope_kind(entry) == SCOPE_MEDIUM:
            # 交差ルールで検索されなかった MEDIUM のエントリは、同じ素の名前の修飾なしのエントリの行をたどる
            return self.by_entry.get((run, _parse_entry(entry)[0]), [])
        return []

    def entry_truncation(self, run: str, entry: str):
        if entry in self.truncated.get(run, {}):
            return self.truncated[run][entry] or "truncated"
        if entry in self.high_noise.get(run, set()) or summary_key(entry) in self.high_noise.get(run, set()):
            return "high-noise"
        return None


def _regression_trace(runs: "_RegressionRuns", elem: dict, q, n: str, run_names: list, max_distance) -> dict:
    """変更シンボル1つの波紋調査の下流（距離つきの行）と区別を求める。"""
    matched = {}   # (run, entry) -> rows
    for (run, entry), rows in runs.by_entry.items():
        if run in run_names and regression_entry_matches(entry, q, n, elem["file"]):
            matched[(run, entry)] = rows
    result = {"class": REGRESSION_ABSENT, "rows": {}, "self_truncated": [], "truncated": []}
    if not matched:
        last = n.split("::")[-1]
        hit_only = any(r["func"] and (r["func"] == elem["symbol"] or r["func"].split("::")[-1] == last)
                       for r in runs.rows if runs.run_of(r) in run_names)
        result["class"] = REGRESSION_HIT_ONLY if hit_only else REGRESSION_ABSENT
        return result
    result["class"] = REGRESSION_TRACED
    dist, parent, frontier = {}, {}, []

    def _add(row, d, par):
        if row["label"] in SELF_DEF_LABELS or row["line_id"] in dist:
            return
        dist[row["line_id"]] = d
        parent[row["line_id"]] = par
        frontier.append(row)

    for (run, entry), rows in sorted(matched.items()):
        reason = runs.entry_truncation(run, entry)
        collapsed = {r.get("command_id") for r in rows} & runs.collapsed.get(run, set())
        if reason or collapsed:
            result["self_truncated"].append({"run": run, "entry": entry, "reason": reason or "noise-collapse"})
        for r in rows:
            _add(r, 1, (None, entry))
        if any(o.startswith("seed(") for r in rows for o in r["origins"]):
            summ = ((runs.states.get(run) or {}).get("symbol_summaries") or {}).get(summary_key(entry)) or {}
            for g in summ.get("globals") or []:
                for r in runs.by_entry.get((run, g), []):
                    if LV.origin_seed_global(g) in r["origins"]:
                        _add(r, 1, (None, g))
    d = 1
    while frontier and (max_distance is None or d < max_distance):
        current, frontier = frontier, []
        for r in current:
            run = runs.run_of(r)
            for e in runs.sent_by.get(r["line_id"], []):
                reason = runs.entry_truncation(run, e)
                if reason:
                    result["truncated"].append({"run": run, "entry": e, "reason": reason})
                for t in runs.rows_of_entry(run, e):
                    _add(t, d + 1, (r["line_id"], e))
        d += 1
    result["rows"] = {lid: (dist[lid], parent[lid]) for lid in dist}
    return result


def _regression_path(runs: "_RegressionRuns", lid: str, rows: dict) -> str:
    chain, cur, seen = [], lid, set()
    while cur is not None and cur not in seen:
        seen.add(cur)
        _d, (par, entry) = rows[cur]
        chain.insert(0, entry)
        cur = par
    shown = chain[-REGRESSION_PATH_MAX_STEPS:]
    return ("… → " if len(chain) > len(shown) else "") + " → ".join(f"`{e}`" for e in shown)


def _candidate_key(file_: str, func: str) -> str:
    return f"{file_}::{func}" if func else file_


def _direct_search(elem: dict, q, n: str, backend, repo_path: str, hit_filter: str, h_as: str) -> dict:
    """直接の参照元（1段）の検索。戻り値 {"entry", "hits": {ファイル: [行]}, "impossible", "missing"}。"""
    out = {"entry": None, "hits": {}, "impossible": False, "missing": False}
    if not (IDENT_RE.match(n) or ROOT_FIELD_RE.match(n)):
        out["impossible"] = True
        return out
    path = Path(repo_path) / elem["file"]
    exists = path.is_file()
    out["missing"] = not exists and elem["change"] != REGRESSION_CHANGE_DELETED
    last = _qual_parts(q)[-1] if q and _qual_parts(q) else None
    if last and IDENT_RE.match(last) and is_cpp_file(elem["file"], h_as):
        out["entry"] = _format_entry(n, last, SCOPE_CLASS)
        results = [sc._replace(rows=[r for r in sc.rows if is_cpp_file(_rel_file(r[0], repo_path), h_as)])
                   for sc in backend.search([n], None)]
    elif exists and _internal_linkage(path, n):
        out["entry"] = _format_entry(n, elem["file"], SCOPE_FILE)
        results = backend.search([n], elem["file"])
    else:
        out["entry"] = n
        results = backend.search([n], None)
    for sc in results:
        for file_, line_no, content in sc.rows:
            ext = os.path.splitext(file_)[1].lower()
            if hit_filter == "conservative" and _is_pure_line_comment(content, n, ext):
                continue
            rel = _norm_path(_rel_file(file_, repo_path))
            out["hits"].setdefault(rel, set()).add(int(line_no))
    out["hits"] = {f: sorted(v) for f, v in sorted(out["hits"].items())}
    return out


def _element_key(elem: dict) -> str:
    return f"{elem['repo']}\0{elem['file']}\0{elem['symbol']}"


def _element_label(elem: dict, repo: str) -> str:
    return elem["symbol"] if elem["repo"] == repo else f"{elem['repo']}:{elem['symbol']}"


def _module_of_file(f: str) -> str:
    return posixpath.dirname(f) or "."


def cmd_regression_candidates(args) -> None:
    """工程6 Step A3: CHD §4 の変更シンボルから回帰の候補を出す。採用した波紋調査の下流（`symbol_origin_map` でたどる）と、
    たどれない・自身が削られた変更シンボルの直接の参照元（1段）を候補にし、CHD のバッチごとの上限つきの要約（LLM 向け）と
    人向けの全量・候補の JSON を書く。資料の有無に依らない。"""
    if args.max_distance is not None and args.max_distance < 1:
        print("regression-candidates: --max-distance は 1 以上を指定してください", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    repo_dir, repo, repo_path = Path(args.repo_dir), args.repo, args.repo_path
    out_dir, design_dir = Path(args.out_dir), Path(args.design_dir)
    elements = _load_regression_elements(Path(args.elements_file))
    prev = {}
    prev_path = out_dir / REGRESSION_CANDIDATES_FILE
    if args.code_changed and prev_path.is_file():
        try:
            prev_raw = json.loads(prev_path.read_text(encoding="utf-8"))
            prev = {_element_key(e): e["direct_search"] for e in prev_raw.get("elements") or []
                    if isinstance(e, dict) and e.get("direct_search")}
        except (ValueError, KeyError, TypeError, AttributeError):
            prev = {}
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in out_dir.glob(REGRESSION_DIGEST_PREFIX + "*.md"):
        p.unlink()

    no_ripple = (repo_dir / "work" / NO_RIPPLE_MARK).is_file()
    none_kind, initial_state = _ripple_none_kind(repo_dir, repo_dir / "work")
    merged = ({"runs": [], "rows": [], "log_texts": [], "states": {}, "registry": {"runs": []}} if no_ripple
              else _load_adopted(repo_dir, repo_path))
    runs = _RegressionRuns(merged)
    exclude = _split_csv(args.exclude)
    search_conf = {"repo_path": repo_path, "backend": args.backend, "exclude_patterns": exclude,
                   "include_extensions": _split_csv(args.include_ext)}
    backend = None
    h_as = resolve_h_as(args.slice_h_as, repo_path, exclude)
    hit_filter = (args.hit_filter or "conservative").strip() or "conservative"

    cands = {}       # key -> 候補
    elem_out = []
    lists = {"direct_search_elements": [], "self_truncated_elements": [], "direct_search_impossible": [],
             "missing_files": [], "truncated_elements": [], "after_coding_elements": []}
    skipped_added = 0

    def _cand(key, file_, func):
        c = cands.get(key)
        if c is None:
            c = cands[key] = {"key": key, "file": file_, "func": func, "distance": None, "identities": set(),
                              "elements": [], "runs": set(), "path": "", "direct_lines": [], "direct": False}
        return c

    for idx, elem in enumerate(elements):
        if elem["change"] == REGRESSION_CHANGE_ADDED:
            skipped_added += 1
            continue
        own = elem["repo"] == repo
        label = _element_label(elem, repo)
        run_names = runs.names if own else [r for r in runs.names if r.startswith(f"cross-{elem['repo']}-")]
        q, n = regression_name_parts(elem["symbol"])
        tr = _regression_trace(runs, elem, q, n, run_names, args.max_distance)
        info = {**elem, "index": idx, "class": tr["class"], "self_truncated": tr["self_truncated"],
                "truncated": tr["truncated"], "direct_search": None}
        for lid, (d, _par) in tr["rows"].items():
            row = runs.by_id[lid]
            c = _cand(_candidate_key(row["file"], row["func"]), row["file"], row["func"])
            if c["distance"] is None or d < c["distance"]:
                c["distance"], c["path"] = d, _regression_path(runs, lid, tr["rows"])
            if row["identity"] == LV.IDENTITY_RESOLVED:
                c["identities"].add(LV.IDENTITY_RESOLVED)
            elif runs.undetermined(lid):
                c["identities"].add(REGRESSION_UNDETERMINED)
            else:
                c["identities"].add(LV.IDENTITY_NAME_ONLY)
            c["runs"].add(runs.run_of(row))
            if idx not in c["elements"]:
                c["elements"].append(idx)
        if tr["truncated"]:
            lists["truncated_elements"].append({"symbol": label, "truncated": tr["truncated"]})
        need_direct = own and (tr["class"] != REGRESSION_TRACED or tr["self_truncated"])
        if need_direct:
            if backend is None:
                backend, _eff, _warn = resolve_backend(search_conf)
            ds = _direct_search(elem, q, n, backend, repo_path, hit_filter, h_as)
            if ds["impossible"]:
                lists["direct_search_impossible"].append(label)
            else:
                if ds["missing"]:
                    lists["missing_files"].append(f"{label}（{elem['file']}）")
                after = False
                if args.code_changed:
                    old = prev.get(_element_key(elem))
                    if old:
                        merged_hits = {f: list(v) for f, v in (old.get("hits") or {}).items()}
                        for f, lines in ds["hits"].items():
                            merged_hits.setdefault(f, lines)
                        ds["hits"] = dict(sorted(merged_hits.items()))
                        after = bool(old.get("searched_after_coding"))
                    else:
                        after = True
                    if after:
                        lists["after_coding_elements"].append(label)
                info["direct_search"] = {"entry": ds["entry"], "hits": ds["hits"], "searched_after_coding": after}
                lists["self_truncated_elements" if tr["class"] == REGRESSION_TRACED else "direct_search_elements"].append(label)
                for f, lines in ds["hits"].items():
                    c = _cand(f, f, "")
                    c["distance"] = 1
                    c["identities"].add(REGRESSION_UNDETERMINED)
                    c["direct"] = True
                    c["direct_lines"] = sorted(set(c["direct_lines"]) | set(lines))
                    if idx not in c["elements"]:
                        c["elements"].append(idx)
        elem_out.append(info)

    # 候補の同一性・バッチ・確認対象
    batches = {}
    for c in cands.values():
        ids = c.pop("identities")
        c["identity"] = (LV.IDENTITY_RESOLVED if LV.IDENTITY_RESOLVED in ids
                         else REGRESSION_UNDETERMINED if REGRESSION_UNDETERMINED in ids else LV.IDENTITY_NAME_ONLY)
        c["elements"].sort()
        c["batch"] = elements[c["elements"][0]]["batch_name"]
        c["batch_file"] = str(design_dir / repo / c["batch"])
        c["runs"] = sorted(c["runs"])
        c["eligible"] = c["distance"] == 1 or c["identity"] != LV.IDENTITY_NAME_ONLY
        batches.setdefault(c["batch"], []).append(c)
    for name in batches:
        bf = design_dir / repo / name
        if not bf.is_file():
            _err(f"回帰の候補の書き先の CHD のバッチファイルが見つかりません（インデックスと BATCH_PLAN の食い違い）: {bf}")
    for name, cs in batches.items():
        order = sorted(cs, key=lambda c: (c["distance"], 0 if c["identity"] == LV.IDENTITY_RESOLVED else 1, c["key"]))
        n_req = 0
        for c in order:
            c["required"] = c["eligible"] and n_req < REGRESSION_DIGEST_MAX_ROWS
            n_req += 1 if c["required"] else 0
            c["over_limit"] = c["eligible"] and not c["required"]

    design_abs = design_dir.resolve()
    batch_order = list(dict.fromkeys(e["batch_name"] for e in elements))
    batch_out = []
    for name in batch_order:
        cs = batches.get(name, [])
        elems = [e for e in elem_out if e["batch_name"] == name]
        others = sum(1 for c in cands.values() if c["batch"] != name
                     and any(elements[i]["batch_name"] == name for i in c["elements"]))
        required = [c for c in cs if c["required"]]
        if not cs and not others:
            continue
        digest = None
        if required:
            digest = out_dir / f"{REGRESSION_DIGEST_PREFIX}{name}"
            if not digest.name.endswith(".md"):
                digest = digest.with_name(digest.name + ".md")
            _write_text(digest, _regression_digest_text(args, name, elems, cs, others, elements, design_abs))
        batch_out.append({"batch_file": str(design_dir / repo / name), "digest_file": str(digest) if digest else None,
                          "required_count": len(required),
                          "over_limit_count": sum(1 for c in cs if c["over_limit"]),
                          "name_only_count": sum(1 for c in cs if not c["eligible"]),
                          "other_batch_count": others})

    cand_list = sorted(cands.values(), key=lambda c: (c["batch"], c["distance"], c["key"]))
    for c in cand_list:
        c["element_symbols"] = [_element_label(elements[i], repo) for i in c["elements"]]
        c.pop("eligible", None)
    payload = {"cr": (merged.get("data") or {}).get("cr"), "repo": repo,
               "max_distance": args.max_distance, "no_ripple": no_ripple, "runs": runs.names,
               "elements": elem_out, "candidates": cand_list, "batches": batch_out, "skipped_added": skipped_added,
               **lists}
    _write_text(prev_path, json.dumps(payload, ensure_ascii=False, indent=1) + "\n")
    _write_text(Path(args.human_out), _regression_human_text(args, elem_out, cand_list, batch_order, runs.names,
                                                             none_kind, initial_state))
    print(json.dumps({"ok": True, "batches": batch_out, **lists, "skipped_added": skipped_added},
                     ensure_ascii=False))


def _regression_elem_row(e: dict, design_abs: Path) -> list:
    trunc = "、".join(f"`{t['entry']}`（{t['reason']}）" for t in e["truncated"][:5]) or "なし"
    self_t = "、".join(f"`{t['entry']}`（{t['reason']}）" for t in e["self_truncated"]) or ""
    cls = REGRESSION_CLASS_LABELS[e["class"]] + (f"・自身が削られた: {self_t}" if self_t else "")
    if e.get("direct_search"):
        cls += f"・直接の参照元を検索（`{e['direct_search']['entry']}`）"
    return [f"`{e['symbol']}`", e["kind"], e["change"], e["sp"], f"{design_abs / e['repo'] / e['batch_name']}", cls, trunc]


def _regression_digest_text(args, name: str, elems: list, cs: list, others: int, elements: list,
                            design_abs: Path) -> str:
    lines = [f"# 回帰の候補の要約 — {args.repo} / {name}", "",
             "> 工程6 Step A3 の入力（LLM 向け。確認対象の候補は最大 "
             f"{REGRESSION_DIGEST_MAX_ROWS} 行）。候補のキーは CHD §7 の「回帰の候補」列・§7.1 にそのまま写す。",
             "> 全量は人向けの regression-candidates.md にある。", "",
             "## 起点の変更シンボル（このバッチ）", ""]
    lines += _table_lines(["変更シンボル", "種別", "変更の内容", "仕様ID", "設計のある CHD のファイル", "区別", "下流の打ち切り"],
                          [_regression_elem_row(e, design_abs) for e in elems] or [["—"] * 7])
    req_elem_idx = sorted({i for c in cs if c["required"] for i in c["elements"]} - {e["index"] for e in elems})
    if req_elem_idx:
        lines += ["", "他のバッチ・他の repo の起点（候補がこのバッチに書かれるもの）:", ""]
        lines += _table_lines(["変更シンボル", "種別", "変更の内容", "仕様ID", "設計のある CHD のファイル", "区別", "下流の打ち切り"],
                              [_regression_elem_row({**elements[i], "class": REGRESSION_ABSENT, "truncated": [],
                                                     "self_truncated": [], "direct_search": None}, design_abs)[:5]
                               + ["—", "—"] for i in req_elem_idx])
    lines += ["", "## 確認対象の候補", ""]
    rows = []
    for c in sorted((c for c in cs if c["required"]),
                    key=lambda c: (c["distance"], 0 if c["identity"] == LV.IDENTITY_RESOLVED else 1, c["key"])):
        direct = ", ".join(str(n) for n in c["direct_lines"][:REGRESSION_DIGEST_MAX_LINES])
        if len(c["direct_lines"]) > REGRESSION_DIGEST_MAX_LINES:
            direct += f" ほか {len(c['direct_lines']) - REGRESSION_DIGEST_MAX_LINES} 行"
        rows.append([f"`{c['key']}`", c["distance"], c["identity"],
                     ", ".join(f"`{_element_label(elements[i], args.repo)}`" for i in c["elements"]),
                     c["path"] or "—", direct or "—"])
    lines += _table_lines(["候補", "距離", "同一性", "起点の変更シンボル", "代表の経路", "直接検索のヒット行"], rows)
    rest = [c for c in cs if not c["required"]]
    lines += ["", "## 確認対象にしなかった候補（件数。人がレビューで選ぶ）", ""]
    if rest:
        by_mod = {}
        for c in rest:
            m = by_mod.setdefault(_module_of_file(c["file"]), [0, 0])
            m[1 if c["over_limit"] else 0] += 1
        lines += _table_lines(["モジュール", "名前の一致のみ", "上限超過"],
                              [[m, a, b] for m, (a, b) in sorted(by_mod.items())])
    else:
        lines.append("なし")
    if others:
        lines += ["", f"他のバッチで扱う候補: {others} 件（このバッチの起点から届くが、先のバッチの §7 に書く）"]
    return "\n".join(lines) + "\n"


def _regression_runs_label(run_names: list, none_kind: str, initial_state: str) -> str:
    """回帰の候補の全量の「採用した波紋調査」の値（「波紋調査なし」の書き分けは SPO と同じ優先順位）。"""
    if none_kind == NONE_KIND_NO_RIPPLE and not run_names:
        return "波紋調査なし（`work/no-ripple.json`）"
    extra = ""
    if none_kind == NONE_KIND_UNAVAILABLE:
        extra = "初回の波紋調査を実行できなかった（判定エンジンの確認が失敗。`work/ripple-unavailable.json`）"
    elif none_kind == NONE_KIND_INCOMPLETE:
        extra = f"初回の波紋調査が途中（状態: {initial_state}）"
    if run_names:
        return ", ".join(f"`{r}`" for r in run_names) + (f"（{extra}）" if extra else "")
    return f"なし（{extra}）" if extra else "なし"


def _regression_human_text(args, elem_out: list, cand_list: list, batch_order: list, run_names: list,
                           none_kind: str, initial_state: str = "") -> str:
    lines = [f"# 回帰の候補（全量） — {args.repo}", "",
             "> 工程6 Step A3 の回帰の候補の全量（上限なし。LLM には渡さない）。確認対象にしなかった候補を確認項目にする場合は、"
             "CHD §7 に確認種別「回帰」の行を足し、「回帰の候補」列に候補のキーを書く。", "",
             "- 採用した波紋調査: " + _regression_runs_label(run_names, none_kind, initial_state),
             f"- 距離の上限: {args.max_distance or 'なし'}", "", "## 起点の変更シンボル", ""]
    rows = []
    for e in elem_out:
        ds = e.get("direct_search")
        rows.append([f"`{_element_label(e, args.repo)}`", e["kind"], e["change"], e["sp"], e["batch_name"],
                     REGRESSION_CLASS_LABELS[e["class"]],
                     "、".join(f"`{t['entry']}`（{t['reason']}）" for t in e["self_truncated"]) or "—",
                     (f"`{ds['entry']}`" + ("（工程7 の後のコード）" if ds.get("searched_after_coding") else "")) if ds else "—",
                     "、".join(f"`{t['entry']}`（{t['reason']}）" for t in e["truncated"]) or "—"])
    lines += _table_lines(["変更シンボル", "種別", "変更の内容", "仕様ID", "バッチ", "区別", "自身の打ち切り",
                           "直接の参照元の検索", "下流の打ち切り"], rows or [["—"] * 9])
    for name in batch_order:
        cs = [c for c in cand_list if c["batch"] == name]
        if not cs:
            continue
        lines += ["", f"## {name}", ""]
        lines += _table_lines(["候補", "距離", "同一性", "確認対象", "起点の変更シンボル", "届いた調査", "代表の経路",
                               "直接検索のヒット行"],
                              [[f"`{c['key']}`", c["distance"], c["identity"],
                                "○" if c["required"] else ("上限超過" if c["over_limit"] else "名前の一致のみ"),
                                ", ".join(f"`{s}`" for s in c["element_symbols"]),
                                ", ".join(c["runs"]) or "—", c["path"] or "—",
                                ", ".join(str(n) for n in c["direct_lines"]) or "—"] for c in cs])
    return "\n".join(lines) + "\n"


# -- verify-sweep ----------------------------------------------------------------

def _case_a_symbols(log_text: str) -> set:
    """「## 同名 MEDIUM シンボル・異スコープ重複ログ」でケースA（HIGH 昇格）と記録されたシンボル。
    commit-wave はこの節を波ごとに同じ見出しで足すので、同じ見出しの節をすべて読む。
    セクション自体が無いログでは空。"""
    lines = log_text.split("\n")
    out = set()
    for heading in (CASE_DUP_HEADING + "（発生時のみ記録）", CASE_DUP_HEADING):
        for rng in _md_section_ranges(lines, heading):
            header, rows = _md_table_in(lines, *rng)
            if header is None or "シンボル" not in header or "ケース" not in header:
                continue
            si, ci = header.index("シンボル"), header.index("ケース")
            out |= {_strip_code(c[si]) for _i, c in rows if len(c) > max(si, ci) and c[ci] == LV.CASE_A}
    return out


def _upsert_tail_section(log_path: Path, heading: str, body: str) -> None:
    """discovery-log の末尾側の節（検証スイープ結果）を置換する。無ければ末尾へ追加する。"""
    text = log_path.read_text(encoding="utf-8")
    section = heading + "\n\n" + body.strip("\n") + "\n"
    idx = text.find(heading + "\n")
    if idx == -1:
        new_text = text.rstrip("\n") + "\n\n" + section
    else:
        end = text.find("\n## ", idx + len(heading))
        new_text = text[:idx] + section + (("\n" + text[end + 1:]) if end != -1 else "")
    _write_text(log_path, new_text)


def cmd_verify_sweep(args) -> None:
    """検証スイープ。discovery-log の全シンボルを再検索し、ヒットしたファイルと波紋調査の帳簿（確定ファイル・
    判定で関係なしとしたファイル）を突き合わせて、未記録ヒットを discovery-log の「## 検証スイープ結果」に記録する
    （資料にしたかは問わない）。
    - HIGH シンボル: リポジトリ全域。MEDIUM シンボル・FILE シンボル: 記録された `[MEDIUM:filepath]`・
      `[FILE:filepath]` のスコープ内のみ（全域検索すると本来スコープ外だったファイルが誤検出される）。
      「## 同名 MEDIUM シンボル・異スコープ重複ログ」（波ごとの同名の節をすべて読む）にケースA（HIGH 昇格）と
      記録されたシンボルは、全域も検索する。ケースA のシンボルと、素の名前でも検索したシンボル（visited に修飾なしの
      エントリがある）の MEDIUM は、表では素の名前の1行にまとめ、ヒットしたファイルは全域の検索とスコープ内の検索の
      和集合にする（スコープ内の検索は除外パターン等の扱いが全域の検索と違い、全域の検索に無いファイルも見るため、
      検索は省かない）。
    - 突き合わせ先は state の `confirmed_files`（確定ファイル）と `false_positive_files`（判定で関係なしとしたファイル）。
    - このスイープはファイル単位の漏れを検出するだけで、伝播パスの正しさは保証しない。`false_positive_files` も
      ファイル単位で突き合わせ済みにするため、あるシンボルの false-positive で入ったファイルは、別のシンボルの
      再検索でヒットしても突き合わせ済みになる（visited のシンボルのヒットは判定済み・dedup・行コメント除外・
      前倒し縮退・予算の打ち切りのいずれかのため、実害はほぼ無い）。"""
    state_path = Path(args.path)
    data = _load_state(state_path)
    repo_path = data.get("repo_path") or ""
    log_path = Path(args.discovery_log)
    if not log_path.is_file():
        _err(f"discovery-log.md が見つかりません: {log_path}")
    conf = dict(data)
    if args.exclude_patterns and not conf.get("exclude_patterns"):
        conf["exclude_patterns"] = _split_csv(args.exclude_patterns)
    if args.include_extensions and not conf.get("include_extensions"):
        conf["include_extensions"] = _split_csv(args.include_extensions)

    recorded = set(_confirmed_files(data))
    fp_recorded = {_norm_path(f, repo_path) for f in (data.get("false_positive_files") or {})} - recorded

    log_text = log_path.read_text(encoding="utf-8")
    case_a = _case_a_symbols(log_text)
    cut = {_parse_entry(t.get("symbol") or "")[0] for t in (data.get("truncated") or [])
           if t.get("reason") in (LV.TRUNC_HIT_BUDGET, LV.TRUNC_LLM_BUDGET, LV.TRUNC_WAVE_LIMIT)}
    visited = data.get("visited") or []
    high_visited = {e for e in visited if _parse_entry(e)[1] is None}
    entries, seen, folded = [], set(), {}
    for e in sorted(visited):
        sym, scope = _parse_entry(e)
        if sym in cut:
            continue
        if e not in seen:
            seen.add(e)
            entries.append(e)
        # ケースA で昇格した名前と、素の名前でも検索した名前の [MEDIUM:p] は、表では素の名前の1行にまとめる。
        # 範囲の狭い検索は全域の検索に無いファイルも見るので、検索はエントリごとに行い、ファイルは和集合にする。
        if _entry_scope_kind(e) == SCOPE_MEDIUM and (sym in case_a or sym in high_visited):
            folded[e] = sym
            if sym not in seen:
                seen.add(sym)
                entries.append(sym)
    _raw, files, _lines, _total, warning = _preview_seed_hits(entries, conf)
    rows = sorted(e for e in entries if e not in folded)
    row_files = {e: set(files.get(e, set())) for e in rows}
    for e, sym in folded.items():
        row_files[sym] |= files.get(e, set())

    table = [SWEEP_TABLE_HEADER, "|---|---|---|---|"]
    unrecorded = set()
    fp_matched = set()
    for e in rows:
        fs = sorted(row_files[e])
        missing = [f for f in fs if f not in recorded and f not in fp_recorded]
        unrecorded |= set(missing)
        fp_matched |= set(fs) & fp_recorded
        shown = ", ".join(fs[:5]) + (f" ほか{len(fs) - 5}件" if len(fs) > 5 else "") if fs else "（ヒットなし）"
        table.append(f"| `{_md_cell(e)}` | {_md_cell(shown)} | "
                     + ("✅" if not missing else f"⚠️ 未記録 {len(missing)} 件") + " | "
                     + ("OK" if not missing else "未記録ヒット") + " |")
    now = datetime.datetime.now().isoformat(timespec="minutes")
    body = [f"実行日時: {now}", "", SWEEP_LIMIT_NOTE, "", SWEEP_FP_LIMIT_NOTE, ""] + table + [""]
    body += [SWEEP_FP_COUNT_FMT.format(n=len(fp_matched)), ""]
    if warning:
        body += [f"> ⚠️ バックエンド警告: {warning}", ""]
    if unrecorded:
        body += [f"→ ⚠️ **未記録ヒット: {len(unrecorded)} 件**", "",
                 "波紋調査の帳簿（確定ファイル・関係なしとしたファイル）に無いヒットです。SPO §9 に転記しました。"
                 "探索の漏れの可能性があるため、必要なら `/xddp-investigate {CR} ripple --adopt {シンボル}` で該当シンボルを新しい調査として追ってください。", "",
                 "未記録ファイル:"]
        body += [f"- `{f}`" for f in sorted(unrecorded)]
    else:
        body.append("→ **未記録ヒット: なし。検証完了。**")
    _upsert_tail_section(log_path, SWEEP_HEADING, "\n".join(body))

    print(json.dumps({"ok": True, "unrecorded_hits": len(unrecorded), "swept_symbols": len(rows),
                      "unrecorded_files": sorted(unrecorded)}, ensure_ascii=False))
    if unrecorded:
        sys.exit(EXIT_UNRECORDED_SWEEP)


# -- assemble-spo: Markdown の節の操作 ----------------------------------------------

def _heading_indices(lines: list) -> list:
    """コードフェンスの外の見出し行 [(行インデックス, レベル, 見出し文字列)]。"""
    out, fence = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip()))
    return out


def _find_heading(lines: list, pattern: str):
    rx = re.compile(pattern)
    for i, _lv, _t in _heading_indices(lines):
        if rx.search(lines[i]):
            return i
    return None


def _block_end(lines: list, i: int) -> int:
    """見出し行 `i` の節の終わり（次の見出し行、またはコードフェンスの外の `---` 行。無ければ末尾）。"""
    heads = {h[0] for h in _heading_indices(lines)}
    fence = False
    for k in range(i + 1, len(lines)):
        line = lines[k]
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if k in heads or line.strip() == "---":
            return k
    return len(lines)


def _read_table(lines: list, pattern: str):
    """見出し `pattern` の節の最初の表を (ヘッダのセル, [セル]) で返す。無ければ (None, [])。"""
    i = _find_heading(lines, pattern)
    if i is None:
        return None, []
    header, rows = _md_table_in(lines, i + 1, _block_end(lines, i))
    return header, [cells for _k, cells in rows]


def _replace_table(lines: list, pattern: str, table: list, note=None, drop_note_prefix=None) -> bool:
    """見出し `pattern` の節の最初の表を `table`（行のリスト）で置き換える（無ければ節の末尾に置く）。
    `note`（文字列または文字列のリスト）があれば表の直後に空行を挟んで置く。`drop_note_prefix`（文字列またはそのタプル）で
    始まる既存の行は先に除く。見出しが無ければ False。"""
    i = _find_heading(lines, pattern)
    if i is None:
        return False
    if drop_note_prefix:
        end = _block_end(lines, i)
        drop = {k for k in range(i + 1, end) if lines[k].startswith(drop_note_prefix)}
        # 注記の直前の空行（表と注記の区切り）も除く（再実行で空行が増えないようにする）
        drop |= {k - 1 for k in drop if k - 1 > i and not lines[k - 1].strip()}
        lines[:] = [ln for k, ln in enumerate(lines) if k not in drop]
    end = _block_end(lines, i)
    ts = next((k for k in range(i + 1, end) if lines[k].strip().startswith("|")), None)
    notes = [note] if isinstance(note, str) else list(note or [])
    extra = ["", *notes] if notes else []
    if ts is None:
        lines[end:end] = ["", *table, *extra, ""]
        return True
    te = ts
    while te < end and lines[te].strip().startswith("|"):
        te += 1
    lines[ts:te] = table + extra
    return True


def _ensure_script_comment(lines: list, pattern: str, comment: str = WRITER_SCRIPT_COMMENT) -> None:
    i = _find_heading(lines, pattern)
    if i is None:
        return
    k = i + 1
    while k < len(lines) and not lines[k].strip():
        k += 1
    if k < len(lines) and lines[k].lstrip().startswith("<!-- 書き手"):
        lines[k] = comment
    else:
        lines.insert(i + 1, comment)


def _table_lines(header: list, rows: list) -> list:
    return [_md_row(header), "|" + "|".join("---" for _ in header) + "|"] + [_md_row(r) for r in rows]


def _spo_state_paths(out_dir: Path, cr: str) -> tuple:
    return out_dir / f"SPO-{cr}.md", out_dir / "modules", out_dir / "work" / "module-drafts"


INDEX_DOC_MARK = "サブモジュール一覧"


def module_docs(out_dir, cr: str, repo_path: str = "") -> dict:
    """工程4a の配置（`module-documentation.md`「## 配置判定（成長型）」）からモジュール資料の一覧を返す。
    工程11（`spec_version_delta.py sources`）等の読む側が import する（書く側と同じ配置の定義を使う）。

    戻り値: {"layout": "integrated"|"split"|"none", "modules": [...], "missing": [資料が見つからない台帳のモジュール名]}
    modules の要素: {"name", "module_dir"（台帳の組。`_norm_path` 済み）, "layout", "spo", "section", "files"}
      - integrated: `spo`（SPO-{CR}.md）と `section`（`2.A. {name}` の見出しの文字）。`files` は空
      - split: `files` = [modules/{name}-spo.md]
      - index: `files` = [索引 modules/{name}-spo.md, modules/{name}/*-spo.md（名前の順）]
    台帳（work/documented-files.md）に無いモジュールは返さない。台帳の書式不正は exit 1。"""
    out_dir = Path(out_dir)
    spo, modules_dir, _drafts = _spo_state_paths(out_dir, cr)
    ledger_path = out_dir / "work" / LEDGER_FILE
    ledger = _parse_ledger(ledger_path, repo_path)
    pairs = _check_ledger(ledger, ledger_path)
    names = sorted({e["module"] for e in ledger})
    current = "split" if modules_dir.is_dir() else ("integrated" if spo.is_file() else "none")
    modules, missing = [], []
    if current == "integrated":
        secs = {s["name"]: s for s in _module_sections(spo.read_text(encoding="utf-8").split("\n"))}
        for name in names:
            if name in secs:
                modules.append({"name": name, "module_dir": pairs.get(name, ""), "layout": "integrated",
                                "spo": str(spo), "section": f"2.{secs[name]['letter']}. {name}", "files": []})
            else:
                missing.append(name)
    elif current == "split":
        for name in names:
            idx = modules_dir / f"{name}-spo.md"
            sub = modules_dir / name
            if idx.is_file() and sub.is_dir() and INDEX_DOC_MARK in idx.read_text(encoding="utf-8"):
                files = [str(idx)] + [str(p) for p in sorted(sub.glob("*-spo.md"))]
                modules.append({"name": name, "module_dir": pairs.get(name, ""), "layout": "index",
                                "spo": str(spo), "section": "", "files": files})
            elif idx.is_file():
                modules.append({"name": name, "module_dir": pairs.get(name, ""), "layout": "split",
                                "spo": str(spo), "section": "", "files": [str(idx)]})
            else:
                missing.append(name)
    else:
        missing = names
    return {"layout": current, "modules": modules, "missing": missing}


def integrated_module_doc(spo_path, name: str, module_dir: str, template_text: str, cr: str, today: str = "") -> str:
    """統合パスの `## 2.X. {name}` 節を、分割パスと同じ形（`MODULE_TEMPLATE` の §2〜§4）の資料にする
    （`assemble-spo` の統合→分割の移し替えと同じ `_section_to_module_doc` を使う）。
    版は SPO の版（1.0 未満なら 0.1、以上なら 1.0）、日付は `today`（空なら SPO の作成日）。節が無ければ ValueError。"""
    text = Path(spo_path).read_text(encoding="utf-8")
    lines = text.split("\n")
    secs = {s["name"]: s for s in _module_sections(lines)}
    if name not in secs:
        raise ValueError(f"統合パスの節 `## 2.X. {name}` がありません: {spo_path}")
    version = "1.0" if _version_tuple(_doc_version(text)) >= (1, 0) else "0.1"
    if not today:
        m = re.search(r"^\*\*作成日：\*\*\s*(\S+)", text, re.M)
        today = m.group(1) if m else ""
    return _section_to_module_doc(_section_body(lines, secs[name]), name, module_dir or name, template_text, cr,
                                  today, version)


def _split_doc_parts(text: str) -> dict:
    """分割パスのモジュール資料を {章番号: {"title", "lines", "subs": {節番号: {"title", "lines"}}}} に分ける
    （コードフェンスの中の見出しは見ない。章の `lines` は最初の節の前の本文）。"""
    parts, ch, sub, fence = {}, None, None, False
    for ln in text.split("\n"):
        if ln.lstrip().startswith("```"):
            fence = not fence
        m2 = None if fence else re.match(r"^##\s+(\d+)\.\s*(.*)$", ln)
        m3 = None if fence else re.match(r"^###\s+(\d+)\.(\d+)\s*(.*)$", ln)
        if m2:
            ch, sub = int(m2.group(1)), None
            parts[ch] = {"title": m2.group(2).strip(), "lines": [], "subs": {}}
        elif m3 and ch is not None and int(m3.group(1)) == ch:
            sub = int(m3.group(2))
            parts[ch]["subs"][sub] = {"title": m3.group(3).strip(), "lines": []}
        elif ch is not None:
            target = parts[ch]["subs"][sub]["lines"] if sub is not None else parts[ch]["lines"]
            target.append(ln)
    return parts


def _trim(lines: list) -> list:
    out = list(lines)
    while out and (not out[-1].strip() or out[-1].strip() == "---"):
        out.pop()
    while out and not out[0].strip():
        out.pop(0)
    return out


def _is_na(lines: list) -> bool:
    body = [ln for ln in _trim(lines) if ln.strip() and not ln.lstrip().startswith(("<!--", ">"))]
    return not body or body[0].strip().startswith("対象外")


def _demote(lines: list, by: int) -> list:
    out, fence = [], False
    for ln in lines:
        if ln.lstrip().startswith("```"):
            fence = not fence
        elif not fence:
            m = re.match(r"^(#{1,6})(\s.*)$", ln)
            if m:
                ln = "#" * min(6, len(m.group(1)) + by) + m.group(2)
        out.append(ln)
    return out


def index_module_doc(index_path, sub_paths: list, name: str, module_dir: str, template_text: str, cr: str,
                     today: str = "") -> str:
    """サブディレクトリ分割（索引とサブモジュール資料）を、分割パスと同じ形（`MODULE_TEMPLATE` の §2〜§4）の
    1つの資料にまとめる（工程11 が読む形をそろえるため）。
    - サブモジュール資料の §2〜§4 の各節の本文は、同じ節の下に「**{subdir}:**」の行を先に置いて連結する
    - §4.5 の小見出しは `{subdir}／{元の小見出し}`（小見出しが無ければ `{subdir}`）の名前で §4.5 の1つ下に並べる
    - 索引の Section 3（サブモジュール間シーケンス図）は §4.5 の小見出し「サブモジュール間」、
      Section 4（サブモジュール間の関係図）は §4.2 の先頭に置く（「対象外」なら置かない）
    版は索引の版、日付は `today`（空なら索引の作成日）。"""
    index_text = Path(index_path).read_text(encoding="utf-8")
    index = _split_doc_parts(index_text)
    subs = [(Path(p).name[:-len("-spo.md")], _split_doc_parts(Path(p).read_text(encoding="utf-8"))) for p in sub_paths]
    version = _doc_version(index_text) or "1.0"
    if not today:
        m = re.search(r"^\*\*作成日：\*\*\s*(\S+)", index_text, re.M)
        today = m.group(1) if m else ""
    out = _doc_header_block(template_text, cr, name, module_dir or name, today, "", AUTHOR_SCRIPT, version)
    ov = _trim(index.get(1, {}).get("lines", []))
    out += ["", "---", "", "## 1. モジュール概要", ""] + (ov or _overview_table(name, module_dir, "サブモジュール資料を参照", "なし"))

    def _sub_numbers(ch: int) -> list:
        return sorted({n for _s, parts in subs for n in parts.get(ch, {}).get("subs", {})})

    def _title(ch: int, n: int) -> str:
        return next((parts[ch]["subs"][n]["title"] for _s, parts in subs if n in parts.get(ch, {}).get("subs", {})), "")

    out += ["", "---", "", "## 2. 現状仕様", ""]
    for n in _sub_numbers(2):
        out += [f"### 2.{n} {_title(2, n)}".rstrip(), ""]
        for sname, parts in subs:
            body = _trim(parts.get(2, {}).get("subs", {}).get(n, {}).get("lines", []))
            if body:
                out += [f"**{sname}:**", "", *body, ""]
    out += ["---", "", "## 3. 既存仕様の文書化（仕様書がない場合）", ""]
    any3 = False
    for sname, parts in subs:
        ch3 = parts.get(3)
        if not ch3:
            continue
        body = list(ch3["lines"])
        for n in sorted(ch3["subs"]):
            body += [f"### 3.{n} {ch3['subs'][n]['title']}".rstrip(), *ch3["subs"][n]["lines"]]
        if not _is_na(body):
            out += [f"**{sname}:**", "", *_trim(body), ""]
            any3 = True
    if not any3:
        out += ["対象外", ""]
    out += ["---", "", "## 4. モジュール内ダイアグラム", ""]
    rel4 = index.get(4, {}).get("lines", [])
    seq3 = index.get(3, {}).get("lines", [])
    numbers4 = sorted(set(_sub_numbers(4)) | ({2} if not _is_na(rel4) else set()) | ({5} if not _is_na(seq3) else set()))
    for n in numbers4:
        title = _title(4, n) or {2: "データ型関連図", 5: "モジュール内シーケンス図"}.get(n, "")
        out += [f"### 4.{n} {title}".rstrip(), ""]
        if n == 2 and not _is_na(rel4):
            out += ["**サブモジュール間:**", "", *_trim(_demote(rel4, 1)), ""]
        if n == 5:
            for sname, parts in subs:
                body = _trim(parts.get(4, {}).get("subs", {}).get(5, {}).get("lines", []))
                if not body or _is_na(body):
                    continue
                heads = [k for k, ln in enumerate(body) if re.match(r"^####\s", ln)]
                if not heads:
                    out += [f"#### {sname}", "", *body, ""]
                    continue
                pre = _trim(body[:heads[0]])
                if pre:
                    out += [f"**{sname}:**", "", *pre, ""]
                for k, ln in enumerate(body):
                    if k < heads[0]:
                        continue
                    m = re.match(r"^####\s+(.*)$", ln)
                    out.append(f"#### {sname}／{m.group(1).strip()}" if m else ln)
                out.append("")
            if not _is_na(seq3):
                out += ["#### サブモジュール間", "", *_trim(_demote(seq3, 2)), ""]
            continue
        for sname, parts in subs:
            body = _trim(parts.get(4, {}).get("subs", {}).get(n, {}).get("lines", []))
            if body and not _is_na(body):
                out += [f"**{sname}:**", "", *body, ""]
    out += ["---", "", "## 5. 変更履歴", ""] + _history_table(version, today, HISTORY_INDEX)
    return "\n".join(out).rstrip("\n") + "\n"


def _module_sections(lines: list) -> list:
    """統合パスの `## 2.A. {モジュール名}` 節 [{letter, name, start, end}]（end は次の `## ` 見出しの手前）。"""
    heads = [h for h in _heading_indices(lines) if h[1] <= 2]
    out = []
    for n, (i, lv, text) in enumerate(heads):
        m = re.match(r"^2\.([A-Z]+)\.\s*(.+)$", text) if lv == 2 else None
        if not m:
            continue
        end = next((h[0] for h in heads[n + 1:]), len(lines))
        out.append({"letter": m.group(1), "name": m.group(2).strip(), "start": i, "end": end})
    return out


def _section_body(lines: list, sec: dict) -> list:
    """節の本文（見出し行と末尾の `---` を除く）。"""
    body = lines[sec["start"] + 1:sec["end"]]
    while body and not body[-1].strip():
        body.pop()
    if body and body[-1].strip() == "---":
        body.pop()
    while body and not body[-1].strip():
        body.pop()
    while body and not body[0].strip():
        body.pop(0)
    return body


def _letter_name(n: int) -> str:
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _strip_ripple_subsection(lines: list) -> list:
    """§2.X… の本文から `### 2.X.9 波紋調査の結果`（スクリプトが毎回作り直す節）を、次の `###` 以上の見出しの手前まで除く。"""
    out, skip, fence = [], False, False
    for ln in lines:
        if ln.lstrip().startswith("```"):
            fence = not fence
        elif not fence:
            if re.match(r"^###\s+2\.[A-Z]+\.9\b", ln):
                skip = True
                continue
            if skip and re.match(r"^#{1,3}\s", ln):
                skip = False
        if not skip:
            out.append(ln)
    return out


def _normalize_draft(text: str, letter: str) -> list:
    """work/module-drafts の本文を、指定の文字の §2.{letter}… 見出しへ直す（先頭の `## 2.X.` 見出しと、
    スクリプトが作り直す `### 2.X.9 波紋調査の結果` は除く）。"""
    lines = _strip_ripple_subsection(text.split("\n"))
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and re.match(r"^##\s+2\.[A-Z]+\.\s", lines[0]):
        lines.pop(0)
    out = []
    for ln in lines:
        out.append(re.sub(r"^(#{3,4}\s+2\.)[A-Z]+(\.)", lambda m: m.group(1) + letter + m.group(2), ln))
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return out


def _section_draft_body(lines: list, sec: dict) -> list:
    """統合パスの節の本文を下書きの形（`2.A.` の見出し・「波紋調査の結果」を除いたもの）にする。"""
    return _normalize_draft("\n".join(_section_body(lines, sec)), "A")


def _body_sha256(body: list) -> str:
    return hashlib.sha256("\n".join(body).encode("utf-8")).hexdigest()


def _load_draft_record(drafts_dir: Path) -> dict:
    """下書きの抜き出し元の節の SHA-256 の記録 {モジュール名: 値}（無ければ {}）。壊れていれば exit 1。"""
    path = drafts_dir / DRAFT_SOURCE_RECORD
    if not path.is_file():
        return {}
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"下書きの抜き出しの記録を JSON として読めません: {path}（{e}）")
    if not isinstance(rec, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in rec.items()):
        _err(f"下書きの抜き出しの記録の形式が不正です（{{モジュール名: SHA-256}}）: {path}")
    return rec


def _save_draft_record(drafts_dir: Path, rec: dict) -> None:
    """記録を書く。行が残らなければ記録のファイルを消す。"""
    path = drafts_dir / DRAFT_SOURCE_RECORD
    if rec:
        _write_text(path, json.dumps(dict(sorted(rec.items())), ensure_ascii=False, indent=1) + "\n")
    elif path.is_file():
        path.unlink()


def _check_draft_record(drafts_dir: Path, lines: list, secs: dict) -> dict:
    """下書きのあるモジュールについて、抜き出しの後に統合パスの §2.A… の節が変わっていないかを確かめる
    （節が無くなった場合も変わったとみなす）。1つでも変わっていれば何も書かずに exit 1。記録を返す。"""
    rec = _load_draft_record(drafts_dir)
    changed = [name for name, value in sorted(rec.items())
               if (drafts_dir / f"{name}.md").is_file()
               and (name not in secs or _body_sha256(_section_draft_body(lines, secs[name])) != value)]
    if changed:
        _err("\n".join(f"`{name}` の §2.A… が下書きの抜き出しの後に変わっています。`work/module-drafts/{name}.md` と SPO の節を"
                       f"見比べて残す方に揃え、`work/module-drafts/{DRAFT_SOURCE_RECORD}` から `{name}` の行を消してから"
                       "再実行してください" for name in changed))
    return rec


def _remove_drafts(drafts_dir: Path, names) -> None:
    """下書きと記録の行を消す。記録の行が残らなければ記録を、空になれば `module-drafts/` を消す。"""
    if not drafts_dir.is_dir():
        return
    rec = _load_draft_record(drafts_dir)
    for name in names:
        d = drafts_dir / f"{name}.md"
        if d.is_file():
            d.unlink()
        rec.pop(name, None)
    rec = {k: v for k, v in rec.items() if (drafts_dir / f"{k}.md").is_file()}
    _save_draft_record(drafts_dir, rec)
    if not any(drafts_dir.iterdir()):
        drafts_dir.rmdir()


def _append_section_span(lines: list, heading_re):
    """追記の節の範囲 (見出しの行, 終わり)。終わりは、見出しの次の、コードフェンスの外の見出しレベル3以上の行
    （`^#{1,3}\\s`）か `---` の行（無ければ末尾）。`#### {ファイルパス}…` は区切りにしない。節が無ければ None。"""
    fence = False
    start = None
    for k, ln in enumerate(lines):
        if ln.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if start is None:
            if heading_re.match(ln):
                start = k
        elif re.match(r"^#{1,3}\s", ln) or ln.strip() == "---":
            return start, k
    return (start, len(lines)) if start is not None else None


def _split_append_section(body: list) -> tuple:
    """統合パスの本文を、追記の節（`### 2.X.10 追加調査（依頼調査）`）の前と後に分ける（コードフェンスの外の見出しだけを見る）。"""
    fence = False
    for k, ln in enumerate(body):
        if ln.lstrip().startswith("```"):
            fence = not fence
            continue
        if not fence and APPEND_HEADING_INTEGRATED_RE.match(ln):
            pre = body[:k]
            while pre and not pre[-1].strip():
                pre.pop()
            return pre, body[k:]
    return body, []


# -- assemble-spo: モジュール資料の組み立て（配置の移し替え） ---------------------------------

def _doc_header_block(template_text: str, cr: str, name: str, mdir: str, today: str, suffix: str, author: str,
                      version: str) -> list:
    head = template_text.split("\n---")[0].split("\n")
    out = []
    for ln in head:
        ln = (ln.replace("{CR番号}", cr).replace("{モジュール名}", name + suffix)
              .replace("{モジュールパス}", mdir).replace("{YYYY-MM-DD}", today))
        if ln.startswith("**作成者："):
            ln = f"**作成者：** {author}  "
        elif ln.startswith("**版数："):
            ln = f"**版数：** {version}"
        out.append(ln)
    return out


def _version_tuple(version) -> tuple:
    m = re.match(r"^\s*(\d+)\.(\d+)", version or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def _doc_version(text: str) -> str:
    """資料の `**版数：**` の値（無ければ空文字列）。"""
    m = re.search(r"^\*\*版数：\*\*\s*(\S+)", text, re.M)
    return m.group(1) if m else ""


def _history_table(version: str, today: str, final_text: str) -> list:
    """スクリプトが作るモジュール資料の変更履歴。版 0.1 は下調べの行だけ、1.0 以上は確定の行を続ける。"""
    rows = [f"| 0.1 | {today} | {AUTHOR_PRELIM} | {HISTORY_PRELIM} |"]
    if _version_tuple(version) >= (1, 0):
        rows.append(f"| {version} | {today} | {AUTHOR_SCRIPT} | {final_text} |")
    return ["| 版数 | 日付 | 変更者 | 変更内容 |", "|------|------|--------|----------|", *rows]


def _overview_table(name: str, mdir: str, role: str, existing_spec: str) -> list:
    return ["| 項目 | 内容 |", "|------|------|", f"| モジュール名 | {_md_cell(name)} |", f"| ディレクトリ | {_md_cell(mdir)} |",
            f"| 役割・責務 | {_md_cell(role)} |", f"| 既存仕様書 | {_md_cell(existing_spec)} |"]


def _section_to_module_doc(sec_body: list, name: str, mdir: str, template_text: str, cr: str, today: str,
                           version: str) -> str:
    """統合パスの §2.A… の本文を、`MODULE_TEMPLATE` の §2〜§4 へ移して分割パスのモジュール資料にする
    （`### 2.A.n` → `### 2.n`、`### 2.A.7` → `## 3.`、`### 2.A.8` → `## 4.`、`### 2.A.10` → `### 2.7`〔§2 の末尾〕の
    対応で節をそのまま移す）。
    `### 2.A.9 波紋調査の結果` は移さない（分割パスの `## 波紋調査の結果` は組み立てのたびにスクリプトが書く）。
    作成者は下調べ、版は `version`（SPO の版が 1.0 未満なら 0.1、1.0 以上なら 1.0）。"""
    sub_re = re.compile(r"^###\s+2\.[A-Z]+\.(\d+)\s*(.*)$")
    pre, subs, cur = [], {}, None
    fence = False
    for ln in sec_body:
        if ln.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else sub_re.match(ln)
        if m:
            cur = int(m.group(1))
            subs[cur] = {"title": m.group(2).strip(), "lines": []}
        elif cur is None:
            pre.append(ln)
        else:
            subs[cur]["lines"].append(ln)
    preamble = [p for p in pre if p.strip()]
    spec = next((re.sub(r"^[-*]?\s*\**既存仕様書\**[:：]\s*", "", p).strip() for p in preamble if "既存仕様書" in p), "なし")
    role_lines = [p for p in preamble if "既存仕様書" not in p and not p.lstrip().startswith("|")]
    role = " ".join(re.sub(r"^[-*]\s*", "", p).strip() for p in role_lines) or "（§2.1 以降を参照）"
    out = _doc_header_block(template_text, cr, name, mdir, today, "", AUTHOR_PRELIM, version)
    out += ["", "---", "", "## 1. モジュール概要", ""] + _overview_table(name, mdir, role, spec)
    out += ["", "---", "", "## 2. 現状仕様", ""]
    for n, new_n in ((1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (APPEND_SUB_INTEGRATED, APPEND_SUB_SPLIT)):
        if n in subs:
            s = subs[n]
            out += [f"### 2.{new_n} {s['title']}".rstrip()] + s["lines"]
            while out and not out[-1].strip():
                out.pop()
            out.append("")
    out += ["---", "", "## 3. 既存仕様の文書化（仕様書がない場合）", ""]

    def _renum(lines: list, old: str, new: str) -> list:
        # `### 2.A.7`・`### 2.A.8` は `## 3.`・`## 4.` に1段上がるので、その下の見出し（`#### 2.A.n.m` → `### n.m`、
        # その下の `#####` 以下）も同じく1段上げる（コードフェンスの中は触らない）
        out, fence = [], False
        for ln in lines:
            if ln.lstrip().startswith("```"):
                fence = not fence
            elif not fence:
                m = re.match(r"^####\s+2\.[A-Z]+\." + old + r"\.(\d+)", ln)
                if m:
                    ln = f"### {new}.{m.group(1)}" + ln[m.end():]
                elif re.match(r"^#{5,6}\s", ln):
                    ln = ln[1:]
            out.append(ln)
        return out

    body7 = _renum(subs[7]["lines"], "7", "3") if 7 in subs else ["対象外"]
    out += [ln for ln in body7]
    while out and not out[-1].strip():
        out.pop()
    out += ["", "---", "", "## 4. モジュール内ダイアグラム", ""]
    body8 = _renum(subs[8]["lines"], "8", "4") if 8 in subs else ["対象外"]
    out += [ln for ln in body8]
    while out and not out[-1].strip():
        out.pop()
    out += ["", "---", "", "## 5. 変更履歴", ""] + _history_table(version, today, HISTORY_MOVED)
    return "\n".join(out).rstrip("\n") + "\n"


def _row_matches(row: str, files: list):
    """行に現れるファイルパス（最長一致）。無ければ None。"""
    best = None
    for f in files:
        if f in row and (best is None or len(f) > len(best)):
            best = f
    return best


def _filter_doc_for_sub(old_text: str, cr: str, name: str, mdir: str, sub: str, sub_files: set, all_files: list,
                        keep_unmatched: bool) -> str:
    """サブディレクトリ分割: 元のモジュール資料を写し、表の行をファイルパスで振り分ける（そのサブディレクトリの
    ファイルの行だけを残す。どのファイルにも一致しない行は `keep_unmatched` のサブモジュールにだけ残す）。
    表以外の節は元の記述をそのまま引き継ぐ。追記の節（`### 2.7 追加調査（依頼調査）`）は、`#### {ファイルパス}…` の節ごとに
    そのファイルのサブモジュールの資料にだけ写す（節を1つも持たないサブモジュールの資料には見出しも置かない）。"""
    out = []
    in_table = False
    sub_dir = mdir if sub == "root" else f"{mdir}/{sub}"
    src = old_text.split("\n")
    protected = range(0)
    span = _append_section_span(src, APPEND_HEADING_SPLIT_RE)
    if span is not None:
        start, end = span
        chunks, cur = [], None
        fence = False
        for ln in src[start + 1:end]:
            if ln.lstrip().startswith("```"):
                fence = not fence
            if not fence and re.match(r"^####\s", ln):
                cur = [ln]
                chunks.append(cur)
            elif cur is not None:
                cur.append(ln)
        mine = []
        for chunk in chunks:
            hit = _row_matches(chunk[0], all_files)
            if (hit in sub_files) if hit is not None else keep_unmatched:
                mine += chunk
        while mine and not mine[-1].strip():
            mine.pop()
        section = [src[start], "", *mine, ""] if mine else []
        src = src[:start] + section + src[end:]
        protected = range(start, start + len(section))
    for k, ln in enumerate(src):
        if k in protected:   # 追記の節はファイルごとに振り分け済み（表の行の振り分けをしない）
            in_table = False
            out.append(ln)
            continue
        s = ln.strip()
        if ln.startswith("**文書番号："):
            ln = f"**文書番号：** SPO-{cr}-{name}-{sub}  "
        elif ln.startswith("**対象モジュール："):
            ln = f"**対象モジュール：** {sub_dir}  "
        elif re.match(r"^\|\s*ディレクトリ\s*\|", ln):
            ln = f"| ディレクトリ | {sub_dir} |"
        elif re.match(r"^\|\s*モジュール名\s*\|", ln):
            ln = f"| モジュール名 | {name}/{sub} |"
        if s.startswith("|"):
            if not in_table:
                in_table = True
                out.append(ln)
                continue
            if _is_sep_row(s):
                out.append(ln)
                continue
            hit = _row_matches(ln, all_files)
            if hit is None:
                if keep_unmatched:
                    out.append(ln)
            elif hit in sub_files:
                out.append(ln)
            continue
        in_table = False
        out.append(ln)
    return "\n".join(out)


def _sub_of(file: str, mdir: str) -> str:
    rel = file if mdir == "." else file[len(mdir) + 1:]
    return rel.split("/")[0] if "/" in rel else "root"


def _history_of(text: str, default_version: str) -> tuple:
    """資料から (作成者, 版数, 版 0.1 の行があるか) を読む（無い項目は下調べ・`default_version`）。"""
    author = re.search(r"^\*\*作成者：\*\*\s*(.+?)\s*$", text, re.M)
    version = re.search(r"^\*\*版数：\*\*\s*(.+?)\s*$", text, re.M)
    return (author.group(1) if author else AUTHOR_PRELIM, version.group(1) if version else default_version,
            bool(re.search(r"^\|\s*0\.1\s*\|", text, re.M)))


def _index_doc(name: str, mdir: str, subs: dict, cr: str, today: str, template_text: str, old_text,
               prelim_info: tuple) -> str:
    author, version, _had01 = prelim_info
    out = _doc_header_block(template_text, cr, name, mdir, today, "", author, version)
    out += ["", "---", "", "## 1. モジュール概要", ""]
    ov = None
    if old_text:
        lines = old_text.split("\n")
        _h, rows = _read_table(lines, r"^##\s+1\.")
        if rows:
            ov = _table_lines(["項目", "内容"], rows)
    out += ov or _overview_table(name, mdir, "サブモジュール資料を参照", "なし")
    out += ["", "---", "", "## 2. サブモジュール一覧", "",
            "このモジュールはファイル数が `SPECOUT_MAX_FILES_PER_MODULE` を超えたためサブディレクトリ単位に分割した（本ファイルは索引）。", "",
            "| サブモジュール | ファイル | 波及ファイル数 | 概要 |", "|---|---|---|---|"]
    for sub in sorted(subs):
        out.append(f"| {sub} | `modules/{name}/{sub}-spo.md` | {len(subs[sub])} | サブモジュール資料を参照 |")
    out += ["", "---", "", "## 3. サブモジュール間シーケンス図", "", "対象外（サブモジュール間の関係は各サブモジュール資料を参照）",
            "", "---", "", "## 4. サブモジュール間クラス関係図", "", "対象外", "", "---", "",
            "## 5. サブモジュール間データフロー・データアクセスマトリクス／データモデル", "", "対象外", "", "---", "",
            "## 6. 変更履歴", ""]
    out += _history_table(version, today, HISTORY_INDEX)
    return "\n".join(out).rstrip("\n") + "\n"


def _apply_layout(args, data: dict, out_dir: Path, pairs: dict, ledger_files: set, targets: list) -> dict:
    """配置判定（成長型）と、統合→分割の移し替え・サブディレクトリ分割（`module-documentation.md`
    「## 配置判定（成長型）」の規則）。判定の入力は台帳のファイルと今回文書化するファイル（`targets`。
    追加下調べ・依頼調査の対象。最終の組み立てでは空）の和集合。波紋調査の確定ファイルは入れない。
    統合パスでは、今回の対象のファイルを持つモジュールだけを §2.A… から下書き（`work/module-drafts/`）に抜き出し、
    抜き出し元の節の SHA-256 を記録する。統合→分割の移し替えは、下書きのあるモジュールは下書きから資料を作る
    （記録の値と今の節が違えば何も書かずに exit 1）。"""
    cr = args.cr
    target_mods = {t["module"] for t in targets if t["module"]}
    spo, modules_dir, drafts_dir = _spo_state_paths(out_dir, cr)
    max_files = args.max_files_per_module
    union = set(ledger_files) | {t["file"] for t in targets if t["module"]}
    mod_files = {}
    for f in sorted(union):
        name, _d = _longest_module(f, pairs)
        if name:
            mod_files.setdefault(name, []).append(f)
    total = len(union)
    current = "split" if modules_dir.is_dir() else ("integrated" if spo.is_file() else "none")
    module_tpl = Path(args.module_template).read_text(encoding="utf-8")
    # 移し替え・索引で作るモジュール資料の版（SPO の版が 1.0 未満なら 0.1、1.0 以上なら 1.0）
    spo_version = _doc_version(spo.read_text(encoding="utf-8")) if spo.is_file() else ""
    new_version = "1.0" if _version_tuple(spo_version) >= (1, 0) else "0.1"
    moved = False
    discarded = []
    if current == "none":
        layout = "integrated" if total <= max_files else "split"
        if layout == "split":
            modules_dir.mkdir(parents=True, exist_ok=True)
    elif current == "integrated" and total > max_files:
        layout, moved = "split", True
        text = spo.read_text(encoding="utf-8")
        lines = text.split("\n")
        secs = _module_sections(lines)
        sec_by = {sec["name"]: sec for sec in secs}
        # 記録の値と今の節の比較は、どのファイルを書く前にもまとめて行う（途中で止まって modules/ だけが残らないように）
        _check_draft_record(drafts_dir, lines, sec_by)
        drafts = ({p.name[:-len(".md")]: p for p in drafts_dir.glob("*.md") if not p.name.startswith(".")}
                  if drafts_dir.is_dir() else {})
        ledger_mods = {_longest_module(f, pairs)[0] for f in ledger_files} - {""}
        modules_dir.mkdir(parents=True, exist_ok=True)
        for sec in secs:
            name = sec["name"]
            body = (_normalize_draft(drafts[name].read_text(encoding="utf-8"), "A") if name in drafts
                    else _section_body(lines, sec))
            doc = _section_to_module_doc(body, name, pairs.get(name, name), module_tpl, cr, args.today, new_version)
            _write_text(modules_dir / f"{name}-spo.md", doc)
        # §2.A… に節の無い下書き（新しいモジュール）は、台帳にそのモジュールの行があるときだけ資料にする
        for name in sorted(set(drafts) - set(sec_by)):
            if name in ledger_mods:
                body = _normalize_draft(drafts[name].read_text(encoding="utf-8"), "A")
                doc = _section_to_module_doc(body, name, pairs.get(name, name), module_tpl, cr, args.today, new_version)
                _write_text(modules_dir / f"{name}-spo.md", doc)
            else:
                discarded.append(name)
        for sec in sorted(secs, key=lambda s: -s["start"]):
            del lines[sec["start"]:sec["end"]]
        _write_text(spo, "\n".join(lines))
        _remove_drafts(drafts_dir, list(drafts))
    else:
        layout = current

    modules_out = []
    if layout == "integrated":
        text = spo.read_text(encoding="utf-8") if spo.is_file() else ""
        lines = text.split("\n")
        secs = {s["name"]: s for s in _module_sections(lines)}
        record = None
        for name in sorted(mod_files):
            draft = drafts_dir / f"{name}.md"
            existing = None
            if not draft.is_file() and name in secs and name in target_mods:
                body = _section_draft_body(lines, secs[name])
                _write_text(draft, f"## 2.A. {name}\n\n" + "\n".join(body) + "\n")
                record = _load_draft_record(drafts_dir) if record is None else record
                record[name] = _body_sha256(body)
            if draft.is_file():
                existing = str(draft)
            modules_out.append({"module": name, "dir": pairs.get(name, ""), "mode": "single",
                                "output_files": [str(draft)], "existing_doc": existing})
        if record is not None:
            _save_draft_record(drafts_dir, record)
    else:
        subdir_modules = []
        for name in sorted(mod_files):
            mdir = pairs.get(name, "")
            files = mod_files[name]
            old = modules_dir / f"{name}-spo.md"
            sub_dir = modules_dir / name
            has_subdirs = mdir not in ("", ".") and (Path(data.get("repo_path") or ".") / mdir).is_dir() and any(
                p.is_dir() and not p.name.startswith(".") for p in (Path(data.get("repo_path") or ".") / mdir).iterdir())
            if sub_dir.is_dir() or (len(files) > max_files and has_subdirs):
                groups = {}
                for f in files:
                    groups.setdefault(_sub_of(f, mdir), set()).add(f)
                old_text = old.read_text(encoding="utf-8") if old.is_file() else None
                is_index = bool(old_text and "サブモジュール一覧" in old_text)
                if not is_index:
                    largest = max(sorted(groups), key=lambda s: len(groups[s]))
                    for sub in sorted(groups):
                        path = sub_dir / f"{sub}-spo.md"
                        if old_text and not path.is_file():
                            _write_text(path, _filter_doc_for_sub(old_text, cr, name, mdir, sub, groups[sub], files,
                                                                  sub == largest))
                    _write_text(old, _index_doc(name, mdir, groups, cr, args.today, module_tpl, old_text,
                                                _history_of(old_text, new_version) if old_text
                                                else (AUTHOR_PRELIM, new_version, False)))
                else:
                    _write_text(old, re.sub(r"(?s)(\| サブモジュール \| ファイル \| 波及ファイル数 \| 概要 \|\n\|---\|---\|---\|---\|\n).*?(\n\n)",
                                            lambda m: m.group(1) + "\n".join(
                                                f"| {sub} | `modules/{name}/{sub}-spo.md` | {len(groups[sub])} | サブモジュール資料を参照 |"
                                                for sub in sorted(groups)) + m.group(2), old_text, count=1))
                subdir_modules.append(name)
                modules_out.append({"module": name, "dir": mdir, "mode": "subdir", "index_file": str(old),
                                    "output_files": [str(sub_dir / f"{s}-spo.md") for s in sorted(groups)],
                                    "existing_doc": str(old) if old.is_file() else None})
            else:
                modules_out.append({"module": name, "dir": mdir, "mode": "single", "output_files": [str(old)],
                                    "existing_doc": str(old) if old.is_file() else None,
                                    "over_threshold": len(files) > max_files})
                if len(files) > max_files and old.is_file():
                    mark = (f"> ⚠️ 波及ファイル数（{len(files)}）が SPECOUT_MAX_FILES_PER_MODULE（{max_files}）を超えています。\n"
                            "> サブディレクトリによる分割候補がないため、単一ファイルに出力しています。")
                    t = old.read_text(encoding="utf-8")
                    if "サブディレクトリによる分割候補がないため" in t:
                        t = re.sub(r"> ⚠️ 波及ファイル数（\d+）が SPECOUT_MAX_FILES_PER_MODULE（\d+）を超えています。\n"
                                   r"> サブディレクトリによる分割候補がないため、単一ファイルに出力しています。", mark, t)
                    else:
                        parts = t.split("\n---", 1)
                        t = parts[0].rstrip("\n") + "\n\n" + mark + "\n\n---" + parts[1] if len(parts) == 2 else mark + "\n" + t
                    _write_text(old, t)
    return {"layout": layout, "moved_to_split": moved, "documented_total": total, "modules": modules_out,
            "module_file_counts": {n: len(v) for n, v in sorted(mod_files.items())}, "discarded_drafts": discarded}


# -- assemble-spo: 版と変更履歴・波紋調査の結果の節 ---------------------------------------------

def _history_block(lines: list):
    """「変更履歴」の見出し（最後のもの）の節の表の (最後のデータ行のインデックス, [(インデックス, セル)])。無ければ None。"""
    heads = [i for i, _lv, t in _heading_indices(lines) if "変更履歴" in t]
    if not heads:
        return None
    i = heads[-1]
    _header, rows = _md_table_in(lines, i + 1, _block_end(lines, i))
    if not rows:
        return None
    return rows[-1][0], rows


def _append_history_row(lines: list, row: str) -> bool:
    found = _history_block(lines)
    if found is None:
        return False
    last, _rows = found
    lines.insert(last + 1, row)
    return True


def _set_header_line(lines: list, prefix: str, value: str) -> None:
    for k, ln in enumerate(lines):
        if ln.startswith(prefix):
            lines[k] = value
            return


def _finalize_spo_header(text: str, today: str, ripple: bool) -> str:
    """SPO の版の確定。`**版数：**` が 1.0 未満なら作成者・版数・冒頭の表示を確定にし、変更履歴に 1.0 の行を足す。
    1.0 以上で、変更履歴のスクリプトの行のうち最後のものの種類（波紋調査あり／なし）が今回と違えば、
    変更履歴の最大の版の小数を1つ上げて行を足す。それ以外は何もしない（再実行で二重にしない）。"""
    lines = text.split("\n")
    version = _doc_version(text)
    if _version_tuple(version) < (1, 0):
        lines = [ln for ln in lines if not ln.startswith(SPO_PRELIM_NOTICE_PREFIX)]
        _set_header_line(lines, "**作成者：", f"**作成者：** {AUTHOR_BOTH}  ")
        _set_header_line(lines, "**版数：", "**版数：** 1.0")
        _append_history_row(lines, f"| 1.0 | {today} | {AUTHOR_SCRIPT} | "
                                   f"{HISTORY_FINAL_RIPPLE if ripple else HISTORY_FINAL_NO_RIPPLE} |")
        return "\n".join(lines)
    found = _history_block(lines)
    if found is None:
        return text
    _last, rows = found
    kinds = [HISTORY_RIPPLE_KIND[c[3].strip()] for _k, c in rows
             if len(c) >= 4 and c[2].strip() == AUTHOR_SCRIPT and c[3].strip() in HISTORY_RIPPLE_KIND]
    if not kinds or kinds[-1] == ripple:
        return text
    top = max([_version_tuple(c[0]) for _k, c in rows if c] + [_version_tuple(version)])
    new = f"{top[0]}.{top[1] + 1}"
    _set_header_line(lines, "**版数：", f"**版数：** {new}")
    _append_history_row(lines, f"| {new} | {today} | {AUTHOR_SCRIPT} | "
                               f"{HISTORY_CHANGE_RIPPLE if ripple else HISTORY_CHANGE_NO_RIPPLE} |")
    return "\n".join(lines)


def _finalize_module_doc(text: str, today: str, ripple: bool) -> str:
    """モジュール資料の版の確定（`**版数：**` が 1.0 未満なら 1.0 にし、変更履歴に行を足す）。作成者は変えない。"""
    if _version_tuple(_doc_version(text)) >= (1, 0):
        return text
    lines = text.split("\n")
    _set_header_line(lines, "**版数：", "**版数：** 1.0")
    _append_history_row(lines, f"| 1.0 | {today} | {AUTHOR_SCRIPT} | "
                               f"{HISTORY_FINAL_RIPPLE if ripple else HISTORY_FINAL_NO_RIPPLE} |")
    return "\n".join(lines)


def _module_ripple_body(files, ledger_files: set, none_text: str = NO_RIPPLE_TEXT) -> list:
    """モジュール資料の「波紋調査の結果」の本文（表または1行）。`files` が None は採用した波紋調査なし（`none_text`）。
    並び: 発見波 → 同一性 resolved を先 → ファイル名。上限 MODULE_RIPPLE_MAX_ROWS 行（超えた分は1行にまとめる）。"""
    if files is None:
        return [none_text]
    if not files:
        return [NOT_REACHED_TEXT]
    order = sorted(files, key=lambda fe: (fe["wave"], 0 if fe["identity"] == LV.IDENTITY_RESOLVED else 1, fe["file"]))
    rows = [[fe["file"], ", ".join((fe.get("functions") or [])[:3]) or "—", fe["wave"],
             "resolved" if fe["identity"] == LV.IDENTITY_RESOLVED else "name-only",
             "●" if fe.get("seed_direct") else "—", "あり" if fe["file"] in ledger_files else "—", fe.get("path") or "—"]
            for fe in order[:MODULE_RIPPLE_MAX_ROWS]]
    if len(order) > MODULE_RIPPLE_MAX_ROWS:
        rows.append(_overflow_row(f"ほか {len(order) - MODULE_RIPPLE_MAX_ROWS} ファイル（`ripple-summary.md` を参照）",
                                  len(MODULE_RIPPLE_COLUMNS)))
    return _table_lines(MODULE_RIPPLE_COLUMNS, rows)


def _upsert_module_ripple(text: str, body: list) -> str:
    """分割パスのモジュール資料の `## 波紋調査の結果` を節ごと置き換える（無ければ `## 5. 変更履歴` の直前に加える）。"""
    block = [MODULE_RIPPLE_HEADING, WRITER_SCRIPT_COMMENT, "", *body, ""]
    lines = text.split("\n")
    i = _find_heading(lines, r"^##\s+" + MODULE_RIPPLE_TITLE + r"\s*$")
    if i is not None:
        lines[i:_block_end(lines, i)] = block
        return "\n".join(lines)
    j = _find_heading(lines, r"^##\s+5\.\s*変更履歴")
    if j is None:
        while lines and not lines[-1].strip():
            lines.pop()
        return "\n".join(lines + ["", "---", "", *block]).rstrip("\n") + "\n"
    k = j - 1
    while k >= 0 and not lines[k].strip():
        k -= 1
    if k >= 0 and lines[k].strip() == "---":
        lines[k:k] = ["---", "", *block]
    else:
        lines[j:j] = [*block, "---", ""]
    return "\n".join(lines)


# -- assemble-spo: SPO サマリー --------------------------------------------------------------

def _prelim_log_notes(log_text: str) -> list:
    """discovery-log の未対応パターン・未ヒット・ヒット過多・予算打ち切りの記録を、SPO §9 への転記行にする。"""
    notes = []
    for cells in _unsupported_pattern_rows(log_text):
        if len(cells) >= 3:
            notes.append(f"{AUTO_NOTE_PREFIX} grep未対応パターン: {cells[0]}（{cells[1]}）確認状況 {cells[2]}")
    lines = log_text.split("\n")
    for heading_prefix, label in ((ZERO_HIT_HEADING_PREFIX, "未ヒット投入シンボル"),
                                  ("## ヒット過多の投入シンボル（Wave ", "ヒット過多の投入シンボル"),
                                  ("## 予算で打ち切った投入シンボル（Wave ", "予算で打ち切った投入シンボル")):
        for i, ln in enumerate(lines):
            if not ln.startswith(heading_prefix):
                continue
            wave = ln[len(heading_prefix):].rstrip("）").strip()
            rng = _md_section_range(lines, ln.strip())
            if rng is None:
                continue
            for body in lines[rng[0]:rng[1]]:
                if body.startswith("> ⚠️"):
                    notes.append(f"{AUTO_NOTE_PREFIX} {label}（Wave {wave}）: {body[2:].strip()}")
            _h, rows = _md_table_in(lines, *rng)
            for _k, cells in rows:
                notes.append(f"{AUTO_NOTE_PREFIX} {label}（Wave {wave}）: " + " ／ ".join(c for c in cells if c))
    return notes


def _ripple_notes(summary: dict, sweeps: list) -> list:
    """追加下調べでも資料にできなかったシードの直接参照と、検証スイープ（採用した調査ごと。
    `sweeps` は [(調査, verify-sweep の JSON または None)]）の未記録ファイル・未実施の §9 への転記行。"""
    notes = []
    for g in summary.get("prelim_gap_files") or []:
        why = ("追加下調べの累計の上限（SPECOUT_MAX_AFFECTED_FILES）を超えたため追加下調べしていない"
               if g.get("reason") == GAP_OVER_LIMIT else "追加下調べでも資料にできなかった")
        notes.append(f"{AUTO_NOTE_PREFIX} シードの直接参照で資料の無いファイル: {g['file']}（{why}。§5.0 の ⚠️）")
    for run, sweep in sweeps:
        if sweep is None:
            notes.append(f"{AUTO_NOTE_PREFIX} 検証スイープ未実施（{run}）")
            continue
        files = sorted(sweep.get("unrecorded_files") or [])
        if files:
            shown = ", ".join(files[:10]) + (f" ほか{len(files) - 10}件" if len(files) > 10 else "")
            where = f"（{run}）" if len(sweeps) > 1 else ""
            notes.append(f"{AUTO_NOTE_PREFIX} 検証スイープの未記録ヒット{where} {len(files)} 件（波紋調査の帳簿に無いファイル: {shown}）。"
                         "探索の漏れの可能性があるため、必要なら /xddp-investigate {CR} ripple --adopt {シンボル} で"
                         "該当シンボルを新しい調査として追う")
    return notes


def _memo_testability(memo_path: Path) -> dict:
    """累積観察メモの「テスト可能性」から {ファイル: (テスト可能性, 備考)} を返す（無ければ空）。"""
    if not memo_path.is_file():
        return {}
    lines = memo_path.read_text(encoding="utf-8").split("\n")
    rng = _md_section_range(lines, "## テスト可能性")
    if rng is None:
        return {}
    header, rows = _md_table_in(lines, *rng)
    if not header or "ファイルパス" not in header or "テスト可能性" not in header:
        return {}
    fi, ti = header.index("ファイルパス"), header.index("テスト可能性")
    ni = header.index("備考") if "備考" in header else None
    return {_norm_path(c[fi]): (c[ti], c[ni] if ni is not None and len(c) > ni else "")
            for _i, c in rows if len(c) > max(fi, ti) and c[ti].strip()}


def _load_fact_functions(path) -> list:
    """影響仮説の「変わる事実」のうち、対象の種別が 関数、変わり方が 変更・削除 のものを
    [(ファイル, クラス名〔キーに無ければ空〕, 関数名, 事実ID)] で返す。`path` が None・ファイルが無いときは空。書式の誤りは exit 1。"""
    if path is None or not Path(path).is_file():
        return []
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))
    import impact_hypotheses as IH
    try:
        facts = IH.load_hypotheses(path)["facts"]
    except IH.HypothesesFormatError as e:
        _err(f"影響仮説のファイルの書式の誤り:\n{e}")
    out = []
    for f in facts:
        if f["target_kind"] != IH.TK_FUNC or f["change"] not in (IH.CHANGE_MODIFY, IH.CHANGE_DELETE):
            continue
        file, names = IH.split_key(f["target"])
        out.append((file, names[-2] if len(names) > 1 else "", names[-1], f["id"]))
    return out


def _fn_effect(fn: dict, seeds: set, wave0: bool, fact_funcs: list) -> tuple:
    """(影響種別, 説明の末尾に足す文)。第0波は上から順に、シードの関数 → 変わる事実の対象の関数 → シードのクラスのメソッド →
    それ以外。クラスは名前空間・外側のクラスを除いた名前で比べ、fn のクラスが分からなければファイルと関数名だけで比べる。"""
    if not wave0:
        return "要確認", ""
    if fn["name"] in seeds or fn.get("seed_def"):
        return "変更必要", f"／{fn['defines']}の定義" if fn.get("defines") else ""
    if not fn["name"]:
        return "参照のみ", ""
    classes = {c.rsplit("::", 1)[-1] for c in fn.get("classes") or []}
    ids = [fid for file, cls, name, fid in fact_funcs
           if (file, name) == (fn["file"], fn["name"]) and (not cls or not classes or cls in classes)]
    if ids:
        return "変更必要", f"／影響仮説 {', '.join(ids)} の対象"
    owners = sorted(classes & seeds)
    if owners:
        return "要確認", f"／シードのクラス {', '.join(owners)} のメソッド"
    return "参照のみ", ""


def _impact_rows(summary: dict, wave0: bool, seeds: set, modules=None, fact_funcs=()) -> list:
    """§5.1（wave0）・§5.2 の行。`fact_funcs` は _load_fact_functions の戻り値。`modules` を渡すとそのモジュールの関数だけにする。"""
    rows = []
    for m in summary["modules"]:
        if modules is not None and m["name"] not in modules:
            continue
        for fn in m["functions"]:
            if (fn["min_wave"] == 0) != wave0:
                continue
            desc = f"第{fn['min_wave']}波／派生元 {fn['origin']}／判定 {', '.join(fn['labels']) or '—'}"
            effect, why = _fn_effect(fn, seeds, wave0, fact_funcs)
            rows.append((fn["min_wave"], -fn["hit_count"], fn["file"], fn["name"],
                         [fn["file"], fn["name"] or NO_FUNCTION_LABEL, effect, m["name"], desc + why]))
    rows.sort(key=lambda r: r[:4])
    return [r[4] for r in rows]


def _requested_unconfirmed(e: dict) -> bool:
    """依頼調査で CRS の変更対象の振る舞いとの関係を確かめられなかった台帳の行か。"""
    return e["phase"] == LEDGER_PHASE_REQUESTED and _strip_code(e["behavior"]).startswith(LEDGER_BEHAVIOR_UNCONFIRMED)


def _pattern_override_rows(ledger: list, patterns: list) -> list:
    """名指しで調べた除外パターンのファイルの台帳の行（工程 `依頼調査` で、除外パターンに一致するファイル）。
    工程 `下調べ`・`追加下調べ` の行は対象にしない。"""
    return [e for e in ledger if e["phase"] == LEDGER_PHASE_REQUESTED and patterns and _is_excluded(e["file"], patterns)]


def _impact_ledger_rows(ledger: list, patterns: list) -> list:
    """影響の対象にする台帳の行（関係を確かめられなかった依頼調査の行と、名指しで調べた除外パターンのファイルの行を除く）。"""
    override = {id(e) for e in _pattern_override_rows(ledger, patterns)}
    return [e for e in ledger if not _requested_unconfirmed(e) and id(e) not in override]


def _assemble_summary(spo_text: str, summary, data: dict, args, ctx: dict) -> tuple:
    """SPO サマリーのスクリプトが書く欄（§1・§1.x・§5.0・§5.1・§5.2・§5.5・§8・§9）。`summary` が None は採用した
    波紋調査なし（`ctx["ripple_none"]`〔_ripple_none_texts〕の文言で書く）。採用した調査があっても、初回の波紋調査を
    実行できなかった・途中の repo は §5.0 に `partial` の注記を足す。"""
    lines = spo_text.split("\n")
    ripple = summary is not None
    runs = ctx.get("runs") or []
    none = ctx.get("ripple_none") or _ripple_none_texts(NONE_KIND_NO_RIPPLE, "", args.cr, args.repo or "")
    none_text, none_note = none["text"], none["note"]
    seeds = set(summary.get("seeds") or []) if ripple else set()
    mods = summary["modules"] if ripple else []
    ledger = ctx["ledger"]
    documented = ctx["documented_modules"]
    patterns = ctx.get("exclude_patterns") or []
    # 影響の対象にする台帳の行（関係を確かめられなかった依頼調査の行と、名指しで調べた除外パターンのファイルの行を除く）
    impact = _impact_ledger_rows(ledger, patterns)
    impact_mods = {e["module"] for e in impact}
    override_files = {e["file"] for e in _pattern_override_rows(ledger, patterns)}
    written, missing = [], []

    def _put(name: str, ok: bool) -> None:
        (written if ok else missing).append(name)

    # §1 調査概要
    _h, old_rows = _read_table(lines, r"^##\s+1\.")
    old_spec = next((r[1] for r in old_rows if r and r[0] == "既存仕様書"), "")
    if not old_spec or "{" in old_spec or old_spec.startswith("あり（{"):
        old_spec = "未確認"
    n_add = sum(1 for e in ledger if e["phase"] == LEDGER_PHASE_ADDITIONAL)
    n_req = sum(1 for e in ledger if e["phase"] == LEDGER_PHASE_REQUESTED)
    prelim_scope = (f"下調べ: {len(documented)} モジュール・{len(ledger)} ファイル（うち追加下調べ {n_add}"
                    + (f"・依頼調査 {n_req}" if n_req else "") + "）")
    if ripple:
        waves = ", ".join(f"{i['run']} 第0〜{i['last_completed_wave']}波" for i in runs)
        scope = prelim_scope + (f"／波紋調査: 採用 {len(runs)} 件（{waves}）・確定 {summary.get('confirmed_file_count', 0)} 件")
        origin = "／".join(f"{i['run']}: " + (", ".join(f"`{x}`" for x in i.get("seeds") or []) or "—")
                          for i in runs) or "—"
        n_mod = len({m["name"] for m in mods} | impact_mods)
    else:
        scope = prelim_scope + "／" + none["scope"]
        origin = "下調べで特定（モジュール資料を参照）"
        n_mod = len(impact_mods)
    rows = [["調査起点", origin], ["調査範囲", scope], ["検出モジュール数", f"{n_mod} モジュール"], ["既存仕様書", old_spec]]
    _ensure_script_comment(lines, r"^##\s+1\.")
    _put("1", _replace_table(lines, r"^##\s+1\.", _table_lines(["項目", "内容"], rows)))

    # §1.x 調査の打ち切り（採用した調査ごとの1行）
    if ripple:
        rows = [_run_row(i) for i in runs]
    else:
        rows = [_overflow_row(none_text, len(RUN_COLUMNS))]
    pat = r"^###\s+1\.\S+\s+調査の打ち切り"
    if _find_heading(lines, pat) is None:
        i1 = _find_heading(lines, r"^##\s+1\.")
        if i1 is not None:
            end = _block_end(lines, i1)
            lines[end:end] = ["### 1.x 調査の打ち切り", WRITER_SCRIPT_COMMENT, "", "", ""]
    _ensure_script_comment(lines, pat)
    _put("1.x", _replace_table(lines, pat, _table_lines(RUN_COLUMNS, rows)))

    # §5.0 影響する機能（モジュール）一覧（波紋調査の要約。最大 SUMMARY_MAX_ROWS 行）
    if ripple:
        rows = _summary50_rows(mods, documented)
        note0 = [MIN_WAVE_NOTE, none["partial"]] if none["partial"] else MIN_WAVE_NOTE
    else:
        counts = {}
        for e in impact:
            counts[e["module"]] = counts.get(e["module"], 0) + 1
        rows = [[name, counts[name], "—", "—", "—", "あり", "—"] for name in sorted(counts)]
        note0 = none_note
    pat0 = r"^###\s+5\.0\b"
    if _find_heading(lines, pat0) is None:
        i51 = _find_heading(lines, r"^###\s+5\.1\b")
        if i51 is not None:
            lines[i51:i51] = ["### 5.0 影響する機能（モジュール）一覧", WRITER_SCRIPT_COMMENT, "", "", ""]
    _ensure_script_comment(lines, pat0)
    _put("5.0", _replace_table(lines, pat0, _table_lines(SUMMARY_COLUMNS, rows), note=note0,
                               drop_note_prefix=SUMMARY_NOTE_PREFIXES))

    # §5.1・§5.2
    head = ["ファイルパス", "識別子", "影響種別", "モジュール", "説明"]
    if ripple:
        rows51 = _impact_rows(summary, True, seeds, fact_funcs=ctx["fact_funcs"])
    else:
        rows51 = [[e["file"], "（モジュール資料を参照）",
                   "依頼調査で特定" if e["phase"] == LEDGER_PHASE_REQUESTED else "下調べで特定", e["module"], e["behavior"]]
                  for e in sorted(impact, key=lambda e: (e["module"], e["file"]))]
    _ensure_script_comment(lines, r"^###\s+5\.1\b")
    _put("5.1", _replace_table(lines, r"^###\s+5\.1\b", _table_lines(head, rows51)))
    brief = args.detail_level == "brief"
    if ripple:
        rows52 = _impact_rows(summary, False, seeds, documented)
        if brief:
            rows52 = rows52[:BRIEF_REPRESENTATIVES]
        notes52 = ([BRIEF_NOTE] if brief else []) + [SCOPE_52_NOTE]
    else:
        rows52, notes52 = [], [none_note]
    _ensure_script_comment(lines, r"^###\s+5\.2\b")
    _put("5.2", _replace_table(lines, r"^###\s+5\.2\b", _table_lines(head, rows52), note=notes52,
                               drop_note_prefix=(*BRIEF_NOTE_PREFIXES, *SUMMARY_NOTE_PREFIXES)))

    # §5.5 テスト可能性（台帳のファイルと、資料のあるモジュールの確定ファイル。プロダクションコードの観察だけを書く）
    hdr5, old5 = _read_table(lines, r"^###\s+5\.5\b")
    keep_t = {}
    if hdr5 and "ファイルパス" in hdr5 and "テスト可能性" in hdr5:
        fi, ti = hdr5.index("ファイルパス"), hdr5.index("テスト可能性")
        ni = hdr5.index("備考") if "備考" in hdr5 else None
        # 値が `未確認` の行は値が無いものとして扱い、値と備考を作り直す（後で台帳に入ったファイルの備考を古いまま残さない）
        keep_t = {r[fi]: (r[ti], r[ni] if ni is not None and len(r) > ni else "") for r in old5
                  if len(r) > max(fi, ti) and r[ti].strip() and "{" not in r[ti]
                  and r[ti].strip() != TESTABILITY_UNCONFIRMED}
    testab = ctx["testability"]
    ledger_files = {e["file"] for e in ledger}
    # 名指しで調べた除外パターンのファイル（テストコード等）はプロダクションコードの観察ではないため載せない
    files55 = (ledger_files | {fe["file"] for m in mods if m["name"] in documented for fe in m["files"]}) - override_files
    rows = []
    for f in sorted(files55):
        unconfirmed = (TESTABILITY_NOTE_NO_MEMO if f in ledger_files
                       else TESTABILITY_NOTE_REVIEWED if f in ctx["gap_reviewed"] else TESTABILITY_NOTE_UNREAD)
        value, note = testab.get(f) or keep_t.get(f) or (TESTABILITY_UNCONFIRMED, unconfirmed)
        rows.append([f, value, note])
    _ensure_script_comment(lines, r"^###\s+5\.5\b", WRITER_SCRIPT_KEEP_COMMENT)
    _put("5.5", _replace_table(lines, r"^###\s+5\.5\b", _table_lines(["ファイルパス", "テスト可能性", "備考"], rows)))

    # §8 調査済みモジュール一覧（資料のあるモジュール）
    rows = []
    layout = ctx["layout"]
    letters = ctx.get("letters", {})
    for name in sorted(documented | set(letters)):
        mdir = ctx["pairs"].get(name, "")
        if layout == "integrated":
            link = (f"SPO-{args.cr}.md § 2.{letters[name]}, § 5（文書化ファイル数が閾値以下のため modules/ 未生成）"
                    if name in letters else "（統合パスの §2.A… に資料なし）")
        elif name not in documented:
            link = "（資料なし）"
        elif (Path(args.output_dir) / "modules" / name).is_dir():
            n = len(list((Path(args.output_dir) / "modules" / name).glob("*-spo.md")))
            link = f"[modules/{name}-spo.md](modules/{name}-spo.md)（インデックス・{n} サブモジュールに分割）"
        else:
            link = f"[modules/{name}-spo.md](modules/{name}-spo.md)"
        n_unconfirmed = sum(1 for e in ledger if e["module"] == name and _requested_unconfirmed(e))
        n_override = sum(1 for e in ledger if e["module"] == name and e["file"] in override_files)
        if n_unconfirmed:
            link += f"（依頼調査: CRS との関係を確認できないファイル {n_unconfirmed} 件。台帳を参照）"
        if n_override:
            link += f"（除外パターンの例外〔人の依頼〕{n_override} 件）"
        rows.append([name, mdir, link])
    _put("8", _replace_table(lines, r"^##\s+8\.", _table_lines(["モジュール名", "ディレクトリ", "個別資料"], rows)))

    # §9 気づき・提案メモ（自動転記の行を作り直し、人が書いた行は残す。内容が「なし」の行は残さない。
    # document agent を起動するとき〔ctx["doc_agent_needed"]〕は document agent の行も消す〔agent が作り直す〕）
    hdr9, old9 = _read_table(lines, r"^##\s+9\.")
    drop_doc = bool(ctx.get("doc_agent_needed"))
    keep = [r for r in old9 if len(r) >= 4 and not r[2].startswith(AUTO_NOTE_PREFIX) and "{内容}" not in r[2]
            and r[2].strip() != "なし"
            and not (drop_doc and r[2].strip().startswith(DOC_AGENT_NOTE_PREFIXES))]
    auto = [["", "懸念", n, "保留"] for n in ctx["notes"]]
    merged = [[str(k + 1), r[1], r[2], r[3]] for k, r in enumerate([*keep, *auto])]
    if not merged:
        merged = [["1", "—", "なし", "—"]]
    _put("9", _replace_table(lines, r"^##\s+9\.", _table_lines(["#", "種別", "内容", "対応方針"], merged)))
    # 下調べ agent がテンプレートのまま残した資料名（§5.8 hypotheses・§6 funcmap・§8 cross）の {CR番号} を実 CR 番号にする
    text = re.sub(r"SPO-\{CR番号\}-(hypotheses|funcmap|cross)\.md", lambda m: f"SPO-{args.cr}-{m.group(1)}.md",
                  "\n".join(lines))
    return text, written, missing


# -- assemble-spo: document agent の入力 ------------------------------------------------------

def _doc_entry_points(work: Path, entry_points: str, adopted_seeds: list) -> list:
    """document agent に渡す ENTRY_POINTS: 人の指定（今回の --entry-points と work/doc-entry-points.json の前回までの累積）と
    採用した調査のシードの和集合を昇順に並べたもの。累積に書き戻すのは人の指定だけ（取り消した調査のシードを残さない）。"""
    acc = set(_split_csv(entry_points or ""))
    path = work / DOC_ENTRY_POINTS_FILE
    if path.is_file():
        try:
            prev = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            _err(f"{DOC_ENTRY_POINTS_FILE} を JSON として読めません: {path}（{e}）")
        if not isinstance(prev, list) or not all(isinstance(x, str) for x in prev):
            _err(f"{DOC_ENTRY_POINTS_FILE} の形式が不正です（文字列の配列）: {path}")
        acc |= set(prev)
    human = sorted(x for x in acc if x)
    _write_text(path, json.dumps(human, ensure_ascii=False, indent=1) + "\n")
    return sorted(set(human) | {x for x in adopted_seeds if x})


def _inputs_fingerprint(ledger_path: Path, summary_json, no_ripple: bool, crs_path: Path, entry_points: list,
                        request_log_path: Path = None, hypotheses_section: str = "",
                        hypotheses_file: Path = None, ripple_none: str = "") -> str:
    """document agent の入力の指紋（台帳・波紋調査の要約〔採用した調査の合算〕・初回の調査を作らない印の有無・
    「波紋調査なし」の種類と初回の調査の状態〔ripple_none。_ripple_none_kind〕・CRS・
    ENTRY_POINTS・依頼調査の記録・SPO §5.8 の本文〔--hypotheses-section-file〕・影響仮説のファイル〔--hypotheses-file〕の SHA-256）。
    依頼調査の記録・§5.8 の本文が無ければ空として扱う。影響仮説のファイルは、指定しなければ指紋の項目に入れず、
    指定したがファイルが無ければ空の内容の SHA-256 を入れる。"""
    h = hashlib.sha256()

    def _put(name: str, value: bytes) -> None:
        h.update(name.encode("utf-8") + b"\n" + value + b"\n")

    _put("ledger", ledger_path.read_bytes() if ledger_path.is_file() else b"")
    _put("ripple_summary", Path(summary_json).read_bytes() if summary_json else b"")
    _put("no_ripple", b"1" if no_ripple else b"0")
    _put("ripple_none", ripple_none.encode("utf-8"))
    _put("crs", crs_path.read_bytes())
    _put("entry_points", ",".join(entry_points).encode("utf-8"))
    _put("request_log", request_log_path.read_bytes() if request_log_path and request_log_path.is_file() else b"")
    _put("hypotheses_section", hypotheses_section.encode("utf-8"))
    if hypotheses_file is not None:
        content = hypotheses_file.read_bytes() if hypotheses_file.is_file() else b""
        _put("hypotheses_file", hashlib.sha256(content).hexdigest().encode("utf-8"))
    return h.hexdigest()


def _replace_hypotheses_section(lines: list, body: str) -> bool:
    """SPO §5.8（影響仮説）の見出しの下の、書き手のコメント・注記（`>` の行）の後を `body` で置き換える。
    見出しが無ければ False。"""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))
    import impact_hypotheses as IH
    i = _find_heading(lines, r"^###\s+" + re.escape(IH.SPO_SECTION_NUMBER) + r"(?![\d.])")
    if i is None:
        return False
    end = _block_end(lines, i)
    k = i + 1
    while k < end and (not lines[k].strip() or lines[k].lstrip().startswith(("<!--", ">"))):
        k += 1
    lines[k:end] = [*body.rstrip("\n").split("\n"), ""]
    # 注記と本文の間に空行を1つ置く
    if k > i + 1 and lines[k - 1].strip():
        lines.insert(k, "")
    return True


def _saved_fingerprint(work: Path) -> str:
    path = work / ASSEMBLE_INPUTS_FILE
    if not path.is_file():
        return ""
    try:
        return str(json.loads(path.read_text(encoding="utf-8")).get("fingerprint") or "")
    except (ValueError, AttributeError):
        return ""


def cmd_commit_assemble_inputs(args) -> None:
    """document agent の成功の後に、assemble-spo が返した入力の指紋を work/assemble-inputs.json に保存する。"""
    if not re.match(r"^[0-9a-f]{64}$", args.fingerprint or ""):
        _err(f"--fingerprint が SHA-256 の16進表記ではありません: {args.fingerprint}")
    path = Path(args.output_dir) / "work" / ASSEMBLE_INPUTS_FILE
    _write_text(path, json.dumps({"fingerprint": args.fingerprint}, ensure_ascii=False) + "\n")
    print(json.dumps({"ok": True, "file": str(path)}, ensure_ascii=False))


# -- assemble-spo ----------------------------------------------------------------------------

def _assemble_usage(args) -> None:
    """引数の組み合わせの検査（誤りは終了コード 2）。"""
    def _bad(msg: str) -> None:
        print(f"assemble-spo: {msg}", file=sys.stderr)
        sys.exit(EXIT_USAGE)

    if not args.repo_dir:
        _bad("--repo-dir が必要です（採用した調査の合算で組み立てる）")
    if not args.repo_path or not args.repo:
        _bad("--repo-path と --repo が必要です")
    if args.layout_only:
        if args.hypotheses_section_file:
            _bad("--hypotheses-section-file は --layout-only と併用できません")
        if args.hypotheses_file:
            _bad("--hypotheses-file は --layout-only と併用できません")
        if args.only == "seed-direct":
            if args.max_files is None:
                _bad("--layout-only --only seed-direct には --max-files が必要です")
            if args.files_file:
                _bad("--files-file は --only requested と併用してください")
        elif args.only == "requested":
            if not args.files_file:
                _bad("--layout-only --only requested には --files-file が必要です")
            if args.max_files is not None:
                _bad("--max-files は --only requested では受け付けません")
        else:
            _bad("--layout-only は --only seed-direct か --only requested と併用してください")
        return
    if args.only or args.max_files is not None or args.files_file:
        _bad("--only・--max-files・--files-file は --layout-only と併用してください")
    if args.crs_file is None or args.entry_points is None:
        _bad("--crs-file と --entry-points が必要です（--entry-points は空文字列でよい）")


def _file_outputs(plan: dict, targets: list, out_dir: Path) -> dict:
    """追加下調べの書き先 {ファイル: {"module", "output_file"}}（サブディレクトリ分割はサブモジュール資料、
    統合パスは work/module-drafts/{モジュール}.md）。"""
    by_mod = {m["module"]: m for m in plan["modules"]}
    out = {}
    for t in targets:
        m = by_mod.get(t["module"])
        if m is None:
            continue
        if m["mode"] == "subdir":
            path = out_dir / "modules" / t["module"] / f"{_sub_of(t['file'], m['dir'])}-spo.md"
        else:
            path = Path(m["output_files"][0])
        out[t["file"]] = {"module": t["module"], "output_file": str(path)}
    return out


def _write_module_ripple_sections(out_dir: Path, plan: dict, files_by_module: dict, ledger_files: set,
                                  ripple: bool, today: str, none_text: str = NO_RIPPLE_TEXT) -> list:
    """分割パス: 資料のある各モジュールの資料（サブディレクトリ分割はサブモジュール資料）に「波紋調査の結果」を書き、
    版を確定する（索引は版の確定だけ）。書いた資料のパスを返す。"""
    written = []
    modules_dir = out_dir / "modules"
    for m in plan["modules"]:
        name = m["module"]
        files = files_by_module.get(name, []) if ripple else None
        if m["mode"] == "subdir":
            docs = [(p, [fe for fe in files if _sub_of(fe["file"], m["dir"]) == p.name[:-len("-spo.md")]]
                     if files is not None else None)
                    for p in sorted((modules_dir / name).glob("*-spo.md"))]
            index = modules_dir / f"{name}-spo.md"
            if index.is_file():
                _write_text(index, _finalize_module_doc(index.read_text(encoding="utf-8"), today, ripple))
        else:
            doc = modules_dir / f"{name}-spo.md"
            docs = [(doc, files)] if doc.is_file() else []
        for path, fs in docs:
            text = _upsert_module_ripple(path.read_text(encoding="utf-8"), _module_ripple_body(fs, ledger_files, none_text))
            _write_text(path, _finalize_module_doc(text, today, ripple).rstrip("\n") + "\n")
            written.append(str(path))
    return written


def cmd_assemble_spo(args) -> None:
    """配置判定と SPO の組み立て。
    `--layout-only --only seed-direct`: 台帳と追加下調べの対象（シードの直接参照のうち台帳に無いもの。累計の上限まで）で
    配置判定・統合→分割の移し替え・サブディレクトリ分割を行い、追加下調べの書き先（file_outputs）を返す。
    指定なし: 台帳のファイルだけで配置を判定し、統合パスのモジュール資料の差し込み、モジュール資料の「波紋調査の結果」、
    SPO・モジュール資料の版の確定、SPO サマリーのスクリプトが書く欄（§1・§1.x・§5.0・§5.1・§5.2・§5.5・§8・§9）を書く。
    `--hypotheses-section-file` があれば §5.8（影響仮説）の注記の後をその内容で置き換え、入力の指紋に含める。
    `--hypotheses-file` があれば影響仮説のファイルの内容を入力の指紋に含め、変わる事実の対象の関数を §5.1 で「変更必要」にする
    （ファイルが無ければ使わない。書式の誤りは exit 1）。
    `--repo-dir` の採用した調査の合算で組み立てる（採用した調査が0件なら波紋調査なしとして書く。`work/no-ripple.json`・
    `work/ripple-unavailable.json` の有無と初回の調査の状態で文言を書き分ける〔_ripple_none_kind〕。初回の波紋調査を実行できなかった・
    途中の repo は、採用した調査があっても §5.0 の注記と §9 の自動転記の行を書く）。合算の要約は `{repo-dir}/work/ripple-summary.json`（ripple-summary --repo-dir の出力）。
    LLM が書く欄は変えない。
    document agent に渡す ENTRY_POINTS（doc_entry_points）と入力の指紋（inputs_fingerprint・inputs_changed）、document agent の
    起動の要否（doc_agent_needed: inputs_changed が真、または SPO-{CR}-funcmap.md が無い）を返す（指紋の保存は commit-assemble-inputs が行う）。
    doc_agent_needed が真なら §9 の document agent の行（DOC_AGENT_NOTE_PREFIXES で始まる行）を消す（agent が作り直す）。"""
    _assemble_usage(args)
    out_dir = Path(args.output_dir)
    work = out_dir / "work"
    ledger_path = work / "documented-files.md"
    memo_path = work / "observation-memo.md"
    assign_path = work / "module-assignments.json"
    repo_dir = Path(args.repo_dir)
    merged = _load_adopted(repo_dir, args.repo_path)
    data = {**merged["data"], "repo_path": merged["data"].get("repo_path") or args.repo_path,
            "repo": merged["data"].get("repo") or args.repo}
    ripple = bool(merged["runs"])
    repo_path = data.get("repo_path") or ""
    ledger, pairs, _all_targets, ledger_files = _doc_plan(data, ledger_path if ledger_path.is_file() else None,
                                                          assign_path if assign_path.is_file() else None)
    if args.layout_only and args.only == "requested":
        req = _load_request_files(Path(args.files_file))
        data = {**data, "repo_path": req["repo_path"] or repo_path}
        targets = []
        for f in req["files"]:
            name, d = f["module"], f["module_dir"]
            other = next((n for n, pd in pairs.items() if pd == d and n != name), None)
            if (name in pairs and pairs[name] != d) or other is not None:
                _err(f"依頼調査のモジュール `{name}`（`{d}`）が今のモジュールの組と衝突します"
                     f"（{f'`{name}` は `{pairs[name]}`' if name in pairs and pairs[name] != d else f'`{d}` は `{other}`'}）。"
                     "同じ依頼を doc-request からやり直してください")
            pairs[name] = d
            targets.append({"file": f["file"], "confidence": "", "module": name, "module_dir": d})
        plan = _apply_layout(args, data, out_dir, pairs, ledger_files, targets)
        print(json.dumps({"ok": True, **plan, "file_outputs": _file_outputs(plan, targets, out_dir)}, ensure_ascii=False))
        return
    if args.layout_only:
        reviewed = _parse_gap_reviewed(work / GAP_REVIEWED_FILE, repo_path)
        taken, over = _seed_direct_gap(data, ledger, reviewed, args.max_files)
        hm = _confirmed_files(data)
        targets = []
        for f in taken:
            module, module_dir = _longest_module(f, pairs)
            targets.append({"file": f, "confidence": hm.get(f, ""), "module": module, "module_dir": module_dir})
        bad = [t["file"] for t in targets if not t["module"]]
        if bad:
            _err("どのモジュールにも属さない追加下調べの対象があります（doc-targets --auto-assign を先に実行してください）: "
                 + ", ".join(bad[:10]))
        plan = _apply_layout(args, data, out_dir, pairs, ledger_files, targets)
        print(json.dumps({"ok": True, **plan, "file_outputs": _file_outputs(plan, targets, out_dir),
                          "over_limit_files": over}, ensure_ascii=False))
        return

    crs_path = Path(args.crs_file)
    if not crs_path.is_file():
        _err(f"CRS が見つかりません: {crs_path}")
    summary_path = repo_dir / "work" / "ripple-summary.json"
    if not summary_path.is_file():
        _err(f"ripple-summary の JSON が見つかりません（ripple-summary --repo-dir を先に実行してください）: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if ripple else None
    sweeps = []
    for info in merged["runs"]:
        sp = _run_dir(repo_dir, info["run"]) / "work" / "verify-sweep.json"
        sweep = None
        if sp.is_file():
            try:
                sweep = json.loads(sp.read_text(encoding="utf-8"))
            except ValueError as e:
                _err(f"verify-sweep の JSON を読めません: {sp}（{e}）")
        sweeps.append((info["run"], sweep))
    mark = (work / NO_RIPPLE_MARK).is_file()
    none_kind, initial_state = _ripple_none_kind(repo_dir, work)
    ripple_none = _ripple_none_texts(none_kind, initial_state, args.cr, data.get("repo") or args.repo or "")
    none_text = ripple_none["text"]

    plan = _apply_layout(args, data, out_dir, pairs, ledger_files, [])
    layout = plan["layout"]
    spo, _modules_dir, drafts_dir = _spo_state_paths(out_dir, args.cr)
    tpl_text = Path(args.summary_template).read_text(encoding="utf-8")
    if spo.is_file():
        text = spo.read_text(encoding="utf-8")
    else:
        text = tpl_text.replace("{CR番号}", args.cr).replace("{YYYY-MM-DD}", args.today)
    text = _finalize_spo_header(text, args.today, ripple)
    lines = text.split("\n")
    files_by_module = {m["name"]: m["files"] for m in summary["modules"]} if ripple else {}

    # 統合パス: モジュール資料（work/module-drafts）を §2.A… へ差し込み、各節に「波紋調査の結果」を付ける
    letters, missing_drafts, used_drafts = {}, [], []
    if layout == "integrated":
        # 抜き出しの後に §2.A… が変わっていれば、下書きで置き換えずに止まる（人の修正を黙って失わない）
        _check_draft_record(drafts_dir, lines, {s["name"]: s for s in _module_sections(lines)})
        existing = {s["name"]: _normalize_draft("\n".join(_section_body(lines, s)), "A") for s in _module_sections(lines)}
        drafts = {}
        for name in {m["module"] for m in plan["modules"]}:
            d = drafts_dir / f"{name}.md"
            if d.is_file():
                drafts[name] = d.read_text(encoding="utf-8")
                used_drafts.append(d)
            elif name not in existing:
                missing_drafts.append(name)
        names = sorted(set(existing) | set(drafts))
        if len(names) > 26:
            _err(f"統合パスのモジュール数が多すぎます（{len(names)}）。分割パスにしてください")
        for sec in sorted(_module_sections(lines), key=lambda s: -s["start"]):
            del lines[sec["start"]:sec["end"]]
        blocks = []
        for n, name in enumerate(names):
            letters[name] = _letter_name(n)
            body = _normalize_draft(drafts[name], letters[name]) if name in drafts else \
                [re.sub(r"(^#{3,4}\s+2\.)A(\.)", lambda m: m.group(1) + letters[name] + m.group(2), ln) for ln in existing[name]]
            ripple_body = _module_ripple_body(files_by_module.get(name, []) if ripple else None, ledger_files, none_text)
            # 節の順は 2.X.8 → 2.X.9（波紋調査の結果）→ 2.X.10（追加調査〔依頼調査〕）
            body, appended = _split_append_section(body)
            blocks += [f"## 2.{letters[name]}. {name}", "", *body, "",
                       f"### 2.{letters[name]}.9 {MODULE_RIPPLE_TITLE}", WRITER_SCRIPT_COMMENT, "", *ripple_body, "",
                       *([*appended, ""] if appended else []), "---", ""]
        if blocks:
            i3 = _find_heading(lines, r"^##\s+3\.")
            at = i3 if i3 is not None else len(lines)
            lines[at:at] = blocks
        module_docs = []
    else:
        module_docs = _write_module_ripple_sections(out_dir, plan, files_by_module, ledger_files, ripple, args.today,
                                                    none_text)

    notes = []
    multi = len(merged["log_texts"]) > 1
    for run, log_text in merged["log_texts"]:
        run_notes = _prelim_log_notes(log_text)
        if multi:
            run_notes = [n.replace(AUTO_NOTE_PREFIX, f"{AUTO_NOTE_PREFIX} 〔{run}〕", 1) for n in run_notes]
        notes += run_notes
    if ripple:
        notes += _ripple_notes(summary, sweeps)
    if ripple_none["auto"]:
        notes.append(f"{AUTO_NOTE_PREFIX} {ripple_none['auto']}")
    exclude_patterns = _split_csv(args.exclude or "")
    ctx = {"layout": layout, "letters": letters, "pairs": pairs, "ledger": ledger,
           "documented_modules": {e["module"] for e in ledger}, "exclude_patterns": exclude_patterns,
           "testability": _memo_testability(memo_path), "notes": notes,
           # 追加下調べが関係なしと判断し、その後も資料になっていないファイル
           "gap_reviewed": {r["file"] for r in (summary or {}).get("gap_reviewed_files") or []} - ledger_files,
           "runs": merged["runs"], "ripple_none": ripple_none,
           "fact_funcs": _load_fact_functions(args.hypotheses_file)}
    # 入力の指紋と document agent の起動の要否は §9 を組み立てる前に求める（§9 の document agent の行を消すかを決めるため）
    hyp_section = ""
    if args.hypotheses_section_file:
        try:
            hyp_section = Path(args.hypotheses_section_file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            _err(f"--hypotheses-section-file を読めません: {args.hypotheses_section_file}（{e}）")
    adopted_seeds = []
    for info in merged["runs"]:
        adopted_seeds += info["entry_point_symbols"] if info["run"] == RUN_INITIAL else info["seeds"]
    entry_points = _doc_entry_points(work, args.entry_points, adopted_seeds)
    fingerprint = _inputs_fingerprint(ledger_path, summary_path, mark, crs_path, entry_points,
                                      work / DOC_REQUEST_LOG_FILE, hyp_section,
                                      Path(args.hypotheses_file) if args.hypotheses_file else None,
                                      f"{none_kind}:{initial_state}")
    inputs_changed = fingerprint != _saved_fingerprint(work)
    doc_agent_needed = inputs_changed or not (out_dir / f"SPO-{args.cr}-funcmap.md").is_file()
    ctx["doc_agent_needed"] = doc_agent_needed
    if doc_agent_needed:
        _mark_llm_rewrite(out_dir)
    new_text, written, missing = _assemble_summary("\n".join(lines), summary, data, args, ctx)
    if args.hypotheses_section_file:
        spo_lines = new_text.split("\n")
        if _replace_hypotheses_section(spo_lines, hyp_section):
            written.append("5.8")
        else:
            missing.append("5.8")
        new_text = "\n".join(spo_lines)
    _write_text(spo, new_text.rstrip("\n") + "\n")
    # 差し込んだ下書きと記録の行は、SPO の書き込みに成功した後に削除する（次の --layout-only はそのときの §2.A… から抜き出し直す）
    _remove_drafts(drafts_dir, [d.name[:-len(".md")] for d in used_drafts])

    if args.metrics:
        line = {"event": "specout_doc_summary", "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "repo": data.get("repo") or args.repo or "", "ripple": ripple,
                "adopted_runs": [i["run"] for i in merged["runs"]],
                "prelim_file_count": sum(1 for e in ledger if e["phase"] == LEDGER_PHASE_PRELIM),
                "additional_file_count": sum(1 for e in ledger if e["phase"] == LEDGER_PHASE_ADDITIONAL),
                "requested_file_count": sum(1 for e in ledger if e["phase"] == LEDGER_PHASE_REQUESTED)}
        if ripple:
            gaps = summary.get("prelim_gap_files") or []
            line.update({"seed_direct_file_count": summary.get("seed_direct_file_count", 0),
                         "prelim_gap_count": len(gaps),
                         "gap_over_limit_count": sum(1 for g in gaps if g.get("reason") == GAP_OVER_LIMIT),
                         "gap_reviewed_unrelated_count": len(summary.get("gap_reviewed_files") or [])})
        Path(args.metrics).parent.mkdir(parents=True, exist_ok=True)
        with open(args.metrics, "a", encoding="utf-8", newline="\n") as mf:
            mf.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(json.dumps({"ok": True, **plan, "ripple": ripple, "adopted_runs": [i["run"] for i in merged["runs"]],
                      "sections_written": written, "sections_missing": missing, "missing_drafts": sorted(missing_drafts),
                      "module_docs_written": module_docs, "spo_file": str(spo),
                      "doc_entry_points": entry_points, "inputs_fingerprint": fingerprint,
                      "inputs_changed": inputs_changed, "doc_agent_needed": doc_agent_needed,
                      "pattern_override_files": sorted(e["file"] for e in _pattern_override_rows(ledger, exclude_patterns)),
                      "gap_reviewed_files": sorted(ctx["gap_reviewed"])},
                     ensure_ascii=False))


# -- 依頼調査（/xddp-investigate document・suggest） ---------------------------------------------
# 人の依頼でファイル・モジュールを資料にする。対象の展開・候補の順位・追記の検査・記録はスクリプト、資料は下調べのエージェントが書く。

REQUEST_MODE_NEW = "new"
REQUEST_MODE_APPEND = "append"
REQUEST_MODE_LABELS = {REQUEST_MODE_NEW: "新規", REQUEST_MODE_APPEND: "追記"}
DOC_REQUEST_LOG_COLUMNS = ("日付", "種別", "ファイル", "観点")
DOC_REQUEST_LOG_HEAD = ["# 依頼調査の記録", "",
                        "> `/xddp-investigate document` で資料にしたファイル。`specout_bfs.py doc-request-record` だけが書く（手で直さない）。",
                        "", _md_row(list(DOC_REQUEST_LOG_COLUMNS)), "|" + "|".join("---" for _ in DOC_REQUEST_LOG_COLUMNS) + "|"]
APPEND_BACKUP_DIR = "doc-append-backup"
APPEND_BACKUP_MANIFEST = "manifest.json"
EXIT_APPEND_RESTORED = 3
EXIT_APPEND_BACKUP_LEFT = 4
BINARY_SNIFF_BYTES = 8192
NO_EXT_LABEL = "（なし）"
FOCUS_SUMMARY_MAX = 80


def _is_binary_file(path: Path) -> bool:
    """先頭 8 KiB に NUL バイトを含むか（読めないファイルもバイナリとみなす）。"""
    try:
        with open(path, "rb") as f:
            return b"\0" in f.read(BINARY_SNIFF_BYTES)
    except OSError:
        return True


def _finish_running(repo_dir: Path) -> bool:
    path = _finish_record_path(repo_dir)
    if not path.is_file():
        return False
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("status") == "running"
    except (ValueError, AttributeError):
        return False


def _parse_request_log(path: Path, repo_path: str = "") -> list:
    """依頼調査の記録（work/doc-request-log.md）。無ければ []。書式不正は exit 1。戻り値: [{"date","kind","file","focus"}]"""
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").split("\n")
    header, rows = _md_table_in(lines, 0, len(lines))
    if header is None or tuple(header) != DOC_REQUEST_LOG_COLUMNS:
        _err(f"依頼調査の記録の書式が不正です: {path}\n表の見出し行 `| {' | '.join(DOC_REQUEST_LOG_COLUMNS)} |` がありません")
    out = []
    for idx, cells in rows:
        if len(cells) != len(DOC_REQUEST_LOG_COLUMNS) or cells[1].strip() not in REQUEST_MODE_LABELS.values():
            _err(f"依頼調査の記録の書式が不正です: {path}\n{idx + 1}行目: {lines[idx].strip()}")
        out.append({"date": cells[0].strip(), "kind": cells[1].strip(), "file": _norm_path(cells[2], repo_path),
                    "focus": cells[3].strip()})
    return out


def _load_request_files(path: Path) -> dict:
    """doc-request の --out の JSON（{"repo_path", "files", "batches"}）。無い・壊れていれば exit 1。"""
    if not path.is_file():
        _err(f"依頼調査の対象のファイルが見つかりません（doc-request を先に実行してください）: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"依頼調査の対象のファイルを JSON として読めません: {path}（{e}）")
    if not isinstance(data, dict) or not isinstance(data.get("files"), list) or not all(
            isinstance(f, dict) and all(isinstance(f.get(k), str) for k in ("file", "module", "module_dir", "mode"))
            for f in data["files"]) or not isinstance(data.get("batches"), list):
        _err(f'依頼調査の対象のファイルの形式が不正です（{{"repo_path", "files": [...], "batches": [...]}}）: {path}')
    data.setdefault("repo_path", "")
    return data


def _read_path_list(path: Path, repo_path: str) -> list:
    """1行1パスのファイルを読む（空行は飛ばす。前後の空白とバッククォートを除き、REPO_PATH 相対に正規化する）。"""
    if not path.is_file():
        _err(f"ファイルが見つかりません: {path}")
    out = []
    for raw in path.read_text(encoding="utf-8").split("\n"):
        v = _strip_code(raw)
        if v:
            out.append(_norm_path(v, repo_path))
    return list(dict.fromkeys(out))


def _request_pairs(repo_dir: Path, repo_path: str, merged: dict) -> tuple:
    """依頼調査・候補の算出が使うモジュールの組（台帳＋module-assignments.json＋合算の確定ファイルの自動の割り当て〔書かない〕）。
    戻り値: (台帳の行, 組, 判断の記録の行)"""
    work = repo_dir / "work"
    ledger_path = work / LEDGER_FILE
    ledger = _parse_ledger(ledger_path, repo_path)
    ledger_pairs = _check_ledger(ledger, ledger_path)
    assign_path = work / "module-assignments.json"
    assigned = _check_module_assignments(assign_path, ledger_pairs, repo_path, ledger)
    reviewed = _parse_gap_reviewed(work / GAP_REVIEWED_FILE, repo_path)
    pairs = {**ledger_pairs, **assigned}
    confirmed = sorted(_confirmed_files(merged["data"]))
    unassigned = [f for f in confirmed if not _longest_module(f, pairs)[0]]
    pairs.update(_plan_auto_assign(unassigned, pairs, assign_path))
    return ledger, pairs, reviewed


def _dir_patterns(patterns: list) -> list:
    return [p for p in patterns if (p or "").strip().endswith("/")]


def _matched_patterns(rel: str, patterns: list) -> list:
    return [p for p in patterns if _is_excluded(rel, [p])]


def cmd_doc_request(args) -> None:
    """人が依頼した対象（ファイル・ディレクトリ・モジュール名）を資料にするファイルへ展開し、モジュール・書き先の単位
    （バッチ）を決めて --out に書く。module-assignments.json は書かない。SPO の仕上げが途中なら exit 1。"""
    repo_dir = Path(args.repo_dir)
    work = repo_dir / "work"
    if _finish_running(repo_dir):
        _err("SPO の仕上げが途中です（work/specout-finish.json が running）。先に SPO の仕上げを終えてください")
    repo_path = args.repo_path
    root = Path(repo_path)
    merged = _load_adopted(repo_dir, repo_path)
    ledger, pairs, reviewed = _request_pairs(repo_dir, repo_path, merged)
    ledger_by_file = {e["file"]: e for e in ledger}
    reviewed_by_file = {r["file"]: r["reason"] for r in reviewed}
    patterns = _split_csv(args.exclude or "")
    include_ext = _split_csv(args.include_ext or "")
    confirmed = merged["data"]["confirmed_files"]

    all_files = None

    def _repo_files() -> list:
        nonlocal all_files
        if all_files is None:
            all_files = list_repo_files(repo_path, [], None)
        return all_files

    targets_path = Path(args.targets_file)
    if not targets_path.is_file():
        _err(f"依頼の対象のファイルが見つかりません: {targets_path}")
    included, overridden, excluded, binary, skipped_ext, not_found = [], set(), set(), [], [], []
    for raw in targets_path.read_text(encoding="utf-8").split("\n"):
        value = _strip_code(raw)
        if not value:
            continue
        rel = _norm_path(value, repo_path)
        if os.path.isabs(rel) or rel == ".." or rel.startswith("../") or "\0" in rel:
            _err(f"依頼の対象がリポジトリの外を指しています: {raw.strip()}（{targets_path}）")
        path = root / rel
        if rel != "." and path.is_file():
            if _matched_patterns(rel, patterns):
                overridden.add(rel)
            included.append(rel)
            continue
        if path.is_dir():
            scope_files = [f for f in _repo_files() if rel == "." or f.startswith(rel + "/")]
        elif MODULE_NAME_RE.match(value) and value in pairs:
            rel = pairs[value]
            scope_files = [f for f in _repo_files() if _file_under(f, rel) and _longest_module(f, pairs)[0] == value]
        else:
            not_found.append(value)
            continue
        # 名指ししたディレクトリそのものが一致する除外パターン（ディレクトリのパターンだけ）は、その配下に適用しない
        named = _matched_patterns(f"{rel}/_", _dir_patterns(patterns)) if rel != "." else []
        rest = [p for p in patterns if p not in named]
        for f in scope_files:
            if _is_excluded(f, rest):
                excluded.add(f)
                continue
            if include_ext and not any(f.endswith(ext) for ext in include_ext):
                skipped_ext.append(f)
                continue
            if _is_binary_file(root / f):
                binary.append(f)
                continue
            if named and _is_excluded(f, named):
                overridden.add(f)
            included.append(f)
    included = list(dict.fromkeys(included))
    inc_set = set(included)

    append = _read_path_list(Path(args.append_file), repo_path) if args.append_file else []
    missing = [f for f in append if f not in ledger_by_file]
    if missing:
        _err("--append-file に台帳に無いファイルがあります（追記は資料のあるファイルだけ）: " + ", ".join(missing[:10]))
    log = _parse_request_log(work / DOC_REQUEST_LOG_FILE, repo_path)
    appended_on = {}
    for row in log:
        if row["kind"] == REQUEST_MODE_LABELS[REQUEST_MODE_APPEND]:
            appended_on[row["file"]] = max(appended_on.get(row["file"], ""), row["date"])

    def _order(f: str) -> tuple:
        info = confirmed.get(f)
        rank = 2 if info is None else (0 if (info or {}).get("identity") == LV.IDENTITY_RESOLVED else 1)
        return rank, f

    new_files = [f for f in included if f not in ledger_by_file]
    already = [f for f in included if f in ledger_by_file and f not in append]
    unassigned = [f for f in sorted(new_files) if not _longest_module(f, pairs)[0]]
    new_pairs = _plan_auto_assign(unassigned, pairs, work / "module-assignments.json")
    pairs_all = {**pairs, **new_pairs}
    files = []
    for f in sorted(new_files, key=_order):
        name, d = _longest_module(f, pairs_all)
        files.append({"file": f, "module": name, "module_dir": d, "mode": REQUEST_MODE_NEW})
    for f in sorted(append, key=_order):
        e = ledger_by_file[f]
        files.append({"file": f, "module": e["module"], "module_dir": e["module_dir"], "mode": REQUEST_MODE_APPEND})
    for item in files:
        info = confirmed.get(item["file"])
        item["confirmed"] = info is not None
        item["identity"] = (info or {}).get("identity") or (LV.IDENTITY_NAME_ONLY if info is not None else "")
        item["gap_reviewed"] = item["file"] in reviewed_by_file

    batches = []
    for mode in (REQUEST_MODE_NEW, REQUEST_MODE_APPEND):
        by_mod = {}
        for item in files:
            if item["mode"] == mode:
                by_mod.setdefault(item["module"], []).append(item["file"])
        for _name, fs in by_mod.items():
            for k in range(0, len(fs), max(1, args.batch_size)):
                batches.append({"mode": mode, "module": _name, "files": fs[k:k + max(1, args.batch_size)]})
    _write_text(Path(args.out), json.dumps({"repo_path": repo_path, "files": files, "batches": batches},
                                           ensure_ascii=False, indent=1) + "\n")

    concerns = []
    for item in files:
        c = {}
        if item["confirmed"] and item["identity"] != LV.IDENTITY_RESOLVED:
            c["name_only"] = True
        if item["gap_reviewed"]:
            c.update({"gap_reviewed": True, "gap_reason": reviewed_by_file[item["file"]]})
        if c:
            concerns.append({"file": item["file"], **c})
    ext_counts = {}
    for item in files:
        ext = posixpath.splitext(item["file"])[1] or NO_EXT_LABEL
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
    mods = {}
    for item in files:
        m = mods.setdefault(item["module"], {"module": item["module"], "module_dir": item["module_dir"],
                                             "file_count": 0, "new_module": item["module"] in new_pairs})
        m["file_count"] += 1
    print(json.dumps({
        "ok": True, "file_count": len(files), "over_soft_limit": len(files) > args.soft_limit,
        "modules": list(mods.values()), "ext_counts": dict(sorted(ext_counts.items())),
        "pattern_overridden": sorted(f for f in overridden if f in {i["file"] for i in files}),
        "concerns": concerns, "not_found": not_found, "excluded": sorted(excluded - inc_set),
        "skipped_binary": sorted(set(binary) - inc_set), "skipped_ext": sorted(set(skipped_ext) - inc_set),
        "already_documented": [{"file": f, "module": ledger_by_file[f]["module"], "appended_on": appended_on.get(f, "")}
                               for f in already],
        "batch_count": len(batches), "out": str(args.out),
    }, ensure_ascii=False))


def cmd_doc_suggest(args) -> None:
    """資料にする候補（資料の無いモジュール）を採用した調査の合算・台帳・module-assignments.json・判断の記録から算出する
    （ripple-summary.json は読まない）。並び: シードの直接参照で台帳にも判断の記録にも無いファイルを持つもの（その数の多い順）
    → （確定ファイル数 − 名前の一致のみ）の多い順 → 最も浅い到達波 → 名前。名前の一致のみが全部のモジュールは最後。"""
    repo_dir = Path(args.repo_dir)
    merged = _load_adopted(repo_dir)
    if not merged["runs"]:
        print(json.dumps({"ok": True, "candidates": [], "reason": "no-adopted-runs"}, ensure_ascii=False))
        return
    data = merged["data"]
    repo_path = data.get("repo_path") or ""
    ledger, pairs, reviewed = _request_pairs(repo_dir, repo_path, merged)
    patterns = _split_csv(args.exclude or "")
    override = {id(e) for e in _pattern_override_rows(ledger, patterns)}
    documented = {e["module"] for e in ledger if id(e) not in override}
    ledger_files = {e["file"] for e in ledger}
    reviewed_files = {r["file"] for r in reviewed}
    seed_direct = set(data.get("seed_direct_files") or [])
    mods = {}
    for f, info in sorted(data["confirmed_files"].items()):
        name, d = _longest_module(f, pairs)
        if not name or name in documented:
            continue
        m = mods.setdefault(name, {"module": name, "module_dir": d, "confirmed_count": 0, "name_only_count": 0,
                                   "min_wave": None, "seed_direct_count": 0, "seed_direct_gap": 0, "runs": []})
        m["confirmed_count"] += 1
        if (info or {}).get("identity") != LV.IDENTITY_RESOLVED:
            m["name_only_count"] += 1
        w = int((info or {}).get("wave", 0))
        m["min_wave"] = w if m["min_wave"] is None else min(m["min_wave"], w)
        if f in seed_direct:
            m["seed_direct_count"] += 1
            if f not in ledger_files and f not in reviewed_files:
                m["seed_direct_gap"] += 1
        for r in (info or {}).get("runs") or []:
            if r not in m["runs"]:
                m["runs"].append(r)
    order = sorted(mods.values(), key=lambda m: (
        1 if m["name_only_count"] == m["confirmed_count"] else 0, 0 if m["seed_direct_gap"] else 1,
        -m["seed_direct_gap"], -(m["confirmed_count"] - m["name_only_count"]), m["min_wave"], m["module"]))
    print(json.dumps({"ok": True, "candidates": order[:max(0, args.limit)], "candidate_count": len(order)},
                     ensure_ascii=False))


# 追記の検査（doc-append-check）: 写しの置き場は work/doc-append-backup/。目録に書き先・観察メモ・台帳の写しと、
# 写しの時点の work/specout-finish.json の SHA-256 を記録する。

def _backup_dir(repo_dir: Path) -> Path:
    return repo_dir / "work" / APPEND_BACKUP_DIR


def _load_backup_manifest(repo_dir: Path):
    path = _backup_dir(repo_dir) / APPEND_BACKUP_MANIFEST
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        _err(f"追記の写しの目録を JSON として読めません: {path}（{e}）")
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        _err(f"追記の写しの目録の形式が不正です: {path}")
    return data


def _restore_backup(repo_dir: Path, manifest: dict) -> None:
    """写しから書き先・観察メモ・台帳を戻し、写しを消す（写しの時点に無かったファイルは消す）。"""
    bdir = _backup_dir(repo_dir)
    for e in manifest["entries"]:
        target = Path(e["path"])
        if e.get("copy"):
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(bdir / e["copy"], target)
        elif target.is_file():
            target.unlink()
    shutil.rmtree(bdir)


def _is_subsequence(old: list, new: list) -> int:
    """`old` の全行が `new` に同じ順で残っているか（先頭からの貪欲な照合）。残っていれば -1、無ければ最初に見つからない
    `old` の行のインデックス。"""
    k = 0
    for ln in new:
        if k < len(old) and ln == old[k]:
            k += 1
    return -1 if k == len(old) else k


def _strip_version_line(lines: list) -> list:
    """文書ヘッダ（最初の `---` の行の前）の `**版数：**` の行を除く（版の更新は資料の状態の規則で許す）。"""
    head_end = next((k for k, ln in enumerate(lines) if ln.strip() == "---"), len(lines))
    return [ln for k, ln in enumerate(lines) if not (k < head_end and ln.startswith("**版数："))]


def _allowed_append_lines(lines: list) -> set:
    """追記してよい行のインデックス（追記の節の中と、`## 5. 変更履歴` の表の行）。"""
    allowed = set()
    for heading_re in (APPEND_HEADING_SPLIT_RE, APPEND_HEADING_INTEGRATED_RE):
        span = _append_section_span(lines, heading_re)
        if span is not None:
            allowed |= set(range(span[0], span[1]))
    h = _find_heading(lines, r"^##\s+5\.\s*変更履歴")
    if h is not None:
        allowed |= {k for k in range(h + 1, _block_end(lines, h)) if lines[k].strip().startswith("|")}
    return allowed


def _append_violation(old_text: str, new_text: str):
    """書き先の追記の検査。違反があれば理由（文字列）、無ければ None。"""
    old = _strip_version_line(old_text.split("\n"))
    new = _strip_version_line(new_text.split("\n"))
    k = _is_subsequence(old, new)
    if k >= 0:
        return f"既存の行が変わったか消えています（写しの {k + 1} 行目付近: {old[k][:80]!r}）"
    allowed = _allowed_append_lines(new)
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for tag, _i1, _i2, j1, j2 in sm.get_opcodes():
        if tag not in ("insert", "replace"):
            continue
        for j in range(j1, j2):
            if new[j].strip() and j not in allowed:
                return f"追記の節・変更履歴の表の外に行が加わっています（{j + 1} 行目付近: {new[j][:80]!r}）"
    return None


def cmd_doc_append_check(args) -> None:
    """依頼調査の追記の写しと検査。snapshot（写す。前回の写しが残っていれば exit 4）／verify（検査。満たさなければ・--restore なら
    元に戻して exit 3）／restore（台帳と SPO の仕上げの記録が写しの時点と同じときだけ戻す。違えば exit 1）／discard（写しを消す）。"""
    repo_dir = Path(args.repo_dir)
    work = repo_dir / "work"
    bdir = _backup_dir(repo_dir)
    finish_sha = _file_sha256(_finish_record_path(repo_dir))
    if args.action == "discard":
        existed = bdir.exists()
        if existed:
            shutil.rmtree(bdir)
        print(json.dumps({"ok": True, "discarded": existed}, ensure_ascii=False))
        return
    if args.action == "snapshot":
        if bdir.exists():
            manifest = None
            try:
                manifest = _load_backup_manifest(repo_dir)
            except SystemExit:
                manifest = None
            print(json.dumps({"ok": False, "backup_left": True, "created": (manifest or {}).get("created", ""),
                              "files": [e["path"] for e in (manifest or {}).get("entries", [])]}, ensure_ascii=False))
            sys.exit(EXIT_APPEND_BACKUP_LEFT)
        if not args.files_file or not args.layout or args.batch is None:
            print("doc-append-check snapshot: --files-file・--layout・--batch が必要です", file=sys.stderr)
            sys.exit(EXIT_USAGE)
        req = _load_request_files(Path(args.files_file))
        if not 0 <= args.batch < len(req["batches"]):
            _err(f"--batch {args.batch} がありません（バッチは {len(req['batches'])} 件）")
        batch = req["batches"][args.batch]
        if batch.get("mode") != REQUEST_MODE_APPEND:
            _err(f"バッチ {args.batch} は追記のバッチではありません")
        layout_path = Path(args.layout)
        try:
            outputs = json.loads(layout_path.read_text(encoding="utf-8")).get("file_outputs") or {}
        except (OSError, ValueError, AttributeError) as e:
            _err(f"書き先の決定の結果を読めません: {layout_path}（{e}）")
        targets = []
        for f in batch["files"]:
            if f not in outputs:
                _err(f"書き先の決定の結果に {f} がありません: {layout_path}")
            out_file = outputs[f]["output_file"]
            if not Path(out_file).is_file():
                _err(f"追記の書き先がありません: {out_file}（{f}）")
            if out_file not in targets:
                targets.append(out_file)
        bdir.mkdir(parents=True)
        entries = []
        for k, p in enumerate([*targets, str(work / MEMO_FILE), str(work / LEDGER_FILE)]):
            src = Path(p)
            copy = None
            if src.is_file():
                copy = f"{k:03d}-{src.name}"
                shutil.copyfile(src, bdir / copy)
            entries.append({"path": p, "copy": copy, "kind": "target" if k < len(targets) else
                            ("memo" if p.endswith(MEMO_FILE) else "ledger")})
        manifest = {"created": _now_seconds(), "batch": args.batch, "finish_sha256": finish_sha, "entries": entries}
        _write_text(bdir / APPEND_BACKUP_MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")
        print(json.dumps({"ok": True, "backup": str(bdir), "files": [e["path"] for e in entries]}, ensure_ascii=False))
        return
    manifest = _load_backup_manifest(repo_dir)
    if manifest is None:
        _err(f"追記の写しがありません: {bdir}")
    if args.action == "restore":
        ledger_entry = next((e for e in manifest["entries"] if e.get("kind") == "ledger"), None)
        ledger_now = work / LEDGER_FILE
        same_ledger = ledger_entry is not None and (
            (ledger_entry["copy"] is None and not ledger_now.is_file())
            or (ledger_entry["copy"] is not None and ledger_now.is_file()
                and (bdir / ledger_entry["copy"]).read_bytes() == ledger_now.read_bytes()))
        if not same_ledger or manifest.get("finish_sha256", "") != finish_sha:
            _err(f"写しの後に台帳・SPO の仕上げが変わっています。`{bdir}` と今のファイルを見比べて人が直し、"
                 "`doc-append-check discard` で写しを消してください")
        _restore_backup(repo_dir, manifest)
        print(json.dumps({"ok": True, "restored": [e["path"] for e in manifest["entries"]]}, ensure_ascii=False))
        return
    # verify
    reasons = []
    if args.restore:
        reasons.append("呼び出し元の指定（エージェントが OK を返さなかった）")
    else:
        for e in manifest["entries"]:
            path = Path(e["path"])
            old = (bdir / e["copy"]).read_text(encoding="utf-8") if e.get("copy") else None
            new = path.read_text(encoding="utf-8") if path.is_file() else None
            kind = e.get("kind")
            if kind == "ledger":
                if old != new:
                    reasons.append(f"台帳が変わっています: {path}")
            elif old is None:
                if new is not None and kind == "target":
                    reasons.append(f"追記の書き先が写しの時点にありませんでした: {path}")
            elif new is None:
                reasons.append(f"ファイルが消えています: {path}")
            elif kind == "memo":
                k = _is_subsequence(old.split("\n"), new.split("\n"))
                if k >= 0:
                    reasons.append(f"観察メモの既存の行が変わったか消えています: {path}（写しの {k + 1} 行目付近）")
            else:
                why = _append_violation(old, new)
                if why:
                    reasons.append(f"{path}: {why}")
    if reasons:
        _restore_backup(repo_dir, manifest)
        print("追記の前の状態に戻しました:\n" + "\n".join(reasons), file=sys.stderr)
        sys.exit(EXIT_APPEND_RESTORED)
    shutil.rmtree(bdir)
    print(json.dumps({"ok": True, "verified": [e["path"] for e in manifest["entries"]]}, ensure_ascii=False))


def _focus_summary(path: Path) -> str:
    if not path or not path.is_file():
        return "—"
    text = " ".join(path.read_text(encoding="utf-8").split())
    if not text:
        return "—"
    return text if len(text) <= FOCUS_SUMMARY_MAX else text[:FOCUS_SUMMARY_MAX] + "…"


def cmd_doc_request_record(args) -> None:
    """依頼調査で資料にしたファイル（--done-file）を依頼調査の記録（work/doc-request-log.md）に1行ずつ追記する。
    --files-file に無いファイルがあれば exit 1（何も書かない）。"""
    repo_dir = Path(args.repo_dir)
    req = _load_request_files(Path(args.files_file))
    repo_path = req["repo_path"]
    by_file = {f["file"]: f for f in req["files"]}
    done = _read_path_list(Path(args.done_file), repo_path)
    missing = [f for f in done if f not in by_file]
    if missing:
        _err("--done-file に依頼調査の対象に無いファイルがあります: " + ", ".join(missing[:10]))
    path = repo_dir / "work" / DOC_REQUEST_LOG_FILE
    _parse_request_log(path, repo_path)
    lines = path.read_text(encoding="utf-8").rstrip("\n").split("\n") if path.is_file() else list(DOC_REQUEST_LOG_HEAD)
    focus = _focus_summary(Path(args.focus_file) if args.focus_file else None)
    rows = [_md_row([args.today, REQUEST_MODE_LABELS[by_file[f]["mode"]], f, focus]) for f in done]
    _write_text(path, "\n".join(lines + rows) + "\n")
    print(json.dumps({"ok": True, "recorded": len(rows), "file": str(path)}, ensure_ascii=False))


# ---------------------------------------------------------------------------
# argparse
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--path", required=True)
    p_init.add_argument("--repo-path", required=True)
    p_init.add_argument("--discovery-log", required=True)
    # 未指定（None）と空指定を区別する（--seed-candidates との排他判定のため）。None は空文字列として扱う。
    p_init.add_argument("--symbols", default=None)
    p_init.add_argument("--today", required=True)
    p_init.add_argument("--cr", required=True)
    p_init.add_argument("--repo", required=True)
    p_init.add_argument("--exclude", default="")
    p_init.add_argument("--include-ext", default="")
    p_init.add_argument("--max-wave", type=int, default=6)
    p_init.add_argument("--max-files-per-module", type=int, default=10)
    p_init.add_argument("--module-catalog", default=None)
    p_init.add_argument("--backend", default="auto")
    p_init.add_argument("--hit-filter", default="conservative")  # PLAN-20260804 Phase 1b（conservative/off）
    p_init.add_argument("--scope-summary-file", default=None)  # PLAN-20260829: classifier scope 要約ファイル
    p_init.add_argument("--entry-point-symbols", default=None)  # 人が明示指定した投入シンボル（カンマ区切り）
    # シードの同一性（他の repo から来たシンボル等、名前でしか特定できない場合は name-only）
    p_init.add_argument("--entry-identity", choices=(LV.IDENTITY_RESOLVED, LV.IDENTITY_NAME_ONLY), default=None)
    # PLAN-20260927-specout-prelim-phase: 候補表の採用行から初期シンボル・ENTRY_POINTS・由来テーブルを作る
    # （--symbols・--entry-point-symbols とは排他）。--unsupported-patterns は discovery-setup が見つけた
    # grep 未対応パターン（JSON。不在・空配列は no-op）。
    p_init.add_argument("--seed-candidates", default=None)
    p_init.add_argument("--unsupported-patterns", default=None)
    # 1波の予算・LLM 分類の上限（0 は無制限）と判定エンジンの設定（自由文はファイルで渡す）。
    p_init.add_argument("--wave-hit-budget", type=int, default=10000)
    p_init.add_argument("--llm-hit-budget", type=int, default=160)
    p_init.add_argument("--slice-engine", choices=list(SLICE_ENGINES), default="rule")
    p_init.add_argument("--probe-file", default=None)
    p_init.add_argument("--use-probe-warning", action="store_true")
    p_init.add_argument("--slice-ignore-calls-file", default=None)
    p_init.add_argument("--slice-h-as", choices=["auto", "c", "cpp"], default="auto")
    p_init.set_defaults(func=cmd_init)

    p_wsc = sub.add_parser("write-seed-candidates")
    p_wsc.add_argument("--input", required=True)
    p_wsc.add_argument("--out", required=True)
    p_wsc.add_argument("--unsupported-out", required=True)
    p_wsc.add_argument("--template", default=None)
    p_wsc.add_argument("--cr", default=None)
    p_wsc.add_argument("--repo", default=None)
    g_wsc = p_wsc.add_mutually_exclusive_group()
    g_wsc.add_argument("--append", action="store_true")
    g_wsc.add_argument("--stale-ref", default=None)
    p_wsc.set_defaults(func=cmd_write_seed_candidates)

    p_preview = sub.add_parser("seed-preview")
    p_preview.add_argument("--seed-candidates", required=True)
    p_preview.add_argument("--repo-path", required=True)
    p_preview.add_argument("--exclude", default="")
    p_preview.add_argument("--include-ext", default="")
    p_preview.add_argument("--backend", default="auto")
    p_preview.add_argument("--hit-filter", default="conservative")
    p_preview.add_argument("--max-files-per-module", type=int, default=10)
    p_preview.add_argument("--ledger", default=None)
    p_preview.add_argument("--wave-hit-budget", type=int, default=0)
    p_preview.add_argument("--slice-h-as", default="auto")
    p_preview.add_argument("--slice-engine", choices=list(SLICE_ENGINES), default="rule")
    p_preview.set_defaults(func=cmd_seed_preview)

    p_search = sub.add_parser("search")
    p_search.add_argument("--path", required=True)
    # PLAN-20260806 Phase 3 Stage 2 §4.5(b): --hits-out / --hits-dir は相互排他（cmd_search 冒頭で検証）。
    # required=True を解除し、既定 None のうえ実行時に相互排他をチェックする。
    p_search.add_argument("--hits-out", default=None)
    p_search.add_argument("--hits-dir", default=None)
    p_search.add_argument("--chunk-size", type=int, default=0)
    p_search.set_defaults(func=cmd_search)

    p_commit = sub.add_parser("commit-wave")
    p_commit.add_argument("--path", required=True)
    p_commit.add_argument("--hits", required=True)
    p_commit.add_argument("--classification", required=True)
    p_commit.add_argument("--today", required=True)
    # PLAN-20260806 Phase 3 Stage 1 §4.5(d): metrics 専用。いずれも既定 1 で挙動不変
    # （1 以外の値が渡るのは Stage 2 のチャンク並列分類以降）。
    p_commit.add_argument("--chunk-count", type=int, default=1)
    p_commit.add_argument("--batch-count", type=int, default=1)
    p_commit.add_argument("--parallelism", type=int, default=1)
    # PLAN-20260806 Phase 3 Stage 2 §4.5(d)「判定方法〔S2〕」: merge_classification.py が出力する
    # min_chunk_mtime を経由した再利用波検出用（任意引数。未指定なら --classification の OS mtime を使う）。
    p_commit.add_argument("--chunk-mtime-min", type=float, default=None)
    # PLAN-20260806 Phase 3 Stage 2 §4.5(e): grep未対応パターンの discovery-log 追記（任意引数）。
    p_commit.add_argument("--unsupported-patterns", default=None)
    p_commit.set_defaults(func=cmd_commit_wave)

    p_status = sub.add_parser("status")
    p_status.add_argument("--path", required=True)
    # PLAN-20260806 Phase 3 Stage 2 §4.5(f): 判定に必要な最小キーのみを返す軽量出力（既定は現行どおり全体）。
    p_status.add_argument("--brief", action="store_true")
    p_status.set_defaults(func=cmd_status)

    p_ss = sub.add_parser("set-state")
    p_ss.add_argument("--path", required=True)
    p_ss.add_argument("--state", required=True)
    p_ss.set_defaults(func=cmd_set_state)

    p_merge = sub.add_parser("merge-frontier")
    p_merge.add_argument("--path", required=True)
    p_merge.add_argument("--symbols", required=True)
    # seed-summary の出力（要約の取り込み・seed_summary_pending の解消）と、シードのグローバルとしての投入。
    p_merge.add_argument("--summaries-file", default=None)
    p_merge.add_argument("--as-seed-globals", action="store_true")
    p_merge.set_defaults(func=cmd_merge_frontier)

    p_extend = sub.add_parser("extend")
    p_extend.add_argument("--path", required=True)
    p_extend.add_argument("--max-wave", type=int, required=True)
    p_extend.add_argument("--today", required=True)
    p_extend.set_defaults(func=cmd_extend)

    p_switch = sub.add_parser("switch-engine")
    p_switch.add_argument("--path", required=True)
    p_switch.add_argument("--to", required=True)
    p_switch.add_argument("--today", required=True)
    p_switch.set_defaults(func=cmd_switch_engine)

    p_import = sub.add_parser("import")
    p_import.add_argument("--path", required=True)
    p_import.add_argument("--from", dest="from", default=None)
    p_import.add_argument("--repo-path", default=None)
    p_import.add_argument("--discovery-log", default=None)
    p_import.set_defaults(func=cmd_import)

    p_funcmap = sub.add_parser("funcmap-counts")
    p_funcmap.add_argument("--discovery-log", default=None, dest="discovery_log")
    p_funcmap.add_argument("--repo-dir", default=None)
    p_funcmap.add_argument("--out", required=True)
    p_funcmap.set_defaults(func=cmd_funcmap_counts)

    p_doc = sub.add_parser("doc-targets")
    p_doc.add_argument("--path", default=None)
    p_doc.add_argument("--repo-dir", default=None)
    p_doc.add_argument("--repo-path", default=None)
    p_doc.add_argument("--ledger", default=None)
    p_doc.add_argument("--memo", default=None)
    p_doc.add_argument("--module-assignments", default=None)
    p_doc.add_argument("--auto-assign", action="store_true")
    # 追加下調べの対象（シードの直接参照のうち台帳・判断の記録に無いもの）に絞る。--max-files は repo ごとの累計の上限。
    p_doc.add_argument("--only", choices=["seed-direct"], default=None)
    p_doc.add_argument("--max-files", type=int, default=None)
    p_doc.add_argument("--gap-reviewed", default=None)
    p_doc.set_defaults(func=cmd_doc_targets)

    p_rs = sub.add_parser("ripple-summary")
    p_rs.add_argument("--path", default=None)
    p_rs.add_argument("--repo-dir", default=None)
    p_rs.add_argument("--repo-path", default=None)
    p_rs.add_argument("--discovery-log", default=None, dest="discovery_log")
    p_rs.add_argument("--ledger", default=None)
    p_rs.add_argument("--module-assignments", default=None)
    p_rs.add_argument("--gap-reviewed", default=None)
    p_rs.add_argument("--max-files", type=int, default=None)
    p_rs.add_argument("--out", required=True)
    p_rs.add_argument("--json", required=True)
    p_rs.add_argument("--waves-dir", default=None)
    p_rs.set_defaults(func=cmd_ripple_summary)

    p_rd = sub.add_parser("ripple-digest")
    p_rd.add_argument("--path", required=True)
    p_rd.add_argument("--summary-json", required=True, dest="summary_json")
    p_rd.add_argument("--runs", required=True)
    p_rd.add_argument("--run", required=True)
    p_rd.add_argument("--ledger-asof", default=None)
    p_rd.add_argument("--ledger", default=None)   # 台帳のパス（--ledger-asof が無ければ更新日時を台帳から取る）
    p_rd.add_argument("--out", required=True)
    p_rd.set_defaults(func=cmd_ripple_digest)

    p_ra = sub.add_parser("run-add")
    p_ra.add_argument("--repo-dir", required=True)
    p_ra.add_argument("--run", required=True)
    p_ra.add_argument("--origin", required=True, choices=list(RUN_ORIGINS))
    p_ra.add_argument("--today", required=True)
    p_ra.add_argument("--meta-file", default=None)
    p_ra.set_defaults(func=cmd_run_add)

    p_rad = sub.add_parser("run-adopt")
    p_rad.add_argument("--repo-dir", required=True)
    p_rad.add_argument("--run", required=True)
    p_rad.add_argument("--by", required=True, choices=list(RUN_ADOPTED_BY))
    p_rad.add_argument("--today", required=True)
    p_rad.set_defaults(func=cmd_run_adopt)

    p_run = sub.add_parser("run-unadopt")
    p_run.add_argument("--repo-dir", required=True)
    p_run.add_argument("--run", required=True)
    p_run.add_argument("--by", required=True, choices=list(RUN_ADOPTED_BY))
    p_run.add_argument("--today", required=True)
    p_run.set_defaults(func=cmd_run_unadopt)

    p_rrm = sub.add_parser("run-remove")
    p_rrm.add_argument("--repo-dir", required=True)
    p_rrm.add_argument("--run", required=True)
    p_rrm.add_argument("--today", required=True)
    p_rrm.set_defaults(func=cmd_run_remove)

    p_rrs = sub.add_parser("run-reset")
    p_rrs.add_argument("--repo-dir", required=True)
    p_rrs.add_argument("--run", required=True)
    p_rrs.add_argument("--today", required=True)
    p_rrs.set_defaults(func=cmd_run_reset)

    p_rl = sub.add_parser("run-list")
    p_rl.add_argument("--repo-dir", required=True)
    p_rl.set_defaults(func=cmd_run_list)

    p_fr = sub.add_parser("finish-record")
    p_fr.add_argument("--repo-dir", required=True)
    p_fr.add_argument("--status", required=True, choices=["running", "ok"])
    p_fr.add_argument("--today", required=True)
    p_fr.add_argument("--resume-cr-path", default=None)
    p_fr.add_argument("--resume-scope", choices=["document", "propagation"], default=None)
    p_fr.set_defaults(func=cmd_finish_record)

    p_fn = sub.add_parser("finish-needed")
    p_fn.add_argument("--repo-dir", required=True)
    p_fn.set_defaults(func=cmd_finish_needed)

    p_rt = sub.add_parser("ripple-trace")
    p_rt.add_argument("--path", required=True)
    p_rt.add_argument("--discovery-log", required=True, dest="discovery_log")
    p_rt.add_argument("--summary-json", required=True, dest="summary_json")
    p_rt.add_argument("--graph-out", required=True, dest="graph_out")
    p_rt.add_argument("--tree-out", required=True, dest="tree_out")
    p_rt.set_defaults(func=cmd_ripple_trace)

    p_rc = sub.add_parser("regression-candidates")
    p_rc.add_argument("--repo-dir", required=True)
    p_rc.add_argument("--repo", required=True)
    p_rc.add_argument("--repo-path", required=True)
    p_rc.add_argument("--elements-file", required=True)
    p_rc.add_argument("--design-dir", required=True)
    p_rc.add_argument("--max-distance", type=int, default=None)
    p_rc.add_argument("--code-changed", action="store_true")
    p_rc.add_argument("--backend", default="auto")
    p_rc.add_argument("--exclude", default="")
    p_rc.add_argument("--include-ext", default="")
    p_rc.add_argument("--hit-filter", default="conservative")
    p_rc.add_argument("--slice-h-as", default="auto")
    p_rc.add_argument("--out-dir", required=True)
    p_rc.add_argument("--human-out", required=True)
    p_rc.set_defaults(func=cmd_regression_candidates)

    p_vs = sub.add_parser("verify-sweep")
    p_vs.add_argument("--path", required=True)
    p_vs.add_argument("--discovery-log", required=True, dest="discovery_log")
    p_vs.add_argument("--exclude-patterns", default="")
    p_vs.add_argument("--include-extensions", default="")
    p_vs.set_defaults(func=cmd_verify_sweep)

    # 引数の組み合わせは cmd_assemble_spo（_assemble_usage）が検査する（誤りは終了コード 2）。
    p_as = sub.add_parser("assemble-spo")
    p_as.add_argument("--repo-dir", default=None)
    p_as.add_argument("--repo-path", default=None)
    p_as.add_argument("--repo", default=None)
    p_as.add_argument("--output-dir", required=True)
    p_as.add_argument("--summary-template", required=True)
    p_as.add_argument("--module-template", required=True)
    p_as.add_argument("--max-files-per-module", type=int, required=True)
    p_as.add_argument("--layout-only", action="store_true")
    p_as.add_argument("--only", choices=["seed-direct", "requested"], default=None)
    p_as.add_argument("--max-files", type=int, default=None)
    p_as.add_argument("--files-file", default=None)   # --only requested: doc-request の --out の JSON
    # 除外パターン（名指しで調べた除外パターンのファイルを台帳との照合で見分ける。工程 `依頼調査` の行だけが対象）
    p_as.add_argument("--exclude", default="")
    p_as.add_argument("--detail-level", choices=["standard", "brief"], default="standard")
    p_as.add_argument("--metrics", default=None)
    p_as.add_argument("--crs-file", default=None)
    # 未指定（None）と空指定を区別する（空文字列は「人の指定なし」として受け付ける）。
    p_as.add_argument("--entry-points", default=None)
    # SPO §5.8 の本文（impact_hypotheses.py spo-section の --out）。未指定なら §5.8 を変えない。
    p_as.add_argument("--hypotheses-section-file", default=None)
    # 影響仮説のファイル（変わる事実の対象の関数を §5.1 で「変更必要」にする。document agent が §7・§9 を書く入力でもあり、
    # 指定したときだけ内容を入力の指紋に入れる）。
    p_as.add_argument("--hypotheses-file", default=None)
    p_as.add_argument("--cr", required=True)
    p_as.add_argument("--today", required=True)
    p_as.set_defaults(func=cmd_assemble_spo)

    p_dr = sub.add_parser("doc-request")
    p_dr.add_argument("--repo-dir", required=True)
    p_dr.add_argument("--repo-path", required=True)
    p_dr.add_argument("--targets-file", required=True)
    p_dr.add_argument("--exclude", default="")
    p_dr.add_argument("--include-ext", default="")
    p_dr.add_argument("--soft-limit", type=int, required=True)
    p_dr.add_argument("--batch-size", type=int, required=True)
    p_dr.add_argument("--append-file", default=None)
    p_dr.add_argument("--out", required=True)
    p_dr.set_defaults(func=cmd_doc_request)

    p_ds = sub.add_parser("doc-suggest")
    p_ds.add_argument("--repo-dir", required=True)
    p_ds.add_argument("--exclude", default="")
    p_ds.add_argument("--limit", type=int, default=10)
    p_ds.set_defaults(func=cmd_doc_suggest)

    p_dac = sub.add_parser("doc-append-check")
    p_dac.add_argument("action", choices=["snapshot", "verify", "restore", "discard"])
    p_dac.add_argument("--repo-dir", required=True)
    p_dac.add_argument("--files-file", default=None)
    p_dac.add_argument("--layout", default=None)
    p_dac.add_argument("--batch", type=int, default=None)
    p_dac.add_argument("--restore", action="store_true")   # verify: 検査せずに元に戻す（エージェントが OK を返さなかった）
    p_dac.set_defaults(func=cmd_doc_append_check)

    p_drr = sub.add_parser("doc-request-record")
    p_drr.add_argument("--repo-dir", required=True)
    p_drr.add_argument("--files-file", required=True)
    p_drr.add_argument("--done-file", required=True)
    p_drr.add_argument("--focus-file", default=None)
    p_drr.add_argument("--today", required=True)
    p_drr.set_defaults(func=cmd_doc_request_record)

    p_ci = sub.add_parser("commit-assemble-inputs")
    p_ci.add_argument("--output-dir", required=True)
    p_ci.add_argument("--fingerprint", required=True)
    p_ci.set_defaults(func=cmd_commit_assemble_inputs)

    p_pm = sub.add_parser("prelim-metrics")
    p_pm.add_argument("--path", required=True)
    p_pm.add_argument("--seed-candidates", required=True)
    p_pm.add_argument("--ledger", default=None)
    p_pm.add_argument("--callslot-file", default=None)
    p_pm.add_argument("--seed-gate", required=True, choices=["true", "false"])
    p_pm.set_defaults(func=cmd_prelim_metrics)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 — CLI境界でのエラーはstderrへ集約する
        _err(f"予期しないエラーが発生しました: {e}")


if __name__ == "__main__":
    main()
