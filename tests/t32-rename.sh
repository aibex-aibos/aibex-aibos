# t32-rename.sh: v0.11 - aibos --workspace rename <path> <new-name> [--accept-name]: folder, .gitignore
#                above, workspace.yaml, workspace.local.yaml, registration, hints, refusals
#                (spec 06, rename; V0.11, memo 01: FL232-FL235)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: python3 with PyYAML, vault §R with workspace.yaml, project A-Alt with subproject AB-Kind
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t32 needs a python3 with PyYAML"
   export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   VER="$(cat "$SRC/VERSION")"
   at() { (cd "$1" && shift && "$@" 2>&1); }
   A() { local d="$1"; shift; at "$d" "$SRC/bin/aibos" "$@" </dev/null; }
   vault() {                                        # vault <dir>: activated vault root with its own repo
      mkdir -p "$1/.aibos"; printf 'aibos: %s\n' "$VER" > "$1/.aibos/config.yaml"
      A "$1" --init "$1" --yes >/dev/null
   }
   V="$SANDBOX/work/§R"; vault "$V"
   A "$V" --init "$V/A-Alt" --yes >/dev/null
   A "$V" --init "$V/A-Alt/AB-Kind" --yes >/dev/null
   A "$V" --init "$V/C-Bleibt" --yes >/dev/null
   cat > "$V/.aibos/workspace.yaml" <<YAML
projects:
  - name: AIBOS-A-Alt
    repo: file:///nowhere/AIBOS-A-Alt
    revision: main
    path: A-Alt
  - name: AIBOS-AB-Kind
    repo: file:///nowhere/AIBOS-AB-Kind
    revision: main
    path: A-Alt/AB-Kind
  - name: AIBOS-C-Bleibt
    repo: file:///nowhere/AIBOS-C-Bleibt
    revision: main
    path: C-Bleibt
YAML
   git -C "$V" add -A; git -C "$V" commit -qm "workspace"
   assert_contains "$(cat "$V/.gitignore")" "/A-Alt/" "setup: the root excludes A-Alt"
   assert_contains "$(cat "$V/A-Alt/.gitignore")" "/AB-Kind/" "setup: A-Alt excludes AB-Kind"

#===============================================================================
# refusals: vault root, name against the rule, target exists, not a project, bad name; nothing changed
#===============================================================================

   HEAD="$(git -C "$V" rev-parse HEAD)"
   OUT="$(A "$V" --workspace rename "$V" X-Neu --plan)"
   assert_contains "$OUT" "the vault root cannot be renamed" "refuse: the vault root"
   OUT="$(A "$V" --workspace rename "$V/A-Alt" neu-name --plan)"
   assert_contains "$OUT" "the name neu-name violates the name rule" "refuse: name against the rule"
   assert_contains "$OUT" "proposal: N-Neu-Name (keep the name with --accept-name)" "refuse: with a proposal"
   OUT="$(A "$V" --workspace rename "$V/A-Alt" C-Bleibt --plan)"
   assert_contains "$OUT" "C-Bleibt exists already" "refuse: the target exists"
   mkdir -p "$V/D-Ordner"
   OUT="$(A "$V" --workspace rename "$V/D-Ordner" D-Anders --plan)"
   assert_contains "$OUT" "is not a project with @/ and its own repo" "refuse: not a project"
   OUT="$(A "$V" --workspace rename "$V/A-Alt" "B/Neu" --plan)"
   assert_contains "$OUT" "is not a folder name" "refuse: a name with /"
   assert_exit 1 "$SRC/bin/aibos" --workspace rename "$V" X-Neu --plan
   [ -d "$V/A-Alt" ] && [ ! -e "$V/D-Anders" ] && [ "$(git -C "$V" rev-parse HEAD)" == "$HEAD" ] && ok || fail "refuse: nothing changed"
   rmdir "$V/D-Ordner"

#===============================================================================
# plan: every step, the remote stays, hint on the subproject whose prefix no longer fits
#===============================================================================

   OUT="$(A "$V" --workspace rename "$V/A-Alt" B-Neu --plan)"
   assert_contains "$OUT" "=> rename A-Alt to B-Neu in §R" "plan: head"
   assert_contains "$OUT" "rename the folder A-Alt -> B-Neu (with its subprojects)" "plan: folder"
   assert_contains "$OUT" "/.gitignore: /A-Alt/ -> /B-Neu/; commit only .gitignore" "plan: .gitignore above"
   assert_contains "$OUT" "workspace.yaml: the paths of 2 project(s) A-Alt -> B-Neu; commit only workspace.yaml" "plan: workspace.yaml"
   assert_contains "$OUT" "write the registration of the skills anew in 2 project(s) of B-Neu" "plan: registration"
   assert_contains "$OUT" "the remote and name: in workspace.yaml stay" "plan: the remote stays (FL234)"
   assert_contains "$OUT" "note: the subproject AB-Kind no longer fits the prefix B" "plan: hint on the subproject (FL234)"
   assert_contains "$OUT" "(plan only, nothing written)" "plan: nothing written"
   [ -d "$V/A-Alt" ] && ok || fail "plan: folder unchanged"

#===============================================================================
# --yes: folder, .gitignore with its own commit, workspace.yaml with its own commit, registration
#===============================================================================

   OUT="$(A "$V" --workspace rename "$V/A-Alt" B-Neu --yes)"; RC=$?
   assert_eq "$RC" "0" "rename: exit 0"
   assert_contains "$OUT" "=> A-Alt is now B-Neu; the next sync pushes workspace.yaml" "rename: result"
   [ ! -e "$V/A-Alt" ] && [ -d "$V/B-Neu/AB-Kind/@" ] && ok || fail "rename: folder renamed with the subproject"
   assert_contains "$(cat "$V/.gitignore")" "/B-Neu/" "rename: .gitignore names the new folder"
   assert_not_contains "$(cat "$V/.gitignore")" "/A-Alt/" "rename: the old line is gone"
   assert_eq "$(git -C "$V" log --format=%s -2 | sort | tr '\n' '|')" "AIBOS: A-Alt in B-Neu umbenannt|AIBOS: A-Alt in B-Neu umbenannt (.gitignore)|" "rename: two commits in the root"
   assert_eq "$(git -C "$V" show --name-only --format= HEAD~1 | tr '\n' ' ')" ".gitignore " "rename: the first commit holds only .gitignore"
   assert_eq "$(git -C "$V" show --name-only --format= HEAD | tr '\n' ' ')" ".aibos/workspace.yaml " "rename: the second commit holds only workspace.yaml"
   W="$(cat "$V/.aibos/workspace.yaml")"
   assert_contains "$W" "path: B-Neu/AB-Kind" "rename: workspace.yaml path of the subproject"
   assert_contains "$W" "name: AIBOS-A-Alt" "rename: name: of the repo stays (FL234)"
   assert_not_contains "$W" "path: A-Alt" "rename: no old path in workspace.yaml"
   assert_eq "$(ls "$V/B-Neu/.claude/skills" | grep -c '^aibos-')" "16" "rename: registration in the new folder"
   assert_eq "$(git -C "$V" status --porcelain)" "" "rename: root clean"
   OUT="$(A "$V" --integrity "$V")"
   assert_contains "$OUT" "  B-Neu      ok    ok" "rename: integrity of B-Neu"
   assert_contains "$OUT" "Result: 4 of 4 projects integer" "rename: integrity without a gap"
   assert_contains "$OUT" "AB-Kind: name violates the name rule" "rename: integrity names the subproject of the hint"

#===============================================================================
# --accept-name keeps a name against the rule; a vault without workspace.yaml; .gitignore without the line
#===============================================================================

   OUT="$(A "$V" --workspace rename "$V/C-Bleibt" anders --accept-name --yes)"; RC=$?
   assert_eq "$RC" "0" "accept-name: exit 0"
   [ -d "$V/anders" ] && ok || fail "accept-name: renamed despite the rule"
   S="$SANDBOX/work/§S"; vault "$S"
   A "$S" --init "$S/E-Eins" --yes >/dev/null
   sed -i.bak '/\/E-Eins\//d' "$S/.gitignore"; rm "$S/.gitignore.bak"; git -C "$S" commit -qam "no line"
   OUT="$(A "$S" --workspace rename "$S/E-Eins" E-Zwei --yes)"; RC=$?
   assert_eq "$RC" "0" "without workspace.yaml: exit 0"
   [ -d "$S/E-Zwei/@" ] && [ ! -e "$S/E-Eins" ] && ok || fail "without workspace.yaml: renamed"
   OUT="$(A "$S" --workspace rename "$S/E-Zwei" E-Drei --plan)"
   assert_contains "$OUT" "has no line /E-Zwei/; it stays unchanged" "FL235: .gitignore without the line is named"
   assert_not_contains "$OUT" "workspace.yaml:" "without workspace.yaml: no step for it"

#===============================================================================
# workspace.local.yaml (a detached subproject) and ~/.aibos/workers.yaml follow; a detached project
# itself is refused
#===============================================================================

   printf '# written by AIBOS (workspace), do not edit\nschema: 1\ndetached:\n- path: B-Neu/AB-Kind\n' > "$V/.aibos/workspace.local.yaml"
   PYTHONPATH="$SRC/lib" python3 -c "
from aibos import worker
worker.write_state({'workers': {'worker-demo': {'0.1.0': {'kind': 'script', 'programs': ['demo'], 'projects': ['$V/B-Neu', '$V/anders']}}}})"
   OUT="$(A "$V" --workspace rename "$V/B-Neu/AB-Kind" BA-Kind --plan)"
   assert_contains "$OUT" "is detached on this machine (placeholder)" "refuse: a detached project"
   OUT="$(A "$V" --workspace rename "$V/B-Neu" B-Weiter --plan)"
   assert_contains "$OUT" ".aibos/workspace.local.yaml: 1 detached path(s) B-Neu -> B-Weiter" "plan: workspace.local.yaml"
   assert_contains "$OUT" "~/.aibos/workers.yaml: project paths in the old folder -> the new one" "plan: workers.yaml"
   A "$V" --workspace rename "$V/B-Neu" B-Weiter --yes >/dev/null
   assert_contains "$(cat "$V/.aibos/workspace.local.yaml")" "path: B-Weiter/AB-Kind" "rename: workspace.local.yaml follows"
   WY="$(cat "$HOME/.aibos/workers.yaml")"
   assert_contains "$WY" "B-Weiter" "rename: workers.yaml follows"
   assert_not_contains "$WY" "/B-Neu" "rename: no old path in workers.yaml"
   assert_contains "$WY" "/anders" "rename: other projects in workers.yaml stay"
