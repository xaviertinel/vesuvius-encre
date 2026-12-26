# Journal des expériences

Chaque protocole est écrit et publié avant les résultats. Les résultats décevants restent ici.

## Étape 2 : combien d'encre annotée faut-il ?

Protocole du 2026-12-26, écrit avant le premier entraînement.

- **Question** : comment évolue le score quand on réduit les annotations d'entraînement ?
- **Parts testées** : 100 %, 50 %, 25 %, 10 % et 5 % des 2,43 cm² annotés de `w039`, `w040` et `w041`
- **Tirage** : par blocs de 2,4 mm, au hasard. Pour une graine donnée, les petites parts sont incluses dans les grandes
- **Répétitions** : 3 graines, soit 15 entraînements. La graine change les blocs et l'initialisation
- **Réglages** : les mêmes partout, 2 500 itérations, modèle de l'étape 1
- **Calcul** : demi-précision (fp16) sur T4, 1,85 fois plus rapide que l'étape 1. Sur 25 itérations d'essai, la perte est la même à 4 décimales
- **Mesure principale** : AUC sur `w035`, avec la version du modèle choisie sur `w044`
- **Contrôle** : AUC de la dernière itération, sans aucun choix
- **Limite connue** : `w044` (1,04 cm² annoté) sert à choisir la version, même pour les petites parts. Le coût réel en annotations est donc plus élevé que la part affichée. Le contrôle permet de voir si cela compte
- **Ce que l'expérience ne dira pas** : si le modèle marche sur un autre rouleau

Résultats : en cours.

## Étape 1 : la chaîne marche-t-elle ? (2026-12-26)

AUC de 0,850 sur `w035`, 0,786 sur `w044`. Détails dans le [README](README.md).

## Idées pour la suite

1. Tester sur un autre rouleau, sans aucune annotation de ce rouleau
2. Ajouter peu à peu des annotations du nouveau rouleau, et refaire la courbe
3. Répartir les annotations en petites zones dispersées ou en une seule grande zone : qu'est-ce qui aide le plus ?
4. Échanger les rôles des segments, pour savoir si `w035` est un segment facile
