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
   unset AIBOS_HUBS
