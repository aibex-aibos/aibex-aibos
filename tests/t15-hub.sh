# t15-hub.sh: step 3 of the plan v0.4 (V0.4, memos 18, 35) - test hubs, hub list, aibos --hubs,

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac
# aibos --library, the git source of the resolver (spec 04, 06)

#===============================================================================
# setup: a python3 with PyYAML, test hubs built from tests/hub/, vault §Demo
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t15 needs a python3 with PyYAML (pip install pyyaml)"
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   HUBS="$("$SRC/tests/hub/build" "$SANDBOX/hubs")"
   assert_eq "$HUBS" "aibex-aibos=file://$SANDBOX/hubs/aibex-aibos aibex-hub=file://$SANDBOX/hubs/aibex-hub" "build prints AIBOS_HUBS"
   assert_eq "$(git ls-remote --tags "$SANDBOX/hubs/aibex-aibos/app-taschenrechner" | sed 's/.*refs.tags.//' | tr '\n' ' ')" "v0.3.0 v0.3.1 v0.3.2 v0.4.0 v0.4.1 v0.4.2 v0.4.3 v0.5.0 " "one tag per version"
   assert_eq "$(git -C "$SANDBOX/hubs/aibex-aibos/app-taschenrechner" show v0.4.0:manifest.yaml | sed -n 2p)" "version: 0.4.0" "tag holds its version"
   assert_eq "$(git -C "$SANDBOX/hubs/aibex-aibos/app-taschenrechner" ls-tree -r --name-only v0.4.0 | grep -c doppelt)" "0" "files of later versions not in earlier tags"
   D="$SANDBOX/work/§Demo"
   mk() { mkdir -p "$(dirname "$1")"; printf '%s' "$2" > "$1"; }
   mk "$D/.aibos/config.yaml" $'aibos: 0.4.0\n'
   mkdir -p "$D/@" "$D/P-Projekt/@"
   at() { (cd "$1" && shift && "$@" 2>&1); }
   A() { local d="$1"; shift; at "$d" "$SRC/bin/aibos" "$@"; }
   HL() { at "$1" env PYTHONPATH="$SRC/lib" python3 -c "from aibos import hub; print(' '.join(f'{h.name}={h.url}({h.origin})' for h in hub.hub_list()))"; }

#===============================================================================
# config.yaml: one-line mappings and - name: url
#===============================================================================

   CP() { PYTHONPATH="$SRC/lib" python3 -c "from aibos import config; print(config.parse('''$1'''))" 2>&1; }
   assert_eq "$(CP $'packages:\n  memo: "~=6.0"\n  k: {range: "~=0.1.0", hub: aibex-hub, only: [a, b]}')" "{'packages': {'memo': '~=6.0', 'k': {'range': '~=0.1.0', 'hub': 'aibex-hub', 'only': ['a', 'b']}}}" "packages: range or one-line mapping"
   assert_eq "$(CP $'hubs:\n  - aibex-aibos\n  - firma: https://git.example.com/aibos')" "{'hubs': ['aibex-aibos', {'firma': 'https://git.example.com/aibos'}]}" "hubs: names and name: url"

#===============================================================================
# hub list: default, home, vault root first, same name, AIBOS_HUBS
#===============================================================================

   assert_eq "$(HL "$D")" "aibex-aibos=https://github.com/aibex-aibos(default)" "default hub list"
   mk "$HOME/.aibos/config.yaml" $'hubs:\n  - aibex-hub\n  - firma: https://git.example.com/home\n'
   assert_eq "$(HL "$D")" "aibex-hub=https://github.com/aibex-hub(home) firma=https://git.example.com/home(home)" "home list replaces the default"
   mk "$D/.aibos/config.yaml" $'aibos: 0.4.0\nhubs:\n  - aibex-aibos\n  - firma: https://git.example.com/vault\n'
   assert_eq "$(HL "$D/P-Projekt")" "aibex-aibos=https://github.com/aibex-aibos(vault) firma=https://git.example.com/vault(vault) aibex-hub=https://github.com/aibex-hub(home)" "vault root first, its entry wins"
   mk "$D/P-Projekt/.aibos/config.yaml" $'hubs:\n  - nur-projekt\n'
   assert_contains "$(A "$D/P-Projekt" --config)" "hubs is not allowed here, ignored" "hubs: not in a project"
   rm "$D/P-Projekt/.aibos/config.yaml"
   assert_eq "$(A "$D" --hubs)" "aibex-aibos         https://github.com/aibex-aibos  (vault)
firma               https://git.example.com/vault  (vault)
aibex-hub           https://github.com/aibex-hub  (home)
(home: firma covered by the vault root)" "aibos --hubs: list with origin and covered names"
   assert_eq "$(AIBOS_HUBS="x=file:///x y" HL "$D")" "x=file:///x(AIBOS_HUBS) y=https://github.com/y(AIBOS_HUBS)" "AIBOS_HUBS replaces both lists"

#===============================================================================
# aibos --hubs --json (v0.8, spec 06, Hub-Liste, JSON; V0.8, memo 09: F461)
#===============================================================================

   J() { local d="$1"; shift; (cd "$d" && "$SRC/bin/aibos" --hubs --json "$@" 2>/dev/null); }
   JE() { local d="$1"; shift; (cd "$d" && "$SRC/bin/aibos" --hubs --json "$@" 2>&1 >/dev/null); }
   assert_eq "$(J "$D")" '[{"name": "aibex-aibos", "url": "https://github.com/aibex-aibos", "origin": "vault", "shadowed": false}, {"name": "firma", "url": "https://git.example.com/vault", "origin": "vault", "shadowed": false}, {"name": "aibex-hub", "url": "https://github.com/aibex-hub", "origin": "home", "shadowed": false}, {"name": "firma", "url": "https://git.example.com/home", "origin": "home", "shadowed": true}]' "--json: search order, origin, shadowed entry of home at its place"
   assert_eq "$(JE "$D")" "" "--json: nothing on stderr"
   assert_eq "$(J "$D/P-Projekt")" "$(J "$D")" "--json: same list in a project"
   assert_eq "$(J "$D" --vault)" "$(J "$D")" "--json --vault: shows the same list"
   assert_eq "$(AIBOS_HUBS="x=file:///x y" J "$D")" '[{"name": "x", "url": "file:///x", "origin": "env", "shadowed": false}, {"name": "y", "url": "https://github.com/y", "origin": "env", "shadowed": false}]' "--json: AIBOS_HUBS as origin env"
   mv "$HOME/.aibos/config.yaml" "$SANDBOX/home-config.yaml"; mk "$D/.aibos/config.yaml" $'aibos: 0.4.0\n'
   assert_eq "$(J "$D")" '[{"name": "aibex-aibos", "url": "https://github.com/aibex-aibos", "origin": "default", "shadowed": false}]' "--json: the default without entry"
   assert_eq "$(J "$SANDBOX")" '[{"name": "aibex-aibos", "url": "https://github.com/aibex-aibos", "origin": "default", "shadowed": false}]' "--json: outside a vault"
   mv "$SANDBOX/home-config.yaml" "$HOME/.aibos/config.yaml"
   assert_eq "$(J "$D")" '[{"name": "aibex-hub", "url": "https://github.com/aibex-hub", "origin": "home", "shadowed": false}, {"name": "firma", "url": "https://git.example.com/home", "origin": "home", "shadowed": false}]' "--json: home only"
   assert_contains "$(A "$D" --hubs add x --json --yes)" "--json only when showing" "--json with add: error"
   assert_contains "$(A "$D" --hubs remove firma --json --yes)" "--json only when showing" "--json with remove: error"
   assert_eq "$(cat "$HOME/.aibos/config.yaml")" $'hubs:\n  - aibex-hub\n  - firma: https://git.example.com/home' "--json with add/remove: nothing written"
   mk "$D/.aibos/config.yaml" $'aibos: 0.4.0\nhubs:\n  - aibex-aibos\n  - firma: https://git.example.com/vault\n'

#===============================================================================
# aibos --hubs add / remove: plan, home or vault root, idempotent
#===============================================================================

   rm "$HOME/.aibos/config.yaml"; mk "$D/.aibos/config.yaml" $'aibos: 0.4.0\n'
   OUT="$(A "$D" --hubs add aibex-hub --plan)"
   assert_contains "$OUT" "$HOME/.aibos/config.yaml: hubs: aibex-hub https://github.com/aibex-hub" "add: plan names home"
   [ ! -e "$HOME/.aibos/config.yaml" ] && ok || fail "--plan writes nothing"
   A "$D" --hubs add aibex-hub --yes >/dev/null
   assert_contains "$OUT" "hubs: aibex-aibos https://github.com/aibex-aibos (the default, kept in the new list)" "add: the first list keeps the default"
   assert_eq "$(cat "$HOME/.aibos/config.yaml")" $'hubs:\n  - aibex-aibos\n  - aibex-hub' "add: written to home"
   A "$D" --hubs add aibex-aibos --yes >/dev/null
   A "$D" --hubs add firma https://git.example.com/aibos --vault --yes >/dev/null
   assert_eq "$(cat "$D/.aibos/config.yaml")" $'aibos: 0.4.0\nhubs:\n  - firma: https://git.example.com/aibos' "add --vault: written to the vault root"
   assert_contains "$(A "$D" --hubs add aibex-hub)" "nothing to do" "add again: nothing to do"
   A "$D" --hubs remove aibex-hub --yes >/dev/null
   assert_eq "$(cat "$HOME/.aibos/config.yaml")" $'hubs:\n  - aibex-aibos' "remove from home"
   A "$D" --hubs remove firma --vault --yes >/dev/null
   assert_eq "$(cat "$D/.aibos/config.yaml")" "aibos: 0.4.0" "remove the last vault hub: block gone"
   assert_contains "$(A "$SANDBOX" --hubs add x --vault --yes)" "is not in a vault" "--vault outside a vault"
   N="$SANDBOX/work/§Neu"; mkdir -p "$N"                  # before the binding (distribution, V0.5, memo 64)
   A "$N" --hubs add lokal file:///tmp/lokal --vault --yes >/dev/null
   assert_eq "$(cat "$N/.aibos/config.yaml")" $'hubs:\n  - lokal: file:///tmp/lokal' "add --vault in a vault without binding: only hubs:"
   assert_contains "$(A "$D" --hubs add 'bad name')" "bad name is not a hub name" "invalid hub name"
   assert_contains "$(A "$D" --hubs drop x)" "usage: aibos --hubs" "usage"
   rm "$HOME/.aibos/config.yaml"

#===============================================================================
# aibos --library: index, search, versions, hub without index
#===============================================================================

   export AIBOS_HUBS="$HUBS"
   OUT="$(A "$D" --library)"
   assert_contains "$(printf '%s\n' "$OUT" | grep app-taschenrechner | tr -s ' ')" "aibex-aibos/app-taschenrechner app Programmierbarer RPN-Taschenrechner" "library: index of aibex-aibos"
   assert_contains "$OUT" "(hub aibex-hub cannot be searched: no aibos-index, no topic aibos-package; fetch by name)" "library: hub without index"
   assert_eq "$(A "$D" --library orion | head -1 | tr -s ' ')" "aibex-aibos/knowledge-orion knowledge Die hellsten Sterne des Orion" "library: search in name and description"
   assert_eq "$(A "$D" --library skill-memo)" $'aibex-aibos/skill-memo  6.0.0 6.0.1 6.1.0\naibex-hub/skill-memo  6.0.0' "library <package>: versions per hub"
   assert_eq "$(A "$D" --library aibex-hub/skill-memo)" "aibex-hub/skill-memo  6.0.0" "library <hub>/<package>: only this hub"
   assert_contains "$(A "$D" --library gibtsnicht)" "no package matches gibtsnicht" "library: no match"
   assert_dir "$HOME/.aibos/hub/aibex-aibos/.git"
   mkdir -p "$SANDBOX/bin"; printf '#!/bin/bash\necho "$*" >> "%s/gh.log"\necho '"'"'[{"name":"memo","description":"Memo vom Topic"}]'"'"'\n' "$SANDBOX" > "$SANDBOX/bin/gh"; chmod +x "$SANDBOX/bin/gh"
   OUT="$(AIBOS_HUBS="gh-hub=https://github.com/nicht-vorhanden-aibos-test" PATH="$SANDBOX/bin:$PATH" A "$D" --library)"
   assert_contains "$OUT" "gh-hub/memo" "library: GitHub hub without index searched by topic"
   assert_contains "$(cat "$SANDBOX/gh.log")" "repo list nicht-vorhanden-aibos-test --topic aibos-package" "topic search with gh"

#===============================================================================
# git source of the resolver: versions, cache, manifest, end to end
#===============================================================================

   SRCPY() { at "$D" env PYTHONPATH="$SRC/lib" python3 -c "from aibos import hub, resolver, ui
s = hub.GitSource(hub.hub_list())
R = resolver.Request
def run(req, hubs=('aibex-aibos', 'aibex-hub')):
    try:
        out = resolver.Resolver(s, hubs, '0.4.0-dev').resolve(req)
        print(' '.join(f'{p.name}={p.version}@{p.hub}' for p in out.values()))
    except (resolver.ResolveError, ui.Abort) as e:
        print(type(e).__name__, e)
$1"; }
   assert_eq "$(SRCPY "print(sorted(s.versions('skill-memo', 'aibex-aibos')), s.versions('gibtsnicht', 'aibex-aibos'))")" "['6.0.0', '6.0.1', '6.1.0'] []" "versions from the tags, none for a missing repo"
   assert_eq "$(SRCPY "m = s.manifest('app-taschenrechner', 'aibex-aibos', '0.4.3'); print(m.name, m.version, m.elements())")" "app-taschenrechner 0.4.3 ['taschenrechner', 'taschenrechner-gui', 'knowledge']" "manifest from the cache"
   assert_dir "$HOME/.aibos/packages/aibex-aibos/app-taschenrechner/0.4.3/.git"
   assert_eq "$(SRCPY "print(len(s.commit('app-taschenrechner', 'aibex-aibos', '0.4.3')))")" "40" "commit of the cached version"
   assert_eq "$(SRCPY "run({'app-taschenrechner': R()}, hubs=('aibex-aibos',))")" "app-taschenrechner=0.5.0@aibex-aibos skill-memo=6.1.0@aibex-aibos" "end to end: taschenrechner with memo"
   assert_contains "$(SRCPY "run({'skill-memo': R()})")" "Ambiguous package skill-memo is in several hubs: aibex-aibos, aibex-hub" "end to end: memo in both hubs"
   assert_eq "$(SRCPY "run({'knowledge-scorpio': R(hub='aibex-hub')}, hubs=('aibex-aibos',))")" "knowledge-scorpio=0.1.1@aibex-hub" "end to end: hub outside the hub list"
   assert_eq "$(SRCPY "run({'test-befehl': R(repo='$SANDBOX/hubs/aibex-aibos/test-befehl')}, hubs=())")" "test-befehl=0.1.0@from:$SANDBOX/hubs/aibex-aibos/test-befehl" "end to end: --from a repo"
   assert_contains "$(SRCPY "run({'test-konflikt': R()}, hubs=('aibex-aibos',))")" "- skill-memo: no version fulfils the ranges; >=7 (test-konflikt 1.0.0)" "end to end: conflict"
   git -C "$SANDBOX/hubs/aibex-aibos/skill-memo" tag v9.9.9 v6.0.0
   assert_contains "$(SRCPY "s.manifest('skill-memo', 'aibex-aibos', '9.9.9')")" "tag v9.9.9 has version 6.0.0 in manifest.yaml" "tag and manifest must agree"
   unset AIBOS_HUBS

#===============================================================================
# every template of the test hubs is a valid package
#===============================================================================

   OUT="$(PYTHONPATH="$SRC/lib" python3 -c "
import pathlib
from aibos import package
for d in sorted(pathlib.Path('$SRC/tests/hub').glob('*/*/*/manifest.yaml')):
    if d.parent.parent.name == 'test-worker':           # workers: of v0.4 is rejected since v0.5
        try:
            package.load(d.parent); print(d.parent, 'not rejected')
        except package.ManifestError as e:
            'workers: is gone' in str(e) or print(d.parent, e)
        continue
    if d.parent.parent.name == 'worker-test-py-kaputt':  # v0.7.3: broken on purpose (t17, FL113)
        try:
            package.load(d.parent); print(d.parent, 'not rejected')
        except package.ManifestError as e:
            'must not be listed in worker.programs too' in str(e) or print(d.parent, e)
        continue
    if d.parent.parent.name == 'distribution-alt':     # v0.14: broken on purpose (t34, FL261)
        try:
            package.load(d.parent); print(d.parent, 'not rejected')
        except package.ManifestError as e:
            'a distribution with pinning needs requires.aibos >=0.14' in str(e) or print(d.parent, e)
        continue
    m = package.load(d.parent)
    problems = package.check_tree(d.parent, m)
    if d.parent.parent.name == 'mod-kaputt':            # v0.7.1: broken on purpose (t26)
        problems = [x for x in problems if 'marketplace.json is missing' not in x]
    if problems or m.name != d.parent.parent.name or str(m.version) != d.parent.name:
        print(d.parent, problems)
" 2>&1)"
   assert_eq "$OUT" "" "templates: manifest, tree, name and version fit"
