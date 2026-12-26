#!/bin/bash
# Depuis le Mac : ouvre une machine si besoin, y envoie le projet et lance colab/tout.sh en détaché.
# Usage : colab/lancer.sh OUTIL SESSION GPU ARGUMENTS_DE_TOUT...
set -e -o pipefail
C="$1"; S="$2"; G="$3"; shift 3; cd "$(dirname "$0")/.."
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
"$C" sessions < /dev/null 2>&1 | grep -qF "[$S]" || "$C" new -s "$S" --gpu "$G" < /dev/null 2>&1 | tail -1
"$C" sessions < /dev/null 2>&1 | grep -F "[$S]"
tar czf "$T/projet.tgz" --exclude=.git --exclude='donnees/w0*' --exclude=donnees/essai --exclude=sorties --exclude=__pycache__ .
"$C" upload -s "$S" "$T/projet.tgz" /content/projet.tgz < /dev/null 2>&1 | tail -1
echo "import subprocess
subprocess.run('mkdir -p /content/vesuvius-encre && tar xzf /content/projet.tgz -C /content/vesuvius-encre 2>/dev/null', shell=True)
subprocess.Popen('nohup bash colab/tout.sh $* > /dev/null 2>&1 &', shell=True, cwd='/content/vesuvius-encre', start_new_session=True)
print('lancé')" | "$C" exec -s "$S" --timeout 60 2>&1 | tail -1
