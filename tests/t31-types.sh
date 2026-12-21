# t31-types.sh: v0.11 - package type workflow (loaded like knowledge, FL226) and the package logo
#               logo/logo.png with warnings when fetching (spec 06, Logo; FL227)

   case "$SANDBOX" in */aibos-test.*) ;; *) echo "*** run via tests/run, never directly (it would touch the real HOME)" >&2; exit 1;; esac

#===============================================================================
# setup: python3 with PyYAML, vault §P bound to 0.11.0, local package repos with tags
#===============================================================================

   PYDIR=""
   for P in $(type -ap python3) /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
      [ -x "$P" ] && "$P" -c "import yaml" 2>/dev/null && { PYDIR="$(dirname "$P")"; break; }
   done
   [ -n "$PYDIR" ] && ok || fail "t31 needs a python3 with PyYAML"
   export PATH="$PYDIR:/usr/bin:/bin:/usr/sbin:/sbin"
   export AIBOS_HUBS="$("$SRC/tests/hub/build" "$SANDBOX/hubs")"
   V="$SANDBOX/work/§P"; mkdir -p "$V/@" "$V/.aibos"; printf 'aibos: 0.11.0\n' > "$V/.aibos/config.yaml"
   F() { (cd "$V" && "$SRC/bin/aibos" --fetch "$@" 2>&1); }
   commit() { git -C "$1" init -q; git -C "$1" add -A; git -C "$1" -c user.name=t -c user.email=t@t commit -qm 0.1.0; git -C "$1" tag v0.1.0; }
   png() {                                          # png <file> <width> <height> <colour type>
      python3 - "$@" <<'EOF'
import struct, sys, zlib
f, w, h, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
ch = {0: 1, 2: 3, 4: 2, 6: 4}[c]
raw = b"".join(b"\x00" + b"\x00" * (w * ch) for _ in range(h))
def chunk(k, d): return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
open(f, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, c, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
EOF
   }
   knowledge() {                                    # knowledge <dir> <name> <type>
      local R="$1"; mkdir -p "$R/knowledge/@Rule/Demo"
      printf 'name: %s\nversion: 0.1.0\ntype: %s\ndescription: Probe\nrequires:\n  aibos: ">=0.11,<1.0"\ncontents:\n  knowledge: true\n' "$2" "$3" > "$R/manifest.yaml"
      printf '# Demo-Ablauf\n\nRegel des Workflows %s: erst denken, dann bauen.\n' "$2" > "$R/knowledge/@Rule/Demo/Demo.md"
   }

#===============================================================================
# a package of type workflow: known type, no module, its rule in the master context
#===============================================================================

   knowledge "$SANDBOX/src-wf" workflow-demo workflow; commit "$SANDBOX/src-wf"
   OUT="$(F workflow-demo --from "$SANDBOX/src-wf" --plan)"
   assert_contains "$OUT" "new        workflow-demo 0.1.0" "workflow: plan names the package"
   assert_not_contains "$OUT" "unknown type" "workflow: a known type"
   OUT="$(F workflow-demo --from "$SANDBOX/src-wf" --yes)"; RC=$?
   assert_eq "$RC" "0" "workflow: fetch exit 0"
   assert_not_contains "$OUT" "unknown type" "workflow: no warning about the type when fetching"
   assert_file "$V/@/@!Package/workflow-demo/knowledge/@Rule/Demo/Demo.md"
   OUT="$(cd "$V" && "$SRC/bin/aibos" --context 2>&1)"
   assert_contains "$OUT" "Regel des Workflows workflow-demo: erst denken, dann bauen." "workflow: its rule in the master context"
   OUT="$("$PYDIR/python3" -c "import sys; sys.path.insert(0, '$SRC/lib'); from aibos import package; m = package.load('$SANDBOX/src-wf'); print(m.type, m.is_module, m.elements())")"
   assert_eq "$OUT" "workflow False ['knowledge']" "workflow: no module, the one element knowledge"

#===============================================================================
# logo: a good logo is fetched without a warning; every other logo warns, the package is fetched
#===============================================================================

   logo() {                                         # logo <name> <width> <height> <colour> [extra file]
      local R="$SANDBOX/src-$1"; knowledge "$R" "$1" knowledge; mkdir -p "$R/logo"
      if [ "$4" == "txt" ]; then printf 'kein Bild\n' > "$R/logo/logo.png"; else png "$R/logo/logo.png" "$2" "$3" "$4"; fi
      [ -n "$5" ] && printf 'x\n' > "$R/logo/$5"
      commit "$R"
   }
   logo knowledge-gut 256 256 6
   logo knowledge-ohne-alpha 256 256 2
   logo knowledge-schief 300 256 6
   logo knowledge-klein 128 128 6
   logo knowledge-kein-png 0 0 txt
   logo knowledge-zwei 256 256 6 logo.svg

   OUT="$(F knowledge-gut --from "$SANDBOX/src-knowledge-gut" --yes)"; RC=$?
   assert_eq "$RC" "0" "logo: good logo, fetch exit 0"
   assert_not_contains "$OUT" "logo:" "logo: good logo, no warning"
   assert_file "$V/@/@!Package/knowledge-gut/logo/logo.png"
   OUT="$(F knowledge-ohne-alpha --from "$SANDBOX/src-knowledge-ohne-alpha" --yes)"
   assert_contains "$OUT" "knowledge-ohne-alpha 0.1.0: logo: logo/logo.png has no alpha channel" "logo: without alpha warns"
   assert_file "$V/@/@!Package/knowledge-ohne-alpha/logo/logo.png"
   OUT="$(F knowledge-schief --from "$SANDBOX/src-knowledge-schief" --yes)"
   assert_contains "$OUT" "logo: logo/logo.png is 300 x 256 px, not square" "logo: not square warns"
   OUT="$(F knowledge-klein --from "$SANDBOX/src-knowledge-klein" --yes)"
   assert_contains "$OUT" "logo: logo/logo.png is 128 x 128 px, at least 256 x 256 px are needed" "logo: too small warns"
   OUT="$(F knowledge-kein-png --from "$SANDBOX/src-knowledge-kein-png" --yes)"
   assert_contains "$OUT" "logo: logo/logo.png is not a PNG" "logo: not a PNG warns"
   OUT="$(F knowledge-zwei --from "$SANDBOX/src-knowledge-zwei" --yes)"
   assert_contains "$OUT" "logo: logo/ holds only logo.png, not logo.svg" "logo: a second file warns"
   for N in ohne-alpha schief klein kein-png zwei; do
      [ -d "$V/@/@!Package/knowledge-$N" ] || { fail "logo: knowledge-$N fetched despite the warning"; continue; }
      ok
   done
   unset AIBOS_HUBS
