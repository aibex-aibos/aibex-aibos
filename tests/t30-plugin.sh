# t30-plugin.sh: v0.10 - packages of type plugin (spec 06, Plugins; rule in knowledge-plugins):
#                plugin-<name> with plugin/plugin.json whose id is <name>, fetched, not deployed

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: python3 with PyYAML, vault §P bound to 0.9.0, local package repos with tags
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t30 needs a python3 with PyYAML"
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   export AIBOS_HUBS="$("$SRC/tests/hub/build" "$SANDBOX/hubs")"
   V="$SANDBOX/work/§P"; mkdir -p "$V/@" "$V/.aibos"; printf 'aibos: 0.9.0\n' > "$V/.aibos/config.yaml"
   F() { (cd "$V" && "$SRC/bin/aibos" --fetch "$@" 2>&1); }
   repo() {                                         # repo <dir> <name> <id or -> [contents]
      local R="$1"; mkdir -p "$R/plugin"
      printf 'name: %s\nversion: 0.1.0\ntype: plugin\ndescription: Probe\nrequires:\n  aibos: ">=0.9,<1.0"\n%s' "$2" "$4" > "$R/manifest.yaml"
      printf '<!doctype html><title>Probe</title>\n' > "$R/plugin/index.html"
      [ "$3" != "-" ] && printf '{"api": 1, "id": "%s", "version": "0.1.0", "title": "Probe"}\n' "$3" > "$R/plugin/plugin.json"
      git -C "$R" init -q; git -C "$R" add -A; git -C "$R" -c user.name=t -c user.email=t@t commit -qm 0.1.0; git -C "$R" tag v0.1.0
   }
   repo "$SANDBOX/src-demo" plugin-demo demo
   repo "$SANDBOX/src-falsch" plugin-falsch anders
   repo "$SANDBOX/src-leer" plugin-leer -
   repo "$SANDBOX/src-name" probe-ansicht probe-ansicht
   repo "$SANDBOX/src-inhalt" plugin-inhalt inhalt $'contents:\n  knowledge: true\n'

#===============================================================================
# a plugin with the right id: fetched into @!Package/, nothing deployed, no warning about the type
#===============================================================================

   OUT="$(F plugin-demo --from "$SANDBOX/src-demo" --plan)"
   assert_contains "$OUT" "new        plugin-demo 0.1.0" "plan: the plugin package"
   assert_not_contains "$OUT" "unknown type" "plan: plugin is a known type"
   OUT="$(F plugin-demo --from "$SANDBOX/src-demo" --yes)"; RC=$?
   assert_eq "$RC" "0" "fetch: exit 0"
   assert_file "$V/@/@!Package/plugin-demo/plugin/plugin.json"
   assert_contains "$(cat "$V/.aibos/config.yaml")" "plugin-demo:" "fetch: packages: names the plugin"
   [ ! -e "$V/.claude/skills/demo" ] && ok || fail "fetch: a plugin registers no skill"

#===============================================================================
# check when fetching: wrong id, missing plugin.json, wrong name, contents
#===============================================================================

   OUT="$(F plugin-falsch --from "$SANDBOX/src-falsch" --plan)"
   assert_contains "$OUT" "plugin: plugin.json names id anders, the package plugin-falsch needs falsch" "check: wrong id"
   OUT="$(F plugin-leer --from "$SANDBOX/src-leer" --plan)"
   assert_contains "$OUT" "plugin: plugin/plugin.json is missing" "check: plugin.json missing"
   OUT="$(F probe-ansicht --from "$SANDBOX/src-name" --plan)"
   assert_contains "$OUT" "plugin: the package probe-ansicht must be called plugin-<name>" "check: name without plugin-"
   OUT="$(F plugin-inhalt --from "$SANDBOX/src-inhalt" --plan)"
   assert_contains "$OUT" "a plugin has no contents; its files lie in plugin/" "check: a plugin has no contents"
   [ ! -e "$V/@/@!Package/plugin-falsch" ] && [ ! -e "$V/@/@!Package/plugin-leer" ] && ok || fail "check: rejected plugins not fetched"
   unset AIBOS_HUBS
