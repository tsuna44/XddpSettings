# PLAN-20261122-hypotheses-recheck-in-finish

作成日: 2026-11-22  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

前提: PLAN-20261122-impact-hypotheses-followup（以下 フォローアップ）は実装完了・コミット済み（193b2d4。プランファイルは削除済み）。本プランの「変更前」は、今の `ClaudeCode/.claude/` 配下（フォローアップを実装した後の状態）を指す。

---

## 1. 背景・目的

フォローアップの §4「スコープ外」に挙げた穴を埋める。

- 人が Step A-Seed の後（波ループ中・完了後、または工程5以降）に影響仮説のファイル（`SPO-{CR}-hypotheses.md`）を直して SPO の仕上げを再実行すると、`specout-finish.md` 4.9.1 は check だけをやり直す。
- 変わる事実からの一緒に直す候補の作り直し（`impact_hypotheses.py elements` → `specout_fieldtrace.py candidates --stage specout`。Step A-Prelim 手順5 の a・b）はやり直さない。
- その結果、`{HW}/cochange-candidates.json` は前の Step A-Prelim／Step A-Seed の時点の候補のまま check に渡る。人が変わる事実を足す・変える・消すと、写しの追跡の漏れ（`fieldtrace_missing`）の検査が古い候補で行われる。足した事実の候補が検査されず、消した事実の候補で不要な不足が出る。

確かめた事実（2026-11-22 に確かめ、2026-11-29 にフォローアップの実装後の今のファイルでも成り立つことを確かめた）:

| 事実 | 場所 |
|---|---|
| 4.9.1 は check だけを実行し、`--cochange-candidates` は「`{HW}/cochange-candidates.json` がある場合のみ」渡す | `xddp-common/procedures/specout-finish.md` 手順4.9 |
| a・b は Step A-Prelim 手順5 だけにある | `xddp-04-specout/SKILL.md` Step A-Prelim 手順5 |
| `specout-finish.md` を apply するのは、xddp-04-specout（Step A-Document・Step A-cross-propagate からの再適用）、xddp-investigate（Step 2）、xddp-05-arch（Step C） | `xddp-common/SKILL.md`「## Procedures Index」と各 SKILL.md |
| xddp-05-arch の Step C（`--from-step-c` での再開を含む）と xddp-investigate の Step 2 では、Ripple Engine Setup を行わない経路があり、`SLICE_PY`・`EFFECTIVE_SLICE_ENGINE` が決まっていないことがある | `xddp-05-arch/SKILL.md`（Ripple Engine Setup は Step A-ripple の手順4 だけ）、`xddp-investigate/SKILL.md`（`ripple` 動詞の手順4 だけ） |
| `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` は標準設定バンドルのキーだが、xddp-investigate・xddp-05-arch は読み込むキーの一覧に入れていない | `xddp_config.py` の既定値・`KEY_DOCS`、各 SKILL.md 冒頭の「reuse …」 |
| a〜c の各スクリプトは出力先の親ディレクトリを作る | `impact_hypotheses.py` の `cmd_check`・`cmd_elements`、`specout_fieldtrace.py` の候補の出力 |

**方針:** 手順5 の「仮説の確認の手順」のうち、スクリプトで行う部分（`{HW}/` を消す → a → b → c の1回目）を共通プロシージャ「## Hypotheses Check」に切り出す。Step A-Prelim 手順5 と `specout-finish.md` 4.9.1 の両方がこれを apply する。下調べのエージェントの起動と `--metrics` を付けた最後の check は、今までどおり Step A-Prelim の側だけで行う。

**判定エンジンを動かせないときの方針（2026-11-29 に人と合意）:** 設定の誤りで、致命的な誤動作にならないなら既定のもので続け、⚠️ で示す。致命的なら、その検査だけを飛ばして先へ進み、⚠️ を成果物に残す。本プランでは SPO の仕上げの再検査（4.9.1）にこの方針を当てはめる。`SPECOUT_SLICE_PYTHON_BIN` の Python で判定エンジンの確認が失敗したら、既定の Python で続ける。既定の Python でも失敗したら、写しの追跡の候補を作らずに check を行い、SPO の仕上げを進める。波紋調査・工程4a の開始時・Step A-Seed・工程6 Step A2.5 への同じ方針の適用は、別のプランで扱う（§4）。

**採らなかった案:** 4.9.1 で候補が古いことを見つけたら `--cochange-candidates` を渡さず、§5.8 に ⚠️ で知らせる案。スクリプトの追加は少ないが、写しの追跡の検査が抜け、人に再実行の手段も無い（手順5 は BFS 状態の無い repo でしか動かない）。そのため採らない（候補を渡さずに検査するのは、判定エンジンを動かせず候補を作れないときの最後の手段に限る。上の方針）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/procedures/hypotheses-check.md` | 追加 | 共通プロシージャ「## Hypotheses Check」（`{HW}/` を消す・a・b・c の1回目。Input `FIELDTRACE_UNAVAILABLE` が true なら b を行わない） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | 「## Procedures Index」に `hypotheses-check.md` を足す |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | Step A-Prelim 手順5 の「仮説の確認の手順」で「## Hypotheses Check」を apply する。「## Specout Finish」の apply（Step A-Document と、Step A-cross-propagate からの再適用）に新しい入力を渡す。a・b・c の印を指す参照（`DESIGN_COCHANGE_*` の既定値の文の「Step A-Prelim 5.」、`EFFECTIVE_SLICE_ENGINE` の説明と `SPECOUT_SLICE_H_AS` の説明の「Step A-Prelim 5.b」、§5.8 の転記の「Step A-Prelim 5.c」）を "## Hypotheses Check" を指す形に直す（3.2） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/specout-finish.md` | 修正 | Input に設定を足す。4.9.1 で「## Hypotheses Check」を apply する（必要なときだけ Ripple Engine Setup を行う。判定エンジンの確認が既定の Python でも失敗したら、写しの追跡の候補を作らずに続ける） |
| `ClaudeCode/.claude/skills/xddp-investigate/SKILL.md` | 修正 | 読み込むキーに `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` を足す。Step 2 の「## Specout Finish」の apply に新しい入力を渡す |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | 同上（Step C） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/ripple-engine-setup.md` | 修正 | 冒頭のスコープと本文の列挙で、呼び出し元を「## Hypotheses Check」（Step A-Prelim・Specout Finish から）に直す。Input `ON_FAILURE`（`stop`／`fallback`）と Output `FALLBACK_NOTE`・`FALLBACK_FROM`・`FALLBACK_TO`・`SETUP_ERROR` を足す |
| `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md` | 修正 | `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` の説明の「xddp-04-specout の仮説の確認（工程4a）」に SPO の仕上げの再検査を足す。`SPECOUT_SLICE_PYTHON_BIN` の説明に、SPO の仕上げの再検査では止めずに既定の Python で続け、それでも動かなければ写しの追跡の候補を作らずに進め、どちらも ⚠️ で示すことを足す（3.8） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_config.py` | 修正 | `KEY_DOCS` の使い手（`SPECOUT_SLICE`・`SPECOUT_SLICE_H_AS`・`SPECOUT_SLICE_PYTHON_BIN`・`DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH`）に「SPO の仕上げの影響仮説の再検査（Specout Finish。xddp-04-specout・xddp-investigate・xddp-05-arch）」を足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/impact_hypotheses.py`・`tests/test_impact_hypotheses.py` | 修正 | `check` に `--fieldtrace-fallback-from`・`--fieldtrace-fallback-to`（`--cochange-candidates` が無いときに指定すれば exit 2）と `--fieldtrace-unavailable`（`--cochange-candidates`・fallback の引数と一緒に指定すれば exit 2）を足し、`check.json` に `fieldtrace_fallback`・`fieldtrace_unavailable` を書く。`spo-section` が §5.8 にそれぞれの ⚠️ の行を書く（3.9） |
| `tools/harness/tests/test_hypotheses_check_contract.py` | 追加 | `specout_fieldtrace.py candidates --stage specout` と `impact_hypotheses.py elements` の呼び出しの行（`scripts/` 付きのパスで書いた行）が、実行時ファイルのうち `hypotheses-check.md` にだけあることを確かめる（3.7） |
| `README.md` | 修正 | `/xddp-04-specout` の行の「人が影響仮説のファイルを直していれば再検査してから書く」に候補の作り直しを足す。「決定的処理スクリプト」の表の `impact_hypotheses.py`（`elements`）と `specout_fieldtrace.py` の呼び出し元に「## Hypotheses Check」を足す。`/xddp-04-specout` の行と SPO の節の表の Section 5.8 の行に「設定どおりの Python で候補を作れなかったとき・候補を作れなかったときは ⚠️ で注記する」を足す |

対象外: `plans/PLAN-20261122-impact-hypotheses-followup.md`（§4「スコープ外」を本プランへの参照に直すことは本プランの作成時に反映済み。その後、実装完了でファイルは削除済み）。

---

## 3. 変更内容

### 3.1 共通プロシージャ「## Hypotheses Check」（新規 `xddp-common/procedures/hypotheses-check.md`）

**変更前:** なし（a・b・c の1回目は `xddp-04-specout/SKILL.md` の手順5 の「仮説の確認の手順」にある）。

**変更後（文の案）:**

```
# Hypotheses Check

> xddp-common の共通プロシージャ。xddp-04-specout（Step A-Prelim 手順5）と「## Specout Finish」（手順4.9）から apply される。

## Hypotheses Check

repo 1つの影響仮説のファイルについて、前の回の結果を消してから、変わる事実から一緒に直す候補を作り、機械検査を1回行う。
下調べのエージェントの起動と、`--metrics` を付けた最後の check は呼び出し元が行う。

**Input:** `CR`, `CR_PATH`, `repo`, `REPOS_MAP`, `DOCS`, `EXCLUDE_PATTERNS`, `INCLUDE_EXTENSIONS`, `SLICE_PY`, `EFFECTIVE_SLICE_ENGINE`
（"## Ripple Engine Setup" の返り値）, `SPECOUT_SLICE_H_AS`, `DESIGN_COCHANGE_MIN_FIELDS`, `DESIGN_COCHANGE_MAX_DEPTH`,
`FALLBACK_FROM`・`FALLBACK_TO`（任意。"## Ripple Engine Setup" が fallback したときの設定値と使った Python。しなければ空）,
`FIELDTRACE_UNAVAILABLE`（任意。既定 false。true のとき `SLICE_PY`・`EFFECTIVE_SLICE_ENGINE` は空でよい）

**Output:**
- `HYP_STATUS`: `no_file`（影響仮説のファイルが無い）／`format_error`（書式の誤り）／`checked`（check が exit 0・3）／`error`（その他の exit 非0）
- `CHECK_EXIT`: `checked` のとき check の終了コード（0／3）
- `CHECK_CMD`: c で組み立てたコマンド（呼び出し元が `--metrics` を付けて再実行するため）
- `HYP_CHECK_NOTES`: a・b の stderr 等、人に示す行（続けてよいもの）
- `COCHANGE_DIGEST`: `{HW}/cochange-digest-SPO-{CR}.md` があればそのパス、無ければ空
- `ERROR_TEXT`: `error` のときの stderr

`{OUT}` = `{CR_PATH}/04_specout/{repo}`、`{HW}` = `{OUT}/work/hypotheses`、`PY` = `$(command -v python3 || command -v python)`。

**Process:**
1. `{HW}/` をディレクトリごと消す（前の回の結果を提示・再利用しないため。a〜c の各スクリプトは出力先の親ディレクトリを作る）。
2. `{OUT}/SPO-{CR}-hypotheses.md` が無ければ `HYP_STATUS` = `no_file` で戻る。
3. a. （今の手順5.a のコマンド）。exit 1 なら `HYP_CHECK_NOTES` に stderr を足し、`HYP_STATUS` = `format_error` で戻る。その他の exit 非0 は `error`。
4. b. （今の手順5.b のコマンド。`element_count` > 0 のときだけ）。exit 0 なら c に `--cochange-candidates` を渡す。
   exit 1・5 は `HYP_CHECK_NOTES` に stderr を足し、c に `--cochange-candidates` を渡さない。その他の exit 非0（2＝使い方の誤り等）は `error`。
   `element_count` > 0 で `FIELDTRACE_UNAVAILABLE` が true なら、b を行わず、c に `--fieldtrace-unavailable` を渡す（`--cochange-candidates` は渡さない）。
5. c. `CHECK_CMD` を組み立てて（今の手順5.c と同じ。`--metrics` は付けない。`FALLBACK_FROM` が空でなく b が exit 0 の場合
   〔`--cochange-candidates` を渡す場合〕だけ `--fieldtrace-fallback-from '{FALLBACK_FROM}' --fieldtrace-fallback-to '{FALLBACK_TO}'` を足す）1回実行する。
   exit 0・3 → `HYP_STATUS` = `checked`、`CHECK_EXIT` = その値。exit 1 → `HYP_CHECK_NOTES` に stderr を足し `format_error`。その他 → `error`。
```

a・b・c のコマンドの文字列は、今の SKILL.md の手順5 のものをそのまま移す（`--engine {EFFECTIVE_SLICE_ENGINE}` 等の引数を変えない）。

**理由:** 同じ手順（特に `specout_fieldtrace.py` の長い引数列）を Step A-Prelim と Specout Finish の2か所に書くと、片方だけ直して食い違うおそれがある。1か所にまとめる（`xddp-common/procedures/` の「複数スキルから参照する共通プロシージャ」の決まりに合う。`specout-finish.md` も3スキルから使われる）。

### 3.2 Step A-Prelim 手順5（`xddp-04-specout/SKILL.md`）

**変更前（フォローアップの後）:** 「仮説の確認の手順」に、`HYP_NOTES[repo]` を空にする・`{HW}/` を消す・影響仮説のファイルが無いときの分岐・a〜d がそのまま書かれている。

**変更後（文の案）:**

```
**仮説の確認の手順**（repo 1つについて。Step A-Seed のやり直しからも呼ぶ）:
- `HYP_NOTES[repo]` を空にする。
- Read `~/.claude/skills/xddp-common/procedures/hypotheses-check.md`, apply "## Hypotheses Check" with:
    CR, CR_PATH, repo, REPOS_MAP, DOCS, EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS, SLICE_PY, EFFECTIVE_SLICE_ENGINE,
    SPECOUT_SLICE_H_AS, DESIGN_COCHANGE_MIN_FIELDS, DESIGN_COCHANGE_MAX_DEPTH
  → let `HYP_STATUS`, `CHECK_EXIT`, `CHECK_CMD`, `HYP_CHECK_NOTES`, `COCHANGE_DIGEST`, `ERROR_TEXT`。
  `HYP_CHECK_NOTES` を `HYP_NOTES[repo]` に足す。
- `no_file`: `HYP_NOTES[repo]` に「影響仮説のファイルが無い。…」（今の文）を足す。
- `format_error`: 何もしない（人が Step A-Seed で直す）。
- `error`: `ERROR_TEXT` を表示して停止する。
- `checked`: 今の c の exit 3・exit 0 の扱い（exit 3 なら下調べのエージェントを `PRELIM_MODE: hypotheses` で1回起動し
  〔`COCHANGE_DIGEST: {COCHANGE_DIGEST}`〕、続けて `CHECK_CMD --metrics …`。exit 0 なら `CHECK_CMD --metrics …`）と d。
```

手順5 の (1) 対象の判定・前置き（`HYP_NOTES` の初期化）と、Step A-Seed の文はフォローアップのまま変えない。

a・b・c の印が無くなるので、同じ SKILL.md でその印を指す参照を直す（実行時に存在しない「5.b」を探させないため）:

| 今の文（抜粋） | 直した後 |
|---|---|
| `DESIGN_COCHANGE_MAX_DEPTH` は未指定時 `4`（Step A-Prelim 5. の仮説の確認で使う） | （影響仮説の確認〔"## Hypotheses Check"。Step A-Prelim 手順5 と SPO の仕上げの再検査〕で使う） |
| `EFFECTIVE_SLICE_ENGINE` は、Step A-Prelim 5.b の `specout_fieldtrace.py candidates --stage specout`、… | `EFFECTIVE_SLICE_ENGINE` は、Step A-Prelim 手順5 の "## Hypotheses Check"（一緒に直す候補の作成）、… |
| （本文は `…/work/hypotheses/digest.md`〔Step A-Prelim 5.c の `check --digest-out`〕を…） | 〔Step A-Prelim 手順5 の「仮説の確認の手順」の check の `--digest-out`〕 |
| `SPECOUT_SLICE_H_AS` は … Step A-Prelim 5.b の `specout_fieldtrace.py candidates` に渡す | … Step A-Prelim 手順5 の "## Hypotheses Check" に渡す |

**理由:** 3.1 の切り出しに合わせる。Step A-Prelim の振る舞い（エージェントの起動・metrics の行・`HYP_NOTES`）は変えない。

### 3.3 Specout Finish 4.9.1（`xddp-common/procedures/specout-finish.md`）

**変更前:**

```
1. `{OUT}/SPO-{CR}-hypotheses.md` があり、`{HW}/check.json` が無いか影響仮説のファイルより古ければ（人が影響仮説のファイルを直した場合等）、Run via Bash:
   （check のコマンド。`--cochange-candidates` は {HW}/cochange-candidates.json がある場合のみ）（`--metrics` は付けない）。
   exit 0・3 は続ける（…）。exit 1 は … `stopped`。
```

**変更後（文の案）:**

```
1. `{OUT}/SPO-{CR}-hypotheses.md` があり、`{HW}/check.json` が無いか影響仮説のファイルより古ければ（人が影響仮説のファイルを直した場合等）:
   1. Read `~/.claude/skills/xddp-common/procedures/ripple-engine-setup.md`, apply "## Ripple Engine Setup" with:
        SPECOUT_SLICE: {SPECOUT_SLICE}, SPECOUT_SLICE_PYTHON_BIN: {SPECOUT_SLICE_PYTHON_BIN}, ON_FAILURE: fallback
      → let `SLICE_PY`, `EFFECTIVE_SLICE_ENGINE`, `FALLBACK_NOTE`, `FALLBACK_FROM`, `FALLBACK_TO`, `SETUP_ERROR`。
      `FALLBACK_NOTE` が空でなければ、人に示して続ける（止めない）。
      `SETUP_ERROR` が空でなければ、`FIELDTRACE_UNAVAILABLE` = true とし、次を人に示して続ける（止めない）:
      「⚠️ 判定エンジンの確認（probe）が失敗したため（{SETUP_ERROR の要点}）、写しの追跡の候補を作らずに影響仮説を検査した（写しの追跡の漏れは検査していない）。環境を直した後に検査し直すには、`{HW}/check.json` を消して `{RERUN_COMMAND}` を再実行する」。
      それ以外は `FIELDTRACE_UNAVAILABLE` = false。
   2. Read `~/.claude/skills/xddp-common/procedures/hypotheses-check.md`, apply "## Hypotheses Check" with:
        CR, CR_PATH, repo, REPOS_MAP, DOCS, EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS, SLICE_PY, EFFECTIVE_SLICE_ENGINE,
        SPECOUT_SLICE_H_AS, DESIGN_COCHANGE_MIN_FIELDS, DESIGN_COCHANGE_MAX_DEPTH, FALLBACK_FROM, FALLBACK_TO, FIELDTRACE_UNAVAILABLE
      → `HYP_CHECK_NOTES` があれば人に示して続ける。
      - `checked`: 続ける（不足が残っても下調べのエージェントは起動しない。§5.8 の ⚠️ で示す）。
      - `format_error`: `HYP_CHECK_NOTES` を示し、影響仮説のファイルの該当行を人が直して `{RERUN_COMMAND}` を再実行するよう案内して `stopped`。
      - `error`: `ERROR_TEXT` を示して `stopped`。
      （`no_file` は手順4.9.1 の条件により起こらない。）
```

Input に `SPECOUT_SLICE`・`SPECOUT_SLICE_PYTHON_BIN`・`SPECOUT_SLICE_H_AS`・`DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` を足す。手順4.9.2（`spo-section`）は変えない。

- Ripple Engine Setup は 4.9.1 の条件に当てはまるときだけ行う（影響仮説のファイルを直していない通常の仕上げでは、probe も fieldtrace も走らない）。呼び出し元が既に Ripple Engine Setup を行っていても、`SLICE_PY` 等を受け渡さずにここで決め直す（probe はスクリプトだけで、受け渡しの経路を3スキル分増やすより単純なため）。
- `SPECOUT_SLICE_PYTHON_BIN` の Python で probe が失敗しても（起動できない・exit 非0）止めない。設定しない場合と同じ Python（`python3`、無ければ `python`）で Ripple Engine Setup をやり直し（fallback）、その Python で候補を作り直して検査する。判定エンジンは、その Python で tree-sitter を import できればスライス判定、できなければ規則判定（設定しない場合と同じ決め方）。
- fallback したことは `FALLBACK_NOTE` の ⚠️ で人に示す（文の案: 「⚠️ `SPECOUT_SLICE_PYTHON_BIN`（`{設定値}`）の Python で判定エンジンの確認（probe）が失敗したため（{最初の probe の stderr の1行目}）、設定しない場合と同じ Python（`{SLICE_PY}`）で実行した（判定エンジン: {EFFECTIVE_SLICE_ENGINE}）。パス・その Python の環境を確認してください。直した後にその Python で検査し直すには、`{HW}/check.json` を消して `{RERUN_COMMAND}` を再実行する」）。あわせて SPO §5.8 にも残す（3.9）。
- 設定しない場合と同じ Python でも probe が失敗する場合は、パスの誤りではなく実行環境の不具合で、候補を作るスクリプトを動かせない。写しの追跡の候補を作る（b）ことだけを飛ばし、残りの検査（書式・一緒に直す箇所の知見との照合・未確認等）と SPO の仕上げは進める（`FIELDTRACE_UNAVAILABLE`）。飛ばしたことは人に示し、SPO §5.8 にも残す（3.9）。スクリプトが見つからない場合は、Specout Finish の冒頭の決まり（setup.sh の実行を案内して停止する）のとおり。
- `python3`（無ければ `python`）そのものが無い環境では、`impact_hypotheses.py`・`specout_bfs.py` 等の決定的処理スクリプトも動かないので、SPO の仕上げはどのみち進められない（本プランで扱う対象ではない）。
- 4.9.1 の再検査では、今までどおり `--metrics` を付けない（metrics の `hypothesis_summary` は Step A-Prelim の時点の値を表す）。

**理由:** 人が Step A-Seed の後に影響仮説のファイルを直した場合も、変わる事実から候補を作り直し、古い候補で検査しないため。フォローアップの「指示の経路と直接の編集の経路で扱いを揃える」を、Step A-Seed の後の経路にも広げる。

### 3.4 呼び出し元の入力（xddp-04-specout・xddp-investigate・xddp-05-arch）

**変更前:** 「## Specout Finish」の apply に、設定のうち `EXCLUDE_PATTERNS`・`INCLUDE_EXTENSIONS`・`SPECOUT_MAX_FILES_PER_MODULE`・`SPECOUT_MAX_AFFECTED_FILES` 等を渡す。xddp-investigate・xddp-05-arch の冒頭の「reuse …」に `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` が無い。

**変更後:**
- 「## Specout Finish」の apply の文3か所に、`SPECOUT_SLICE: {SPECOUT_SLICE}, SPECOUT_SLICE_PYTHON_BIN: {SPECOUT_SLICE_PYTHON_BIN}, SPECOUT_SLICE_H_AS: {SPECOUT_SLICE_H_AS}, DESIGN_COCHANGE_MIN_FIELDS: {DESIGN_COCHANGE_MIN_FIELDS}, DESIGN_COCHANGE_MAX_DEPTH: {DESIGN_COCHANGE_MAX_DEPTH}` を足す。3か所は、xddp-04-specout の Step A-Document（Step A-cross-propagate は同じループ本体を再適用するので、この1か所の修正で兼ねる）、xddp-investigate の Step 2、xddp-05-arch の Step C。
- xddp-investigate・xddp-05-arch の冒頭の「reuse …」に `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` を足し、未指定時の既定値（`3`・`4`）の文を足す（xddp-04-specout と同じ書き方）。

**理由:** 3.3 が新しい Input を使うため。キーは既に標準設定バンドル（`xddp_config.py`）にあるので、設定ファイルのテンプレートは変えない。

### 3.5 `ripple-engine-setup.md`

**変更前（フォローアップの後）:** 冒頭のスコープに「xddp-04-specout の仮説の確認（Step A-Prelim 5.b の `specout_fieldtrace.py candidates --stage specout`）から apply される」とあり、本文に「`EFFECTIVE_SLICE_ENGINE` は、…`seed-preview` と `init`、xddp-04-specout の仮説の確認の `specout_fieldtrace.py candidates --stage specout` に渡す。」とある。

**変更後:**
- 呼び出し元の列挙を次のとおり直す（括弧書きを含めて置き換え、存在しない「5.b」への参照を残さない）:

| 場所 | 今の文（抜粋） | 直した後 |
|---|---|---|
| 冒頭のスコープ | 「・xddp-04-specout の仮説の確認（Step A-Prelim 5.b の `specout_fieldtrace.py candidates --stage specout`）から apply される。」 | 「・影響仮説の確認（"## Hypotheses Check"。xddp-04-specout Step A-Prelim と "## Specout Finish" から）から apply される。」 |
| 本文の末尾の段落 | 「xddp-04-specout の仮説の確認の `specout_fieldtrace.py candidates --stage specout` に渡す。」 | 「影響仮説の確認（"## Hypotheses Check"。xddp-04-specout Step A-Prelim と "## Specout Finish" から）の一緒に直す候補の作成に渡す。」 |
- Input に `ON_FAILURE`（任意。`stop`〔既定〕／`fallback`）を、Output に `FALLBACK_NOTE`（fallback したときの ⚠️ の文）・`FALLBACK_FROM`（`SPECOUT_SLICE_PYTHON_BIN` の設定値）・`FALLBACK_TO`（代わりに使った Python）・`SETUP_ERROR`（`fallback` で続けられなかったときの stderr と案内）を足す（該当しなければいずれも空）。
- 手順2 で `SLICE_PY` が起動できない・exit 非0 のとき、`ON_FAILURE` が `fallback` で `SPECOUT_SLICE_PYTHON_BIN` が空でなければ、`SLICE_PY` を設定しない場合と同じ Python（`command -v python3 || command -v python` の結果）にして手順2〜4 をやり直し、`FALLBACK_NOTE` に設定値・最初の probe の stderr の1行目・使った Python・判定エンジン・確認の案内を入れる（文は 3.3）。
- `ON_FAILURE` が `fallback` で、やり直しでも失敗する場合と `SPECOUT_SLICE_PYTHON_BIN` が空で失敗する場合は、停止せずに `SETUP_ERROR` に stderr と環境の確認の案内を入れて戻る（止めるかは呼び出し元が決める）。このとき `FALLBACK_NOTE`・`FALLBACK_FROM`・`FALLBACK_TO`・`SLICE_PY`・`EFFECTIVE_SLICE_ENGINE` は空にする（fallback で続けたわけではないため）。やり直しでも失敗した場合の `SETUP_ERROR` には、設定の Python と既定の Python の両方の probe の stderr の1行目を、どちらの Python のものかを添えて入れる。
- `stop` は今のまま（停止する）。スクリプトが見つからない（setup.sh 未実行）場合は `ON_FAILURE` によらず今のまま（setup.sh の実行を案内して停止する）。
- 既存の呼び出し元（波紋調査・工程6 Step A2.5・Step A-Prelim）は `ON_FAILURE` を渡さない（今のまま `stop`）。

**理由:** 呼び出し元の列挙を実際に合わせる。SPO の仕上げの中の再検査は補助の検査であり、設定の誤りで仕上げ全体を止めないため。

### 3.6 `xddp_config.py` の `KEY_DOCS`

**変更前・変更後:** 5つのキーの `consumer` の、影響仮説の確認についての部分を次のとおりにする（他の部分は変えない）。`load --list-keys` で確かめる。

| キー | 変更前（影響仮説の確認の部分） | 変更後 |
|---|---|---|
| `SPECOUT_SLICE` | なし | 末尾の説明の前に「・影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）」を足す |
| `SPECOUT_SLICE_H_AS` | なし | 同上 |
| `SPECOUT_SLICE_PYTHON_BIN` | 「影響仮説の確認（xddp-04-specout Step A-Prelim）」 | 「影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）」に置き換える |
| `DESIGN_COCHANGE_MIN_FIELDS` | 「xddp-04-specout Step A-Prelim 5.（仮説の確認。工程4a）」 | 「影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）」に置き換える |
| `DESIGN_COCHANGE_MAX_DEPTH` | 同上 | 同上 |

**理由:** 設定キーの使い手の一覧を実際に合わせる（CLAUDE.md「予約名と設定ファイル」）。

### 3.7 呼び出しの重複のテスト（`tools/harness/tests/test_hypotheses_check_contract.py`）

`ClaudeCode/.claude/skills/` と `ClaudeCode/.claude/agents/` の `.md` のうち、呼び出しの行（`scripts/specout_fieldtrace.py candidates` と `--stage specout` を両方含む行、`scripts/impact_hypotheses.py elements` を含む行）を書いているのは `xddp-common/procedures/hypotheses-check.md` だけであることを確かめる。

- 呼び出しはスクリプトのパスを `~/.claude/skills/…/scripts/` から書くので、`scripts/` 付きで照合する。`scripts/` の付かない説明の文（例: `agents/xddp-specout-prelim-agent.md` の `COCHANGE_DIGEST` の説明の「`specout_fieldtrace.py candidates --stage specout` の要約」）は対象外とし、変えない。
- `--stage specout` を付けない工程6 の `specout_fieldtrace.py candidates` は対象外。
- テストは、見つけた行が無い（`hypotheses-check.md` に呼び出しが無い）場合も失敗にする（切り出しを消したときに素通りしないため）。

**理由:** 3.1 の「1か所にまとめる」を、後の変更で崩さないため（`make test` に入る）。

### 3.8 README・設定ファイルのテンプレート

- README の `/xddp-04-specout` の行の「人が影響仮説のファイルを直していれば再検査してから書く」を、「人が影響仮説のファイルを直していれば、一緒に直す候補を作り直して再検査してから書く」に直す。「決定的処理スクリプト」の表の `impact_hypotheses.py` と `specout_fieldtrace.py` の呼び出し元に「共通プロシージャ『## Hypotheses Check』（xddp-04-specout Step A-Prelim・『## Specout Finish』）」を足す。`/xddp-04-specout` の行の「§5.8 は影響仮説の要約で最大30行」の後に「`SPECOUT_SLICE_PYTHON_BIN` の Python で判定エンジンの確認が失敗し、設定しない場合と同じ Python で候補を作ったとき、またはその Python でも失敗して候補を作らずに検査したときは、その旨を ⚠️ で注記する」を足す。SPO の節の表の Section 5.8 の行の「機械検査で残った不足の ⚠️ を含む」を「機械検査で残った不足の ⚠️、設定しない場合と同じ Python で候補を作ったとき・候補を作らずに検査したときの ⚠️ を含む」に直す。
- テンプレート `xddp-01-init/templates/xddp.config.md`:
  - `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` の説明の「xddp-04-specout の仮説の確認（工程4a…）も同じ値を使う」を「影響仮説の確認（工程4a の下調べの後と、影響仮説のファイルを直した後の SPO の仕上げ…）も同じ値を使う」に直す。
  - `SPECOUT_SLICE_PYTHON_BIN` の説明に「SPO の仕上げで影響仮説を検査し直すときは、この Python で判定エンジンの確認が失敗しても止めず、設定しない場合と同じ Python で続ける。それでも失敗すれば写しの追跡の候補を作らずに検査を進める。どちらも ⚠️ で示す（工程4a の開始時・Step A-Seed・波紋調査・工程6 では止まる）」を足す。
- フォローアップのプラン §4 の参照の直しは本プランの作成時に反映済み（ファイルは削除済み。§2 の対象外）。

### 3.9 SPO §5.8 への fallback の注記（`impact_hypotheses.py`）

**変更前:** `check.json` には、写しの追跡の候補をどの Python・判定エンジンで作ったかが無い。`spo-section` は §5.8 に、⚠️ の残った不足の行・表・要約の行だけを書く。

**変更後:**
- `check` に `--fieldtrace-fallback-from VALUE`・`--fieldtrace-fallback-to VALUE`（任意。両方そろえて、`--cochange-candidates` と一緒に指定する。片方だけ、または `--cochange-candidates` が無いときは exit 2）を足す。指定したときは `check.json` に
  `"fieldtrace_fallback": {"configured": VALUE_FROM, "used": VALUE_TO, "engine": （--cochange-candidates の JSON の "engine"）}` を書く。指定しないときは `"fieldtrace_fallback": null`。
- `spo-section` は、`--check-json` の `fieldtrace_fallback` が null でなければ、§5.8 の先頭（「⚠️ 機械検査で残った不足」の行の前）に次の行を書く（書き出しを定数 `FIELDTRACE_FALLBACK_PREFIX` にする）:
  「⚠️ 写しの追跡の候補は、`SPECOUT_SLICE_PYTHON_BIN`（`{configured}`）の Python で判定エンジンの確認が失敗したため、設定しない場合と同じ Python（`{used}`）で作った（判定エンジン: {engine}）。」
  規則判定（`engine` が `rule`）のときは「名前の一致だけの候補を含む。」を続ける。
- `check` に `--fieldtrace-unavailable`（任意。値を取らない）を足す。指定したときは `check.json` に `"fieldtrace_unavailable": true` を書き、指定しないときは `false`。`--cochange-candidates`・`--fieldtrace-fallback-*` と一緒に指定すれば exit 2。
- `spo-section` は、`fieldtrace_unavailable` が true なら、§5.8 の先頭（「⚠️ 機械検査で残った不足」の行の前）に次の行を書く（書き出しを定数 `FIELDTRACE_UNAVAILABLE_PREFIX` にする）:
  「⚠️ 判定エンジンを動かせなかったため、写しの追跡の候補を作っておらず、写しの追跡の漏れは検査していない。環境を直した後に検査するには `work/hypotheses/check.json` を消して SPO の仕上げを再実行する。」
- 注記は `check.json` から書くので、検査がやり直される（影響仮説のファイルを直す・`check.json` を消す）まで、仕上げのたびに §5.8 に残る。パスを直してから検査し直せば、`fieldtrace_fallback` が null になって消える。
- docstring・`--help` に新しい引数と `check.json` のキーを書く。`check.json` のキーの一覧（docstring の `knowledge_checked・fieldtrace_checked` 等）に `fieldtrace_fallback`・`fieldtrace_unavailable` を足す。
- テスト: (1) 引数を付けた `check` で `fieldtrace_fallback` が書かれ、`engine` が候補の JSON の値になる。付けないときは null。片方だけ、または `--cochange-candidates` が無いときは exit 2。(2) `fieldtrace_fallback` のある `check.json` で `spo-section` が先頭に注記の行を書き、`rule` のときは名前の一致の文が続く。null のときは書かない。(3) 注記の行（fallback の行・候補を作っていない旨の行のそれぞれ）のある §5.8 を S6 が通す（要約の行は今までどおりあるため）。(4) `--fieldtrace-unavailable` を付けた `check` で `fieldtrace_unavailable` が true になり、`--cochange-candidates`・fallback の引数と一緒なら exit 2。true の `check.json` で `spo-section` が先頭に候補を作っていない旨の行を書き、false では書かない。

**理由:** fallback の事実は、実行したときの出力だけだと後から確かめられない。SPO の読み手（工程5 以降の人・方式検討エージェント）にも、候補が設定どおりの Python で作られていないことがわかるようにする。仕上げのたびに消えないよう、検査の結果（`check.json`）と一緒に残す。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`（Step A-Prelim 手順5・Step A-Document・Step A-cross-propagate）、`/xddp-investigate`（Step 2 の SPO の仕上げ）、`/xddp-05-arch`（Step C の SPO の仕上げ）。
- 影響する工程: 工程4a・工程5、工程4a の後の母体調査の追加。
- トークン: エージェントの起動は増えない（4.9.1 で増えるのはスクリプト〔probe・elements・candidates・check〕で、下調べのエージェントは起動しない）。プロシージャの Read が増える（Step A-Prelim 手順5 で `hypotheses-check.md` を1件、4.9.1 の条件に当てはまるとき `ripple-engine-setup.md`・`hypotheses-check.md` の2件）。量は計測していない。
- 実行時間: 4.9.1 の条件に当てはまる（人が影響仮説のファイルを直した）ときだけ、`specout_fieldtrace.py candidates` の時間が増える。大きな母体での所要時間は確認していない（計測していない）。条件に当てはまらない通常の仕上げでは増えない。
- Step A-Prelim の振る舞い（`HYP_NOTES`・エージェントの起動・metrics の行）は変えない（3.2）。
- 後方互換性: 考慮しない（CLAUDE.md「後方互換性ポリシー」）。

**デグレードのリスク:**
- 3.1 でコマンドを移すとき、引数を落とす・変えると、Step A-Prelim の候補が変わる。文字列をそのまま移し、3.7 のテストで重複が無いことを、smoke で Step A-Prelim の候補が作られることを確かめる。
- 4.9.1 で `{HW}/` を消すので、`Hypotheses Check` が `error`・`format_error` で止まると `check.json` が無い。この状態の 4.9.2 は `--check-json` を付けずに `spo-section` を実行し、§5.8 に ⚠️ の行が出ない。ただし `stopped` で戻るので 4.9.2 には進まない。再実行すると `check.json` が無いので 4.9.1 の条件に当てはまり、やり直される。
- xddp-05-arch の `--from-step-c`、xddp-investigate の `finish` のように Ripple Engine Setup をしていない経路でも、4.9.1 が自分で行うので `SLICE_PY` が決まる。`SPECOUT_SLICE_PYTHON_BIN` のパスが誤っていても仕上げは止まらない（`ON_FAILURE: fallback`）。設定しない場合と同じ Python で候補を作り直し、fallback したことを ⚠️ で人に示す。fallback 先の Python に tree-sitter が無ければ規則判定になり、名前の一致だけの候補が混ざる（§5.8 の「写しの追跡の漏れ」が多めに出うる）。
- `ON_FAILURE` の既定は `stop` なので、既存の呼び出し元の振る舞いは変わらない。
- 対象外: fallback と、候補を作らずに進む扱いは、SPO の仕上げの再検査（Specout Finish 4.9.1）だけ。工程4a の開始時の Ripple Engine Setup（Step A-Prelim 手順5 の候補の作成もこの結果を使う）・Step A-Seed の同じ呼び出し口の関数の候補・波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・既存の調査で判定エンジンが使えない場合（`ENGINE_BLOCKED_REPOS`）・工程6 Step A2.5 は、同じ誤りで今までどおり止まる。これらに「設定の Python → 既定の Python → その検査を飛ばして進む（⚠️ を成果物に残す）」を当てはめるのは別のプランで扱う（波紋調査を飛ばしたときの SPO の注記を人の判断の `no-ripple.json` と書き分けること・直した後の戻り方・判定エンジンが調査の状態ファイルに固定されることを、そのプランで決める）。
- `ON_FAILURE: fallback` で続けられないときは `SETUP_ERROR` が返り、Specout Finish は写しの追跡の候補を作らずに検査して SPO の仕上げを進める。写しの追跡の漏れの検査が抜けるが、人への表示と §5.8 の ⚠️（`check.json` に残るので仕上げのたびに出る）で抜けたことがわかる。
- 3.2 で SKILL.md の「5.b」等の参照を直し損ねると、実行時に存在しない手順を探させる。refcheck はこの種の参照を検出しないので、確認項目で grep する。

---

## 5. 確認項目

- [x] `make test`（refcheck〔検査G: Procedures Index と `procedures/` の整合〕・全 unittest）が緑
- [x] 3.7 のテストが通る（`--stage specout` の candidates と `elements` の呼び出しの行が `hypotheses-check.md` にだけある）
- [x] `hypotheses-check.md` の a・b・c のコマンドが、フォローアップの後の SKILL.md 手順5 のものと同じ（引数を落としていない）
- [x] `ClaudeCode/.claude/` 配下の `.md`・`.py` に「Step A-Prelim 5.」「5.b」「5.c」を指す参照が残っていない（grep で確かめる）
- [x] `specout-finish.md` の Input に5つのキーがあり、apply の文3か所（xddp-04-specout Step A-Document〔Step A-cross-propagate はその再適用〕、xddp-investigate Step 2、xddp-05-arch Step C）がすべて渡している
- [x] xddp-investigate・xddp-05-arch の「reuse …」に `DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH` と既定値がある
- [x] `xddp_config.py load --list-keys` に 3.6 の使い手が出る
- [x] テンプレート `xddp.config.md` の `DESIGN_COCHANGE_*`・`SPECOUT_SLICE_PYTHON_BIN` の説明が 3.8 のとおり
- [ ] 工程4a の完了後に影響仮説のファイルに変わる事実を足して `/xddp-investigate {CR} finish --repo {repo}` を実行すると、`{HW}/elements.json`・`cochange-candidates.json` が作り直され、check に新しい候補が渡る（smoke。ユーザーが実施）
- [x] 影響仮説のファイルを直していない SPO の仕上げでは、probe・fieldtrace が走らない（4.9.1 の条件に当てはまらない）
- [ ] `SPECOUT_SLICE_PYTHON_BIN` に起動できないパスを指定して影響仮説のファイルを直した後の仕上げが、止まらずに設定しない場合と同じ Python で候補を作り直して完了し、fallback したこと（設定値・使った Python・判定エンジン）を ⚠️ で示す（smoke。ユーザーが実施）
- [ ] fallback した仕上げの SPO §5.8 の先頭に、設定値・使った Python・判定エンジンの ⚠️ の行がある。影響仮説のファイルを直さずにもう一度仕上げても残る。パスを直して `check.json` を消してから仕上げると消える（smoke。ユーザーが実施）
- [x] 3.9 のテストが通る
- [x] `ripple-engine-setup.md` の `ON_FAILURE: fallback` で、`SPECOUT_SLICE_PYTHON_BIN` が空のとき・fallback 先でも失敗するときは停止せずに `SETUP_ERROR` を返す
- [ ] `SETUP_ERROR` のとき、Specout Finish が `FIELDTRACE_UNAVAILABLE` = true で "## Hypotheses Check" を apply し（b を行わず `--fieldtrace-unavailable` を渡す）、止まらずに SPO を仕上げ、§5.8 の先頭に候補を作っていない旨の ⚠️ がある（smoke。ユーザーが実施）
- [x] `ripple-engine-setup.md` の既存の呼び出し元が `ON_FAILURE` を渡しておらず、既定の `stop` のまま
- [x] 実行時ファイルに設計根拠・プランへの参照を書いていない（refcheck 検査F）
- [x] 実行時ファイルで行番号による相互参照をしていない
- [x] 特定ドメインへの偏りがないか

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261122-hypotheses-recheck-in-finish-review.md](review/PLAN-20261122-hypotheses-recheck-in-finish-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-11-29 |
| 備考 | 2026-11-29 実装完了。make test 緑（refcheck errors=0。warning 2件は invoke-reviewer.md の既存のもので本プランと無関係。検査I の warning なし）。setup.sh で反映済み。smoke の4項目はユーザーが実施 |
