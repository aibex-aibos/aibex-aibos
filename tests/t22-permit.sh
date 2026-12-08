# t22-permit.sh: v0.6 step 5 - aibos --context --permit, PreToolUse hook for Bash and Skill (spec 02, Freigabe; V0.6, memos 20-23, 47, 65)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: A/W, vault with binding below 0.6, vault without binding, settings of the user
#===============================================================================

   export AIBOS_MANAGED_SETTINGS="$SANDBOX/managed-settings.json"   # never the real managed settings
   mk() { mkdir -p "$(dirname "$1")"; printf '%s' "$2" > "$1"; }
   D="$SANDBOX/work/§Demo"; mk "$D/.aibos/config.yaml" $'aibos: 0.6.0\n'; mk "$D/@/a.md" $'# A\n'
   mk "$D/P/@/p.md" $'# P\n'
   O="$SANDBOX/work/§Alt"; mk "$O/.aios/config.yaml" $'aios: 0.5.1\n'; mk "$O/@/a.md" $'# A\n'
   N="$SANDBOX/work/§Ohne"; mk "$N/@/a.md" $'# A\n'
   F="$HOME/.aibos/bin/aibos"
   PJ() { python3 -c 'import json,sys; print(json.dumps({"session_id": "t", "hook_event_name": "PreToolUse", "tool_name": sys.argv[3], "tool_input": {"command": sys.argv[2]}, "cwd": sys.argv[1]}))' "$1" "$2" "${3:-Bash}"; }
   PERMIT() { PJ "$@" | (cd "$SANDBOX" && "$SRC/bin/aibos" --context --permit); }
   ALLOW='{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "AIBOS: command of AIBOS in an AIBOS workspace"}}'

#===============================================================================
# E1-E3: A/W, forwarder with absolute path, a single command
#===============================================================================

   assert_eq "$(PERMIT "$D/P" "$F --skill aibos-status")" "$ALLOW" "A/W: forwarder call allowed"
   assert_eq "$(PERMIT "$D/P" "  $F --version")" "$ALLOW" "A/W: leading blanks"
   assert_eq "$(PERMIT "$D/P" "$F")" "$ALLOW" "A/W: forwarder without arguments"
   assert_eq "$(PERMIT "$D/P" "$AIBOS_PREFIX/bin/aibos --version")" "$ALLOW" "A/W: forwarder under /opt/aibos"
   assert_eq "$(PERMIT "$D/P" "\"$F\" --context --load \"$D/P\"")" "$ALLOW" "E2: forwarder in double quotes (V0.6, B5)"
   assert_eq "$(PERMIT "$D/P" "'$F' --version")" "$ALLOW" "E2: forwarder in single quotes"
   assert_eq "$(PERMIT "$D/P" "\"$F-x\" --version")" "" "E2: quotes around another program"
   assert_eq "$(PERMIT "$D/P" "\"$F --version\"")" "" "E2: quotes around more than the path"
   assert_eq "$(PERMIT "$D/P" "cd \"$D/P\" && $F --version")" "" "E3: cd before the forwarder (V0.6, B6)"
   assert_eq "$(PERMIT "$D/P" "aibos --version")" "" "E2: aibos from the PATH is not allowed"
   assert_eq "$(PERMIT "$D/P" "$F-x --version")" "" "E2: another program with the same prefix"
   assert_eq "$(PERMIT "$D/P" "$HOME/.aibos/bin/yt-dlp --version")" "" "E2: a workhorse is not allowed"
   for C in "$F --version; rm x" "$F --version && echo x" "$F --version || echo x" "$F --version | cat" \
            "$F --version & echo x" "$F --version > x" "$F --version < x" "$F \$(echo x)" "$F \`echo x\`" \
            "$F --version
echo x"; do
      assert_eq "$(PERMIT "$D/P" "$C")" "" "E3: no single command: $(printf '%s' "$C" | tr '\n' ' ')"
   done
   assert_eq "$(PERMIT "$O" "$F --version")" "" "E1: binding below 0.6"
   assert_eq "$(PERMIT "$N" "$F --version")" "" "E1: vault without binding"
   assert_eq "$(PERMIT "$SANDBOX" "$F --version")" "" "E1: outside a vault"
   assert_eq "$(PERMIT "$D/P" "$F --version" Read)" "" "another tool: nothing"

#===============================================================================
# E4: deny and ask rules of user, project and managed settings
#===============================================================================

   S="$AIBOS_CLAUDE_DIR/settings.json"; mkdir -p "$AIBOS_CLAUDE_DIR"
   for R in "Bash" "Bash($F --version)" "Bash($F:*)" "Bash($F *)" "Bash(*aibos --vers*)" "Bash($F --[v]ersion)"; do
      printf '{"permissions": {"deny": ["%s"]}}' "$R" > "$S"
      assert_eq "$(PERMIT "$D/P" "$F --version")" "" "E4: deny $R"
   done
   printf '{"permissions": {"ask": ["Bash(%s --version)"]}}' "$F" > "$S"
   assert_eq "$(PERMIT "$D/P" "$F --version")" "" "E4: ask rule"
   assert_eq "$(PERMIT "$D/P" "$F --skill aibos-init")" "$ALLOW" "E4: rule for another command"
   printf '{"permissions": {"deny": ["Read(./x)", "Bash(git push:*)"], "allow": ["Bash"]}}' > "$S"
   assert_eq "$(PERMIT "$D/P" "$F --version")" "$ALLOW" "E4: rules for other tools and commands do not count"
   rm "$S"
   mk "$D/P/.claude/settings.json" "{\"permissions\": {\"deny\": [\"Bash($F --version)\"]}}"
   assert_eq "$(PERMIT "$D/P" "$F --version")" "" "E4: deny of the project"
   rm "$D/P/.claude/settings.json"
   mk "$D/P/.claude/settings.local.json" "{\"permissions\": {\"ask\": [\"Bash($F:*)\"]}}"
   assert_eq "$(PERMIT "$D/P" "$F --version")" "" "E4: ask of the local project settings"
   rm "$D/P/.claude/settings.local.json"
   mk "$AIBOS_MANAGED_SETTINGS" '{"permissions": {"deny": ["Bash"]}}'
   assert_eq "$(PERMIT "$D/P" "$F --version")" "" "E4: managed settings"
   rm "$AIBOS_MANAGED_SETTINGS"

#===============================================================================
# E2 since v0.7.3: forwarders of workhorses that lock.yaml of the chain names (F432, F438, F440, FL119)
#===============================================================================

   W="$HOME/.aibos/bin/aibos-test-tool"
   WALLOW='{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "AIBOS: workhorse of this project in an AIBOS workspace"}}'
   mk "$HOME/.aibos/workers.yaml" $'# written by AIBOS (worker setup), do not edit\nschema: 1\nprograms:\n  aibos-test-tool: [worker-test]\n  fremd: [worker-fremd]\nworkers:\n'
   mk "$W" $'#!/bin/bash\n# worker-forwarder: ~/.aibos/bin/<program>, test\n'
   mk "$HOME/.aibos/bin/fremd" $'#!/bin/bash\n# worker-forwarder: ~/.aibos/bin/<program>, test\n'
   mk "$HOME/.aibos/bin/ohne-marke" $'#!/bin/bash\necho x\n'
   mk "$D/P/.aibos/lock.yaml" $'# written by AIBOS (fetch), do not edit\nschema: 1\npackages:\n  worker-test:\n    version: 0.1.0\n    hub: probe\n'
   mkdir -p "$D/P/Sub"
   ID_WITH="$(cd "$D/P" && "$SRC/bin/aibos" --context --id 2>/dev/null)"
   assert_eq "$(PERMIT "$D/P" "$W --version")" "$WALLOW" "E2 v0.7.3: worker forwarder of the project allowed"
   assert_eq "$(PERMIT "$D/P/Sub" "$W --version")" "$WALLOW" "E2 v0.7.3: also from a folder below (chain)"
   assert_eq "$(PERMIT "$D/P" "\"$W\" --version")" "$WALLOW" "E2 v0.7.3: worker forwarder in quotes"
   assert_eq "$(PERMIT "$D/P" "$W")" "$WALLOW" "E2 v0.7.3: worker forwarder without arguments"
   assert_eq "$(PERMIT "$D" "$W --version")" "" "E2 v0.7.3: no lock.yaml in the chain names it"
   assert_eq "$(PERMIT "$D/P" "$HOME/.aibos/bin/fremd --version")" "" "E2 v0.7.3: package of the program not in lock.yaml"
   assert_eq "$(PERMIT "$D/P" "$HOME/.aibos/bin/ohne-marke --version")" "" "E2 v0.7.3: not a worker forwarder"
   assert_eq "$(PERMIT "$D/P" "$AIBOS_PREFIX/bin/aibos-test-tool --version")" "" "E2 v0.7.3: not under /opt/aibos/bin (F440)"
   assert_eq "$(PERMIT "$D/P" "aibos-test-tool --version")" "" "E2 v0.7.3: not from the PATH"
   assert_eq "$(PERMIT "$D/P" "$W --version; ls")" "" "E3 v0.7.3: worker call chained"
   assert_eq "$(PERMIT "$D/P" "$W --version | cat")" "" "E3 v0.7.3: worker call with a pipe"
   assert_eq "$(PERMIT "$O" "$W --version")" "" "E1 v0.7.3: binding below 0.6"
   printf '{"permissions": {"deny": ["Bash(%s:*)"]}}' "$W" > "$S"
   assert_eq "$(PERMIT "$D/P" "$W --version")" "" "E4 v0.7.3: deny rule beats the worker release"
   rm "$S"
   K="$(cd "$D/P" && "$SRC/bin/aibos" --context 2>/dev/null)"
   assert_contains "$K" "Workers of this project (run alone as one Bash command: AIBOS permits the call alone):" "FL119: header of the worker lines in the block"
   assert_contains "$K" "- aibos-test-tool — $W" "FL119: line of the permitted program"
   assert_not_contains "$K" "- fremd —" "FL119: no line for a program the chain does not lock"
   K="$(cd "$D" && "$SRC/bin/aibos" --context 2>/dev/null)"
   assert_not_contains "$K" "Workers of this project" "FL119: no worker lines without a locked workhorse"
   rm "$D/P/.aibos/lock.yaml"
   ID_WITHOUT="$(cd "$D/P" && "$SRC/bin/aibos" --context --id 2>/dev/null)"
   assert_eq "$([ -n "$ID_WITH" ] && [ "$ID_WITH" != "$ID_WITHOUT" ] && echo differs)" "differs" "FL119: the worker lines go into the id (K5)"
   rm -f "$HOME/.aibos/workers.yaml" "$W" "$HOME/.aibos/bin/fremd" "$HOME/.aibos/bin/ohne-marke"

#===============================================================================
# Skill tool: registered wrappers of the kernel in an A/W (S1-S3; V0.6, memo 65, B10)
#===============================================================================

   SJ() { python3 -c 'import json,sys; print(json.dumps({"session_id": "t", "hook_event_name": "PreToolUse", "tool_name": "Skill", "tool_input": {"skill": sys.argv[2]}, "cwd": sys.argv[1]}))' "$1" "$2"; }
   SKILL() { SJ "$@" | (cd "$SANDBOX" && "$SRC/bin/aibos" --context --permit); }
   SALLOW='{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "AIBOS: kernel skill in an AIBOS workspace"}}'
   E="$SANDBOX/work/§Leer"; mk "$E/.aibos/config.yaml" $'aibos: 0.6.0\n'; mk "$E/@/a.md" $'# A\n'
   (cd "$D/P" && "$SRC/bin/aibos" --register --yes >/dev/null 2>&1)
   assert_eq "$(SKILL "$D/P" aibos-status)" "$SALLOW" "Skill: registered kernel skill in the A/W"
   assert_eq "$(SKILL "$D/P" gui)" "$SALLOW" "Skill: the alias gui"
   assert_eq "$(SKILL "$D" aibos-init)" "$SALLOW" "Skill: at the vault root"
   assert_eq "$(SKILL "$D/P" memo)" "" "S2: not a kernel skill"
   assert_eq "$(SKILL "$E" aibos-status)" "" "S2: kernel skill not registered"
   assert_eq "$(SKILL "$O" aibos-status)" "" "S1: binding below 0.6"
   assert_eq "$(SKILL "$N" aibos-status)" "" "S1: vault without binding"
   for RULE in '"Skill"' '"Skill(aibos-status)"' '"Skill(aibos-*)"' '"Skill(aibos:*)"'; do
      printf '{"permissions":{"ask":[%s]}}' "$RULE" > "$S"
      assert_eq "$(SKILL "$D/P" aibos-status)" "" "S3: rule $RULE"
   done
   printf '{"permissions":{"deny":["Skill(memo)","Bash(git *)"]}}' > "$S"
   assert_eq "$(SKILL "$D/P" aibos-status)" "$SALLOW" "S3: rules for other skills and tools do not hit"
   rm "$S"

#===============================================================================
# Read tool: part files of the master context under ~/.aibos/cache (R1-R3; V0.6, memos 100, 101, B18)
#===============================================================================

   RJ() { python3 -c 'import json,sys; print(json.dumps({"session_id": "t", "hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": sys.argv[2]}, "cwd": sys.argv[1]}))' "$1" "$2"; }
   READ() { RJ "$@" | (cd "$SANDBOX" && "$SRC/bin/aibos" --context --permit); }
   RALLOW='{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "AIBOS: part file of the master context"}}'
   CA="$HOME/.aibos/cache"; mk "$CA/a-anja-1234/part-1.md" $'# Teil\n'
   assert_eq "$(READ "$D/P" "$CA/a-anja-1234/part-1.md")" "$RALLOW" "R1-R2: part file in the A/W allowed"
   assert_eq "$(READ "$D/P" "$CA/a-anja-1234/../../config.yaml")" "" "R2: .. out of the cache"
   assert_eq "$(READ "$D/P" "$CA")" "" "R2: the cache folder itself"
   assert_eq "$(READ "$D/P" "a-anja-1234/part-1.md")" "" "R2: relative path"
   assert_eq "$(READ "$D/P" "$HOME/.aibos/workers.yaml")" "" "R2: another file of ~/.aibos"
   ln -s "$HOME/.aibos" "$CA/link"
   assert_eq "$(READ "$D/P" "$CA/link/workers.yaml")" "" "R2: symlink out of the cache"
   rm "$CA/link"
   assert_eq "$(READ "$O" "$CA/a-anja-1234/part-1.md")" "" "R1: binding below 0.6"
   assert_eq "$(READ "$SANDBOX" "$CA/a-anja-1234/part-1.md")" "" "R1: outside a vault"
   for R in "Read" "Read(~/.aibos/**)" "Read(/$HOME/.aibos/cache/*)" "Read(**)" "Read(~/.aibos/cache/a-[a]nja*)"; do
      printf '{"permissions": {"deny": ["%s"]}}' "$R" > "$S"
      assert_eq "$(READ "$D/P" "$CA/a-anja-1234/part-1.md")" "" "R3: deny $R"
   done
   printf '{"permissions": {"ask": ["Read(~/.aibos/cache/**)"]}}' > "$S"
   assert_eq "$(READ "$D/P" "$CA/a-anja-1234/part-1.md")" "" "R3: ask rule"
   printf '{"permissions": {"deny": ["Read(./.env)", "Read(~/.ssh/**)", "Bash"]}}' > "$S"
   assert_eq "$(READ "$D/P" "$CA/a-anja-1234/part-1.md")" "$RALLOW" "R3: rules for other paths and tools do not count"
   rm "$S"

#===============================================================================
# Read tool: spec and tutorials of the bound version under <installation>/doc (R2; V0.6, memos 116, 120: H9)
#===============================================================================

   DALLOW='{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "AIBOS: documentation of the bound version of AIBOS"}}'
   I0="$SANDBOX/inst/v0.6.0"; I1="$SANDBOX/inst/v0.6.1"            # $D is bound to 0.6.0
   mk "$I0/doc/spec/02 Master-Kontext.md" $'# 02\n'; mk "$I0/VERSION" $'0.6.0\n'
   mk "$I1/doc/spec/02 Master-Kontext.md" $'# 02\n'
   printf 'v0.6.0: "%s"\nv0.6.1: "%s"\n' "$I0" "$I1" > "$HOME/.aibos/installations.yaml"
   assert_eq "$(READ "$D/P" "$I0/doc/spec/02 Master-Kontext.md")" "$DALLOW" "H9: spec of the bound version allowed"
   assert_eq "$(READ "$D/P" "$I1/doc/spec/02 Master-Kontext.md")" "" "H9: doc of another installed version"
   assert_eq "$(READ "$D/P" "$I0/VERSION")" "" "H9: other files of the installation"
   assert_eq "$(READ "$D/P" "$I0/doc/../VERSION")" "" "H9: .. out of doc"
   assert_eq "$(READ "$D/P" "$I0/doc")" "" "H9: the doc folder itself"
   ln -s "$HOME/.aibos" "$I0/doc/link"
   assert_eq "$(READ "$D/P" "$I0/doc/link/installations.yaml")" "" "H9: symlink out of doc"
   rm "$I0/doc/link"
   assert_eq "$(READ "$O" "$I0/doc/spec/02 Master-Kontext.md")" "" "H9: binding below 0.6 (R1)"
   printf '{"permissions": {"deny": ["Read(//%s/**)"]}}' "${SANDBOX#/}/inst" > "$S"
   assert_eq "$(READ "$D/P" "$I0/doc/spec/02 Master-Kontext.md")" "" "H9: deny rule (R3)"
   rm "$S" "$HOME/.aibos/installations.yaml"
   assert_eq "$(READ "$D/P" "$I0/doc/spec/02 Master-Kontext.md")" "" "H9: bound version not installed"

#===============================================================================
# errors never allow, they go to the log
#===============================================================================

   printf '{ broken' > "$S"
   assert_eq "$(PERMIT "$D/P" "$F --version")" "" "unreadable settings: nothing allowed"
   assert_contains "$(cat "$HOME/.aibos/log/context.log")" "--permit cwd=$D/P aibos --context --permit failed:" "unreadable settings: line in the log"
   rm "$S"
   assert_eq "$(printf 'kein json' | (cd "$SANDBOX" && "$SRC/bin/aibos" --context --permit); echo "rc=$?")" "rc=0" "broken hook JSON: no output, exit 0"

#===============================================================================
# forwarder: --permit below 0.6 and in a legacy vault quiet (V0.6, memo 47)
#===============================================================================

#===============================================================================
# Read tool: tickets in the mailbox @/@!Ticket and until 0.8 @/@!Improve of the vault (R2; v0.7.1, F392, FL66)
#===============================================================================

   echo '{}' > "$S"
   TALLOW='{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "permissionDecisionReason": "AIBOS: ticket in the mailbox of this vault"}}'
   mk "$D/@/@!Ticket/w1.md" $'---\ntype: improvement\npackage: skill-memo\n---\n'
   mk "$D/@/@!Improve/w0.md" $'---\ntype: improvement\npackage: skill-memo\n---\n'
   mk "$D/@/@Rule/r.md" $'# Regel\n'
   mk "$SANDBOX/work/§Zwei/.aibos/config.yaml" $'aibos: 0.6.0\n'; mk "$SANDBOX/work/§Zwei/@/@!Ticket/w2.md" $'# x\n'
   assert_eq "$(READ "$D/P" "$D/@/@!Ticket/w1.md")" "$TALLOW" "R2: ticket in the mailbox, from a project"
   assert_eq "$(READ "$D" "$D/@/@!Ticket/w1.md")" "$TALLOW" "R2: ticket in the mailbox, at the vault root"
   assert_eq "$(READ "$D/P" "$D/@/@!Improve/w0.md")" "" "R2: the old folder @!Improve no longer (v0.8)"
   assert_eq "$(READ "$D/P" "$D/@/@Rule/r.md")" "" "R2: other files of the masterspace not"
   assert_eq "$(READ "$D/P" "$D/@/@!Ticket")" "" "R2: the mailbox folder itself not"
   assert_eq "$(READ "$D/P" "$D/@/@!Ticket/../@Rule/r.md")" "" "R2: .. out of the mailbox"
   assert_eq "$(READ "$D/P" "$SANDBOX/work/§Zwei/@/@!Ticket/w2.md")" "" "R2: the mailbox of another vault not"
   assert_eq "$(READ "$N" "$N/@/@!Ticket/w1.md")" "" "R1: vault without binding"
   printf '{"permissions": {"deny": ["Read(//%s/**)"]}}' "${D#/}/@" > "$S"
   assert_eq "$(READ "$D/P" "$D/@/@!Ticket/w1.md")" "" "R3: a deny rule of the user wins"
   echo '{}' > "$S"

   mkdir -p "$HOME/bin" "$AIBOS_PREFIX/v0.5.1/bin"
   cp "$SRC/templates/forwarder" "$HOME/bin/aibos"; chmod +x "$HOME/bin/aibos"
   printf '#!/bin/bash\necho "old kernel $*" >&2; exit 1\n' > "$AIBOS_PREFIX/v0.5.1/bin/aibos"; chmod +x "$AIBOS_PREFIX/v0.5.1/bin/aibos"
   echo "0.5.1" > "$AIBOS_PREFIX/v0.5.1/VERSION"
   echo "v0.5.1: $AIBOS_PREFIX/v0.5.1" > "$AIBOS_PREFIX/installations.yaml"
   assert_eq "$(PJ "$O" "$F --version" | (cd "$O" && "$HOME/bin/aibos" --context --permit 2>&1); echo "rc=$?")" "rc=0" "forwarder: binding below 0.6, --permit quiet"
   mk "$N/.aibos/config.yaml" $'legacy: ai-brain\n'
   assert_eq "$(PJ "$N" "$F --version" | (cd "$N" && "$HOME/bin/aibos" --context --permit 2>&1); echo "rc=$?")" "rc=0" "forwarder: legacy vault, --permit quiet"
   unset AIBOS_MANAGED_SETTINGS
