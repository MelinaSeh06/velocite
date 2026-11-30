"""Vérifie que data/raw/releves.csv est bien celui attendu (empreinte md5 de params.yaml).

En Python (hashlib) plutôt que md5sum : marche pareil sur Mac, Windows et dans la CI.
"""
import hashlib
import sys

import yaml


def empreinte_md5(chemin):
    with open(chemin, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


if __name__ == "__main__":
    params = yaml.safe_load(open("params.yaml"))["donnees"]
    obtenue = empreinte_md5(params["fichier"])
    if obtenue != params["md5"]:
        sys.exit(f"ERREUR : {params['fichier']} a changé (md5 {obtenue}, attendu {params['md5']})")
    print(f"Données vérifiées : md5 {obtenue}")
