# PLAN-20261225-note-add-dedupe

作成日: 2026-12-25  
ステータス: 実装完了

---

## 1. 背景・目的

`progress.md` の「## 備考・メモ」に、同じ ⚠️ の行が2行入ることがある。

- 事実: 工程2 の評価（Haiku。CR-2026-910）で、AI レビューのループを2回行った後、
  `⚠️ 工程2: 未解決指摘あり（02_analysis/review/02_analysis-review.md）` が75行目と76行目に入った
  （`~/xddp-eval/views-20261225/snaps/m3-1/10` の `progress.md`）。
  サブエージェントは古い定義で動いていたが、この行を足すのは親の進行とスクリプトで、どちらも現在の版である。
- 原因: `xddp_progress.py` の `note-add`（`cmd_note_add`）は、同じ行があるかを見ずに足す。
  「同じ行があれば足さない」は4か所の手順の文でモデルに任せており、モデルが確かめなければ重なる。

同じ行の有無は文字列の比較で決まる。CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」に従い、スクリプトで確かめる。

害は表示の重複にとどまる。✅ 完了への更新（`_remove_warning_lines`）と `note-remove` は、当てはまる行を全部消すので、行が残り続けることはない。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_progress.py` | 修正 | `note-add` が、同じ ⚠️ の行があれば足さない |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_progress.py` | 修正 | 上のテスト |
| `ClaudeCode/.claude/skills/xddp-common/procedures/review-loop.md` | 修正 | 確かめる指示を、レビューファイルへの追記（1.）だけにする |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | 同上（Step A2 の AI レビュー）。規模の目安の `note-add` から確かめる指示を除く |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | 波紋調査の見送りの `note-add` から確かめる指示を除く |
| `README.md` | 修正 | スクリプトの表の `xddp_progress.py` の説明 |

---

## 3. 変更内容

### 3.1. `xddp_progress.py`

**変更前:**
```python
def cmd_note_add(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    start, end = _ensure_notes_section(lines)
    text = f"⚠️ 工程{args.step}: {args.text}"
    lines.insert(end, text)
    _write(path, lines)
    print(json.dumps({"ok": True, "added": text}, ensure_ascii=False))
```

**変更後:**
```python
def _note_key(line: str, cr_path: Path) -> str:
    """⚠️ の行が同じかを比べる値。「未解決指摘あり（FILE）」は、FILE の書き方の違いをそろえる。"""
    line = line.strip()
    m = UNRESOLVED_NOTE_RE.match(line)
    return line[:m.start(1)] + _rel_to_cr(m.group(1), cr_path) if m else line


def cmd_note_add(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    start, end = _ensure_notes_section(lines)
    text = f"⚠️ 工程{args.step}: {args.text}"
    cr_path = Path(args.cr_path)
    key = _note_key(text, cr_path)
    existing = next((l.strip() for l in lines[start:end] if _note_key(l, cr_path) == key), None)
    if existing is not None:
        print(json.dumps({"ok": True, "added": None, "existing": existing}, ensure_ascii=False))
        return
    lines.insert(end, text)
    _write(path, lines)
    print(json.dumps({"ok": True, "added": text}, ensure_ascii=False))
```

docstring の `entry:` と `note-remove:` の間に足す:
```
note-add:
  「## 備考・メモ」に `⚠️ 工程{STEP}: {TEXT}` を1行足す。同じ行が既にあれば足さず、progress.md も書き換えない
  （added は null、existing に既にある行）。「未解決指摘あり（FILE）」は、FILE が絶対パス・CR フォルダからの相対パス・ワークスペースからの相対パスのどれでも同じとみなす。
  Exit codes: 0=足した・既にあった／1=progress.md が無い
```

**理由:** 比べる範囲は「## 備考・メモ」の中だけ、比べる値は工程番号を含む行全体とする。工程・レビューファイル・日付・件数のどれかが違えば別の行として残る。
パスの書き方をそろえるのは、手順のパスは `{CR_PATH}/…` でも、コマンドを書くのがモデルなので、実行のたびに絶対パス・ワークスペースからの相対パス・CR フォルダからの相対パスのどれにもなりうるため。`note-remove --review-file` は既に同じ規則（`_rel_to_cr`）で比べている。

### 3.2. `review-loop.md`（手順5 の上限で終わる分岐）

**変更前:**
```
      - `round ≥ end_round` and issues remain（`RESUMABLE` なら、1.・2. の ⚠️ の行は、同じ行が既にあれば足さない）:
```

**変更後:**
```
      - `round ≥ end_round` and issues remain（`RESUMABLE` なら、1. の ⚠️ の行は、同じ行が既にあれば足さない）:
```

**理由:** 2.（`note-add`）はスクリプトが確かめる。1. はレビューファイルへの追記でスクリプトを通らないため、指示を残す。

### 3.3. `xddp-04-specout/SKILL.md`

**変更前（Step A2 の AI レビュー）:**
```
   - `round ≥ max_rounds`, issues remain（1.・2. の ⚠️ は、同じ行が既にあれば足さない）:
```

**変更後:**
```
   - `round ≥ max_rounds`, issues remain（1. の ⚠️ は、同じ行が既にあれば足さない）:
```

**変更前（規模の目安の超過の通知）:**
```
       Run via Bash（同じ文が備考にあれば足さない）:
```

**変更後:**
```
       Run via Bash:
```

**理由:** 3.2 と同じ。

### 3.4. `xddp-05-arch/SKILL.md`（波紋調査の申告の手順6）

**変更前:**
```
   同じ文が備考にあれば足さない。終わったら `ripple-request:{repo}` を `done` にする。
```

**変更後:**
```
   終わったら `ripple-request:{repo}` を `done` にする。
```

**理由:** 3.2 と同じ。

### 3.5. `test_xddp_progress.py`

次のテストを足す（変更前: なし）。
- 同じ工程・同じ文を2回足すと1行だけ残り、2回目は progress.md の内容が変わらず、`added` が null、`existing` が既にある行になる
- 「未解決指摘あり（FILE）」を CR フォルダからの相対パス・ワークスペースからの相対パス・絶対パスで足すと、先に足した1行だけ残る
- 工程が違う／レビューファイルが違う／文が違う場合は、それぞれ2行とも残る
- 「## 備考・メモ」の外に同じ文字列があっても足す
- ✅ 完了で消えた後に同じ文を足すと、また入る

### 3.6. `README.md`（「決定的処理スクリプト」の表の `xddp_progress.py`）

**変更前:**
```
備考⚠️行を更新し、
```

**変更後:**
```
備考⚠️行を更新し（同じ ⚠️ 行は重ねて足さない）、
```

**理由:** スクリプトの役割の説明を実際に合わせるため。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `note-add` を呼ぶすべて（共通のレビューループ、`/xddp-04-specout`、`/xddp-05-arch`、`/xddp-investigate`）
- 影響する工程: AI レビューのある工程と、工程4a・5
- 振る舞いが変わる点: 確かめる指示の無かった呼び出し（`RESUMABLE` でないレビューループ、`/xddp-investigate` の「CRS に未反映」、工程4a の「SPO に未反映」）でも、同じ行は重ならない。
  後の2つは文に日付を含むので、別の日の記録は別の行として残る。
- 出力の形: 足したときの JSON は変わらない。既にあったときだけ `added` が null になる。`ClaudeCode/.claude/` の `.md` に、`note-add` の出力の値を使う手順は無い。
- 対象外: `/xddp-01-req-assist` Step 6 の手順3 が足す `⚠️ 工程1:` の行（`note-add` を通さず、モデルが progress.md を直接編集する）、レビューファイル末尾の「⚠️ 未解決の重大指摘あり。…」の重複（モデルが直接書く。上の評価では1行だけだった）、`history-add`（同じ文の履歴を2回残すことに意味がありうる）、`--text` に改行を含む場合（今の呼び出し元に、意図して改行を渡すものは無い）
- 後方互換性: 考慮不要。既に重複している行は直さない（工程の完了で消える）

---

## 5. 確認項目

- [x] 3.5 のテスト（unittest）
- [x] `make test`（errors=0。warnings=2 は修正前からある検査B）
- [x] スキルの同期: `note-add` の重複を確かめる指示が、`ClaudeCode/.claude/` の `.md` に残っていない
- [x] CLAUDE.md の記述と整合（決定的処理はスクリプト、実行時ファイルに経緯を書かない）
- [x] 特定ドメインへの偏りがない
- [x] `setup.sh` で `~/.claude/` に反映する（評価の実行中は反映しない）
- [ ] `README.md` には PLAN-20261225-reflect-answers-always-sync の変更も入っているので、コミットを分けるときに混ぜない

`make smoke-full` はユーザーが実施する。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261225-note-add-dedupe-review.md](review/PLAN-20261225-note-add-dedupe-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで承認） |
| 承認日 | 2026-12-25 |
| 備考 | `make smoke-full` は未実施 |
