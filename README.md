# Vesuvius encre

Retrouver l'encre dans les rouleaux carbonisés d'Herculanum, à partir de scans aux rayons X. L'encre y est presque invisible à l'œil : un petit réseau de neurones apprend à la repérer dans la texture du papyrus.

Projet personnel fait avec les données ouvertes du [Vesuvius Challenge](https://scrollprize.org), avec l'aide de Claude pour le code. Il n'est pas affilié au concours.

## Premier résultat

![Scan brut, prédiction du modèle, annotation](docs/etape1/w035_avant_apres.png)

De gauche à droite : le scan, la prédiction, l'annotation de référence. La prédiction n'est affichée que dans les zones annotées. La barre mesure 5 mm. Ce carré est le plus annoté du segment, il n'a pas été choisi pour son résultat.

Mesure sur `w035`, un segment absent de l'entraînement (PHerc. 0139, scan à 9,362 µm, 0,94 cm² annoté) :

| Méthode | AUC | Intervalle à 95 % | Précision moyenne |
|---|---|---|---|
| **Modèle entraîné** | **0,850** | 0,806 à 0,895 | **0,729** |
| Clarté du scan seule | 0,534 | 0,506 à 0,558 | 0,339 |
| Modèle non entraîné | 0,503 | 0,494 à 0,511 | 0,311 |

AUC : 0,5 correspond au hasard, 1 à la perfection. Pour la précision moyenne, le hasard donne 0,312. L'intervalle vient d'un rééchantillonnage de 44 blocs annotés de 2,4 mm.

Entraînement : 2,43 cm² annotés (`w039`, `w040`, `w041`), 1,9 million de paramètres, 59 minutes sur un GPU T4.

**À lire avec prudence** : trois nouveaux entraînements, deux fois plus courts, donnent 0,81 en moyenne (0,786 à 0,822). Le 0,850 est donc plutôt un bon tirage.

## Combien d'encre annotée faut-il ?

![Score selon la surface annotée](docs/etape2/courbe.png)

Quinze entraînements, avec 5 % à 100 % des annotations. Chaque doublement de la surface annotée fait gagner environ 0,05 d'AUC, et aucun plafond n'apparaît à 2,42 cm². Avec 0,13 cm², le modèle fait à peine mieux que la clarté du scan. Tableau, protocole et limites dans le [journal](JOURNAL.md).

## Et sur un autre rouleau ?

![Score par rouleau](docs/etape3/transfert.png)

Le modèle n'a appris que sur PHerc. 0139. Sans aucune annotation des autres rouleaux, il y repère quand même un signal d'encre : AUC de 0,68 sur PHerc. 1667, 0,66 sur PHerc. Paris 4 et 0,88 sur un petit segment de PHerc. 0814. La clarté du scan seule donne 0,54 à 0,56.

Cela reste modeste sur les deux grands rouleaux, et un segment de Paris 4 échoue presque (0,55). Protocole, détails et réserves dans le [journal](JOURNAL.md).

## Combien d'annotations du nouveau rouleau faut-il ?

![Score selon la surface de Paris 4 ajoutée](docs/etape4/ajout.png)

Peu : 0,5 cm² annoté de Paris 4, en petits blocs dispersés, fait passer l'AUC de 0,66 à 0,87 sur quatre segments de ce rouleau jamais vus. C'est la plus petite surface testée. Ces segments ne touchent pas ceux de l'entraînement.

Surprise : 2 cm² de Paris 4 seul (0,96) font mieux que les mêmes 2 cm² mélangés à PHerc. 0139 (0,91). La cause n'est pas établie : sans mélange, le modèle voit aussi deux fois plus d'exemples de Paris 4. Un score aussi haut a été vérifié de plusieurs façons, sans trouver de fuite. Détails et réserves dans le [journal](JOURNAL.md).

## Limites

- **Ce n'est pas une lecture.** On reconnaît des morceaux de lettres au bon endroit, pas un texte.
- **Moins bon ailleurs.** Sur les deux autres rouleaux bien annotés, l'AUC tombe d'environ 0,83 à 0,67 sans annotation de ces rouleaux.
- **Un seul segment de test.** Sur le segment de validation `w044`, l'AUC de l'étape 1 n'est que de 0,786 : le score varie beaucoup d'un segment à l'autre, et l'intervalle ci-dessus n'en tient pas compte.
- **Zones annotées seulement.** Ailleurs, le modèle voit aussi des taches qu'on ne peut pas vérifier.
- **Annotations imparfaites.** La méthode de tracé n'est pas détaillée par la source. Si d'autres modèles ont guidé le tracé, le score mesure en partie un accord avec eux.
- **Surapprentissage.** La validation plafonne à l'itération 2 500, puis baisse. C'est cette version qui est gardée.
- `w035` a aussi servi à vérifier que la chaîne tournait, sur un petit extrait. Aucun réglage n'a été choisi d'après son score.

## Refaire l'expérience

Il faut un GPU et environ 3 Go de téléchargement.

```bash
pip install -r requirements.txt
python -m unittest discover -t . -s tests
python -m encre.donnees
python -m encre.entrainer --config colab/etape1.json
python -m encre.predire --modele sorties/etape1/meilleur.pt
```

`colab/tout.sh` enchaîne ces étapes sur Google Colab. Pour la courbe : `python -m encre.budget --config colab/etape2.json --graines 0 1 2`, puis `python -m encre.courbe --entree sorties`. Pour les autres rouleaux : `colab/tout.sh transfert colab/etape3.json 0 1 2`, avec les modèles à 100 % de l'étape 2 copiés dans `donnees/modeles_natifs/graine0.pt` à `graine2.pt`, puis `python -m encre.bilan_transfert --entree sorties`. Pour l'ajout de Paris 4 : `colab/tout.sh ajout colab/etape4.json 0 1 2`, puis `python -m encre.bilan_ajout --entree sorties`. Les chiffres bruts sont dans [docs/etape1](docs/etape1), [docs/etape2](docs/etape2), [docs/etape3](docs/etape3) et [docs/etape4](docs/etape4).

## Suite prévue

Comprendre pourquoi Paris 4 seul fait mieux que le mélange, puis refaire l'essai sur un autre rouleau. Le protocole et l'avancement sont dans le [journal](JOURNAL.md).

## Données et citation

- Scans et annotations : Vesuvius Challenge, [données ouvertes](https://scrollprize.org/data), rouleaux PHerc. 0139, 1667, Paris 4 et 0814, annotations [`ink_9um`](https://huggingface.co/buckets/scrollprize/datasets/tree/ink_9um). Licence CC BY-NC 4.0
- L'image ci-dessus en est dérivée : même licence, pas d'usage commercial
- Aucun scan n'est stocké dans ce dépôt
