# t28-auto-push.sh: v0.8, the standing yes sync: auto-push (aibos --workspace sync --auto-push on|off,
# block <aibos-workspace>, hook) and fetch and push for up to 4 repos at once (spec 02, Regel des
# Workspace; spec 03, Workspaces; spec 06, Schlüssel sync:, sync; V0.8, memos 16, 17: F475-F479, FL130, FL131)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: python3 with PyYAML, six projects and a vault root under file://, attached as §W
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t28 needs a python3 with PyYAML (pip install pyyaml)"
   export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   VER="$(cat "$SRC/VERSION")"
   RM="$SANDBOX/remotes"; mkdir -p "$RM"
   repo() {                                         # repo <name>: a bare repo with one commit
      local n="$1" w="$SANDBOX/src/$1"
      mkdir -p "$w/@"; git -C "$w" init -q -b main; echo "$n" > "$w/@/README.md"
      cp "$SRC/templates/gitignore" "$w/.gitignore"
      git -C "$w" add -A; git -C "$w" commit -q -m "$n 1"
      git clone -q --bare "$w" "$RM/$n"; git -C "$w" remote add origin "$RM/$n"
   }
   for n in p1 p2 p3 p4 p5 p6; do repo "$n"; done
   repo root
   W="$SANDBOX/src/root"; mkdir -p "$W/.aibos"
   printf 'aibos: %s\n' "$VER" > "$W/.aibos/config.yaml"
   { echo "remotes:"; echo "  local: file://$RM"; echo "projects:"
     for n in p1 p2 p3 p4 p5 p6; do printf '  - name: %s\n    remote: local\n    revision: main\n    path: %s\n' "$n" "$n"; done
   } > "$W/.aibos/workspace.yaml"
   printf '/p*/\n.claude/skills/\n.aibos/registry\n.aibos/workspace.local.yaml\n' >> "$W/.gitignore"
   git -C "$W" add -A; git -C "$W" commit -q -m "workspace"; git -C "$W" push -q origin main
   at() { (cd "$1" && shift && "$@" 2>&1); }
   A() { local d="$1"; shift; at "$d" "$SRC/bin/aibos" "$@" </dev/null; }
   AE() { local d="$1"; shift; (cd "$d" && "$SRC/bin/aibos" "$@" </dev/null 2>&1 >/dev/null); }
   S() { (cd "$1" && printf '{"source":"%s","session_id":"t28"}' "${2:-startup}" | "$SRC/bin/aibos" --context --session 2>&1); }
   U="$SANDBOX/u"; mkdir -p "$U"
   V="$U/§W"
   A "$U" --workspace attach "file://$RM/root" "$V" --yes >/dev/null
   [ -d "$V/p6/.git" ] && ok || fail "attach cloned the six projects"
   REFUSED="*** aibos: trust.sync: auto needs an AIBOS-Drive (workspace.yaml) outside a cloud folder"

#===============================================================================
# --auto-push on|off: refused without workspace.yaml and in a cloud folder (FL131)
#===============================================================================

   N="$U/§N"; mkdir -p "$N/.aibos"; printf 'aibos: %s\n' "$VER" > "$N/.aibos/config.yaml"
   assert_eq "$(AE "$N" --workspace sync --auto-push on --yes)" "$REFUSED" "no workspace.yaml: refused with the wording of the spec"
   assert_eq "$(cat "$N/.aibos/config.yaml")" "aibos: $VER" "no workspace.yaml: nothing written"
   C="$HOME/Library/CloudStorage/GoogleDrive-x/§C"; mkdir -p "$C/.aibos"
   printf 'aibos: %s\n' "$VER" > "$C/.aibos/config.yaml"; cp "$V/.aibos/workspace.yaml" "$C/.aibos/workspace.yaml"
   assert_eq "$(AE "$C" --workspace sync --auto-push on --yes)" "$REFUSED" "cloud folder: refused"
   assert_eq "$(cat "$C/.aibos/config.yaml")" "aibos: $VER" "cloud folder: nothing written"
   assert_contains "$(A "$V" --workspace sync --auto-push maybe)" "usage: aibos --workspace" "--auto-push needs on or off"
   assert_contains "$(A "$V" --workspace sync --auto-push on --only)" "usage: aibos --workspace" "--auto-push not with --only"
   assert_contains "$(A "$V" --workspace status --auto-push on)" "usage: aibos --workspace" "--auto-push only with sync"

#===============================================================================
# --auto-push on (v0.9: FL178, FL189): plan, trust.sync: auto in @/@Style/style.md of the vault root,
# a commit of only this file; config.yaml stays
#===============================================================================

   ST="$V/@/@Style/style.md"
   echo wip > "$V/notiz.md"
   OUT="$(A "$V/p1" --workspace sync --auto-push on --plan)"
   assert_contains "$OUT" "$ST: trust.sync: auto (standing yes: own work is saved and pushed without a question) (new file)" "plan: the key in style.md of the vault root, also from a project"
   assert_contains "$OUT" "commit @/@Style/style.md in $V: \"AIBOS: trust.sync auf auto gesetzt\"" "plan: the commit"
   [ ! -e "$ST" ] && ok || fail "--plan writes nothing"
   A "$V" --workspace sync --auto-push on --yes >/dev/null
   assert_contains "$(cat "$ST")" "---
settings:
  trust.sync: auto
---" "style.md created with settings:"
   assert_eq "$(cat "$V/.aibos/config.yaml")" "aibos: $VER" "config.yaml unchanged"
   assert_eq "$(git -C "$V" log -1 --format=%s)" "AIBOS: trust.sync auf auto gesetzt" "commit message of the spec"
   assert_eq "$(git -C "$V" show --name-only --format= HEAD)" "@/@Style/style.md" "the commit has only style.md"
   assert_eq "$(git -C "$V" status --porcelain)" "?? notiz.md" "other changes stay uncommitted"
   rm "$V/notiz.md"
   assert_contains "$(A "$V" --workspace sync --auto-push on)" "nothing to do" "on twice: nothing to do"
   assert_contains "$(A "$V/p1" --style)" "trust.sync     auto ($ST)" "aibos --style names the value from style.md"

#===============================================================================
# master context and hook with trust.sync: auto (spec 02, Regel des Workspace; FL176)
#===============================================================================

   assert_contains "$(A "$V/p1" --context)" "<aibos-workspace>
This vault is an AIBOS workspace with sync: auto and trust.sync: auto. After a commit of your own, start /aibos-sync for the vault root in a subagent without offering it, even if the user did not ask for a sync, at most once per question package or phase; give the subagent the ids of the commits you made in this session (from git log). It runs as a batch and reports \"sync successful\" or a short error report that names conflict copies and commits of other sessions that went out. Name commits that are not pushed when you finish.
</aibos-workspace>" "block with trust.sync: auto, the wording of the spec"
   mkdir -p "$V/p1/@/@Style"; printf -- '---\nsettings:\n  trust.sync: ask\n---\n' > "$V/p1/@/@Style/style.md"
   assert_contains "$(A "$V/p1" --context)" "<aibos-workspace>
This vault is an AIBOS workspace with sync: auto. After every commit, offer /aibos-sync" "a deeper style.md overrides the vault root"
   rm -rf "$V/p1/@/@Style"
   echo 2 >> "$SANDBOX/src/p1/@/README.md"; git -C "$SANDBOX/src/p1" commit -qam "p1 2"; git -C "$SANDBOX/src/p1" push -q origin main
   assert_contains "$(S "$V/p1")" "AIBOS-SYNC: p1 updated from origin/main (1 commits)." "hook: fetch at startup as with auto"
   OUT="$(A "$V" --skill aibos-sync)"
   assert_contains "$OUT" "## Als Batch — \`trust.sync: auto\` (ab v0.9)" "skill: the batch run (spec 03, Als Batch)"
   assert_contains "$OUT" "Nennt der Plan \`LARGE DELETION\` oder ein Geheimnis" "skill: the batch stops only at a large deletion or a secret (FL186)"
   assert_contains "$OUT" "meldet „sync erfolgreich“ oder einen kurzen Fehlerbericht" "skill: the report of the batch (FL185)"
   assert_contains "$OUT" "(Commits anderer Sessions)" "skill: foreign commits are reported, not a stop (FL186)"
   assert_not_contains "$OUT" "muss unter den übergebenen Kennungen sein" "skill: no stop at foreign commits any more"
   assert_contains "$OUT" "schreibt \`trust.sync: auto|ask\` in \`@/@Style/style.md\` der Vault-Root" "skill: where the standing yes is written"
   assert_not_contains "$(A "$V" --style)" "trust.sync is read by no skill" "trust.sync is read by /aibos-sync: no warning"
   assert_contains "$OUT" "aibos --workspace sync --auto-push on|off --plan" "skill: setting the standing yes"

#===============================================================================
# fetch and push for up to 4 repos at once; the report keeps the order; a failed push does not
# stop the others (spec 06, sync, Parallel; F477)
#===============================================================================

   for n in p1 p2 p3 p4 p5; do echo own > "$V/$n/@/own.md"; git -C "$V/$n" add -A; git -C "$V/$n" commit -qm "own $n"; done
   echo 2 >> "$SANDBOX/src/p6/@/README.md"; git -C "$SANDBOX/src/p6" commit -qam "p6 2"; git -C "$SANDBOX/src/p6" push -q origin main
   printf '#!/bin/sh\necho rejected by the test >&2\nexit 1\n' > "$RM/p3/hooks/pre-receive"; chmod +x "$RM/p3/hooks/pre-receive"
   SH="$SANDBOX/shim"; mkdir -p "$SH/bin" "$SH/run"; REALGIT="$(command -v git)"
   cat > "$SH/bin/git" <<SHIM
#!/bin/bash
op=""
case " \$* " in *" fetch "*) op=fetch;; *" push "*) op=push;; esac
[ -z "\$op" ] && exec "$REALGIT" "\$@"
touch "$SH/run/\$op.\$\$"; ls "$SH/run" | grep -c "^\$op\\." >> "$SH/max.\$op"
sleep 0.4
"$REALGIT" "\$@"; rc=\$?
rm -f "$SH/run/\$op.\$\$"; exit \$rc
SHIM
   chmod +x "$SH/bin/git"
   OUT="$(PATH="$SH/bin:$PATH" A "$V" --workspace sync --yes)"
   MF="$(sort -n "$SH/max.fetch" | tail -1)"; MP="$(sort -n "$SH/max.push" | tail -1)"
   [ "$MF" -ge 2 ] && [ "$MF" -le 4 ] && ok || fail "fetch: 2 to 4 at once (max $MF)"
   [ "$MP" -ge 2 ] && [ "$MP" -le 4 ] && ok || fail "push: 2 to 4 at once (max $MP)"
   assert_eq "$(echo "$OUT" | grep -E ': (pushed|push failed)' | sed 's/:.*//' | tr -d ' ' | tr '\n' ' ')" ". p1 p2 p3 p4 p5 " "report in the order of the projects"
   assert_contains "$OUT" "p3: push failed (" "a failed push is reported"
   assert_contains "$OUT" "rejected by the test" "with the reason"
   assert_contains "$OUT" "p6: moved (fast-forward to main)" "the parallel fetch is merged"
   for n in p1 p2 p4 p5; do assert_eq "$(git -C "$RM/$n" log -1 --format=%s main)" "own $n" "$n pushed although p3 failed"; done
   assert_eq "$(git -C "$RM/root" log -1 --format=%s main)" "AIBOS: trust.sync auf auto gesetzt" "the commit of the standing yes is pushed"
   assert_eq "$(git -C "$V/p6" log -1 --format=%s)" "p6 2" "p6 has the new commit"

#===============================================================================
# --auto-push off: trust.sync: ask
#===============================================================================

   A "$V" --workspace sync --auto-push off --yes >/dev/null
   assert_contains "$(cat "$ST")" "  trust.sync: ask" "off: trust.sync: ask"
   assert_eq "$(grep -c 'trust.sync' "$ST")" "1" "off: the line is replaced, not added"
   assert_eq "$(git -C "$V" log -1 --format=%s)" "AIBOS: trust.sync auf ask gesetzt" "off: commit message of the spec"
   assert_contains "$(A "$V" --workspace sync --auto-push off)" "nothing to do" "off twice: nothing to do"
   assert_contains "$(A "$V" --context)" "with sync: auto. After every commit, offer /aibos-sync" "block with sync: auto again"

#===============================================================================
# transition until v0.10 (FL176): sync: auto-push in config.yaml is read as trust.sync: auto and is
# set to auto by the next --auto-push
#===============================================================================

   printf 'aibos: %s\nsync: auto-push\n' "$VER" > "$V/.aibos/config.yaml"; git -C "$V" commit -qam "old auto-push"
   assert_not_contains "$(A "$V" --config)" "is not one of" "auto-push is still a valid value of sync:"
   assert_contains "$(A "$V" --context)" "with sync: auto. After every commit, offer /aibos-sync" "trust.sync: ask in style.md before auto-push"
   git -C "$V" rm -q "@/@Style/style.md"; git -C "$V" commit -qm "no style"
   assert_contains "$(A "$V" --context)" "with sync: auto and trust.sync: auto." "auto-push alone is read as trust.sync: auto"
   assert_contains "$(A "$V" --style)" "note           sync: auto-push in $V/.aibos/config.yaml is still read until v0.10" "aibos --style: note on auto-push"
   OUT="$(A "$V" --workspace sync --auto-push on --plan)"
   assert_contains "$OUT" "$V/.aibos/config.yaml: sync: auto-push -> auto" "plan: auto-push in config.yaml is set to auto"
   A "$V" --workspace sync --auto-push on --yes >/dev/null
   assert_eq "$(cat "$V/.aibos/config.yaml")" "aibos: $VER
sync: auto" "config.yaml: sync: auto"
   assert_contains "$(cat "$ST")" "  trust.sync: auto" "style.md: trust.sync: auto"
   assert_eq "$(git -C "$V" show --name-only --format= HEAD | sort | tr '\n' ' ')" ".aibos/config.yaml @/@Style/style.md " "one commit with both files"
   assert_contains "$(A "$V" --workspace sync --auto-push on)" "nothing to do" "on again: nothing to do"
   printf -- '---\nsettings: [\n---\n' > "$ST"
   assert_contains "$(A "$V" --workspace sync --auto-push off --yes)" "frontmatter not readable" "unreadable style.md: refused"
   assert_eq "$(cat "$ST")" "---
settings: [
---" "unreadable style.md: nothing written"
   git -C "$V" checkout -q -- "@/@Style/style.md"
   printf -- '---\ntitle: Stil\nsettings:\n  output: brief   # kurz\n  trust:\n    general: standard\n    sync: auto\n---\n\n# Stil\nText\n' > "$ST"; git -C "$V" commit -qam "nested"
   A "$V" --workspace sync --auto-push off --yes >/dev/null
   assert_eq "$(cat "$ST")" "---
title: Stil
settings:
  output: brief   # kurz
  trust:
    general: standard
    sync: ask
---

# Stil
Text" "nested form: only the value changes, comments, other keys and text stay (FL195)"
