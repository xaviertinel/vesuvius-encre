#!/bin/bash
# Tourne sur la machine Colab, détaché : tests, essai court, données, entraînement, mesure.
# Chaque étape doit réussir pour passer à la suivante. Résultat dans suivi/etat.txt.
cd "$(dirname "$0")/.." && mkdir -p suivi
trap 'echo "ECHEC pendant : $etape" > suivi/etat.txt' ERR
set -eE -o pipefail
faire() { etape="$1"; shift; echo "EN COURS : $etape" > suivi/etat.txt; "$@" > "suivi/$etape.log" 2>&1; }
faire paquets pip install -q numcodecs requests
faire tests python -m unittest discover -v -t . -s tests
faire donnees_essai python -m encre.donnees --extrait 768 --dossier donnees/essai
faire essai python -m encre.entrainer --config colab/essai.json
faire mesure_essai python -m encre.predire --modele sorties/essai/meilleur.pt --segment w035 --donnees donnees/essai
[ "$1" = essai ] && { echo "FINI (essai)" > suivi/etat.txt; exit 0; }
faire donnees python -m encre.donnees
faire entrainement python -m encre.entrainer --config colab/etape1.json
faire mesure python -m encre.predire --modele sorties/etape1/meilleur.pt --segment w035
echo "FINI" > suivi/etat.txt
