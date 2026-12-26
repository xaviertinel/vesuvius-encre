#!/bin/bash
# Suit l'entraînement depuis le Mac, rapatrie les résultats, puis libère la machine Colab.
# Usage : colab/veille.sh [chemin de l'outil colab] [durée maximale en minutes]
C="${1:-colab}"; max="${2:-150}"; cd "$(dirname "$0")/.." && mkdir -p sorties/colab
distant() { echo "import subprocess;print(subprocess.run('''$1''',shell=True,capture_output=True,text=True,cwd='/content/vesuvius-encre').stdout)" | "$C" exec -s encre --timeout 60 2>&1; }
rapatrier() {
  distant "tar czf /content/resultats.tgz --exclude=dernier.* --exclude=donnees sorties suivi" > /dev/null
  "$C" download -s encre /content/resultats.tgz sorties/colab/nouveau.tgz < /dev/null > /dev/null 2>&1
  tar tzf sorties/colab/nouveau.tgz > /dev/null 2>&1 && mv sorties/colab/nouveau.tgz sorties/colab/resultats.tgz
}
for ((m = 0; m < max; m += 4)); do
  etat=$(distant "cat suivi/etat.txt; tail -n 1 suivi/entrainement.log")
  echo "$(date +%H:%M) $(echo "$etat" | tr '\n' ' ' | cut -c1-200)"
  if echo "$etat" | grep -qE "^(FINI|ECHEC)"; then
    if rapatrier; then "$C" stop -s encre < /dev/null 2>&1 | tail -1; tar xzf sorties/colab/resultats.tgz -C sorties/colab; exit 0; fi
    echo "Rapatriement raté, machine laissée allumée"; exit 1
  fi
  [ $((m % 16)) = 12 ] && { rapatrier && echo "  copie de sécurité faite"; }
  sleep 240
done
rapatrier && "$C" stop -s encre < /dev/null 2>&1 | tail -1
echo "Durée maximale atteinte"; exit 2
