#!/usr/bin/env bash
# Telecharge le corpus REB. Les noms de fichiers changent cote REB, donc on
# resout les liens depuis les pages de dossier au lieu de les coder en dur.
set -euo pipefail
OUT="${1:-data/raw}"
mkdir -p "$OUT"
base="https://elearning.reb.rw"

resolve() {  # $1 = id du dossier, $2 = motif
  curl -sS -L "$base/mod/folder/view.php?id=$1" \
    | grep -oE "pluginfile\.php/[0-9]+/mod_folder/content/0/SB/[^\"]*$2[^\"]*" \
    | head -1
}

echo "Resolution des liens REB..."
S3P=$(resolve 17482 "[Pp]hysics")
S2P=$(resolve 17481 "[Pp]hysics")
[ -n "$S3P" ] && [ -n "$S2P" ] || { echo "ECHEC: liens introuvables, le REB a reorganise la plateforme"; exit 1; }

echo "Telechargement de 3 documents (~95 Mo)..."
curl -sS -L -o "$OUT/S3_Physics_SB.pdf"           "$base/$S3P"
curl -sS -L -o "$OUT/S2_Physics_SB.pdf"           "$base/$S2P"
curl -sS -L -o "$OUT/OLevel_Physics_Syllabus.pdf" "$base/mod/resource/view.php?id=11028"

# Optionnel : reference de registre kinyarwanda (cours de langue, pas de la physique)
if [ "${WITH_KINYARWANDA:-0}" = "1" ]; then
  echo "Reference kinyarwanda..."
  curl -sS -L -o "$OUT/S1_Kinyarwanda_SB.pdf" \
    "$base/pluginfile.php/282988/mod_resource/content/2/S1%20Kinyarwanda%20SB%202026-2027...pdf" || true
fi

echo "Verification..."
for f in "$OUT"/*.pdf; do
  head -c 4 "$f" | grep -q '%PDF' || { echo "ECHEC: $f n'est pas un PDF"; exit 1; }
  echo "  ok  $(basename "$f")  $(du -h "$f" | cut -f1)"
done
echo "Corpus pret dans $OUT"
