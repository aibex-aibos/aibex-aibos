# t24-umstieg.sh: v0.8, the end of the transitions from AIbex AIOS and the changeover to v0.8
# (spec 04, Legacy und Umstieg, Umstieg auf v0.8; spec 02, Arten von Vaults; V0.8, memo 13: F471, FL129, FL136, FL137)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: a python3 with PyYAML, vault §Neu bound to 0.8.0
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t24 needs a python3 with PyYAML (pip install pyyaml)"
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   unset AIBOS_HUBS AIOS_HUBS AIOS_GITHUB AIOS_HOME AIOS_PREFIX
   mk() { mkdir -p "$(dirname "$1")"; printf '%s' "$2" > "$1"; }
   at() { (cd "$1" && shift && "$@" 2>&1); }
   A() { local d="$1"; shift; at "$d" "$SRC/bin/aibos" "$@"; }
   PY() { local d="$1"; shift; at "$d" env PYTHONPATH="$SRC/lib" python3 -c "$*"; }
   G() { git -c user.name=t -c user.email=t@t "$@" >/dev/null 2>&1; }
   N="$SANDBOX/work/§Neu"; mk "$N/.aibos/config.yaml" $'aibos: 0.8.0\n'; mkdir -p "$N/@"

#===============================================================================
# end of the transitions: no AIOS_<x>, no aibex-aios as aibex-aibos, no requires.aios (F471)
#===============================================================================

   OUT="$(at "$N" env -u AIBOS_HUBS AIOS_HUBS="eins=file:///x/eins" PYTHONPATH="$SRC/lib" python3 -c "
from aibos import hub
print(' '.join(h.name for h in hub.hub_list()))")"
   assert_not_contains "$OUT" "eins" "AIOS_HUBS is not read"
   assert_not_contains "$OUT" "note: AIOS_HUBS" "no note on AIOS_HUBS"
   assert_eq "$(PY "$N" "from aibos import legacy; print(sorted(legacy.package_env(AIBOS_DATA='d', PATH='p').items()))")" \
      "[('AIBOS_DATA', 'd'), ('PATH', 'p')]" "variables for packages only under the new name"
   mk "$N/.aibos/config.yaml" $'aibos: 0.8.0\nhubs:\n  - aibex-aios\n'
   assert_eq "$(PY "$N" "from aibos import hub; print(' '.join(h.name for h in hub.hub_list()))")" \
      "aibex-aios" "hubs: aibex-aios stays aibex-aios"
   mk "$N/.aibos/config.yaml" $'aibos: 0.8.0\n'
   assert_eq "$(PY "$N" "from aibos import fetch; print(fetch.parse_spec('aibex-aios/skill-memo~=6.1')[:2])")" \
      "('aibex-aios', 'skill-memo')" "full name with aibex-aios is not rewritten"
   assert_eq "$(PY "$N" "from aibos import legacy; print(legacy.url('https://github.com/aibex-aios/skill-memo'))")" \
      "https://github.com/aibex-aios/skill-memo" "addresses on GitHub are not rewritten"
   mk "$SANDBOX/alt/manifest.yaml" $'name: knowledge-alt\nversion: 1.0.0\ntype: knowledge\ndescription: x\nrequires:\n  aios: ">=0.6,<0.7"\n'
   assert_contains "$(PY "$N" "from aibos import package
try:
    package.load(__import__('pathlib').Path('$SANDBOX/alt'))
except package.ManifestError as e:
    print(e)")" 'requires needs aibos: "<range>"' "requires.aios is not read"
   mkdir -p "$N/@/@!Package/skill-x"; mk "$N/@/@!Package/skill-x/.aios-deploy" $'package: skill-x\n'
   assert_eq "$(PY "$N" "from aibos import legacy; print(legacy.marker_file(__import__('pathlib').Path('@/@!Package/skill-x')))")" \
      "None" "the marker .aios-deploy is not read"

#===============================================================================
# Altbindung aios: in .aios/config.yaml: only reported (spec 02, Arten von Vaults; FL137)
#===============================================================================

   O="$SANDBOX/work/§Alt"; mk "$O/.aios/config.yaml" $'aios: 0.6.6\n'; mkdir -p "$O/@" "$O/P/@"
   MSG="*** aibos: $O is still bound with aios: 0.6.6; rebind it with AIBOS v0.7.3 first (aibos --activate v0.7.3 $O)"
   assert_eq "$(PY "$O/P" "from aibos import config; c = config.load('.'); print(c.kind, c.binding, c.aibos)")" "alt 0.6.6 None" "Altbindung: kind alt, for the message"
   assert_eq "$(cd "$O/P" && "$SRC/bin/aibos" --context --id 2>/dev/null)" "id=- files=0 cwd=$O/P mode=none" "--context --id: mode=none"
   assert_eq "$(cd "$O/P" && "$SRC/bin/aibos" --context --id 2>&1 >/dev/null)" "$MSG" "--context --id: the message on stderr (wording of spec 04)"
   OUT="$(A "$SANDBOX" --activate v0.8.0 "$O" --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "--activate on an Altbindung: abort"
   assert_contains "$OUT" "$MSG" "--activate: the message of spec 04"
   assert_not_contains "$OUT" "plan:" "--activate: no plan"
   [ ! -e "$O/.aibos" ] && ok || fail "--activate on an Altbindung writes nothing"
   mk "$O/.aios/config.yaml" $'legacy: ai-brain\n'
   assert_eq "$(PY "$O" "from aibos import config; print(config.load('.').kind)")" "none" "legacy: in .aios/config.yaml is not read"
   mk "$O/.aibos/config.yaml" $'aibos: 0.8.0\n'; mk "$O/.aios/config.yaml" $'aios: 0.6.6\n'
   assert_eq "$(PY "$O" "from aibos import config; c = config.load('.'); print(c.kind, c.binding)")" "aibos 0.8.0" ".aibos/ alone decides"
   rm -rf "$O/.aibos"; mk "$O/P/.aios/config.yaml" $'aios: 0.6.6\n'; rm -rf "$O/.aios"
   assert_eq "$(PY "$O/P" "from aibos import config; print(config.load('.').binding)")" "None" ".aios/ counts only at the vault root"

#===============================================================================
# a vault file that still names aibex-aios: a note in the plan of --activate (spec 04, Umstieg auf v0.8)
#===============================================================================

   export HOME="$SANDBOX/home7" AIBOS_CLAUDE_DIR="$SANDBOX/home7/.claude"; mkdir -p "$HOME"
   export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
   YAML="$(python3 -c 'import os, yaml; print(os.path.dirname(yaml.__file__))')"
   mkdir -p "$SANDBOX/fake"
   printf '#!/bin/bash\ncp -R "%s" "$(dirname "$1")"/lib/python*/site-packages/\n' "$YAML" > "$SANDBOX/fake/pip"
   chmod +x "$SANDBOX/fake/pip"
   export AIBOS_PIP="$SANDBOX/fake/pip"            # PyYAML without network
   K73="$SANDBOX/k073"; mkdir -p "$K73"
   git -C "$SRC" archive v0.7.3 | tar -x -C "$K73"
   G -C "$K73" init -q; G -C "$K73" add -A; G -C "$K73" commit -q -m v0.7.3; G -C "$K73" tag v0.7.3
   K08="$SANDBOX/k080"                             # sandbox clone of the working tree with a tag v0.8.0
   (cd "$SRC" && git -c core.quotePath=false ls-files -co --exclude-standard) | while IFS= read -r F; do
      [ -e "$SRC/$F" ] || continue
      mkdir -p "$K08/$(dirname "$F")"; cp -p "$SRC/$F" "$K08/$F"
   done
   G -C "$K08" init -q; G -C "$K08" add -A; G -C "$K08" commit -q -m v0.8.0; G -C "$K08" tag v0.8.0

#===============================================================================
# a computer as v0.7 leaves it: v0.7.3 installed, link ~/.aios, alias ~/.aibos/bin/aios, places of
# ~/.aios in installations.yaml, workers.yaml, repo and a hook; 0.6.6 installed (spec 01, Abnahmetest)
#===============================================================================

   OUT="$(at "$SANDBOX" "$K73/bin/aibos" --install v0.7.3 --yes)"; RC=$?
   [ "$RC" == "0" ] && [ -x "$HOME/.aibos/bin/aibos" ] && [ -d "$HOME/.aibos/versions/v0.7.3" ] && ok || fail "0.7.3 installed: $OUT"
   assert_eq "$(readlink "$HOME/.aibos/bin/aios")" "aibos" "0.7.3: alias ~/.aibos/bin/aios"
   ln -s "$HOME/.aibos" "$HOME/.aios"
   mkdir -p "$HOME/.aibos/versions/v0.6.6/bin"
   printf 'v0.6.6: %s/.aios/versions/v0.6.6\n' "$HOME" >> "$HOME/.aibos/installations.yaml"
   printf 'programs:\n  yt-dlp:\n    path: ~/.aios/workers/yt-dlp\n' > "$HOME/.aibos/workers.yaml"
   printf '%s/.aios/repo-clone\n' "$HOME" > "$HOME/.aibos/repo"
   python3 - "$AIBOS_CLAUDE_DIR/settings.json" "$HOME" <<'EOF'
import json, sys
f, home = sys.argv[1], sys.argv[2]
d = json.load(open(f))
d["hooks"]["SessionStart"][0]["hooks"][0]["command"] = home + "/.aios/bin/aibos --context --session"
d["hooks"].setdefault("Stop", []).append({"hooks": [{"type": "command", "command": home + "/.aios/other/tool"}]})
json.dump(d, open(f, "w"), indent=2)
EOF
   W="$SANDBOX/work/§Sieben"; mk "$W/.aios/config.yaml" $'aios: 0.6.6\n'; mkdir -p "$W/@"   # a known vault with Altbindung
   mkdir -p "$HOME/.aibos/sessions"; printf 'cwd: "%s"\n' "$W" > "$HOME/.aibos/sessions/s1.yaml"

#===============================================================================
# aibos --install v0.8.0: the changeover as its own first plan (spec 04, Umstieg auf v0.8)
#===============================================================================

   OUT="$(at "$SANDBOX" "$K08/bin/aibos" --install v0.8.0 --plan)"; RC=$?
   assert_eq "$RC" "0" "changeover: --plan exit 0"
   assert_contains "$OUT" "changeover to AIbex AIBOS 0.8 (spec 04, Umstieg auf v0.8)" "changeover: own first plan"
   assert_contains "$OUT" "$HOME/.aibos/installations.yaml: ~/.aios -> ~/.aibos (1 line)" "step 1: installations.yaml"
   assert_contains "$OUT" "$HOME/.aibos/workers.yaml: ~/.aios -> ~/.aibos (1 line)" "step 1: workers.yaml"
   assert_contains "$OUT" "$HOME/.aibos/repo: ~/.aios -> ~/.aibos (1 line)" "step 1: repo"
   assert_contains "$OUT" "$AIBOS_CLAUDE_DIR/settings.json: ~/.aios -> ~/.aibos in 1 AIBOS hook" "step 1: own hooks only (FL129)"
   assert_contains "$OUT" "remove the link $HOME/.aios" "step 2: the link"
   assert_contains "$OUT" "remove the alias $HOME/.aibos/bin/aios" "step 2: the alias"
   assert_contains "$OUT" "(note: AIOS v0.6.6 in" "step 3: 0.6.x named"
   assert_contains "$OUT" "remove it with aibos --remove-version v0.6.6" "step 3: with the command"
   assert_contains "$OUT" "(note: vault $W is still bound with aios: 0.6.6; run before the changeover: aibos --activate v0.7.3 $W)" "step 4: vault with Altbindung"
   assert_not_contains "$OUT" "aibos --install v0.7.3" "step 4: v0.7.3 is installed, no install named"
   assert_contains "$OUT" "(then: the plan of the installation in ~/.aibos)" "the second plan is named"
   [ -L "$HOME/.aios" ] && [ -L "$HOME/.aibos/bin/aios" ] && grep -q "/.aios/" "$HOME/.aibos/installations.yaml" && ok || fail "--plan writes nothing"

   OUT="$(at "$SANDBOX" "$K08/bin/aibos" --install v0.8.0 --yes)"; RC=$?
   assert_eq "$RC" "0" "changeover: exit 0"
   [ ! -e "$HOME/.aios" ] && [ ! -L "$HOME/.aios" ] && ok || fail "the link ~/.aios is gone"
   [ ! -e "$HOME/.aibos/bin/aios" ] && [ ! -L "$HOME/.aibos/bin/aios" ] && ok || fail "the alias is gone"
   [ -d "$HOME/.aibos/versions/v0.7.3" ] && [ -d "$HOME/.aibos/versions/v0.8.0" ] && ok || fail "both versions under ~/.aibos"
   assert_not_contains "$(cat "$HOME/.aibos/installations.yaml" "$HOME/.aibos/workers.yaml" "$HOME/.aibos/repo")" ".aios" "no ~/.aios left in the files"
   assert_contains "$(cat "$HOME/.aibos/workers.yaml")" "path: ~/.aibos/workers/yt-dlp" "workers.yaml: ~/.aios -> ~/.aibos"
   SETTINGS="$(cat "$AIBOS_CLAUDE_DIR/settings.json")"
   assert_eq "$(grep -c "$HOME/.aibos/bin/aibos --context --" <<< "$SETTINGS")" "3" "three hooks with ~/.aibos/bin/aibos"
   assert_contains "$SETTINGS" "$HOME/.aios/other/tool" "a foreign hook stays untouched"
   assert_eq "$("$HOME/.aibos/bin/aibos" ---version)" "0.6.0" "forwarder 0.6.0"
   assert_eq "$(at "$N" "$HOME/.aibos/bin/aibos" --version)" "0.8.0" "the vault runs with 0.8.0"
   assert_contains "$(at "$SANDBOX" "$K08/bin/aibos" --install v0.8.0 --yes)" "nothing to do" "second install: nothing to do (I8)"
   assert_contains "$(at "$W" "$HOME/.aibos/bin/aibos" --context --id 2>&1)" "is still bound with aios: 0.6.6" "the forwarder reports the Altbindung"

#===============================================================================
# a real folder in place of the link: abort before step 1, naming it
#===============================================================================

   H2="$SANDBOX/home8"; mkdir -p "$H2/.aios" "$H2/.aibos/bin"
   OUT="$(at "$SANDBOX" env HOME="$H2" AIBOS_CLAUDE_DIR="$H2/.claude" "$K08/bin/aibos" --install v0.8.0 --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "real ~/.aios: abort"
   assert_contains "$OUT" "$H2/.aios is not a link but a real folder" "real ~/.aios: named"
   [ -d "$H2/.aios" ] && [ ! -e "$H2/.aibos/versions" ] && ok || fail "real ~/.aios: nothing written"

#===============================================================================
# aibos --activate v0.8.0: a vault file that still names aibex-aios is noted, changed by hand
#===============================================================================

   S="$SANDBOX/work/§Hub"; mk "$S/.aibos/config.yaml" $'aibos: 0.7.3\nhubs:\n  - aibex-aios\n'; mkdir -p "$S/@"
   OUT="$(at "$SANDBOX" "$HOME/.aibos/bin/aibos" --activate v0.8.0 "$S" --plan)"
   assert_contains "$OUT" "note: $S/.aibos/config.yaml still names aibex-aios (line 3); change it to aibex-aibos by hand" "--activate: note on aibex-aios"
   assert_contains "$(cat "$S/.aibos/config.yaml")" "aibex-aios" "--plan changes nothing"
   mk "$S/.aibos/workspace.yaml" $'projects:\n- name: aibex-aibos\n  remote: aibex-aibos\n  path: A/@Package/aibex-aios\n'   # B75, F484
   mk "$S/.aibos/lock.yaml" $'packages:\n  skill-memo:\n    repo: "https://github.com/aibex-aios/skill-memo"\n'
   OUT="$(at "$SANDBOX" "$HOME/.aibos/bin/aibos" --activate v0.8.0 "$S" --plan)"
   assert_not_contains "$OUT" "workspace.yaml still names aibex-aios" "B75: a path ending in aibex-aios is no hub"
   assert_contains "$OUT" "note: $S/.aibos/lock.yaml still names aibex-aios (line 3); change it to aibex-aibos by hand" "B75: the old hub in a GitHub URL"
   rm -f "$S/.aibos/workspace.yaml" "$S/.aibos/lock.yaml"
