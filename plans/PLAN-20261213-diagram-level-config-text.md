# PLAN-20261213-diagram-level-config-text

作成日: 2026-12-13  
ステータス: **実装完了**

---

## 1. 背景・目的

約束の監査（`docs/xddp-contract-audit-2026-11.md`「6. 段階2b の候補」の 2b-2）で、設定テンプレートの
`SPECOUT_DIAGRAM_LEVEL` の説明が、図を作る側の規則と合わないことが分かった。2026-12-13 に今のファイルで
確かめたところ、まだ残っている。

### 1.1 確かめた事実（2026-12-13 の作業ツリー）

**`SPECOUT_DIAGRAM_LEVEL` の説明:**
- 設定テンプレート `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md`「### 調査粒度」（見出し 389行、説明の文 395〜402行）は、
  レベルの範囲を「6.1」「6.1〜6.4, 6.7, 6.8」「6.1〜6.9」と節の番号で書いている。
- これらの番号の節は、今の SPO のどこにも無い。
  - SPO サマリーの「## 6. 機能ソースコード対応表」に小節は無い（`xddp-04-specout/templates/04_specout-summary-template.md` 282行）。
  - 図はモジュール資料の「## 4. モジュール内ダイアグラム」の 4.1〜4.7 にある（`xddp-04-specout/templates/04_specout-module-template.md` 88〜174行）。
- レベルが効く場所（正は `xddp-04-specout/module-documentation.md` と `xddp-04-specout/SKILL.md`）:
  - モジュール資料の §4（`module-documentation.md`「### Section 4（モジュール内ダイアグラム）の生成範囲」237〜239行）
    - `minimal`: 必須図以外は「対象外」
    - `standard`: 状態遷移図(4.1)・データ型関連図(4.2)・データ構造(4.3)
    - `full`: 上記 ＋ PAD(4.4)・データアクセスマトリクス(4.6)・データモデル(4.7)
  - サブモジュールに分けたモジュール資料の索引（`module-documentation.md`「## 配置判定（成長型）」308・311行）
    - Section 4 サブモジュール間クラス関係図（データ型関連図）: `minimal` は「対象外」
    - Section 5 のデータアクセスマトリクス／データモデル: `full` のときだけ
  - SPO サマリーの §4.3 データモデル・§4.4 データアクセスマトリクス: `full` のときだけ（`xddp-specout-document-agent.md` 81行）
  - cross の SPO の Section 7 データアクセスマトリクス・Section 8 データモデル: `full` のとき、または並列書き込み・共有バッファアクセス（7）／
    データ構造変更（8）があるとき（`xddp-04-specout/SKILL.md`「## Step A-cross: Cross-repo SPO Synthesis」825・826行）
  - `/xddp-survey` の調査資料（SURVEY）: `xddp-survey/SKILL.md` が設定の値をそのまま `xddp-survey-agent` に渡し（30・213〜214行）、
    エージェントは「specout 工程のダイアグラム生成基準と同一の解釈」で図の粒度を決める（`xddp-survey-agent.md` 30・55行）。
    `SPECOUT_SEQUENCE_LEVELS` も同じ（`spo_detail` による絞り込みは無い）
- 設定に関わらず作るもの:
  - 必須図（`module-documentation.md`「## 必須図」191〜203行）: 呼び出し元が指定したモジュールでは、変更の種類のフラグに応じて
    データ構造(4.3)・データ型関連図(4.2)・モジュール内シーケンス図(4.5)を作る。`minimal` でも省略しない。
    対象のモジュールは経路で違う。下調べではシード候補の定義を含むモジュール（`xddp-specout-prelim-agent.md` 203行）、
    追加下調べ・依頼調査では資料にするファイルのモジュール（同 79・114行）。
  - モジュール内シーケンス図(4.5) は、レベルの範囲に入っていない。作るのは必須図のときだけ（モジュールのテンプレート 145〜149行も同じ）。
  - 機能ソースコード対応表（SPO サマリーの §6・`SPO-{CR}-funcmap.md`）は常に作る（README「Section 6 … 常時」）。
- CR プロファイルの工程4a の `spo_detail` が `brief` のとき（組み込みの `quick` がそう。`xddp-common/profiles/quick.json` 6行）、
  `full` は `standard` に下げて使う。`minimal` はそのまま（`xddp-common/procedures/specout-doc-levels.md`「## Specout Doc Levels」）。
  今の説明はこれに触れていない。

**`SPECOUT_SEQUENCE_LEVELS` の説明:**
- 同じ型の古い番号が、すぐ下の「### シーケンス図の粒度」（410行）にもある。「シーケンス図（6.3）」と書くが、6.3 という節は無い。
- `SPECOUT_SEQUENCE_LEVELS` が効く場所:
  - SPO サマリーの「3. モジュール間シーケンス図」。必須と判定されたときに、このレベルで書く（`module-documentation.md`「## Section 3 必須化判定」）。
  - サブモジュール索引の Section 3 サブモジュール間シーケンス図（`module-documentation.md` 306行）。
  - cross の SPO の「3. シーケンス図」。このレベルに `repository` が含まれるときだけ作る（`xddp-04-specout/SKILL.md` 821行、
    `04_specout-cross-repo-template.md` 38行）。既定値 `module, class` には `repository` が無いので、既定では cross の SPO の §3 は作られない。
  - `brief` のときは `module` だけに絞られる（`specout-doc-levels.md`）。そのため `quick` の CR では、`module` と `repository` をともに含む設定（例: `module, repository`）でも `repository` が外れ、cross の SPO の §3 は作られない（`module` を含まない設定はそのまま残るので、`repository` があれば作られる）。
- `repository` の説明（414〜416行）は、例が「マイクロサービス・DB・外部API」だけで、Web・サービス系に偏って読める
  （CLAUDE.md「適用ドメインの中立性」）。また、「外部API連携がある場合に追加する」と勧めるが、確かめられた使い道は
  マルチリポジトリ CR の cross の SPO の §3 だけ。

**PAD（4.4）の条件:**
- 2つのファイルで違う。`module-documentation.md`（239行）は `full` のときだけ、モジュールのテンプレート
  （`04_specout-module-template.md`「### 4.4 PAD（問題分析図）」133行）は「`full` レベルまたは複雑なロジックがある場合のみ作成」。
  `module-documentation.md` 220行は「各セクションの blockquote に従って書く」と指示するので、エージェントは両方を読む。

**§3（モジュール間シーケンス図）の必須の条件:**
- 正は `module-documentation.md`「## Section 3 必須化判定」（205〜214行）。判定対象ファイルの直接の親ディレクトリが2種類以上あるか、
  変更対象シンボルの参照箇所が複数のモジュールパス（`REPO_PATH` 相対の第1階層）に散らばるかで判定する。
  - 下調べ: 判定対象ファイル＝文書化したファイル、変更対象シンボル＝シード候補（`xddp-specout-prelim-agent.md` 209行）。
  - SPO の仕上げ: 判定対象ファイル＝§5.1 のファイル、変更対象シンボルの参照箇所＝§5.1・§5.2 のファイルが属するモジュール。判定し直す（`xddp-specout-document-agent.md` 67行）。
- README「Section 3」の行（296行）と、サマリーのテンプレート（`04_specout-summary-template.md`「## 3. モジュール間シーケンス図」51〜52行）は、
  これを「変更対象シンボル（Wave 0）がモジュール間呼び出しに関与する場合」と書き、README は「Wave 0 直接ファイルの親ディレクトリのみを参照する」とも書く。どちらも古い。

**モジュールのテンプレートの §4.5 の条件:**
- `04_specout-module-template.md`「### 4.5 モジュール内シーケンス図」（148〜149行）は「変更対象シンボル（Wave 0）に関数・メソッドが含まれる場合は必須」と書く。
  `module-documentation.md`「## 必須図」は、呼び出し元が指定したモジュールで `HAS_FUNC_CHANGE` が真のときに作る（フラグは CRS の SP 項目から決まり、3つとも偽なら真とみなす）。

**README の必須図の表:**
- README 309〜316行は、強制生成の対象を「Wave 0 シンボルを含む HIGH 確信度モジュール」と書く。確信度を条件にする記述は
  `module-documentation.md`「## 必須図」に無い。315行の「Section 4.2（クラス図）」は、CLAUDE.md「適用ドメインの中立性」の表では「データ型関連図」と書く語。

### 1.2 起きること

- 設定テンプレートの説明は、スキル・エージェントが読まない。`SPECOUT_DIAGRAM_LEVEL` を読むファイルを grep で確かめたが、説明の文を参照しているものは無かった。
  そのため動きは変わらない。一方、人はこの説明だけを見てレベルを選ぶ（`/xddp-01-init` でワークスペースの `xddp.config.md` に写される）。
  番号が無い節を指しているので、`standard` で何が出るかを確かめられない。
- PAD の条件と §3 の必須の条件は、エージェントが読む2つの指示が食い違っている。

### 1.3 目的

- 2つの説明を今の規則どおりに書き直す。あわせて、用語を CLAUDE.md「適用ドメインの中立性」の表に合わせる
  （「CRUD・ER」→「データアクセスマトリクス・データモデル」、`repository` の例を複数のドメインに）。
- PAD の条件を「`full`、または `standard` で複雑なロジックがあるとき」に揃える（人の判断。7.）。
- §3 の必須の条件の古い記述（サマリーのテンプレート・README）を「## Section 3 必須化判定」に、モジュールのテンプレートの §4.5 の条件を「## 必須図」に合わせる。
- README の必須図の表と、§4.3・§4.4 の行（README とサマリーのテンプレートの記録条件）を今の規則に合わせる。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md` | 修正 | 「### 調査粒度」と「### シーケンス図の粒度」の説明の文を、今の節と規則に合わせる。`repository` の説明を直し、例を複数のドメインにする（3.1・3.2） |
| `ClaudeCode/.claude/skills/xddp-04-specout/module-documentation.md` | 修正 | 「### Section 4（モジュール内ダイアグラム）の生成範囲」の PAD の条件（3.3） |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-module-template.md` | 修正 | 「### 4.4 PAD（問題分析図）」と「### 4.5 モジュール内シーケンス図」の blockquote の条件（3.4a・3.4b） |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md` | 修正 | 「## 3. モジュール間シーケンス図」の blockquote の必須の条件（3.5a）。§4.3・§4.4 の記録条件の `brief` の扱い（3.5b） |
| `README.md` | 修正 | 「Section 3」「Section 4.3」「Section 4.4」の行と、必須図の表の前文・表（3.6） |
| `tools/harness/tests/test_profile_leftovers.py` | 修正 | 実装時に追加（人の判断・2026-12-13）。`QUICK_ALLOWED` の `xddp.config.md` に、3.1・3.2a で足した「が `brief`（組み込みの `quick` 等）のときは」を許す文字列として足す。組み込みの定義名としての例示で、テストの docstring が許すもの |

設定キー・既定値・`xddp_config.py` の既定値と `KEY_DOCS` は変えない。cross の SPO の規則（`xddp-04-specout/SKILL.md`「## Step A-cross」）と
cross のテンプレートは変えない（説明の文をそれに合わせる）。

---

## 3. 変更内容

### 3.1. `xddp-01-init/templates/xddp.config.md`「### 調査粒度」

**変更前**（395〜402行）:
```
生成するダイアグラムの範囲。以下から選択：
- `minimal` : 機能ソースコード対応表（6.1）のみ
- `standard` : 6.1〜6.4, 6.7, 6.8（機能対応表・構造図・シーケンス図・状態遷移図・クラス図・データ構造）
- `full`     : 6.1〜6.9 すべて（CRUD・ER・PAD含む）

**重要:** `standard`（デフォルト）では SPO サマリーの §4.3（データモデル）と §4.4（データアクセスマトリクス）が「対象外」となるため、
`latest-specs/{repo}/overview/data-model.md` と `latest-specs/{repo}/overview/crud.md` は生成されません。
データモデル・データアクセスマトリクスを知識ベース（latest-specs）に蓄積したい場合は `full` に設定してください。
```

**変更後:**
```
スペックアウト資料に作る図の範囲。主に、モジュール資料（`modules/{モジュール名}-spo.md`。統合パスでは `SPO-{CR}.md` の `### 2.A.8` …）の
「4. モジュール内ダイアグラム」のどの節を作るかを決める。以下から選択：
- `minimal` : 必須図（下記）だけ。ほかの節は「対象外」
- `standard`: 状態遷移図（4.1）・データ型関連図（4.2）・データ構造（4.3）。複雑なロジックがあるモジュールでは PAD（4.4）も作る
- `full`    : `standard` ＋ PAD（4.4）・データアクセスマトリクス（4.6）・データモデル（4.7）

ほかに効く場所:
- サブモジュールに分けたモジュール資料の索引: サブモジュール間のデータ型関連図（クラス関係図）は `minimal` では作らない。
  サブモジュール間のデータアクセスマトリクス・データモデルは `full` のときだけ作る
- SPO サマリーの §4.3（データモデル）・§4.4（データアクセスマトリクス）: `full` のときだけ作る（下の「重要」）
- マルチリポジトリ CR の cross の SPO（`SPO-{CR}-cross.md`）の 7（データアクセスマトリクス）・8（データモデル）:
  `full` のとき、またはリポジトリ間で同じリソースへの並列書き込み（7）・データ構造の変更（8）があるときに作る
- `/xddp-survey` の調査資料: specout と同じ解釈で図の粒度を決める（`xddp-survey-agent`）

設定に関わらず作るもの:
- 必須図: 調査の経路が指定するモジュール（下調べではシード候補の定義を含むモジュール、追加下調べ・依頼調査では資料にするファイルの
  モジュール）では、変更の種類に応じてデータ構造（4.3）・データ型関連図（4.2）・モジュール内シーケンス図（4.5）を作る
  （`minimal` でも省略しない）。モジュール内シーケンス図（4.5）は、必須図のときだけ作る
- 機能ソースコード対応表（SPO サマリーの §6・`SPO-{CR}-funcmap.md`）

CR プロファイルの工程4a の `spo_detail` が `brief`（組み込みの `quick` 等）のときは、`full` を指定しても `standard` として扱う
（`minimal` はそのまま）。

**重要:** `full` 以外（`standard`〔既定〕・`minimal`、および `brief` のとき）では、SPO サマリーの §4.3（データモデル）と
§4.4（データアクセスマトリクス）が「対象外」となるため、`latest-specs/{repo}/overview/data-model.md` と
`latest-specs/{repo}/overview/crud.md` は生成されません。
データモデル・データアクセスマトリクスを知識ベース（latest-specs）に蓄積したい場合は `full` に設定してください。
```

**理由:**
- 範囲は、正である `module-documentation.md`（3.3 で直した後）・`xddp-specout-document-agent.md`・`xddp-04-specout/SKILL.md`「## Step A-cross」と
  同じ節の番号・名前で書く（1.1）。モジュール資料の §4 だけに言い切らず、ほかに効く場所も並べる。
- 必須図と funcmap は、人が「`minimal` にすると何も出ないのでは」と誤解しないように書く。必須図の対象は経路ごとの違いが分かるように書く。
- `brief` の扱いは `quick` の CR で `full` が効かない理由になるので書く。
- 「CRUD・ER」は、CLAUDE.md「適用ドメインの中立性」の表で中立な表現に置き換える語。

### 3.2. `xddp-01-init/templates/xddp.config.md`「### シーケンス図の粒度」

#### 3.2a. 効く場所の説明

**変更前**（410〜411行）:
```
シーケンス図（6.3）を生成するエンティティレベルをカンマ区切りで指定。
複数指定した場合はレベルごとに独立したシーケンス図を生成する。
```

**変更後:**
```
シーケンス図を、どのエンティティレベルで書くかをカンマ区切りで指定。複数指定した場合はレベルごとに独立したシーケンス図を生成する。
このレベルで書くシーケンス図:
- SPO サマリーの「3. モジュール間シーケンス図」（必須と判定されたときに作る）
- サブモジュールに分けたモジュール資料の索引の「サブモジュール間シーケンス図」
- マルチリポジトリ CR の cross の SPO（`SPO-{CR}-cross.md`）の「3. シーケンス図」。`repository` を含むときだけ作る
- `/xddp-survey` の調査資料の「4.5 モジュール内シーケンス図」（調査範囲の主要な処理の呼び出しフロー）
CR プロファイルの工程4a の `spo_detail` が `brief`（組み込みの `quick` 等）のときは、`module` だけに絞る（`module` を含まない設定ならそのまま）。
そのため `brief` のときは、`module` と `repository` をともに含む設定では `repository` が外れ、cross の SPO の「3. シーケンス図」は作られない。
```

**理由:** 3.1 と同じ型の古い番号（6.3）。効く場所を、`module-documentation.md`「## Section 3 必須化判定」・索引の Section 3
（「## 配置判定（成長型）」の中）・`xddp-04-specout/SKILL.md`「## Step A-cross」に合わせる。`brief` の扱いは `specout-doc-levels.md` に合わせる。

#### 3.2b. `repository` の行

**変更前**（414〜416行）:
```
- `repository` : リポジトリ（マイクロサービス・DB・外部API）間の通信フロー。
                 マイクロサービス構成や外部API連携がある場合に追加する。
                 単一リポジトリのモノリスでは情報量が薄くなるため省略推奨。
```

**変更後:**
```
- `repository` : リポジトリ間の通信・連携のフロー。マルチリポジトリ CR の cross の SPO の「3. シーケンス図」は、このレベルを含むときだけ作る。
                 例（それぞれが別のリポジトリにある場合）: サービス間の通信／ECU 間のバス通信・ファームウェアとホスト側ツールの通信／
                     基幹システムと周辺システムのファイル・バッチ連携／計算ジョブ間・プロセス間のデータの受け渡し／
                     ゲームのクライアントとサーバーの通信
                 マルチリポジトリ CR（`REPOS:` が2つ以上）で、リポジトリ間の呼び出しの流れを残したい場合に追加する。
                 シングルリポジトリでは cross の SPO を作らないため、省略推奨。
```

**理由:**
- CLAUDE.md「適用ドメインの中立性」の書き方の原則 1.（複数ドメインの例を並べる）。
- 確かめられた使い道は cross の SPO の §3 だけ（1.1）。案A（7.）で survey の §4.5 も `SPECOUT_SEQUENCE_LEVELS` に従うが、survey で `repository` レベルが何を生むかは確かめていない。「外部API連携がある場合」のように、シングルリポジトリで何が生まれるか確かめていない勧め方はしない。
- `module`〜`function` の行とデフォルトの行は変えない。

### 3.3. `xddp-04-specout/module-documentation.md`「### Section 4（モジュール内ダイアグラム）の生成範囲」

**変更前**（237〜239行）:
```
- `minimal`: 必須図以外は「対象外」
- `standard`: 状態遷移図(4.1), データ型関連図(4.2), データ構造(4.3)
- `full`: 上記すべて + PAD(4.4) + データアクセスマトリクス(4.6) + データモデル(4.7)
```

**変更後:**
```
- `minimal`: 必須図以外は「対象外」
- `standard`: 状態遷移図(4.1), データ型関連図(4.2), データ構造(4.3)。PAD(4.4) は複雑なロジック（分岐・ループが入れ子になる、
  状態や条件の組み合わせで処理が変わる等）があるモジュールだけ。それ以外は「対象外」
- `full`: 上記すべて + PAD(4.4) + データアクセスマトリクス(4.6) + データモデル(4.7)
```

**理由:** 人の判断（2026-12-13。7.）。
- `full` は今のまま、PAD を必ず作る。
- `minimal` は「必須図だけ」の意味を保つため、PAD を作らない。
- 「複雑なロジック」の判定は LLM の意味判断になる。判定がぶれないように、括弧の中に例を書く。3.4a のテンプレートにも同じ例を書く。

### 3.4. `xddp-04-specout/templates/04_specout-module-template.md`

#### 3.4a. 「### 4.4 PAD（問題分析図）」

**変更前**（133行）:
```
> アルゴリズム・制御構造の詳細。`full` レベルまたは複雑なロジックがある場合のみ作成。
```

**変更後:**
```
> アルゴリズム・制御構造の詳細。`full` レベルでは作成する。`standard` レベルでは、複雑なロジック（分岐・ループが入れ子になる、
> 状態や条件の組み合わせで処理が変わる等）がある場合のみ作成する。`minimal` レベル、または該当しない場合は「対象外」と記載。
```

**理由:** `module-documentation.md` 220行は「各セクションの blockquote に従って書く」と指示する。今の blockquote は `minimal` を外していないので、
3.3 の `minimal` の規則とぶつかる。3.3 と同じ条件・同じ例にする。

#### 3.4b. 「### 4.5 モジュール内シーケンス図」

**変更前**（148〜149行）:
```
> **変更対象シンボル（Wave 0）に関数・メソッドが含まれる場合は必須**（SPECOUT_DIAGRAM_LEVEL の設定に関わらず）。
> 変更対象シンボルに関数・メソッドが含まれないモジュールは「対象外」と記載。
```

**変更後:**
```
> **`module-documentation.md`「## 必須図」でこの図を作るモジュール（必須図の対象のモジュールで、`HAS_FUNC_CHANGE` が真のとき）は必須**（SPECOUT_DIAGRAM_LEVEL の設定に関わらず）。
> それ以外のモジュールは「対象外」と記載。
> `/xddp-survey` の調査（必須図の対象のモジュールが無い）では、調査範囲の主要な処理の呼び出しフローを SPECOUT_SEQUENCE_LEVELS に従って記載する（この節の「変更対象関数・メソッド」「変更対象クラス」は、調査範囲の主要な処理と読み替える。スコープ上限も同じ）。
```

**理由:** 今の blockquote は「Wave 0 の変更対象シンボルに関数・メソッドが含まれるか」をモジュールごとに見る書き方で、
「## 必須図」（呼び出し元が指定したモジュールで、`HAS_FUNC_CHANGE` が真のとき）と違う結論を出しうる。
`HAS_FUNC_CHANGE` は CRS の SP 項目から決まり、3つのフラグがすべて偽のときは真とみなす（`module-documentation.md`「## 変更対象種別フラグ」）。
そのため、変更対象シンボルに関数が無くても、必須図の対象のモジュールでは作る場合がある。3.5a と同じく、条件を2か所に書かず規則を指す。
3行目は人の判断（7.・案A）。survey には CRS も必須図の対象のモジュールも無いので、1行目だけだと survey の §4.5 がいつも「対象外」になりうる（4.）。
`xddp-specout-prelim-agent` もこのテンプレートを読むので、行の頭で `/xddp-survey` の調査に限り、specout の必須図の規則とぶつからないようにする。
スコープ上限の行（150行）は変えない。survey にも同じ上限が効く。

### 3.5. `xddp-04-specout/templates/04_specout-summary-template.md`

#### 3.5a. 「## 3. モジュール間シーケンス図」

**変更前**（51〜52行）:
```
> **変更対象シンボル（Wave 0）がモジュール間呼び出しに関与する場合は必須**（SPECOUT_SEQUENCE_LEVELS の設定に関わらず）。
> 変更対象シンボルが関与するモジュール間呼び出しが一切ない場合にのみ「対象外」と記載。
```

**変更後:**
```
> **`module-documentation.md`「## Section 3 必須化判定」で必須と判定された場合は必須**（SPECOUT_SEQUENCE_LEVELS の設定に関わらず）。
> 必須と判定されなかった場合にのみ「対象外」と記載。
```

**理由:** 下調べ（`xddp-specout-prelim-agent.md` 209行）・SPO の仕上げ（`xddp-specout-document-agent.md` 67行）はどちらも「## Section 3 必須化判定」を apply する。
テンプレートの古い条件は、この判定と違う結論を出しうる。条件を2か所に書かず、判定の規則を指す。
テンプレートから `module-documentation.md` の見出しを指す参照は、同じスキルの中の見出し名の参照（CLAUDE.md「相互参照のルール」）。

#### 3.5b. 「### 4.3 データモデル」「### 4.4 データアクセスマトリクス」の記録条件

**変更前**（100行・126行。括弧の中）:
```
（`SPECOUT_DIAGRAM_LEVEL = full` が設定されている場合のみモジュール SPO でデータモデルが生成される）
（`SPECOUT_DIAGRAM_LEVEL = full` が設定されている場合のみモジュール SPO でデータアクセスマトリクスが生成される）
```

**変更後:**
```
（`SPECOUT_DIAGRAM_LEVEL = full` が設定されている場合のみモジュール SPO でデータモデルが生成される。CR プロファイルの工程4a の `spo_detail` が `brief` のときは `full` でも生成されない）
（`SPECOUT_DIAGRAM_LEVEL = full` が設定されている場合のみモジュール SPO でデータアクセスマトリクスが生成される。CR プロファイルの工程4a の `spo_detail` が `brief` のときは `full` でも生成されない）
```

**理由:** 3.6b（README）・3.1 の「重要」の段落と書き方を揃える（`specout-doc-levels.md`）。動きは変わらない。
`xddp-specout-document-agent` には `specout-finish.md` が下げた後の値（`EFFECTIVE_DIAGRAM_LEVEL`）を `SPECOUT_DIAGRAM_LEVEL` として渡すので、
`brief` では既に「対象外」になる。人がテンプレートを読んだときに README・設定の説明と食い違わないようにする。
記録条件の残りの文（「実際に判明した場合のみ記録する」・マージの説明）は変えない。

### 3.6. `README.md`

#### 3.6a. 「Section 3」の行

**変更前**（296行）:
```
| Section 3 | モジュール間シーケンス図 | Wave 0 シンボルがモジュール間呼び出しに関与する場合（SPECOUT_SEQUENCE_LEVELS 設定に関わらず）。⚠️ 判定は Wave 0 直接ファイルの親ディレクトリのみを参照するヒューリスティックのため、Wave 1 以降を経由するモジュール間呼び出しは検出されない場合がある |
```

**変更後:**
```
| Section 3 | モジュール間シーケンス図 | 判定対象ファイルの直接の親ディレクトリが2種類以上ある場合、または変更対象シンボルの参照箇所が複数のモジュールパス（リポジトリ直下の第1階層）に散らばる場合。下調べでは、判定対象ファイル＝文書化したファイル、変更対象シンボル＝シード候補。SPO の仕上げでは判定し直し、判定対象ファイル＝§5.1 のファイル、参照箇所＝§5.1・§5.2 のファイルが属するモジュール。必須かどうかは SPECOUT_SEQUENCE_LEVELS に関わらず決まり、書く粒度は SPECOUT_SEQUENCE_LEVELS に従う |
```

**理由:** 正は `module-documentation.md`「## Section 3 必須化判定」と、判定の入力を渡す2つのエージェント（1.1）。判定対象ファイルと変更対象シンボル（の参照箇所）は分けて書く。
旧い ⚠️（Wave 1 以降を経由する呼び出しは検出されない）は、仕上げで §5.2（間接影響）のファイルも判定に使うので、そのままでは今の動きと合わない。
新しい制限を書く根拠は確かめていないので書かない。

#### 3.6b. 「Section 4.3」「Section 4.4」の行

**変更前**（299・300行の必須条件の列の冒頭）:
```
`SPECOUT_DIAGRAM_LEVEL = full` の場合のみ生成。
```

**変更後**（2行とも）:
```
`SPECOUT_DIAGRAM_LEVEL = full` の場合のみ生成（CR プロファイルの工程4a の `spo_detail` が `brief` のときは `full` でも生成しない）。
```

**理由:** 3.1 の「重要」の段落・3.5b と揃える（`specout-doc-levels.md`）。列の残り（マージの説明・latest-specs の生成元）は変えない。

#### 3.6c. 必須図の表の前文と表

**変更前**（309〜316行）:
```
各モジュール SPO（`modules/{module-name}-spo.md`）の Section 4 は `SPECOUT_DIAGRAM_LEVEL` 設定に従うが、
Wave 0 シンボルを含む HIGH 確信度モジュールは設定に関わらず以下を強制生成する:

| フラグ | 強制生成セクション |
|---|---|
| HAS_VAR_CHANGE（変数・フィールド変更） | Section 4.3（データ構造） |
| HAS_STRUCT_CHANGE（クラス・型変更） | Section 4.2（クラス図） |
| HAS_FUNC_CHANGE（関数・メソッド変更） | Section 4.5（モジュール内シーケンス図） |
```

**変更後:**
```
各モジュール SPO（`modules/{module-name}-spo.md`）の Section 4 は `SPECOUT_DIAGRAM_LEVEL` 設定に従うが、
調査の経路が指定するモジュール（下調べではシード候補の定義を含むモジュール、追加下調べ・依頼調査では資料にするファイルのモジュール）は、
設定に関わらず以下を強制生成する（`minimal` でも省略しない）:

| フラグ | 強制生成セクション |
|---|---|
| HAS_VAR_CHANGE（変数・フィールド変更） | Section 4.3（データ構造） |
| HAS_STRUCT_CHANGE（クラス・型変更） | Section 4.2（データ型関連図） |
| HAS_FUNC_CHANGE（関数・メソッド変更） | Section 4.5（モジュール内シーケンス図） |
```

**理由:** 「HIGH 確信度」は今の「## 必須図」に無い条件（1.1）。「クラス図」は CLAUDE.md「適用ドメインの中立性」の表とモジュールのテンプレートの見出し（「### 4.2 データ型関連図」）に合わせる。

---

## 4. 影響範囲

- 影響するスキル・コマンド:
  - `/xddp-01-init`（ワークスペースに写すテンプレートの説明の文。3.1・3.2）
  - モジュール資料を書くエージェント（3.3・3.4a）: `/xddp-04-specout`・`/xddp-investigate`・`/xddp-05-arch`（Specout Doc Levels を apply する3つ）が起動する
    `xddp-specout-prelim-agent`。`xddp-specout-document-agent` は §4.3・§4.4 をモジュール資料から集めるだけで、PAD は読まない
  - `xddp-survey-agent`（「specout 工程のダイアグラム生成基準と同一の解釈を用いる」と書き、モジュールのテンプレートの節構成で書くので、3.3・3.4a・3.4b の規則に従う）
  - モジュール資料の §4.5 を書くエージェント（3.4b）: `xddp-specout-prelim-agent`。既に「## 必須図」を apply しているので、テンプレートとの食い違いが無くなる
  - SPO サマリーの §3 を書くエージェント（3.5a）: `xddp-specout-prelim-agent`・`xddp-specout-document-agent`。どちらも既に「## Section 3 必須化判定」を apply しているので、
    判定の結論は変わらない。テンプレートの古い条件との食い違いが無くなる
  - `/xddp-survey`（3.4b）: `xddp-survey-agent` はモジュールのテンプレートの全節をそのまま使う（`xddp-survey-agent.md` 38〜41行）。
    survey には CRS も、呼び出し元が指定する必須図の対象のモジュールも無い。そのため 3.4b の後は、調査資料の §4.5（テンプレートで唯一のシーケンス図）が
    いつも「対象外」になりうる。その場合、`SPECOUT_SEQUENCE_LEVELS` は survey のどの図にも効かない。
    今の「Wave 0」の書き方でも survey での扱いは決まっていない（`topic` スコープでは「対象シンボル」を変更対象と読む余地がある。同 59〜60行）。
    人の判断（7.・案A）で、3.4b の3行目に survey の書き方を足し、survey でも §4.5 に呼び出しフローを書くようにする。`SPECOUT_SEQUENCE_LEVELS` は survey の §4.5 に効く
  - `xddp-specs-mod-agent`（工程11。モジュール資料の §4.4 PAD を structure.md に写す。`standard` でも PAD がある資料が増えるので、写す量が増えうる）
- 影響する工程: 工程4a（`standard` のとき、複雑なロジックがあるモジュールで PAD を作るようになる）。工程11（上のとおり）。工程外の `/xddp-survey`（調査資料の PAD と §4.5）。
  3.1・3.2・3.5b・3.6 は説明の文だけで、動きを変えない
- 後方互換性: 本プロジェクトは後方互換性を保証しない方針（CLAUDE.md）。既にあるワークスペースの `xddp.config.md` は
  書き換わらない。キーと値は変えないので、既存の設定はそのまま動く
- デグレードリスク:
  - 3.3・3.4a で、`standard` の工程4a の資料が増える（PAD のぶんのトークンと時間）。どのくらい増えるかは測っていない。
  - `brief`（組み込みの `quick`）は `full` を `standard` に下げるだけなので、`quick` の CR でも、複雑なロジックのあるモジュールの資料に PAD が増える。
    記載量を減らすための `quick` で資料が増える。人の判断（PAD の条件）の範囲内だが、`quick` を使う人には見えにくい。
  - 「複雑なロジック」の判定が LLM によってぶれうる。例を括弧に書いて抑えるが、ぶれが無くなるとは言えない。
  - `spec_version_delta.py` は structure.md の「PAD（問題分析図）」の節を既に扱っている（63・76行）。PAD がある資料が増えても、スクリプトの変更は要らない。
  - 3.5a はテンプレートの条件を判定の規則を指す形にするだけで、判定の規則（`module-documentation.md`）は変えない。
  - 3.5b は括弧の中の説明を足すだけ。エージェントには下げた後の値が渡るので、判定は変わらない。
  - 3.1・3.2・3.6 は文だけで、キー・既定値・`xddp_config.py` を変えないため無い。
  - `make test` の refcheck・unittest で、見出しの参照が壊れていないことを確かめる

---

## 5. 確認項目

- [x] スキルの同期 — PAD の条件を `module-documentation.md`（3.3）・モジュールのテンプレート（3.4a）・設定テンプレートの説明（3.1）の3か所で揃える。§4.5 の条件をモジュールのテンプレート（3.4b）で「## 必須図」に揃える。§3 の必須の条件を、サマリーのテンプレート（3.5a）と README（3.6a）で「## Section 3 必須化判定」に揃える。§4.3・§4.4 の `brief` の扱いを、設定テンプレートの説明（3.1）・サマリーのテンプレート（3.5b）・README（3.6b）の3か所で揃える
- [x] 実装の直前に、変更後の説明の各項目を、`module-documentation.md`「## 必須図」「## Section 3 必須化判定」「### Section 4（モジュール内ダイアグラム）の生成範囲」「## 配置判定（成長型）」・`specout-doc-levels.md`・`xddp-04-specout/SKILL.md`「## Step A-cross」・モジュールのテンプレートの §4 ともう一度突き合わせる（プランレビュー 版1.5・1.6〔2026-12-13〕で今のファイルと突き合わせ済み。実装の前に、これらのファイルが作業ツリーで変わっていないことを git status で確かめた）
- [x] 設定テンプレートの中に「6.1」〜「6.9」の節の番号が残っていないことを grep で確かめる
- [x] `make test`（refcheck ＋全 unittest）が緑
- [ ] `make smoke-full PHASE=04`（3.3・3.4a・3.4b・3.5a は工程4a の挙動に関わる。実施はユーザー）。今の smoke のサンプルの母体は `pass` だけの関数なので、見られるのは単純なモジュールで PAD が「対象外」になる側だけ。公式の Anthropic 用の `phase04-single` のゴールデンも無い。`standard` で PAD を作る側の確認は、smoke の書き直しの別プラン（サンプルの母体の追加・PAD の advisory 検査・工程4 のゴールデンの作成。2026-12-13 に人が別プランにすると決定）で行う
- [ ] `/xddp-survey` を1回実行し、調査資料の §4.5 に呼び出しフローがあり、`SPECOUT_SEQUENCE_LEVELS` のレベルで書かれていることを見る（3.4b の3行目。実施はユーザー）
- [x] 実装後、設定キーの説明がテンプレートの1か所にあり、README の記述と食い違わないことを確かめる（CLAUDE.md「予約名と設定ファイル」の「設定キーの説明はテンプレート `xddp-01-init/templates/xddp.config.md` に一本化する」）
- [x] 実装後、変更した文に特定のドメインへの偏りが無いことを確かめる（CLAUDE.md「適用ドメインの中立性」。「CRUD・ER」「クラス図」を中立な表現にし、`repository` の例を複数のドメインにする）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261213-diagram-level-config-text-review.md](review/PLAN-20261213-diagram-level-config-text-review.md)

---

## 7. 未決事項（人が決める）

未決事項は無い。

**決めたこと（2026-12-13・人）:**
- PAD の条件は「`full` または複雑なロジックがあるとき」にする（3.3・3.4a）。
- `minimal` では、複雑なロジックがあっても PAD を作らない（「必須図だけ」の意味を保つ。3.3・3.4a）。
- `repository` の例を、複数のドメインの例を並べる形にする（3.2b）。
- README「Section 3」の行を直す（3.6a）。
- `/xddp-survey` の調査資料でも、モジュール内シーケンス図（§4.5）に調査範囲の主要な処理の呼び出しフローを `SPECOUT_SEQUENCE_LEVELS` に従って書く（案A。3.4b の3行目・3.2a）。

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで承認） |
| 承認日 | 2026-12-13 |
| 備考 | 実装時、3.1・3.2a の「（組み込みの `quick` 等）」が `test_profile_leftovers.py` の許可リストに無く `make test` が落ちたため、人の判断で許可リストに足した（2. に追記）。`make test` 緑。refcheck の warning 2件（検査B・`invoke-reviewer.md`）は今回変えていないファイルのもので、前からある。検査I の warning は無い |
