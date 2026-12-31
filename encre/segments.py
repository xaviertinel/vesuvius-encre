"""Segments du rouleau PHerc. 0139 annotés directement à 9,362 µm, et leur rôle.

w039 à w041 servent à l'entraînement. w044 sert à choisir le modèle. w035 est le
test : on ne le regarde qu'une fois, à la fin. Ni w035 ni w044 ne touche un tour
d'entraînement, car un rendu de 28 couches peut contenir la feuille voisine.
"""

S3 = "https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/segments"
HF = ("https://huggingface.co/buckets/scrollprize/datasets/resolve/ink_9um/labels/"
      "native9-scrollprizeorg-21slices")
VOLUME = "surface-volumes/9.362um-1.2m-113keV-volume-20250728140407.zarr/0"
COUCHE_ANNOTEE = 14  # la couche du milieu ; dans les scans réduits (21 couches), c'est la 10

DOSSIERS = {
    "w035": "20260317000000-w035_2026031718",
    "w039": "20260302000000-w039_2026030210",
    "w040": "20250831000000-w040_2025083102",
    "w041": "20260108000000-w041_2026010816",
    "w044": "20260115000000-w044_2026011522",
}
ENTRAINEMENT = ("w039", "w040", "w041")
VALIDATION = "w044"
TEST = "w035"


# Autres scans : 2,4 µm, réduits à 9,6 µm (niveau 2, puis moyenne de 4 couches), comme le
# script officiel `prepare_9um_isotropic_input.py`. Les noms sont ceux du jeu d'annotations,
# pas ceux des segments publics : pherc0139-w028 est le segment public w044.
HF_REDUIT = HF.replace("native9-", "aligned-")
S3_RACINE = S3.rsplit("/", 2)[0]
_0139, _1667 = "2.399um-0.22m-78keV-volume-20260102150214", "2.399um-0.22m-78keV-volume-20251217075048"
_PARIS4, _0814 = "2.4um-0.22m-78keV-volume-20260411134726", "2.399um-0.22m-78keV-volume-20260309142202"
REDUITS = {nom: f"{rouleau}/segments/{dossier}/surface-volumes/{scan}.zarr/2" for nom, rouleau, dossier, scan in (
    ("pherc0139-w028", "PHerc0139", DOSSIERS["w044"], _0139),
    ("pherc0139-w035", "PHerc0139", DOSSIERS["w035"], _0139),
    ("pherc0139-w039", "PHerc0139", DOSSIERS["w039"], _0139),
    ("pherc0139-w040", "PHerc0139", DOSSIERS["w040"], _0139),
    ("pherc0139-w041", "PHerc0139", DOSSIERS["w041"], _0139),
    ("pherc0814-46527", "PHerc0814", "20260226000000-46527_2um_try2", _0814),
    ("pherc1667-w013", "PHerc1667", "20240304141531-w013_20240304141531_flatboi", _1667),
    ("pherc1667-w018", "PHerc1667", "20240304144031-w018_20240304144031_flatboi", _1667),
    ("pherc1667-w023", "PHerc1667", "20240304161941-w023_20240304161941_flatboi", _1667),
    ("pherc1667-w028", "PHerc1667", "20251208130119-w028_20251208130119156_flatboi", _1667),
    ("pherc1667-w029", "PHerc1667", "20251212185248-w029_20251212185248662_flatboi", _1667),
    ("pherc1667-w031", "PHerc1667", "20251223230000-w031_2025122323_flatboi", _1667),
    ("phercparis4-w00", "PHercParis4", "20231016151002", _PARIS4),
    ("phercparis4-w01", "PHercParis4", "20230702185753", _PARIS4),
    ("phercparis4-w02", "PHercParis4", "20231031143852", _PARIS4),
    ("phercparis4-w03", "PHercParis4", "20231106155351", _PARIS4),
    ("phercparis4-w05", "PHercParis4", "20231012184424", _PARIS4),
    ("phercparis4-w06", "PHercParis4", "20231210121321", _PARIS4),
    ("phercparis4-w07", "PHercParis4", "20231007101619", _PARIS4),
    ("phercparis4-w09", "PHercParis4", "20230929220926", _PARIS4),
)}
ENTRAINEMENT_REDUIT = ("pherc0139-w039", "pherc0139-w040", "pherc0139-w041")
VALIDATION_REDUIT = "pherc0139-w028"
TESTS_REDUITS = ("pherc0139-w035", *(n for n in REDUITS if not n.startswith("pherc0139")))

# Étape 4. Les segments de Paris 4 se suivent dans l'enroulement : 00, 01, 02, 03, 05, 06, 07, 09, et
# deux voisins directs se touchent. w03 et w07 séparent l'entraînement des tests et ne servent à rien.
AJOUT = ("phercparis4-w05", "phercparis4-w06")
TESTS_AJOUT = ("phercparis4-w00", "phercparis4-w01", "phercparis4-w02", "phercparis4-w09")
AUTRES_AJOUT = tuple(n for n in TESTS_REDUITS if not n.startswith("phercparis4"))


def url_volume(nom):
    if nom in REDUITS:
        return f"{S3_RACINE}/{REDUITS[nom]}"
    return f"{S3}/{DOSSIERS[nom]}/{VOLUME}"


def url_etiquettes(nom, genre):
    return f"{HF_REDUIT if nom in REDUITS else HF}/{nom}/{nom}_{genre}.zarr/0"


def url_liste(nom, genre):
    return f"{url_etiquettes(nom, genre).replace('/buckets/', '/api/buckets/').replace('/resolve/', '/tree/')}?recursive=true&limit=1000"
