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
