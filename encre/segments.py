"""Segments du rouleau PHerc. 0139 annotés directement à 9,362 µm, et leur rôle.

w039 à w041 servent à l'entraînement. w044 sert à choisir le modèle. w035 est le
test : on ne le regarde qu'une fois, à la fin. Ni w035 ni w044 ne touche un tour
d'entraînement, car un rendu de 28 couches peut contenir la feuille voisine.
"""

S3 = "https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/segments"
HF = ("https://huggingface.co/buckets/scrollprize/datasets/resolve/ink_9um/labels/"
      "native9-scrollprizeorg-21slices")
VOLUME = "surface-volumes/9.362um-1.2m-113keV-volume-20250728140407.zarr/0"
COUCHE_ANNOTEE = 14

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


def url_volume(nom):
    return f"{S3}/{DOSSIERS[nom]}/{VOLUME}"


def url_etiquettes(nom, genre):
    return f"{HF}/{nom}/{nom}_{genre}.zarr/0"


def url_liste(nom, genre):
    return f"{HF.replace('/buckets/', '/api/buckets/').replace('/resolve/', '/tree/')}/{nom}/{nom}_{genre}.zarr/0?recursive=true&limit=1000"
