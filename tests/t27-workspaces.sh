# t27-workspaces.sh: v0.8, the workspace list ~/.aibos/workspaces.yaml with aibos --workspaces, the kind
# of a workspace and aibos --vaults --prune (spec 04, aibos --workspaces, aibos --vaults; spec 06, Arten
# der Führung, Erkennung; V0.8, memos 10, 11, 14: F463-F468, FL128)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: a python3 with PyYAML, this repo installed as v0.8.0, two vaults
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t27 needs a python3 with PyYAML (pip install pyyaml)"
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
   mk() { mkdir -p "$(dirname "$1")"; printf '%s' "$2" > "$1"; }
   at() { (cd "$1" && shift && "$@" 2>&1); }
   A() { at "$SANDBOX" "$SRC/bin/aibos" "$@"; }
   W() { at "$SANDBOX" "$SRC/bin/aibos" --workspaces "$@"; }
   PY() { at "$SANDBOX" env PYTHONPATH="$SRC/lib" python3 -c "$*"; }
   mkdir -p "$AIBOS_PREFIX"; echo "v0.8.0: $SRC" > "$AIBOS_PREFIX/installations.yaml"
   E="$SANDBOX/work/§Eins"; Z="$SANDBOX/work/§Zwei"; mkdir -p "$E" "$Z"
   LIST="$HOME/.aibos/workspaces.yaml"

#===============================================================================
# empty list
#===============================================================================

   assert_eq "$(W)" "no workspace listed; try aibos --workspaces --scan" "no entry: the message"
   assert_eq "$(W --json)" "[]" "no entry: --json []"

#===============================================================================
# aibos --activate adds the vault root, aibos --deactivate removes it (F465)
#===============================================================================

   OUT="$(A --activate v0.8.0 "$E" --plan)"
   assert_contains "$OUT" "add $E to $LIST (workspace list)" "--activate: the plan names the entry"
   [ ! -e "$LIST" ] && ok || fail "--activate --plan writes nothing"
   A --activate v0.8.0 "$E" --yes >/dev/null
   assert_eq "$(cat "$LIST")" $'# written by AIBOS (workspaces), edit with aibos --workspaces\nworkspaces:\n  - '"$E" "the file: header and the path"
   assert_contains "$(A --activate v0.8.0 "$E" --plan)" "nothing to do" "listed and bound: nothing to do"
   PY "from aibos import workspaces; workspaces.drop_entry('$E')" >/dev/null
   OUT="$(A --activate v0.8.0 "$E" --plan)"
   assert_contains "$OUT" "add $E to $LIST (workspace list)" "bound but not listed: the plan names only the entry"
   assert_not_contains "$OUT" "nothing to do" "bound but not listed: not nothing to do"
   A --activate v0.8.0 "$E" --yes >/dev/null
   A --activate v0.8.0 "$Z" --yes >/dev/null
   assert_eq "$(PY "from aibos import workspaces; print(workspaces.read())")" "['$E', '$Z']" "two entries, sorted"

#===============================================================================
# aibos --workspaces: five fields, --json
#===============================================================================

   assert_eq "$(W)" "ok       lokal  0.8.0      §Eins  $E
ok       lokal  0.8.0      §Zwei  $Z" "one line per entry: state, kind, version, name, path"
   OUT="$(W --json)"
   assert_eq "$(PY "import json; d = json.loads('''$OUT'''); print(d[0])")" \
      "{'path': '$E', 'name': '§Eins', 'version': '0.8.0', 'kind': 'lokal', 'state': 'ok'}" "--json: the keys of spec 04"
   mk "$Z/.aibos/workspace.yaml" $'projects: []\n'
   assert_contains "$(W)" "ok       aibos  0.8.0      §Zwei" "workspace.yaml: kind aibos"
   printf 'assistant: none\n' > "$Z/.aibos/config.yaml"
   assert_contains "$(W)" "unbound  aibos  -          §Zwei" "without aibos: unbound"

#===============================================================================
# kind: cloud before netz before aibos before lokal (spec 06, Erkennung; FL128)
#===============================================================================

   C="$HOME/Library/CloudStorage/GoogleDrive-x/Meine Ablage/§Wolke"; mkdir -p "$C"; mk "$C/.aibos/workspace.yaml" $'projects: []\n'
   assert_eq "$(PY "from aibos import workspaces as w
t = [('/', 'apfs'), ('$Z', 'smbfs')]
print(w.kind('$C', t), w.kind('$Z', t), w.kind('$E', t))
print(w.kind('$C', [('$C', 'smbfs')]), w.kind('$E', [('$SANDBOX/work', 'cifs')]), w.kind('$E', [('$SANDBOX', 'fuse.sshfs')]))
print(w.kind('$E', [('$SANDBOX', 'nfs'), ('$SANDBOX/work', 'apfs')]), w.kind('$E', [('$SANDBOX', 'webdav')]), w.kind('$E', [('$SANDBOX', 'afpfs')]))
print(w.unescape(r'/mnt/net\\040drive'), w.fstype('$E/gibtsnicht/tief', [('$SANDBOX', 'nfs4')]))")" \
      $'cloud netz lokal\ncloud netz netz\nlokal netz netz\n/mnt/net drive nfs4' \
      "kind: rules in order, nearest mount point wins, Linux names, missing path"
   assert_eq "$(PY "from aibos import workspaces as w; print(w.kind('$C'), w.kind('$E'))")" "cloud lokal" "kind with the mounts of this computer"

#===============================================================================
# add, remove, --scan, --prune
#===============================================================================

   U="$SANDBOX/work/§Ohne"; mkdir -p "$U/P"
   OUT="$(W add "$U/P")"; RC=$?
   [ "$RC" != "0" ] && ok || fail "add: a vault without binding aborts"
   assert_contains "$OUT" "$U is not bound to AIBOS; bind it first: aibos --activate v<version> $U" "add: hint on aibos --activate"
   assert_contains "$(W add "$SANDBOX/work")" "is not in a vault" "add: outside a vault"
   assert_contains "$(W add "$E/")" "is listed: nothing to do" "add: listed: nothing to do"
   mk "$C/.aibos/config.yaml" $'aibos: 0.8.0\n'
   OUT="$(W add "$C" --plan)"
   assert_contains "$OUT" "add $C to $LIST" "add: plan"
   W add "$C" --yes >/dev/null
   assert_contains "$(W)" "ok       cloud  0.8.0      §Wolke  $C" "add: cloud folder, path with spaces"
   assert_contains "$(cat "$LIST")" "  - $C" "path with spaces stays plain"
   PY "from aibos import workspaces; workspaces.add_entry('/x/§Doppel: punkt')" >/dev/null
   assert_contains "$(cat "$LIST")" '  - "/x/§Doppel: punkt"' "a path with ': ' is quoted"
   assert_contains "$(PY "from aibos import workspaces; print(workspaces.read())")" "'/x/§Doppel: punkt'" "the quoted path is read back"
   assert_contains "$(W remove "/x/§Doppel: punkt" --plan)" "remove /x/§Doppel: punkt from $LIST" "remove: a path that does not exist"
   W remove "/x/§Doppel: punkt" --yes >/dev/null
   assert_not_contains "$(W)" "Doppel" "remove: the entry is gone"
   assert_contains "$(W remove "$U")" "is not listed: nothing to do" "remove: not listed"

   rm -rf "$Z"
   assert_contains "$(W)" "missing  lokal  -          §Zwei  $Z" "a vault that is gone: missing"
   OUT="$(W --prune --plan)"
   assert_contains "$OUT" "remove $Z from $LIST (missing)" "--prune: plan"
   W --prune --yes >/dev/null
   assert_not_contains "$(W)" "§Zwei" "--prune: the missing entry is gone"
   assert_contains "$(W --prune)" "nothing to do" "--prune again: nothing to do"

   S="$SANDBOX/work/§Drei"; mk "$S/.aibos/config.yaml" $'aibos: 0.8.0\n'; mkdir -p "$S/@"
   mkdir -p "$HOME/.aibos/sessions"; printf 'cwd: "%s"\n' "$S" > "$HOME/.aibos/sessions/s3.yaml"
   OUT="$(W --scan --plan)"
   assert_contains "$OUT" "add $S to $LIST" "--scan: a bound vault from the search"
   assert_not_contains "$OUT" "§Ohne" "--scan: no vault without binding"
   assert_not_contains "$OUT" "add $E " "--scan: no listed vault"
   W --scan --yes >/dev/null
   assert_contains "$(W)" "§Drei" "--scan: added"
   assert_contains "$(W a b)" "usage: aibos --workspaces" "wrong call: usage"

   OUT="$(A --deactivate "$S" --plan)"
   assert_contains "$OUT" "remove $S from $LIST (workspace list)" "--deactivate: the plan names the entry"
   A --deactivate "$S" --yes >/dev/null
   assert_not_contains "$(W)" "§Drei" "--deactivate: removed"

#===============================================================================
# aibos --vaults --prune: markers of sessions in missing vaults (F466)
#===============================================================================

   printf 'cwd: "%s"\n' "$SANDBOX/work/§Weg/P" > "$HOME/.aibos/sessions/s4.yaml"
   printf 'cwd: "%s"\n' "$E" > "$HOME/.aibos/sessions/s5.yaml"
   assert_contains "$(A --vaults)" "missing" "--vaults: the vault that is gone is missing"
   OUT="$(A --vaults --prune --plan)"
   assert_contains "$OUT" "remove the marker s4.yaml of the session (vault $SANDBOX/work/§Weg is missing)" "--vaults --prune: plan"
   assert_not_contains "$OUT" "s5.yaml" "--vaults --prune: not a marker of an existing vault"
   [ -f "$HOME/.aibos/sessions/s4.yaml" ] && ok || fail "--vaults --prune --plan writes nothing"
   A --vaults --prune --yes >/dev/null
   [ ! -e "$HOME/.aibos/sessions/s4.yaml" ] && [ -f "$HOME/.aibos/sessions/s5.yaml" ] && [ -f "$HOME/.aibos/sessions/s3.yaml" ] && ok || fail "--vaults --prune: only the marker in the missing vault"
   assert_contains "$(A --vaults --prune)" "nothing to do" "--vaults --prune again: nothing to do"
