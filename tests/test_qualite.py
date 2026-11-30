"""Tests de la porte de qualité."""
import json
import sys

import yaml

sys.path.insert(0, "src")
from porte_qualite import echecs  # noqa: E402

SEUILS = yaml.safe_load(open("params.yaml"))["evaluate"]


def test_un_bon_modele_passe():
    assert echecs({"roc_auc": 0.9, "f1": 0.7}, SEUILS) == []


def test_un_modele_trop_faible_est_refuse():
    refus = echecs({"roc_auc": 0.6, "f1": 0.3}, SEUILS)
    assert len(refus) == 2


def test_un_seul_critere_suffit_a_refuser():
    assert len(echecs({"roc_auc": 0.95, "f1": 0.2}, SEUILS)) == 1


def test_les_seuils_battent_le_hasard():
    # Au hasard : ROC AUC = 0,5 ; prédire « vide » partout donne F1 ≈ 0,33
    assert SEUILS["seuil_roc_auc"] > 0.5
    assert SEUILS["seuil_f1"] > 0.33


def test_le_modele_livre_passe_la_porte():
    # metrics.json est produit par ./run.sh (versionné dans le dépôt)
    assert echecs(json.load(open("metrics.json")), SEUILS) == []
