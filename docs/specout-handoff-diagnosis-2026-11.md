# 工程4a・xddp-investigate の受け渡しの診断（2026-11）

> PLAN-20261114-phase-io-contracts の §7 未決7 で決めた「範囲を絞った診断」の結果。
> 直すのは別のプラン（PLAN-20261129-specout-handoff-contracts）で扱う。

## 1. 診断の条件

| 項目 | 内容 |
|---|---|
| 実施日 | 2026-11-22 |
| 対象のコミット | 193b2d4（`ClaudeCode/.claude/` に未コミットの変更なし。2026-11-27 に、その後も変わっていないことを確かめた） |
| 範囲A | 工程4a の本体: `xddp-04-specout/SKILL.md`・`module-documentation.md`・`impact-hypotheses.md`、specout 系の4エージェント（prelim・specout・classifier・document）、`xddp-04-specout/templates/` |
| 範囲B | `xddp-investigate/SKILL.md`、`xddp-common/procedures/ripple-*.md`・`specout-finish.md` |
| 範囲外 | Excel 変換、`specout_slice` の内部、工程11・CR クローズ |
| 方法 | サブエージェント2つが、書く側と読む側を読み、キー・見出し・列・語彙・案内のコマンドを照らし合わせた。スクリプトは `--help` と、LLM が書くファイルを読む定数・出力 JSON のキーだけを確かめた |
| 実行による確認 | していない。LLM が実際に間違えるか（列をずらす・古い行を残す等）は、どれも確かめていない |

行番号はすべて 193b2d4 の時点の値。プランに写すときは測り直すこと。

## 2. まとめ

| 範囲 | 🔴 | 🟡 | 🔵 | 計 |
|---|---|---|---|---|
| A: 工程4a の本体 | 0 | 6 | 7 | 13 |
| B: xddp-investigate・ripple・specout-finish | 1 | 5 | 8 | 14 |
| 合計 | 1 | 11 | 15 | 27 |

### 2.1 確かめた人

- **Claude（メインのセッション）が両側を読んで確かめた:** B#1、A#1、A#4 の3件。
- **それ以外の24件:** サブエージェントの報告だけで、Claude は確かめていない。表の「確度」列はサブエージェントが付けたもの（✅ 両側を読んだ／🔶 LLM の振る舞いや推測を含む）。

### 2.2 A と B で重なっている指摘

同じ食い違いを両方の範囲から見つけたもの。直すときは1件として扱う。

| A | B | 内容 |
|---|---|---|
| A#11 | B#3 | 「書き直される節」として人に示す一覧に、§9（document agent の行）と §10 が無い。A は `SKILL.md:984`、B は `specout-finish.md:139-140`・`xddp-investigate/SKILL.md:221, 253` を挙げている |
| A#7 | B#7 | prelim agent の Inputs に、どのモードで必須かが書かれていない。A は hypotheses モード、B は additional モードを挙げている |
| A#3 | B#10 | §9 の document agent の行。A は「解決しても消えない」、B は「テンプレートの注記に書き手として載っていない」。別の食い違いだが、同じ行の扱い |

### 2.3 主な指摘

| 指摘 | 重大度 | 内容 | 確かめた人 |
|---|---|---|---|
| B#1 | 🔴 | `callslot` の調査は、件数の照合でやり直しを選んで取り除くと、再実行しても作り直されず SPO から消えたままになる | Claude |
| B#2 | 🟡 | 人の調査・`arch-*` の調査は、取り除いた後に案内されるコマンドにシンボルが無く、やり直せない（`arch-*` は抜け出せない） | サブエージェント |
| A#1・A#2 | 🟡 | 観察メモ → SPO §4.1・§5.6 の「ファイルパス」列を落とす規則が、テンプレートと逆（§4.1 は落とすべきでなく、§5.6 は落とすべき） | A#1 は Claude、A#2 はサブエージェント |
| A#3 | 🟡 | document agent が §9 に書いた ❓／⚠️ の行が、解決しても消えない | サブエージェント |
| A#4 | 🟡 | 工程4a の A3 で人が直した影響仮説が、§5.8 に反映されないまま工程4b に進む | Claude |
| A#5 | 🟡 | テンプレートの節のコメントは「空欄なら書く」だが、実際は入力が変われば埋まっている節も書き直す | サブエージェント |
| A#6 | 🟡 | 人が「関係あり」にした仮説で使う側がディレクトリのとき、機械検査は不足と言い続けるが、エージェントはその行を直せない | サブエージェント |
| B#4 | 🟡 | `assemble-spo` の `sections_missing`（見出しが無く書けなかった節）を誰も読まない | サブエージェント |
| B#5 | 🟡 | Count Check の「追記の文」を渡すキーが定義されておらず、波ループの経路では文が落ちる | サブエージェント |
| B#6 | 🟡 | 工程4a 自身の仕上げが止まっているときも、`document` が `/xddp-investigate finish` を勧める | サブエージェント（確度 🔶） |

### 2.4 Claude が確かめた3件の根拠

1. **B#1:** [ripple-count-check.md:52-54](../ClaudeCode/.claude/skills/xddp-common/procedures/ripple-count-check.md#L52-L54) は「取り除いてから `{RERUN_COMMAND}` を再実行」と案内する。`callslot` の `RERUN_COMMAND` は `/xddp-04-specout {CR}` だが、[xddp-04-specout/SKILL.md:694-698](../ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md#L694-L698) は「`pending` が false で行が無い」場合は何もしない。この分岐は、人が取り消した調査を作り直さないための規則。
2. **A#1:** [xddp-specout-document-agent.md:69-70](../ClaudeCode/.claude/agents/xddp-specout-document-agent.md#L69-L70) は「観察メモの『ファイルパス』列を落とす」と指示する。一方、[04_specout-summary-template.md:75](../ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md#L75) の §4.1 は「ファイルパス」列を持つ。
3. **A#4:** [SKILL.md:975](../ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md#L975) は「直したら SPO の仕上げで再検査され §5.8 に反映される」と書く。しかし、人が直したとき（`CHANGED`）に動くのは Final Review Pass だけ（[SKILL.md:996-1012](../ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md#L996-L1012)）。

## 3. 別のプランで扱うときの注意

- 確度が 🔶 のもの、およびClaude が確かめていない24件は、プランの Before/After を書く前に両側を読んで確かめること。
- `xddp-04-specout/SKILL.md` は PLAN-20261114-phase-io-contracts と PLAN-20261122-hypotheses-recheck-in-finish も直す。後に実装するプランで行番号を測り直すこと。
- A#4 は PLAN-20261122-hypotheses-recheck-in-finish と範囲が重なるおそれがある。重なりは確かめていない。
- 各報告の「直し方の案」はサブエージェントの案で、まだ検討していない。

---

## 4. 診断A: 工程4a（xddp-04-specout）主経路の書く側と読む側の食い違い

対象: `CC/` = `ClaudeCode/.claude/`。読んだもの: `CC/skills/xddp-04-specout/SKILL.md`（全行）、`module-documentation.md`、`impact-hypotheses.md`、
agents `xddp-specout-prelim-agent.md`・`xddp-specout-agent.md`・`xddp-specout-classifier-agent.md`・`xddp-specout-document-agent.md`、
templates（prelim-index・seed-candidates・hypotheses・documented-files・funcmap・summary・cross-repo の見出し、discovery-log の見出し）。
スクリプトは `--help` と、LLM が書くファイルを読む定数・出力 JSON のキーだけを確かめた。
除外（既知）: cross テンプレ §11 が変更履歴である件、spec-writer の「Section 4/5 CRS への反映事項」、レビューループの ⬜ 未対応。

### 食い違い

| # | 重大度 | 確度 | 約束 | 書く側 (file:line) | 読む側 (file:line) | 食い違い | 起きること |
|---|---|---|---|---|---|---|---|
| 1 | 🟡 | ✅ 両側を読んだ／🔶 LLM の振る舞い | 累積観察メモ「外部副作用」→ SPO §4.1 の列 | 観察メモの列 `識別子 \| ファイルパス \| 副作用種別 \| 対象 \| 備考`（`CC/skills/xddp-04-specout/module-documentation.md:61`）。SPO §4.1 の列も同じ5列で `ファイルパス` を持つ（`CC/skills/xddp-04-specout/templates/04_specout-summary-template.md:75`） | document agent「§4 … 観察メモの「ファイルパス」列を落として SPO のテーブルの列構成に合わせる」（`CC/agents/xddp-specout-document-agent.md:69-70`）。同じエージェントの副作用なしの例は `\| （副作用なし） \| {ファイルパス} \| — \| — \| — \|` でファイルパスを残している（同 :73-74） | §4.1 は落とす列が無いのに「落とす」と指示している。同じ節の中の例と矛盾する | §4.1 が4列の行で書かれて表の列がずれるか、ファイルパスが抜ける（どちらになるかは LLM しだい）。直し方の案: 規則を「SPO の表に無い列だけを落とす」にする |
| 2 | 🟡 | ✅／🔶 | 累積観察メモ「非機能特性」→ SPO §5.6 の列 | 観察メモは6列で `ファイルパス` を持つ（`module-documentation.md:69`）。SPO §5.6 は5列で `ファイルパス` を持たない（`templates/04_specout-summary-template.md:254`） | document agent §5.6「観察メモの「非機能特性」の行のみ」（`xddp-specout-document-agent.md:95`）。「ファイルパス」列を落とす規則は「§4 だけに当て」と書いている（同 :98-99） | 列を落とす必要があるのは §5.6 なのに、規則は §4 にしか当てないと書かれている（#1 と逆向き） | §5.6 に6列の行が5列の表へ転記され、列がずれる恐れがある。直し方の案: 列を落とす規則を §5.6 にも当てる |
| 3 | 🟡 | ✅（スクリプト）／🔶（LLM） | SPO §9 の LLM の行の寿命 | document agent が §9 に「❓ 影響仮説 {仮説ID}」「⚠️ 影響仮説の機械検査で残った不足」「⚠️ 非機能特性の懸念」を書く。規則は「既にあれば置換」だけで、消す規則が無い（`xddp-specout-document-agent.md:96-97, 109-111`） | `assemble-spo` は §9 の `[自動転記]` 以外の行をすべて残す（`CC/skills/xddp-04-specout/scripts/specout_bfs.py:7864-7867`） | 人が判定を直す（例: 確認できず → 関係あり）か不足が解消すると、document agent はその行を書かなくなる。それでも古い行は誰にも消されない | 解決済みの「❓ 影響仮説 H-n」「⚠️ 残った不足」が §9 に残り、工程4b 以降に未解決の確認事項として渡る。直し方の案: document agent に「該当の無くなった ❓／⚠️ 行を消す」を足す |
| 4 | 🟡 | ✅ | A3 で直した影響仮説が §5.8 に入る時期 | SKILL A3 の成果物の案内「影響仮説（…人が判定を直してよい。直したら SPO の仕上げで再検査され §5.8 に反映される）」（`CC/skills/xddp-04-specout/SKILL.md:975`） | A3 で `CHANGED` のときに走るのは Final Review Pass だけ（`SKILL.md:996-1012`）。`human-review-gate.md`・`final-review-pass.md` に finish・assemble・hypotheses の語は無い（grep で確認）。SPO の仕上げ（`specout-finish.md`）は再実行しない | A3 で人が影響仮説を直しても、§5.8 と document agent の §7（「影響仮説 H-n」）は作り直されないまま Step B に進む | Step B の spec-writer が古い §5.8・§7 の SPO で CRS を更新する。人は「反映される」と読んで気付かない。直し方の案: A3 の案内に「`/xddp-04-specout {CR}` を再実行したときに反映」と書くか、変わっていれば仕上げを再実行する |
| 5 | 🟡 | ✅ | LLM が書く欄を再実行で書き直すか | テンプレの節コメントは「書き手: document agent。空欄のまま残っていれば再実行で書く」（`templates/04_specout-summary-template.md:33, 48, 65, 203, 210, 237, 261, 289`） | 実際は、入力の指紋が変われば agent を起動して Edit で置き換える（`CC/skills/xddp-common/procedures/specout-finish.md:144-146`、`xddp-specout-document-agent.md:60-61`）。SKILL A3 も「…§7 は書き直されます」と案内している（`SKILL.md:984`） | 節コメントは「埋まっていれば残す」と読める。実際は埋まっていても書き直す | SPO を見て §2〜§4・§5.3 等を直した人が、コメントを信じて再実行し、直した内容を失う。直し方の案: コメントを「入力が変わると再実行で書き直す」にする |
| 6 | 🟡 | ✅（スクリプト）／🔶（LLM） | 人が「関係あり」と判定した仮説の使う側がディレクトリのとき | SKILL A-Seed は、人の指示で判定を `関係あり`、根拠を `人の判断: {理由}（{TODAY}）` にする（`SKILL.md:504`）。使う側はディレクトリ `src/ctl/` のままでもよい（`templates/04_specout-hypotheses-template.md:7`） | `check` は判定が関係ありで使う側がディレクトリなら `related_not_located` を不足にする（`CC/skills/xddp-common/scripts/impact_hypotheses.py:509-510`）。`impact-hypotheses.md:119` はその行の使う側を絞れと言うが、同 :122 は根拠が `人の判断:` で始まる行を変えるなと言う | 機械検査が不足と言い続ける一方で、エージェントはその行を直すことを禁じられている | 毎回 exit 3 で仮説の確認のエージェントが起動され、何も直らず、digest に「残った不足: 場所の無い関係あり」が出続ける（人には見える）。直し方の案: `人の判断:` の行は related_not_located の対象から外すか、SKILL が使う側の絞り込みを人に尋ねる |
| 7 | 🔵 | ✅ | prelim agent の hypotheses モードの入力 | SKILL の hypotheses の呼び出しは SUMMARY/MODULE/INDEX/LEDGER_TEMPLATE、BASELINE/CROSS/LATEST_SPECS_DIR、DOCS、MODULE_CATALOG_FILE、ENTRY_POINTS、SPECOUT_MAX_FILES_PER_MODULE、図のレベルを渡さない（`SKILL.md:326-339`） | prelim agent の Inputs は、これらを下調べ専用とも optional とも書いていない（`CC/agents/xddp-specout-prelim-agent.md:28-43`） | 必須の入力と読める項目が、hypotheses モードでは渡されない | 実害は見当たらない。hypotheses モードの手順（`impact-hypotheses.md:6-7`）は渡された入力だけを使う。直し方の案: Inputs に「`initial` のみ」を書く |
| 8 | 🔵 | ✅ | hypotheses モードで impact-hypotheses.md を読む回数 | — | prelim agent の手順1でも手順2でも `impact-hypotheses.md` を Read する（`xddp-specout-prelim-agent.md:150-151`） | 同じファイルを2回 Read するよう指示している | トークンが少し無駄になるだけ |
| 9 | 🔵 | ✅ | cross SPO の節名 | SKILL A-cross の節名「Section 2: リポジトリ間構造図」「Section 3: リポジトリ間シーケンス図」「Section 7: データアクセスマトリクス」。Section 1 は挙げていない（`SKILL.md:745-754`） | テンプレの見出しは `## 1. 概要`・`## 2. 構造図`・`## 3. シーケンス図`・`## 7. データアクセスマトリクス（CRUD）`（`templates/04_specout-cross-repo-template.md:12, 24, 35, 118`） | 節名が言い換えになっている。§1 は指示に無い | §1 が書かれないまま残る恐れがある。§7 の見出しには、CLAUDE.md がドメイン中立性の点で偏った表現としている「CRUD」が入っている |
| 10 | 🔵 | ✅ | SPO §1・§8 の書き手 | 下調べの prelim agent が §1・§8 を書く（`xddp-specout-prelim-agent.md:207`、`module-documentation.md:322-323`） | テンプレの §1・§8 のコメントは「書き手: スクリプト（assemble-spo）。手で直さない」（`templates/04_specout-summary-template.md:12, 299`） | 書き手が二重になっている。仕上げでスクリプトが上書きするので、残るのはスクリプトの内容 | 下調べの後・仕上げの前（A-Seed で提示する下調べ資料）だけ LLM の §1・§8 が見える。実害は小さい |
| 11 | 🔵 | ✅ | A3 の案内に挙がる「書き直される節」 | document agent は §10 も書き直し、§9 に行を書く（`xddp-specout-document-agent.md:96-97, 109-112`） | A3 の案内は「§2〜§4・§5.3・§5.4・§5.6・§5.7・§7 は書き直されます」（`SKILL.md:984`） | §10 と §9 の LLM の行が案内に無い | 人が §10 を直しても、再実行で失われうる |
| 12 | 🔵 | ✅ | テスト可能性の語彙 | 観察 b の値は `DI可能`／`密結合`／`シングルトン`／`未確認`（`module-documentation.md:100-103`） | SPO §5.5 の値は「DI可能／密結合／シングルトン混在／未確認」（`templates/04_specout-summary-template.md:228`） | 単独の値が「シングルトン」か「シングルトン混在」かが合っていない | スクリプトは値をそのまま写すので、表の語彙が揃わないだけ |
| 13 | 🔵 | ✅ | Step A2 の cross の分岐 | `For each {repo} in AFFECTED_REPOS` の中に「repo が "cross" の場合のみ」の参照資料がある（`SKILL.md:912, 930-932`） | `AFFECTED_REPOS` に cross は入らない。cross は Step A2-cross が扱う（`SKILL.md:947-964`） | 使われない分岐が残っている | 害は無い。読みにくいだけ |

### 食い違いが無かったもの

- prelim agent・下調べ（initial）の呼び出し: 渡すキー（`SKILL.md:255-279`）と Inputs（`xddp-specout-prelim-agent.md:24-46`）が一致する。PRELIM_MODE を渡さないときの既定は `initial`（同 :47）。
- prelim agent・hypotheses の呼び出し: `PRELIM_MODE: hypotheses`・`HYPOTHESIS_TARGETS_FILE`・`COCHANGE_DIGEST` 等（`SKILL.md:326-339`）が Inputs（`xddp-specout-prelim-agent.md:47-52`）と `impact-hypotheses.md:6-7` の入力一覧に一致する。PRELIM_MODE の語彙（initial/additional/requested/hypotheses）も一致する。
- discovery-setup（xddp-specout-agent）の呼び出し: キー（`SKILL.md:361-374`）と Inputs（`xddp-specout-agent.md:24-44`）が一致する。返す `excluded_entry_points` の要素 `{symbol, reason}`（`specout_bfs.py:4065`）を SKILL の提示 `{シンボル}`・`{除外理由}`（`SKILL.md:445`）が使う。
- 下調べ索引: テンプレの見出し・列（`templates/04_specout-prelim-index-template.md:5-11`）を specout-agent が読む（`xddp-specout-agent.md:132-136`）。読むスクリプトは無い（grep で確認）。
- シード候補表: テンプレの見出し・列・由来の語彙・☑／☐（`templates/04_specout-seed-candidates-template.md:6-19`）と `specout_bfs.py:275-289` の定数が一致する。警告の語（未ヒット・フィルタ後0件・ヒット過多・予算超過。`SKILL.md:446`）と `specout_bfs.py:289-292`、注記行の頭（`specout_bfs.py:295`）も一致する。
- 台帳: 列・工程の語彙・`確認できず`（`templates/04_specout-documented-files-template.md:4,8`、`module-documentation.md:48`）が `specout_bfs.py:299-305` と一致する。
- 累積観察メモ: 5つの節名と「ファイルパス」列（`module-documentation.md:60-78`）が `specout_bfs.py:307-308, 3785-3792` と一致する。§5.5 の列（`specout_bfs.py:7668-7671`）とも一致する。
- 影響仮説のファイル: 見出し・列・対象の種別・変わり方・判定・由来の語彙（`templates/04_specout-hypotheses-template.md:14-24`）が `impact_hypotheses.py:96-170` と一致する。SKILL が人の指示で書く `人の判断: …`・`人が追加`・`未確認`（`SKILL.md:504-506`）も `impact_hypotheses.py:147-149, 158` と一致する。人が「関係なし」にした `人が追加` の行は human_rejected にならない（`impact_hypotheses.py:511-512`）。
- check.json の不足の種類とキー（`impact_hypotheses.py:189-222`）が、`impact-hypotheses.md:112-120` の表のキー・理由の文言と一致する。
- digest.md: 1行目が件数の行、「関係ありで資料の無い使う側」、最後の行が「残った不足:」（`impact_hypotheses.py:563-582`）。これを使う `SKILL.md:341, 438, 1111` と一致する。§5.8 の先頭の ⚠️ の行（`impact_hypotheses.py:715`）も document agent の参照（`xddp-specout-document-agent.md:111`）と一致する。
- 写しの追跡の要約のファイル名 `cochange-digest-SPO-{CR}.md`（batch_name `SPO-{CR}.md`: `impact_hypotheses.py:682`、`specout_fieldtrace.py:797`）が `SKILL.md:312, 339` と一致する。
- classifier の出力 JSON: キーと classification の語彙（`xddp-specout-classifier-agent.md:48-75`）が `specout_bfs.py:183-188`（CLASS_VALUES）・`merge_classification.py:74-155`・`specout_bfs.py:2487-2600` と一致する。チャンクのキー `known_symbols.{visited,searched_frontier,current_wave}`・`scope_summary`・`commands`（`specout_bfs.py:2258-2279`）、`[MEDIUM:path]` の形（`specout_bfs.py:169`）も一致する。scope_summary は `init --scope-summary-file`（`SKILL.md:570`）経由で、discovery-setup の `_scope-summary.md`（`xddp-specout-agent.md:247`）から入る。
- SKILL.md が使うサブコマンドと `--flag` はすべて存在する（`--help` で確認）: specout_bfs の run-list・status・extend・run-remove・run-add・run-adopt・seed-preview・init・write-seed-candidates・prelim-metrics、specout_slice の callslot-candidates・callslot-choose・probe、specout_fieldtrace の candidates、impact_hypotheses の usecases・elements・check、xddp_metrics の phase-start・record、xddp_progress の history-add・note-add。選択肢も一致する（`--choice {none,recommended,selected}`、`--origin` に specout・callslot・cross-propagation、`--by` に specout・human・cross-propagation、`--engine`/`--slice-engine {slice,rule}`、`--stage specout`、`--seed-gate {true,false}`、`--event phase_complete`）。
- seed-preview の stdout のキー（`specout_bfs.py:4154-4155, 4235-4241`）が `SKILL.md:416-418` と一致する。callslot-candidates・callslot-choose のキー（`specout_slice.py:4520-4544, 4634, 4708, 4738-4739, 4817`）が `SKILL.md:400-402, 457-466, 470-471, 518` と一致する。
- run-list・status --brief・extend のキー（`specout_bfs.py:3008-3022, 3147, 4900-4932`）が `SKILL.md:172-193, 677, 1047-1050` と一致する。
- ripple-summary.json の `direct_modules`・`adopted_runs`（`specout_bfs.py:5486-5493`。specout-finish は常に `--repo-dir` で実行する: `specout-finish.md:50`）が `SKILL.md:915-917` と一致する。Step E の数値のキー（`specout_bfs.py:2934-2936, 6673, 8208-8219`）が `SKILL.md:1118-1128` と一致する。
- discovery-log の見出し（`templates/04_specout-discovery-log-template.md`、`specout_bfs.py:223-254`）が、document agent の参照（「## 未ヒット投入シンボル（Wave 0）」・「## 凡例」。`xddp-specout-document-agent.md:45, 126, 138`）と SKILL Step E（`SKILL.md:1122-1127`）と一致する。
- SPO §5.0 の「資料」の あり／なし と、波紋調査なし・採用なしの注記（`specout_bfs.py:4492, 4665-4666, 5351`）が document agent（`xddp-specout-document-agent.md:90-92`）と一致する。
- §5.7 の5列（`module-documentation.md:77`、`templates/04_specout-summary-template.md:267`）が document agent の「5列のまま転記」（`xddp-specout-document-agent.md:98-102`）と一致する。
- funcmap の直接呼び出し元数の語彙（`0(新)`・`0(済)`・`—`・`確認要`・`{n}(確認済)`。`templates/04_specout-funcmap-template.md:11, 27-28`）が document agent（`xddp-specout-document-agent.md:123-144`）と一致する。
- cross §4 の列（`templates/04_specout-cross-repo-template.md:71`）が `SKILL.md:747` と一致する。
- 設定キー `SPECOUT_MAX_WAVE_DEPTH` は変数 `MAX_WAVE_DEPTH` へ写される（`xddp_config.py:84`）。`SKILL.md:25, 708, 1125` の両方の表記と整合する。
- `/xddp-investigate` の案内の文法（ripple --adopt --repo、unadopt/remove --name、document --repo）が `xddp-investigate/SKILL.md:4` と一致する。Step E（`SKILL.md:1126`）の `--repo` の無い案内も、マルチリポジトリでは尋ねる（`xddp-investigate/SKILL.md:51-52`）ので通る。

### 確かめていないこと

- `CC/skills/xddp-common/procedures/ripple-*.md`・`specout-finish.md`・`hypotheses-check.md` の中身。担当外のため、#4・#5 の根拠に使った箇所だけを読んだ。document agent・追加下調べ・依頼調査の呼び出し（specout-finish・xddp-investigate 側）の渡すキーは見ていない。
- spec-writer（Step B）が SPO のどの節を読むか（#4 の影響の大きさ）。
- #1・#2・#3・#6 で、LLM が実際に列をずらすか・古い行を残すか（実行していない）。
- `assemble-spo` が §9 以外の LLM の欄（§2〜§4・§5.3 等）をどう扱うか。§9 の扱いだけを読んだ。
- `xddp_progress.py` の `--step 4a`・`4b`・`5` の値の検査、`artifact_lint.py` の SPO 検査、reviewer チェックリスト（SPO）。
- `specout_bfs.py` の `_parse_seed_candidates`・`_parse_ledger` の細部（列名の定数と照合しただけ）。

---

## 5. 診断B: xddp-investigate と ripple 系・specout-finish プロシージャの約束の食い違い

対象ルート: `ClaudeCode/.claude/`（以下 `CC/` を省略して書く）。読み取りだけ行った。リポジトリのファイルは編集していない。

前提: 依頼にあった `skills/xddp-common/procedures/hypotheses-check.md` は**存在しない**（`ls skills/xddp-common/procedures/` で確認）。
仮説の確認の手順は `skills/xddp-04-specout/impact-hypotheses.md`「## PRELIM_MODE: hypotheses の手順」と specout-finish.md 手順4.9 にある。前者は今回読んでいない。

### 食い違い

| # | 重大度 | 確度 | 約束 | 書く側 (file:line) | 読む側 (file:line) | 食い違い | 起きること |
|---|---|---|---|---|---|---|---|
| 1 | 🔴 | ✅ | 調査を取り除いて `{RERUN_COMMAND}` を再実行すれば、調査が作り直される | ripple-count-check.md:52-54（不一致で A を選んだときの案内）。ripple-engine-check.md:34-37（選択肢3）、ripple-wave-loop.md:41-43、ripple-wave-resume.md:15-16 も同じ文 | xddp-04-specout/SKILL.md:684-689（`callslot` の `RERUN_COMMAND` は `/xddp-04-specout {CR}`。`pending` が false で行が無い場合は「何もしない」） | `callslot` の調査は、取り除いた後に再実行しても作り直されない（`callslot-choose --mark-started` の後は `pending` が false） | 人は案内どおり「やり直す」を選んで取り除き、再実行する。ところが `callslot` は何の通知もなく作り直されず、その結果は SPO から消えたままになる。直し方: `callslot` 用の案内文を分ける（シード確認で選び直すよう示す）か、`run-remove` のときに `pending` を戻す |
| 2 | 🟡 | ✅ | 同上（xddp-investigate が作った調査・`arch-*` の調査） | ripple-count-check.md:52-54 ほか #1 と同じ。`RERUN_COMMAND` = `/xddp-investigate {CR} ripple --name {NAME} --repo {repo}`（xddp-investigate/SKILL.md:83、xddp-05-arch/SKILL.md:262） | xddp-investigate/SKILL.md:69-76（`arch-` で始まる名前にシンボルを付けると停止する。シンボルが無ければ続きとして手順4へ進む）。ripple-run.md:29（調査が無く `symbols` も空なら `FAILED`「シンボルが無い」）。xddp-investigate/SKILL.md:89（`FAILED` のときも「同じコマンドで続きから行えます」と伝える） | 取り除いた後の `RERUN_COMMAND` にはシンボルが入っていない。人の調査では「シンボルを求める」で止まる。`arch-*` では、シンボルを付けると拒否され、付けなければ `FAILED` になり、同じコマンドを勧められて抜け出せない | 案内どおりにやり直せない。人には分かるが、`arch-*` はどう直せばよいかの道筋が無い。直し方: 案内文の `RERUN_COMMAND` にシードを含める。`arch-*` は `/xddp-05-arch` の再実行へ案内する |
| 3 | 🟡 | ✅ | SPO の仕上げで書き直される節を人に知らせる（`REWRITTEN_SECTIONS`） | xddp-specout-document-agent.md:96-97（§9 末尾に非機能の懸念を書く）、:109-111（§9 末尾に「❓ 影響仮説」「⚠️ 機械検査で残った不足」を書く。同じ仮説ID の行は置き換える）、:112（§10 を書く） | specout-finish.md:139-140（LLM が書く欄を「§2〜§4・§5.3・§5.4・§5.6・§5.7・§7」とする）。xddp-investigate/SKILL.md:221（人への確認文が同じ範囲）、:253（報告） | 書き直される節に §9（document agent の行）と §10 が入っていない | 人が §9 の document agent の行や §10 を直していると、知らされないまま置き換えられる。`spo-backup` との差分を見れば気付ける。直し方: 列挙に §9（document agent の行）と §10 を加える |
| 4 | 🟡 | ✅ | `assemble-spo` の stdout で呼び出し元が見るべき項目 | specout_bfs.py:8225（`sections_missing`。SPO に見出しが無く書けなかった節。`_replace_table` は見出しが無いと False を返す: specout_bfs.py:6729-6735） | specout-finish.md:124（保持するキーに `sections_missing` が無い） | 書けなかった節を誰も読まない | 人が SPO の見出しを消したり変えたりしていると、§5.8 などのスクリプトが書く欄が黙って書かれず、`ok` で終わる。直し方: 手順5 で `sections_missing` が空でなければ人へ伝える |
| 5 | 🟡 | ✅ | Count Check の「やり直し」の案内に、呼び出し元が渡した追記の文を添える | ripple-count-check.md:55（「呼び出し元が追記の文を渡した場合は、それを続けて伝える」。ただし Input:9-10 にそのキーが無い）。xddp-04-specout/SKILL.md:211（波ループの前の検証では追記の文を添える） | ripple-wave-loop.md:219-221（波ループ終了時の検証で Count Check を呼ぶとき、`SEED_GATE_NOTE` を渡していない）。xddp-04-specout/SKILL.md:626（初回の調査では波ループに `SEED_GATE_NOTE` を渡している） | 追記の文を渡すキーが定義されていない。波ループの経路では文が落ちる | 工程4a の初回の調査が波ループで完了し、件数が合わずに A を選ぶと、「下調べ資料と候補表は残り、シード確認から再開します」が伝わらない。直し方: Count Check の Input に `SEED_GATE_NOTE` を定義し、波ループから渡す |
| 6 | 🟡 | 🔶 | `document` の実行中に工程4a の SPO の仕上げが途中で止まっていたら、どこから再開するか | xddp-investigate/SKILL.md:140（`specout-finish.json` が `running` なら `/xddp-investigate {CR} finish` を案内する） | xddp-investigate/SKILL.md:118（`finish` は Step 2 の手順2以降だけを行う。手順1 の「工程4a が ✅ 完了か」を確かめない）。specout-finish.md:9（per-repo progress table は更新しない） | 工程4a 自身の仕上げが止まっていても `running` になる。それでも xddp-investigate 側の再開を勧めている | 工程4a の途中で `/xddp-investigate finish` によって SPO が仕上がる。工程4a の per-repo 表や progress は更新されない。その後の `/xddp-04-specout` の再実行でどう扱われるかは確かめていない。直し方: 工程4a が 🔄 なら `/xddp-04-specout {CR}` へ案内する |
| 7 | 🔵 | ✅ | 下調べエージェントの Inputs のうち、どのモードで必須か | xddp-specout-prelim-agent.md:24-46（`BASELINE_SPECS_DIR`・`SUMMARY_TEMPLATE`・`INDEX_TEMPLATE`・`HYPOTHESES_TEMPLATE` 等に optional もモード限定も付いていない） | specout-finish.md:71-98（`additional` では `HYPOTHESES_TEMPLATE`・`USE_CASES_FILE`・`KNOWLEDGE_DIR` を渡さない）。xddp-04-specout/SKILL.md:325-340（`hypotheses` ではテンプレート類・SPECS_DIR を渡さない） | 必須に見える入力を、モードによっては渡していない | 本文はモード別の節で必要なものだけを使っており、実害は確認できない。直し方: Inputs に「`initial` のみ」等を書き添える |
| 8 | 🔵 | ✅ | classifier の `CHUNK_FILE`・`OUT_FILE` のパス | ripple-wave-loop.md:162-163（`{R}/work/waves/…`。`{R}` = `{CR_PATH}/04_specout/{repo}/ripple/{run}`） | xddp-specout-classifier-agent.md:29,34（`{OUTPUT_DIR}/work/waves/…`。`OUTPUT_DIR` は入力に無い） | 書き方が古い（調査ごとのディレクトリの段が無い） | パスは呼び出し元がそのまま渡すので、実害は無い |
| 9 | 🔵 | ✅ | 人が使えない調査の名前 | xddp-investigate/SKILL.md:13,69（`initial` で**始まる**名前を拒否する） | specout_bfs.py `_expected_origin`（`initial` は完全一致だけ。`initial-x` は由来 `human` として受け付ける） | 規則の幅が違う | `initialize-x` のような名前を人が使えない。不便なだけ |
| 10 | 🔵 | ✅ | §9 の書き手の注記 | 04_specout-summary-template.md:316-320（document agent が書くのは「非機能特性の懸念の転記」だけとある） | xddp-specout-document-agent.md:109-111（影響仮説の ❓・⚠️ の行も §9 に書く） | テンプレートの注記に書き手が足りない | 人が §9 の行の出どころを誤解しうる。スクリプトは表の行のうち `[自動転記]` 以外を残す（specout_bfs.py:7864-7871）ため、行は失われない |
| 11 | 🔵 | 🔶 | `MODULE_DOC_FILES` の出どころ | specout_bfs.py:8222-8228（`assemble-spo` の stdout に `modules`〔`**plan`〕・`module_docs_written` がある） | specout-finish.md:151（「資料のあるモジュールの資料の一覧」とだけ書き、どこから取るかを書いていない） | LLM が自分で一覧を組み立てる | 統合パス・分割パスが混ざると、資料の一部を渡し漏らすおそれがある（推測）。直し方: stdout の `module_docs_written` 等から転記すると明記する |
| 12 | 🔵 | ✅ | 影響仮説の機械検査の結果を、台帳の変化に合わせて取り直す | specout-finish.md:108（`check` は影響仮説のファイルが `check.json` より新しいときだけ再実行する） | impact_hypotheses.py:518-522,578（`related_undocumented`〔関係ありで資料の無い使う側〕は台帳から求め、`digest.md` に書く） | 追加下調べや `document` で台帳が増えても `check.json`・`digest.md` は古いまま | `digest.md` の「関係ありで資料の無い使う側」に、もう資料のあるファイルが残る。§5.8 の「資料」列は `spo-section` が台帳から求め直すので正しい（impact_hypotheses.py:719,758） |
| 13 | 🔵 | ✅ | 使わない入力 | specout-finish.md:11（Input に `IS_MULTI`） | specout-finish.md の本文（`IS_MULTI` は Input の行にしか出てこない） | 定義しているのに使っていない | 実害なし |
| 14 | 🔵 | ✅ | 台帳を読むもの | 04_specout-documented-files-template.md:3（読むのは「`doc-targets` / `prelim-metrics`」とある） | specout_bfs.py（`doc-request`・`assemble-spo`・`ripple-summary` も台帳を読む）、impact_hypotheses.py:432 | 注記が足りない | 実害なし（列の構成は一致している） |

### 食い違いが無かったもの（確かめて一致していたもの）

- **Ripple Engine Setup:** Input と Output（ripple-engine-setup.md:9-11）が、呼び出し元の xddp-investigate/SKILL.md:77-79、xddp-04-specout/SKILL.md:129-131、xddp-05-arch/SKILL.md:255-257 と一致する。xddp-06-design/SKILL.md:283-284 は返り値の一部だけを受け取るが、これは許される。
- **Ripple Run:** Input（ripple-run.md:11-17）が、xddp-investigate/SKILL.md:80-88、xddp-04-specout/SKILL.md:607-612・702-707・880-885、xddp-05-arch/SKILL.md:258-266 と一致する。`REPO_RUNS` の要素のキー（`run`・`origin`・`symbols`・`meta_file`・`entry_identity`・`adopt`・`adopted_by`・`RERUN_COMMAND`）も一致する。Output の `DONE`・`FAILED` は呼び出し元が受け取っている。
- **由来・採用者の語彙:** 使っている値 `human`・`architect-agent`・`cross-propagation`・`callslot`・`specout`、および `--by` の `human`・`step5`・`cross-propagation`・`specout` が、specout_bfs.py:4648-4654 と一致する。名前と由来の対応は `_expected_origin` と一致する。
- **meta.json:** 書く側（xddp-investigate/SKILL.md:72-73）のキー `approach`・`reason`・`seeds`・`entry_identity` を、`run-add` がそのまま読む（specout_bfs.py `cmd_run_add`）。
- **Ripple Run から Ripple Engine Check・Ripple Wave Loop・Ripple Run Outputs への受け渡し:** ripple-run.md:61-63・71-75・78-79 が、各 Input（ripple-engine-check.md:10-12、ripple-wave-loop.md:11-14、ripple-run-outputs.md:9-10）と一致する。`ACTIVE_RUNS` の要素 {`run`, `RUN_DIR`, `RERUN_COMMAND`} も一致する。
- **Wave Loop から Count Check:** ripple-wave-loop.md:219-221 が ripple-count-check.md:9-10 と一致する（追記の文は #5）。
- **Wave Loop から classifier:** 渡すキー（ripple-wave-loop.md:158-166）が xddp-specout-classifier-agent.md:26-35 の Inputs と一致する。
- **Specout Finish:** Input と Output（specout-finish.md:11-17）が、xddp-investigate/SKILL.md:224-230、xddp-04-specout/SKILL.md:719-725、xddp-05-arch/SKILL.md:488-494 と一致する。返り値 `FINISH_STATUS`・`REWRITTEN_SECTIONS`・`SPO_BACKUP`・`ADOPTED_RUNS` の名前も一致する。
- **specout-finish 4.3 から下調べエージェント（additional）:** 列挙したキーはエージェントの Inputs にあり、返答の形式 `OK:` も一致する（specout-finish.md:99、prelim-agent.md:100）。`TARGETS` の行の形式「- {ファイル} → モジュール {module}・書き先 {output_file}」は、specout-finish.md:96、xddp-investigate/SKILL.md:177、prelim-agent.md:48 で一致する。「（追記）」の印も一致する。
- **`GAP_REVIEWED_FILE` の書式:** エージェントが書く表の頭（prelim-agent.md:90-97）が、スクリプトの `GAP_REVIEWED_COLUMNS`・`関係なし`（specout_bfs.py:4464-4466）と一致する。
- **台帳の列と工程の語:** テンプレート（04_specout-documented-files-template.md:8）が `LEDGER_COLUMNS` と `LEDGER_PHASES`（specout_bfs.py:299-306）と一致する。`確認できず` も一致する。
- **依頼調査の返答の語:** `確認できず`・`助言`・`追加の観察なし`・`資料にできなかった` が、prelim-agent.md:136-141 と xddp-investigate/SKILL.md:186,189 で一致する。
- **specout-finish 6 から document agent:** 渡すキー（specout-finish.md:147-169）が xddp-specout-document-agent.md:20-29 の Inputs と過不足なく一致する。返答の形式 `OK:` / `NG:` も一致する。
- **影響仮説のファイル:** テンプレートの見出しと列（04_specout-hypotheses-template.md:14-24）が、impact_hypotheses.py:97-119 の `HEADING_*` と `*_COLUMNS` と一致する。`check`・`spo-section` の引数（specout-finish.md:109,113）は `--help` に存在する。`--know-dir` のディレクトリが無い場合の扱いも確かめた（impact_hypotheses.py:626）。
- **スクリプトのサブコマンドと引数:** 次のサブコマンドについて、md に書かれた `--flag` がすべて `--help` に存在することを確かめた。
  - specout_bfs.py: run-list, run-add, run-adopt, run-unadopt, run-remove, doc-suggest, doc-request, doc-request-record, doc-append-check（snapshot/verify/restore/discard と `--restore`）, assemble-spo, doc-targets, ripple-summary, ripple-digest, verify-sweep, ripple-trace, finish-record, funcmap-counts, commit-assemble-inputs, init, search, extend, status, switch-engine, merge-frontier, commit-wave
  - merge_classification.py、specout_slice.py（probe, classify, seed-summary）、specout_verify_counts.py、xddp_progress.py（show, note-add, history-add）
  - assemble-spo の `--layout-only` の組み合わせの検査（specout_bfs.py:7971-7990）は、xddp-investigate/SKILL.md:160（requested・`--files-file` あり・`--max-files` なし）、specout-finish.md:68（seed-direct・`--max-files` あり）と合っている。
- **stdout のキーと読む側の一致:**
  - `run-list` の `runs[].approach / state / confirmed_file_count / name_only_file_count / truncated_count / adopted`・`adopted_runs`・`adopted_unreadable`（specout_bfs.py `cmd_run_list`）
  - `status --brief` の `slice_engine / max_wave_depth / truncated_wave_limit_count / wave_write_complete`、`extend` の `state`
  - `run-remove` の `was_adopted / moved_to / propagation_reset`、`run-adopt` の `changed`
  - `doc-suggest` の `reason=no-adopted-runs / candidates / candidate_count`
  - `doc-request` の各キー（specout_bfs.py:8473-8478）と `batches[].mode / module`（`append` / `new`。specout_bfs.py:8235-8236,8450）
  - `ripple-summary` の `prelim_gap_files / direct_modules / seed_direct_file_count / confirmed_file_count`、`doc-targets` の `doc_targets / over_limit_files`、`ripple-trace` の `omitted_*_count`、`funcmap-counts` の `skipped_runs`
- **ファイル名:** `ripple/runs.json`・`ripple/_removed/`・`work/no-ripple.json`・`work/specout-finish.json`・`work/doc-request-log.md`・`work/doc-append-backup/` が、スクリプトの定数（specout_bfs.py:4643,4660,4663,8242 ほか）と一致する。
- **CRS の更新:** xddp-spec-writer-agent に渡すキー（xddp-investigate/SKILL.md:239-247）が、工程4b の呼び出し（xddp-04-specout/SKILL.md:1023-1030）と、エージェントの Inputs（xddp-spec-writer-agent.md:18-36）に合っている。
- **Regression Status:** 呼び出し（xddp-investigate/SKILL.md:211）が、regression-status.md:10 の Input と一致する。`FORMAT_ERROR`・`STALE` は Output にある。

### 確かめていないこと

- `skills/xddp-04-specout/impact-hypotheses.md` の本文と、`PRELIM_MODE: hypotheses` の呼び出しの細部（xddp-04-specout の本流であり、別の担当）。
- `skills/xddp-04-specout/module-documentation.md`（エージェントが読む規則）。追記の節 `### 2.7`・`### 2.A.10` の位置を、`doc-append-check verify` が検査する範囲と照らし合わせていない。
- `doc-request-record` が `--done-file` の行の書式（ファイルパスだけか）をどう読むか。xddp-investigate/SKILL.md:187 は「ファイルを Write」とだけ書いている。
- #6 で、`/xddp-investigate finish` の後に `/xddp-04-specout` を再実行したときの扱い（`finish-needed` と per-repo 表）。
- `ripple-summary` が §9 に書く `[自動転記]` の行の接頭辞を、`ctx["notes"]` に付けているか（specout_bfs.py:7868 の `auto` の行には付けていないように見えるが、`ctx["notes"]` の中身は読んでいない）。
- xddp-05-arch の `build-arch-agent-paths.md` の返り値（xddp-05-arch/SKILL.md:485-487 では "## Specout Doc Levels" の代わりに使っている）。
- スクリプトの内部処理の正しさ（今回は引数・見出し・列・キーの名前だけを照合した）。
