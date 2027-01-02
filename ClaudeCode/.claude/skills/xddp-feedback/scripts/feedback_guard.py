#!/usr/bin/env python3
"""
feedback_guard.py — /xddp-feedback code の、承認の後の手順の抜けを止める Claude Code のフック

`xddp-feedback/SKILL.md` のフロントマターの `hooks:` が呼ぶ。入力はフックの JSON（stdin）で、`hook_event_name` で分ける。
見るのは、`feedback_approval.py` の approve（確認項目の報告）と items（CRS に足す項目の一覧）が、人に示されたかどうか。

  PostToolUse・PostToolUseFailure（Bash）
      出力に approve・items の「…の全文: {絶対パス}」の行があれば、同じフォルダの JSON（guard.json・feedback-items-guard.json）を
      状態に読み込む。approve の後は、CRS を書く前に一覧への返事が要る。一覧が空なら要らない
  PreToolUse（Edit・Write・Agent）
      返事がまだのとき、その CR の CRS の編集と xddp-spec-writer-agent の起動を `ask`（人に許可を尋ねる）にする
  Stop
      まだ示していない行が最後の返答に全部あるかを見る。無ければ1回だけ返答を終えさせない。次も無ければ、止めずに
      ファイルの場所を人に直接示す
  UserPromptSubmit
      一覧を示した後の人の返事なら、返事ありとする。`/xddp-` で始まるコマンドなら状態を消す。
      サブエージェントの報告・別のセッションからの連絡は返事とみなさない

状態: {一時フォルダ}/xddp-feedback-guard/{session_id}.json。スキルが終わった後もフックは会話の終わりまで動くので、状態が無ければ何もしない。
  {"wait": {"cr", "crs"}|null, "pending": {ファイル: [まだ示していない行]}, "items_file": 一覧のファイル|null, "blocked": bool}

終了コード: いつも 0（フックの失敗で作業を止めない。失敗は systemMessage で人に示す）。
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

MARK_RE = re.compile(r"^(確認項目の報告の全文|CRS に足す項目の一覧の全文): (.+?)\s*$", re.M)
GUARD_FILES = {"確認項目の報告の全文": ("final.md", "guard.json"),
               "CRS に足す項目の一覧の全文": ("feedback-items.md", "feedback-items-guard.json")}
NOT_HUMAN = ("<task-notification>", "<agent-message")
SPEC_WRITER = "xddp-spec-writer-agent"


def state_path(session_id: str) -> Path:
    return Path(tempfile.gettempdir()) / "xddp-feedback-guard" / (re.sub(r"[^\w-]", "_", session_id) + ".json")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def save(path: Path, state: dict) -> None:
    if not state["wait"] and not state["pending"]:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def norm(line: str) -> str:
    return re.sub(r"^[\s>]+", "", line).rstrip()


def on_output(d: dict, path: Path):
    res = d.get("tool_response")
    text = d.get("error") or (res.get("stdout") if isinstance(res, dict) else res) or ""
    for label, file in MARK_RE.findall(text if isinstance(text, str) else ""):
        md, guard = GUARD_FILES[label]
        file = Path(file)
        if file.name != md or not file.with_name(guard).is_file():
            continue
        data = json.loads(file.with_name(guard).read_text(encoding="utf-8"))
        st = load(path) or {"wait": None, "pending": {}, "items_file": None, "blocked": False}
        st["blocked"] = False
        if st["items_file"]:   # 前の一覧は、新しい approve・items で無効になる
            st["pending"].pop(st["items_file"], None)
            st["items_file"] = None
        st["wait"] = {"cr": data["cr"], "crs": data["crs"]}
        if data["lines"]:
            st["pending"][str(file)] = data["lines"]
        if data["kind"] == "items":
            if data["lines"]:
                st["items_file"] = str(file)
            else:
                st["wait"] = None
        save(path, st)


def on_tool(d: dict, path: Path):
    st = load(path)
    if not st or not st["wait"]:
        return None
    wait, inp = st["wait"], d.get("tool_input") or {}
    if d.get("tool_name") == "Agent":
        prompt = str(inp.get("prompt", ""))
        m = re.search(r"^\s*CR_NUMBER:\s*(\S+)", prompt, re.M)
        hit = str(inp.get("subagent_type", "")).split(":")[-1] == SPEC_WRITER and (not m or m.group(1) == wait["cr"])
    else:
        target = Path(str(inp.get("file_path", "")))
        hit = (Path(d.get("cwd") or ".") / target).resolve() == Path(wait["crs"]).resolve()
    if not hit:
        return None
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "ask",
        "permissionDecisionReason": f"CRS に足す項目の一覧への返事がまだありません（{wait['cr']}）。このまま CRS を書いてよければ許可してください。"
                                    "拒否したときは、/xddp-feedback の Step 3 のとおり、一覧を示して返事を待ちます。"}}


def on_stop(d: dict, path: Path):
    st = load(path)
    if not st or not st["pending"]:
        return None
    shown = {norm(x) for x in str(d.get("last_assistant_message") or "").split("\n")}
    left = {}
    for file, lines in st["pending"].items():
        lost = [x for x in lines if norm(x) not in shown]
        if lost:
            left[file] = lost
    st["pending"] = left
    out = None
    if left:
        where = "、".join(f"{f}（{len(x)} 行）" for f, x in left.items())
        if st["blocked"]:
            st["pending"] = {}
            out = {"systemMessage": f"⚠️ 人に示す行が返答から抜けています。次のファイルを直接確かめてください: {where}"}
        else:
            out = {"decision": "block", "reason":
                   f"人に示す行が、この返答に出ていません: {where}。ファイルを読み、抜けた行を、言い換えず・縮めず・"
                   "コードブロックで囲まずに、そのまま示してから返答を終えてください（CRS に足す項目の一覧なら、示して返事を待つ）。"}
    st["blocked"] = bool(left) and not st["blocked"]
    save(path, st)
    return out


def on_prompt(d: dict, path: Path):
    prompt = str(d.get("prompt") or "").lstrip()
    if prompt.startswith("/xddp-"):
        path.unlink(missing_ok=True)
        return
    st = load(path)
    if not st or any(x in prompt for x in NOT_HUMAN):
        return
    st["blocked"] = False
    if st["items_file"] and st["items_file"] not in st["pending"]:
        st["wait"] = st["items_file"] = None
    save(path, st)


HANDLERS = {"PostToolUse": on_output, "PostToolUseFailure": on_output, "PreToolUse": on_tool, "Stop": on_stop,
            "UserPromptSubmit": on_prompt}


def main() -> int:
    try:
        d = json.load(sys.stdin)
        handler = HANDLERS.get(d.get("hook_event_name"))
        out = handler(d, state_path(str(d["session_id"]))) if handler else None
    except Exception as e:  # フックの失敗で作業を止めない
        out = {"systemMessage": f"⚠️ xddp-feedback のフックが失敗しました（作業は続けます）: {type(e).__name__}: {e}"}
    if out:
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
