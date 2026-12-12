# t29-style.sh: v0.9, the dialog style: settings: of @/@Style/style.md along the chain, defaults,
# trust.<name> from trust.general, warnings, old keys until v0.10, aibos --style [--json] (spec 02,
# Dialog-Stil; spec 03, Style-Schlüssel; spec 04; V0.9, memos 06, 08: FL175-FL192)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: vault §S bound to this version, projects P-Alpha and Q-Beta
#===============================================================================

   VER="$(cat "$SRC/VERSION")"
   V="$SANDBOX/§S"; PA="$V/P-Alpha"; QB="$V/Q-Beta"
   mkdir -p "$V/.aibos" "$V/@" "$PA/@" "$QB/@"
   printf 'aibos: %s\n' "$VER" > "$V/.aibos/config.yaml"
   A() { local d="$1"; shift; (cd "$d" && "$SRC/bin/aibos" "$@" </dev/null 2>&1); }
   J() { python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$1"; }
   style() { mkdir -p "$1/@/@Style"; printf '%s\n' "${@:2}" > "$1/@/@Style/style.md"; }

#===============================================================================
# defaults without style.md
#===============================================================================

   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "output         standard (default)" "default output"
   assert_contains "$OUT" "trust.general  standard (default)" "default trust.general"
   assert_contains "$OUT" "trust.sync     ask (from trust.general)" "trust.sync read by aibos-sync, from trust.general"
   assert_not_contains "$OUT" "warning" "no warning without style.md"
   assert_contains "$OUT" "path           $PA" "path of cwd"

#===============================================================================
# chain: the deepest wins; trust.<name> from trust.general (FL177)
#===============================================================================

   style "$V" '---' 'settings:' '  trust.general: high' '---' '' 'Text: trust.general: low'
   style "$PA" '---' 'settings:' '  trust.general: low   # strict here' '---'
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "trust.general  low ($PA/@/@Style/style.md)" "P-Alpha: low from P-Alpha"
   assert_contains "$OUT" "trust.sync     ask (from trust.general)" "P-Alpha: trust.sync ask"
   OUT="$(A "$QB" --style)"
   assert_contains "$OUT" "trust.general  high ($V/@/@Style/style.md)" "Q-Beta: high from the vault root"
   assert_contains "$OUT" "trust.sync     auto (from trust.general)" "Q-Beta: trust.sync auto"
   assert_contains "$(A "$V" --style "$PA")" "trust.general  low" "--style <path>"
   JS="$(A "$QB" --style --json)"
   assert_eq "$(echo "$JS" | J 'sorted(d)')" "['notes', 'path', 'settings', 'warnings']" "JSON: fields of the object"
   assert_eq "$(echo "$JS" | J 'sorted(d["settings"][0])')" "['key', 'source', 'value']" "JSON: fields of a setting"
   assert_eq "$(echo "$JS" | J '[(s["key"], s["value"]) for s in d["settings"]]')" \
      "[('output', 'standard'), ('trust.general', 'high'), ('trust.sync', 'auto')]" "JSON: keys and values"
   assert_eq "$(echo "$JS" | J 'd["settings"][2]["source"]')" "from trust.general" "JSON: source of a derived key"

#===============================================================================
# UserPromptSubmit hook: line AIBOS-STYLE only with trust.general: low (spec 02, Hooks; memo 26: B84)
#===============================================================================

   ADV() { printf '{"cwd": "%s"}' "$1" | (cd "$SANDBOX" && "$SRC/bin/aibos" --context --advise 2>&1); }
   assert_contains "$(ADV "$PA")" "
AIBOS-STYLE: trust.general is low. Before your first tool call for this prompt, even a read-only one (ls, Read, Glob, Grep, git status), show the plan and ask, also when the prompt itself asks for the check; only loading the master context and the assistant comes before." "advise in P-Alpha (low): the line of the spec"
   assert_not_contains "$(ADV "$QB")" "AIBOS-STYLE" "advise in Q-Beta (high): no line"

#===============================================================================
# forms: nested level, quotes, text below the frontmatter without effect (FL175)
#===============================================================================

   style "$QB" '---' 'title: Stil' 'settings:' '  output: "detailed"' '  trust:' '    sync: ask' '---' 'settings:' '  output: brief'
   OUT="$(A "$QB" --style)"
   assert_contains "$OUT" "output         detailed ($QB/@/@Style/style.md)" "quoted value"
   assert_contains "$OUT" "trust.sync     ask ($QB/@/@Style/style.md)" "nested trust: / sync:"
   assert_contains "$OUT" "trust.general  high ($V/@/@Style/style.md)" "trust.general still from the root"
   style "$QB" 'settings:' '  output: brief'
   assert_contains "$(A "$QB" --style)" "output         standard (default)" "without frontmatter nothing is read"

#===============================================================================
# warnings: invalid value, unknown key, trust.<name> read by no skill, unreadable (FL181, FL182)
#===============================================================================

   style "$PA" '---' 'settings:' '  trust.general: maybe' '  trust.foo: auto' '  colour: red' '---'
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "trust.general  standard (default)" "invalid value: the default applies (FL182)"
   assert_contains "$OUT" "warning        trust.general: maybe in $PA/@/@Style/style.md is not one of low, standard, high; the default applies" "invalid value: warning"
   assert_contains "$OUT" "warning        trust.foo is read by no skill ($PA/@/@Style/style.md)" "trust.foo: warning"
   assert_not_contains "$OUT" "trust.foo      " "trust.foo is not listed"
   assert_contains "$OUT" "warning        unknown key colour in $PA/@/@Style/style.md, ignored" "unknown key: warning"
   assert_contains "$(A "$PA" --context)" "Warning: trust.foo is read by no skill ($PA/@/@Style/style.md)" "block: line Warning (spec 02)"
   mkdir -p "$PA/.claude/skills/probe"
   printf -- '---\nname: probe\nversion: 0.1.0\nstyle:\n  - trust.foo\n---\n' > "$PA/.claude/skills/probe/SKILL.md"
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "trust.foo      auto ($PA/@/@Style/style.md)" "registered skill reads trust.foo: listed"
   assert_not_contains "$OUT" "trust.foo is read by no skill" "registered skill reads trust.foo: no warning"
   assert_not_contains "$(A "$QB" --style)" "trust.foo" "skills of P-Alpha do not count in Q-Beta"
   style "$PA" '---' 'settings:' '  output: brief'
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "frontmatter not readable" "no closing ---: warning"
   assert_contains "$OUT" "output         standard (default)" "unreadable file ignored"
   style "$PA" '---' 'settings: brief' '---'
   assert_contains "$(A "$PA" --style)" "settings: is not a mapping" "settings: as a scalar: warning"
   rm -rf "$PA/@/@Style" "$QB/@/@Style"

#===============================================================================
# old keys until v0.10: rule Geführter Dialog — Schalter, sync: auto-push (FL176, FL183)
#===============================================================================

   mkdir -p "$V/@/@Rule"; RULE="$V/@/@Rule/Geführter Dialog — Schalter.md"
   rm -f "$V/@/@Style/style.md"
   printf '# Schalter\n\n```\nverbose: aus\nyes: an\n```\n' > "$RULE"
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "output         brief (verbose: aus in $RULE)" "verbose: aus gives brief"
   assert_contains "$OUT" "trust.general  standard (yes: an in $RULE)" "yes: an gives standard"
   assert_contains "$OUT" "note           verbose: aus in $RULE is still read until v0.10; move it to @/@Style/style.md." "note on verbose"
   assert_contains "$OUT" "note           yes: an in $RULE is still read until v0.10" "note on yes"
   assert_contains "$(A "$PA" --context)" "Note: verbose: aus in $RULE is still read until v0.10; move it to @/@Style/style.md." "block: line Note (spec 02)"
   style "$V" '---' 'settings:' '  output: detailed' '---'
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "output         detailed ($V/@/@Style/style.md)" "style.md before the old switch"
   assert_contains "$OUT" "note           verbose: aus" "the note stays"
   rm -f "$RULE"
   printf 'aibos: %s\nsync: auto-push\n' "$VER" > "$V/.aibos/config.yaml"
   OUT="$(A "$PA" --style)"
   assert_contains "$OUT" "trust.sync     auto (sync: auto-push in $V/.aibos/config.yaml)" "sync: auto-push gives trust.sync auto"
   assert_contains "$OUT" "note           sync: auto-push in $V/.aibos/config.yaml is still read until v0.10; move it to trust.sync in @/@Style/style.md." "note on auto-push"
   style "$V" '---' 'settings:' '  trust.sync: ask' '---'
   assert_contains "$(A "$PA" --style)" "trust.sync     ask ($V/@/@Style/style.md)" "trust.sync of style.md before auto-push"
   printf 'aibos: %s\n' "$VER" > "$V/.aibos/config.yaml"

#===============================================================================
# usage and outside a workspace
#===============================================================================

   O="$SANDBOX/plain"; mkdir -p "$O"
   assert_exit 1 A "$O" --style
   assert_contains "$(A "$O" --style)" "Kein AIBOS-Workspace: $O" "outside a workspace"
   assert_contains "$(A "$PA" --style a b)" "usage: aibos --style [<path>] [--json]" "two paths: usage"
   assert_contains "$(A "$PA" --style --foo)" "usage: aibos --style" "unknown option: usage"
   assert_exit 0 A "$PA" --style
