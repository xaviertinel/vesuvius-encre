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

## Notes de relecture pour les assistants

- `encre/donnees.py` laisse les morceaux de scan absents à la valeur de remplissage et poursuit le traitement. Un essai synthétique l’a confirmé. Pour les prochains scans, vérifier si les morceaux absents recouvrent des annotations avant de calculer les scores. Le `JOURNAL.md` indique que ce contrôle a été fait pour l’étape 3.
- `preparer` réutilise un dossier dès qu’il trouve `fini.json`. Garder des dossiers distincts pour les extraits et les scans entiers. Réutiliser le même dossier peut servir un extrait alors qu’un scan entier est demandé.
- Les commandes `python -m encre.courbe` et `python -m encre.bilan_transfert` importent `matplotlib`, absent de `requirements.txt` lors de la relecture.
- Les 14 tests unitaires passent sur CPU et les agrégats des étapes 2 et 3 sont reproductibles à partir des mesures publiées. Les entraînements sur GPU n’ont pas été relancés pendant l’audit.
