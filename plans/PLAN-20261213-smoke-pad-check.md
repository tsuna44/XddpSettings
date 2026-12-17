# PLAN-20261213-smoke-pad-check

作成日: 2026-12-13  
ステータス: **実装完了**（3.7 のゴールデンの作り直しはユーザーが行う）

---

## 1. 背景・目的

PLAN-20261213-diagram-level-config-text（コミット 274c45b）で、PAD（モジュール資料の §4.4。統合パスでは §2.A.8.4）を作る条件を
「`full`、または `standard` で複雑なロジックがあるモジュール」にした（`minimal` では作らない）。
そのプランの 5. は `make smoke-full PHASE=04` でこれを見るとしていたが、今の smoke では見られないことが分かった。
2026-12-13 に人が「smoke を書き直すプランを別に作る」と決めた。

### 1.1 確かめた事実（2026-12-13・HEAD 274c45b）

**サンプルの母体に複雑なロジックが無い:**
- `test-fixtures/scratch-workspace-min/multi/svc-a/src/mod_a.py`・`mod_a2.py`・`multi/svc-b/src/mod_b.py` はどれも2行で、関数の本体は `pass` だけ。
- `seeds/phase04-single/xddp.config.md` は `REPOS: svc-a: ../multi/svc-a` で、この母体を見る。CRS（`xddp/CR-2026-970/03_change-requirements/CRS-CR-2026-970.md`）の SP は
  `CR-2026-970-SP-001-001.001` の1つだけで、対象は `src/mod_a2.py` の `validate`（ANA 62行）。
- そのため、正しく動けば PAD は「対象外」になる。「作る側」は見られない。

**レベル:**
- `seeds/phase04-single/xddp.config.md` は `SPECOUT_DIAGRAM_LEVEL` を書いていない。既定値の `standard` で動く（`ClaudeCode/.claude/skills/xddp-common/scripts/xddp_config.py` 52行）。

**ゴールデン:**
- `test-fixtures/golden/` に `phase04-single.json` が無い（02・03・05・06・07・09・10・11 はある）。
  2026-10-26 のコミット 7059395（ID の検査の変更）で全工程のゴールデンと一緒に消され、工程4 だけ作り直されていない（理由は確認していません）。
  `test-fixtures/golden/providers/api.ai.sakura.ad.jp__preview-Kimi-K2.7-Code/phase04-single.json` は別のプロバイダ用。
- 既定のモード `assert` では、ゴールデンが無いと起動の前に `golden_missing` で止まる（`tools/harness/smoke_full.py` 1250〜1253行）。
- README 140行は「02〜11 の9件」のゴールデンを確定したと書くが、今は工程4 が無い。

**smoke の検査:**
- 構造検査は見出し・フロントマターのキー・未置換トークン・表の行数・Mermaid の数を見る（`smoke_full.py` 284行 `extract_structural_properties`）。PAD の中身は見ない。
- ID の追跡（`trace_ids`、1126行）の注意は `advisories` に入り、status・終了コードに効かない（1232〜1233行の docstring）。

**モジュールの決め方と書き場所:**
- ファイルは、記録済みのモジュールディレクトリにディレクトリ境界で前方一致する最長のものに属する（`xddp-04-specout/module-documentation.md`「## モジュールの決め方」1.）。
  `src/` の下に新しいディレクトリを足しても、`src` が先に記録されると同じモジュールになりうる。別のモジュールにするには、`src` と並ぶディレクトリに置く。
- 文書化したファイルの数が `SPECOUT_MAX_FILES_PER_MODULE`（既定 10。`xddp_config.py` 51行）以下なら統合パスで、
  モジュールごとの資料は `SPO-{CR}.md` の `## 2.A. {モジュール名}` の下の `#### 2.A.8.4 PAD（問題分析図）` に書かれる
  （`module-documentation.md`「### 統合パスの §2.A… の構成」）。それを超えると分割パスの `modules/{モジュール名}-spo.md` の `### 4.4 PAD（問題分析図）`。
- 台帳 `04_specout/{repo}/work/documented-files.md` は「ファイルパス｜モジュール｜モジュールディレクトリ｜工程｜関係する振る舞い（CRS）」の列を持つ
  （例: `seeds/phase11-single/xddp/CR-2026-970/04_specout/svc-a/work/documented-files.md`）。モジュール名は LLM が決めるが、モジュールディレクトリは機械で照合できる。

**母体の共有:**
- `seeds/` の下の single の seed 14個（phase02〜11・close と、その quick 版）は `REPOS: svc-a: ../multi/svc-a` で共有の母体を見る。
  ステージ時に `multi/svc-*` を丸ごと写す（`smoke_full.py` 774〜780行 `_copy_multi_motherbase`）。
  multi の seed 8個は `svc-a: ./svc-a` で、seed の中の母体を見る（各 `xddp.config.md` を grep で確かめた）。
- `multi/` は、`/xddp-feedback` 等を手で確かめるためのフィクスチャ（`multi/xddp/CR-2026-960`）でもある（`test-fixtures/scratch-workspace-min/README.md` 37〜57行）。
- seed は、同じ CR（CR-2026-970）を同じ母体の上で工程ごとに切り取った入口の状態として作られている（`seeds/README.md`「## `--phase` 解決とステージ後レイアウト（母体解決規則）」）。
  smoke は工程ごとに seed から起動し、工程どうしのつながりは見ない（同 README の冒頭「工程 NN のスモークは工程 NN のみ課金される」）。

### 1.2 目的

- `make smoke-full PHASE=04`（と `PROFILE=quick`）で、`standard` の PAD の規則を、作る側・作らない側の両方で見られるようにする。
- 「複雑かどうか」は LLM の判断なので、検査は advisory（status・終了コードに効かない）にする。
- 工程4 のゴールデンを作り直す手順を示す（実行はユーザー。トークンを使う）。

---

## 2. 変更対象ファイル

`ClaudeCode/.claude/` の外だけを変える（スキル・エージェントは変えない）。

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `test-fixtures/scratch-workspace-min/multi/svc-a/rules/batch.py` | 追加 | 共有の母体に、複雑なロジック（入れ子の分岐とループ）を持つ関数を足す（3.1） |
| `test-fixtures/scratch-workspace-min/seeds/phase04-single/xddp.config.md` | 修正 | `SPECOUT_DIAGRAM_LEVEL: standard` を明示し、冒頭の説明の変更対象ファイルに `rules/batch.py` を足す（3.2）。`REPOS:` は変えない |
| `test-fixtures/scratch-workspace-min/seeds/phase04-single/xddp/CR-2026-970/03_change-requirements/CRS-CR-2026-970.md` | 修正 | `rules/batch.py` を対象にする SR・SP（SR-001-002・SP-001-002.001）を足し、§1・UR の説明・§3.1 の TM・§4 の影響範囲・§7 の変更履歴を合わせる（3.3.1） |
| 同 `01_requirements/REQ-CR-2026-970.md` | 修正 | 1.1 背景・3. 機能要求・4.2 結合テスト・5. 既知の影響部位に `check_batch` を足す（3.3.2） |
| 同 `02_analysis/ANA-CR-2026-970.md` | 修正 | 1.1 要求一覧・1.2 要求間の関係・2. 要求レベル分類・5. 実現可能性・6. 指針に `check_batch` を足す（3.3.3） |
| `test-fixtures/scratch-workspace-min/seeds/phase04-single-quick/` の `xddp.config.md`・CRS・REQ・ANA | 修正 | phase04-single と同じ変更（`CR_PROFILE: quick` はそのまま。冒頭の quick 版の説明はゴールデンの有無の書き方だけ直す。3.2） |
| `tools/harness/smoke_full.py` | 修正 | PAD の期待（`PAD_EXPECT`）と advisory の検査 `check_pad_expectations` を足し、`run_phase` から呼ぶ（3.4） |
| `tools/harness/tests/test_smoke_full.py` | 修正 | 3.4 の検査の unittest（0トークン）（3.5） |
| `test-fixtures/scratch-workspace-min/seeds/README.md` | 修正 | 共有の母体の `rules/`、工程4 の seed の CRS にだけ SR-001-002・SP-001-002.001 があること、ハーベストで作り直したときの注意、同伴コピーの範囲の記述の直し（3.6） |
| `README.md` | 修正 | 140行の校正の記録は書き換えず、工程4 のゴールデンが今は無いことと作り直す手順への注記を足す（3.6） |
| `test-fixtures/golden/phase04-single.json`・`phase04-single-quick.json` | 追加 | ユーザーが `--update-golden` で作る（3.7）。Claude は書かない |

---

## 3. 変更内容

### 3.1. 複雑なロジックのモジュール `multi/svc-a/rules/batch.py`

**変更前:** なし（`multi/svc-a/` には `src/` しか無い）

**変更後（新しいファイル）:**
```python
def check_batch(values, mode):
    results = []
    for v in values:
        if v is None:
            if mode == "strict":
                return None
            continue
        if mode == "strict":
            if v < 0 or v > 100:
                results.append(("ng", v))
            else:
                results.append(("ok", v))
        else:
            if v < 0:
                results.append(("low", v))
            elif v > 100:
                results.append(("high", v))
            else:
                results.append(("ok", v))
    return results
```

**理由:**
- ループの中で分岐が入れ子になり、`mode` と値の組み合わせで処理が変わる。`module-documentation.md`「### Section 4（モジュール内ダイアグラム）の生成範囲」の
  例（「分岐・ループが入れ子になる、状態や条件の組み合わせで処理が変わる等」）に当たる。
- `src` と並ぶ `rules/` に置き、`src` と別のモジュールになるようにする（1.1）。
- 標準ライブラリも使わない、どのドメインにも読める値の範囲の判定にする。
- 共有の母体に置く（人の判断。7.）。実際の母体には CR が触らないコードもあるので、工程5 以降の seed の CRS が `rules/` を対象にしていなくても、意味の上では食い違わない。

### 3.2. `seeds/phase04-single/xddp.config.md`

**変更前（「## 1. スペックアウト設定」）:**
````
> スモークは無人実行のため、波紋調査前のシード確認（Step A-Seed）で人の確定を待たない。

```
SPECOUT_SEED_GATE: false
```
````

**変更後:** 上のブロックの後に、別のコードブロックとして足す:
````
```
SPECOUT_DIAGRAM_LEVEL: standard
```
````
`REPOS:` は変えない。phase04-single-quick も同じ。

冒頭の説明（引用ブロック）は、このプランの後も事実と合うように次の2か所だけ直す:

| 対象 | 変更前 | 変更後 |
|---|---|---|
| phase04-single・phase04-single-quick | `ただし変更対象ファイルは \`src/mod_a2.py\` とし、` | `ただし変更対象ファイルは \`src/mod_a2.py\`（工程4 の seed では PAD の検査のため \`rules/batch.py\` も）とし、` |
| phase04-single-quick | `` 手作業フィクスチャ（`--update-golden` によるゴールデン未確定＝`make smoke-full` は `golden_missing` `` ／ `` で止まる。advisory 照合を得るには先に `--update-golden` を実行すること）。`` | `` 手作業フィクスチャ（ゴールデン `test-fixtures/golden/phase04-single-quick.json` が無い間は `make smoke-full` が `golden_missing` `` ／ `` で止まる。advisory 照合を得るには先に `--update-golden` を実行すること）。`` |

2行目は、3.7 でゴールデンを作った後も作る前も事実と合う書き方にする。ほかの quick の seed（02・05・06）の説明は変えない（このプランの対象外）。

**理由:** レベルを明示し、既定値が変わっても検査の前提が崩れないようにする。冒頭の説明は、対象ファイル・ゴールデンの有無について、このプランの後の事実と食い違わないようにする。

### 3.3. CRS・REQ・ANA に `check_batch` の要求を足す

`check_batch` の変更は `validate()` の範囲検証とは別の振る舞いなので、既存の SR-001-001（`validate()` 呼び出し時）の下ではなく、
同じ UR-001（入力値の範囲検証）の下に SR を1つ足し、その下に SP を置く。phase04-single-quick にも同じ文を入れる。

#### 3.3.1. CRS（`CRS-CR-2026-970.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| §1 の「対象モジュール」 | `mod_a2` | `mod_a2`、`rules`（`batch`） |
| UR-001 の「説明」 | `` `validate(value)` で値が許容範囲内かを検証する。`` | `` `validate(value)` と一括の検査 `check_batch(values, mode)` で、値が許容範囲内かを検証する。`` |
| SR-001-001 の SP の後（`---` の前） | なし | 下の SR-001-002 のブロック |
| §3.1 の TM | SP-001-001.001 の行だけ | 次の行を足す: `\| CR-2026-970-UR-001 \| CR-2026-970-SR-001-002 \| CR-2026-970-SP-001-002.001 \| \| \| \|` |
| §4 の影響範囲 | `src/mod_a2.py` の行だけ | 次の行を足す: `\| svc-a \| rules/batch.py \| 変更 \|` |
| §7 の変更履歴 | 1.0 の行だけ | 足さない（seed は工程3 の出口の状態を表すので、初版のまま `check_batch` を含めて書いた形にする） |

足す SR・SP（形式は既存の SR-001-001 と同じ）:
```
###### CR-2026-970-SR-001-002 一括の検査で範囲外の値を扱う

- **ステータス：** 確定
- **理由：** `strict` の一括の検査で、範囲外の値の後の値まで処理しないため
- **説明：** `check_batch()` 呼び出し時に、`mode` に応じて範囲外の値を扱う。

**＜一括の範囲チェック＞**

- **CR-2026-970-SP-001-002.001**: `strict` で範囲外の値があれば検査を打ち切る
  - **ステータス：** 確定
  - **Before：** `rules/batch.py` の `check_batch()` は、`strict` で 0〜100 の範囲外の値を `("ng", 値)` として結果に入れ、次の値の検査を続ける
  - **After：** `strict` で 0〜100 の範囲外の値があれば、その時点で `None` を返す（`None` の値があったときと同じ扱い）。`strict` 以外の判定（`low`・`high`・`ok`）は今の動作を保つ
  - **備考：** （なし）
```

#### 3.3.2. REQ（`REQ-CR-2026-970.md`）

| 箇所 | 変更後に足す文 |
|---|---|
| `### 1.1 背景` の段落の後 | `` また `rules/batch.py` の `check_batch(values, mode)` は、`strict` でも範囲外の値を結果に入れて検査を続けるため、範囲外の値の後の値まで処理される。`` |
| `## 3. 要求・要望` の `### 機能要求` の一覧の末尾 | `` - `check_batch(values, mode)` は、`mode` が `strict` のとき、0〜100 の範囲外の値があればその時点で `None` を返すこと。`strict` 以外の判定は今の動作を保つこと。`` |
| `### 4.2 結合テスト` の文の後 | `` `check_batch` を `strict` で呼び出す経路で、範囲外の値の後の値が処理されないことを確認する。`` |
| `## 5. 既知の影響部位（任意）` の一覧の末尾 | `` - `svc-a/rules/batch.py` の `check_batch` 関数`` |

1.2 目的・タイトルは変えない（「入力値バリデーション」に含まれる）。

#### 3.3.3. ANA（`ANA-CR-2026-970.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 1.1 要求一覧 | 001 の行だけ | 次の行を足す: `` \| 002 \| `check_batch(values, mode)` は `strict` で範囲外の値があればその時点で `None` を返す \| 必須 \| `` |
| 1.2 要求間の関係 | `単一要求のため依存関係はなし。` | `001 と 002 はどちらも 0〜100 の範囲を使うが、対象の関数が別で、依存関係はなし。` |
| 2. 要求レベル分類 | 要求-001 のブロックだけ | 要求-001 のブロックの後に、下の要求-002 のブロックを足す |
| 5. 実現可能性 の UR-001 の行の理由 | `` 既存 `validate()` スタブへの範囲判定の追加のみで対応可能。`` | `` 既存 `validate()` スタブへの範囲判定の追加と、`check_batch()` の `strict` の分岐の変更で対応可能。`` |
| 6. 指針 | 62行の1文 | 文の後に足す: `` 同じ UR-001 の配下に CR-2026-970-SR-001-002（一括の検査で範囲外の値を扱う）、その配下に CR-2026-970-SP-001-002.001（`strict` で範囲外の値があれば検査を打ち切る）を定義する。対象は `svc-a/rules/batch.py` の `check_batch` 関数。`` |

足す要求-002 のブロック（形式は要求-001 と同じ）:
```
#### 要求-002（要求書）

- **原文：** `check_batch(values, mode)` は、`mode` が `strict` のとき、0〜100 の範囲外の値があればその時点で `None` を返すこと。`strict` 以外の判定は今の動作を保つこと。
- **分類：** SR（システム要求）＋ SP（仕様）に分解し、UR-001 の配下に置く
- **分類根拠：** 範囲検証というゴールは要求-001 と同じ（UR-001）。「`check_batch()` 呼び出し時に範囲外の値を扱う」という条件＋動作（SR）と、「`strict` で範囲外なら `None` を返す」という具体値（SP）が混在するため分解する。
- **CRS表現案：** SR「`check_batch()` 呼び出し時に、`mode` に応じて範囲外の値を扱う」／ SP「`strict` で範囲外の値があれば、その時点で `None` を返す」
- **理由（CRS用）：** `strict` の一括の検査で、範囲外の値の後の値まで処理しないため。
- **ステータス：** 確定
```

§3 の曖昧性の表・§4 の見落としは変えない（境界の扱いは要求-001 と同じ解釈A）。

**理由:** 下調べはシード候補の定義を含むモジュールを資料にする（`xddp-specout-prelim-agent.md`）。`rules` も変更の対象にしないと、PAD を作る側のモジュールが資料にならない。
§1・§4 の影響範囲まで `rules/batch.py` を挙げ、CRS が自分の中で食い違わないようにする（食い違った入力の上でゴールデンを書き出すと、直したときにトークンを使って作り直すことになる）。
SR を分けるのは、`validate()` 呼び出し時という SR-001-001 の条件の下に `check_batch` の SP を置くと、SR と SP の意味が合わないため。

### 3.4. `tools/harness/smoke_full.py`

足すもの（約束事。関数の中の細部は実装のときにテストで決める）:

1. **期待の表** `PAD_EXPECT`: seed 名 → {repo → {モジュールディレクトリ → `"作る"` / `"対象外"`}}。
   - `phase04-single`・`phase04-single-quick`: `svc-a` の `rules` → `"作る"`、`src` → `"対象外"`。
   - 表に無い seed では何もしない。
2. **検査** `check_pad_expectations(seed_name, ws, cfg) -> list[str]`（advisory の文の一覧を返す。例外は出さない）:
   - 台帳 `{XDDP_DIR}/CR-*/04_specout/{repo}/work/documented-files.md` から、モジュールディレクトリ → モジュール名を読む。
   - `04_specout/{repo}/` か台帳のファイルが無ければ「PAD の検査をしない: 台帳が無い: {repo}」と repo ごとに1行返し、その repo の残りの検査はしない
     （工程4 が途中で止まった実行や、`04_specout/` を作らない既存のテストでも例外にしない）。
   - 期待のモジュールディレクトリが台帳に無ければ「資料にされていない」と1行返す。
   - PAD の節を探す: `modules/` があれば `modules/{モジュール名}-spo.md` の `### 4.4 PAD`、無ければ `SPO-{CR}.md` の `## 2.X. {モジュール名}` の下の `#### 2.X.8.4 PAD`。
     見つからなければ「PAD の節が無い」と1行返す。
   - 節の本文（次の同じか上の階層の見出しまで）から、引用（`>` で始まる行）と空行を除き、次の順に判定する:
     1. コードブロックがあり、その中の空でない行に `{…}` のプレースホルダー（`{` と `}` で囲まれた文字列）を含まない行が1つでもある → `"作る"`
     2. コードブロックがあり、その中の空でない行がすべてプレースホルダーを含む → `"未記入"`（テンプレートのまま）
     3. コードブロックが無く、「対象外」を含む行がある → `"対象外"`（理由を別の行に書いていてもよい）
     4. それ以外（本文が空・コードブロックも「対象外」も無い） → `"不明"`
   - 判定が期待と違えば「PAD が期待と違う: {repo}/{モジュールディレクトリ} 期待={…} 実際={…}」と1行返す（`"未記入"`・`"不明"` はどちらの期待とも違う）。
     実際が `"不明"` のときは、原因を見分けられるように、文の末尾に引用・空行を除いた本文の先頭の1行（80文字まで。本文が空なら「（空）」）を添える。
3. **呼び出し:** `run_phase` で、`trace_ids` の戻り値を `result["advisories"]` に入れた直後、`if mode == "update-golden":` の分岐より前に、
   `phase == "04"` かつ `mode != "harvest"` のとき呼び、戻り値を `result["advisories"]` に足す。
   そのため、assert・calibrate のほか、update-golden でゴールデンを書き出す場合と、ID の追跡の strict の違反でゴールデンを書き出さずに戻る場合のどちらでも、PAD の advisory が結果に残る。
   `violations` には入れない（status・終了コード・ゴールデンの書き出しに効かない）。
   `trace_ids` より前で戻る経路（`mode == "update-golden"` で成果物ディレクトリが無いとき、`advisories` を空にして戻る）では呼ばない。
   この経路は今の `run_phase` のままにし、`check_pad_expectations` の呼び出しをその前に動かさない（`test_update_golden_missing_artifact_dir_does_not_write` が `advisories == []` を見るため）。

**理由:** 「複雑かどうか」は LLM の判断で、同じ入力でもぶれうる。失敗にすると偽の赤が出るので advisory にする（`trace_ids` の (c) の扱いと同じ。`test-fixtures/golden/README.md`）。
update-golden の分岐より前で呼ぶのは、3.7 でゴールデンを作り直すときに funcmap の strict の違反で書き出しが止まった場合も、`rules` が資料にされたか・PAD がどう書かれたかが結果に残り、原因を調べやすくするため（4. のデグレードリスク）。
モジュール名は LLM が決めるので、照合はモジュールディレクトリで行う。

### 3.5. `tools/harness/tests/test_smoke_full.py`

`check_pad_expectations` の unittest を足す（一時ディレクトリに台帳と SPO を置く。0トークン）:
- 統合パス・分割パスの両方で、期待どおりなら空。
- `"作る"` の期待で本文が「対象外」だけ／`"対象外"` の期待でコードブロックがある、のときに advisory が1行。
- 「対象外」の行の後に理由の行がある本文は `"対象外"` と判定される（`"対象外"` の期待で空）。
- コードブロックがテンプレートのプレースホルダー（`{PADをテキスト・インデント形式で記述}` 等）だけのとき、`"作る"` の期待で「実際=未記入」の advisory が1行。
- 本文が空のとき「実際=不明」の advisory が1行（末尾に「（空）」）。コードブロックが無く「対象外」も無い本文のとき「実際=不明」の advisory が1行（末尾に本文の先頭の1行）。
- 台帳に期待のモジュールディレクトリが無いとき・PAD の節が無いときに advisory が1行。
- `04_specout/` が無いとき・台帳のファイルが無いときに、例外を出さず「台帳が無い」の advisory が1行。
- `PAD_EXPECT` に無い seed では空。
- `run_phase` の呼び出しの位置（3.4 の 3.）: seed 名 `phase04-single` で、台帳と SPO を置き、funcmap に SP が無い（strict の違反になる）成果物で update-golden を実行したとき、status が violations でゴールデンを書き出さず、かつ `advisories` に PAD の行が入る。

### 3.6. ドキュメント

- `seeds/README.md`: 次を書く。
  - 共有の母体に `rules/batch.py` があり、PAD の検査（`PAD_EXPECT`）の「作る」側のモジュールであること。
  - phase04-single(-quick) の CRS・REQ・ANA にだけ SR-001-002・SP-001-002.001（`check_batch`）があり、工程5 以降の single の seed（SP-001-001.001 だけ）とはつながらないこと。
    理由: smoke は工程ごとに seed から起動し、工程どうしのつながりを見ないので、工程5 以降の seed とゴールデンを作り直す量（トークン）に見合わない（人の判断。7.）。
  - 工程4 の seed は手で直してある。連鎖のハーベスト（`--all --harvest`）で seed を作り直したら、3.3 の追加をやり直すこと（やり直さないと `PAD_EXPECT` の「作る」側が毎回「資料にされていない」になる）。
  - 「## `--phase` 解決とステージ後レイアウト（母体解決規則）」の図の「multi/svc-a・multi/svc-b の src/ を同伴コピー」を、`svc-*` を丸ごと写す今の動作（`_copy_multi_motherbase`）に合わせて「multi/svc-* を丸ごと同伴コピー」に直す（`rules/` も写ることが読み取れるように）。
- `README.md` 140行: 校正（B→C→D）の記録なので「C。02〜11 の9件」は書き換えない。段落の末尾に次の注記を足す:
  `（工程4 のゴールデン \`phase04-single.json\` は 2026-10-26 のコミット 7059395 で消え、今は無い。PLAN-20261213-smoke-pad-check の 3.7 の手順でユーザーが作り直す。）`
  3.7 の後にこの注記を消すかどうかはユーザーが決める。

### 3.7. ゴールデンの作り直し（ユーザーが行う）

```
python3 tools/harness/smoke_full.py --phase 04 --update-golden
python3 tools/harness/smoke_full.py --phase 04 --profile quick --update-golden
```
その後に `make smoke-full PHASE=04`・`make smoke-full PHASE=04 PROFILE=quick` を実行し、advisory に PAD の行が無いことを見る。

---

## 4. 影響範囲

- 影響するスキル・コマンド: なし（`ClaudeCode/.claude/` を変えない）。`make smoke-full PHASE=04`（single・quick）の入力と advisory が変わる。
- 影響する seed:
  - 入力（CRS・設定）が変わるのは phase04-single・phase04-single-quick だけ。
  - 共有の母体に `rules/` が増えるので、single の seed 14個すべての母体が変わる。工程5 以降の seed の CRS・成果物は `rules/` を指さない。
    工程7・10・11・close の single の smoke への影響は、手順とスクリプトを読んで次のとおり確かめた（トークンを使っていない）:
    - 工程7・10: 母体の未追跡ファイルを消す `xddp_vcs.py revert --untracked` は、工程7 の静的検証NG（設計の誤り）・工程10 のテストNG（設計への影響あり）のときに人へ示すコマンドで、AI は実行しない（`xddp-07-code/SKILL.md` の「変更を破棄する場合」・`xddp-10-test-run/SKILL.md` の「修正を取り消す場合」の引用ブロック）。
    - 工程11: `spec_version_delta.py sources` が母体のファイルを列挙するのは、latest-specs に記録済みのモジュールが母体から消えていないかを見るためだけ（`sources` の「母体から消えたモジュール」）。記録の無い `rules/` は対象にならない。
    - close: 母体には `xddp_vcs.py status` を使うだけ。
    工程10 でテストランナーが母体全体のテストを探す場合も、`rules/` にテストは無い。
  - multi の seed 8個は母体を中に持つので変わらない。
  - 手で確かめる `multi/CR-2026-960`（`/xddp-feedback` 等）の母体にも `rules/` が増える。成果物は `rules/` を指さない。
- 工程をまたいだつながり: 工程4 の seed の CRS・REQ・ANA にだけ SR-001-002・SP-001-002.001 があり、工程5 以降の single の seed とはつながらない。seeds/README.md に書いて残す（3.6）。
- `make test`: 3.5 のテストが増える。seed 名 `phase04-single` で `run_phase` を呼ぶ既存のテスト（`test_smoke_full.py` の `test_assert_strict_violation_and_advisory`・`test_assert_missing_artifact_dir`・`test_update_golden_*` 等）では「台帳が無い」の advisory が1行増える。
  これらのテストは advisories を `any(...)`・`assertIn`・`assertTrue` で見ていて件数を比べないので、落ちない（2026-12-16 に読んで確かめた）。`04_specout/` が無い場合は例外を出さない約束（3.4）なので、`test_assert_missing_artifact_dir` も落ちない。
  例外は `test_update_golden_missing_artifact_dir_does_not_write`（`phase04-single` を含み、`assertEqual(r["advisories"], [])` で比べる）。`run_phase` はこの場合 `trace_ids` より前で戻り、3.4 の 3. の約束でそこでは PAD の検査を呼ばないので、落ちない。
- 後方互換性: 考えない（CLAUDE.md）。
- デグレードリスク:
  - phase04-single の資料にするファイルが2つになり、§3（モジュール間シーケンス図）が必須と判定されうる（親ディレクトリが2種類）。工程4 の smoke のトークンが増える。どのくらいかは測っていない。
  - 判定がぶれると advisory が出る。advisory は失敗にしないので、smoke の結果は変わらない。
  - 下調べが `check_batch` をシード候補に挙げなければ、`rules` は資料にならず「資料にされていない」の advisory になる。
  - 工程4 では funcmap の「機能ID」列の SP を strict に照合する（`smoke_full.py` の `PHASE_ID_TRACE["04"]`）。SP-001-002.001 が funcmap に無ければ違反（status が violations・終了コードが非0）になり、
    `--update-golden` もゴールデンを書き出さない。PAD の検査と違い advisory ではない。そうなったら、下調べ・資料化が `check_batch` を拾えていないので、3.7 で原因を見てから作り直す。
  - 工程4 は `CRS_LINT_PHASES` に入っており、seed の CRS の lint の error は smoke の違反になる。5. のトークンを使わない確認で、実装のときに防ぐ。

---

## 5. 確認項目

- [x] `make test` が緑（3.5 を含む）
- [x] 直した seed の CRS 2つ（phase04-single・phase04-single-quick）に `artifact_lint.py --doc-type CRS` をかけ、error が無いこと（warning が出たら内容を見る）
- [x] 足した SP-001-002.001 が、工程4 の strict の期待を求める `smoke_full.py` の `_expected_strict_sps("04", …)`（中で `artifact_lint._parse_crs` を使う）の戻り値に入ること（一時スクリプトで確かめる。入らないと strict の照合から外れる）
- [x] phase04-single と phase04-single-quick の差分（`diff -r`）が、変更前からあった差分（`xddp.config.md` の quick 版の説明・`CR_PROFILE`、`progress.md`）だけであること
- [x] 差分が 2. の表のファイルだけであることを `git status` で確かめる（`multi/svc-a` では `rules/batch.py` の追加だけ）
- [ ] ユーザー: 3.7 のゴールデンの作り直しと smoke の実行。advisory に PAD の行が無いこと
- [ ] ユーザー（任意）: 次に工程7・10・11 の single の smoke を動かしたとき、`rules/` に関わる違反・advisory が出ていないことを見る（4. で手順を読んで影響が無いことは確かめてある）
- [x] 特定ドメインへの偏りが無いか（3.1 のサンプルのコード・3.3 の文）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261213-smoke-pad-check-review.md](review/PLAN-20261213-smoke-pad-check-review.md)（`/xddp-plan-review` で実施中。結果はレビューファイルの Section 1 を見る）

---

## 7. 未決事項（人が決める）

未決事項は無い。

**決めたこと（2026-12-13・人）:**
- 母体の置き場所は案A（共有の `multi/svc-a` に `rules/batch.py` を足す）。本質的な対処は seed の作り（同じ CR を同じ母体の上で工程ごとに切り取る）を保つほうだから。
  seed の中に母体を持たせる案B は採らない。
- `check_batch` の SP（SP-001-002.001。レビューの指摘で SR を分け、ID を SP-001-001.002 から変えた）を足すのは工程4 の seed（single・quick）だけ。工程5〜close の single の seed には足さない（トークン: 足すと seed の成果物を手で書き、
  工程5・6・7・9・10・11 のゴールデンを作り直し、その後もそれらの smoke が毎回多く使う）。つながらないことは seeds/README.md に書いて残す。
- PAD の検査は single と single-quick だけで行う（PAD の規則はモジュールごとで、リポジトリの数の条件が無い）。quick は `brief` でも `standard` の PAD が作られることを見るために残す。
- 工程4 のゴールデン（single・quick）を作り直す（3.7）。

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2026-12-16 |
| 備考 | 2026-12-16 実装。`make test` 緑（refcheck の warning 2件は `invoke-reviewer.md` の既存のもので、このプランは触れていない）。CRS の lint は error 0・warning 1（既存の SP-001-001.001 の L10「〜しない」。足した SP ではない）。`_expected_strict_sps("04", …)` は両 seed で SP-001-001.001・SP-001-002.001 を返す。phase04-single と quick の差分は `xddp.config.md`・`progress.md` だけ。2026-12-17 追補: 初回の smoke で台帳のモジュールディレクトリが `src/`・`rules/`（末尾 `/`）と書かれ「資料にされていない」と誤判定したため、照合の前に末尾の `/`・先頭の `./`・バッククォートを除くようにした（`_norm_mod_dir`。テスト1件追加。specout のスクリプトも末尾の `/` を除いて読む）。 |
