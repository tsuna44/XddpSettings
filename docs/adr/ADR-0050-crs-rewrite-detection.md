# ADR-0050: CRS で書き換えた SP を、下流ごとの記録と照らして見つける

Status: Accepted
Date: 2026-12-20

## Context

- ADR-0049 では、書き換え（同じ ID で SP の内容を変える）を見つけず、spec-writer が自分で書き換えた要素を報告の「書き換えた要素」に書き、5つのスキル（工程4b・5・6、`/xddp-feedback`、`/xddp-investigate`）が DSN・CHD の有無と経路で条件をつけて人に案内するだけにした。
- そのため次が見つからなかった: 人が CRS を直接編集した書き換え、`/xddp-revise {CR} req` の書き換え、Review Loop の fixer（MODE=fix）の書き換え、複数 repo の CR で根拠の repo 以外の CHD への影響（cross の CHD・DSN が出どころの書き換えを含む）、CHD・コードが出どころの書き換えの下流の TSP。
- 下流を作った時点の SP の本文の記録は無かった。`xddp_gate_snapshot.py` はファイルごとの SHA-256 を Human Review Gate のために取るだけで、SP の単位ではない。
- `crs_model.parse_crs_md` は SP の各項目を `- **X：** ` の行の1行目だけ読む。続きの行は読まない。
- 下流の作り方: 工程5 は cross DSN を cross/SPO から、repo ごとの DSN を CRS・SPO から作る。工程6 は cross CHD を cross DSN から、repo ごとの CHD を CRS・DSN から作る。工程7 の coder は CHD からコードを書く（CRS を渡さない）。工程9 の test-writer は CHD と CRS から TSP を作る。
- 工程5 Step C の根拠の書式 `DSN §X [cross]` は、repo ごとの DSN の項目に repo を書かなかった。

## Decision

- 下流 × repo ごと（`dsn:{repo}`・`chd:{repo}`・`tsp:{repo}`・`code:{repo}`。cross を含む。`code:cross` は無い）に、下流を作った時点の SP の本文を記録する（`03_change-requirements/work/crs-rewrites/records.json`）。共通プロシージャ「## Propagate CRS Changes」の呼び出しのたびに `crs_rewritten_refs.py scan` が今の CRS と照らし、本文が変わった SP と、全 repo・cross の下流の場所（DSN の行、CHD §2・§3・§4・§7、TSP §4.1 の行と TC、コードの変更ファイル・シンボル）を挙げる。削除・追加と同じ1つの問いかけで示す。
- 記録は下流を作る手順の始め（生成の直前）に取る。工程の終わりでは取らない（工程6 Step C で repo-a の CHD から書き換えた SP を、repo-b の CHD でも反映済みにしてしまうため）。
- CRS から作る下流（`dsn:{repo}`・`chd:{repo}`、cross/SPO から作る `dsn:cross`）は今の CRS の本文を記録する。上流の成果物から作る下流は、上流の下流の記録を写す: `chd:cross` ← `dsn:cross`、`code:{repo}`・`tsp:{repo}` ← `chd:{repo}`、`tsp:cross` ← `chd:cross`（写す元に記録の無い SP は今の本文）。今の CRS を記録すると、古い上流から作った下流が「反映済み」になり挙がらないため。TSP は CRS も読むが、CHD が古ければ TSP の該当部分も古いとみなす。
- 出どころの下流の記録は、呼び出し元が spec-writer の報告の「書き換えた要素」と「追加した要素」の SP の根拠を `SP_ORIGINS` で渡し、スクリプトが根拠から下流を決めて、その下流の記録だけを今の本文に進める（出どころの下流は書き換えの内容を既に持つ）。根拠を読むのは決定的な処理なのでスクリプトにする。そのため工程5 Step C の根拠を `DSN §X [{repo}]`・`[cross]` にした。
- 人が「直した・直す必要はない」を選んだ (下流, SP) の記録を今の本文に進める。見送りは今の本文の sha とともに記録し、本文がまた変われば見送りを効かせない。工程7・9・10 の始め（`CAN_DEFER: false`）では見送れず、「工程を止める」を選べる。AI は「影響なし」と決めない（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」）。
- 記録の無い下流（この仕組みより前に作った下流）は、今の CRS を記録して比べず ⚠️ を残す。記録のある下流に記録の無い SP が現れたら、今の本文を記録して1行の注記で示す（⚠️ にすると、ふつうの経路でも出て読み流されるため）。既存の CR 向けの移行手順は作らない。
- 比べるのは SP だけ（タイトル・Before・After・仕様・理由。続きの行を含む）。備考・懸念・検討事項・ステータスは比べない。UR・SR・TM は見ない。本文は CRS「## 2.」の SP の行から、次の SP の行・見出し・仕様グループの太字行・水平線の手前まで切り出す。
- 書式だけの違いをそろえてから比べる（NFKC、`**`・`__`・`` ` ``・`~~` を除く、行頭のリストの記号とインデントを除く、空白を詰める、空の行を除く）。`/xddp-excel2md` や LLM による CRS 全体の書き直しで書式が変わると、触っていない SP までまとめて挙がるため。言い回しの変化は意味が変わったかをスクリプトでは決められないので挙げ、人が「直す必要はない」を選べるようにする。
- 第一弾では下流を AI が直さない（人が直すか、該当工程をやり直す）。designer・test-writer・coder の書き換えのモードは第二弾で検討する。
- 段階0 の5つのスキルの条件つきの案内は、この検出に置き換える。spec-writer の報告の「書き換えた要素」は残し、スキルは一覧として示すだけにし、その根拠を出どころの記録に使う。
- CHD の §3 の SP 節・§4 の行の読み取りを `md_tables.py` の公開の関数（`chd_sp_sections`・`chd_sec4_rows`）にし、`crs_added_refs.py` と共有する（`chd_files.py` に置くと `md_tables.py` との import が循環する）。

## Consequences

- 人の直接の編集・`/xddp-revise req`・MODE=fix の書き換え、複数 repo・cross の下流への影響、CHD が出どころの書き換えの TSP・コードへの影響が見つかる。
- 下流に ID が現れない影響（DSN が ID を書かずに述べた等）は見つからない。
- 記録の無い下流は比べない（それより前の書き換えは見つけられない）。
- 書式だけの変化（太字・バッククォート・全角/半角・空白・リストの記号）は挙げない。言い回しの変化は誤字の直しを含めて挙げる（spec-writer は誤字だけの直しを「書き換えた要素」に書かないので、出どころの下流でも記録が進まず挙がる。人が「直す必要はない」を選べば止む）。単独の `*`・`_` の有無だけの違いは挙がる。
- 出どころの記録を進めると、その下流について spec-writer より前に人が行った書き換えも反映済みになる。
- TM・UR・SR は見ない。`/xddp-sync-design`（コードから DSN を作り直す）は記録を取らない。
- DSN から CHD への影響（DSN の書き換えが repo の CHD に及ぶか）は CRS の書き換えとしてしか見ない（`chd:{repo}` は CRS から作るので `dsn:{repo}` を写さない）。
- CHD の書き換えを見送ったまま TSP・コードを作ると、TSP・コードも書き換えとして挙がり続ける。
- 共通プロシージャの呼び出しごとに `scan` が1回増える（読むだけ）。消えた ID・足した SP が無くても、書き換えた SP があれば問いかけが出る。
- 下流の直しは人が行う（第二弾で AI の直しを検討する）。
- 人が選んだ SP の下流（CHD・TSP・コード、cross DSN・cross の CHD・TSP）を AI が直す仕組みは ADR-0051 で足した（第二弾）。
