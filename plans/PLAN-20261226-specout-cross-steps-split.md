# PLAN-20261226-specout-cross-steps-split

作成日: 2026-12-26  
ステータス: **実装完了**

---

## 1. 背景・目的

`xddp-04-specout/SKILL.md` のリポジトリ間の処理を別ファイルに移し、使う CR のときだけ読むようにする。手順の中身は、3.1 の単位の記録の条件を除いて変えない。

### 1.1. 今の状態（2026-12-26、作業ツリーで計測）

- `SKILL.md` は 1,390 行・94,167 文字。スキルの中で最大で、2番目の `xddp-06-design`（60,360 文字）の約1.6倍ある。
- Claude Code の公式ドキュメントは `SKILL.md` を 500 行以下にすることを勧めている（https://code.claude.com/docs/en/skills ）。自動圧縮の後に残るのは、各スキルの先頭 5,000 トークンだけとも書いている。
- 「## Step A-cross」（4,700 文字）と「## Step A-cross-propagate」（8,087 文字）は、`HAS_CROSS` = true の CR でしか使わない。単一リポジトリの CR でも、起動時に全文が読み込まれる。

### 1.2. 別スキルにしない理由

- 伝播の後に、Step A-Document のループ本体をもう一度行う。
- 中断した伝播の調査は、前段の Step A で再開する。
- `HAS_CROSS` の降格の結果を、後のレビュー・ゲート・次工程の案内が使う。
- 人が起動するスキルにすると、手順が1つ増え、実行の抜けが起きうる。

### 1.3. 範囲外

- リポジトリ間の処理の動作・判定・文言の変更（例外は 3.1 の、`cross-spo` を `done` にする条件だけ）。
- 「## Step A2-cross」（826 文字）の移動。小さく、呼び出しの引数だけなので本体に残す。
- 初回だけの手順（Step A-Prelim・Setup・Step A-Seed）の分割。効果は大きいが、別のプランで扱う。
- この分割だけで 500 行以下にすること。分割の後も 1,200 行前後になる見込み。

---

## 2. 変更対象ファイル

`ClaudeCode/.claude/skills/xddp-04-specout/` の下:

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `cross-spo.md` | 追加 | cross SPO の作成の手順（「## Step A-cross」の本文） |
| `cross-propagation.md` | 追加 | 伝播の記録と照合、シンボルの伝播の手順（「## Step A-cross-propagate」の本文） |
| `SKILL.md` | 修正 | 2つの節を、実行条件・単位の記録・Read の指示だけにする。それを指す参照を直す（「## Step 0」「## Step 0.57」「### クロスリポジトリ伝播の調査の再開」） |

置き場所は `CLAUDE.md`「スキル配下のファイル」の「そのスキルの SKILL.md が読む低頻度手順」に当たる。他のスキルからは使わないので、`xddp-common/procedures/` には置かない。

---

## 3. 変更内容

「## Step A-cross」と「## Step A-cross-propagate」の見出しは `SKILL.md` に残す。`invoke-reviewer.md`・`ripple-redo.md`・`xddp.config.md`・`artifact_lint.py` 等がこの名前で参照しているため。

### 3.1. `SKILL.md`「## Step A-cross」

**変更前:** 単位 `cross-spo` の扱い、進捗の更新、cross SPO の作成の手順の全文。

**変更後:**
```
## Step A-cross: Cross-repo SPO Synthesis (only when HAS_CROSS = true)

If `HAS_CROSS` != `true`: この Step をすべて飛ばす。

単位 `cross-spo`。`done` なら、この Step をすべて飛ばす。始めるときは「取り消す範囲」の表の行を行い、今の cross SPO があれば `backup --copy` で写す（移さない）。

Update progress table: `| cross | — | 🔄 進行中 | - |`

必ず Read `~/.claude/skills/xddp-04-specout/cross-spo.md`, apply "## Cross SPO Synthesis"。変数はこのスキルの値をそのまま使う。
→ `HAS_CROSS`（依存が見つからなければ false に変わる）。

この Step をどの経路で終えるときも、最後に `cross-spo` を `done` にする（cross SPO を作らない・外したときは `--outputs` を付けない。`has_cross` は、この Step を終えたときの `HAS_CROSS`）。
ただし、`HAS_CROSS` = true なのに `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が無ければ `done` にせず、上の手順を Read して行う。
```

**理由:**
- 単位の記録を本体に残すと、どの経路で終わっても漏れにくい。
- 最後の「ただし」の行は、新しく足す条件である。`cross-spo.md` を読み飛ばしたまま `done` が付くと、Step A2 で止まり、「続きから」で再実行しても Step A-cross が飛ばされて、また止まる。これを防ぐ。
- 実行条件は見出しにしか無いので、本文にも書く（動作は変わらない）。
- `Read` の後にパス、`apply "## …"` の形で書く。refcheck の検査A は、この形だけを調べる。3.3・3.5(1) も同じ。3.5(2) は手順を実行しないので `apply` を付けず、5.1 で手で確かめる。

### 3.2. `cross-spo.md`（新規）

フロントマターなし。次の順に書く。

1. 見出しと blockquote:
   ```
   # xddp-04-specout cross SPO の作成

   > `xddp-04-specout/SKILL.md`「## Step A-cross」が読む手順。他のスキルから参照しない。
   > - 「Step …」は `SKILL.md` の手順を指す。
   > - 「この節」は「## Cross SPO Synthesis」を指す。「この節を終える」は、`SKILL.md`「## Step A-cross」に戻り、単位 `cross-spo` の記録を行うことを指す。
   > - 「上記」「下の」は、このファイルの中を指す。
   ```
2. `## Cross SPO Synthesis`: 今の「After all per-repo Document phases are complete, …」から、節の末尾の `✅ 完了` の更新までを、文言を変えずに移す。

### 3.3. `SKILL.md`「## Step A-cross-propagate」

**変更前:** 実行条件から、完了の Progress Update までの全文。

**変更後:** 次は今のまま本体に残す。

- `HAS_CROSS`・`SPECOUT_CROSS_PROPAGATE` の条件
- `RIPPLE_UNAVAILABLE` = true のときの見送り。「伝播の記録（`LOG_FILE`）は書かない」は、定義が別ファイルへ移るので「伝播の記録（`{CR_PATH}/04_specout/cross/work/cross-propagation-log.json`）は書かない」に直す
- 開始の Progress Update と、目的の説明
- `TARGETS_FILE` の定義と、無い・空のときのスキップ

その後を、次に置き換える。
```
必ず Read `~/.claude/skills/xddp-04-specout/cross-propagation.md`, apply "## Cross-repo Propagation"。変数はこのスキルの値をそのまま使う。
```

**理由:** 伝播の対象が無い CR では、ファイルを読まずに終えられる。

### 3.4. `cross-propagation.md`（新規）

フロントマターなし。次の見出しと blockquote の後に、2つの節を置く。
```
# xddp-04-specout クロスリポジトリ伝播

> `xddp-04-specout/SKILL.md` の「## Step A-cross-propagate」「### クロスリポジトリ伝播の調査の再開」「## Step 0.57」が読む手順。他のスキルから参照しない。
> - 「Step …」は `SKILL.md` の手順を指す。
> - 「本ステップ」は `SKILL.md`「## Step A-cross-propagate」を指す。「本ステップ全体をスキップし」「Step A2 へ進む」は、残りを行わずに `SKILL.md` の「## Step A2」へ進むことを指す。
> - `TARGETS_FILE` は `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json`。
> - 「上記」「下記」は、このファイルの中を指す。
```

| 節 | 移すもの |
|---|---|
| `## Propagation Log` | 「**伝播の記録:**」と「**照合**」の段落 |
| `## Cross-repo Propagation` | `TARGETS_FILE` を Read して不正な要素を除く段落、「**冪等性ガード:**」から完了の Progress Update まで |

文言は変えない。ただし、照合を別の節に分けるので、「## Cross-repo Propagation」の「**冪等性ガード:**」の直前に次の1行を足す。
```
「## Propagation Log」の記録の定義に従い、「**照合**」を行う。
```

**理由:** 中断した調査の再開では「照合」だけを使う。節を分けると、どこまで行うかがはっきりする。

### 3.5. `SKILL.md` の、移した手順を指す参照

(1) 「### クロスリポジトリ伝播の調査の再開」の手順1

**変更前:**
```
1. 「## Step A-cross-propagate」の「**照合**」を行う。
```
**変更後:**
```
1. 必ず Read `~/.claude/skills/xddp-04-specout/cross-propagation.md`, apply "## Propagation Log"（記録の定義と「**照合**」だけ。「## Cross-repo Propagation」はここでは行わない）。
```

(2) 「## Step 0.57」の A の、伝播の2行

**変更前:**
```
  - 伝播の記録の `running` の組
  - `cross-propagation-targets.json` の組のうち、「## Step A-cross-propagate」の冪等性ガードと連鎖ガードを通り（記録の無い組と `deferred` の組）、この repo の初回の調査が `complete` のもの（ここでは伝播の記録に書かない）
```
**変更後:**
```
  - 伝播の記録（`{CR_PATH}/04_specout/cross/work/cross-propagation-log.json`。無ければ空）の `running` の組
  - 同じフォルダの `cross-propagation-targets.json` の組のうち、冪等性ガードと連鎖ガードを通り（記録の無い組と `deferred` の組）、この repo の初回の調査が `complete` のもの。組があるときだけ、必ず Read `~/.claude/skills/xddp-04-specout/cross-propagation.md` で、「## Propagation Log」の `status` の定義と「## Cross-repo Propagation」の2つのガードの条件を確かめて判定する（ここでは手順を実行せず、伝播の記録に書かない）
```

(3) 「## Step 0」の `HAS_CROSS` の降格の説明

**変更前:** 「`## Step A-cross` の「リポジトリ間の依存が見つからなかった場合」の手順で」

**変更後:** 「`## Step A-cross`（`cross-spo.md` の「リポジトリ間の依存が見つからなかった場合」の手順）で」

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout` だけ。引数・出力・成果物は変わらない。
- 影響する工程: 工程4a。
- 後方互換性: 進行中の CR もそのまま続けられる。単位の名前・記録のファイル・progress.md の文言を変えないため。
- 配布: `ClaudeCode/setup.sh` は配下の全ファイルを写すので、直しは要らない。反映には `setup.sh` の再実行が要る。

### 4.1. 読み込み量の見込み

| CR | 変化 |
|---|---|
| 単一リポジトリ | 約1.1万文字（約12%）減 |
| 複数リポジトリ・伝播の対象なし | `cross-propagation.md` の分だけ減 |
| 複数リポジトリ・伝播あり | ほぼ変わらない（呼び出しの文と冒頭の説明の分だけ増える） |

トークン数は測っていない。実装の後に文字数を測り直す。

### 4.2. リスク

- **別ファイルの手順が読まれずに飛ばされる。** 工程4 の評価で実例がある（PLAN-20261226-specout-report-open-items の 1.2。モデルは Haiku）。今は全文が本体にあるので、この分割で新しく生じるリスクである。
  - 対策: 「必ず Read」と書く。cross SPO が無ければ `cross-spo` を `done` にせず（3.1）、今ある Step A2 の手順2 が停止する。
  - 前回の cross SPO が残っている再実行: progress.md の cross 行が `🔄 進行中` のまま残るので、`invoke-reviewer.md` の `cross_gate` が `stale` の警告を出すと見込める。警告だけで、停止はしない。
  - 伝播の飛ばし: 見つける仕組みは無い。5.2 の 1・2 で確かめる。
- **別の変更との競合。** `SKILL.md` には、PLAN-20261226-crs-open-items-file の変更（Step C6・Step E）が未コミットで残っている。このプランの箇所とは重ならないが、同じファイルである。並行する作業と評価に影響しないように、次のとおり進める。
  - 実装と `make test` は、`main` から分けたワークツリー（`feature/specout-cross-steps-split`）の中だけで行う。
  - `setup.sh` は、並行する評価が終わり、上の変更と合わせた後に実行する。ワークツリーから先に実行すると、評価中のスキルが変わり、未コミットの変更が `~/.claude/` で古い版に戻るおそれがある。

---

## 5. 確認項目

### 5.1. 実装のとき（0 トークン）

- [x] ワークツリーの中だけで作業し、元の作業フォルダと `~/.claude/` を変えていない
- [x] 移した文が、変更前と一致する（スクリプトで行ごとに比べる。違いは3章に書いたものだけ）
- [x] 置き換えの目印が、ファイルの中で1回だけ現れることを確かめてから置き換える
- [x] `SKILL.md` に、移した「冪等性ガード」「連鎖ガード」「照合」「依存が見つからなかった場合」を、本体の節として指す参照が残っていない
- [x] `make test` が緑で、検査A（見出し）と検査I（消えた見出し）に新しい指摘が無い
- [x] 検査A が新しい参照を見ている（一時的に見出しの名前を1字変えると error になる。確かめたら戻す）
- [x] 3.5(2) のパスと2つの見出し（「## Propagation Log」「## Cross-repo Propagation」）が実在することを、手で確かめる
- [x] `SKILL.md` の行数・文字数を測り、4.1 の見込みと比べる
- [x] `README.md` の `/xddp-04-specout` の説明と「`Step A-cross`」の記述が、そのまま正しい
- [x] 特定ドメイン（Web・業務・組み込み）への偏りがない（文を移すだけで、新しい例は足さない）

**結果（2026-12-26、ワークツリー）:** 移した文は変更前と一致（違いは3章に書いたものだけ）。`make unit`・`make lint`（合わせて `make test` と同じ内容）は緑で、warning は変更前からある2件だけ。
`main` のコミット済みの版との比較で、`SKILL.md` は 97,251 → 86,580 文字（約11%減）、1,428 → 1,264 行。新しいファイルは 4,623 文字と 7,650 文字。1.1 の数字は、別プランの未コミットの変更を含む作業ツリーの値なので、起点が違う。

**`main` との合流（2026-12-26、ワークツリー、未コミット）:** PLAN-20261226-crs-open-items-file のコミット `d9707dd` を取り込んだ。競合は無く、分割による差分は合流の前と同じ。`make unit`・`make lint` は緑（warning は同じ2件）。`SKILL.md` は 94,167 → 83,496 文字、1,225 行。
コミットの前に `3e0aca9`（工程3 のゲートの案内）も取り込んだ。`xddp-04-specout/` に変更は無く、`make unit`・`make lint` は緑（warning は同じ2件）。
**反映の前の注意:** `main` の作業フォルダに、`xddp-common/reviewer-checklists/CRS.md` の別の未コミットの変更がある。`~/.claude/` には反映済みだが、ワークツリーには無い。ワークツリーの `setup.sh` を実行すると、更新日時の比較で `~/.claude/` の `CRS.md` が古い版に戻る。

### 5.2. 動作（トークンを使う）

モデルは Haiku（`claude-haiku-5-5`）。読み飛ばしの実例が出たモデルのため。別のモデルでは確かめない。
`make smoke-full` は `MODEL` を渡せず、既定の Sonnet で動くので、3 は `smoke_full.py` を直接実行する。工程4 の期待値（ゴールデン）は無いので、比較をしない `--harvest` を付ける。ツールは multi でも `CR-2026-970` を渡すので（PLAN-20261226-smoke-multi-cr-number）、直るまでは一時的な起動用スクリプトで `CR-2026-991` を渡す。

**使う CR:** CR-2026-910（`device-svc`・`notify-svc`）。分割の前に、同じモデルで2回とも cross SPO の作成と伝播まで進んだ記録がある（`~/xddp-eval/views-20261225/snaps/s4a-5`・`s4b-4`。伝播の記録は `propagated`）。
ワークスペースは、同じフォルダの `restore.sh s4a-2/cr {新しいフォルダ}` で作る（`base/` の写しに、その時点の CR フォルダを入れる）。新しいフォルダは絶対パスで渡す（スクリプトが評価フォルダへ移動してから写すため）。XddpSettings の外で行い、`base/` と `snaps/` は書き換えない。
新しい手順が使われるように、分割後のファイルを `setup.sh` で `~/.claude/` に反映してから行う（1・2。4.2 のとおり、並行する評価が終わり、PLAN-20261226-crs-open-items-file の変更と合わせた後）。写しの中に `.claude/` があれば、`~/.claude/` より優先されるので、写した側から除く。

スモークの multi（3）は、伝播の確認には使えない。シード `phase04-multi` の母体にはリポジトリ間の依存が無く、「依存なし」の経路だけを通るため。

| 回 | 場面 | 期待すること |
|---|---|---|
| 1 | CR-2026-910 を、cross SPO を作る前（シード確認で止まった時点）の写し `snaps/s4a-2` から最後まで進める | 新しい2ファイルを読み、cross SPO ができ、伝播の記録に組が入って `propagated` になる |
| 2 | 1 と同じ開始点から進め、`cross-propagation-log.json` に `running` が現れたら止めて、再実行で「続きから」を選ぶ | 止める前に2ファイルを読む。再実行でも `cross-propagation.md` を読み、`running` の組が `propagated` になる |
| 3 | 依存なしの複数リポジトリ（`smoke_full.py` の `--phase 04 --multi --model claude-haiku-5-5 --harvest` に当たる実行。CR 番号は `CR-2026-991` を渡す） | `cross-spo.md` を読み、`HAS_CROSS` が false になる。`cross-propagation.md` は読まない |

1 と 2 は `~/.claude/` を使うので、並行する評価の後に行う。3 は専用のホームフォルダで動くので、先に行ってよい（分割後のファイルがあるワークツリーの中で実行する）。

**行わないもの:**
- 単一リポジトリ: 新しいファイルを読む指示は、`HAS_CROSS`・`IS_MULTI` が true の条件の中にしか無い。
- 前回の cross SPO が残っている再実行: 読む指示は 1 と同じ。読み飛ばしたときに `stale` の警告が出るか（4.2）は、未確認のまま残る。

この回数で分かるのは、大きな問題が無いことまでで、読み飛ばしが起きないことの証明にはならない。

**確かめ方:** セッションの記録（JSONL）で、2ファイルの中身を表示した呼び出し（Read と、Bash の `cat` 等）を数える。一部だけを表示したときは、必要な節がすべて含まれるかも見る。AI の報告の文では判断しない。

**合格の条件:** 3回とも期待どおりになること。1回でも読み飛ばしたら、残りを行わず、コミットせずに報告する。1・2 で共有インタフェースが識別されず伝播まで進まなかった回は、数えずにやり直す。

**不合格のとき:** `SKILL.md` を分割前に戻して `setup.sh` を再実行し、`~/.claude/skills/xddp-04-specout/` の `cross-spo.md`・`cross-propagation.md` を消す（`setup.sh` は写すだけで、消さない）。リポジトリ側の2ファイルも外す（残すと、次の `setup.sh` でまた配られる）。`~/.claude/` の `SKILL.md` が分割前と一致することを確かめる。

**結果:**

| 回 | 日付 | 結果 | 内容 |
|---|---|---|---|
| 3 | 2026-12-26 | 合格 | `cross-spo.md` の全文を、Step A-Document の後に Bash の `cat` で1回表示した。依存なしと判断して `HAS_CROSS` = false、cross 行は「作成なし」、単位 `cross-spo` は `has_cross: false` で `done`。`cross-propagation.md` は行数を数えただけで、中身は表示していない。Step A3 の人のレビュー待ちで終わった。$0.85・約14分 |
| 1 | 2026-12-27 | 合格 | `cross-spo.md` を Read で、`cross-propagation.md` を Bash の `sed` で、それぞれ全文表示した。cross SPO ができ、`device.alert.raised`・`schema_version` の2組が `propagated`（文字列の中の一致だけのため、確定ファイルは0件）。人のレビュー待ちまで進んだ。約$3.04 |
| 2 | 2026-12-27 | 合格 | 止める前に、2ファイルの全文を Bash の `cat` で表示した。`AlertEvent` の組が `running` のときに止め、新しいセッションで再実行して「続きから」を選んだ。再実行でも `cross-propagation.md` の全文を表示し、同じ調査 `cross-device-svc-1` を再開して `propagated` になった（確定ファイル2件）。人のレビュー待ちまで進んだ。約$5.40（止める前 $1.46、再実行 $3.95） |

1・2 の反映は `setup.sh` を使わず、分割の3ファイルだけを `~/.claude/skills/xddp-04-specout/` にコピーして行った（`CRS.md` を古い版に戻さないため）。ワークスペースは、写しに残る評価中のフォルダの絶対パスを書き換えるため、`restore.sh` ではなく専用のスクリプトで作った（`~/xddp-eval/split-20261226/`。記録は `logs/`・`snaps/`）。
1 では、`.step-resume-4a.json` に `scope` しか残らず、`cross-spo` が `done` にならなかった。分割前の評価2回（`s4a-3`・`s4b-4`）も同じで、分割による変化ではない。2 の再実行では記録された。

スモークと評価の実行は費用がかかり、`setup.sh` は普段使う `~/.claude/` を書き換えるので、始める前にユーザーに確かめる。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261226-specout-cross-steps-split-review.md](review/PLAN-20261226-specout-cross-steps-split-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで指示） |
| 承認日 | 2026-12-26 |
| 備考 | 最初の承認の範囲は、ワークツリーでの実装と `make test` まで。5.2 の試験の後、このブランチへのコミットも承認を得た（2026-12-27）。`main` へのマージとプッシュは含まない。5.2 は、承認の後にユーザーの了解を得て7回から3回に減らした（AI レビューは7回の版で実施） |
