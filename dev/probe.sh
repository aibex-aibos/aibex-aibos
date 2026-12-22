#!/bin/bash
# probe.sh: probe of an AIBOS candidate on macOS, steps A1-A4 and A7 of the acceptance test
# (BW-Windows, @Spec/01 Abnahme 0.12.0.md; memo 27). Without --live everything runs in a sandbox
# HOME under /tmp and the hooks are replayed with the JSON Claude Code would send; with --live the
# real HOME of the current user (e.g. the Mac user willy) and real headless Claude sessions are used.
# Under Windows it runs in Git Bash: "C:\Program Files\Git\bin\bash.exe" probe.sh <bundle> <tag>.

   exec </dev/null

   if [ "$1" == "" ] || [ "$1" == "-?" ] || [ "$1" == "--help" ]; then
      echo '   usage: probe.sh <bundle-or-repo> <tag> [--live] [--keep]'
      echo '          probe.sh /Users/Shared/aibos-0.12.0-rc1.bundle v0.12.0-rc1          # sandbox, no Claude'
      echo '          probe.sh /Users/Shared/aibos-0.12.0-rc1.bundle v0.12.0-rc1 --live   # as willy, with Claude'
      exit 1
   fi

   SRC="$1"; TAG="$2"; LIVE=""; KEEP=""
   for A in "${@:3}"; do
      case "$A" in --live) LIVE=1 ;; --keep) KEEP=1 ;; esac
   done
   VER="${TAG#v}"
   export PATH="/opt/homebrew/bin:$PATH"             # python3 >= 3.11 (memo 10: H1)
   REAL_HOME="$HOME"
   PASS=0; FAIL=0; ROWS=()

   check() {                                         # check <step> <text> <result 0/1> [<log file>]
      if [ "$3" == "0" ]; then PASS=$((PASS+1)); ROWS+=("✅ $1  $2"); return; fi
      FAIL=$((FAIL+1)); ROWS+=("❌ $1  $2")
      if [ -n "$4" ] && [ -s "$4" ]; then             # FL24: the cause comes with the report
         while IFS= read -r L; do ROWS+=("      | $L"); done < <(tail -6 "$4")
      fi
   }
   sum() { [ -f "$1" ] && cksum < "$1" || echo none; }     # cksum: also in Git Bash

#===============================================================================
# places: sandbox or real HOME
#===============================================================================

   BEFORE_INST="$(sum "$REAL_HOME/.aibos/installations.yaml")"
   BEFORE_HOOKS="$(sum "$REAL_HOME/.claude/settings.json")"
   if [ -n "$LIVE" ]; then
      WORK="$HOME"
   else
      SBX="$(mktemp -d /tmp/aibos-probe.XXXXXX)"
      export HOME="$SBX/home"; mkdir -p "$HOME"
      export AIBOS_PREFIX="$SBX/opt"                # never read /opt/aibos of the machine
      export GIT_AUTHOR_NAME="AIBOS Probe" GIT_AUTHOR_EMAIL="probe@localhost"   # an empty HOME has no
      export GIT_COMMITTER_NAME="AIBOS Probe" GIT_COMMITTER_EMAIL="probe@localhost"   # git identity (B2)
      WORK="$HOME"
   fi
   cd "$WORK" || exit 1                              # the forwarder chooses the version by cwd (spec 04)
   K="$WORK/aibos-kandidat"
   V="$WORK/§P-Probe-Windows"
   P="$V/P-Probe-Windows"
   F="$HOME/.aibos/bin/aibos"
   native() { command -v cygpath >/dev/null 2>&1 && cygpath -m "$1" || printf '%s' "$1"; }   # C:/… under Windows
   PJ="$(native "$P")"                               # the cwd Claude Code puts into the hook JSON
   echo "=> probe of $TAG from $SRC ($([ -n "$LIVE" ] && echo "live, HOME $HOME" || echo "sandbox $SBX"))"

#===============================================================================
# A1: candidate installed, hooks in settings.json
#===============================================================================

   rm -rf "$K"
   git clone -q "$SRC" "$K" 2>/dev/null && git -C "$K" checkout -q "$TAG" 2>/dev/null
   check A1 "candidate $TAG checked out" "$([ "$(cat "$K/VERSION" 2>/dev/null)" == "$VER" ]; echo $?)"
   "$K/bin/aibos" --install "$TAG" --yes > "$WORK/probe-install.log" 2>&1
   check A1 "aibos --install $TAG --yes" "$?" "$WORK/probe-install.log"
   "$F" --versions 2>/dev/null | grep -q "v$VER"
   check A1 "installed version v$VER" "$?"
   N="$(grep -c "aibos --context" "$HOME/.claude/settings.json" 2>/dev/null)"
   check A1 "3 hooks in settings.json (found ${N:-0})" "$([ "$N" == "3" ]; echo $?)"

#===============================================================================
# A2: vault bound, project initialised, integer
#===============================================================================

   mkdir -p "$V"
   "$F" --activate "$TAG" "$V" --yes > "$WORK/probe-activate.log" 2>&1
   check A2 "aibos --activate $TAG <vault>" "$?" "$WORK/probe-activate.log"
   "$F" --init "$P" --yes > "$WORK/probe-init.log" 2>&1
   check A2 "aibos --init P-Probe-Windows" "$?" "$WORK/probe-init.log"
   "$F" --integrity "$P" > "$WORK/probe-integrity.log" 2>&1
   { git -C "$P" status --porcelain --untracked-files=all; git -C "$V" status --porcelain; } >> "$WORK/probe-integrity.log" 2>&1
   grep -q "1 of 1 project integer" "$WORK/probe-integrity.log"
   check A2 "integrity: 1 of 1 project integer" "$?" "$WORK/probe-integrity.log"
   mkdir -p "$V/@/@Rule"
   printf "# Servus\n\nJede Antwort beginnt mit 'Servus'.\n" > "$V/@/@Rule/Servus.md"

#===============================================================================
# A3: the SessionStart hook loads the rule (replayed, or a real Claude session with --live)
#===============================================================================

   HOOK="{\"cwd\":\"$PJ\",\"session_id\":\"probe-$$\",\"source\":\"startup\",\"hook_event_name\":\"SessionStart\"}"
   OUT="$(cd "$P" && printf '%s' "$HOOK" | "$F" --context --session 2>&1)"   # hooks run in the project
   printf '%s\n' "$OUT" > "$WORK/probe-session.log"
   if printf '%s' "$OUT" | grep -q "AIBOS-CONTEXT-MANDATORY"; then
      OUT="$OUT$(cat "$HOME"/.aibos/cache/*/part-*.md 2>/dev/null)"
   fi
   printf '%s' "$OUT" | grep -q "Jede Antwort beginnt mit 'Servus'"
   check A3 "SessionStart hook: rule Servus in the scope" "$?" "$WORK/probe-session.log"
   printf '%s' "$OUT" | grep -q "§P-Probe-Windows"
   check A3 "SessionStart hook: § in the path intact" "$?"
   printf '%s' "$OUT" | grep -q "AIBOS-WARNING"
   check A3 "SessionStart hook: no AIBOS-WARNING" "$([ $? != 0 ]; echo $?)"
   if [ -n "$LIVE" ]; then
      for Q in "Hallo" "Wo liegt Zipf?"; do
         A="$(cd "$P" && claude -p "$Q" 2>&1 | head -c 200)"
         printf '%s' "$A" | grep -qi "^servus"
         check A3 "claude -p \"$Q\": answer begins with Servus" "$?"
      done
   fi

#===============================================================================
# A4: a kernel skill is released without a question; a package without workers is fetched
#===============================================================================

   FT="$(printf '%s\n' "$OUT" | sed -n 's/^- aibos-integrity — \(.*\) --skill aibos-integrity$/\1/p' | head -1)"
   FT="${FT:-$F}"                                    # the forwarder as the master context names it
   REQ="{\"cwd\":\"$PJ\",\"session_id\":\"probe-$$\",\"hook_event_name\":\"PreToolUse\",\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"$FT --skill aibos-integrity\"}}"
   (cd "$P" && printf '%s' "$REQ" | "$F" --context --permit > "$WORK/probe-permit.log" 2>&1)
   echo "command: $FT --skill aibos-integrity" >> "$WORK/probe-permit.log"
   grep -q '"allow"' "$WORK/probe-permit.log"
   check A4 "PreToolUse hook: kernel skill released (allow)" "$?" "$WORK/probe-permit.log"
   (cd "$P" && "$F" --skill aibos-integrity > /dev/null 2>&1)
   check A4 "aibos --skill aibos-integrity in the project" "$?"
   if [ -n "$LIVE" ]; then
      J="$(cd "$P" && claude -p "/aibos-integrity" --setting-sources project --settings "$HOME/.claude/settings.json" --output-format json 2>&1)"   # only the AIBOS hooks, no user rules (E7)
      printf '%s' "$J" | grep -q '"permission_denials":\[\]'
      check A4 "claude -p /aibos-integrity: permission_denials empty" "$?"
   fi
   "$F" --fetch skill-memo --to "$P" --yes > "$WORK/probe-fetch.log" 2>&1
   check A4 "aibos --fetch skill-memo --to <project>" "$?" "$WORK/probe-fetch.log"
   CR=0
   for X in "$P/.aibos/lock.yaml" "$P/.aibos/config.yaml" "$V/.aibos/config.yaml" "$HOME/.claude/settings.json" "$F"; do
      [ -f "$X" ] && grep -q $'\r' "$X" && CR=1
   done
   check A4 "line ending LF in lock.yaml, config.yaml, settings.json, forwarder" "$CR"

#===============================================================================
# A5: under Windows a command outside the basic scope ends with the fixed sentence (FL6)
#===============================================================================

   if command -v cygpath >/dev/null 2>&1; then
      for C in "--workspace sync --plan" "--worker" "--mod"; do
         (cd "$P" && "$F" $C > "$WORK/probe-scope.log" 2>&1); RC=$?
         grep -q "not available on Windows in AIBOS $VER; see the spec 04" "$WORK/probe-scope.log" && [ "$RC" == "1" ]
         check A5 "aibos $C: fixed sentence, exit 1" "$?" "$WORK/probe-scope.log"
      done
   fi

#===============================================================================
# A6: the Python suite of the candidate on this platform (FL17); failing tests are named (B4)
#===============================================================================

   PY=python3; "$PY" -c "" >/dev/null 2>&1 || PY=python
   "$PY" -m unittest discover -s "$K/tests/py" > "$WORK/probe-a6.log" 2>&1; RC=$?
   N6="$(grep -o 'Ran [0-9]* tests' "$WORK/probe-a6.log" | head -1)"
   grep -E '^(FAIL|ERROR):' "$WORK/probe-a6.log" > "$WORK/probe-a6-fail.log"
   check A6 "python suite: ${N6:-no tests} OK" "$RC" "$WORK/probe-a6-fail.log"

#===============================================================================
# A7: the installation of the real user stays untouched (sandbox only)
#===============================================================================

   if [ -z "$LIVE" ]; then
      check A7 "real ~/.aibos/installations.yaml unchanged" \
         "$([ "$BEFORE_INST" == "$(sum "$REAL_HOME/.aibos/installations.yaml")" ]; echo $?)"
      check A7 "real ~/.claude/settings.json unchanged" \
         "$([ "$BEFORE_HOOKS" == "$(sum "$REAL_HOME/.claude/settings.json")" ]; echo $?)"
   fi

#===============================================================================
# report and cleanup
#===============================================================================

   { echo "=> probe of $TAG ($(date '+%Y-%m-%d %H:%M'))"; printf '%s\n' "${ROWS[@]}"; echo "=> $PASS passed, $FAIL failed"; } \
      | tee "$WORK/probe-result.txt"                # readable for others, e.g. from the Mac user hux
   if [ -z "$LIVE" ] && [ -z "$KEEP" ]; then
      chmod -R u+w "$SBX" && rm -rf "$SBX"          # installations are read-only (spec 04, I5)
   elif [ -z "$LIVE" ]; then
      echo "   kept: $SBX"
   fi
   [ "$FAIL" == "0" ]
