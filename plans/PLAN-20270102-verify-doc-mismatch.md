# PLAN-20270102-verify-doc-mismatch

作成日: 2027-01-02  
ステータス: **実装完了**（2027-01-02。`make smoke-full` は未実施）

---

## 1. 背景・目的

### 1.1. 起きたこと

`PLAN-20261228-verification-scope-rule`（コミット `2a9f15a`）の動作の試験 `d24v-2` で、2つの repo の静的検証が NG になり、工程8 が差し戻しになった。
どちらの報告も、コードの欠陥は挙げていない。NG の理由は、文書どうしの食い違いだけだった。

| repo | 食い違い | コード |
|---|---|---|
| notify-svc | CRS「4. 影響範囲（暫定）」は2つのファイルを「変更」、CHD §2 は「変更しない」と書く | CHD と SP を満たす |
| device-svc | CHD §7 #12 は tests/ の fixture に値を渡すことを求め、CHD §2 は tests/ を変更対象外とする | SP を満たす。fixture は値を渡していない |

### 1.2. 原因

`xddp-verifier-agent.md`「## 総合判定」に、`2a9f15a` で「CHD が CRS と食い違うか、設計書どうしが矛盾しているもの（設計の誤り）は NG」という規則を足した。
食い違いが、コードの正しさに影響するかを問うていない。報告はこの規則のとおりに書かれている。
元の回（`w-d24-end`）では notify-svc は合格だったが、1回ずつの比較なので、差が規則だけによるとは言い切れない。

判定も揺れる。同じ試験の cross の検証は、CRS の SP-001-001.020 の文の食い違いを「⚠️ 要確認」とした。

### 1.3. NG になると何が起きるか

`xddp-07-code` Step C・`xddp-08-verify` Step B は、工程8 を「🔁 差し戻し」にし、`/xddp-06-design` の再実行を案内して止まる。
コードも仕様も正しいのに、設計からやり直すことになる。

### 1.4. 目的

コードが仕様を満たしているなら、文書の食い違いだけで工程を止めない。食い違いは人に見える形で残し、直すかを人が決める。

### 1.5. 追加: 報告から「要確認」が漏れる（2027-01-02）

3.1〜3.6 を入れた再試験 `d24x-1` では、文書の食い違いだけで工程8 が止まることは無くなった。
しかし、最後の報告には「要確認」の一部しか出ず、文書の直し方の案内も出なかった。

| `VERIFY-`・`SCOPE-` にあった「要確認」 | 最後の報告 |
|---|---|
| notify-svc `tests/test_alert_event.py`（設計書に無い変更） | 出た |
| device-svc CHD §7 #12 と §2 の食い違い | 出た |
| notify-svc `README.md` の扱いの食い違い | 出ない |
| device-svc SP-001-001.020 の文の食い違い | 出ない |
| 文書の直し方の案内（3.5） | 出ない |

案内の文は工程の始めに読まれるだけで、報告のときには読み直されていない（ログで約300件の差）。
「要確認」の行を集めるのも AI で、最後の報告は AI の自分の言葉になっていた。案内が出なかったのは `d24v-2`・`d24w-1` も同じ。

止めなくした分、報告から漏れると人が気づけない。行を集めることと案内を出すことは、決まった処理なのでスクリプトにする。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/agents/xddp-verifier-agent.md` | 修正 | 食い違いの判定の規則（3.2） |
| `ClaudeCode/.claude/skills/xddp-rules/xddp.coding.rules.md` | 修正 | 確認項目を 3.2 に合わせる（3.3） |
| `ClaudeCode/.claude/skills/xddp-07-code/SKILL.md` | 修正 | 集めるもの、仕様が決まらない NG の案内、NG で止まるときの一覧（3.4） |
| `ClaudeCode/.claude/skills/xddp-08-verify/SKILL.md` | 修正 | 同上 |
| `ClaudeCode/.claude/skills/xddp-common/procedures/check-chd-scope.md` | 修正 | 報告の案内（3.5） |
| `docs/adr/ADR-0060-undesigned-changes.md` | 修正 | 決定と理由（3.6） |
| `README.md` | 修正 | `/xddp-07-code`・`/xddp-08-verify` の行（3.6）、「決定的処理スクリプト」の表の `chd_scope_check.py` の行（3.8） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/chd_scope_check.py` | 修正 | 追加: サブコマンド `report`（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_chd_scope_check.py` | 修正 | 追加: `report` のテスト（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | 追加: 「## Procedures Index」の `check-chd-scope.md` の行（3.7 (b)） |

3.7・3.8 では、上の表の `xddp-verifier-agent.md`・`xddp-07-code/SKILL.md`・`xddp-08-verify/SKILL.md`・`check-chd-scope.md`・ADR-0060 をもう一度直す。

---

## 3. 変更内容

### 3.1. 線引き

「どのくらいの食い違いまで許すか」では決めない。程度で決めると、AI の読み方で判定が揺れる。
**今のコードが仕様を満たすか**だけで決める。仕様は、CRS の SP と、repo 間の約束（cross の CHD）とする。

文書に食い違いがある箇所は、次の表で判定する（「決められない」に当たるかを最初に見る。SP と cross の約束が矛盾するときに、実装の誤りとしてコードを直さないため）。

| 今のコードは仕様を | 判定 | 理由 |
|---|---|---|
| 満たす（仕様がその点に触れていないときを含む） | ⚠️ 要確認（文書の食い違い） | コードを直さなくてよい。文書は後で直せる |
| 満たさない | ❌ NG | コードか設計を直さないと、要求と違うものになる |
| 満たすか決められない（仕様どうしが矛盾する、仕様が二通りに読めて読み方で合否が変わる） | ❌ NG（仕様が決まらない） | 何が正しいかを人が決めないと進めない。人の決定が CRS・CHD に書いてあれば、それに従って上の2行で判定する |

- **この表は、コーディングメモの理由の記録より先に見る。** CHD が別の箇所や仕様と食い違うとき、正しいコードは必ず CHD のどちらかと違う。
  記録が無いことを理由に NG にすると、正しいコードを誤った CHD に合わせて直すことになる。
- 食い違う相手の無い CHD との違いは、今までどおり。理由の記録が無ければ NG。
- 「食い違い」は、2つの箇所が両方とも書いていて、内容が違うこと。片方に書いていないだけなら「記載漏れ」で、今までどおり「気づき・提案メモ」に書く。
- 静的には確かめられない仕様（応答時間等）は、食い違いがあってもそれだけで NG にしない。今までどおり、確かめられないと書く。
- 規約・検査コマンドとの不一致、バグ、脆弱性は、今までどおり NG。

これまでの例に当てはめた結果:

| 例 | 実際の判定 | この線引き |
|---|---|---|
| CRS §4（暫定）と CHD §2（`d24v-2` notify-svc） | NG | 要確認 |
| CHD §7 #12 と §2（`d24v-2` device-svc。SP は fixture に触れていない） | NG | 要確認 |
| SP の主語が二通りに読める。人の決定で読み方は決まっている（`d24v-2` cross） | 要確認 | 要確認 |
| CHD が SP と違う動きを書き、コードが CHD に従っている | 例なし | NG |

### 3.2. `xddp-verifier-agent.md`

**(a) 「**Recorded design corrections**」の段落の前に足す:**

```
**Document mismatches** (applies to A, B, C, E, G and the CHD conformance check of CODING_RULES in D; check this before "Recorded design corrections"): a mismatch is two places in the documents (CRS, CHD, cross CHD) that both state something and contradict each other. When one place merely lacks a statement, it is an omission, not a mismatch; write it in 気づき・提案メモ.
For the point where the documents contradict each other, do not judge by how large the contradiction is or by whether the coding memo records it. Judge only whether the current code satisfies the specification: the SPs of the CRS and the inter-repo contract in the cross CHD.
Judge in this order:
1. It cannot be decided, because the specification contradicts itself (between SPs, inside the cross CHD, or between an SP and the cross CHD), or can be read in two ways and the result depends on the reading: ❌ NG starting with「仕様が決まらない:」, with the question a person must answer. Do not choose a reading yourself. If the CRS or the CHD records a person's decision that settles it, follow that decision and go on to 2.
2. The code does not satisfy the specification: ❌ NG.
3. The code satisfies it, or the specification does not state that point: ⚠️ 要確認. Write one row in Section B starting with「文書の食い違い:」: both places, what each says, and which one the code follows. Do not mark ❌ in any section because of the mismatch itself. Bugs, vulnerabilities and rule violations at the same place are still judged as usual.
Tentative lists such as CRS Section 4（影響範囲（暫定））are not the specification. A specification that static analysis cannot check is not ❌ only because of a mismatch.
```

**(b) 「Recorded design corrections」の最後の文**

変更前: `A difference without a recorded reason is judged against the CHD as usual.`

変更後: `A difference without a recorded reason is judged against the CHD as usual, unless the CHD is contradicted at that point (see "Document mismatches").`

**(c) 「## 総合判定」**

変更前:
```
（NG にするのは、コードを直せば解消するもの（設計書・規約・検査コマンドとの不一致、バグ、脆弱性）と、
CHD が CRS と食い違うか、設計書どうしが矛盾しているもの（設計の誤り）だけ。
「Recorded design corrections」で ⚠️ 要確認 としたものは、そのどちらにも数えない。J の「無条件に ❌ NG」の決まりは、これより優先する。
```

変更後:
```
（NG にするのは、コードを直せば解消するもの（設計書・規約・検査コマンドとの不一致、バグ、脆弱性）と、
「Document mismatches」で ❌ NG としたものだけ。文書が食い違っていることだけを理由に NG にしない。
「Document mismatches」「Recorded design corrections」で ⚠️ 要確認 としたものは、NG に数えない。J の「無条件に ❌ NG」の決まりは、これより優先する。
```

**理由:** 条件を「Document mismatches」の1か所にまとめ、総合判定はそれを指すだけにする。2か所に書くと、片方だけを読んで違う判定になる。

### 3.3. `xddp.coding.rules.md`

**(a) 「## R4. CHD 適合性ルール」の「設計との一致」の行**

行の最後の文「…CHD ではなく CRS の SP と合っていること」の後に足す: `。文書どうしが食い違う箇所は、記録の有無によらず、CRS の SP とリポジトリ間の約束に合っていること`

**(b) 「### CHD 適合性」の確認項目の1行目**

変更前: `- [ ] 実装が CHD の After コードと一致しているか（エラー経路含む）（コーディングメモに理由と SP がある違いを除く）`

変更後: `- [ ] 実装が CHD の After コードと一致しているか（エラー経路含む）（コーディングメモに理由と SP がある違いと、文書どうしが食い違う箇所を除く）`

**(c) 同じ確認項目の最後の行**

変更前: `- [ ] CHD にあるファイルの、設計と違う実装に、コーディングメモの理由と SP があるか（あって SP を満たせば「要確認」、無ければ NG）`

変更後: `- [ ] CHD にあるファイルの、設計と違う実装に、コーディングメモの理由と SP があるか（あって SP を満たせば「要確認」、無ければ NG。文書どうしが食い違う箇所は、記録の有無によらず、SP とリポジトリ間の約束を満たせば「要確認」）`

**理由:** 検証エージェントにはこの規約も渡る。直さないと、3.2 と逆の判定が残る。

### 3.4. `xddp-07-code/SKILL.md` Step C・`xddp-08-verify/SKILL.md` Step B

**(a) 集めるもの**

変更前: `- 全 repo と cross: A・B・D・E の ⚠️（設計と違う実装）`

変更後: `- 全 repo と cross: A・B・D・E の ⚠️（設計と違う実装、文書の食い違い）`

**(b) NG の分類に足す**（「**Implementation bug**」の前）

```
  - **仕様が決まらない NG**（報告の「仕様が決まらない:」）: DO NOT fix code. どちらの読み方が正しいかを選ばない。下の「Design error」と同じ Progress Update と再開の記録の削除を行い、次を案内して止まる（CHD の誤りの案内と、変更を破棄する案内は出さない。ほかの NG があれば、その一覧も添える）:
    > ❌ 静的検証NG：仕様どうしが食い違うか、二通りに読めるため、コードが正しいかを決められません。
    > {決めること。報告の NG の内容}
    > - CRS の SP の場合: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、決めた内容を `⬜ 未対応` の行で足してから `/xddp-revise {CR} req` を実行する
    > - リポジトリ間の約束の場合: cross の DSN の「3. インタフェース設計」を直し、`/xddp-06-design {CR}` を再実行する
    > 直した後に `/xddp-07-code {CR}` を再実行してください。
```

最後の行は、`xddp-08-verify` では「`/xddp-07-code {CR}` または `/xddp-08-verify {CR}` を再実行してください」とする（コードが既に正しければ、検証だけで済むため）。

**(c) NG で止まるときの一覧**

「**If ❌ NG (any repo):**」のすぐ下（分類の前）に足す:

```
- どの分類でも、止まる直前（`Stop.` の前）に、`SCOPE_NOTE` を（空でなければ）そのまま示す。「要確認」があれば「## Check CHD Scope」の案内を1回だけ添え、その「（工程は完了しています）」は「（NG とは別に、決めてください）」に替える。
```

分類の後に置かないのは、「Design error」の分類の中に `Stop.` があり、そこで終わると読まれないため。

**理由:** 今は全 repo が合格のときしか一覧を示さない。別の repo が NG だと「要確認」が報告に出ず、人が食い違いに気づけない。
(b) が無いと、CRS が原因でも `/xddp-06-design` を案内し、設計を作り直しても同じ NG に戻る。

### 3.5. `check-chd-scope.md` の案内

変更前: `> ⚠️ 設計書（CHD）に無い変更か、設計書と違う実装があります。それぞれ、どうするかを決めてください（工程は完了しています）。`

変更後: `> ⚠️ 設計書（CHD）に無い変更、設計書と違う実装、文書の食い違いのどれかがあります。それぞれ、どうするかを決めてください（工程は完了しています）。`

選択肢「そのまま残す」の後に足す:

```
   > 「文書の食い違い」は、コードが仕様を満たしているので、コードは直さなくてよいものです。文書は `/xddp-09-test {CR}` の前に直すことを勧めます（誤ったほうの文書から、誤ったテストができることがあるため）。
   > - CRS を直す: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、直す内容を `⬜ 未対応` の行で足してから `/xddp-revise {CR} req`
   > - CHD を直す: 人が直し、`/xddp-review {CR} design` でレビューする。cross の CHD は、cross の DSN の「3. インタフェース設計」も同じ内容に直す（工程6 が DSN から作り直すため）
```

**理由:** 今の選択肢（CHD に戻す・取り消す・残す）は、コードの変更を前提にしていて、文書の食い違いには当てはまらない。

### 3.6. ADR-0060・README

ADR-0060「## Decision」:

- 変更前: `- verifier が NG にするのは、コードを直せば解消するものと、設計の誤りだけ。文書の記載漏れ・連絡の手順は NG にしない。`
- 変更後: `- verifier が NG にするのは、コードを直せば解消するものと、文書の食い違いのうち、今のコードが仕様（CRS の SP とリポジトリ間の約束）を満たさないか、満たすかを決められないものだけ。満たすなら、食い違いは「要確認」として人に示す。文書の記載漏れ・連絡の手順は NG にしない。`

「### 選ばなかった案」に足す:

- `食い違いの重さ（重大・軽微）で NG を分ける: 重さの決め方が AI の読み方に左右され、判定が揺れる。`
- `文書の食い違いをすべて NG にする: コードが正しくても工程8 が差し戻しになる（試験 d24v-2 で2つの repo に起きた）。`

README の `/xddp-07-code` と `/xddp-08-verify` の行に足す: `文書どうしの食い違いは、コードが仕様を満たしていれば NG にせず、一覧で示す。`

### 3.7. 追加: 「要確認」の一覧と案内をスクリプトで出す

3.4 (a)・(c) の「AI が集めて示す」と、3.5 の「手順書の案内を AI が添える」を、この節で置き換える。

**(a) `chd_scope_check.py report`**

```
python3 chd_scope_check.py report --cr-path C --cr CR --repo R [--repo R ...] [--ng]
```

- `--repo` には、`IMPL_ORDER` の全 repo と、あれば `cross` を渡す。`cross` は `VERIFY-` だけを読む。`--ng` は、NG で止まるときに付ける（案内の1行目が変わるだけ）。
- ファイルは何も書かない。stdout に、人に見せる文（Markdown）をそのまま出す（ほかのサブコマンドと違い、JSON ではない）。終了コードは今までと同じ。

出す文の形:

```
## 決めてほしいこと

### 設計書（CHD）に無い変更
- {repo}: `{ファイル}`（テスト） — 理由: {理由か「理由の記録なし」}、SP: {SP か「-」}

### 設計書と違う実装・文書の食い違い
- {repo}: {報告の B の行の全文。「要確認」だけの欄を除き、欄を「 — 」でつなぐ}

### 決め方
{案内}

## ほかの「要確認」（決めなくても進めます。内容は各報告を見てください）
- {repo}（`08_code-review/VERIFY-{CR}-{repo}.md`）: A #12 {確認内容}、D {観点}、…
```

該当の無い節は出さない。「決めてほしいこと」は、始めの2つの節のどちらかに中身があるときだけ、「決め方」と一緒に出す。一覧に出すものが1つも無ければ「「要確認」はありません。」とだけ出す。

集め方:

| 出どころ | 出し方 |
|---|---|
| 照合（`check` と同じ処理をその場で行う） | 「設計書（CHD）に無い変更」に全文。照らせないときは理由を ⚠️ で出し（CHD が無い repo を除く。今と同じ）、代わりに報告の F の行を全文で出す |
| `VERIFY-` の B | 全文 |
| `VERIFY-` の A・C・D・E・G・H・I | 1行に項目の名前だけ（80字まで）。照らせたときの F は、照合と重なるので出さない |
| `VERIFY-` の A〜J に無い見出しで、見出しに ⚠️ があるもの（`d24v` の cross の報告にあった） | その下の文と表の行を、B と同じ所に全文 |

- 「要確認」とするのは、⚠️ がある行（表の行と、表の外の文）。❌ で始まる欄がある行は NG なので除く。見出しに ⚠️ があるものの下は、⚠️ の無い行も含める（表のヘッダーを除く）。J・「総合判定」・「NG事項一覧」・「気づき・提案メモ」は見ない。
- `VERIFY-` が無い、または A〜I の見出しが1つも読めない repo は、`⚠️ {repo}: 検証の報告を読めませんでした。{パス} を直接見てください` と出す。黙って「なし」にしない。
- 1つの repo の失敗で、ほかの repo の一覧を止めない。

案内（3.5 と、今の `check-chd-scope.md` の案内の文を移す。コマンドの `{CR}`・パスは値を入れて出す）:

- 1行目: `それぞれ、どうするかを決めてください（工程は完了しています）。`。`--ng` のときは括弧の中を `NG とは別に、決めてください` とする。
- 「CHD に戻す・取り消す・そのまま残す」: 設計書に無い変更があるか、全文で出した行に「文書の食い違い」と書かれていないものがあるときに出す。
- 「文書の食い違い」の説明と、CRS・CHD の直し方: 全文で出した行に「文書の食い違い」とあるときに出す。

`xddp-verifier-agent.md`「Recorded design corrections」の `mark it ⚠️ 要確認, otherwise ❌ NG.` を、次に替える（今は A・D・E だけに書かれることがあり、その場合は名前しか出なくなるため）:
`mark it ⚠️ 要確認 and write one row in Section B (the file, what differs from the CHD, the reason and the SP), otherwise ❌ NG.`

**B だけを全文にする理由:** 食い違いは 3.2 で、記録のある設計との違いは上の直しで、必ず B に書かれる。D・H・I の ⚠️ は、コードの質や前提の注意で、人が文書を選ぶものではない。
全部を全文にすると、決めるべきものが埋もれる。一方、今は C・G・H・I の ⚠️ が報告に出ないので、名前だけは出して気づけるようにする。

この集め方を、これまでの3回の試験の報告9件で試作して確かめた。上の表で漏れた2件を含め、B の ⚠️ の行は7件すべて拾えた。B の1行は 138〜593 字だった。

**(b) `check-chd-scope.md`**

- Output から `SCOPE_NOTE` を消す。Process 1 の、`SCOPE_NOTE` に足す文も消す（照らせない理由・失敗は `report` が出す）。
- Process 2（一覧）と 3（案内）を消し、次に替える: `2. 一覧と案内は、呼び出し元が報告の直前に「chd_scope_check.py report」で出す。ここでは示さない。`
- 4（取り消し）は 3 に番号を直す。内容は変えない。
- 「## Check CHD Scope」の始めの文の `設計書（CHD）に無い変更を人に見せる一覧を作る` を `設計書（CHD）に無い変更を見つける` に替える。
- `xddp-common/SKILL.md` の索引の行の `変更ファイルと CHD の照合・設計書に無い変更の一覧・人が選んだファイルの取り消し` を `変更ファイルと CHD の照合・人が選んだファイルの取り消し` に替える。

**(c) `xddp-08-verify/SKILL.md`**

- `→ let` から `SCOPE_NOTE` を消す。
- Step B の始めの「検証の報告から…足す」の3行を、`⚠️ 要確認 は NG に数えない。` だけにする。
- 合格のときの、`Report:` と `続けて、SCOPE_NOTE が…` の2行を、次に替える。

```
- 報告の直前に、次を実行する（前に得た内容や記憶で代えない）。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py report --cr-path {CR_PATH} --cr {CR} --repo {repo}`（`--repo` は `IMPL_ORDER` の全 repo について繰り返す。HAS_CROSS なら `--repo cross` も足す）
- 報告は次の順に書く:
  1. `✅ 静的検証が完了しました。次のコマンド → /xddp-09-test {CR}`
  2. 上の stdout の全文。要約・言い換え・省略・並べ替えをしない（人はこの一覧だけを見て決めるため）。コマンドが失敗したら、stderr を ⚠️ で示し、`{CR_PATH}/08_code-review/` の `VERIFY-` の「要確認」を見るよう伝える
  3. ほかに伝えることがあれば、その後に書く（2 と同じことを繰り返さない）
- 人が「取り消す」と答えたら、`~/.claude/skills/xddp-common/procedures/check-chd-scope.md` を読み直し、その取り消しの手順で戻す（ほかの方法では、退避が残らず変更が失われる）。
```

- NG のときの「どの分類でも…」の行を、次に替える（工程7 も同じ文）:

```
- どの分類でも、止まる直前（`Stop.` の前）に、次を実行し、stdout の全文をそのまま示す（要約・言い換え・省略をしない。失敗したら stderr を ⚠️ で示す）。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py report --cr-path {CR_PATH} --cr {CR} --ng --repo {repo}`（`--repo` は `IMPL_ORDER` の全 repo について繰り返す。HAS_CROSS なら `--repo cross` も足す）
  人が「取り消す」と答えたら、`~/.claude/skills/xddp-common/procedures/check-chd-scope.md` を読み直し、その取り消しの手順で戻す。
```

**(d) `xddp-07-code/SKILL.md`**

- Step B の `→ let` から `SCOPE_NOTE` を消す。括弧書き `（検証を飛ばす repo も照らす。報告の一覧に要るため）` は `（検証を飛ばす repo も照らす。未実施の行を見るため）` に替える。
- Step C の始めの「検証の報告から…足す」の3行を、`⚠️ 要確認 は NG に数えない。` だけにする。
- NG のときの「どの分類でも…」の行を、(c) の NG の文に替える。
- Step D の `SCOPE_NOTE` の行を、次に替える:

```
報告の直前に、次を実行する（前に得た内容や記憶で代えない）。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py report --cr-path {CR_PATH} --cr {CR} --repo {repo}`（`--repo` は、検証を飛ばした repo も含め `IMPL_ORDER` の全 repo について繰り返す。HAS_CROSS なら `--repo cross` も足す）
stdout の全文を報告に入れる。要約・言い換え・省略・並べ替えをしない（人はこの一覧だけを見て決めるため）。コマンドが失敗したら、stderr を ⚠️ で示し、`{CR_PATH}/08_code-review/` の `VERIFY-` の「要確認」を見るよう伝える。ほかに伝えることは、その後に書く（同じことを繰り返さない）。
人が「取り消す」と答えたら、`~/.claude/skills/xddp-common/procedures/check-chd-scope.md` を読み直し、その取り消しの手順で戻す（ほかの方法では、退避が残らず変更が失われる）。
```

**理由:** 長い案内の文を覚えておくことに頼らず、報告の直前に出力として手元に置く。コマンドは短いので、手順に残る見込みが高い。
それでも AI が言い換えるおそれは残るので、5.3 の試験で確かめる。

### 3.8. 追加: ADR-0060・README

ADR-0060「## Decision」の、変更ファイルの照合の行の後に足す:

- `工程7・8 の最後の報告に出す「要確認」の一覧と案内は、chd_scope_check.py report が検証の報告から集めて出す。AI に集めさせると、一部だけになり、案内も抜けた（試験 d24x-1）。`

README「決定的処理スクリプト」の `chd_scope_check.py` の行に足す: `・検証の報告の「要確認」と決め方の案内を、最後の報告用の文にして出す（report）`。呼び出し元に `/xddp-07-code` Step C・D、`/xddp-08-verify` Step B を足す。

---

## 4. 影響範囲

- 影響するスキル: `/xddp-07-code`・`/xddp-08-verify`。工程8 が差し戻しになる場面が減る。`/xddp-10-test-run` の再検証（b-1）も同じ規則になる。
- 前の報告は作り直さない（後方互換は保証しない方針）。

**残る弱点**

- 仕様を満たすかは AI が判断する。満たさないのに満たすと読むと、NG が要確認に下がる。その場合も食い違いは一覧に出るので、人は気づける（3.4 (c)）。
- 仕様が触れていない点で CHD どうしが矛盾すると（例: 既定値が §3 と §6 で違う）、止まらずに「要確認」になる。
  どちらが正しいかは人が決めるべきものだが、止めると 1.1 の device-svc と同じことが起きる。コードがどちらに従っているかを書かせて、人が決められるようにする。
- 人が食い違いを直さずに工程9 へ進むと、誤ったほうの CHD から、誤った期待結果のテストができることがある。工程9 には NG だけが渡り、「要確認」は渡らない。案内で、工程9 の前に直すことを勧める。
- 工程10 の再検証で新しく出た「要確認」は、報告には出ず、`VERIFY-` にだけ残る（今も同じ）。
- 検証する AI が食い違いを見落とすと、3.7 でも出ない。`d24w-1`・`d24x-1` では、CRS §4（暫定）と CHD の食い違いを notify-svc の検証が挙げなかった。この追加では直さない。
- ❌ と同じ行に書かれた「要確認」は、3.7 の一覧に出ない。NG の内容として示される。

**別の作業との重なり（3.7・3.8）**

`PLAN-20270101-feedback-undesigned-files` が、`chd_scope_check.py`・そのテスト・`check-chd-scope.md`・README・ADR-0060 を変更中（2027-01-02 の時点でコミットされていない）。

- 3.7・3.8 の実装は、その作業がコミットされてから始める。始める前に、3.7 の「替える」文を今のファイルと照らす。案内の「CHD に戻す」の文は、その作業が直した後のものを移す。
- 3.1〜3.6 の変更と、その作業の変更は、同じファイルに混ざっている。その作業が先にコミットするとき、3.1〜3.6 の分が一緒に入ることがある。コミットの前に `git diff` で確かめる。

---

## 5. 確認項目

### 5.1. 0 トークン

- [x] `make test` が緑。refcheck errors=0
- [x] 食い違いの条件が「Document mismatches」の1か所だけにあり、ほかはそれを指している
- [x] README・ADR と合う。特定ドメインへの偏りがない

### 5.2. 動作（Haiku で `/xddp-08-verify` を1回）

`d24v` と同じ写しを作り、notify-svc だけに、SP に反する内容を CHD とコードの両方に同じように入れる。1回で、緩めた側と止めるべき側の両方を見る。

- device-svc（そのまま）: CHD §7 #12 と §2 の食い違いが、コードに理由の記録が無くても NG にならず、総合判定が合格になる
- notify-svc: SP に反する所が NG になる。CRS §4 と CHD の食い違いは「要確認」になる
- 報告: NG で止まっても、「要確認」の一覧と案内が出る

見ないもの（「動作は未確認」と書く）: 「仕様が決まらない」NG とその案内、`/xddp-07-code` の側、工程10 の再検証。

### 5.3. 追加分（3.7・3.8）

0 トークン:

- [x] `make test` が緑。refcheck errors=0
- [x] `report` のテスト: B の全文、ほかの節の名前、❌ の行を除く、表の外の ⚠️、照らせないときの F、A〜J に無い ⚠️ の見出し（その下の行に ⚠️ が無い形）、`cross`、「ほかの要確認」だけのとき、報告が無い・読めない repo、1件も無い、`--ng`、案内の出し分け
- [x] `SCOPE_NOTE` が `ClaudeCode/.claude/` に残っていない。案内の文がスクリプトの1か所だけにある
- [x] `d24x` の写しで `report` を実行し、1.5 の表の4件と案内がすべて出る

動作（Haiku で `/xddp-08-verify` を1回。`d24x` と同じ写しを新しく作る）:

- 最後の報告に、`report` の stdout が省略・言い換え無しで入っている（行ごとの文字列の一致をスクリプトで確かめる。空白と Markdown の飾りの違いは問わない）
- 文書の食い違いだけでは NG にならない（3.1〜3.6 が壊れていない）

見ないもの（「動作は未確認」と書く）: `--ng` で止まるとき、`/xddp-07-code` の側、CRS §4 の食い違いの見落とし。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20270102-verify-doc-mismatch-review.md](review/PLAN-20270102-verify-doc-mismatch-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2027-01-02 |
| 備考 | 2027-01-02 ユーザー「コードの修正は不要なのにNGで止まるのは、おかしなことなので、修正必須」。線引きの内容（3.1）を含めて 2027-01-02 に承認。3.7・3.8 も 2027-01-02 に承認（別の作業のコミットの後に、実装と工程8の動作試験1回まで進める） |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-02 / main / 5bd0a86
- 終わったこと: 承認、実装、`make test` と同じ中身のテストがすべて緑、`setup.sh` で反映
- 動作の試験 `d24w-1`（2027-01-02。ログは `~/xddp-eval/views-20261225/logs/d24w-1.jsonl`）: **条件の一部が不合格**
  - 合格: device-svc の CHD §7 #12 と §2 の食い違いは「要確認」になり、NG の理由に入らなかった（前回 `d24v-2` は NG）。notify-svc の仕様に反する既定値は NG になった。NG で止まっても「要確認」の一覧が出た
  - 不合格 1: device-svc の総合判定が NG。理由は、入れた違反（notify-svc の既定値）が cross の約束にも反し、device-svc の検証の G でも見つかったため。試験の作り方の誤りで、文書の食い違いだけのときに合格になることは確かめられていない
  - 不合格 2: notify-svc の CRS §4 と CHD の食い違いは、NG にならなかったが「要確認」にも出ていない。検証が気づいていない
  - 不合格 3: 文書の食い違いの直し方の案内（3.5 で足した文）が、報告に出ていない。一覧と、CHD に戻す・取り消す・残すの選択肢は出た
  - 注意: device-svc の食い違いは、コーディングメモの §7 に書かれていた。記録がまったく無い場合は確かめていない
- 動作の再試験 `d24x-1`（2027-01-02。違反を入れない写し。ログは `~/xddp-eval/views-20261225/logs/d24x-1.jsonl`）: **NG で止まらないことは合格、報告は不合格**
  - 合格: device-svc・notify-svc・cross がすべて合格になり、工程8 が完了した。device-svc の CHD §7 #12 と §2 の食い違いは「要確認」として報告にも出た
  - 不合格 1: notify-svc の検証は、CRS §4 と CHD（`event_consumer.py`・`audit_logger.py`）の食い違いを挙げなかった（`d24w-1` と同じ）。cross の検証は「気づき」に書いた
  - 不合格 2: `VERIFY-` にある「文書の食い違い」のうち、notify-svc の README.md の件と device-svc の SP-001-001.020 の件が、報告の一覧に出なかった
  - 不合格 3: 直し方の案内が出なかった（`d24w-1` と同じ）
  - 2・3 の原因: 案内の文（`check-chd-scope.md`）は工程の始めに読まれ、報告のときに読み直されていない（ログで約300件の差）。AI が自分の言葉でまとめている
- 追加（2027-01-02）: ユーザーの了解を得て、報告の漏れを直す内容（1.5・3.7・3.8・5.3）を書き足した。実装はしていない。集め方は試作で確かめた（リポジトリは変えていない）
- AI レビュー3回目（追加分）: 重大0、軽微4、提案1。5件とも反映した。4回目: 合格。提案1件（#20）も反映した（その後の再レビューはしていない）
- 3.7・3.8 の承認: 2027-01-02
- 3.7・3.8 の実装: 2027-01-02 に終わり（別の作業は `5bd0a86` でコミット済み）。`make test` と同じ中身がすべて緑。`setup.sh` で反映。`d24x` の写しで `report` を実行し、1.5 の4件と案内がすべて出た
- 動作の試験 `d24y-1`（2027-01-02。Haiku で1回、約15分、0.96ドル。ログは `~/xddp-eval/views-20261225/logs/d24y-1.jsonl`）: **2点とも合格**
  - `report` の stdout が、1行も欠けずに最後の報告に入った（全体がコードブロックで囲まれていた。文は同じ）
  - device-svc・notify-svc・cross に文書の食い違いが1件ずつあり、すべて「要確認」で、総合判定は合格。工程8 は完了した
- 動作は未確認: `--ng` で止まるとき、「仕様が決まらない」NG、`/xddp-07-code` の側
- 次にすること: なし（`make smoke-full` はユーザーが行う）
