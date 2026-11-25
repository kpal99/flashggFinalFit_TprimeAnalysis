#!/usr/bin/env bash
# Copy Tprime Hgamma datacards and their referenced model ROOT files from
# flashggFinalFit/Combine into a CMS CAT datacards clone.
#
# Destination layout:
#   <repo>/input/<Run2|22plus23>/<point>/Datacard_<point>_<label>_withSyst.txt
#   <repo>/input/full/<point>/Datacard_<point>_full_withSyst.txt
#   <repo>/input/Datacard_<CI_POINT>_full_withSyst.txt   (single CI-facing card)
#   <repo>/models/<Run2|22plus23>/<point>/{signal,background}/*.root
#
# Card model paths are rewritten from ./Models/... to models/... so that
# combine can be run from the datacards repository root.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$SCRIPT_DIR"
DEST="${DATACARDS_REPO:-$(cd -- "$SCRIPT_DIR/../.." && pwd)/datacards}"
CI_POINT="TprimeM1200Decay10pct"
DO_CLEAN=0
DO_RENAME=1

usage() {
  cat <<'EOF'
Usage: copy_to_datacards.sh [options]

Copy Datacard_Tprime*_{Run2,22plus23,full}_withSyst.txt and every model ROOT
file they reference into the CAT datacards clone. Card paths are rewritten
from ./Models/... to models/... (run combine from the clone root).

Options:
  --dest DIR          datacards clone (default: sibling ../../datacards)
  --ci-point POINT    point whose full card is promoted to input/ (default:
                      TprimeM1200Decay10pct)
  --clean             remove managed input/{Run2,22plus23,full} and
                      models/{Run2,22plus23} before copying
  --no-rename-dict    do not create/copy rename_dict.yml
  -h, --help          show this help
EOF
}

die()  { echo "error: $*" >&2; exit 1; }
warn() { echo "warning: $*" >&2; }

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dest)           [ "$#" -ge 2 ] || die "--dest needs a value"; DEST="$2"; shift 2 ;;
    --ci-point)       [ "$#" -ge 2 ] || die "--ci-point needs a value"; CI_POINT="$2"; shift 2 ;;
    --clean)          DO_CLEAN=1; shift ;;
    --no-rename-dict) DO_RENAME=0; shift ;;
    -h|--help)        usage; exit 0 ;;
    *)                die "unknown argument: $1" ;;
  esac
done

[ -d "$SRC_DIR/Models/Run2" ]     || die "missing $SRC_DIR/Models/Run2"
[ -d "$SRC_DIR/Models/22plus23" ] || die "missing $SRC_DIR/Models/22plus23"
[ -d "$DEST/input" ]              || die "$DEST is not a datacards clone (no input/)"

card_refs() {
  grep -E '^shapes[[:space:]]' "$1" | awk '{print $4}' | sort -u
}

# Return 0 only if every model path in the card is ./Models/... and exists.
check_refs() {
  local card="$1" ref
  while IFS= read -r ref; do
    [ -n "$ref" ] || continue
    case "$ref" in
      ./Models/*) ;;
      *) warn "unexpected model path in $card: $ref"; return 1 ;;
    esac
    [ -f "$SRC_DIR/${ref#./}" ] || {
      warn "missing model file for $(basename -- "$card"): ${ref#./}"
      return 1
    }
  done < <(card_refs "$card")
}

copy_card() {
  local card="$1" outdir="$2" base
  base="$(basename -- "$card")"
  mkdir -p -- "$outdir"
  sed -e 's|\./Models/|models/|g' -e 's|^Models/|models/|g' -- "$card" > "$outdir/$base"
}

copy_models() {
  local card="$1" ref src rel dst
  while IFS= read -r ref; do
    [ -n "$ref" ] || continue
    src="$SRC_DIR/${ref#./}"
    rel="${ref#./}"                  # Models/...
    rel="models/${rel#Models/}"      # models/...
    dst="$DEST/$rel"
    mkdir -p -- "$(dirname -- "$dst")"
    cp -p -- "$src" "$dst"
  done < <(card_refs "$card")
}

if [ "$DO_CLEAN" -eq 1 ]; then
  rm -rf -- "$DEST/input/Run2" "$DEST/input/22plus23" "$DEST/input/full" \
            "$DEST/models/Run2" "$DEST/models/22plus23"
fi

copy_label() {
  local label="$1" pointdir point card copied=0 skipped=0
  for pointdir in "$SRC_DIR"/Models/Run2/*/; do
    point="$(basename -- "$pointdir")"
    card="$SRC_DIR/Datacard_${point}_${label}_withSyst.txt"
    if [ ! -e "$card" ]; then
      warn "skip $label/$point: $card missing"
      skipped=$((skipped + 1))
      continue
    fi
    if [ ! -s "$card" ]; then
      warn "skip $label/$point: empty card"
      skipped=$((skipped + 1))
      continue
    fi
    if ! check_refs "$card"; then
      warn "skip $label/$point: referenced model file unavailable"
      skipped=$((skipped + 1))
      continue
    fi
    copy_card "$card" "$DEST/input/$label/$point"
    copy_models "$card"
    copied=$((copied + 1))
  done
  echo "$label: copied $copied cards, skipped $skipped"
}

copy_label Run2
copy_label 22plus23

copied_full=0
skipped_full=0
for pointdir in "$SRC_DIR"/Models/Run2/*/; do
  point="$(basename -- "$pointdir")"
  card="$SRC_DIR/Datacard_${point}_full_withSyst.txt"
  if [ ! -e "$card" ]; then
    warn "skip full/$point: $card missing"
    skipped_full=$((skipped_full + 1))
    continue
  fi
  if [ ! -s "$card" ]; then
    warn "skip full/$point: empty card"
    skipped_full=$((skipped_full + 1))
    continue
  fi
  if ! check_refs "$card"; then
    warn "skip full/$point: referenced model file unavailable"
    skipped_full=$((skipped_full + 1))
    continue
  fi
  copy_card "$card" "$DEST/input/full/$point"
  copy_models "$card"
  copied_full=$((copied_full + 1))
done
echo "full: copied $copied_full cards, skipped $skipped_full"

ci_card="$SRC_DIR/Datacard_${CI_POINT}_full_withSyst.txt"
[ -s "$ci_card" ] || die "CI card is missing or empty: $ci_card"
check_refs "$ci_card" || die "CI card references unavailable model files: $ci_card"
find "$DEST/input" -maxdepth 1 -type f -name 'Datacard_*_full_withSyst.txt' \
  ! -name "$(basename -- "$ci_card")" -delete
copy_card "$ci_card" "$DEST/input"
echo "CI card: $DEST/input/$(basename -- "$ci_card")"

if [ "$DO_RENAME" -eq 1 ]; then
  src_yml="$SRC_DIR/rename_dict.yml"
  dst_yml="$DEST/rename_dict.yml"
  if [ -f "$src_yml" ] && [ -f "$dst_yml" ]; then
    cmp -s -- "$src_yml" "$dst_yml" || \
      warn "$src_yml and $dst_yml differ; leaving both untouched"
  elif [ -f "$src_yml" ]; then
    cp -p -- "$src_yml" "$dst_yml"
    echo "copied $src_yml -> $dst_yml"
  elif [ -f "$dst_yml" ]; then
    cp -p -- "$dst_yml" "$src_yml"
    echo "copied $dst_yml -> $src_yml"
  else
    tmp="$(mktemp)"
    {
      echo "# Nuisance-parameter rename map for systematics/check_names.py."
      echo "# Keys are names used in the current datacards. Replace each value"
      echo "# after the colon with the recommended CMS name when known."
      awk 'NF > 1 && $2 ~ /^(lnN|lnU|shape|shapeN|shapeN2|shapeU|param|discrete|gmN)$/ {print $1}' \
        "$ci_card" | sort -u | awk '{print $1 ": " $1}'
    } > "$tmp"
    [ -s "$tmp" ] || die "no nuisance parameters extracted from $ci_card"
    mv -- "$tmp" "$src_yml"
    cp -p -- "$src_yml" "$dst_yml"
    echo "created $src_yml and $dst_yml"
  fi
fi

echo "done: destination $DEST"
