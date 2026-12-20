# ADR-0051: CRS で書き換えた SP の下流を AI が直し、リポジトリ間に及ぶ書き換えは約束（cross DSN）から直す

Status: Accepted
Date: 2026-12-20

## Context

- ADR-0050（第一弾）は、CRS で書き換えた SP の下流の場所を人に示すだけで、下流は AI が直さなかった。人が直すか、該当工程をやり直す必要があった。工程6 のやり直しは CHD の手直しを消す。
- cross DSN はリポジトリ間の約束（インタフェースの定義・提供と消費のリポジトリ・実装の順序）で、cross の CHD はそこから作る要約（§1 実装依存関係・§2 インタフェース変更サマリ）。どちらも SP-ID の欄を持たず、第一弾の `scan` では場所として挙がらない。
- cross DSN・cross の CHD は工程5・6 のスキルが直接書く（fixer のエージェントが無い）。repo の DSN は cross DSN を、designer は cross の CHD を参照資料として受け取り、約束に合わせる（API-first）。
- 「## Cross Artifact Review」は工程の状態を 🔄 にし、レビュー回数 1 で呼ぶ初回のレビューのもの。レビューの後に直した成果物は「## Final Review Pass」（`last_round + 1`）にかける。
- `/xddp-feedback` の2回目の呼び出し（CRS への反映の後）は、CRS に入れる項目が無ければ呼ばれない。
- 足した SP の派生（ADR-0049）は、designer・test-writer・coder の部分のモードと「## Final Review Pass」で、人が選んだ SP の分だけを直す形を既に持つ。

## Decision

- 書き換えた SP の問いかけに「AI に直させる」を足す。人が選んだ SP の分だけ、repo の CHD（designer `REVISE_SP_IDS`）→ TSP（test-writer `REVISE_SP_IDS`）→ 工程7 より後のコード（coder `REVISE_SP_IDS`）を同じ呼び出しの中で続けて直し、CHD・TSP は「## Final Review Pass」にかける。直せた（または直す必要がないと報告された）(下流, SP) だけ記録を進める。工程7 の始めではコードを、工程9 の始めでは TSP を直さない（それぞれの工程が作り直す）。
- リポジトリ間の構成では、約束から直す（ユーザーが選んだ）。共通プロシージャが SP の差分・cross DSN・cross の CHD・cross SPO・その SP の CHD の場所を読み、リポジトリ間のインタフェースに「及ぶ」「及ぶと確認できなかった」「判断できない」のどれかにまとめ（「及ばない」とは書かない）、人に cross を直すかを尋ねる。直すと答えた変化を cross DSN（§3・必要なら §4・§1・§5）→ cross の CHD（§1・§2 の変えたインタフェースの行）の順に直接直し、それぞれ「## Final Review Pass」にかける。その後、変えたインタフェースを書いた repo の CHD のファイルを designer `REVISE_INTERFACES`（`CROSS_CONTRACT` = cross DSN）で約束に合わせ、cross の TSP はインタフェースの単位（test-writer `REVISE_INTERFACES`）で直す。
- 約束を直すかは影響が repo をまたぐので、LLM の判断だけで決めない（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」）。依存の循環を生む変化・REQ の制約条件から外れる変化は cross DSN に入れず、人の判断を求め、その SP の cross の記録は進めない。repo の CHD に渡すのは cross DSN に入れた変化だけ。
- 約束を変えたインタフェースの設計が無い repo には、AI は SP も設計も足さず、人に CRS に SP を足すか確かめるよう伝える（SP を足すのは要求を決めること）。
- repo の CHD を直した後の §6 の差分（`chd-diff`）は、約束の外のリポジトリ間インタフェースの変化の可能性として知らせるだけにする（直さない）。当初案の「repo の CHD §6 の差分から cross の CHD を逆向きに直す」は、約束 → 要約 → 各 repo の向き（API-first）に反するので採らない。
- repo の DSN は方式検討の記録なので直さない。
- `dsn:cross`・`chd:cross`・`tsp:cross` は直した後に今の本文で記録する（`--from` で写すと古い sha のままになり、直した下流がまた挙がる）。人が「cross は直さない」と答えた SP も記録する。
- 退避（`backup`）、CHD §4・§6 の行の直す前と後の差分（`chd-diff`）、直した SP の TM の行の作り直し（`tm-sync`）は決定的な処理なので `crs_rewritten_refs.py` に置く。退避の実装は `md_tables.backup_files` として `crs_added_refs.py` と共有する。
- 書き換えた SP の直しは `INCLUDE_ADDITIONS` によらず、どの呼び出しでも行う。直した版数は 0.1 上げる（どの呼び出しも、その成果物のレビューの後）。

## Consequences

- 書き換えた SP の CHD・TSP・コードと、cross DSN・cross の CHD・TSP を AI が直せる。人のレビューはやり直さない（報告で知らせる）。
- リポジトリ間の構成では、書き換えた SP が約束に及ぶかを AI がまとめ、人が決めてから cross DSN → cross の CHD → repo の CHD の順に直す。人の問いかけが1つ増える。
- AI のまとめの見落としは、repo の CHD を直した後の §6 の差分で「約束の外のリポジトリ間インタフェースの変化の可能性」として報告される（直さない）。
- 約束を変えたインタフェースの設計が無い repo には、AI は SP も設計も足さない。
- 約束に合わせて直した、CRS が変わっていない SP の TSP・コードも直すが、記録は進めない。
- repo の DSN は直さないので、直した cross DSN と食い違いうる（報告に出す）。
- 直した CHD の一緒に直す候補・回帰の行は書き直さない（`/xddp-06-design {CR} regression` を勧める）。
- designer が「直す必要がない」と判断した SP は、CHD・TSP・コードの記録が進む（`PROPAGATION_NOTE` に残る）。
- 直した成果物のレビューファイルのレビュー回数が1つ増える。
