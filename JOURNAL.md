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

### Résultats

![Score selon la surface annotée](docs/etape2/courbe.png)

| Part | Surface | AUC moyenne | Min à max (3 essais) | Contrôle, dernière itération |
|---|---|---|---|---|
| 100 % | 2,42 cm² | 0,810 | 0,786 à 0,822 | 0,816 |
| 50 % | 1,23 cm² | 0,772 | 0,752 à 0,791 | 0,791 |
| 25 % | 0,62 cm² | 0,678 | 0,635 à 0,710 | 0,706 |
| 10 % | 0,26 cm² | 0,656 | 0,597 à 0,704 | 0,658 |
| 5 % | 0,13 cm² | 0,596 | 0,566 à 0,613 | 0,589 |

- **Plus d'annotations, meilleur score** : environ 0,05 d'AUC gagné à chaque doublement de la surface, avec ou sans choix de version
- **Pas de plafond visible** : rien n'indique que 2,42 cm² suffisent. L'expérience ne dit pas ce qui se passe au-delà
- **Avec 5 %, le modèle apprend peu** : 0,596, contre 0,534 pour la clarté du scan seule
- **Petites parts instables** : entre 10 % et 25 %, l'écart entre essais dépasse l'écart entre moyennes. On ne peut pas les départager
- **L'étape 1 était plutôt un bon tirage** : ses 0,850 dépassent les trois essais à 100 %. Son réglage différait (5 000 itérations prévues au lieu de 2 500), et on ne peut pas séparer cet effet du hasard. Le chiffre à retenir pour 2 500 itérations est 0,81
- **Choisir la version sur `w044` n'aide pas** : la dernière itération fait aussi bien ou mieux en moyenne, sauf à 5 %. Constat fait sur le segment de test, donc à confirmer ailleurs avant de changer la règle
- **Limites** : un seul segment de test, un seul rouleau, 3 essais par point

Coût : 15 entraînements, un peu moins de 5 h de T4, 6,4 unités Colab. Chiffres bruts dans [docs/etape2](docs/etape2/resultats.json).

## Étape 1 : la chaîne marche-t-elle ? (2026-12-26)

AUC de 0,850 sur `w035`, 0,786 sur `w044`. Détails dans le [README](README.md).

## Idées pour la suite

1. Tester sur un autre rouleau, sans aucune annotation de ce rouleau
2. Ajouter peu à peu des annotations du nouveau rouleau, et refaire la courbe
3. Répartir les annotations en petites zones dispersées ou en une seule grande zone : qu'est-ce qui aide le plus ?
4. Échanger les rôles des segments, pour savoir si `w035` est un segment facile
