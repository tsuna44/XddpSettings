# Hypotheses Check

> xddp-common の共通プロシージャ。xddp-04-specout（Step A-Prelim 手順5 の「仮説の確認の手順」）と「## Specout Finish」（手順4.9）から apply される。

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
- `CHECK_CMD`: 手順5 で組み立てたコマンド（呼び出し元が `--metrics` を付けて再実行するため）
- `HYP_CHECK_NOTES`: 人に示す行（続けてよいもの。手順3〜5 の stderr 等）
- `COCHANGE_DIGEST`: `{HW}/cochange-digest-SPO-{CR}.md` があればそのパス、無ければ空
- `ERROR_TEXT`: `error` のときの stderr

`{OUT}` = `{CR_PATH}/04_specout/{repo}`、`{HW}` = `{OUT}/work/hypotheses`、`PY` = `$(command -v python3 || command -v python)`。
`HYP_CHECK_NOTES` は空で始める。

**Process:**
1. `{HW}/` をディレクトリごと消す（中の `elements.json`・`cochange-candidates.json`・`cochange-candidates.md`・
   `cochange-digest-SPO-{CR}.md`・`check.json`・`digest.md`・`spo-section.md` 等を含む。前の回の結果を提示・再利用しないため。
   手順3〜5 の各スクリプトは出力先の親ディレクトリを作る）。
2. `{OUT}/SPO-{CR}-hypotheses.md` が無ければ `HYP_STATUS` = `no_file` で戻る。
3. **変わる事実の抜き出し** — Run via Bash: `"$PY" ~/.claude/skills/xddp-common/scripts/impact_hypotheses.py elements --hypotheses {OUT}/SPO-{CR}-hypotheses.md --repo {repo} --cr {CR} --out {HW}/elements.json`
   - exit 1（書式の誤り）: `HYP_CHECK_NOTES` に stderr を足し、`HYP_STATUS` = `format_error` で戻る。
   - その他の exit 非0: `ERROR_TEXT` = stderr、`HYP_STATUS` = `error` で戻る。
4. **一緒に直す候補の作成** — 手順3 の stdout の `element_count` = 0 なら、この手順を行わず、手順5 で `--cochange-candidates` を渡さない。
   `element_count` > 0 で `FIELDTRACE_UNAVAILABLE` が true なら、候補を作らず、手順5 で `--cochange-candidates` の代わりに `--fieldtrace-unavailable` を渡す。
   それ以外は Run via Bash:
   `"{SLICE_PY}" ~/.claude/skills/xddp-04-specout/scripts/specout_fieldtrace.py candidates --stage specout --elements-file {HW}/elements.json --repo {repo} --repo-path {REPOS_MAP[repo]} --cr {CR} --engine {EFFECTIVE_SLICE_ENGINE} --slice-h-as {SPECOUT_SLICE_H_AS} --exclude '{EXCLUDE_PATTERNS}' --include-ext '{INCLUDE_EXTENSIONS}' --min-fields {DESIGN_COCHANGE_MIN_FIELDS} --max-depth {DESIGN_COCHANGE_MAX_DEPTH} --out-dir {HW} --human-out {HW}/cochange-candidates.md`
   - exit 0: 手順5 で `{HW}/cochange-candidates.json` を `--cochange-candidates` に渡す（確認対象の候補があれば要約 `{HW}/cochange-digest-SPO-{CR}.md` もできる）。
   - exit 1・5: `HYP_CHECK_NOTES` に stderr を足し、手順5 で `--cochange-candidates` を渡さない。
   - その他の exit 非0（2＝使い方の誤り等）: `ERROR_TEXT` = stderr、`HYP_STATUS` = `error` で戻る。
5. **機械検査** — Let `CHECK_CMD` = `"$PY" ~/.claude/skills/xddp-common/scripts/impact_hypotheses.py check --hypotheses {OUT}/SPO-{CR}-hypotheses.md --ledger {OUT}/work/documented-files.md --know-dir {DOCS}/{repo}/knowledge/code-knowledge （手順4 が exit 0 の場合のみ）--cochange-candidates {HW}/cochange-candidates.json （手順4 が exit 0 で FALLBACK_FROM が空でない場合のみ）--fieldtrace-fallback-from '{FALLBACK_FROM}' --fieldtrace-fallback-to '{FALLBACK_TO}' （手順4 で --fieldtrace-unavailable を渡すと決めた場合のみ）--fieldtrace-unavailable --out {HW}/check.json --digest-out {HW}/digest.md`
   （`--metrics` は付けない）。Run via Bash: `CHECK_CMD`。
   - exit 0・3: `HYP_STATUS` = `checked`、`CHECK_EXIT` = その値。
   - exit 1（書式の誤り）: `HYP_CHECK_NOTES` に stderr を足し、`HYP_STATUS` = `format_error`。
   - その他の exit 非0: `ERROR_TEXT` = stderr、`HYP_STATUS` = `error`。

   `{HW}/cochange-digest-SPO-{CR}.md` があれば `COCHANGE_DIGEST` = そのパス、無ければ空として戻る。
