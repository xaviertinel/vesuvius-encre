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

## Limites

- **Ce n'est pas une lecture.** On reconnaît des morceaux de lettres au bon endroit, pas un texte.
- **Même rouleau.** Le segment de test est nouveau, le rouleau ne l'est pas. Rien ne dit encore que le modèle marche sur un autre.
- **Un seul entraînement, un seul segment de test.** Sur le segment de validation `w044`, l'AUC n'est que de 0,786 : le score varie beaucoup d'un segment à l'autre, et l'intervalle ci-dessus n'en tient pas compte.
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

`colab/tout.sh` enchaîne ces étapes sur Google Colab. Les chiffres bruts sont dans [docs/etape1](docs/etape1).

## Suite prévue

Mesurer combien d'encre annotée il faut pour lire un segment, puis un rouleau, jamais vu. Le protocole et l'avancement sont dans le [journal](JOURNAL.md).

## Données et citation

- Scans et annotations : Vesuvius Challenge, [données ouvertes](https://scrollprize.org/data), rouleau PHerc. 0139, annotations [`ink_9um`](https://huggingface.co/buckets/scrollprize/datasets/tree/ink_9um). Licence CC BY-NC 4.0
- L'image ci-dessus en est dérivée : même licence, pas d'usage commercial
- Aucun scan n'est stocké dans ce dépôt
