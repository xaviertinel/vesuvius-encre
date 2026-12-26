# Vesuvius encre

Détecter l'encre dans les rouleaux carbonisés d'Herculanum (Vesuvius Challenge). Règles communes : `../AGENTS.md`

- `encre/` : code. `colab/` : configurations et lancement. `tests/` : `python -m unittest discover -t . -s tests`
- `JOURNAL.md` : protocole écrit avant chaque expérience, puis résultats. À lire en arrivant
- Outil Colab : `~/.local/share/vesuvius-outils/env/bin/colab`. Solde : `colab usage`. Une seule machine à la fois sur ce compte
- Lancer : `colab/lancer.sh OUTIL SESSION T4 budget CONFIG GRAINES...`, puis `colab/veille.sh OUTIL MINUTES SESSION` en tâche de fond
- Rien de lourd sur le Mac de Xav : entraînement et mesures se font sur Colab
- `w035` est le segment de test. Ne jamais choisir un réglage en regardant son score
- Ne pas publier de texte caché découvert sans l'accord écrit de Vesuvius Challenge
- Données et images dérivées : CC BY-NC 4.0, avec citation. Ne pas mettre les scans dans git
- Toujours libérer la machine Colab à la fin : `colab stop -s SESSION`, puis vérifier avec `colab sessions`
- Dépôt public : Xav a donné son accord le 2026-12-26 pour y envoyer les résultats au fil de l'eau
