# Vesuvius encre

Détecter l'encre dans les rouleaux carbonisés d'Herculanum (Vesuvius Challenge). Règles communes : `../AGENTS.md`

- `encre/` : code. `colab/` : configurations et lancement. `tests/` : `python -m unittest discover -t . -s tests`
- Rien de lourd sur le Mac de Xav : entraînement et mesures se font sur Colab
- `w035` est le segment de test. Ne jamais choisir un réglage en regardant son score
- Ne pas publier de texte caché découvert sans l'accord écrit de Vesuvius Challenge
- Données et images dérivées : CC BY-NC 4.0, avec citation. Ne pas mettre les scans dans git
- Toujours libérer la machine Colab à la fin : `colab stop -s encre`
