#!/usr/bin/env bash
# setup.sh — Copy .claude/* to ~/.claude/: copy files missing in ~/.claude, overwrite files whose
#            source is newer (mtime), and skip the rest.
#            Files that a previous run installed and that no longer exist in the source are removed
#            (recorded in ~/.claude/.xddp-setup-manifest; files edited after the install are kept).
#            Also removes old XDDP files installed before the manifest existed (fixed lists below).

set -euo pipefail

SRC="$(cd "$(dirname "$0")/.claude" && pwd)"
DEST="$HOME/.claude"
MANIFEST="$DEST/.xddp-setup-manifest"  # one line per installed file: "<cksum> <size> <relative path>"

# --- Step 0: Remove old XDDP files that conflict with current numbering scheme ---
# These lists (Step 0 - 0.5) are for files installed before the manifest existed. Do not add newly
# deleted files here: Step 2 removes them.
OLD_XDDP_FILES=(
  "skills/xddp-specout-feedback.md"
  "skills/xddp-tm-generate.md"
  "skills/xddp-coding.md"
  "skills/xddp-verify.md"
  "skills/xddp-test-feedback.md"
  "skills/xddp-specout.md"
  "skills/xddp-testcase.md"
  "skills/xddp.01.req.start.md"
  "skills/xddp.02.req.review.md"
  "skills/xddp.03.spec.start.md"
  "skills/xddp.04.spec.review.md"
  "skills/xddp.05.design.start.md"
  "skills/xddp.06.design.review.md"
  "skills/xddp.07.code.start.md"
  "skills/xddp.08.code.review.md"
  "skills/xddp.09.test.spec.md"
  "skills/xddp.10.test.review.md"
  "skills/xddp.11.test.code.md"
  "commands/xddp.01.req.start.md"
  "commands/xddp.02.req.review.md"
  "commands/xddp.03.spec.start.md"
  "commands/xddp.04.spec.review.md"
  "commands/xddp.05.design.start.md"
  "commands/xddp.06.design.review.md"
  "commands/xddp.07.code.start.md"
  "commands/xddp.08.code.review.md"
  "commands/xddp.09.test.spec.md"
  "commands/xddp.10.test.review.md"
  "commands/xddp.11.test.code.md"

  # commands/ files (removed; skills/ now serves as slash commands directly)
  "commands/xddp.01.init.md"
  "commands/xddp.02.analysis.md"
  "commands/xddp.03.req.md"
  "commands/xddp.04.specout.md"
  "commands/xddp.05.arch.md"
  "commands/xddp.06.design.md"
  "commands/xddp.07.code.md"
  "commands/xddp.08.test.md"
  "commands/xddp.09.specs.md"
  "commands/xddp.close.md"
  "commands/xddp.excel2md.md"
  "commands/xddp.fill-rulebook.md"
  "commands/xddp.md2excel.md"
  "commands/xddp.review.md"
  "commands/xddp.revise.md"
  "commands/xddp.status.md"

  # Old flat skill files (replaced by skills/<name>/SKILL.md format)
  "skills/xddp.01.init.md"
  "skills/xddp.02.analysis.md"
  "skills/xddp.03.req.md"
  "skills/xddp.04.specout.md"
  "skills/xddp.05.arch.md"
  "skills/xddp.06.design.md"
  "skills/xddp.07.code.md"
  "skills/xddp.08.test.md"
  "skills/xddp.09.specs.md"
  "skills/xddp.close.md"
  "skills/xddp.common.md"
  "skills/xddp.excel2md.md"
  "skills/xddp.fill-rulebook.md"
  "skills/xddp.md2excel.md"
  "skills/xddp.review.md"
  "skills/xddp.revise.md"
  "skills/xddp.status.md"

  # Old templates directory files (dispersed to skills/xddp.templates/, skills/xddp.rules/, skills/xddp.md2excel/scripts/)
  "templates/00_progress-management-template.md"
  "templates/01_req-lite-template.md"
  "templates/01_req-template.md"
  "templates/02_req-analysis-memo-template.md"
  "templates/03_change-req-spec-template.md"
  "templates/04_specout-cross-module-template.md"
  "templates/04_specout-module-template.md"
  "templates/04_specout-template.md"
  "templates/05_design-approach-memo-template.md"
  "templates/06_change-design-document-template.md"
  "templates/07_test-specification-template.md"
  "templates/08_test-results-template.md"
  "templates/09_specification-template.md"
  "templates/10_improvement-backlog-template.md"
  "templates/crs_md2excel.py"
  "templates/interface-spec-template.md"
  "templates/lessons-learned-template.md"
  "templates/project-rulebook-cross-template.md"
  "templates/project-rulebook-repo-template.md"
  "templates/project-rulebook-template.md"
  "templates/review-template.md"
  "templates/xddp.arch.rules.md"
  "templates/xddp.coding.rules.md"
  "templates/xddp.config.md"
  "templates/xddp.design.rules.md"
  "templates/xddp.skill-template.md"

  # Removed: lite requirements template merged into 01_req-template.md (PLAN-20260712-simplify-req-template)
  "skills/xddp.01.init/templates/01_req-lite-template.md"

  # Orphaned from step-split before renaming (leftover from 番号のリナンバーとtest工程を設計と実行に分割, commit 985e3b8);
  # belongs to xddp.10.test-run, never cleaned from xddp.09.test after the split
  "skills/xddp.09.test/templates/08_test-results-template.md"

  # Renamed to match skill step number, old prefix removed (PLAN-20260717-priority4-b3b4)
  "skills/xddp.09.test/templates/07_test-specification-template.md"
  "skills/xddp.10.test-run/templates/08_test-results-template.md"
  "skills/xddp.11.specs/templates/09_cross-interface-schema-template.md"
  "skills/xddp.11.specs/templates/09_cross-interface-spec-template.md"
  "skills/xddp.11.specs/templates/09_cross-sequence-template.md"
  "skills/xddp.11.specs/templates/09_module-sequence-template.md"
  "skills/xddp.11.specs/templates/09_module-spec-template.md"
  "skills/xddp.11.specs/templates/09_module-state-machine-template.md"
  "skills/xddp.11.specs/templates/09_module-structure-template.md"
  "skills/xddp.11.specs/templates/09_overview-architecture-template.md"
  "skills/xddp.11.specs/templates/09_overview-crud-template.md"
  "skills/xddp.11.specs/templates/09_overview-data-model-template.md"
  "skills/xddp.11.specs/templates/09_overview-deployment-template.md"
  "skills/xddp.11.specs/templates/09_overview-dfd-template.md"
  "skills/xddp.11.specs/templates/09_overview-sequence-template.md"
  "skills/xddp.11.specs/templates/09_system-use-case-description-template.md"
  "skills/xddp.11.specs/templates/09_system-use-case-sequence-template.md"

  # 段階3で specout_bfs.py へ統合・削除（PLAN-20260714-p1-deterministic-scripting 段階3）。
  # 全サブコマンドは specout_bfs.py へ移管済み。片方だけ残すと削除済みモジュールを import しようとして
  # `python3 -m unittest discover` がエラーになるため、本体・テストを同時に削除する。
  "skills/xddp.04.specout/scripts/specout_checkpoint.py"
  "skills/xddp.04.specout/scripts/tests/test_specout_checkpoint.py"
)

cleaned=()
for rel in "${OLD_XDDP_FILES[@]}"; do
  old_file="$DEST/$rel"
  if [[ -e "$old_file" || -L "$old_file" ]]; then  # -L: also a link whose target is gone
    rm "$old_file"
    cleaned+=("$rel")
  fi
done

if [[ ${#cleaned[@]} -gt 0 ]]; then
  echo "✗ Removed old XDDP files (${#cleaned[@]}):"
  for f in "${cleaned[@]}"; do
    echo "    $f"
  done
  echo ""
fi

# --- Step 0.4: Remove stale XDDP agent files ---
OLD_XDDP_AGENT_FILES=(
  # Removed: old single-file latest-specs writer agent (replaced by inline SKILL.md logic)
  "agents/xddp-latest-specs-writer-agent.md"
)

cleaned_agents=()
for rel in "${OLD_XDDP_AGENT_FILES[@]}"; do
  old_file="$DEST/$rel"
  if [[ -e "$old_file" || -L "$old_file" ]]; then  # -L: also a link whose target is gone
    rm "$old_file"
    cleaned_agents+=("$rel")
  fi
done

if [[ ${#cleaned_agents[@]} -gt 0 ]]; then
  echo "✗ Removed old XDDP agent files (${#cleaned_agents[@]}):"
  for f in "${cleaned_agents[@]}"; do
    echo "    $f"
  done
  echo ""
fi

# --- Step 0.5: Remove stale XDDP skill directories ---
OLD_XDDP_DIRS=(
  "skills/xddp-coding"
  "skills/xddp-conflict-check"
  "skills/xddp-specout"
  "skills/xddp-specout-feedback"
  "skills/xddp-test-feedback"
  "skills/xddp-testcase"
  "skills/xddp-tm-generate"
  "skills/xddp-verify"
  "skills/xddp.fill-steering"
  "skills/xddp.09.specs"
  "skills/xddp.10.specs"
  # 2026-09-21: ドット区切り→ハイフン区切りへの一括リネーム（ADR-0017）
  "skills/xddp.01.init"
  "skills/xddp.02.analysis"
  "skills/xddp.03.req"
  "skills/xddp.04.specout"
  "skills/xddp.05.arch"
  "skills/xddp.06.design"
  "skills/xddp.07.code"
  "skills/xddp.08.verify"
  "skills/xddp.09.test"
  "skills/xddp.10.test-run"
  "skills/xddp.11.specs"
  "skills/xddp.abort"
  "skills/xddp.close"
  "skills/xddp.codemap"
  "skills/xddp.common"
  "skills/xddp.crs-view"
  "skills/xddp.excel2md"
  "skills/xddp.feedback"
  "skills/xddp.fill-rulebook"
  "skills/xddp.md2excel"
  "skills/xddp.plan-review"
  "skills/xddp.review"
  "skills/xddp.revise"
  "skills/xddp.set-profile"
  "skills/xddp.status"
  "skills/xddp.survey"
  "skills/xddp.sync-design"
  "skills/xddp.update-knowledge"
  "skills/xddp.rules"
  "skills/xddp.templates"
)

cleaned_dirs=()
for rel in "${OLD_XDDP_DIRS[@]}"; do
  old_dir="$DEST/$rel"
  if [[ -d "$old_dir" || -L "$old_dir" ]]; then
    rm -rf "$old_dir"
    cleaned_dirs+=("$rel/")
  fi
done

if [[ ${#cleaned_dirs[@]} -gt 0 ]]; then
  echo "✗ Removed old XDDP directories (${#cleaned_dirs[@]}):"
  for d in "${cleaned_dirs[@]}"; do
    echo "    $d"
  done
  echo ""
fi

# --- Step 0.6: Remove old templates directory if empty ---
OLD_TEMPLATES_DIR="$DEST/templates"
if [[ -d "$OLD_TEMPLATES_DIR" ]]; then
  rm -rf "$OLD_TEMPLATES_DIR/__pycache__"
  rmdir "$OLD_TEMPLATES_DIR" 2>/dev/null && \
    echo "✗ Removed old templates directory: templates/" || \
    echo "! templates/ not empty — kept (may contain user files)"
  echo ""
fi

skipped=()
copied=()
updated=()

while IFS= read -r -d '' src_file; do
  rel="${src_file#"$SRC/"}"
  dest_file="$DEST/$rel"

  if [[ ! -e "$dest_file" ]]; then
    mkdir -p "$(dirname "$dest_file")"
    cp "$src_file" "$dest_file"
    copied+=("$rel")
  elif [[ "$src_file" -nt "$dest_file" ]]; then
    cp "$src_file" "$dest_file"
    updated+=("$rel")
  else
    skipped+=("$rel")
  fi
done < <(find "$SRC" -type f -not -name "CLAUDE.md" -not -path "*/__pycache__/*" -not -name "*.pyc" -print0 | sort -z)

# --- Step 2: Remove files that a previous run installed and that no longer exist in the source ---
removed=()
kept=()
unknown=()

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
# The checksum of the source (not of DEST) is recorded, so a file edited in DEST never matches.
(cd "$SRC" && find . -type f -not -name "CLAUDE.md" -not -path "*/__pycache__/*" -not -name "*.pyc" -print0 \
  | xargs -0 cksum | sed 's#^\([0-9]* [0-9]*\) \./#\1 #' | sort -k3) > "$work/new"
cut -d' ' -f3- "$work/new" > "$work/new-paths"
: > "$work/kept"

if [[ -s "$work/new" ]]; then
  if [[ -f "$MANIFEST" ]]; then
    while read -r sum size rel; do
      case "$rel" in
        */../*|*/..) continue ;;
        skills/*|agents/*) ;;
        *) continue ;;
      esac
      grep -Fxq -- "$rel" "$work/new-paths" && continue
      old_file="$DEST/$rel"
      [[ -f "$old_file" ]] || continue
      if [[ "$(cksum < "$old_file")" != "$sum $size" ]]; then
        kept+=("$rel")
        echo "$sum $size $rel" >> "$work/kept"
        continue
      fi
      rm "$old_file"
      removed+=("$rel")
      dir="$(dirname "$rel")"
      if [[ "$rel" == *.py ]]; then
        rm -f "$DEST/$dir/__pycache__/$(basename "$rel" .py)".*.pyc
        rmdir "$DEST/$dir/__pycache__" 2>/dev/null || true
      fi
      while [[ "$dir" == */* ]] && rmdir "$DEST/$dir" 2>/dev/null; do
        dir="$(dirname "$dir")"
      done
    done < "$MANIFEST"
  fi
  cat "$work/new" "$work/kept" > "$work/manifest"
  cp "$work/manifest" "$MANIFEST"

  # Files under XDDP names that this script has no record of: only report them.
  cut -d' ' -f3- "$work/manifest" > "$work/known"
  while IFS= read -r rel; do
    grep -Fxq -- "$rel" "$work/known" || unknown+=("$rel")
  done < <(cd "$DEST" && find skills agents -type f \( -path "skills/xddp[-.]*" -o -path "agents/xddp[-.]*" \) \
    -not -path "*/__pycache__/*" -not -path "*/.pytest_cache/*" -not -name ".DS_Store" 2>/dev/null | sort)
fi

echo "=== XDDP Setup ==="
echo ""

if [[ ${#copied[@]} -gt 0 ]]; then
  echo "✓ Copied (${#copied[@]} files):"
  for f in "${copied[@]}"; do
    echo "    $f"
  done
  echo ""
fi

if [[ ${#updated[@]} -gt 0 ]]; then
  echo "↑ Updated (${#updated[@]} files):"
  for f in "${updated[@]}"; do
    echo "    $f"
  done
  echo ""
fi

if [[ ${#removed[@]} -gt 0 ]]; then
  echo "✗ Removed — no longer in the source (${#removed[@]} files):"
  for f in "${removed[@]}"; do
    echo "    $f"
  done
  echo ""
fi

if [[ ${#kept[@]} -gt 0 ]]; then
  echo "⚠️ No longer in the source, but kept because the content differs from what was installed (${#kept[@]} files). Delete them if you do not need them:"
  for f in "${kept[@]}"; do
    echo "    $DEST/$f"
  done
  echo ""
fi

if [[ ${#unknown[@]} -gt 0 ]]; then
  echo "⚠️ Not in the source and not installed by a recorded run (${#unknown[@]} files; not touched):"
  for f in "${unknown[@]}"; do
    echo "    $DEST/$f"
  done
  echo ""
fi

if [[ ${#skipped[@]} -gt 0 ]]; then
  echo "! Skipped — up to date (${#skipped[@]} files):"
  for f in "${skipped[@]}"; do
    echo "    $f"
  done
  echo ""
fi

if [[ ${#copied[@]} -eq 0 && ${#updated[@]} -eq 0 && ${#skipped[@]} -eq 0 ]]; then
  echo "No files found in $SRC"
fi
