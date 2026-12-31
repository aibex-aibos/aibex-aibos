# t33-start.sh: v0.13 - start command of an assistant (spec 03, Startbefehl; spec 02, Hooks step 8a); T2: field and check

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: a vault with assistants with and without start
#===============================================================================

   export PATH="/usr/bin:/bin:/usr/sbin:/sbin"
   D="$SANDBOX/work/§Start"; P="$D/Projekt"
   mk() { mkdir -p "$(dirname "$1")"; printf '%s' "$2" > "$1"; }
   asst() { mk "$D/@/@!Assistant/$1/ASSISTANT.md" "$(printf -- '---\nname: %s\ntitle: %s\nversion: 0.1.0\ndescription: Test\n%s---\n\nRolle %s.\n' "$1" "$1" "$2" "$1")"; }
   mk "$D/.aibos/config.yaml" $'aibos: 0.6.0\n'
   mk "$P/@/projekt.md" $'# Projekt\n'
   asst ohne ""
   asst starter $'start: aibos --version\n'
   asst zitat $'start: "aibos --run demo \'mit leerzeichen\'"\n'
   asst kette $'start: aibos --version; ls\n'
   asst fremd $'start: rm -rf x\n'
   asst offen $'start: aibos --run "demo\n'
   AC() { (cd "$1" && shift && "$SRC/bin/aibos" --context "$@" 2>&1); }

#===============================================================================
# T2: start in --assistants and in the meta block; never run there
#===============================================================================

   OUT="$(AC "$P" --assistants)"
   assert_contains "$OUT" "                     start: aibos --version" "--assistants: start of starter"
   assert_contains "$OUT" "start: rm -rf x (not run: rm is neither aibos nor a program of a workhorse for this project)" "--assistants: ST1 reason"
   assert_contains "$OUT" "start: aibos --version; ls (not run: not a single command" "--assistants: ST2 reason"
   assert_not_contains "$(printf '%s\n' "$OUT" | grep -A1 '^ohne ')" "start:" "--assistants: no start line without start"

   OUT="$(AC "$P" --assistant starter)"
   assert_contains "$OUT" $'gui: -\nstart: aibos --version\n</aibos-assistant-meta>' "meta block: start after gui"
   assert_not_contains "$OUT" "AIBOS-ASSISTANT-START" "--assistant does not run the start command"
   assert_not_contains "$OUT" "0.6.0" "--assistant: no output of aibos --version"
   assert_not_contains "$(AC "$P" --assistant ohne)" "start:" "meta block: no start line without start"
   assert_contains "$(AC "$P" --assistant zitat)" "start: aibos --run demo 'mit leerzeichen'" "start with quotes is one command"

#===============================================================================
# T2: aibos --context --assistant reports ST1/ST2 like an unresolved gui (exit 1)
#===============================================================================

   assert_contains "$(AC "$P" --assistant fremd)" "*** aibos --context --assistant: start of the assistant fremd: rm is neither aibos nor a program of a workhorse for this project" "ST1: error"
   assert_contains "$(AC "$P" --assistant kette)" "start of the assistant kette: not a single command" "ST2: error"
   assert_contains "$(AC "$P" --assistant offen)" "start of the assistant offen: cannot split into words" "unbalanced quote: error"
   IN() { sh -c 'cd "$1" && shift && exec "$@"' _ "$@"; }
   assert_exit 1 IN "$P" "$SRC/bin/aibos" --context --assistant fremd
   assert_exit 0 IN "$P" "$SRC/bin/aibos" --context --assistant starter

#===============================================================================
# T2: --load keeps the assistant and marks the start command (hooks keep the role)
#===============================================================================

   OUT="$(AC "$P" --assistant fremd --load)"
   assert_contains "$OUT" "AIBOS-ASSISTANT-LOAD name=fremd" "--load: assistant with an invalid start still loads"
   PART="$(printf '%s\n' "$OUT" | grep -m1 '^   /')"; PART="${PART#   }"
   assert_contains "$(cat "$PART")" "start: rm -rf x (not run: rm is neither aibos" "--load: start marked in the meta block"

#===============================================================================
# T3 setup: stub forwarder ~/.aibos/bin/aibos, a workhorse probe-start, one project per assistant
#===============================================================================

   mkdir -p "$HOME/.aibos/bin"
   FWD="$HOME/.aibos/bin/aibos"
   mk "$FWD" '#!/bin/bash
case "$1" in
   --fail)  echo "kaputt" >&2; exit 3 ;;
   --sleep) sleep 3; echo "spaet" ;;
   --long)  printf "x%.0s" $(seq 1 5000); echo ;;
   --quiet) exit 0 ;;
   *)       echo "stub $* source=$AIBOS_SESSION_SOURCE assistant=$AIBOS_ASSISTANT pwd=$(pwd -P)" ;;
esac
'
   chmod +x "$FWD"
   W="$HOME/.aibos/bin/probe-start"
   mk "$W" $'#!/bin/bash\n# worker-forwarder: ~/.aibos/bin/<program>\necho "Probe-Start: Lauf X aktiv ($AIBOS_SESSION_SOURCE)"\n'
   chmod +x "$W"
   mk "$HOME/.aibos/workers.yaml" $'programs:\n  probe-start: [worker-probe]\n'
   asst fehler $'start: aibos --fail\n'
   asst schlaf $'start: aibos --sleep\n'
   asst lang $'start: aibos --long\n'
   asst still $'start: aibos --quiet\n'
   asst pferd $'start: probe-start\n'
   proj() { mk "$D/P-$1/@/p.md" $'# P\n'; mk "$D/P-$1/.aibos/config.yaml" "assistant: $1"$'\n'; }
   for N in ohne starter fremd kette fehler schlaf lang still pferd; do proj "$N"; done
   mk "$D/P-pferd/.aibos/lock.yaml" $'packages:\n  worker-probe:\n    version: 0.1.0\n'
   json() { printf '{"session_id":"%s","hook_event_name":"SessionStart","source":"%s","cwd":"%s"}' "$3" "$2" "$1"; }
   HOOK() { json "$1" "${2:-startup}" "${3:-s-$RANDOM}" | IN "$SANDBOX" "$SRC/bin/aibos" --context --session 2>&1; }

#===============================================================================
# T3: startup runs the start command after the context of the assistant, before AIBOS-TICKET
#===============================================================================

   OUT="$(HOOK "$D/P-starter")"
   assert_contains "$OUT" "AIBOS-ASSISTANT-START (start command of assistant starter, exit 0):" "startup: block"
   assert_contains "$OUT" $'<aibos-assistant-start name="starter">\nstub --version source=startup assistant=starter pwd='"$D/P-starter"$'\n</aibos-assistant-start name="starter">' "startup: output, environment, cwd of the project"
   BEFORE="${OUT%%AIBOS-ASSISTANT-START*}"
   assert_contains "$BEFORE" '</aibos-assistant name="starter">' "block after the context of the assistant"
   for S in resume clear compact; do
      assert_contains "$(HOOK "$D/P-starter" "$S" "s-fix")" "source=$S assistant=starter" "$S: start runs again with AIBOS_SESSION_SOURCE=$S"
   done
   OUT="$(HOOK "$D/P-ohne")"
   assert_contains "$OUT" '<aibos-assistant name="ohne"' "without start: assistant loaded"
   assert_not_contains "$OUT" "AIBOS-ASSISTANT-START" "without start: no block"
   assert_not_contains "$OUT" "start of assistant" "without start: no warning"
   assert_not_contains "$(HOOK "$D/P-still")" "AIBOS-ASSISTANT-START" "no output and exit 0: no block"

#===============================================================================
# T3: ST1/ST2 in the hook: nothing run, warning, the assistant stays
#===============================================================================

   OUT="$(HOOK "$D/P-fremd")"
   assert_contains "$OUT" "AIBOS-WARNING: start of assistant fremd not run: rm is neither aibos nor a program of a workhorse for this project" "hook ST1: warning"
   assert_contains "$OUT" '<aibos-assistant name="fremd"' "hook ST1: assistant still loaded"
   assert_contains "$(HOOK "$D/P-kette")" "AIBOS-WARNING: start of assistant kette not run: not a single command" "hook ST2: warning"

#===============================================================================
# T3: workhorse as first word (ST1, FL249)
#===============================================================================

   OUT="$(HOOK "$D/P-pferd")"
   assert_contains "$OUT" $'<aibos-assistant-start name="pferd">\nProbe-Start: Lauf X aktiv (startup)' "workhorse probe-start runs"
   assert_contains "$(AC "$D/P-pferd" --assistant pferd)" "start: probe-start" "workhorse: valid in --assistant"
   assert_contains "$(AC "$D/P-starter" --assistant pferd)" "start of the assistant pferd: probe-start is neither aibos" "workhorse without lock.yaml in the chain: ST1 error"

#===============================================================================
# T3: exit code, time limit, long output, stderr in the log, deny rule (ST3)
#===============================================================================

   OUT="$(HOOK "$D/P-fehler")"
   assert_contains "$OUT" "AIBOS-ASSISTANT-START (start command of assistant fehler, exit 3):" "exit 3: block with the code"
   assert_contains "$OUT" "AIBOS-WARNING: start of assistant fehler exited with 3" "exit 3: warning"
   assert_contains "$(cat "$HOME/.aibos/log/context.log")" "start of assistant fehler (exit 3) stderr: kaputt" "stderr in the log"
   mk "$HOME/.aibos/config.yaml" $'start_timeout: 1\n'
   T0=$SECONDS; OUT="$(HOOK "$D/P-schlaf")"; T1=$SECONDS
   assert_contains "$OUT" "AIBOS-WARNING: start of assistant schlaf timed out after 1 s" "time limit: warning"
   assert_not_contains "$OUT" "spaet" "time limit: no output"
   assert_eq "$([ $((T1 - T0)) -lt 3 ] && echo fast)" "fast" "time limit: the hook does not wait for the command"
   rm -f "$HOME/.aibos/config.yaml"
   OUT="$(HOOK "$D/P-lang")"
   assert_contains "$OUT" "… (truncated at 4000 characters)" "long output: cut"
   assert_not_contains "$OUT" "$(printf 'x%.0s' $(seq 1 4001))" "long output: at most 4000 characters"
   mkdir -p "$HOME/.claude"; mk "$HOME/.claude/settings.json" "{\"permissions\": {\"deny\": [\"Bash($FWD:*)\"]}}"
   OUT="$(HOOK "$D/P-starter")"
   assert_contains "$OUT" "AIBOS-WARNING: start of assistant starter not run: a deny or ask rule matches it" "ST3: deny rule"
   assert_not_contains "$OUT" "AIBOS-ASSISTANT-START" "ST3: nothing run"
   rm -f "$HOME/.claude/settings.json"

#===============================================================================
# T4: switch with aibos --assistant (spec 03, Wechsel): plan names start, --yes runs it
#===============================================================================

   AI() { IN "$1" "$SRC/bin/aibos" --assistant "${@:2}" 2>&1; }
   mk "$D/P-wechsel/@/p.md" $'# P\n'; mk "$D/P-wechsel/.aibos/config.yaml" $'assistant: ohne\n'
   OUT="$(AI "$D/P-wechsel" starter --plan)"
   assert_contains "$OUT" "start: aibos --version" "plan: start line of the new assistant"
   assert_not_contains "$OUT" "AIBOS-ASSISTANT-START" "plan: nothing run"
   assert_contains "$(cat "$D/P-wechsel/.aibos/config.yaml")" "assistant: ohne" "plan: nothing written"
   OUT="$(AI "$D/P-wechsel" starter --yes --session s-w1)"
   assert_contains "$OUT" "=> P-wechsel: assistant starter" "--yes: assigned"
   assert_contains "$OUT" "AIBOS-ASSISTANT-START (start command of assistant starter, exit 0):" "--yes: block"
   assert_contains "$OUT" "source=assistant assistant=starter pwd=$D/P-wechsel" "--yes: AIBOS_SESSION_SOURCE=assistant, cwd of the project"
   OUT="$(AI "$D/P-wechsel" starter --yes)"
   assert_not_contains "$OUT" "AIBOS-ASSISTANT-START" "unchanged assignment: nothing run"
   OUT="$(AI "$D/P-wechsel" none --yes)"
   assert_not_contains "$OUT" "AIBOS-ASSISTANT-START" "none: nothing run"
   assert_not_contains "$(AI "$D/P-wechsel" ohne --plan)" "start:" "plan: no start line without start"
   OUT="$(AI "$D/P-wechsel" fremd --yes)"
   assert_contains "$OUT" "AIBOS-WARNING: start of assistant fremd not run: rm is neither aibos" "switch to an invalid start: warning, assigned anyway"
   assert_contains "$(cat "$D/P-wechsel/.aibos/config.yaml")" "assistant: fremd" "switch to an invalid start: written"
   assert_not_contains "$(AC "$D/P-starter" --assistant starter --load)" "AIBOS-ASSISTANT-START" "--load does not run the start command"
