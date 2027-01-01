# t34-pinning.sh: v0.14 - strict and tolerant distributions (spec 06, Distributionen, Strenge;
#                 concept repo @Spec/V0.14/02, Abnahme @Spec/V0.14/01). T2: the manifest.

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: python3 with PyYAML, test hub with the probe packages, vault §P bound to 0.14.0
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t34 needs a python3 with PyYAML"
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   export AIBOS_HUBS="$("$SRC/tests/hub/build" "$SANDBOX/hubs")"
   V="$SANDBOX/work/§P"; mkdir -p "$V/@" "$V/.aibos"; printf 'aibos: 0.14.0\n' > "$V/.aibos/config.yaml"
   F() { (cd "$V" && "$SRC/bin/aibos" --fetch "$@" 2>&1); }
   M() {                                            # M <manifest as python dict literal>: OK <pinning> or ERR <message>
      PYTHONPATH="$SRC/lib" python3 -c "
from aibos import package
try:
    m = package.parse($1)
    print('OK', sorted(m.pinning.items()))
except package.ManifestError as e:
    print('ERR', e)"
   }
   D='{"name": "distribution-x", "version": "1.0.0", "type": "distribution", "description": "d", "requires": {"aibos": ">=0.14,<1.0"}'

#===============================================================================
# T2 manifest: pinning and the mapping in depends, effective pinning per package
#===============================================================================

   OUT="$(M "dict($D}, depends={'a-b': '==0.1.0'})")"
   assert_eq "$OUT" "OK [('a-b', 'strict')]" "manifest: without pinning every binding is strict"
   OUT="$(M "dict($D}, pinning='tolerant', depends={'a-b': '==0.1.0'})")"
   assert_eq "$OUT" "OK [('a-b', 'tolerant')]" "manifest: pinning tolerant for all"
   OUT="$(M "dict($D}, pinning='strict', depends={'a-b': {'range': '==0.2.0', 'pinning': 'tolerant'}, 'c-d': '==0.1.0'})")"
   assert_eq "$OUT" "OK [('a-b', 'tolerant'), ('c-d', 'strict')]" "manifest: an exception per package"
   OUT="$(M "dict($D}, pinning='tolerant', depends={'a-b': {'range': '==0.2.0', 'pinning': 'strict'}})")"
   assert_eq "$OUT" "OK [('a-b', 'strict')]" "manifest: an exception the other way"
   OUT="$(M "dict($D}, depends={'a-b': {'range': '==0.2.0'}})")"
   assert_eq "$OUT" "OK [('a-b', 'strict')]" "manifest: a mapping without pinning takes the default"
   OUT="$(M "dict($D}, requires={'aibos': '>=0.5,<0.8'}, depends={'a-b': '==0.1.0'})")"
   assert_eq "$OUT" "OK [('a-b', 'strict')]" "manifest: an old distribution without pinning stays valid"

#===============================================================================
# T2 manifest: what the check when fetching rejects (spec 06, Prüfung beim Holen)
#===============================================================================

   OUT="$(M "dict($D}, pinning='lose', depends={'a-b': '==0.1.0'})")"
   assert_contains "$OUT" "pinning must be strict or tolerant, not 'lose'" "check: wrong value of pinning"
   OUT="$(M "dict($D}, depends={'a-b': {'range': '==0.1.0', 'pinning': 'weich'}})")"
   assert_contains "$OUT" "depends: a-b: pinning must be strict or tolerant" "check: wrong value in a mapping"
   OUT="$(M "dict($D}, depends={'a-b': {'range': '~=0.2.0', 'pinning': 'tolerant'}})")"
   assert_contains "$OUT" "a distribution names exact versions: a-b: '~=0.2.0' is not ==X.Y.Z" "check: range of a mapping is exact"
   OUT="$(M "dict($D}, depends={'a-b': {'pinning': 'tolerant'}})")"
   assert_contains "$OUT" "depends: a-b: a mapping has range and optional pinning" "check: mapping without range"
   OUT="$(M "dict($D}, depends={'a-b': {'range': '==0.1.0', 'lose': True}})")"
   assert_contains "$OUT" "depends: a-b: a mapping has range and optional pinning" "check: unknown key in a mapping"
   OUT="$(M "dict($D}, type='skill', name='skill-x', pinning='strict')")"
   assert_contains "$OUT" "pinning: is only allowed for type: distribution" "check: pinning for another type"
   OUT="$(M "dict($D}, type='skill', name='skill-x', depends={'a-b': {'range': '==0.1.0'}})")"
   assert_contains "$OUT" "pinning: is only allowed for type: distribution" "check: a mapping for another type"
   for R in '>=0.9,<1.0' '*' '>=0.13.5,<1.0'; do
      OUT="$(M "dict($D}, requires={'aibos': '$R'}, pinning='tolerant', depends={'a-b': '==0.1.0'})")"
      assert_contains "$OUT" "a distribution with pinning needs requires.aibos >=0.14" "check: FL261 with requires.aibos $R"
   done
   OUT="$(M "dict($D}, requires={'aibos': '>=0.9,<1.0'}, depends={'a-b': {'range': '==0.1.0'}})")"
   assert_contains "$OUT" "a distribution with pinning needs requires.aibos >=0.14" "check: FL261 for a mapping alone"

#===============================================================================
# T2 manifest: the probe distributions of the test hub (Abnahme A7)
#===============================================================================

   for N in streng tolerant gemischt; do
      OUT="$(F "distribution-$N" --plan)"; RC=$?
      assert_eq "$RC" "0" "hub: distribution-$N can be planned"
      assert_contains "$OUT" "distribution-$N 1.0.0" "hub: plan names distribution-$N"
      assert_contains "$OUT" "assistant-probe 0.2.0" "hub: distribution-$N brings assistant-probe 0.2.0"
      assert_contains "$OUT" "skill-probe 0.1.0" "hub: distribution-$N brings skill-probe 0.1.0"
   done
   OUT="$(F distribution-alt --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "hub: distribution-alt is rejected (exit $RC)"
   assert_contains "$OUT" "a distribution with pinning needs requires.aibos >=0.14" "hub: A7, the message of FL261"
   [ ! -e "$V/.aibos/lock.yaml" ] && [ ! -e "$V/@/@!Package/distribution-alt" ] && ok || fail "hub: A7, nothing written"

#===============================================================================
# T3 resolver: strict and tolerant bindings, preference, notes (Abnahme A1-A5, A9)
#===============================================================================

   vault() {                                        # vault <name>: a fresh vault §<name> bound to 0.14.0
      V="$SANDBOX/work/§$1"; mkdir -p "$V/@" "$V/.aibos"; printf 'aibos: 0.14.0\n' > "$V/.aibos/config.yaml"
   }
   locked() {                                       # locked <package>: its version in lock.yaml
      awk -v p="  $1:" '$0 == p {f=1; next} f && /^    version:/ {print $2; exit}' "$V/.aibos/lock.yaml"
   }
   STRICT='a newer assistant-probe needs a new version of distribution-streng (or pinning: tolerant for assistant-probe), or remove it with aibos --fetch --remove distribution-streng'

   vault A1; F distribution-streng --yes >/dev/null
   OUT="$(F 'assistant-probe~=0.3.0' --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "A1: a higher version than a strict binding is a conflict"
   assert_contains "$OUT" "note: distribution-streng 1.0.0 pins assistant-probe to ==0.2.0; $STRICT" "A1: the note of FL264"

   vault A2; OUT="$(F distribution-tolerant --yes)"; RC=$?
   assert_eq "$RC" "0" "A2: a tolerant distribution is fetched"
   assert_eq "$(locked assistant-probe) $(locked skill-probe)" "0.2.0 0.1.0" "A2: without an own entry the tested versions (FL263)"
   assert_eq "$(grep -c '^    tested:' "$V/.aibos/lock.yaml")" "0" "A2: no line tested: at the tested versions"

   OUT="$(F 'assistant-probe~=0.3.0' --plan)"
   assert_contains "$OUT" "note: assistant-probe 0.3.0 is above 0.2.0 tested by distribution-tolerant 1.0.0" "A3: the plan names the deviation"
   assert_contains "$OUT" "note: skill-probe 0.2.0 is above 0.1.0 tested by distribution-tolerant 1.0.0" "A3: also for the dependency"
   OUT="$(F 'assistant-probe~=0.3.0' --yes)"; RC=$?
   assert_eq "$RC" "0" "A3: a higher version over a tolerant binding"
   assert_eq "$(locked assistant-probe) $(locked skill-probe)" "0.3.0 0.2.0" "A3: the higher package and its dependency above the tested one"
   assert_not_contains "$OUT" "overridden only with only" "A3: no hint on Übersteuern"
   L="$(cat "$V/.aibos/lock.yaml")"
   assert_contains "$L" "$(printf '  assistant-probe:\n    version: 0.3.0\n')" "A3: lock, version of assistant-probe"
   assert_eq "$(tested() { awk -v p="  $1:" '$0 == p {f=1; next} f && /^  [^ ]/ {exit} f && /^    tested:/ {print $2; exit}' "$V/.aibos/lock.yaml"; }; echo "$(tested assistant-probe) $(tested skill-probe)")" \
      "0.2.0 0.1.0" "A3: tested: next to version in lock.yaml (V0.14, memo 02)"
   T="$(awk '/^  assistant-probe:/ {f=1; next} f && /^  [^ ]/ {exit} f {print}' "$V/.aibos/lock.yaml")"
   [ "$(printf '%s\n' "$T" | grep -n '^    tested:' | cut -d: -f1)" -lt "$(printf '%s\n' "$T" | grep -n '^    required_by:' | cut -d: -f1)" ] \
      && ok || fail "A3: tested: before required_by, flat in the subset of spec 04"
   OUT="$("$SRC/bin/aibos" --integrity "$V" 2>&1)"
   assert_contains "$OUT" "note: assistant-probe 0.3.0 is above 0.2.0 tested by distribution-tolerant 1.0.0" "A6: integrity names tested: as a note (FL265)"
   W="$SANDBOX/work/§A2-ohne"; cp -R "$V" "$W"; sed -i.bak '/^    tested:/d' "$W/.aibos/lock.yaml"; rm -f "$W/.aibos/lock.yaml.bak"
   OUT2="$("$SRC/bin/aibos" --integrity "$W" 2>&1)"
   assert_eq "$(grep '^Result:' <<< "$OUT") $(grep -c '^Project\|missing' <<< "$OUT")" \
      "$(grep '^Result:' <<< "$OUT2") $(grep -c '^Project\|missing' <<< "$OUT2")" "A6: the note is no finding (same result without tested:)"
   OUT="$("$SRC/bin/aibos" --context --list "$V" 2>&1)"
   assert_contains "$OUT" "note: assistant-probe 0.3.0 is above 0.2.0 tested by distribution-tolerant 1.0.0 (§A2)" "A6: the listing of /aibos-context names it with the project (FL273)"
   OUT="$(F --yes)"
   assert_eq "$(grep -c '^    tested:' "$V/.aibos/lock.yaml")" "2" "A3: reconciling keeps tested:"

   OUT="$(F 'assistant-probe==0.1.0' --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "A4: a version below a tolerant binding is a conflict"
   assert_contains "$OUT" "note: distribution-tolerant 1.0.0 tests assistant-probe 0.2.0; a version below 0.2.0 is not allowed" "A4: the note below the tested version"
   assert_eq "$(locked assistant-probe)" "0.3.0" "A4: nothing changed"

   vault A5; F distribution-gemischt --yes >/dev/null
   OUT="$(F 'assistant-probe~=0.3.0' --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "A5: the dependency hits the strict binding of skill-probe"
   assert_contains "$OUT" "note: distribution-gemischt 1.0.0 pins skill-probe to ==0.1.0; a newer skill-probe needs a new version of distribution-gemischt (or pinning: tolerant for skill-probe)" "A5: FL264, a higher package never lifts a strict binding"
   OUT="$(F 'assistant-probe~=0.2.0' --yes)"; RC=$?
   assert_eq "$RC" "0" "A5: within the strict binding no conflict"
   assert_eq "$(locked assistant-probe) $(locked skill-probe)" "0.2.0 0.1.0" "A5: tolerant exception, strict rest"

   vault A9; F distribution-tolerant --yes >/dev/null; F 'assistant-probe~=0.3.0' --yes >/dev/null
   sed -i.bak '/^  assistant-probe:/d' "$V/.aibos/config.yaml"
   OUT="$(F --yes)"; RC=$?
   assert_eq "$RC" "0" "A9: reconcile without the own entry"
   assert_eq "$(locked assistant-probe)" "0.3.0" "A9: no silent return (FL266)"
   OUT="$(F --upgrade assistant-probe --yes)"; RC=$?
   assert_eq "$RC" "0" "A9: --upgrade of a dependency in lock.yaml (FL272)"
   assert_eq "$(locked assistant-probe) $(locked skill-probe)" "0.2.0 0.1.0" "A9: back to the tested versions with --upgrade"
   assert_eq "$(grep -c '^    tested:' "$V/.aibos/lock.yaml")" "0" "A9: back at the tested versions, no line tested:"
   OUT="$(F --upgrade kein-paket --plan)"; RC=$?
   [ "$RC" != "0" ] && ok || fail "A9: --upgrade of a package neither in packages: nor in lock.yaml"
   assert_contains "$OUT" "kein-paket is not in packages:" "A9: the message stays"
   unset AIBOS_HUBS
