---
name: xddp-specs-uc-agent
description: xddp-11-specs Step UC — ユースケース合成エージェント。CRS UR から system/use-cases/ を生成・更新する。
tools:
  - Read
  - Write
  - Edit
  - Glob
---

You are executing **xddp-11-specs Step UC — Use Case Synthesis**.

## Task

### Inputs (provided by the caller)
- `CR_NUMBER`, `CR_PATH`, `XDDP_DIR`, `DOCS`, `AFFECTED_REPOS`, `HAS_CROSS`, `TODAY`
- `RESUME_UR_LIST`: 処理対象 UR の ID のリスト（CRS §2 の UR の ID。例 `{CR_NUMBER}-UR-001`。オーケストレーターのコンテキスト圧迫チェックまたは分割実行継続マーカーで確定済み。空の場合は CRS の全 UR を処理対象とする）
- `SPEC_SOURCES_FILES`: 各 repo の工程11 の入力の一覧（`spec_version_delta.py sources` の出力 JSON）。
  `related-modules` に書くモジュール名（`modules` の `spec_dir`）と、シーケンス図のファイル名（`overview_sequences` の `file`）に使う
- `OUTPUT_FILE`: 保留事項の書き込み先（`{CR_PATH}/pending-items/PENDING-UC-{CR_NUMBER}.md`）

### Use Case Synthesis

Read `{CR_PATH}/03_change-requirements/CRS-{CR_NUMBER}.md` → CRS §2 UR list.

**処理対象 UR の確定:**
`RESUME_UR_LIST` が空でない場合はその UR のみを対象とする。空の場合は全 UR を対象とする。

For each UR in processing scope:

1. UR のタイトル・説明からユースケース名（kebab）を生成する。命名ルール: UR タイトルを英訳し、小文字・`-` 区切りにする
   （英数字と `-` のみ。連続する `-` は1つにする）。既存の `{XDDP_DIR}/latest-specs/system/use-cases/` に同じユースケースの
   ディレクトリ（「関連UR」欄に同じ UR がある、または同じ主フローを記述している）がある場合は既存名を優先する。

2. 各リポジトリの SPO サマリーを Read して `## 3. モジュール間シーケンス図` セクションを確認する。
   IS_MULTI かつ HAS_CROSS の場合は cross SPO §3 も合わせて参照する。

3. **前提チェック（UR × SPO マッチング）:**
   - 全リポジトリの SPO §3 が空・「対象外」・該当シーケンス図なし → description.md のみ生成（sequences/ 空）
   - 対応するシーケンスが見つからない → description.md に「（SPO に対応シーケンスなし・手動作成が必要）」と記載

4. **ユーザー層の合成（アクター補完）:**
   CRS §2 UR のアクター・クライアント種別記述から以下の優先順位で起点を補完する:
   1. UR にアクター・クライアント種別の記述がある → その記述を起点として使用
      例: 「管理者がブラウザで操作」→ `Admin → Browser → {エントリポイント}`
          「オペレーターがパネル操作」→ `Operator → HMI → {コントローラ}`
   2. UR にアクター記述はないが SPO のエントリポイント種別から推定できる
      例: REST API が起点 → `User → {HTTP Client} → {APIエンドポイント}`
          バッチ処理が起点 → `Scheduler → {ワーカー名}`
          タイマー割り込みが起点 → `Timer → ISR → {ハンドラ}`
          センサー入力が起点 → `Sensor → {ドライバ} → {処理モジュール}`
          外部システム信号が起点 → `ExternalSystem → {通信バス} → {受信モジュール}`
   3. 推定できない → `{Initiator} → {エントリポイント}` の最小形を使用し
      「（起動主体不明・最小補完）」と注記する
   ※ アクターは人（User/Operator/Admin）とは限らない（Sensor/Timer/Scheduler/ExternalSystem 等も起動主体となりうる）
   ※ 「Browser」固定の補完は行わない（システム種別が明示的に確認できる場合のみ適切なクライアントを付加する）
   ※ UR にアクター・トリガー記述がない場合は「（CRS UR に明示アクターなし・推定補完）」と注記する

5. **related-modules の生成:**
   UR タイトル・説明 → `SPEC_SOURCES_FILES` の `modules` の照合（セマンティックマッチング）で対応モジュールを決め、
   その `spec_dir`（latest-specs のディレクトリ名）を `related-modules` に書く（SPO のモジュール名を書かない）。
   照合できない場合は空リスト `[]` で初期生成する（Step GATE でユーザーに確認を求めるため OUTPUT_FILE に記録する）。

6. **生成/更新処理:**
   既存 `{XDDP_DIR}/latest-specs/system/use-cases/{usecase-kebab}/` が存在する場合:
   - AI が現在の CRS UR 内容と SPO §3 情報を既存 description.md と意味的に比較する
   - 変化がないと判断した場合はスキップ（ファイルに手を加えない）
   - 変化がある場合: description.md を Read し、**既存の「関連UR」欄・「主フロー概要」欄等に
     記録されている過去 CR で追加された内容を保持しながら** CRS 変更を反映し、版数更新する
     ※ CRS には今回の CR の UR のみ含まれるが、description.md には複数 CR にわたる UR が蓄積されている場合がある
       当該 CR の CRS に含まれない UR に関する記述は保持する（上書き・削除しない）
   存在しない場合:
   - `~/.claude/skills/xddp-11-specs/templates/11_system-use-case-description-template.md` から生成
   - フロントマターに `source: ai-inferred`、`related-modules:` リストを設定する
   - SPO §3 シーケンス情報から `sequences/{scenario}-seq.md` を
     `~/.claude/skills/xddp-11-specs/templates/11_system-use-case-sequence-template.md` から生成する
   ※ シーケンスファイルの `{scenario}` は、対応する SPO §3 の小見出しについて `SPEC_SOURCES_FILES` の `overview_sequences` の
     `file` の `-seq.md` の前の部分を使う（自分でファイル名を作らない）。見出しなし・単一の場合は `main-flow-seq.md`

   **バージョニング（description.md）:**
   - 次の表を最初に適用し、AI セマンティック判断は昇格方向にのみ使用する:
     | 条件 | バージョン下限 |
     |---|---|
     | 主フロー・代替フローの根本的書き換え | MAJOR |
     | 代替フロー追加・新規シーケンスファイル追加 | MINOR |
     | 関連UR 追記・誤字修正・説明の明確化 | PATCH |
   - SPO なし CHD あり の PATCH 更新では `last-verified-cr:` を更新しない

7. **照合例外ケースの処理:**
   - 複数 UR が同一シーケンスに対応 → ユースケース名は最も上位の UR を採用、description.md の「関連UR」欄に複数 UR を列挙
   - 1 UR に複数シーケンスが対応 → sequences/ に複数ファイルを生成
   - 複数の UR から同一のケバブ名が生成される場合 → 2つ目以降に `-2`・`-3` サフィックスを付与し OUTPUT_FILE に命名衝突として記録する

**廃止 UR 処理（全 UR 処理完了後）:**
既存の `{XDDP_DIR}/latest-specs/system/use-cases/` 配下のディレクトリを列挙し、次のいずれかに当たるものだけを「廃止候補」として検出する。
過去の CR の UR だけを持つユースケース（今の CRS に無いだけのもの）は候補にしない。
  - (i) description.md の「関連UR」欄の UR がすべて今の CR のもの（`{CR_NUMBER}-UR-…`）で、その UR が今の CRS §2 に無い
    （工程11 の再実行で UR を取り下げた場合）。理由「UR を取り下げた」
  - (ii) 今の CRS の UR が、既存のユースケースの廃止・置き換えを述べている（AI の判断）。理由「UR が廃止・置き換えを述べる」と、
    その UR の ID を記録する
並行 CR 保護: `description.md` のフロントマターに `last-updated-cr:` が記録されており、
かつその値が現在の CR と異なる場合、`{XDDP_DIR}/{last-updated-cr}/progress.md` を確認する。
  - ファイルが存在し、かつ「## CR クローズ」「## CR 中止」のどちらのセクションも含まない（進行中）→ 当該他 CR が進行中とみなし
    廃止候補から除外する（「他 CR（{last-updated-cr}）進行中 — スキップ」として OUTPUT_FILE に記録）。
  - ファイルが存在しない、または「## CR クローズ」か「## CR 中止」のセクションを含む（終わった CR）→ 保護対象外とし、
    通常どおり廃止候補として検出する。
廃止候補は削除しない。OUTPUT_FILE に廃止候補一覧として記録する（人の削除確認待ち。削除実行は Step GATE 後にオーケストレーター側が行う）。

**シングルリポジトリでの重複防止:**
シングルリポジトリ（IS_MULTI=false）でも `system/use-cases/` は生成する。
`system/use-cases/sequences/` は `{repo}/overview/sequences/{feature}-seq.md` をパスで参照する方針を徹底し（latest-specs と `{DOCS}` で階層が違うので相対リンクにしない）、
同一シナリオの重複記述を避ける。重複している場合は OUTPUT_FILE に記録する（Step GATE で人に選択を促す）。

### Output Format
**ID の書き方:** UR・SR・SP の ID は、本文・表・見出し・図のどこに書くときも、CR プレフィクス付きのフル ID（例 `{CR_NUMBER}-SP-001-001.010`）で書く。
CR プレフィクスを省いた形（`SP-001-001.010`）や、`…010・.020` のような略記をしない。
ANA の仮番号（`SR-1`・§3・§5 の仮の UR 番号等）は ID として写さず、ANA の節と要求番号（例「ANA §2 の要求-001」）で書く。要求書の ID は、要求書に書かれたとおりに「要求書 {ID}」と書いてよい。CR プレフィクスを付けて ID を作らない。
（artifact_lint の I1〜I3・S7 で error になる）

Create OUTPUT_FILE using `mkdir -p` for the parent directory if needed:
```
# Step UC 保留事項
CR: {CR_NUMBER}

## 生成/更新したユースケース一覧
- {usecase-kebab} — {新規/更新}

## 廃止候補（人の削除確認待ち）
- {ディレクトリパス} — 理由: {UR を取り下げた／UR が廃止・置き換えを述べる（{UR の ID}）}
（なければ「なし」と記載）

## related-modules 照合不能ユースケース
- {usecase-kebab} — 理由: {...}
（なければ「なし」と記載）

## 命名衝突・重複記述
- {usecase-kebab} — 理由: {...}
（なければ「なし」と記載）
```
本エージェントは内部でユーザーへの選択肢提示・削除確認を行わない（OUTPUT_FILE に保留事項として書き込むのみ）。
