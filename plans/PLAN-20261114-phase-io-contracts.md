# PLAN-20261114-phase-io-contracts

作成日: 2026-11-14  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

工程1〜10 の成果物（REQ・ANA・CRS・SPO・DSN・CHD・TM・CODING・VERIFY・TSP・TRS・progress.md）を、
あるスキル・エージェントが書き、別のスキル・エージェントが読む約束に、食い違いが無いかを診断した（2026-11-14）。
PLAN-20261103-contract-audit の段階2a は知識ハブ（code-knowledge・AI_INDEX・知見ログ・latest-specs・rulebook）だけを対象にし、
工程の成果物どうしの約束（段階2b）は行っていない（`docs/xddp-contract-audit-2026-11.md` の「6. 段階2b の候補」）。
本プランは、今回の診断で見つかった食い違いを直す。

### 1.1 診断の方法と範囲

- 対象リビジョン: 06f2185（`main`）で診断した。行番号と変更前の記述は、2026-11-15 に P2（0c8f88b）と P5（PLAN-20261115-project-rulebook-contracts。測り直した時点では未コミットの作業ツリーで、その後 ead5025 でコミットされた）の実装の後の状態で測り直し（1.4）、
  さらに 2026-11-22 に 5f3b5bf・193b2d4（影響仮説・一緒に直す箇所の知見とその手直し）の後の状態で測り直し（1.5）、
  2026-11-29 に 800a85e（HEAD。3800e0b〔open-items-gate〕・cfff769〔heading-loss-check〕等の後）の状態で測り直した値（1.6）。1.3 の表と 3. の行番号は 1.6 の値に直してある。パスの `CC/` は `ClaudeCode/.claude/` の略。
- 方法: メインのセッション1つで行った。(1) 成果物のパスの形をすべてのスキル・エージェント・スクリプトから抜き出して突き合わせた、
  (2) 工程1〜10 のテンプレートの見出し・表の列と、スキル・エージェントが参照する節番号・節名・列名を突き合わせた、
  (3) progress.md のテンプレートの工程の行と `STEP_NUM` の値を突き合わせた、(4) レビュー修正ループが修正エージェントに渡す入力と、エージェントの入力の定義を突き合わせた。
- **追加の診断（2026-11-14。7. の 4. の人の判断による）:** 最初の診断で確かめていなかった範囲のうち、次を確かめた（D13〜D17）。
  - スクリプトの構文解析とテンプレートの書式: CRS のテンプレートを `artifact_lint.py --doc-type CRS`・`crs_view.py --format tree` に、
    SPO のテンプレートを `artifact_lint.py --doc-type SPO` に通した。`chd_sp_coverage.py`・`chd_regression.py`・`chd_cochange.py` の見出し・列名の定数、
    `specout_bfs.py` の `SEED_CANDIDATE_COLUMNS`・`LEDGER_COLUMNS`、`merge_classification.py` のキーを、テンプレート・エージェントの出力の定義と突き合わせた。
    `xddp_review_brief.py` の `_extract_markers` を、レビュー結果のテンプレートで実行した。
  - レビュー結果ファイルの書式（`review-template.md`・`xddp-reviewer.md` の Output・`xddp-revise`・`xddp-plan-review`・`crs_view.py`）
  - `xddp-sync-design`・`xddp-feedback` の、DSN のリビジョンと CHD の同期の受け渡し（対象の決め方と、エージェントの報告の参照）
- **確かめていないこと:**
  - `specout_bfs.py` の `assemble-spo` が書く SPO の節の中身、`specout_slice.py`・`specout_fieldtrace*.py`、`crs_md2excel.py`・`excel_dump.py`（Excel の往復）
  - 工程4 の下調べ・波紋調査の LLM どうしの受け渡し（`prelim-index.md` 等）、`xddp-investigate`・`xddp-status`・`xddp-set-profile`・`xddp-abort` の全文
  - 工程11・close が工程の成果物を読む約束（段階2a の A1・A3・A4 が監査済み）
  - スキルの実行による再現（再現したのは D13 だけ）。別の検証者による確認も行っていない（段階2a は監査者と検証者を分けた）
- 確度の凡例は段階2a と同じ: ✅ 両側を読んで確かめた／🔶 推論（LLM の振る舞いに依存する）。
  重大度: 🔴 黙って失われる・誤った内容が下流に渡る／🟡 人が気付ける・限定的な条件で起きる／🔵 記述の不整合。

### 1.2 食い違いが無かったもの

- 成果物のパス・ファイル名の形（`{CR_PATH}/0N_…/` 配下。食い違って見えた `TM.md`・`03_req-review.md` 等は、スクリプトのテストの中の値だけ）
- progress.md の工程の行（`CC/skills/xddp-01-init/templates/00_progress-management-template.md:15-29`）と、スキルが渡す `STEP_NUM` の値（1〜11・4a/4b・6a/6b・10a/10b/10c）
- CRS §2・§3.1・§4、CHD §2・§3・§4・§6・§7、TM §1〜§3、DSN comparison §4・§5 を参照する節番号と節名
- CHD のファイルの集合（インデックス＋UR別のバッチ）と、DSN のファイルの集合（インデックス・approach・comparison）の渡し方
- CRS のテンプレートの USDM の構造と、`artifact_lint.py`（CRS の検査の指摘 0件）・`crs_model.py`（`crs_view.py` が UR・SR・SP をすべて木に出す）
- CHD のテンプレートの §4・§4.1・§7・§7.1・インデックスの §2 の見出しと列名と、`chd_sp_coverage.py:38-39`・`chd_regression.py:47-50,150-158`・`chd_cochange.py:38-39` の定数
- SPO のテンプレートの §4.1・§4.2・§5.5〜§5.7 と `artifact_lint.py` の S1〜S5（節を見つけたうえで未記入を報告する）
- `seed-candidates.md`・`documented-files.md` のテンプレートの列と `specout_bfs.py:275-277,298`（食い違えばスクリプトが失敗して止まる）、分類エージェントの JSON と `merge_classification.py` のキー
- レビュー結果ファイルの「## 2. 指摘事項と対応内容」の6列と対応状況の値（`review-template.md`・reviewer・`xddp-revise/SKILL.md:71`・`crs_view.py:287-293`）
- TRS の「## 3. NG詳細」の「対応確認項目」「原因分析」「変更設計書への影響」の行と、`CC/skills/xddp-common/scripts/cochange_knowledge.py:434-443`（`TRS_ITEM_DESIGN_IMPACT = "変更設計書への影響"`・`TRS_IMPACT_PLACE_RE = ^あり\s*[（(](.*)[）)]`。`:592-598` で値を読む。呼び出し元は `CC/skills/xddp-close/SKILL.md:448-449` の `--trs-dir`）。
  5f3b5bf で入った読む側で、2026-11-22 の測り直し（1.5）で見つけた。3.7 はこの行の名前と値の書式を変えない
  （「対応確認項目」は `:597`・`:674` で文字列のまま報告に写すだけで、書式を解釈しない。3.9 の書式の変更の影響を受けない）
- CRS のレビュー修正の入力（D1。診断の時点では食い違っていた）: 3800e0b（PLAN-20261114-open-items-gate）で、`CC/agents/xddp-spec-writer-agent.md` が
  `MODE` に `fix` を定義し（`:19`）、`REVIEW_FILE (MODE=fix のみ)`（`:23`）と `### MODE=fix` の手順（`:164-170`）を持つようになった。
  渡す側（`CC/skills/xddp-03-req/SKILL.md:94-101`・`CC/skills/xddp-02-analysis/SKILL.md:171-177` の `MODE: fix`・`REVIEW_FILE`・`ANA_FILE`）と合っている（1.6）。
  同じ呼び出しの残り（2026-11-29 に両側を読み直した）: `FIX_STRATEGY`・`ADDITIONAL_FIXES` が定義に無いこと（D2。3.2 で直す）と、spec-writer の `REQUIREMENTS_DIR`（`:20`）・`TEMPLATE_FILE`（`:26`）に使うモードが書かれておらず、`MODE=fix` では渡されないこと（🔵 相当。`### MODE=fix` の手順はこの2つを使わない。本プランでは直さない）

### 1.3 見つかった食い違い（17件: 🔴0・🟡12・🔵5。うち D1 は 3800e0b で解決済みで、本プランでは直さない。残り16件: 🟡11・🔵5）

| # | 重大度 | 確度 | 約束 | 書く側 | 読む側 | 食い違い | 起きること |
|---|---|---|---|---|---|---|---|
| D1 | —（解決済み） | ✅ | CRS のレビュー修正の入力 | `CC/skills/xddp-03-req/SKILL.md:94-101`・`CC/skills/xddp-02-analysis/SKILL.md:171-177`（`MODE: fix`・`REVIEW_FILE` を渡す） | 診断の時点（06f2185）の `CC/agents/xddp-spec-writer-agent.md:19` は `MODE` が `create`／`update`／`update-design` の3つで、`REVIEW_FILE` の定義が無かった | 3800e0b で spec-writer が `MODE=fix`・`REVIEW_FILE`・`### MODE=fix` の手順を定義し、食い違いは無くなった（1.2・1.6）。本プランでは直さない（3.1）。修正モードの直し方が固定の「minimal targeted edit」である点は D2 で扱う | — |
| D2 | 🟡 | ✅（起きることは 🔶） | 修正方針と横展開の結果の受け渡し | `CC/skills/xddp-common/procedures/review-loop.md:72`（`FIXER_PARAMS` に `FIX_STRATEGY`・`ADDITIONAL_FIXES` を足す） | `CC/agents/*.md`（`grep -c 'FIX_STRATEGY\|ADDITIONAL_FIXES'` がすべて 0） | 5つの修正エージェントのどれも、この2つの入力を定義していない。`review-loop.md` を使わずオーケストレーターがその場で直す SPO（`CC/skills/xddp-04-specout/SKILL.md:939-940`）・cross の成果物（`CC/skills/xddp-common/procedures/cross-artifact-review.md:37`）は `FIX_STRATEGY` を読まない。SPEC（`CC/skills/xddp-11-specs/SKILL.md:395-416`・`CC/skills/xddp-survey/SKILL.md:392`）は種類を限った自動修正を1回行うだけで、`FIX_STRATEGY.SPEC` を使わないが、設定テンプレート（`CC/skills/xddp-01-init/templates/xddp.config.md:446-454`）は SPEC の値を置いている | 設定 `FIX_STRATEGY.*` と、横展開調査（`:71`）で見つけた追加の修正が、修正に反映される保証が無い。SPEC の値は変えても何も変わらない |
| D3 | 🟡 | ✅ | SPO から CRS への反映事項の節 | repo の SPO: `CC/skills/xddp-04-specout/templates/04_specout-summary-template.md:288`「## 7. 変更要求仕様書への反映事項」（`CC/agents/xddp-specout-document-agent.md` が書く）。cross の SPO: `CC/skills/xddp-04-specout/SKILL.md:754` は「Section 11: CRS への反映事項（cross）」と書くが、テンプレート `04_specout-cross-repo-template.md:181` の §11 は「変更履歴」で、反映事項の節は無い | `CC/agents/xddp-spec-writer-agent.md:142`（`"Section 4/5: CRS への反映事項"` を集める） | 節番号（4/5 と 7 と 11）・節名（「CRS への反映事項」と「変更要求仕様書への反映事項」）が合わない。cross はテンプレートに節が無い | repo は節名の意味で読める可能性が高い（🔶）。cross は書く場所が決まっておらず、反映事項が変更履歴の節に混ざる・書かれない |
| D4 | 🔵 | ✅ | cross の SPO の「共有インタフェース一覧」 | テンプレート `04_specout-cross-repo-template.md:66`（§4 が「共有インタフェース一覧」。CRUD は §7 `:118`） | `CC/agents/xddp-architect-agent.md:111-112`（「共有インタフェース一覧の節は存在しない（Section 4 は CRUD図）」として §3 を代わりに読む） | 読む側の記述がテンプレートと合わない。また `xddp-05-arch` は cross の DSN を自分で書き（`CC/skills/xddp-05-arch/SKILL.md:152`）、architect に `REPO_NAME: cross` を渡す呼び出しは `xddp-05-arch`・`xddp-sync-design`・`xddp-investigate` の SKILL.md に無い | 今は使われない分岐に、誤った記述が残っている |
| D5 | 🟡 | ✅（起きることは 🔶） | cross の DSN・CHD の構成 | `CC/skills/xddp-05-arch/SKILL.md:157-161`（Section 2〜5 を SKILL に直接書く）・`CC/skills/xddp-06-design/SKILL.md:114-124`（番号の無い `###` の2つの表）。どちらもテンプレートが無い | `CC/skills/xddp-common/procedures/cross-artifact-review.md`（`DOCUMENT_TYPE: DSN`／`CHD` で reviewer を呼ぶ）→ `CC/skills/xddp-common/reviewer-checklists/DSN.md:15-21`（2案以上の比較・「Section 5 guidance」）・`CHD.md:15-35`（Section 4・6・7、Before/After）。`cross-artifact-review.md` は `NEXT_DOCUMENT_TYPE` も渡すので、`DSN.md:23`「Downstream Readiness: DSN → CHD」・`CHD.md:37`「CHD → TSP」も当たる | チェックリストは repo の DSN・CHD の構成を前提にしていて、cross の構成（DSN の §5 は「リスクと軽減策」。CHD に §4・§7 は無い）に当てはまらない | cross のレビューで、構成の違いが指摘として出るか、当てはまる項目だけを LLM が選ぶかが決まらない |
| D6 | 🟡 | ✅（段階2b の候補 2b-1 と同じ） | cross の CHD の「影響リポジトリ」 | `CC/skills/xddp-06-design/SKILL.md:120-124`（「インタフェース変更サマリ」の列は インタフェース／変更種別／breaking） | `CC/skills/xddp-common/SKILL.md:141`（「インタフェース変更サマリー」で「影響リポジトリ」として挙がる repo を足す）・`CC/skills/xddp-common/reviewer-checklists/SPEC.md:31` | 読む側が使う「影響リポジトリ」の列が無い。節名も「サマリ」と「サマリー」で揺れる | 工程11 の `AFFECTED_REPOS` の追加条件と SPEC レビューの照合に、拠り所が無い |
| D7 | 🔵 | ✅（段階2b の候補 2b-4 と同じ） | cross の CHD の「変更種別」の値 | `CC/skills/xddp-06-design/SKILL.md:124`（例は `新規追加` だけ。値の一覧は無い） | `CC/agents/xddp-coder-agent.md:31`（`新規追加`・`変更` だけを見る）・`CC/skills/xddp-07-code/SKILL.md:237-239`・`CC/skills/xddp-08-verify/SKILL.md:172-174`・`CC/agents/xddp-verifier-agent.md:90-92`（`新規追加`・`変更`・`削除` を見る。`削除` は「confirm the deletion was carried out」だけ）・`CC/skills/xddp-11-specs/SKILL.md:305-327`（表の行ごとにインタフェースの仕様を生成・更新する。`削除` の扱いは無い） | 値の語彙が書く側で決まっていない（読む側は `新規追加`／`変更`／`削除`）。coder は `削除` を見ない。工程7・8 の `削除` は何を確かめるかが書かれていない。工程11 は `削除` の行の扱いが無い。repo の CHD §6 は `追加／変更／削除`（`06_change-design-document-template.md:203`）で、語が違う | 削除したインタフェースが工程7 で実装から漏れうる。工程11 で、削除したインタフェースの仕様書を更新・新規作成しうる |
| D8 | 🟡 | ✅ | TRS のカバレッジの記録先 | `CC/agents/xddp-test-runner-agent.md:42`（Section 1 に C0%・C1% を書く）。テンプレート `10_test-results-template.md` の §1 の表（`:13-21`）にカバレッジの行は無い | `CC/skills/xddp-10-test-run/SKILL.md:130-131`（TRS の Section 1 から C0%／C1% を読む） | テンプレートに行が無いので、行のラベルと書式がエージェント任せ | 合否判定（`MIN_COVERAGE` との比較）に使う値の場所が、実行ごとに変わりうる |
| D9 | 🟡 | ✅ | TRS の「CHD変更提案」「CRS変更提案」の記録先 | `CC/agents/xddp-test-runner-agent.md:68-69`（Section 3 の「remarks column」に足す）。テンプレートの §3 は「項目／内容」の表で、備考の列は無い。あるのは「変更設計書への影響」「変更要求仕様書への影響」の行（`:47-48`） | `CC/skills/xddp-10-test-run/SKILL.md:191-192`（Section 3 に「CHD変更提案」か「CRS変更提案」のある NG を数える）・`:273`。テンプレートの「変更設計書への影響」の行は `CC/skills/xddp-common/scripts/cochange_knowledge.py:439-443,592`（CR クローズの一緒に直す箇所の出どころ (c)）が読む | 書く先の列が無く、同じ内容を表す行（影響）と語（変更提案）が2つある。読む側も2つに分かれている（10-test-run は「変更提案」、cochange_knowledge は「影響」の行） | 設計影響のある NG の判定（`DESIGN_IMPACT_REPOS`）が、書き方によって漏れうる |
| D10 | 🔵 | ✅ | TM・CRS §3.1 の「テスト」列を書く工程 | `CC/skills/xddp-10-test-run/SKILL.md:299-328`（Step C。progress は 10c） | テンプレートの注記 `CC/skills/xddp-03-req/templates/03_change-req-spec-template.md:181`・`CC/skills/xddp-06-design/templates/06_tm-template.md:15`（「工程9（テスト設計）完了時／完了後」） | 書くのは工程10c だけ（`xddp-09-test/SKILL.md` に TM の記述は無い）。注記は工程9 と書いている | 工程9 の後に TM を見た人が、テスト列が空であることを不具合と受け取る |
| D11 | 🟡 | ✅（起きることは 🔶） | TC の「対応確認項目」の書式 | TSP テンプレート `09_test-specification-template.md:36,42,48`（§3.1〜§3.3 は `CHD #{番号}`）・`:52,56`（§3.4 は `{CHD のバッチファイル名} #{番号}`。CHD の # はバッチファイルごとに振られるため） | `CC/agents/xddp-test-writer-agent.md:124`（対応確認項目から SP網羅マトリックスを作る）・TRS テンプレート `10_test-results-template.md:42`（`CHD #{番号}`） | CHD がバッチに分かれると、§3.1〜§3.3 と TRS の `CHD #{番号}` はどのバッチの確認項目かを特定できない | SP網羅マトリックス（§4.1）と、そこから作る TM のテストケース列（D10 の Step C）が、別の確認項目に結び付きうる |
| D12 | 🟡 | ✅（段階2b の候補 2b-3 の残り） | 過去の TSP・TRS の受け渡しと記録先 | `CC/skills/xddp-09-test/SKILL.md:36-42`（オーケストレーターが過去の TSP・TRS を読み、「TSP の "referenced past test specs" section に記録する」） | `CC/agents/xddp-test-writer-agent.md`（過去の TSP・TRS の入力は無い。`CC/skills/xddp-09-test/SKILL.md:96-100` の `WRITER_CALL_SHARED` にも無い）・TSP テンプレート（その節は無い） | 読んだ内容をテスト設計エージェントに渡しておらず、記録する節も無い | 過去に失敗した回帰テストの知見が、TC に反映されない |
| D13 | 🟡 | ✅ 再現 | レビュー結果ファイルの「未解決の指摘」の数え方 | `CC/skills/xddp-common/templates/review-template.md:32,40`（指摘の行の重要度 `🔴 重大` と、「重要度の定義」の表の `🔴` の行）・`CC/agents/xddp-reviewer.md` の Output（直した指摘も行を残し `✅ 対応済` にする） | `CC/skills/xddp-common/scripts/xddp_review_brief.py:164`（review のファイルで `🔴` を含む行をすべて `review_critical`〔未解決レビュー指摘〕にする） | 対応状況を見ない。「重要度の定義」の表の行も数える。テンプレートに `_extract_markers` を実行すると 32行目・40行目の2件が出る | 人レビューゲートのブリーフで、🔴 の指摘が無い・すべて対応済みのレビューにも「未解決レビュー指摘」が出て、本当に残っている指摘が埋もれる |
| D14 | 🔵 | ✅（起きることは 🔶） | レビューループの終了条件 | 同上（対応済みの行に `🔴`・`🟡` が残り、定義の表にも常にある） | `CC/skills/xddp-common/procedures/review-loop.md:66,70`・`CC/skills/xddp-04-specout/SKILL.md:939-940`・`CC/skills/xddp-common/procedures/cross-artifact-review.md:37`（「No 🔴/🟡」「🔴/🟡 found」）・`:39`（インラインで直した後に「count remaining 🔴 rows」。インラインの修正ではレビュー結果ファイルが更新されないので、直した指摘と「重要度の定義」の表の行も残存として数える） | 条件が対応状況（`⬜ 未対応`）を言っていない。`xddp-plan-review/SKILL.md:81-82,95` は「`⬜ 未対応` の行だけ」と書いている | 文字どおりに読むと 2回目以降は終了しない。LLM が意味で補っている |
| D15 | 🟡 | ✅（起きることは 🔶） | DSN のリビジョンのファイル名 | `CC/skills/xddp-sync-design/SKILL.md:33`（`DSN-{CR}-rev{N}.md`）・`:100,112`（レビュー結果を同じディレクトリの `DSN-{CR}-rev{N}-review.md` に書く） | `CC/skills/xddp-sync-design/SKILL.md:27-31`（`DSN-{CR}-rev*.md` を glob し、件数 + 1 を次の番号、最大番号を現在の DSN にする）・`CC/skills/xddp-feedback/SKILL.md:66`（同じ glob の最大番号） | glob がレビュー結果のファイルにも合う。レビュー結果が `review/` の下に無いので、`xddp_review_brief.py:149` の review の判定（パスに `review` のディレクトリがある）にも合わない | 2回目の sync-design の番号が 3 になる・レビュー結果が「現在の DSN」や feedback の対象に選ばれうる |
| D16 | 🔵 | ✅ | CHD の同期エージェントの報告の参照と「該当変更」の値 | `CC/agents/xddp-chd-sync-agent.md:66-70`（手順8 の報告。「該当変更」が `「該当なし」` から変わるかを報告する。`plan Section 4 risk #5` という参照が `:70` と `:32` の2か所にある） | `CC/skills/xddp-feedback/SKILL.md:297`（「Section 3.7 Process手順8」の報告）・インデックスのテンプレート `06_change-design-document-index-template.md:25-27`（値は `あり／なし`） | エージェントに「Section 3.7」は無い。「該当変更」の値の語が `該当なし` と `なし` で違う。エージェントの定義にプランへの参照が残っている | 値の語の違いで、インデックスの更新が `あり／なし` 以外の値になりうる |
| D17 | 🟡 | ✅（起きることは 🔶） | sync-design の後の「最新の DSN」 | `CC/skills/xddp-sync-design/SKILL.md:33`（リビジョンを別のファイルに書き、元の DSN は変えない） | `CC/skills/xddp-feedback/SKILL.md:66`（リビジョンを優先）／`CC/skills/xddp-revise/SKILL.md:45`・`CC/skills/xddp-review/SKILL.md:31`（comparison.md・approach-A.md を対象にし、リビジョンを見ない）／`CC/skills/xddp-common/procedures/build-design-spec-params.md`（`DSN-{CR}.md`・comparison.md を designer に渡す） | 最新の DSN がどれかが、読む側で違う | sync-design の後に `/xddp-revise arch`・`/xddp-review arch` を実行すると、古い DSN を直す・レビューする |

D6・D7・D12 は、段階2a の報告書の「6. 段階2b の候補」に既に載っている（2b-1・2b-4・2b-3）。2b-2（`SPECOUT_DIAGRAM_LEVEL` の説明）は今回は確かめていない。

### 1.4 P2・P5 の実装の後の測り直し（2026-11-15）

`git diff --stat 06f2185` で、本プランが参照するファイルのうち変わったものを挙げ、そのファイルの参照だけを測り直した（変わっていないファイルの行番号は 06f2185 のまま有効）。

| ファイル | 変わったこと | 本プランへの影響 |
|---|---|---|
| `CC/skills/xddp-05-arch/SKILL.md` | Step A-cross が `CROSS_RULEBOOK_CONTEXT` を `load-steering-context.md`（`INCLUDE_CROSS: true`）で読むようになり（`:148-150`）、rulebook を適用する箇条書き（`:154-156`）が節番号ではなく見出し名で参照するようになった。per-repo の architect の呼び出しと `FIXER_PARAMS`（`:334-341`）に `RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}` が加わった | 行番号 +2（D4 `:152`、D5 `:157-161`）。3.5 で構成の箇条書きを消すとき、rulebook の読み込みと適用の箇条書きは残す（3.5 に追記） |
| `CC/skills/xddp-06-design/SKILL.md` | Step A-cross が同じく `load-steering-context.md` で読むようになり（`:103-105`）、適用の箇条書き（`:109-111`）が見出し名の参照になった。designer の呼び出しと `FIXER_PARAMS`（`:481-489`）に `RULEBOOK_CONTEXT` が加わった | 行番号 +2（D5 `:112-124`、D6 `:118-124` → `:120-124`、D7 `:124`） |
| `CC/skills/xddp-09-test/SKILL.md` | Step A cross の test-writer の呼び出しに `RULEBOOK_CONTEXT: {CROSS_RULEBOOK_CONTEXT}` が加わった（`:148-156`） | 参照している `:36-42`・`:96-100` は変わらない |
| `CC/skills/xddp-07-code/SKILL.md`・`xddp-08-verify/SKILL.md` | Step A-cross の verifier の呼び出しに `RULEBOOK_CONTEXT` が加わった（+5行） | D7 `:213-214`・`:172-173` |
| `CC/agents/xddp-verifier-agent.md` | `RULEBOOK_CONTEXT` の説明と Section D の禁止事項の参照（+1行） | D7 `:90` |
| `CC/agents/xddp-test-writer-agent.md` | `RULEBOOK_CONTEXT` の説明（`:35`。行数は変わらない） | なし |
| `CC/skills/xddp-close/scripts/promote.py` | P2・P5 の変更 | 3.5 の `CROSS_SUMMARY_HEADING_RE` は `:1211` → `:1209`（正規表現は同じ） |
| `tools/harness/refcheck.py` | P2 が検査H を足し、P5 が `DETERMINISTIC_SCRIPTS` に `rulebook_files.py` を足した | 3.11 の検査B の位置は `:228` → `:231` |
| `CC/skills/xddp-02-analysis/SKILL.md` | P5 の Step B3 の変更 | 参照している quick の統合パス（`:169-177`・`:172`）は変わらない |
| `CC/skills/xddp-04-specout/templates/04_specout-summary-template.md`・`scripts/specout_bfs.py` | 本プランが参照しない箇所の変更 | `:279`・`:275-277,298` は変わらない |

`FIXER_PARAMS` に加わった `RULEBOOK_CONTEXT` は、architect（`CC/agents/xddp-architect-agent.md:34`）・designer（`CC/agents/xddp-designer-agent.md:45`）・test-writer（`CC/agents/xddp-test-writer-agent.md:35`）が入力に定義している。3.11 の照合で新しい食い違いにはならない。

### 1.5 5f3b5bf・193b2d4 の後の測り直し（2026-11-22）

1.4 の後に、影響仮説（PLAN-20261102-impact-hypotheses）・一緒に直す箇所の知見（PLAN-20261102-cochange-knowledge）とその手直し（PLAN-20261122-impact-hypotheses-followup）が実装された（5f3b5bf・193b2d4）。
本プランが参照する箇所を grep で測り直した。1.3 の表と 3. の行番号は、この値に直してある（1.4 の表は 2026-11-15 の記録として残す）。

| ファイル | 1.4 の値 → 今の値 | 本プランへの影響 |
|---|---|---|
| `CC/skills/xddp-04-specout/SKILL.md` | `:678`→`:754`、`:681`→`:757`、`:790`→`:866`、`:862-863`→`:939-940` | D3・D14・3.3・3.12 の行番号 |
| `CC/skills/xddp-04-specout/templates/04_specout-summary-template.md` | `:279`→`:288` | D3 の行番号 |
| `CC/skills/xddp-10-test-run/SKILL.md` | `:128-129`→`:130-131`（`:191-192`・`:273` は変わらない） | D8・3.7 の行番号 |
| `CC/skills/xddp-05-arch/SKILL.md` | `FIXER_AGENT`/`FIXER_PARAMS` `:334`→`:333-334`。Step A-cross の構成の箇条書きは `:157-161`（`:157`「Content must include:」・`:158-161` Section 2〜5）で変わらない | 3.11 の行番号 |
| `CC/skills/xddp-06-design/SKILL.md` | `FIXER_AGENT` `:481`→`:479`（`FIXER_PARAMS` は `:481`）。`FIXER_PARAMS` に条件付きのキー `REGRESSION_DIGEST_REF`・`COCHANGE_DIGEST_REF`（`:490-491`）が加わった | 3.11（条件付きのキーの扱いを決めた） |
| `CC/skills/xddp-11-specs/SKILL.md` | `:319-320`→`:320-321` | 3.6 の行番号 |
| `CC/skills/xddp-common/reviewer-checklists/DSN.md`・`CHD.md` | `:15-20`→`:15-21`、`:15-31`→`:15-35`（項目が足された） | D5 の行番号 |
| `CC/skills/xddp-07-code/SKILL.md`・`xddp-08-verify/SKILL.md`・`CC/agents/xddp-verifier-agent.md` | `削除` の行が既にある（`:215`・`:174`・`:92`）。1.4 の測り直しはこれを見落としていた | D7・3.5 の書き直し |
| `tools/harness/refcheck.py` | 検査B `:231`→`:233`（`check_b_subagents` は `:325`）、warning の箇所 `:377-394`→`:379-396`、`_parse_agent_inputs` `:239-284`、`_parse_payload_keys` `:287-322` | 3.11 の行番号 |
| `CC/skills/xddp-common/scripts/cochange_knowledge.py`（新しい読む側） | TRS の「変更設計書への影響」の行を読む（`:439-443`・`:592-598`） | 1.2 に足した。3.7 はこの行を残す |
| `CC/agents/xddp-designer-agent.md` | `REGRESSION_DIGEST_REF`（`:69`）・`COCHANGE_DIGEST_REF`（`:76`）を Optional Inputs に定義している | 3.11 の照合で食い違いにならない |

### 1.6 3800e0b ほかの後の測り直し（2026-11-29）

1.5 の後に cf189d0・cfff769（PLAN-20261115-heading-loss-check。refcheck 検査I）・3800e0b（PLAN-20261114-open-items-gate）・78dc441・800a85e がコミットされた。
`git diff --stat 193b2d4 HEAD -- ClaudeCode tools README.md` で変わったファイルのうち、本プランが参照するものの参照を grep で測り直した（変わっていないファイルの行番号は 1.5 のまま有効）。

| ファイル | 1.5 の値 → 今の値 | 本プランへの影響 |
|---|---|---|
| `CC/agents/xddp-spec-writer-agent.md` | `MODE` に `fix` が加わり（`:19`）、`REVIEW_FILE (MODE=fix のみ)`（`:23`）・`ANA_FILE`（MODE=fix では任意、`:21`）・`### Status Rules (all modes)`（`:99-105`）・`### MODE=fix`（`:164-170`。手順2 は「apply the minimal targeted edit」）が加わった。反映事項の行 `:124`→`:142` | D1 は解決済み（1.2・3.1）。3.2 の置き換えの対象に spec-writer の `### MODE=fix` 手順2 を入れる。D3・3.3 の行番号 |
| `CC/skills/xddp-02-analysis/SKILL.md`・`xddp-03-req/SKILL.md` | 02 の quick の `FIXER_AGENT` が `:171`（`MODE: fix` は `:174`）。03 は `:94-101` で変わらない。どちらも `ANA_FILE` を渡す | 02・03 は本プランの変更対象から外す（3.1） |
| `CC/agents/xddp-analyst-agent.md` | `:49-50`（`### Optional Input for Fix Mode`・`REVIEW_FILE`）は変わらない | なし |
| `CC/skills/xddp-05-arch/SKILL.md` | Step A-cross（`:148-161`）・`FIXER_PARAMS`（`:333-341`）・`cross-artifact-review.md` の呼び出し（`:351-357`）・`Let` の定義（`:45`・`:51`）は変わらない | なし |
| `CC/skills/xddp-06-design/SKILL.md` | Step A-cross（`:103-124`）・`FIXER_PARAMS`（`:479-491`）・`:511-516`・`:76`・`:188`・`:241` は変わらない | なし |
| `CC/skills/xddp-07-code/SKILL.md` | cross の変更種別の行 `:213-215`→`:237-239` | D7・3.5 の行番号 |
| `CC/skills/xddp-03-req/templates/03_change-req-spec-template.md` | テスト列の注記 `:181` は変わらない | なし |
| `CC/skills/xddp-common/SKILL.md` | `:140-143` は変わらない | なし |
| `tools/harness/refcheck.py` | 検査I が加わった。検査B の節 `:233`→`:237`、`REVIEWER_REQUIRED_HEADINGS` `:78`→`:82`、`_parse_agent_inputs` `:239-284`→`:243-288`、`_parse_payload_keys` `:287-322`→`:291-326`、`check_b_subagents` `:325`→`:329`、warning の箇所 `:379-396`→`:383-400`、検査E `:665`→`:669` | 3.5・3.11 の行番号 |
| `README.md` | `/xddp-sync-design` の行 `:212` は変わらない。「ファイル構成」の図の `templates/` は `:423`・`:428`→`:425`・`:430` | 2. の README の行 |

3800e0b の後の `FIXER_PARAMS` の照合は 3.11 に書いた（定義に無いキーは0件）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/agents/xddp-spec-writer-agent.md` | 修正 | MODE=update の反映事項の節の参照を直す（D3）。`FIX_STRATEGY`・`ADDITIONAL_FIXES` を定義し、`### MODE=fix` 手順2 の固定の「minimal targeted edit」を `FIX_STRATEGY` による選び方に置き換える（D2）。修正モード（`MODE=fix`・`REVIEW_FILE`）は 3800e0b で定義済みのため変えない（D1 は解決済み） |
| `ClaudeCode/.claude/agents/xddp-analyst-agent.md`・`xddp-architect-agent.md`・`xddp-designer-agent.md`・`xddp-test-writer-agent.md` | 修正 | `FIX_STRATEGY`・`ADDITIONAL_FIXES` を定義し、修正モードの固定の「minimal targeted edits」を `FIX_STRATEGY` による選び方に置き換える（D2）。architect は cross の SPO の記述を直す（D4）。test-writer は `PAST_TEST_REFS`・対応確認項目の書式（D11・D12） |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md`・`templates/04_specout-cross-repo-template.md` | 修正 | cross の SPO に「変更要求仕様書への反映事項」の節を足し、変更履歴を §12 にする（D3） |
| `ClaudeCode/.claude/skills/xddp-05-arch/templates/05_design-approach-memo-cross-template.md` | 追加 | cross の DSN のテンプレート（D5） |
| `ClaudeCode/.claude/skills/xddp-06-design/templates/06_change-design-document-cross-template.md` | 追加 | cross の CHD のテンプレート。「変更種別」の値の一覧を書く（D5・D7） |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md`・`xddp-06-design/SKILL.md` | 修正 | cross の成果物をテンプレートから書く（D5・D7） |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/DSN.md`・`CHD.md` | 修正 | cross の成果物のときに使う項目を「## Cross Checklist」に分ける（D5） |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | 「## Load Checklist」に、cross の成果物のときは「## Cross Checklist」を主レビューの観点に使い、Downstream Readiness を行わないことを書く。Inputs の `NEXT_DOCUMENT_TYPE` の説明・「## Downstream Readiness Checklists」・Output の節の条件にも同じ除外を足す（D5） |
| `ClaudeCode/.claude/skills/xddp-11-specs/SKILL.md` | 修正 | cross の CHD の「変更種別」が `削除` の行は仕様書を生成・更新せず、人に扱いを尋ねる記録を残し、Step GATE で別のブロックとして示す（D7） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md`・`reviewer-checklists/SPEC.md` | 修正 | 「影響リポジトリ」を「実装依存関係」の表の提供・消費リポジトリに改める。節名を「インタフェース変更サマリ」に揃える（D6） |
| `ClaudeCode/.claude/agents/xddp-coder-agent.md`・`xddp-verifier-agent.md`、`skills/xddp-07-code/SKILL.md`・`xddp-08-verify/SKILL.md` | 修正 | 「変更種別」の値を `追加／変更／削除` にそろえる。coder は `削除` を足し、07・08・verifier は今の `削除` の行で確かめることを具体的に書く（D7） |
| `ClaudeCode/.claude/skills/xddp-10-test-run/templates/10_test-results-template.md` | 修正 | §1 にカバレッジの行。§3 の「変更設計書への影響」「変更要求仕様書への影響」の行は名前と値の書式（`あり（…）／なし`）を残し、括弧の中に書くものを決める。対応確認項目の書式（D8・D9・D11） |
| `ClaudeCode/.claude/agents/xddp-test-runner-agent.md`・`skills/xddp-10-test-run/SKILL.md` | 修正 | テンプレートの行の名前（「カバレッジ C0／C1」「変更設計書への影響」「変更要求仕様書への影響」）で書く・読む。「CHD変更提案」「CRS変更提案」の語を使わない（D8・D9） |
| `ClaudeCode/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md`・`xddp-06-design/templates/06_tm-template.md` | 修正 | テスト列の注記を工程10c に直す（D10） |
| `ClaudeCode/.claude/skills/xddp-09-test/templates/09_test-specification-template.md`・`xddp-09-test/SKILL.md`・`reviewer-checklists/TSP.md` | 修正 | 対応確認項目の書式を全節で揃える（D11）。過去の TSP・TRS を渡す・記録する（D12） |
| `tools/harness/refcheck.py`・`tools/harness/tests/test_refcheck.py` | 修正 | 検査B を `FIXER_PARAMS` にも当てる。定義に無いキーは error、`{… を展開}` は `Let` の定義に展開する（D1 の `REVIEW_FILE` と同じ種類の食い違い・D2 の再発防止） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_review_brief.py`・`scripts/tests/test_xddp_review_brief.py` | 修正 | 未解決の指摘を、指摘の表の `⬜ 未対応` の 🔴 の行だけにする（D13） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/review-loop.md`・`cross-artifact-review.md`、`skills/xddp-04-specout/SKILL.md` | 修正 | 終了条件を「`⬜ 未対応` の 🔴・🟡 の行」にする（D14）。`cross-artifact-review.md` は手順3・4 の両方を直し、インラインで直した指摘の対応状況をオーケストレーターがレビュー結果ファイルに書く（D14）。`review-loop.md` は `ADDITIONAL_FIXES` の書式を決め、1件以上のときだけ渡す（D2）。`xddp-04-specout` の SPO の修正と `cross-artifact-review.md` のインラインの修正は `FIX_STRATEGY` に従って直す（D2） |
| `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md` | 修正 | `FIX_STRATEGY:` のブロックから `SPEC` の行（`:454`）を消し、`SPEC` は使わないことを説明に足す（D2） |
| `ClaudeCode/.claude/skills/xddp-sync-design/SKILL.md`・`xddp-feedback/SKILL.md`・`xddp-revise/SKILL.md`・`xddp-review/SKILL.md` | 修正 | リビジョンのレビュー結果を `review/` に置く。最新の DSN の決め方を1か所に書いて参照する。review・revise はリビジョンを対象にするとき、そのリビジョンのレビュー結果を出力先・参照先にする（D15・D17） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/resolve-latest-dsn.md`・`xddp-common/SKILL.md`（Procedures Index） | 追加・修正 | 最新の DSN を決める共通プロシージャ（D15・D17） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/build-design-spec-params.md`・`ClaudeCode/.claude/agents/xddp-designer-agent.md` | 修正 | リビジョンの DSN があれば `DSN_REVISION_FILE` で designer に渡し、designer は採用案と食い違う箇所をリビジョンに従う（D17。7. の 6.） |
| `ClaudeCode/.claude/agents/xddp-chd-sync-agent.md` | 修正 | 「該当変更」の値を `あり／なし` に揃え、プランへの参照（`:32`・`:70` の2か所）を消す（D16） |
| `README.md` | 修正 | `/xddp-sync-design` の行（`:212`）の出力を `review/05_architecture-rev{N}-review.md` に直す。README にテンプレートの一覧は無く（`templates/` に触れるのは「ファイル構成」の図 `:425`・`:430` だけで、個々のテンプレート名は書いていない）、cross のテンプレートの追加で直す箇所は無い |

---

## 3. 変更内容

### 3.1 CRS の修正モード（D1。解決済みのため直さない）

**今の状態（1.6）:** `xddp-spec-writer-agent.md` は `MODE` に `fix` を定義し（`:19`）、`### Inputs (provided by the caller)` の節に `REVIEW_FILE (MODE=fix のみ)`（`:23`）を持ち、
`### MODE=fix`（`:164-170`。`⬜ 未対応` の 🔴/🟡 だけを直す・版数を 0.1 上げる・`AUTHOR_NOTE` を書く）がある。`xddp-03-req/SKILL.md:97`・`xddp-02-analysis/SKILL.md:174` が渡す `MODE: fix`・`REVIEW_FILE`・`ANA_FILE` は、この定義と合っている。

**変更:** なし。spec-writer の修正モードの直し方（`### MODE=fix` 手順2 の固定の「minimal targeted edit」）は 3.2 で直す。
`xddp-02-analysis/SKILL.md`・`xddp-03-req/SKILL.md` は本プランでは変えない。

**理由:** 診断の時点（06f2185）の食い違いは、3800e0b（PLAN-20261114-open-items-gate。人が承認して実装した）で解消した。
spec-writer は他の修正エージェント（`REVIEW_FILE` の有無で修正モードに入る）と違い `MODE: fix` という名前のモードを持つが、エージェントと渡す側の約束は合っており、
複数のモード（create／update／update-design／fix）を `MODE` で分けるエージェントとして一貫している。モードの名前を他のエージェントに揃えるためだけに、承認済みの設計を変えない（7. の 9.）。

### 3.2 `FIX_STRATEGY`・`ADDITIONAL_FIXES` を修正エージェントが使うようにする（D2）

**変更前:**
- 渡す側: `review-loop.md:40-44` が設定 `FIX_STRATEGY.{DOCUMENT_TYPE}`（未指定は `balanced`）を読み、`:71` の横展開調査で同じ原因の箇所を `ADDITIONAL_FIXES` に集め、`:72` で2つを `FIXER_PARAMS` に足す。
  `ADDITIONAL_FIXES` の中身の書式は決まっていない。
- 設定の定義（`CC/skills/xddp-01-init/templates/xddp.config.md:457-460`）: 複数の直し方があるときにどれを選ぶか。`ideal` は影響が広くても本来あるべき姿の案、`efficiency` は影響が最も小さい案。
  `balanced` は人に確認する（`xddp-plan-review` だけ）。AI の修正エージェントでは `ideal` と同じに動く。PLAN 以外の既定は `balanced`。
- 受ける側: 5つの修正エージェントのどれも、2つの入力を定義していない（`grep -c 'FIX_STRATEGY\|ADDITIONAL_FIXES'` がすべて 0）。
  そのうえ、analyst（`CC/agents/xddp-analyst-agent.md:50`）・architect（`CC/agents/xddp-architect-agent.md:41`）・designer（`CC/agents/xddp-designer-agent.md:46`）・test-writer（`CC/agents/xddp-test-writer-agent.md:56`）は、
  修正モードの直し方を「apply minimal targeted edits」と固定で書いている。spec-writer の `### MODE=fix` 手順2（`CC/agents/xddp-spec-writer-agent.md:166`）も
  「For each 🔴/🟡 finding whose 対応状況 is `⬜ 未対応`, apply the minimal targeted edit that resolves it.」と固定で書いている（単数形）。
  これは `efficiency` の意味で、既定の `balanced`（AI では `ideal`）と逆になる。

**変更後:**
- 5つの修正エージェント（analyst・spec-writer・architect・designer・test-writer）の、`REVIEW_FILE` を定義している節（analyst `### Optional Input for Fix Mode`・architect／designer／test-writer `### Optional Inputs`・spec-writer `### Inputs (provided by the caller)`〔`REVIEW_FILE (MODE=fix のみ)` の行。2つの入力も「optional, MODE=fix のみ」と書く〕）の、`REVIEW_FILE` の説明の直後に、同じ文で2つを定義する
  （refcheck の `_parse_agent_inputs`〔`refcheck.py:243-288`〕は、見出しに `Optional` を含む節と、キーの説明に `optional`・`のみ` を含む行を任意の入力と判定するので、3.11 の照合でどちらの節のキーも入力として数えられる）:
  - `FIX_STRATEGY`（optional・`REVIEW_FILE` のときだけ渡される）: 1つの指摘に複数の直し方がありうるとき、どれを選ぶか。
    `efficiency`: 影響が最も小さい直し方を選ぶ。`ideal`・`balanced`: 影響が広くても、本来あるべき姿の直し方を選ぶ（`balanced` は `ideal` と同じに扱い、人には確認しない）。未指定は `balanced`。
    どちらの場合も、選んだ直し方に必要な範囲だけを直す。指摘・`ADDITIONAL_FIXES` に関係の無い箇所は直さない。
  - `ADDITIONAL_FIXES`（optional・`REVIEW_FILE` のときだけ渡される）: 横展開調査で見つかった、指摘と同じ原因の箇所の一覧（書式は下の `review-loop.md` の変更と同じ）。
    `REVIEW_FILE` の指摘と同じ扱いで、`FIX_STRATEGY` に従って直す。箇所が見つからない・既に直っている件は直さず、件と理由をエージェントの報告に書く。
- 5つのエージェントの修正モードの固定の直し方を置き換える。
  - analyst・architect・designer・test-writer の「apply minimal targeted edits to resolve each 🔴/🟡 issue」を、
    「resolve each 🔴/🟡 issue in `REVIEW_FILE` whose 対応状況 is `⬜ 未対応`, and each entry in `ADDITIONAL_FIXES`, choosing the fix according to `FIX_STRATEGY`」に置き換える。
  - spec-writer の `### MODE=fix` 手順2 の「For each 🔴/🟡 finding whose 対応状況 is `⬜ 未対応`, apply the minimal targeted edit that resolves it.」を、
    「For each 🔴/🟡 finding whose 対応状況 is `⬜ 未対応`, and each entry in `ADDITIONAL_FIXES`, resolve it choosing the fix according to `FIX_STRATEGY`.」に置き換える。
  - 対応状況が `✅ 対応済`・`➖ 対応不要` の行は直さない（reviewer は2回目以降、直した指摘の行を `✅ 対応済` にして残すため。3.12 の数え方と同じ条件）。
  - 構成・番号・トレーサビリティ・版数を保つ文（「Maintain …」）はそのまま残す。
- `review-loop.md` を使わず、オーケストレーターがその場で直す2つの流れにも `FIX_STRATEGY` を効かせる（3.12 で同じ箇所の終了条件を直すので、合わせて直す）:
  - `xddp-04-specout/SKILL.md` の SPO の AI レビュー（Step A2）: `REVIEW_MAX_ROUNDS.SPO` を読む箇所（`:120-127`）は `CR_PROFILE` が `quick` かどうかの2つの分岐で別々に読んでいる。
    その分岐の前（`` If `CR_PROFILE` = `quick`: `` の行の直前）で、`FIX_STRATEGY.SPO`（未指定は `balanced`。quick でも同じ）を1回だけ読み、`EFFECTIVE_FIX_STRATEGY_SPO` とする（片方の分岐にだけ足さない）。
    手順2 の「apply fixes」（`:940`）を「対応状況が `⬜ 未対応` の 🔴・🟡 の指摘を、`EFFECTIVE_FIX_STRATEGY_SPO` に従って直す（直し方の選び方は上の `FIX_STRATEGY` の定義と同じ）」にする。
  - `cross-artifact-review.md` の手順3（インラインの修正）: `{WORKSPACE_ROOT}/xddp.config.md` から `FIX_STRATEGY.{DOCUMENT_TYPE}`（未指定は `balanced`）を読み、同じ選び方で直すと書く。
    `WORKSPACE_ROOT` は呼び出し元（`xddp-04-specout`・`xddp-05-arch`・`xddp-06-design`）が `## CR Resolution` で持っている値を使う。
  - 選び方の文は、上の `FIX_STRATEGY` の定義の文と同じにする（修正エージェントとオーケストレーターで語を変えない）。
- `FIX_STRATEGY.SPEC` は使わないことにする。工程11（`xddp-11-specs/SKILL.md:395-416`）と `xddp-survey`（`:392`「`FIX_STRATEGY.SPEC` は使用しない」）の自動修正は、
  Mermaid の構文・フロントマターの必須キー等の種類を限った指摘を1回だけ直すもので、直し方を選ぶ余地が無い。
  設定テンプレート `xddp.config.md` の `FIX_STRATEGY:` のブロックから `SPEC: balanced` の行を消し、説明に「`SPEC` は使わない（工程11・`xddp-survey` の自動修正は種類を限った指摘を1回だけ直し、直し方を選ばないため）」を1行足す。
  `REVIEW_MAX_ROUNDS.SPEC` は本プランの対象外（変えない）。
- `review-loop.md:71`: `ADDITIONAL_FIXES` の書式を決める。1行に1件で `{ファイル} | {箇所（節名・ID 等）} | {元になった指摘の番号} | {直す内容}`。
  見つからなければ `ADDITIONAL_FIXES` を `FIXER_PARAMS` に足さない（`:72` を「1件以上あるときだけ足す」に直す。`FIX_STRATEGY` は毎回足す）。

**理由:** `FIX_STRATEGY` は、人が工程の種別ごとに選ぶ設定として公開している（設定テンプレート）。受ける側が定義せず、しかも直し方を固定で書いているため、設定が効く保証が無く、既定値では設定と逆に動く。
`ADDITIONAL_FIXES` は、オーケストレーターが毎ラウンド調べた結果を渡しているのに、受け取りの約束も書式も無い。
AI の修正エージェントでは `FIX_STRATEGY` を廃止して「常に最小の修正」に決める方法もあるが、公開している設定を効かせる方を選ぶ（2026-11-15・人の判断）。
同じ理由で、修正エージェントを使わずにその場で直す SPO・cross の成果物にも効かせる。直し方を選ぶ余地の無い SPEC は、効かない値を公開しないよう設定テンプレートから外す（7. の 10.）。

### 3.3 SPO から CRS への反映事項の節を揃える（D3）

**変更前:** `xddp-spec-writer-agent.md:142`
```
Merge all "Section 4/5: CRS への反映事項" (反映事項) from each file.
```
`xddp-04-specout/SKILL.md:754`: `- Section 11: CRS への反映事項（cross）`

**変更後:**
- `xddp-spec-writer-agent.md`: 「repo の SPO の「## 7. 変更要求仕様書への反映事項」と、cross の SPO の「## 11. 変更要求仕様書への反映事項」を集める」。
- `04_specout-cross-repo-template.md`: 「## 11. 変更要求仕様書への反映事項」を足し、変更履歴を「## 12. 変更履歴」にする。
- `xddp-04-specout/SKILL.md`: `:754` を「Section 11: 変更要求仕様書への反映事項」に、`:757`・`:866` の「Section 11 より後」「Section 2〜11」を §12 に合わせて直す。
- cross の SPO の §11 を他に参照する箇所（`xddp-close-knowledge-agent.md`・`xddp-11-specs/SKILL.md`・`promote.py`）は、実装時に grep で確かめる（今回の診断では §2・§4・§6 の参照だけを見た）。

**理由:** 節名は repo の SPO（§7）に揃える。cross はテンプレートに節を足して、書く場所を決める。

### 3.4 architect の cross の SPO の記述を直す（D4）

**変更前:** `xddp-architect-agent.md:110-112`（`REPO_NAME` が `cross` の場合の代替の読み方と、「共有インタフェース一覧の節は存在しない」の注記）

**変更後:** `REPO_NAME` が `cross` の分岐（`:22-23` の `FUNCMAP_FILE` の注記・`:110-112`・`:114`・`:125` の「cross の場合は存在しないため読まない」）を消す（7. の 1. の人の判断）。
実装時に `grep -n 'cross' ClaudeCode/.claude/agents/xddp-architect-agent.md` で、`REPO_NAME` が `cross` の場合の記述が他に残っていないことを確かめる
（`ADDITIONAL_REFS` で cross の DSN を読む記述は、repo の方式検討で使うので残す）。

**理由:** architect を `REPO_NAME: cross` で呼ぶスキルが無い。使われない分岐は、誤った記述が残る原因になる。

### 3.5 cross の DSN・CHD にテンプレートを作る（D5・D7）

**変更前:** 構成を `xddp-05-arch/SKILL.md:157-161`・`xddp-06-design/SKILL.md:114-124` に直接書いている。
どちらの Step A-cross も、構成の前で `CROSS_RULEBOOK_CONTEXT` を `load-steering-context.md`（`INCLUDE_CROSS: true`）で読み（05 `:148-150`・06 `:103-105`）、
空でなければ rulebook の見出し名（05: 「命名規約」「API バージョニング規約」「インタフェース命名規則」を Section 3 に。06: 「API バージョニング規約」「インタフェース変更手順」を「インタフェース変更サマリ」に）を適用する箇条書きを持つ（05 `:154-156`・06 `:109-111`）。

**変更後:**
- `05_design-approach-memo-cross-template.md`（追加）: ヘッダー（文書番号・版数）、`## 1. 概要`、`## 2. クロスリポジトリ実装方式`、`## 3. インタフェース設計`、
  `## 4. 実装依存順序`、`## 5. リスクと軽減策`、`## 6. 気づき・提案メモ`、`## 7. 変更履歴`。
- `06_change-design-document-cross-template.md`（追加）: ヘッダー、`## 1. 実装依存関係`（今の表）、`## 2. インタフェース変更サマリ`（今の表）、
  `## 3. 気づき・提案メモ`、`## 4. 変更履歴`。「変更種別」の値を `追加／変更／削除` と注記する（repo の CHD §6 と同じ語。D7）。
  インタフェースの例は複数ドメインを並べる（例: 関数シグネチャ／メッセージ ID／バス I/F）。
- `xddp-05-arch`・`xddp-06-design` の Step A-cross は、テンプレートを読んで書く。構成の箇条書きと表は SKILL から消す。
  `CROSS_RULEBOOK_CONTEXT` の読み込みと、それを適用する箇条書きは残す。適用先の節は、テンプレートの節の名前で書く（05: 「## 3. インタフェース設計」。06: 「## 2. インタフェース変更サマリ」）。
- 節名で読む側（`promote.py:1209` の見出しの正規表現は「`## 2. インタフェース変更サマリ`」に合う）は変えない。
  「気づき・提案メモ」を足すことで `collect_insights.py` の対象になるかは、実装時にスクリプトの対象の決め方を読んで確かめる。
- `reviewer-checklists/DSN.md`・`CHD.md`: 末尾に「## Cross Checklist」の節を足し、cross 用の項目を書く。
  - DSN: インタフェース設計が CHD を書ける具体性か／実装依存順序に循環が無いか／CRS のリポジトリ間の SP をすべて扱っているか／リスクと軽減策が具体的か／（次工程の受け取りの観点として）cross の CHD の「実装依存関係」「インタフェース変更サマリ」を、このインタフェース設計と実装依存順序だけから書けるか
  - CHD: cross の DSN のインタフェースがすべて「インタフェース変更サマリ」にあるか／変更種別（`追加／変更／削除`）・breaking が埋まっているか／実装依存関係の提供・消費リポジトリが `REPOS:` のキーか／（次工程の受け取りの観点として）各インタフェースの変更が、提供・消費の repo の CHD と TSP で確かめられる粒度で書かれているか
- `xddp-reviewer.md` の「## Load Checklist」: 今の「3 部で構成される」の後に、4つ目の部として次を足す。
  「4. `## Cross Checklist` — `TARGET_FILE` が cross の成果物（ファイル名が `-cross.md` で終わる）で、この見出しがファイルにあるときは、
  `## Primary Checklist` の代わりにこの観点で `## 2. 指摘事項と対応内容` を作る。このとき `## Downstream Readiness: …` は使わない
  （`NEXT_DOCUMENT_TYPE` が渡されても、次工程受け取り可否は `## Cross Checklist` の最後の項目で見る）。レビュー結果の `## 3. 総合評価` に
  「cross の成果物のため Cross Checklist を使用」と1行書く」。
  （cross の DSN・CHD は `cross-artifact-review.md` が `NEXT_DOCUMENT_TYPE: CHD`／`TSP` を付けて呼ぶ〔`xddp-05-arch/SKILL.md:351-356`・`xddp-06-design/SKILL.md:511-516`〕。
  repo の Downstream Readiness〔`DSN.md:23`・`CHD.md:37`〕は repo の CHD の Section 5・6、TSP の Section 6・7 を前提にしていて、cross の構成に当てはまらない。そのため cross のときは使わず、cross の次工程の観点を Cross Checklist に入れる）
  同じ `xddp-reviewer.md` の、Downstream Readiness を無条件で行うと書いている3か所にも同じ除外を足す（同じエージェント定義の中に逆の指示を残さない）:
  - Inputs の `NEXT_DOCUMENT_TYPE` の説明（`:134`）の「When provided, also perform a downstream readiness review and append it as "## 次工程受け取り可否レビュー" to the output.」を「When provided and `## Cross Checklist` was not used（`## Load Checklist` の 4.）, also perform …」にする。
  - 「## Downstream Readiness Checklists」（`:59-65`）の冒頭の「When `NEXT_DOCUMENT_TYPE` is provided」を「When `NEXT_DOCUMENT_TYPE` is provided and `## Cross Checklist` was not used（`## Load Checklist` の 4.）」にする。
  - Output の節（`:167`）の「If `NEXT_DOCUMENT_TYPE` is provided: append a `## 次工程受け取り可否レビュー` section」を「If `NEXT_DOCUMENT_TYPE` is provided and `## Cross Checklist` was not used: …」にする。
  cross の DSN・CHD のチェックリストファイル（`DSN.md`・`CHD.md`）には repo 用の「## Downstream Readiness: DSN → CHD」「CHD → TSP」の見出しが残るが、上の条件で cross のときは読まない。
  refcheck 検査E（`refcheck.py:669` 以降）は必須の見出し（`REVIEWER_REQUIRED_HEADINGS = ("Persona", "Primary Checklist")`、`:82`）があることだけを見るので、見出しを足しても検査E は変えない。
- cross の CHD の「変更種別」を読む側（4ファイル）。今のファイルは、07・08・verifier には既に `削除` の行がある（中身は「confirm the deletion was carried out」だけ）。coder には無い。
  - `xddp-coder-agent.md:31`
    - 変更前: `ensure each interface listed as "新規追加" or "変更" is correctly implemented. Do not alter interfaces listed as unchanged.`
    - 変更後: `ensure each interface listed as "追加" or "変更" is correctly implemented, and each interface listed as "削除" is removed from the provider repo with no remaining references in this repo. Do not alter interfaces not listed in the table.`
  - `xddp-07-code/SKILL.md:237-239`・`xddp-08-verify/SKILL.md:172-174`（`VERIFICATION_TASK`）・`xddp-verifier-agent.md:90-92`
    - 変更前（07 の例。08・verifier も同じ3行で、08 は「CODING memo or source code」、verifier は「implementation (read CODING_MEMO or CODING_MEMOS)」）:
      ```
      - "新規追加": confirm the interface was added in the provider repo's CODING memo
      - "変更": confirm the change matches the CODING memo
      - "削除": confirm the deletion was carried out
      ```
    - 変更後: 1行目の `"新規追加"` を `"追加"` にする（以降の文は各ファイルのまま）。3行目を
      `- "削除": confirm the interface was removed from the provider repo, and that no consumer repo in the 実装依存関係 table still references it`
      にする（行を足さずに置き換える。`削除` の行が2つにならないこと）。2行目は変えない。

**工程11 の `削除` の扱い（`xddp-11-specs/SKILL.md:305-327`「For each interface in the table」）:**
- 変更前: 「インタフェース変更サマリ」の各行について、`cross/interfaces/{interface-kebab}/spec.md`・`schema.md` を生成・更新し、`breaking:` を書く。変更種別による分岐は無い。
- 変更後: 「For each interface in the table」の直後に次を足す。「変更種別が `削除` の行は、spec.md・schema.md を生成も更新もしない。
  その仕様書が既にあれば、`{CR_PATH}/pending-items/PENDING-CROSS-{CR}.md` に「削除されたインタフェース: {interface-kebab}（{仕様書のパス}）」と記録する。無ければ何もしない」。
  記録の行は先頭の語（「削除されたインタフェース:」と、今の「provider・affected-repos の材料なし:」）で種類を分ける。
- Step GATE（`xddp-11-specs/SKILL.md:493-495`）: 今のブロックは「provider・affected-repos の材料なし」の記録だけを示し、案内は「値を書いてください」。そのブロックの条件を「材料なしの記録がある場合」に限ったまま、その直後に別のブロックを足す:
  ```
  {PENDING-CROSS-{CR}.md に「削除されたインタフェース:」の記録がある場合}
  > ⚠️ 以下のインタフェースは今回の CR で削除されましたが、仕様書が残っています。
  > 仕様書を残す・消す・廃止の旨を書き足す、のいずれかを決め、仕様書を直してください:
  > {一覧（仕様書のパスを添える）}
  ```
  仕様書を直す（消す・書き足す）のは人とする。同じ Step GATE の「モジュールの廃止候補」（`:487-489`。「削除・統合されたモジュールであれば削除してください」）と同じ扱い。
- 理由: 削除したインタフェースの仕様書をどう扱うか（残す・消す・廃止の印）は、仕様書を読む人の運用で決まり、LLM に決めさせる根拠が無い（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」の「要否は人に尋ねる」と同じ扱い）。
  インタフェースの仕様のテンプレート（`xddp-11-specs/templates/11_cross-interface-spec-template.md`）に廃止の印のフロントマターは無く、本プランでは足さない。

**理由:** 書く側の構成をテンプレートに1つだけ持ち、読む側（レビュー・工程7〜11）が同じものを見るようにする。

### 3.6 「影響リポジトリ」の拠り所を決める（D6）

**変更前:** `xddp-common/SKILL.md:140-143`
```
2. 追加条件（`IS_MULTI` and `HAS_CROSS` の場合）: `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` を
   Read し（存在する場合）、インタフェース変更サマリーで「影響リポジトリ」として列挙されている
   リポジトリを `AFFECTED_REPOS` に追加する
```

**変更後:**
```
2. 追加条件（`IS_MULTI` and `HAS_CROSS` の場合）: `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` を
   Read し（存在する場合）、「実装依存関係」の表の「提供リポジトリ」「消費リポジトリ」の列にある
   リポジトリを `AFFECTED_REPOS` に追加する
```
`reviewer-checklists/SPEC.md:31` も「CHD cross の「実装依存関係」の表の提供・消費リポジトリ」に直す。

**理由:** `xddp-11-specs/SKILL.md:320-321` は、仕様書の provider・affected-repos を主に cross の SPO §4「共有インタフェース一覧」の提供・消費リポジトリの列から取り、SPO に無い新しいインタフェースだけ cross の CHD の「実装依存関係」の表から取っている。
CHD の側の拠り所としては、工程11 が既に使っている「実装依存関係」の表がある。同じ表を使えば、CHD に列を足さずに済む。

### 3.7 TRS のカバレッジと変更提案の記録先を決める（D8・D9）

**変更前:** `10_test-results-template.md` の §1（`:13-21`）にカバレッジの行が無い。§3 の表（`:38-49`）に「CHD変更提案」「CRS変更提案」の行が無く、
同じ内容を表す「変更設計書への影響」「変更要求仕様書への影響」の行（`:47-48`。値は `あり（{影響箇所}）／なし`）がある。
「変更設計書への影響」の行は `cochange_knowledge.py:439-443,592-598` が読み、`あり（…）` の括弧の中を一緒に直す箇所の出どころ (c) の「影響箇所」にする（`／` を含む値はテンプレートのままとして飛ばす。`:593`）。

**変更後:**
- §1 の表に `| カバレッジ C0 | {N}%／未計測（理由） |`・`| カバレッジ C1 | {N}%／未計測（理由） |` を足す。
- §3 の表の「変更設計書への影響」「変更要求仕様書への影響」の行は、**行の名前と `あり（…）／なし` の書式を変えない**。括弧の中に書くものを決める:
  `| 変更設計書への影響 | あり（{CHD のセクション・項目名}: {修正内容の要旨}）／なし |`・`| 変更要求仕様書への影響 | あり（{SP番号}: {修正内容の要旨}）／なし |`。
- `xddp-test-runner-agent.md:42` を「Section 1 の「カバレッジ C0」「カバレッジ C1」の行に書く」に、`:48-49`（impact on CHD／CRS）と `:68-69`（「CHD変更提案」「CRS変更提案」を remarks column に足す）を
  「Section 3 の「変更設計書への影響」「変更要求仕様書への影響」の行に、影響があれば `あり（{セクション・項目名 または SP番号}: {修正内容の要旨}）`、無ければ `なし` と書く」に直す。
- `xddp-10-test-run/SKILL.md:130-131` を行の名前（「カバレッジ C0」「カバレッジ C1」）で読むように、`:191-192` を「「変更設計書への影響」か「変更要求仕様書への影響」の行が `あり` で始まり、`／` を含まない NG」に
  （テンプレートのままの値 `あり（…）／なし` も `あり` で始まるため。`cochange_knowledge.py:593` と同じ条件）、
  `:273` の案内の「CHD/CRS変更提案」を「変更設計書への影響・変更要求仕様書への影響」に直す。
- `cochange_knowledge.py` とそのテスト（`scripts/tests/test_cochange_knowledge.py:314-317`）・`xddp-close` は変えない（読む行の名前と書式が変わらないため）。
- test-runner への指示に「括弧の中に `／` を書かない」を足す（`cochange_knowledge.py:593` は `／` を含む値をテンプレートのままとみなして飛ばすため）。

**理由:** 同じ内容を表す行と語が2つあると、どちらに書くかで読む側の判定が変わる。テンプレートの行（「影響」）は `cochange_knowledge.py` が既に読んでいるので、
語を「変更提案」に揃えると CR クローズの出どころ (c) が黙って0件になる（行が無いと `.get(…, "")` が空文字を返し、エラーにならない）。そのため、テンプレートの行に読む側（10-test-run Step B・test-runner）を揃える。

### 3.8 テスト列を書く工程の注記を直す（D10）

**変更前:** `03_change-req-spec-template.md:181`「テスト列は工程9（テスト設計）完了時に ✅ を記入」、`06_tm-template.md:15`「テストケース列は工程9（テスト設計）完了後に追記する」

**変更後:** どちらも「工程10c（テスト実行の後の TM 更新。`/xddp-10-test-run` の Step C）で記入する」。

**理由:** 7. の 2. の人の判断（注記を直す）。書く側（Step C）を変えず、注記を実際の動作に合わせる。

### 3.9 対応確認項目の書式を揃える（D11）

**変更前:** `09_test-specification-template.md:36,42,48` と `10_test-results-template.md:42` は `CHD #{番号}`。

**変更後:** すべて `{CHD のバッチファイル名} #{番号}` にする。`:52` の注記を §3 の冒頭に移し、全節に当てはまる書き方にする。
`xddp-test-writer-agent.md` に「対応確認項目は、どの節でも `{CHD のバッチファイル名} #{番号}` で書く」を足す。
`reviewer-checklists/TSP.md:15` の項目に「対応確認項目がバッチファイル名を含むこと」を足す。

TRS の「対応確認項目」を読む `cochange_knowledge.py` は、値を文字列のまま報告に写すだけ（`:597`・`:674`）なので、書式を変えても変えない。テストの組み立て（`test_cochange_knowledge.py:314` の `confirm="CHD #3"`）も、値を解釈しないので変えない。

**理由:** CHD の # はバッチファイルごとに振られる（テンプレート `:52` の注記）。回帰だけでなく、全節で同じ事情がある。

### 3.10 過去の TSP・TRS をテスト設計エージェントに渡す（D12）

**変更前:** `xddp-09-test/SKILL.md:42`「Record in TSP "referenced past test specs" section.」

**変更後:**
- Step 0 は、読んだファイルのパスを `PAST_TEST_REFS[{repo}]` に持つ（内容は持たない）。
- test-writer の呼び出し（初回の生成だけ）に `PAST_TEST_REFS` を渡す。`xddp-test-writer-agent.md` の Optional Inputs に足す:
  「過去の TSP・TRS のパスの一覧。TRS は「## 3. NG詳細」だけを読む。過去に NG になった TC と同じ観点を、回帰 TC の候補にする。
  読んだパスを、TSP の §1 の表の「参照資料」の行に足す」。
- `:42` を消す（記録は test-writer が「参照資料」の行に行う。DSN・CHD の「参照資料」の行と同じ扱い）。

**理由:** 段階2b の候補 2b-3 の 05・06 の部分は、記録を冒頭の表の「参照資料」の行に移して直した（報告書の 6. の「2b-3 のその後」）。09 も同じ形にする。

### 3.11 refcheck 検査B を `FIXER_PARAMS` に当てる（D1 と同じ種類の食い違い・D2 の再発防止）

**変更前:** 検査B は `subagent_type=…` の直後の pass ブロックだけを照合する（`tools/harness/refcheck.py:237` 以降。`check_b_subagents` は `:329`）。
`FIXER_AGENT:`＋`FIXER_PARAMS:` の形は照合しない（2026-11-15 の作業ツリーと 2026-11-29 の 800a85e で `refcheck` は errors=0・warnings=2。warning はどちらも `invoke-reviewer.md` の定型でない pass ブロック）。
今の検査B は、エージェント本文のどこにも現れないキーを warning にする（`:383-400`）。
`（…のみ追加）KEY:` の条件付きのキーは、`_parse_payload_keys`（`:291-326`）が `passed_optional` に入れ、照合しない。error にしない理由は、caller が注入するタスクのブロック（`CLASSIFICATION_TASK` 等）を本文が名前で参照しないエージェントがあり、error にすると正しい呼び出しを誤検出するため（同じコメント）。
`{… を展開}` の行は、キーの行に合わないので黙って飛ばす。

**今の `FIXER_PARAMS` の照合（2026-11-29。800a85e で、使い捨てのスクリプトで照合した）:** `FIXER_AGENT:`＋`FIXER_PARAMS:` は6か所（02 の analyst・02 の quick〔spec-writer〕・03・05・06・09）。
- 照合の方法: `FIXER_AGENT: {agent}` の行の後の最初の `FIXER_PARAMS:` の行から、次の行のインデントが `FIXER_PARAMS:` の行のインデント以下になるか空行になるまでをブロックとした
  （ブロックはフェンスの外にあり、キーの行はインデントされている）。各行の先頭の空白と `（…のみ追加）` の条件句を除いて `^[A-Z][A-Z0-9_]*:` に合うものをキー、
  `{名前 を展開}`・`{名前 の … を展開}` に合うものを展開の行とした。展開の行は、同じファイルの `` Let `{名前}` = `` の行の次から空行までのキーに置き換えた。
  キーを、refcheck の `_parse_agent_inputs` が返すエージェントの必須・任意の入力の集合と照合した。
  （実装時のパーサーの内部は、この約束〔インデントで終わりを決める・条件句を除く・展開の行を `Let` のブロックで置き換える〕に沿ってテストで決める）
- 定義に無いキー: 6か所すべて0件（条件付きのキー〔06 の `REGRESSION_DIGEST_REF`・`COCHANGE_DIGEST_REF`〕を含む）。
  2026-11-15 の照合では 02 の quick と 03 の `REVIEW_FILE`（D1）が定義に無かったが、3800e0b で spec-writer が定義した。
- `{… を展開}` のキーの行は4つ（05 の `ARCH_CALL_SHARED`・`ARCH_TEMPLATE_PATHS`、06 の `DESIGN_CALL_SHARED`、09 の `WRITER_CALL_SHARED`）。
  どれも同じファイルに `Let \`{名前}\` =` の定義がある（05 `:45`・`:51`、06 `:76`、09 `:96`）。展開して照合すると、定義に無いキーは0件。
  （09 の `OUTPUT_FILE: {TSP_OUTPUT_FILE を展開}` は値の側の展開で、キーは `OUTPUT_FILE`）
- `review-loop.md:72` が足す `FIX_STRATEGY`・`ADDITIONAL_FIXES`: `FIXER_AGENT` の5つのエージェントのどれも定義していない（D2）。
- 2026-11-22 の追記: 06 の `FIXER_PARAMS` に条件付きのキー `（要約が存在する場合のみ追加）REGRESSION_DIGEST_REF:`・`（一緒に直す候補の要約が存在する場合のみ追加）COCHANGE_DIGEST_REF:`（`xddp-06-design/SKILL.md:490-491`）が加わった。
  designer の Optional Inputs に定義がある（`xddp-designer-agent.md:69`・`:76`）。条件付きのキーを照合に含めても、定義に無いキーは増えない（2026-11-22 は目視。2026-11-29 に上の方法で照合した）。

**変更後:** 検査B に `FIXER_PARAMS` の照合を足す。
- `FIXER_AGENT: {agent}` の後の `FIXER_PARAMS:` のブロックのキーを、そのエージェントの Inputs・Optional Inputs の節（見出しに `Optional` を含む節。`### Optional Input for Fix Mode` 等も含む）と照合する。節に無いキーは **error** にする。
- 条件付きのキー（`（…のみ追加）KEY:`）も照合に含める。条件を満たしたときにはエージェントに渡るキーなので、定義が無ければ同じ食い違いになる（`subagent_type` の pass ブロックの照合〔`passed_optional` を照合しない〕は変えない）。
  今の検査B（本文のどこかに現れれば通す・warning）より厳しくする。`FIXER_PARAMS` のキーはすべて修正エージェントの入力で、caller が注入するタスクのブロックは無い。
  上の照合（2026-11-29）で error になる件は0件で、誤検出は出ない。2026-11-15 の照合で見つかった1件（D1 の `REVIEW_FILE`）は本当の食い違いで、この検査があれば検出できた。
- `{名前 を展開}`・`{名前 の … を展開}` のキーの行は、同じファイルの `Let \`{名前}\` =` のブロックのキーに展開して照合する。定義が見つからない行は warning にする（照合を飛ばしたことを示す）。
- `review-loop.md` が足す `FIX_STRATEGY`・`ADDITIONAL_FIXES` は、`FIXER_AGENT` に指定されたすべてのエージェントの Inputs・Optional Inputs の節にあることを確かめる。無ければ error。
- 照合するのはキーの名前だけで、値は見ない（`MODE: fix` のような値の誤りは、この検査では見つからない。今の `MODE: fix` は spec-writer が定義している値で、誤りではない）。

**理由:** D1 の `REVIEW_FILE`（3800e0b で解消）と D2 は、修正エージェントへの入力が検査の外にあったために残った。`FIXER_PARAMS` には今の検査B が warning にしている理由（caller が注入するタスクのブロック）が当てはまらないので、error にして再発を止める。
値の誤りは、この検査の対象外とする。

### 3.12 未解決の指摘を対応状況で数える（D13・D14）

**変更前:** `xddp_review_brief.py:164`
```python
if is_review and ("⚠️ 未解決の重大指摘あり" in line or "🔴" in line):
    markers.append((i, "review_critical"))
```
`review-loop.md:66`「No 🔴/🟡 → `issues_remain = false`」、`:70`「🔴/🟡 found」

**変更後:**
- `xddp_review_brief.py`: `review_critical` にするのは、(a) `⚠️ 未解決の重大指摘あり` を含む行、(b) 表の行（`|` で始まる）で、`🔴` と `⬜ 未対応` の両方を含む行、だけにする。
  「重要度の定義」の表の行・`✅ 対応済`・`➖ 対応不要` の行は数えない。テストに、テンプレートそのまま（0件にはならない。例の行1 が `✅ 対応済／⬜ 未対応／➖ 対応不要` を含むので、
  値を1つにした入力で確かめる）・すべて対応済み（0件）・未対応の 🔴 が1行（1件）の3つを足す。
- `review-loop.md:66,70`・`xddp-04-specout/SKILL.md:939-940`・`cross-artifact-review.md:37`（手順3）:
  「Section 2 の表に、対応状況が `⬜ 未対応` の 🔴・🟡 の行が無い／ある」に直す。
- `cross-artifact-review.md:39`（手順4）: cross の成果物はインラインで直し、reviewer を再び呼ばないので、レビュー結果ファイルの対応状況は誰も更新しない。次のように直す。
  - 手順3 の後に、インラインで直したオーケストレーターが、直した行の「対応内容」に直した内容を、「対応状況」を `✅ 対応済` にして書く（直さなかった行は `⬜ 未対応` のまま。直す必要が無いと判断した行は理由を「対応内容」に書いて `➖ 対応不要` にする）。Section 1 の件数の表も合わせて直す。
  - 手順4 の「count remaining 🔴 rows」を「Section 2 の表で、対応状況が `⬜ 未対応` の 🔴 の行を数える」に直す。
  （reviewer の Output Contract の `✅ 対応済`〔reviewer が再確認した印〕とは書く者が違う。cross の成果物は 1パスで直す設計〔手順5〕のため、オーケストレーターの記録で代える。人は Section 2 の対応内容で確かめられる）

**理由:** reviewer は直した指摘の行を消さずに `✅ 対応済` にする（`xddp-reviewer.md` の Output）。重要度の記号だけでは、残っている指摘かを決められない。
`xddp-plan-review` は既にこの数え方をしている。

### 3.13 DSN のリビジョンの置き場所と、最新の DSN の決め方（D15・D17）

**変更前:** `xddp-sync-design/SKILL.md:27-31`
```
Let `EXISTING_REVS` = glob `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-rev*.md`
Let `NEXT_REV_NUM_MAP[{repo}]`  = len(EXISTING_REVS) + 1
```
`:100,112`: `REVIEW_FILE` = `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-rev{NEXT_REV_NUM}-review.md`

**変更後:**
- レビュー結果を `{CR_PATH}/05_architecture/{repo}/review/05_architecture-rev{N}-review.md` に置く（他の工程のレビュー結果と同じ `review/` の下）。
- `xddp-common/procedures/resolve-latest-dsn.md`（追加）: 入力 `CR_PATH`・`REPO_NAME`・`CR`。`DSN-{CR}-rev{数字}.md`（`rev` の後が数字だけのファイル）を列挙し、
  数字の最大を `LATEST_REV_NUM`（無ければ 0）、そのファイルを `LATEST_DSN_FILE`（無ければ空）として返す。
- `xddp-sync-design`: 次の番号は `LATEST_REV_NUM + 1`、現在の DSN は `LATEST_DSN_FILE`（空なら `DSN-{CR}.md`）。
- `xddp-feedback/SKILL.md:66`・`xddp-revise/SKILL.md:45`・`xddp-review/SKILL.md:31` の `arch` の対象（`{repo}` が `cross` でないとき）: 同じプロシージャを使い、`LATEST_DSN_FILE` があればそれを対象にする
  （無ければ今の決め方のまま）。
- `LATEST_DSN_FILE` を対象にするときのレビュー結果（出力先・参照先）:
  - `xddp-review/SKILL.md:31` の OUTPUT_FILE: `{CR_PATH}/05_architecture/{repo}/review/05_architecture-rev{LATEST_REV_NUM}-review.md`（sync-design がそのリビジョンに書いたレビュー結果を上書きする。工程5 の `05_architecture-review.md` は上書きしない）。
    REFERENCE_FILES: sync-design のレビュー（`xddp-sync-design/SKILL.md:102-105`。`[{CURRENT_DSN}]`＋CRS）と同じ形にする。
    1つ前の DSN（`LATEST_REV_NUM` が 2 以上なら `DSN-{CR}-rev{LATEST_REV_NUM - 1}.md`、1 なら `DSN-{CR}.md`）と `{CR_PATH}/03_change-requirements/CRS-{CR}.md`。
  - `xddp-revise/SKILL.md:111` が読むレビュー結果: 同じ `review/05_architecture-rev{LATEST_REV_NUM}-review.md`。
  - `LATEST_DSN_FILE` が無いときは、今の出力先・参照先（`review/05_architecture-review.md`）のまま。
- レビューの観点: sync-design は今もリビジョンを `DOCUMENT_TYPE: DSN` でレビューしている（`xddp-sync-design/SKILL.md:103`）。review・revise がリビジョンを対象にするときも、同じ `DSN` の観点を使う
  （DSN チェックリストの「2案以上の比較」がリビジョンに当てはまるかは、sync-design のレビューと同じ扱いで、本プランでは変えない）。
- designer にリビジョンの DSN を渡す（7. の 6. の人の判断）。
  - 今の渡し方: `build-design-spec-params.md` は `DSN-{CR}.md`（`DSN_INDEX_FILE`）と comparison.md（`DSN_COMPARISON_FILE`）を渡す。
    designer はインデックスのリンクから採用案（`approach-*.md`）と comparison.md の Section 4 を読む（`xddp-designer-agent.md` の Method 手順2）。
  - リビジョンは、そのとき最新の DSN（初回はインデックス `DSN-{CR}.md`）を構成のひな形にして、全節をコードから作り直したもの（`xddp-sync-design/SKILL.md:30-33`・`xddp-design-sync-agent.md` の Process 手順1・5）。
    approach-*.md・comparison.md は作り直さない。そのため、リビジョンを `DSN_INDEX_FILE` の代わりに渡すと、designer はリビジョンのリンクから元の（古い）採用案を読み、コードに合わせて直した内容を使わない。
  - 変更後:
    - `build-design-spec-params.md`: `resolve-latest-dsn.md` を `CR_PATH`・`REPO_NAME`・`CR` で呼び、`LATEST_DSN_FILE` が空でなければ
      `DSN_REVISION_FILE: {LATEST_DSN_FILE}` を足す（`DSN_INDEX_FILE`・`DSN_COMPARISON_FILE` は今のまま渡す）。
    - `xddp-designer-agent.md` の入力（`DSN_COMPARISON_FILE` の直後）に足す: 「`DSN_REVISION_FILE` (optional): `/xddp-sync-design` がコードから作り直した最新の DSN のリビジョン。
      渡された場合は、Method 手順2 で DSN を読んだ後にこのファイルを読む。採用案・comparison.md と食い違う箇所は、このファイルの記述に従う（コードの今の実装に合わせた方式であるため）」。
      Method 手順2 の末尾に同じ内容の分岐を1つ足す。
    - `build-design-spec-params.md` を使う呼び出し（`xddp-06-design/SKILL.md:188`・`:241`）は変えない（プロシージャの出力のブロックに入る）。
  - リビジョンが無い CR（sync-design を実行していない）では、渡すものは今と同じ。

**理由:** 番号の決め方を件数ではなく番号そのものにし、レビュー結果を成果物の glob から外す。最新の DSN の決め方を1か所に置いて、読む側をそろえる。

### 3.14 CHD の同期エージェントの報告と「該当変更」の値（D16）

**変更前:** `xddp-chd-sync-agent.md:67-70`
```
Also report whether this batch's 「該当変更」 index-file column should change from
「該当なし」to an actual entry (or vice versa) — **do not edit the CHD index file
(`CHD-{CR}.md`) yourself**; the caller skill applies this only after human approval, since the
index file is not part of the staging/rollback mechanism (plan Section 4 risk #5).
```
`xddp-feedback/SKILL.md:297`:「xddp-chd-sync-agent の報告（Section 3.7 Process手順8）」

**変更後:**
- エージェント: 「「該当変更」列の値（`あり`／`なし`。Section 4 に変更ファイルが `-` でない行が1件以上あれば `あり`）が変わるかを報告する」。`:70` と `:32` の `plan Section 4 risk #5` への参照を消す（`:32` は括弧の中の `— see plan Section 4 risk #5` を消し、文の残りは変えない）。
- `xddp-feedback/SKILL.md:297`:「xddp-chd-sync-agent の報告（`### Process` の手順8）」。

**理由:** 値の語をインデックスのテンプレートと designer（`xddp-designer-agent.md:207`）に揃える。実行時ファイルにプランへの参照を残さない（CLAUDE.md「実行時ファイルへの設計根拠・履歴の混入禁止」）。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `xddp-02-analysis`（quick の統合パス）・`xddp-03-req`（どちらも spec-writer の修正の直し方が変わる。SKILL.md は変えない）・`xddp-04-specout`（Step A-cross・Step B）・`xddp-05-arch`・`xddp-06-design`・
  `xddp-07-code`・`xddp-08-verify`・`xddp-09-test`・`xddp-10-test-run`・`xddp-11-specs`（`AFFECTED_REPOS` の解決・cross の CHD の `削除` の行の扱い）・`xddp-review`・`xddp-revise`（cross の成果物・TRS・DSN のリビジョンを扱う場合）・`xddp-sync-design`・`xddp-feedback`
- 影響するエージェント: analyst・spec-writer・architect・designer・test-writer・test-runner・coder・verifier・reviewer（「## Load Checklist」とチェックリスト）・chd-sync
- 変えない読む側（デグレードの確認）: `CC/skills/xddp-common/scripts/cochange_knowledge.py`（`xddp-close` の Step C3.7 が `--trs-dir` で呼ぶ）は TRS §3 の「変更設計書への影響」の行と `あり（…）` の書式を読む。
  3.7 はこの行の名前と書式を残すので、出どころ (c) は今のまま集まる。`test_cochange_knowledge.py` が緑であることで確かめる（5.）。
  3.7 で括弧の中の書き方（`{セクション・項目名}: {要旨}`）を決めるので、出どころ (c) の「影響箇所」の文字列の形は変わる（スクリプトは括弧の中を文字列のまま使い、形を解釈しない）。
- sync-design の後の工程6a（D17）: リビジョンの DSN がある CR で `/xddp-06-design` を実行し直すと、designer はリビジョンを読み、採用案と食い違う箇所はリビジョンに従う。リビジョンが無い CR の動きは変わらない。
- cross のレビュー（D5・D14）: cross の DSN・CHD のレビュー結果は、Downstream Readiness の節を持たなくなる（Cross Checklist の最後の項目で見る）。インラインで直した指摘は、オーケストレーターが `✅ 対応済` にする。
- 影響する工程: 2〜11
- 修正エージェントの既定の動き（3.2）: 設定 `FIX_STRATEGY` が既定（`balanced`）のままなら、AI レビューの修正は「影響が最も小さい直し方」から「本来あるべき姿の直し方」に変わる。
  修正の差分が今より広くなりうる。今の動きを続けたい場合は、設定を `efficiency` にする。SPO（repo・cross）と cross の DSN・CHD のインラインの修正も同じに変わる。
  既存のワークスペースの `xddp.config.md` に `FIX_STRATEGY.SPEC` が残っていても、読む側が無いので動きは変わらない（今も読まれていない）。
  `test-fixtures/` の下の `xddp.config.md`（`SPEC:` の行を持つものが26個）も同じ理由で変えない（テンプレートだけを直す。fixture を揃える作業は、読む側ができたときに要否を決める）。
- 後方互換性: 保証しない（CLAUDE.md「後方互換性ポリシー」）。既存の CR の cross の SPO（§11 が変更履歴）・TRS（変更提案の行が無い）・TSP（`CHD #{番号}`）は、再生成を求める。
- 進行中の他のプランとの関係:
  - P2（PLAN-20261108-code-knowledge-writers）は実装済み（0c8f88b）。P5（PLAN-20261115-project-rulebook-contracts）は実装済み（ead5025）。
    どちらも実装の後の状態で測り直した（1.4）。P5 が `xddp-05-arch`・`xddp-06-design`・`xddp-07-code`・`xddp-08-verify`・`xddp-09-test`・verifier・test-writer を直したので、
    本プランはそれらのファイルを P5 の後の状態で直す。
  - PLAN-20261102-impact-hypotheses・PLAN-20261102-cochange-knowledge とその手直し（PLAN-20261122-impact-hypotheses-followup）は実装済み（5f3b5bf・193b2d4）。
    その後の状態で測り直した（1.5）。designer・architect・`xddp-06-design`・`xddp-04-specout`・TRS を読む `cochange_knowledge.py` は、この後の状態で直す・扱う。
  - PLAN-20261114-open-items-gate（3800e0b）・PLAN-20261115-heading-loss-check（cfff769）は実装済み。その後の状態で測り直した（1.6）。
    open-items-gate が spec-writer の修正モード（`MODE=fix`）を定義したので、D1 は解決済みとして扱う（3.1）。同プランが足した spec-writer の `### Status Rules (all modes)`・`### MODE=fix` の手順3〜5、
    `xddp-02-analysis`・`xddp-03-req`・`xddp-05-arch`・`xddp-06-design`・`xddp-07-code` の未決の項目の手順は、本プランでは変えない（3.2 で置き換えるのは `### MODE=fix` の手順2 の直し方の文だけ）。
    heading-loss-check の検査I は、本プランが見出しを消す・名前を変える箇所（cross の SPO のテンプレートの「## 11. 変更履歴」→「## 12. 変更履歴」等）で warning を出しうる。実装時に、出た warning が意図した変更かを確かめる（CLAUDE.md「ツール修正後のハーネス実行」）。
  - PLAN-20261122-hypotheses-recheck-in-finish（承認待ち）は、本プランと同じ `xddp-04-specout/SKILL.md`・`xddp-05-arch/SKILL.md`・`xddp-common/SKILL.md` を直す（同プランが挙げるパスを grep で確かめた。直す箇所が重なるかは確かめていない）。
    後に実装する方は、先に実装された方の後の状態で行番号と変更前の記述を測り直す。

---

## 5. 確認項目

- [ ] `make test` が緑（`refcheck` ＋全 unittest）。`test_refcheck.py` に `FIXER_PARAMS` の照合のケースがある（Inputs・Optional Inputs の節に無いキーで error／`Let` の定義がある展開の行は展開して照合／定義が無い展開の行は warning／`FIX_STRATEGY`・`ADDITIONAL_FIXES` を定義しない `FIXER_AGENT` で error）。実装の後、実際のリポジトリで検査B の `FIXER_PARAMS` の指摘が0件
- [ ] 修正エージェント5つに `REVIEW_FILE`・`FIX_STRATEGY`・`ADDITIONAL_FIXES` の定義がある（spec-writer は `### Inputs (provided by the caller)` に「MODE=fix のみ」で）。spec-writer の `MODE=fix` と、02・03 の `FIXER_PARAMS` の `MODE: fix` は残っている（D1 は解決済みで変えない）
- [ ] 修正エージェントの修正モードに、固定の「minimal targeted edit(s)」が残っていない（`grep -rn 'minimal targeted edit' ClaudeCode/.claude/agents` が 0件。単数形で、spec-writer の単数形と他の4つの複数形の両方に当たる）。置き換えた文が対応状況 `⬜ 未対応` の行だけを直すと書いている。`FIX_STRATEGY` の説明が設定テンプレート `xddp.config.md` の定義と一致する
- [ ] `xddp-04-specout/SKILL.md` が `FIX_STRATEGY.SPO` を読み、SPO の修正で使う。`cross-artifact-review.md` の手順3 が `FIX_STRATEGY.{DOCUMENT_TYPE}` で直す。設定テンプレートの `FIX_STRATEGY:` に `SPEC` の行が無く、`SPEC` を使わないことが説明にある（`grep -rn 'FIX_STRATEGY' ClaudeCode/.claude/skills` で、読む側が `review-loop.md`・`xddp-04-specout`・`cross-artifact-review.md`・`xddp-plan-review` で、`xddp-survey` は「使用しない」の記述だけ）
- [ ] `review-loop.md` に `ADDITIONAL_FIXES` の書式（ファイル・箇所・元の指摘の番号・直す内容）があり、0件のときは渡さない
- [ ] cross の SPO のテンプレートの §11・§12 と、`xddp-04-specout/SKILL.md`・spec-writer・その他の読む側の節番号が一致する
- [ ] cross の DSN・CHD のテンプレートの見出しと、工程6〜11・`promote.py` が読む節名・列名が一致する（`grep -rn 'インタフェース変更サマリー' ClaudeCode/.claude/skills ClaudeCode/.claude/agents --include='*.md'` が 0件。`promote.py:1209` の正規表現 `サマリー?`〔両方の表記に合うよう意図して書かれている。3.5 で変えない〕と `xddp-06-design/scripts/tests/test_chd_sp_coverage.py` のテストの入力は対象外）
- [ ] TRS のテンプレートの行の名前（カバレッジ C0／C1・変更設計書への影響・変更要求仕様書への影響）と、test-runner・`xddp-10-test-run` Step B の語が一致する。`grep -rn 'CHD変更提案\|CRS変更提案' ClaudeCode/.claude` が 0件
- [ ] `cochange_knowledge.py` を変えずに、`test_cochange_knowledge.py` が緑（TRS の「変更設計書への影響」の行から出どころ (c) が集まる）
- [ ] `xddp-reviewer.md` の「## Load Checklist」に Cross Checklist の扱い（Primary の代わりに使う・Downstream Readiness を使わない）があり、Inputs の `NEXT_DOCUMENT_TYPE` の説明・「## Downstream Readiness Checklists」・Output の節の3か所の条件にも Cross Checklist を使わなかった場合に限ることが書いてある。`xddp-10-test-run` Step B の設計影響の判定が `／` を含む値（テンプレートのまま）を除く。`DSN.md`・`CHD.md` に「## Cross Checklist」がある。refcheck 検査E が緑
- [ ] `cross-artifact-review.md` の手順3・4 が `⬜ 未対応` の行だけを数え、インラインで直した行をオーケストレーターが `✅ 対応済` にする手順がある
- [ ] cross の CHD の「変更種別」を読む4ファイルで、`"新規追加"` が残っておらず（`grep -rn '"新規追加"' ClaudeCode/.claude/agents/xddp-coder-agent.md ClaudeCode/.claude/agents/xddp-verifier-agent.md ClaudeCode/.claude/skills/xddp-07-code/SKILL.md ClaudeCode/.claude/skills/xddp-08-verify/SKILL.md` が 0件。SP の「新規追加」等、インタフェースの変更種別でない用法は対象外）、`削除` の行が各ファイルに1つだけある
- [ ] `xddp-11-specs/SKILL.md` で、変更種別が `削除` の行は仕様書を生成・更新せず、既存の仕様書があれば `PENDING-CROSS-{CR}.md` に「削除されたインタフェース:」で記録し、Step GATE が材料なしとは別のブロックで人に示す
- [ ] `test_refcheck.py` に、`FIXER_PARAMS` の条件付きのキー（`（…のみ追加）KEY:`）が定義に無いと error になるケースがある
- [ ] TSP・TRS のテンプレートの「対応確認項目」が、全節で `{CHD のバッチファイル名} #{番号}` になっている
- [ ] `test_xddp_review_brief.py` で、すべて対応済みのレビュー結果の `review_critical` が 0件、未対応の 🔴 が1行なら 1件になる
- [ ] `DSN-{CR}-rev1.md` と `review/05_architecture-rev1-review.md` がある状態で、次の番号が 2 になり、feedback・revise・review の `arch` の対象が `DSN-{CR}-rev1.md` になる。review の出力先と revise の参照先が `review/05_architecture-rev1-review.md` になり、工程5 の `review/05_architecture-review.md` を上書きしない
- [ ] `resolve-latest-dsn.md` が `xddp-common/SKILL.md`「## Procedures Index」に載っている（refcheck 検査G）
- [ ] `DSN-{CR}-rev1.md` がある状態で、`build-design-spec-params.md` の出力に `DSN_REVISION_FILE: …/DSN-{CR}-rev1.md` が入り、無い状態では入らない。designer の入力の定義に `DSN_REVISION_FILE` がある（refcheck 検査B が緑）
- [ ] 「該当変更」の値が、インデックスのテンプレート・designer・chd-sync で `あり／なし` に揃っている
- [ ] 実行時ファイルに、プランへの参照・変更履歴・設計根拠が入っていない（refcheck 検査F）。行番号での参照が無い
- [ ] 特定ドメインへの偏りがない（cross のテンプレートの例示は複数ドメインを並べる）
- [ ] README.md の `/xddp-sync-design` の行（出力のレビュー結果のパス）を更新した
- [ ] `make smoke-full PHASE=03`・`05`・`06`・`09`・`10`（挙動に関わる変更。実行は人が行う）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261114-phase-io-contracts-review.md](review/PLAN-20261114-phase-io-contracts-review.md)（1回目 2026-11-22 実施。2026-11-29 に 1.6 の測り直しの後の状態で再実施）

---

## 7. 未決事項（人に決めてほしいこと）

**決定済み（2026-11-14・人）:**

1. **D4: architect の `REPO_NAME: cross` の分岐は消す**（3.4）。
2. **D10: テスト列の注記を直す**（3.8。注記を工程10c にする。TM のテスト列を書く工程は変えない）。
   人の回答は「直す」。これを「注記を直す（案A）」と読んだ。「TM の更新を工程9 に移す（案B）」の意味であれば、3.8 を書き換える。
3. **D5: cross の DSN・CHD にテンプレートとチェックリストを作る**（3.5）。

4. **範囲: 確かめていなかった範囲を、実装の前に診断する。** 同日に追加の診断を行い、D13〜D17 を足した（1.1・1.3）。
   1.1 の「確かめていないこと」に残したものは、診断していない。
5. **実装の順序: 段階3 の残り（P2 → P5）の後に実装する。** 実装の前に、P2・P5 の実装の後の状態で、本プランの行番号と変更前の記述を測り直す
   （`refcheck.py` は P2 が検査H を足した後の状態に合わせる。`xddp-close-knowledge-agent` 等、P2・P5 が直すファイルは本プランの対象に無い）。
   → 2026-11-15 に測り直した（1.4）。P2 は 0c8f88b、P5 は ead5025 でコミット済み。その後の 5f3b5bf・193b2d4 の後の状態でも測り直した（1.5。2026-11-22）。

**決定済み（2026-11-22・人）:**

6. **D17: sync-design の後に工程6a をやり直すとき、designer にリビジョンの DSN を渡す**（3.13）。
   渡さないと、コードに合わせて直した方式が設計に入らず、古い方式を前提に CHD を作り直してしまう。
   渡し方は、designer に新しい入力 `DSN_REVISION_FILE` を足す（`DSN_INDEX_FILE` の代わりに渡すのではない。理由は 3.13）。
7. **範囲の残り: 範囲を絞って診断する。本プランとは別のプランにする。**
   対象は、工程4 の下調べ・波紋調査の LLM どうしの受け渡し（`prelim-index.md` 等）と `xddp-investigate`。5f3b5bf・193b2d4 で大きく変わった範囲で、本プランの食い違いの多くが LLM どうしの受け渡しで見つかっているため。
   Excel の往復・`specout_slice.py` 等（スクリプトが書式を読み、確かめた範囲ではテンプレートと一致していた。1.2）と、工程11・close が成果物を読む約束（段階2a で監査済み）は対象にしない。
   本プランの承認・実装は、その診断を待たない。
8. **3.11: `FIXER_PARAMS` の定義に無いキーは error にする。** 実装の後に誤検出が出たら、その時点で warning に下げる。

**決定済み（2026-11-29・人。AI が選んだものを人が確かめた）:**

9. **D1: 解決済みとして扱い、spec-writer の `MODE=fix` は変えない**（1.2・1.3・3.1）。3800e0b で spec-writer が `MODE=fix`・`REVIEW_FILE` を定義し、渡す側と合ったため。
   もう1つの案は、spec-writer の `MODE=fix` を外し、他の修正エージェントと同じく `REVIEW_FILE` の有無で修正モードに入る形に揃えること（前の 3.1 の案。02・03 の `FIXER_PARAMS` から `MODE: fix` を外す）。
   承認済みの open-items-gate の設計を変えることになり、約束の食い違いを直す本プランの目的からは外れるため、選ばなかった。揃える方を望む場合は 3.1 を書き直す。
10. **D2: `FIX_STRATEGY` を SPO・cross の成果物のインラインの修正にも効かせ、`FIX_STRATEGY.SPEC` は設定テンプレートから外す**（3.2）。
    もう1つの案は、D2 の範囲を `review-loop.md` を使う工程（ANA・CRS・DSN・CHD・TSP）に限り、SPO・SPEC の設定キーを今のまま残すこと。
    公開している設定が効かないまま残るため、選ばなかった。範囲を限る方を望む場合は 3.2 の SPO・cross・SPEC の箇条書きと 2. の設定テンプレートの行を消す。

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-11-29 |
| 備考 | 7. の 6〜8 は 2026-11-22 に人が決めた（6: リビジョンを `DSN_REVISION_FILE` で渡す／7: 工程4 の受け渡しと `xddp-investigate` を別プランで診断する／8: error。誤検出が出たら warning に下げる）。7. の 9・10 は 2026-11-29 に人が AI の選んだ案のままでよいと確かめた。
実装（2026-11-29）: `make test` 緑（refcheck errors=0・warnings=2。warning は実装前と同じ `invoke-reviewer.md` の2件。検査I の warning は無し）。新しい `FIXER_PARAMS` の照合を HEAD（800a85e）のエージェント定義に当てると D2 の12件（6か所×2キー）が error になり、実装後は0件。smoke-full は未実施（人が行う）。プランに無かった変更: (1) `xddp-10-test-run` Step B は、カバレッジの行が `未計測（{理由}）` の repo を目標との比較から外し ⚠️ で示す（3.7 でテンプレートに `未計測` を足したため。cross は計測しないので、基準未達として扱うと cross のある CR で毎回人の承認を求めることになる）。(2) `build-design-spec-params.md` の冒頭の説明から、統合の経緯の文を消した（CLAUDE.md「実行時ファイルへの設計根拠・履歴の混入禁止」）。(3) 設定テンプレートの `balanced` の説明を、修正エージェントだけでなく SPO・cross の成果物のその場の修正にも当てはまる書き方にした（3.2）。(4) `test_xddp_review_brief.py` の既存の2つのテスト（`test_marker_review_critical_red_row`・`test_top_sorted_by_weight_descending`）の入力を、対応状況 `⬜ 未対応` を持つ表の行に直した（3.12 で数え方が変わったため。テストの目的は変えない） |
