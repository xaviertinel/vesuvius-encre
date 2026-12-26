#!/bin/bash
# Suit l'entraînement depuis le Mac, rapatrie les résultats, puis libère la machine Colab.
# Usage : colab/veille.sh [outil colab] [durée maximale en minutes] [session]   Résultats dans sorties/colab/SESSION
C="${1:-colab}"; max="${2:-150}"; S="${3:-encre}"; cd "$(dirname "$0")/.." && D="sorties/colab/$S" && mkdir -p "$D"
distant() { echo "import subprocess;print(subprocess.run('''$1''',shell=True,capture_output=True,text=True,cwd='/content/vesuvius-encre').stdout)" | "$C" exec -s "$S" --timeout 60 2>&1; }
rapatrier() {
  distant "tar czf /content/resultats.tgz --exclude=dernier.* --exclude=final.pt --exclude=donnees sorties suivi" > /dev/null
  "$C" download -s "$S" /content/resultats.tgz "$D/nouveau.tgz" < /dev/null > /dev/null 2>&1
  tar tzf "$D/nouveau.tgz" > /dev/null 2>&1 && mv "$D/nouveau.tgz" "$D/resultats.tgz"
}
for ((m = 0; m < max; m += 4)); do
  etat=$(distant "cat suivi/etat.txt; tail -n 1 suivi/entrainement.log")
  echo "$(date +%H:%M) $(echo "$etat" | tr '\n' ' ' | cut -c1-200)"
  if echo "$etat" | grep -qE "^(FINI|ECHEC)"; then
    if rapatrier; then "$C" stop -s "$S" < /dev/null 2>&1 | tail -1; tar xzf "$D/resultats.tgz" -C "$D"; exit 0; fi
    echo "Rapatriement raté, machine laissée allumée"; exit 1
  fi
  [ $((m % 16)) = 12 ] && { rapatrier && echo "  copie de sécurité faite"; }
  sleep 240
done
rapatrier && "$C" stop -s "$S" < /dev/null 2>&1 | tail -1
echo "Durée maximale atteinte"; exit 2
