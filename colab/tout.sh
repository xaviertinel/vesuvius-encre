#!/bin/bash
# Tourne sur la machine Colab, détaché. Chaque étape doit réussir pour passer à la suivante.
# Usage : colab/tout.sh essai | etape1 | budget CONFIG GRAINE... | transfert CONFIG GRAINE... | ajout CONFIG GRAINE... | sens CONFIG GRAINE...   Résultat dans suivi/etat.txt.
cd "$(dirname "$0")/.." && mkdir -p suivi
trap 'echo "ECHEC pendant : $etape" > suivi/etat.txt' ERR
set -eE -o pipefail
faire() { etape="$1"; shift; echo "EN COURS : $etape" > suivi/etat.txt; "$@" > "suivi/$etape.log" 2>&1; }
quoi="${1:-essai}"; [ $# -gt 0 ] && shift
faire paquets pip install -q numcodecs requests
faire tests python -m unittest discover -v -t . -s tests
faire donnees_essai python -m encre.donnees --extrait 768 --dossier donnees/essai
rm -rf sorties/essai  # sinon l'essai reprendrait une sauvegarde d'une ancienne version
faire essai python -m encre.entrainer --config colab/essai.json
# L'essai se mesure sur la validation : le segment de test ne sert qu'aux vrais résultats.
faire mesure_essai python -m encre.predire --modele sorties/essai/meilleur.pt --segment w044 --donnees donnees/essai
case "$quoi" in etape1|budget) faire donnees python -m encre.donnees ;; esac
if [ "$quoi" = etape1 ]; then
  faire entrainement python -m encre.entrainer --config colab/etape1.json
  faire mesure python -m encre.predire --modele sorties/etape1/meilleur.pt --segment w035
elif [ "$quoi" = budget ]; then
  config="$1"; shift
  faire entrainement python -m encre.budget --config "$config" --graines "$@"
elif [ "$quoi" = transfert ]; then
  config="$1"; shift
  faire donnees python -c "import encre.segments as s; from encre.donnees import preparer; [preparer(n, 'donnees/reduit', 'donnees/annotations') for n in s.REDUITS]"
  faire entrainement python -m encre.transfert --config "$config" --graines "$@"
elif [ "$quoi" = ajout ]; then
  config="$1"; shift
  faire donnees python -c "import encre.segments as s; from encre.donnees import preparer; [preparer(n, 'donnees/reduit', 'donnees/annotations') for n in s.REDUITS if n not in ('phercparis4-w03', 'phercparis4-w07')]"
  faire entrainement python -m encre.ajout --config "$config" --graines "$@"
elif [ "$quoi" = sens ]; then
  config="$1"; shift
  faire donnees python -c "import encre.segments as s; from encre.donnees import preparer; [preparer(n, 'donnees/reduit', 'donnees/annotations') for n in (*s.TESTS_AJOUT, *s.AUTRES_AJOUT)]"
  faire entrainement python -m encre.sens --config "$config" --graines "$@"
fi
echo "FINI" > suivi/etat.txt
