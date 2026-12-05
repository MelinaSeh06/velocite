"""Tests sur les données brutes : présence, empreinte, schéma et domaines de valeurs."""
import sys

import pandas as pd
import pytest
import yaml

sys.path.insert(0, "src")
from verifier_donnees import empreinte_md5  # noqa: E402

PARAMS = yaml.safe_load(open("params.yaml"))["donnees"]
COLONNES = ["date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
            "temperature", "velos_dispo", "evenement_arena", "evenement_nom", "vide_dans_1h"]


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(PARAMS["fichier"])


def test_empreinte_md5():
    assert empreinte_md5(PARAMS["fichier"]) == PARAMS["md5"]


def test_schema(df):
    assert list(df.columns) == COLONNES
    assert len(df) == 1344                      # 56 jours x 24 heures


def test_pas_de_valeur_manquante(df):
    # evenement_nom est vide quand il n'y a pas d'événement : c'est normal
    assert df.drop(columns=["evenement_nom"]).notna().all().all()


def test_une_ligne_par_heure_sans_doublon(df):
    assert df["date_heure"].is_unique


def test_domaines_de_valeurs(df):
    assert df["heure"].between(0, 23).all()
    assert df["velos_dispo"].between(0, 35).all()
    assert set(df["meteo"]) <= {"soleil", "nuageux", "pluie"}
    assert set(df["evenement_arena"]) <= {"aucun", "concert", "spectacle"}
    assert set(df["jour_semaine"]) == {"lundi", "mardi", "mercredi", "jeudi", "vendredi",
                                       "samedi", "dimanche"}
    for colonne in ["vacances_scolaires", "jour_ferie", "vide_dans_1h"]:
        assert set(df[colonne]) <= {0, 1}


def test_cible_ni_vide_ni_ecrasante(df):
    # environ 20 % de « station vide » : assez d'exemples des deux classes pour apprendre
    assert 0.05 < df["vide_dans_1h"].mean() < 0.5
