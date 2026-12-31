# Journal des expériences

Chaque protocole est écrit et publié avant les résultats. Les résultats décevants restent ici.

## Étape 4 : combien d'annotations d'un nouveau rouleau faut-il ajouter ?

Protocole du 2026-12-31, écrit avant tout entraînement sur Paris 4.

- **Question** : le modèle de l'étape 3, entraîné sur PHerc. 0139 seulement, donne environ 0,66 sur Paris 4. Combien de cm² annotés de Paris 4 faut-il ajouter pour atteindre 0,80 ?
- **Piège évité** : les 8 segments de Paris 4 se suivent dans l'enroulement, et les voisins se touchent. Mesuré sur les maillages publics : jusqu'à 4 % des points annotés d'un segment sont à moins d'environ 60 µm de ceux d'un voisin, et jusqu'à 33 % à moins d'environ 250 µm
- **Découpage, choisi sur cette géométrie** : entraînement sur `w05` et `w06` (39,6 cm²), test sur `w00`, `w01`, `w02` et `w09` (22,1 cm²). `w03` et `w07`, qui les séparent, ne servent à rien. Entre entraînement et test, il reste au plus 0,5 % de points à moins d'environ 250 µm, et aucun mesuré à moins de 60 µm
- **Bras** :
  - `mixte` : les 2,43 cm² de PHerc. 0139, plus 0,5, 2, 8 ou 39,6 cm² de Paris 4. Un carré d'entraînement sur deux vient de chaque rouleau
  - `seul` : 2 cm² de Paris 4 sans PHerc. 0139, pour savoir si l'ancien rouleau aide encore
  - Le point à 0 cm² est repris de l'étape 3 : mêmes réglages, mêmes graines, dernière itération
- **Tirage** : par blocs de 2,5 mm au hasard dans `w05` et `w06`. Pour une graine donnée, les petites surfaces sont incluses dans les grandes
- **Répétitions** : 3 graines, soit 15 entraînements de 2 500 itérations, réglages de l'étape 3
- **Mesure principale** : AUC à la dernière itération, sans aucun choix de version, en moyenne simple des 4 segments de test
- **Règles fixées d'avance**, sur cette moyenne :
  - une surface « aide » si chacune des 3 graines dépasse la même graine à 0 cm²
  - une surface « atteint 0,80 » si les 3 graines y arrivent
  - PHerc. 0139 « aide encore » si, à 2 cm², `mixte` dépasse `seul` pour les 3 graines
- **Question annexe** : avec les 39,6 cm², le score change-t-il sur les rouleaux qui n'ont rien reçu (PHerc. 1667 et 0814) et sur `w035` ?
- **Limites connues** : les scores de l'étape 3 sur ces segments étaient déjà connus au moment du découpage. Des blocs dispersés sont plus variés qu'une seule zone de même surface : le résultat ne vaut que pour cette façon d'annoter. Le nombre d'itérations est fixe, ce qui peut désavantager les grandes surfaces

### Résultats

![Score selon la surface ajoutée](docs/etape4/ajout.png)

| Entraînement | Surface de Paris 4 | AUC moyenne | Les 3 essais | Aide | Atteint 0,80 |
|---|---|---|---|---|---|
| PHerc. 0139 seul (étape 3) | 0 | 0,664 | 0,656 / 0,695 / 0,642 | | non |
| `mixte` | 0,53 cm² | 0,869 | 0,839 / 0,891 / 0,877 | oui | oui |
| `mixte` | 2,04 cm² | 0,909 | 0,888 / 0,925 / 0,914 | oui | oui |
| `seul`, sans PHerc. 0139 | 2,04 cm² | **0,964** | 0,957 / 0,967 / 0,967 | oui | oui |
| `mixte` | 8,01 cm² | 0,925 | 0,918 / 0,925 / 0,933 | oui | oui |
| `mixte` | 39,6 cm² | 0,937 | 0,934 / 0,936 / 0,942 | oui | oui |

La clarté du scan seule donne 0,542.

- **La plus petite surface testée suffit** : avec 0,5 cm² annoté, en 12 à 14 petits blocs dispersés, les 3 essais dépassent 0,80 en moyenne. Rien n'a été testé en dessous : ce n'est pas un minimum
- **C'est une moyenne** : à 0,5 cm², le segment le plus difficile (`w02`) donne 0,757 à 0,834 selon l'essai. Il était à 0,55 sans annotation
- **Ensuite, le gain ralentit** : de 2 à 39,6 cm², le mélange ne gagne que 0,03. Le nombre d'itérations est fixe : on ne peut pas parler de plafond
- **PHerc. 0139 n'aide plus, selon la règle fixée d'avance** : à 2 cm², Paris 4 seul fait mieux pour les 3 graines (+0,04 à +0,07). Attention, `seul` voit deux fois plus de carrés de Paris 4 que `mixte` (environ 80 000 contre 40 000). On ne peut pas dire si l'ancien rouleau gêne ou s'il prend seulement du temps d'entraînement
- **Un rouleau de plus n'aide pas ailleurs** : avec 39,6 cm² de Paris 4, PHerc. 1667 baisse de 0,678 à 0,639, pour les 3 graines. `w035` (0,827 puis 0,835) et PHerc. 0814 (0,884 puis 0,890) ne bougent presque pas

**Un score aussi haut est suspect, donc vérifié** :

- Une relecture du code et des chiffres par un agent neuf n'a trouvé ni fuite ni bug, et le recalcul des 84 mesures concorde
- Entraînement et test ne partagent pas de papyrus : distances dans [docs/etape4/voisins.json](docs/etape4/voisins.json), refaites avec `python -m encre.voisins`
- Sur un extrait dense de quatre segments, aucune couche du scan ne sépare l'encre à elle seule (AUC de 0,40 à 0,60)
- Du scan manque sous moins de 0,02 % des pixels annotés (`w01`, `w02` et `w06`). L'étape 3 disait « aucun » : c'est presque vrai, à quelques centaines de pixels près
- **Reste un doute** : si d'autres modèles ont guidé les annotations de Paris 4, une partie du score mesure un accord avec eux. La source ne le précise pas

Limites :

- Un seul nouveau rouleau et 4 segments de test : rien ne dit que 0,5 cm² suffise ailleurs
- `seul` n'a été testé qu'à 2 cm² : on ne peut pas conclure que 2 cm² valent mieux que 39,6
- Les 3 graines mesurent le hasard du tirage et de l'entraînement, pas la variété des segments
- Un score n'est pas une lecture : aucun texte n'a été lu ni cherché

Coût avec le contrôle ci-dessous : 15 entraînements et 156 mesures, 8,89 unités Colab. Chiffres bruts dans [docs/etape4](docs/etape4/resultats.json).

### Contrôle ajouté après les entraînements : le sens des couches

Écrit le 2026-12-31 **après** avoir vu les scores de l'étape 4, mais avant ce calcul. Il est donc exploratoire.

- **Pourquoi** : à 2 cm², Paris 4 seul fait mieux que le mélange (0,96 contre 0,91), et ce modèle échoue sur PHerc. 0139. Les deux rouleaux semblent se contredire
- **Hypothèse** : les couches des scans ne sont pas rangées dans le même sens de profondeur
- **Test** : les 3 modèles `reduit` de l'étape 3 (PHerc. 0139 seul) lisent chaque segment à l'endroit, puis avec la profondeur retournée. Aucun entraînement
- **Règle** : on dira que le sens est opposé sur un rouleau si, en moyenne sur ses segments, le scan retourné gagne pour les 3 graines, alors qu'il perd pour les 3 graines sur `w035`

**Résultat : hypothèse écartée.** Retourné, le scan donne un score proche du hasard sur presque tous les segments :

| Rouleau | À l'endroit | Retourné |
|---|---|---|
| PHerc. 0139, `w035` | 0,827 | 0,544 |
| PHerc. 1667 | 0,678 | 0,517 |
| Paris 4, 4 segments de test | 0,664 | 0,517 |
| PHerc. 0814 | 0,884 | 0,633 |

Les couches sont donc rangées dans le même sens partout, et le modèle se sert bien de la profondeur. L'écart entre `mixte` et `seul` reste inexpliqué. Les scores à l'endroit redonnent exactement ceux de l'étape 3. Chiffres bruts dans [docs/etape4](docs/etape4/sens_des_couches.json).

## Étape 3 : le modèle marche-t-il sur un autre rouleau ?

Protocole du 2026-12-28, écrit avant tout calcul sur les autres rouleaux.

- **Question** : un modèle entraîné sur PHerc. 0139 seulement repère-t-il l'encre de trois autres rouleaux, sans aucune annotation de ces rouleaux ?
- **Piège à éviter** : les autres rouleaux ne sont annotés que sur un autre type de scan (2,4 µm à 78 keV, réduit à 9,6 µm avec la recette officielle, au lieu de 9,362 µm à 113 keV). Un échec pourrait venir du scan et non du rouleau
- **Deux familles de modèles**, mêmes segments d'entraînement (`w039`, `w040`, `w041`), même validation (`w044`), mêmes réglages, 2 500 itérations, 3 graines chacune :
  - `natif` : les 3 modèles à 100 % de l'étape 2, déjà entraînés sur le scan à 9,362 µm
  - `reduit` : 3 nouveaux modèles, entraînés sur le scan réduit des mêmes segments
- **Tests** : `w035` sur le scan réduit (même rouleau), puis tous les segments annotés de PHerc. 1667 (6), PHerc. Paris 4 (8) et PHerc. 0814 (1). Aucun segment n'est écarté
- **Mesure principale** : AUC de `reduit` par segment, puis moyenne simple des segments de chaque rouleau, avec la version choisie sur `w044`. Contrôle : la dernière itération
- **Témoins** : la clarté du scan seule, dans le sens le plus favorable pour chaque segment, et un modèle non entraîné
- **Règle fixée d'avance** : on dira que le modèle passe sur un rouleau si les 3 graines de `reduit` dépassent toutes 0,55 et la clarté seule, en moyenne sur ce rouleau
- **Vérification de la chaîne** : seulement sur `w044`, jamais sur les segments de test
- **Limites connues** : les annotations de ces scans ont été transférées d'un scan à l'autre, avec un décalage possible. PHerc. 0814 n'a qu'un petit segment. Les autres rouleaux ne servent ni à l'entraînement ni au choix de la version

### Résultats

![Score par rouleau](docs/etape3/transfert.png)

| Rouleau | Segments | Surface annotée | `reduit`, moyenne (3 essais) | `natif`, moyenne | Clarté seule | Règle |
|---|---|---|---|---|---|---|
| PHerc. 0139, `w035` (même rouleau) | 1 | 0,94 cm² | 0,827 (0,815 à 0,842) | 0,754 | 0,561 | passe |
| PHerc. 1667 | 6 | 25,18 cm² | 0,679 (0,675 à 0,681) | 0,681 | 0,556 | passe |
| PHerc. Paris 4 | 8 | 82,08 cm² | 0,662 (0,647 à 0,689) | 0,565 | 0,536 | passe |
| PHerc. 0814 | 1 | 0,40 cm² | 0,884 (0,878 à 0,893) | 0,768 | 0,564 | passe |

Le modèle non entraîné donne 0,50 à 0,51 partout.

- **Le modèle passe sur les trois autres rouleaux** selon la règle fixée d'avance, sans aucune annotation de ces rouleaux
- **Mais le signal reste modeste sur les deux grands** : environ 0,67, contre 0,83 sur un segment nouveau du même rouleau
- **Un segment échoue presque** : `phercparis4-w02` donne 0,525 à 0,567 selon l'essai, contre 0,521 pour la clarté. Dans Paris 4, les segments vont de 0,525 à 0,781. La moyenne cache donc de gros écarts
- **S'entraîner sur le même type de scan aide souvent** : +0,07 sur `w035`, +0,10 sur Paris 4, +0,12 sur PHerc. 0814, rien sur PHerc. 1667. Les annotations d'entraînement ont aussi été transférées d'un scan à l'autre : on ne peut pas attribuer cet écart au scan seul
- **PHerc. 0814 est à prendre avec prudence** : un seul segment, 0,40 cm², 13 blocs
- **Le contrôle prévu n'apprend rien** : pour les 3 essais, la version choisie sur `w044` est justement la dernière itération. Le score de validation montait encore à 2 500 itérations : un entraînement plus long pourrait aider

Vérifications : aucun morceau de scan manquant ne touche une zone annotée. Calculs et code relus par un agent neuf, moyennes recalculées à part.

Limites :

- Les 3 essais mesurent le hasard de l'entraînement, pas la variété des segments ni des rouleaux
- Les rouleaux n'ont ni les mêmes segments ni les mêmes annotations : on ne peut pas les classer par difficulté
- `w044` porte 1,62 cm² annotés sur le scan réduit, contre 1,04 sur le scan natif : les scores de validation des deux familles ne se comparent pas
- Si d'autres modèles ont guidé les annotations, le score mesure en partie un accord avec eux
- Un score n'est pas une lecture : aucun texte n'a été lu ni cherché

Coût : 3 entraînements et 187 mesures, environ 2 h 30 de T4, 3,22 unités Colab. Chiffres bruts dans [docs/etape3](docs/etape3/resultats.json).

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

1. Fait à l'étape 3 : tester sur un autre rouleau, sans aucune annotation de ce rouleau
2. Fait à l'étape 4 : ajouter peu à peu des annotations de Paris 4
3. Répartir les annotations en petites zones dispersées ou en une seule grande zone : qu'est-ce qui aide le plus ?
4. Échanger les rôles des segments, pour savoir si `w035` est un segment facile
5. Entraîner plus longtemps, ou sur les 8 segments de PHerc. 0139 annotés sur le scan réduit hors `w035` : le score de validation montait encore
6. Paris 4 seul à 0,1, 0,5, 8 et 39,6 cm², et un mélange à 2 cm² deux fois plus long, pour savoir si PHerc. 0139 gêne vraiment ou prend seulement du temps d'entraînement. Trouver aussi la surface où le score passe sous 0,80
7. Refaire l'étape 4 sur PHerc. 1667, pour savoir si 0,5 cm² suffit aussi sur un autre rouleau. Vérifier d'abord les distances entre segments
