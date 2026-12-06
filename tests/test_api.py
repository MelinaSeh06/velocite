"""Tests de l'API.

À lancer après l'entraînement : l'API charge models/model.pkl à son démarrage.
Lancer : pytest tests/test_api.py -v   (depuis la racine du projet)
"""
import sys

import pytest

sys.path.insert(0, ".")          # pour que « from app.main import app » fonctionne

# Un relevé valide : sortie de concert, mardi soir de pluie, 3 vélos restants.
RELEVE = {"heure": 22, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
          "meteo": "pluie", "temperature": 9.5, "velos_dispo": 3,
          "evenement_arena": "concert"}


@pytest.fixture(scope="module")
def api():
    """Un faux client HTTP qui appelle l'API sans lancer uvicorn."""
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


def test_health(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"


def test_predict(api):
    reponse = api.post("/predict", json=RELEVE)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert 0 <= corps["risque"] <= 1
    assert corps["vide_dans_1h"] == (corps["risque"] >= 0.5)


def test_sortie_de_concert_plus_risquee_qu_une_nuit_calme(api):
    nuit = RELEVE | {"heure": 3, "evenement_arena": "aucun", "velos_dispo": 30}
    assert api.post("/predict", json=RELEVE).json()["risque"] > \
        api.post("/predict", json=nuit).json()["risque"]


def test_refuse_une_meteo_inconnue(api):
    reponse = api.post("/predict", json=RELEVE | {"meteo": "neige"})
    assert reponse.status_code == 422


@pytest.mark.parametrize("champ, valeur", [
    ("heure", 25),
    ("heure", -1),
    ("velos_dispo", -4),
    ("velos_dispo", 36),
    ("jour_semaine", "funday"),
    ("evenement_arena", "match"),
    ("vacances_scolaires", 2),
    ("temperature", "chaud"),
    ("champ_inconnu", 1),
])
def test_refuse_les_valeurs_invalides(api, champ, valeur):
    assert api.post("/predict", json=RELEVE | {champ: valeur}).status_code == 422


def test_refuse_un_champ_manquant(api):
    incomplet = {k: v for k, v in RELEVE.items() if k != "meteo"}
    assert api.post("/predict", json=incomplet).status_code == 422


def test_health_renvoie_la_version(api):
    with open("VERSION") as f:
        attendue = f.read().strip()
    assert api.get("/health").json()["version"] == attendue
