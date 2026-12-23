# PLAN-20261223-specout-lint-f2f4-and-sp-id-format

作成日: 2026-12-23  
ステータス: **実装完了**（2026-12-23。D1〜D3 は推奨案〔D1 (c)・D2 (c)・D3 (b)〕で承認。`make test` 緑。smoke-full は未実施）

---

## 1. 背景・目的

fullrun-20261220（CR-2026-910）の工程4a（`/xddp-04-specout`）で、両 repo（device-svc・notify-svc）の SPO レビュー（1 回目）が「要修正」になった。
そのうちツール側の不具合と判断できる 2 件を扱う。

- **A. SP 番号の誤り**: 存在しない `SP-002.010`・`SP-003.010`・`SP-003.020`（節番号 `001` が欠ける）が成果物に出る。
- **B. lint F2・F4 の誤検出**: `lint.json` の `spo.issues` に F2・F4 が出る。手で直しても `/xddp-04-specout` の再実行で funcmap・§5.1 が上書きされ、直したものが消える（funcmap・§5.1 のヘッダ注記）。

事実確認の範囲: 下記の調査結果は 2026-12-23 に Read・grep で確認したもの。確認していないものは「未確認」と書く。

### 1.1 調査結果 A（SP 番号）

| 事実 | 根拠 |
|---|---|
| CRS の正しい SP-ID は `CR-2026-910-SP-001-002.010` 等 | `xddp/CR-2026-910/03_change-requirements/CRS-CR-2026-910.md:115,131,138` |
| 短縮形が下調べ索引にあったと、作業中の成果物が記録している | `04_specout/notify-svc/work/seed-candidates.md:17-20`（「SP 番号は下調べ索引の表記（SP-002.010・SP-003.010）から CRS の ID に修正した」） |
| 短縮形 `SP-002.010` 等は notify-svc の SPO のバックアップ版に残る | `notify-svc/work/spo-backup/SPO-CR-2026-910-20261223211510.md`（L116・L178 付近） |
| 現行の prelim-index・SPO・hypotheses に `SP-002.010` 形式は無い | grep で確認。残るのは backup・discovery-log・seed-candidates の注記・review・observation-memo:25 |
| 一方、現行 SPO は**実在する ID の CR 無し短縮形**（`SP-001-002.010` 等）を多数使う | notify-svc `SPO-CR-2026-910.md` L89・102・115・215・401・463・509・512（grep で確認）。CRS の変更履歴（`CRS-CR-2026-910.md:267-269`）も同じ |
| prelim agent の指示は、根拠（CRS）の書式を「SP の ID 等」としか定めない | `agents/xddp-specout-prelim-agent.md:218` |
| 下調べ索引テンプレートに書式の規定が無い | `skills/xddp-04-specout/templates/04_specout-prelim-index-template.md` |
| SPO・hypotheses・prelim-index の SP-ID を CRS と突き合わせる機械検査が無い | `artifact_lint.py` の `crs_ids()`（L770〜）は CRS 側にだけ使われる |
| funcmap は形式 B のフル ID と規定済みで、F1 が検査するため崩れていない | `04_specout-funcmap-template.md:25`、`artifact_lint.py` F1 |

**不具合の実体**は「CR プレフィクスの省略」ではなく「**CRS に存在しない ID を書いたこと**」（`SP-002.010` は `SP-001-002.010` の `001` が欠けた形）。省略形でも CRS の ID に解決できるものは、トレーサビリティが切れていない。

**限界:** 「短縮形が下調べ索引にあった」ことの根拠は seed-candidates の注記と backup に頼る（現行の prelim-index は短縮形を含まない）。誰がどう直したかは確認していない。agent への規定は LLM の出力に依存するため、実効的な防止策は機械検査（S7）である。

### 1.2 調査結果 B（F2・F4）

lint の F2・F4 は、funcmap の「クラス／関数名」列（`_spo_strip_code` が囲みのバッククォートを除くだけ）を、counts のキー（素の名前）と §5.1 の「識別子」列（素の関数名）に**完全一致**で照合する（`artifact_lint.py:923-989`）。
funcmap の名前列の書式に規定が無い（`04_specout-funcmap-template.md:34` は列見出しのみ）ため、次の 3 パターンで不一致になる。

| # | パターン | 例（実データ） | 起きる誤検出 |
|---|---|---|---|
| P1 | 修飾名 `Class.method` と素の名前 | device-svc funcmap `AlertDispatcher.raise_alert`（5）／counts・§5.1 は `raise_alert`。`AlertEvent.to_payload`・`SensorReader.check_threshold`・`ManualAlertService.raise_manual`・`PowerMonitor.check_battery`・`FirmwareUpdater.update`。notify-svc は `EventConsumer.handle`（§5.1 は `handle`） | F2＋F4 |
| P2 | 種別の注記つき名前 | notify-svc `AlertEvent（データ型）`・`InvalidEventError（例外クラス）`・`EventConsumer（クラス）`・`AuditLogger（クラス）`（counts は `AlertEvent` 等） | F2＋F4 |
| P3 | 型・クラス・定数のシードは §5.1 に `（関数の外）` 行（ファイル単位で 1 行）としてしか載らない | device-svc `AlertEvent`（counts=2）、notify-svc の P2 の 4 件。count が有り種別が `—` の行は免除されない（`artifact_lint.py:975-986`） | F4 |

F2 の内訳（`lint.json` と照合済み）:
- notify-svc 4 件は全て P2（実値 1・2・1・1）。
- device-svc 6 件は全て P1（`to_payload` 2、`raise_alert` 5×2 行、`check_threshold`・`raise_manual`・`check_battery` 各 1）。`FirmwareUpdater.update` は `—` のため F2 に出ず F4 だけに出る。ただし device-svc の件数（F2 6・F4 8）は `lint.json` で確認済み（プラン作成者・レビュアーとも）。
- `EventConsumer.handle` 等の `—`（未測定）行は、F2 を正しく通っている。

P3 の事実（D2 の設計根拠。レビュー #1 で訂正）:
- §5.1 の `（関数の外）` 行は**ファイル単位で 1 行**にまとまり、派生元 `seed(X)` は 1 つしか残らない。
- notify-svc `SPO-CR-2026-910.md` L378-382 には `seed(InvalidEventError)`・`seed(parse_alert_event)`・`seed(AuditLogger)` だけがあり、`seed(AlertEvent)`・`seed(EventConsumer)` は**無い**。device-svc には `seed(AlertEvent)`（L384）・`seed(FirmwareUpdater)`（L391）がある。
- したがって「`seed(X)` が §5.1 にあること」は根拠にできない。一方、**counts に行がある**（第0波で発見済み）ことと、**同じファイルの `（関数の外）` 行が §5.1 にある**ことは、4 件（notify-svc）と `AlertEvent`（device-svc）の全てで成り立つ（§5.1・counts を読んで確認）。

### 1.3 原因

1. （規定の欠落）funcmap の名前列の書式規定が無く、lint も表記揺れを正規化しない（P1・P2）。
2. （設計の不整合）§5.1 は discovery-log から作るため、型・クラス・定数を識別子として載せられないが、F4 は載ることを要求している（P3）。
3. （検査の欠落）SPO・hypotheses・prelim-index の SP-ID を CRS と照合する検査が無い（A）。

### 1.4 設計判断（人の決定が必要。D2・D3 はレビュー #1・#2 で改訂）

| # | 論点 | 案 | 推奨 |
|---|---|---|---|
| D1 | funcmap 名前列の書式 | (a) 素の名前だけ／(b) `Class.method` も許し lint が正規化／(c) lint は a・b と種別注記つきも受け入れ、agent には 1 つの書式を規定 | **(c)**。agent に示す書式は「関数・メソッドは `Class.method`、型・クラス・定数は素の名前。種別の注記は備考列」。列名が `クラス／関数名` なので素直 |
| D2（改訂） | 型・クラス・定数の F4 | (a) `seed(X)` を根拠にする（**却下**: notify-svc の 2 件が残る）／(b) `assemble-spo` が `（関数の外）` 行に派生元を全て併記する（`specout_bfs.py` と下流の変更が要る）／(c) **counts の行＋同じファイルの `（関数の外）` 行を根拠にし、funcmap の種別が `—` のとき §5.1 に識別子の行が無くてよい** | **(c)**。lint だけで閉じる。「第0波で発見済み」と「そのファイルが §5.1 に載る」を保証でき、`specout_bfs.py` を変えない |
| D3（改訂） | SP-ID の検査基準 | (a) CR プレフィクスの無い SP-ID を error（**却下**: 実在する短縮形を大量に落とす）／(b) **CRS の ID に解決できない SP-ID を error**。CR 省略形は、末尾が CRS の ID と一致すれば許す（1 つの CRS の中では CR の部分が共通なので、末尾は一意に決まる）／(c) 省略形も禁止（別の人の判断。既存成果物への影響: notify-svc SPO だけで 8 行以上） | **(b)**。不具合の実体（存在しない ID）を検出し、正しい成果物を落とさない。(c) は今回扱わない |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | F2・F4 の名前照合の正規化（D1）、F4 の型・クラス免除（D2）、S7 の追加（D3）、冒頭説明・docstring の更新 |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 修正 | 4.2 のテストを追加 |
| `ClaudeCode/.claude/agents/xddp-specout-prelim-agent.md` | 修正 | L218 付近に SP-ID の書式を規定 |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-prelim-index-template.md` | 修正 | 根拠（CRS）列の書式注記 |
| `ClaudeCode/.claude/agents/xddp-specout-document-agent.md` | 修正 | SPO・funcmap の SP-ID と名前列の書式を規定（「funcmap（…）」の段落、L124 付近）。CRS に無い SP の ID を作らない規定を含む |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-funcmap-template.md` | 修正 | 名前列の書式注記（表の直前の注記群のうち、「**機能ID列には CR プレフィクス付きフル SP-ID…**」の注記の次の行） |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | L132 の `S1〜S6` の記述に S7 を加える（`LINT_RESULTS` の契約） |
| `README.md` | 修正 | lint の検査項目の記述に S7 を加える（該当行は実装時に grep で特定） |
| `docs/adr/ADR-0052-specout-lint-name-matching-and-sp-id-check.md` | 追加 | D1〜D3 の決定の記録（最新は ADR-0051） |
| `docs/adr/README.md` | 修正 | ADR 一覧（L62 の ADR-0051 の次）に ADR-0052 の行を追加 |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-hypotheses-template.md` | 修正 | L8 の「由来の書き方の例」の SP-ID を、SP-ID の形に見えない書き方にする（3.3） |

`docs/adr/ADR-0020-specout-doc-digest-and-review.md` は変更しない（L54 は `F1〜F4・S1〜S5` で、過去の決定の記録であり検査項目の一覧ではない）。

`specout_bfs.py` は変更しない（D2 を (c) にしたため）。

---

## 3. 変更内容

### 3.1. `artifact_lint.py` — 名前の照合候補（D1）

**変更前**（`artifact_lint.py:923-946` の F2 の要点。`name` は L930）:
```python
name = _spo_strip_code(cell(r, c_name))
...
if name in counts:
    if not cm or int(cm.group(1)) != counts[name]:
        add("F2", "error", ...)
elif _spo_unmeasured(val):
    continue
elif not SPO_NEW_COUNT_RE.match(val):
    add("F2", "error", ...)
```

**変更後:**
```python
def _spo_plain_name(raw: str) -> str:
    """funcmap 名前列から、囲みのバッククォートと末尾の注記（（データ型）等）を除いた名前。"""
    base = _spo_strip_code(raw)
    return re.sub(r"\s*[（(][^）)]*[）)]\s*$", "", base).strip()

def _spo_symbol_keys(raw: str) -> list:
    """funcmap 名前列 → 照合候補（優先順）。完全一致を先、次に注記を除いた名前、最後に素の名前。
    要素数は 1〜3（重複は除く）。位置で意味を取らないこと（plain が必要なら _spo_plain_name を使う）。"""
    base = _spo_strip_code(raw)
    plain = _spo_plain_name(raw)
    keys = [base, plain]
    parts = [p for p in re.split(r"::|\.", plain) if p]               # Class.method / Class::method
    if len(parts) > 1:
        keys.append(parts[-1])
    return list(dict.fromkeys(k for k in keys if k))

def _spo_lookup(keys: list, mapping: dict):
    """候補を優先順に引き、最初に当たったキーを返す（無ければ None）。"""
    return next((k for k in keys if k in mapping), None)

# F2:
keys = _spo_symbol_keys(cell(r, c_name))
ckey = _spo_lookup(keys, counts)
if ckey is not None:
    if not cm or int(cm.group(1)) != counts[ckey]:
        add("F2", "error", f"... 機械算出値 {counts[ckey]} と一致しません（{ckey}）", ident)
elif _spo_unmeasured(val): continue
elif not SPO_NEW_COUNT_RE.match(val): add("F2", "error", ...)
```

F4 の呼び出し側（L965-989）:
```python
keys = _spo_symbol_keys(cell(r, c_name))
fpath = _spo_strip_code(cell(r, c_path))        # 既存の L977 の式と同じ
kinds = next((by_key[(fpath, k)] for k in keys if (fpath, k) in by_key), None) \
        or next((by_name[k] for k in keys if k in by_name), None)
ckey = _spo_lookup(keys, counts)
# 免除1（L980-981）: counts に行が無く両列 `—` → `ckey is None and ...`
# 免除2（L984-985）: counts の値が 0 → `ckey is not None and counts[ckey] == 0 and ...`
```

**理由:** P1・P2 の解消。完全一致を先に試し、無いときだけ素の名前へ落とす（別クラスの同名メソッドとの取り違えを減らす）。
**既知の限界:** 同名メソッドが複数クラスにあると、素の名前の候補は複数行に当たり得る。F4 は従来の `by_name` と同じく「いずれかの行の種別と一致」で通す。

### 3.2. `artifact_lint.py` — F4 の型・クラス・定数（D2 の (c)）

**変更前**（L975-989）: `kinds` が空で、免除1・免除2のどちらでもなければ F4 error。

**変更後**（免除3を追加）:
```python
# 免除3: 型・クラス・定数のシード。第0波で発見済み（counts に行があり値が 1 以上）で、
#        funcmap の種別が `—`、かつ同じファイルの `（関数の外）` 行が §5.1 にある。
if (counts_path.exists() and ckey is not None and counts[ckey] > 0
        and not re.search(r"::|\.", _spo_plain_name(cell(r, c_name)))   # Class.method・Class::method は免除しない
        and _spo_unmeasured(cell(r, c_kind))
        and (fpath, "（関数の外）") in by_key):
    continue
```
funcmap の種別が `変更必要` 等のとき、名前に `.`・`::` を含む（メソッド）ときは免除しない（従来どおり F4。§5.1 の書き漏れを見逃さないため）。
**実装上の注意（既存コードとの接続）:** 既存の F4 は `name`（L973）を skip 判定（`name in ("", "（未実装）")`、L975）とエラーメッセージ（L987・989）に使う。`name` は `_spo_strip_code(cell(r, c_name))` のまま残し、照合にだけ `keys`・`ckey` を使う。
**既知の限界:** 素の名前の関数（`parse_alert_event` 等）で、counts≥1・種別 `—`・同ファイルに `（関数の外）` 行があり §5.1 に行が無い場合は通る。型・クラス・定数と素の関数名を、funcmap の列だけでは区別できないため。また、名前空間・パッケージで修飾した型の名前（`ns::Type`・`pkg.Type` 等）は、メソッドと区別できないため免除しない（3.4 の規定では型・クラス・定数は素の名前で書くので、規定どおりなら起きない）。
**理由:** P3。§5.1 が関数単位の表である制約を変えずに、funcmap の「§5.1 未記録（`—`）」を正しい状態として許す。既存テスト `test_nonzero_count_without_51_row_is_f4`（`test_artifact_lint.py:1323`）は、`（関数の外）` 行を持たないため、従来どおり F4 error のまま。
**実データでの当たり:** notify-svc の `AlertEvent`（alert_event.py）・`InvalidEventError`（同）・`EventConsumer`（event_consumer.py）・`AuditLogger`（audit_logger.py）は、同ファイルに `（関数の外）` 行がある（§5.1 L378-382）。device-svc の `AlertEvent` も（`alert_event.py` の行は SPO L385、派生元 `seed(SCHEMA_VERSION)`。funcmap のファイルパス列 `src/alert_event.py` と一致することを確認済み）。

### 3.3. `artifact_lint.py` — S7（SP-ID の解決検査。D3 の (b)）

**変更前:** SPO 検査は F1〜F4・S1〜S6（`_lint_spo`、L863〜）。

**変更後**（`_lint_spo` 内に閉じる。共有関数 `crs_sp_ids`・`_parse_crs` は変更しない）:
```python
SPO_SPID_RE = re.compile(r"(?<![A-Za-z0-9_])(SP-\d+(?:[-.]\d+)*)(?![0-9])")   # 番号の桁数・段数を仮定しない（CRS_SP_ITEM_RE の `SP-\d\S*` と同じ方針）。境界は ASCII に限る（Python の \w は日本語の文字も含むため）

def _spo_unresolved_sp_ids(text: str, valid_ids: list) -> list:
    """text 中の SP-ID のうち、CRS の ID に解決できないものを返す。
    解決規則: CR プレフィクスの有無にかかわらず、`SP-…` の部分が CRS のフル ID の末尾
    （`-` 区切りで始まる接尾辞、またはフル ID 全体）と一致すること。"""
    bad = []
    for m in SPO_SPID_RE.finditer(text):
        tail = m.group(1)
        if not any(cid == tail or cid.endswith("-" + tail) for cid in valid_ids):
            bad.append(tail)
    return sorted(set(bad))
```
- **対象外の行:** hypotheses・prelim-index は、`>` で始まる行（注記の引用ブロック。テンプレートの注記が生成物にそのまま残る）を検査しない。SPO 本文の `>` 行は検査する（SPO テンプレートの注記に SP-ID の形の例は無く〔grep で確認〕、agent が書く本文を見逃さないため）。
- **番号の形:** `SP-` の後ろの数字と `-`・`.` の並びを、桁数・段数を仮定せずに取り出す（後ろに数字が続く途中では切らない）。前の境界は ASCII の英数字と `_` だけで判定し、`根拠はSP-002.010` のように日本語の直後に空白なしで書かれた ID も取り出す。末尾の `.`（文末の句点代わり）は取り出しに含めない（`(?:[-.]\d+)*` は数字で終わる）。
- **対象ファイル:** ① 渡された SPO 本文、② `path.parent / f"SPO-{CR}-hypotheses.md"`、③ `path.parent / "work" / "prelim-index.md"`。②③ が無ければそのファイルは検査しない（skip。warning は出さない）。
- **cross SPO**（パスに `/cross/`）: S7 は行わず `checks_skipped` に `{"check": "S7", "applicable": False, "reason": "cross/ は repo ごとの SP 参照を持たない"}` を返す。
- **実装位置:** S7 は funcmap の有無に依存しないため、F1〜F4 の `if is_cross: … else: …` ブロックの**外**（S1〜S6 の側）で CRS の ID を取得する（F1 の取得は funcmap ありのブロック内にある）。funcmap が未生成でも S7 は検査する。hypotheses のファイル名に使う CR 部分は、現行コードでは else ブロック内（L890）にしか無い `m = re.match(r"^SPO-(.+)\.md$", path.name)` から取るため、S7 側で同じ式を取り直す（`m` が None なら hypotheses・prelim-index は検査しない）。
- **CRS が見つからない・SP を列挙できない:** F1 と同様に warning（`S7`「CRS が無いため SP-ID の解決を検査不可」）。
- **結果:** 解決できない ID ごとに `add("S7", "error", f"CRS に無い SP-ID「{tail}」（{ファイル名}）。CRS の ID を写し間違えたか、SPO を作った後に CRS の SP が削除・振り直しされた可能性があります")`。
- **範囲表記:** `…SP-001-001.010〜SP-003.020` の後ろの `SP-003.020` は `001` が欠けた形で、解決できず error になる（今回の不具合と同じ形）。`・.020` のように `SP-` を伴わない略記は対象外（検出しない。既知の限界）。
- **CR 番号の一致**（`CR-2026-910-` が当該 CR か）は検査しない（今回の範囲外）。

**hypotheses テンプレートの例の修正**（`04_specout-hypotheses-template.md:8`）:

変更前: `由来の書き方の例（複数は `、` で並べる）: CRS CR-001-SP-001-001.001、ユースケース 運転開始、…`
変更後: `由来の書き方の例（複数は `、` で並べる）: CRS {CRS の SP-ID}、ユースケース 運転開始、…`

既に生成された成果物には旧例が残る（再生成まで）ため、`>` 行の除外と併用する。

**検証（実装時）:** 修正後の notify-svc・device-svc の SPO・hypotheses・prelim-index で S7 が 0 件、`spo-backup/` の旧版で `SP-002.010` 等が検出されることを確認する。`tools/harness`・`test-fixtures` の SPO で S7 が誤検出しないことも確認する（未確認）。

### 3.4. agent・テンプレートの規定文

**`agents/xddp-specout-prelim-agent.md`:218**

変更前:
```
「根拠（CRS）」には対応する CRS の振る舞い（SP の ID 等）を書く。
```
変更後:
```
「根拠（CRS）」には対応する CRS の振る舞いを書く。SP の ID は CRS §2 に書かれた ID をそのまま写す
（例 `{CRS §2 の SP-ID}`）。番号の一部を省いた形や、記憶による書き換えをしない。CRS に無い ID を作らない。
```

**`templates/04_specout-prelim-index-template.md`**（`## シード候補` の表の直前に追記）
```
> 「根拠（CRS）」の SP の ID は、CRS §2 の ID をそのまま写す（例 `{CRS §2 の SP-ID}`）。CRS に無い ID を書かない。
```

**`agents/xddp-specout-document-agent.md`**（「funcmap（…）」の段落、L124 付近の末尾に追記。SPO サマリーの段落にも同文）
```
SPO・funcmap・影響仮説に書く SP の ID は、CRS §2 の ID をそのまま写す。番号の一部を省いた形・記憶による書き換えをしない。
CRS に無い SP を足す必要を書くとき（§7 等）は、SP の ID を作らず、内容で書く（ID は工程4b で CRS に足すときに決まる）。
funcmap の「クラス／関数名」列は、関数・メソッドを `Class.method`（クラスの無い関数は素の名前）、型・クラス・定数を素の名前で書く。
`（データ型）`・`（クラス）` のような種別の注記は名前列に書かず、備考列に書く。
```

**`templates/04_specout-funcmap-template.md`**（表の直前の注記群のうち、「`> **機能ID列には CR プレフィクス付きフル SP-ID（形式 B。…）を記載する**…`」の注記の次の行に追記）
```
> **「クラス／関数名」列の書式:** 関数・メソッドは `Class.method`（クラスの無い関数は素の名前）、型・クラス・定数は素の名前で書く。種別の注記（`（データ型）` 等）は名前列に書かず、備考列に書く。lint（F2・F4）は注記つき・修飾名・素の名前のいずれも照合するが、書式は揃えること。
```

**`agents/xddp-reviewer.md`:132**: `S1〜S6 (SPO §4.1 / … §5.8 presence and fill rules)` の後に `and S7 (SP-IDs that cannot be resolved to a CRS ID)` を追記する（実装時に該当文を読んで書式に合わせる）。

---

## 4. 影響範囲・検証

### 4.1 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`（lint の結果）、`/xddp-review`・`xddp-reviewer`（`LINT_RESULTS` に S7 が増える）
- `/xddp-05-arch`（`arch_sp_funcmap.py`）・`/xddp-06-design`（`chd_sp_coverage.py`）: **影響なし**。両方とも `artifact_lint.crs_sp_ids`・`funcmap_sp_ids` だけを使い、funcmap の名前列を読まない（`arch_sp_funcmap.py` L7・33-34、`chd_sp_coverage.py` L63-66。レビュアーの確認）。S7 は `_lint_spo` 内に閉じ、共有関数は変更しないため波及しない
- 影響する工程: 工程4a。既存の 04_specout 成果物の再検査で、F2・F4 の誤検出が減る
- S7 は SPO を lint にかけた時点の CRS と照らす。工程4b 以降に CRS から SP を削除・振り直した（ADR-0047「廃止は削除」）後で SPO を lint にかける（`/xddp-review` 等）と、SPO・hypotheses に残る旧 ID が S7 error になる。SPO・hypotheses は「## Propagate CRS Changes」の対象外で、CRS と食い違ったまま残るので、これは意図した動きとする（error のメッセージで CRS の変更の可能性を示し、直すか SPO を作り直すかは人が決める）
- 後方互換性: CLAUDE.md の方針（後方互換性を考慮しない）に従う。D1 (c) により既存成果物は壊れない

### 4.2 テスト（`test_artifact_lint.py`）

| # | ケース | 期待 |
|---|---|---|
| 1 | F2: `AlertDispatcher.raise_alert`（5）、counts `raise_alert`=5 | エラーなし。値が違えば不一致エラー |
| 2 | F2: `AlertEvent（データ型）`（1）、counts `AlertEvent`=1 | エラーなし |
| 3 | F2: 完全一致が優先される（counts に `Foo.bar` と `bar` が別の値で両方ある） | `Foo.bar` の値と比較する |
| 4 | F4: `EventConsumer.handle` が §5.1 の `handle` に当たる | エラーなし。種別違いは不一致エラー |
| 5 | F4: 型・クラス（counts≥1、funcmap 種別 `—`、同ファイルに `（関数の外）` 行） | エラーなし |
| 6 | F4: 5 で `（関数の外）` 行が無い／別ファイルのみ | F4 error（既存 `test_nonzero_count_without_51_row_is_f4` と同じ） |
| 7 | F4: 5 で funcmap 種別が `変更必要` | F4 error |
| 7a | `_spo_symbol_keys`: 注記も `.` も無い名前（`AlertEvent`）、注記つき（`AlertEvent（データ型）`）、注記なしの `Class.method` | 要素数 1／2／2 で IndexError なし。免除3 の判定は `_spo_plain_name` を使うので、注記なしの `Class.method` は免除されない |
| 7b | F4: 5 で名前が `Class.method`（counts≥1・種別 `—`・`（関数の外）` 行あり・§5.1 にメソッドの行なし）／素の関数名 | 前者は F4 error。後者は通る（既知の限界を固定） |
| 8 | F4 免除1・2 の正規化: `Foo（クラス）` で counts に行が無く `—`／`—`、counts=0 で `0`／`—` | エラーなし |
| 9 | F4: 同名メソッドが別クラスにある（素の名前へ落ちて別クラスの種別に当たる）既知の限界 | 現挙動（いずれかの種別と一致で通る）を固定 |
| 10 | S7: `CR-2026-910-SP-001-002.010`・`SP-001-002.010` | 通る |
| 11 | S7: `SP-002.010`・範囲表記の `〜SP-003.020` | S7 error |
| 12 | S7: hypotheses・prelim-index に `SP-002.010` | S7 error（ファイル名つき）。ファイルが無ければ skip |
| 12b | S7: hypotheses の `> …例: CRS CR-001-SP-001-001.001…` の引用行、prelim-index の `>` 行に CRS に無い SP-ID | どちらも検査しない（error なし）。引用行でない本文の同じ ID は error。SPO 本文の `>` 行の同じ ID は error |
| 12c | S7: 番号の形の違い（`SP-0001.0010` が CRS にある／`SP-001-002.0100` が本文にあり CRS は `SP-001-002.010` だけ／文末の `SP-001-002.010。`・`SP-001-002.010.`） | 1 つ目は通る。2 つ目は `SP-001-002.0100` として S7 error（`.010` で切って誤って通さない）。3 つ目は通る |
| 12d | S7: 日本語の直後に空白なしの `根拠はSP-002.010`／英字の直後の `XSP-002.010` | 前者は S7 error（取り出す）。後者は取り出さない |
| 13 | S7: cross SPO | `checks_skipped` に S7 |
| 14 | S7: CRS が無い | warning |
| 14b | S7: funcmap が未生成（F0 warning）で SPO に `SP-002.010` | S7 error が出る |
| 15 | 既存の F2・F4・S1〜S6 のテスト（`test_f2_*`・`test_f4_*`、L1250-1390 ほか） | 全て通る |

### 4.3 実データでの検証

- 修正後に device-svc・notify-svc の SPO へ `artifact_lint.py --doc-type SPO` を再実行し、`lint.json` の F2・F4 が解消し、S7 が 0 件であることを確認する（`/xddp-04-specout` の再実行はしない。funcmap・§5.1 を上書きするため）
- 解消しない行が残ればデータ側の誤りとして別途扱う
- `make smoke-full PHASE=04`（CLAUDE.md の手順）で隔離実行する

### 4.4 本プランの範囲外（ツール不具合ではないもの）

| 項目 | 扱い |
|---|---|
| cross SPO（Step A-cross・A-cross-propagate）の未実行 | 手順の未実行。再開して続ける |
| device-svc `FirmwareUpdater.update` の影響種別（§5.1 参照のみ／§7 変更対象） | 人の判断。コード（`src/firmware_updater.py:17`）は `raise_alert` を呼ぶ側 |
| CK-001 の境界条件（知見は `>=` 修正済み、コードは `>`） | 所有者への確認が必要 |
| notify-svc §5.3 の「偽陽性」判定の誤り | SPO 本文の修正（人の承認後） |
| fullrun の既存成果物に残る SP 番号（discovery-log・seed-candidates の注記・observation-memo:25） | 成果物側の修正。実装後に必要なら別途承認を得て行う |
| CR プレフィクスの省略の禁止（D3 の (c)） | 今回は扱わない |

---

## 5. 確認項目

- [ ] D1〜D3 の人の決定（D2・D3 は改訂後の案）
- [ ] `make test`（refcheck〔検査F・I を含む〕と全 unittest）が緑
- [ ] スキルの同期（prelim agent・document agent・両テンプレート・reviewer）
- [ ] `setup.sh` 再実行による `~/.claude/` への反映
- [ ] ADR-0020 は変更しない（L54 は `S1〜S5`。決定の記録であり一覧ではないため）
- [ ] CLAUDE.md の記述と整合
- [ ] 特定ドメインへの偏りがないか（正規化は言語非依存。C++ の `Class::method` も候補に含める。テスト例は複数言語の名前を混ぜる）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-specout-lint-f2f4-and-sp-id-format-review.md](review/PLAN-20261223-specout-lint-f2f4-and-sp-id-format-review.md)（1 回目のループ: R1〜R4 で 21 件、全て対応済み。2 回目のループ: R1 で重大 1・軽微 5・提案 2 → 対応。R2 で軽微 1・提案 1 → 対応。R3 で提案 1 → 対応。以後のラウンドの結果はレビューファイルを見る）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | プラン依頼者（チャットで承認） |
| 承認日 | 2026-12-23 |
| 備考 | D1〜D3 は推奨案（D1 (c)・D2 (c)・D3 (b)）で承認 |

### 実装メモ（プランとの差）

- S7 の正規表現の名前は `SPO_SP_REF_RE` にした（プランの `SPO_SPID_RE` は既存の `SPO_SP_ID_RE`〔funcmap の機能ID列用〕と紛らわしいため）。修飾名の区切りは `SPO_QUALIFIER_RE`、`（関数の外）` は `SPO_FILE_SCOPE_IDENT` の定数にした。
- `_spo_unresolved_sp_ids` は行のリストと `skip_quotes` を受け取り、出現順・重複なしで返す（ファイルごとに `>` 行の扱いを変えるため）。
- document agent の SP-ID の規定は、SPO・funcmap・影響仮説に共通の1つの段落（「**SP の ID の書き方:**」）として「書くもの」の段落の後に置き、名前列の書式は funcmap の箇条書きに1項目として足した（同文を2か所に書かないため）。
- README の artifact_lint の行は `S1〜S5` のままで S6 が抜けていたので、S1〜S6・S7 に直した。
- 実データ（CR-2026-910）: F2 10 件・F4 14 件 → 0 件。S7 は現行の SPO・hypotheses・prelim-index で 0 件、notify-svc の退避版で `SP-002.010`・`SP-003.010`・`SP-003.020` を検出。test-fixtures の SPO で S7 の error は 0 件（CR-2026-900 は CRS が無く warning）。
