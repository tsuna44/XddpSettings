# scratch-workspace（回帰テスト用フィクスチャ）

PLAN-20260619-a01-split-long-skills（`xddp-11-specs`／`xddp-close` のエージェント分割）の動作検証用に作成した、
合成XDDPワークスペース。完了済みCR（CR-2026-900）が1件入っている。

## 構成

- `xddp.config.md`: REPOS に `device-svc`／`notify-svc`（マルチリポジトリ・HAS_CROSS=true）
- `device-svc/`・`notify-svc/`: 母体の合成コード（Python 標準ライブラリのみ。device-svc 10モジュール・15テスト、
  notify-svc 9モジュール・12テスト）。`.git` は含めない。モジュールの一覧は各ディレクトリの `README.md` を参照
- `xddp-fullrun-req.md`: 通し評価（フルパイプライン実行）の固定の要求書
- `xddp/CR-2026-900/`: 合成CR。CRS（UR×3, SP×9）・SPO（device-svc/notify-svc 各6モジュール＋cross）・
  CHD（cross に breaking:true のインタフェース変更を含む）・TRS（NG×1）を手作業＋AIで作成
- `xddp/lessons-learned.md`: LL×4（repo: device-svc/notify-svc/cross/unknown を1件ずつ含む）
- `baseline_docs/`: `/xddp-close` 完了後の状態（AI_INDEX.md・各repoのspecs/crs/test/knowledge）

CR-2026-900 の成果物と `baseline_docs/` は、母体を合成コードに置き換える前に作ったもので、母体と名前が合わない箇所がある。
`read_sensor()`（今は `SensorReader.read`）・`register_device()`・`generate()`・`THRESHOLD_HIGH`・`add_label`・`remove_label` は母体に無い。
閾値の比較も、`baseline_docs/` の知見は「`>=` に修正済み」とするが、母体の `sensor_reader.py` は `>`（同値では発火しない）。
完了済みの参考データなので直さない。

## このフィクスチャで実機確認済みの項目

- `xddp-specs-uc-agent`／`xddp-specs-mod-agent`（CRS/SPOからの仕様生成、CHD欠落検出）
- モジュール数>10のコンテキスト圧迫チェック発火
- Step GATE/Step D での保留事項集約表示（廃止候補・破壊的変更・要確認LL等）
- **`xddp-close-promote-agent` の部分失敗検出**（`baseline_docs/notify-svc` を一時的にファイル化してENOTDIRを誘発し、
  notify-svcのみ失敗・device-svcは成功という結果が正しく記録され、Step Dが「全repo成功」と誤報告しないことを確認）
- `xddp-close-knowledge-agent`（project-rulebook upsert・code-knowledge昇格、C3.5/C3.6の責務分離）

## 未確認の項目（今後の回帰テストで使える）

- UR>20 / モジュール>10 での実際の分割実行（RESUME_UR_LIST/MODULE_SCOPEへの非空値の伝達）
- 分割実行継続マーカーをまたぐ複数セッション実行（再確認する場合はフィクスチャを作り直すか、
  本フィクスチャで複数パスのCRを新規作成してシミュレートする）
- 並行CR競合シナリオ（Step C0-4: OVERLAP_FILES）— `baseline_docs` をgit管理下に置けば再現可能

シングルリポジトリ構成（IS_MULTI=false）は `scratch-workspace-min/single/` で軽量に確認できる。

## 実行の準備

このフィクスチャでスキルを動かすときは（通し評価・部分実行とも）、このディレクトリの中では行わず、XddpSettings の外に写して行う。
中で `git init` すると、XddpSettings の中に入れ子のリポジトリができ、成果物もフィクスチャに混ざるため。
次を XddpSettings の直下で実行する。`YYYYMMDD` は実行日に置き換え、まだ無いディレクトリを指定する。

```
RUN=~/xddp-eval/fullrun-YYYYMMDD
mkdir -p "$(dirname "$RUN")"
cp -R test-fixtures/scratch-workspace "$RUN"
for r in device-svc notify-svc; do
  (cd "$RUN/$r" && git init -b main && git add -A && git commit -m "baseline" \
    && python3 -m unittest discover -s tests -t .)
done
cd "$RUN"
```

各 repo のテストが通ることを確かめてから、スキルを実行する。

## 再実行する場合

写した先で、`/xddp-11-specs CR-2026-900` や `/xddp-close CR-2026-900` を再実行できる。
CR-2026-900 は完了済みなので、新規CRを作って試すか、`xddp/CR-2026-900/progress.md` の工程11 の行を `⬜ 未着手` に戻し、
「## CR クローズ」の節を消してから再実行する。

`/xddp-close CR-2026-903` は、昇格の部分失敗の確認に使う。写した先で `baseline_docs/notify-svc` を `notify-svc.bak` に改名し、
同じ名前の空のファイルを置いてから実行すると、notify-svc だけが失敗する。前回の記録と取り違えないように、
`xddp/CR-2026-903/progress.md` の「## CR クローズ」の節を消してから実行する。

このフィクスチャの `xddp/latest-specs/` を直したときは、CR-2026-903 の基準（`.latest-specs-baseline.json`）も作り直す。
XddpSettings の直下で次を実行し、出力が `"created": true` であることを確かめる:

```
F=test-fixtures/scratch-workspace/xddp
T=$(mktemp -d)
cp -R "$F" "$T/xddp"
rm -r "$T/xddp/latest-specs/device-svc/verify-stub-903" "$T/xddp/latest-specs/notify-svc/verify-stub-903"
rm -f "$T/xddp/CR-2026-903/.latest-specs-baseline.json"
python3 ClaudeCode/.claude/skills/xddp-11-specs/scripts/spec_changes.py snapshot --xddp-dir "$T/xddp" --cr CR-2026-903
cp "$T/xddp/CR-2026-903/.latest-specs-baseline.json" "$F/CR-2026-903/"
```
