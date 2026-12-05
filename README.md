# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?
[![CI](https://github.com/MelinaSeh06/velocite/actions/workflows/ci.yml/badge.svg)](https://github.com/MelinaSeh06/velocite/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3), **en binôme**. **Version de départ** : le prototype
d'un data scientist, qui « marche sur son PC ». À vous d'en faire un service
reproductible, testé, intégré en continu, conteneurisé et livré en **deux versions** (consignes :
`tp-maison-velocite.html`). À rendre le **dimanche 6 décembre 2026 à 23h59**, sur Blackboard : le **projet en ZIP** + le lien du **dépôt GitHub public**.

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle
s'occupe d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena**
(12e). À la sortie d'un concert, des centaines de spectateurs cherchent un vélo
en même temps ; le week-end, Bercy Village et le parc de Bercy attirent du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation
  de l'Accor Arena (relevée sur des billetteries en ligne, une date a pu changer),
  météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, licence CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible. Ce ne sont **pas** des données d'un
  opérateur de vélos. Le script `src/generer_donnees.py` les recrée à l'identique.

| Colonne | Signification |
|---|---|
| `date_heure` | date et heure du relevé (heure de Paris) |
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint |
| `jour_ferie` | 1 le 1er et le 11 novembre |
| `meteo` | `soleil`, `nuageux` ou `pluie` (vraie météo de l'heure) |
| `temperature` | température de l'heure, en °C (Open-Meteo) |
| `velos_dispo` | vélos présents au moment du relevé (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` (de 18 h à 23 h les soirs d'événement) |
| `evenement_nom` | nom de l'artiste ou du spectacle (vide sinon) |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Structure

```
data/raw/releves.csv       données (cible incluse)
data/raw/meteo_bercy.csv   vraie météo horaire à Bercy
params.yaml                paramètres (graines, md5 des données, seuils de qualité)
run.sh                     enchaîne toute la chaîne (s'arrête à la première erreur)
src/generer_donnees.py     recrée releves.csv (déjà fait)
src/verifier_donnees.py    contrôle l'empreinte md5 de releves.csv
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            évaluation -> metrics.json
src/porte_qualite.py       refuse le modèle s'il est sous les seuils
src/predict.py             prédiction sur un CSV
app/main.py                API FastAPI (/health, /predict), entrées validées
tests/                     tests pytest : données, porte de qualité, API
```

## Tout relancer depuis un poste neuf (Python 3.12)

Mac / Linux :

```bash
git clone https://github.com/MelinaSeh06/velocite.git && cd velocite
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./run.sh
pytest
```

Windows (dans **Git Bash**, pour pouvoir lancer `run.sh`) :

```bash
git clone https://github.com/MelinaSeh06/velocite.git && cd velocite
py -3.12 -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
./run.sh
pytest
```

API en local : `uvicorn app.main:app --port 8000`, puis http://127.0.0.1:8000/docs.

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Métriques obtenues (et preuve qu'elles ne changent plus)

```
$ ./run.sh
Données vérifiées : md5 085c66ad831a5ad760de91d04b73a920
train : (1075, 9) test : (269, 9)
Modèle enregistré dans models/model.pkl
{'accuracy': 0.7807, 'f1': 0.5874, 'roc_auc': 0.8588}
Porte de qualité : modèle accepté (roc_auc 0.8588 >= 0.8, f1 0.5874 >= 0.5)

$ cp metrics.json /tmp/m1.json && ./run.sh > /dev/null && diff /tmp/m1.json metrics.json && echo IDENTIQUES
IDENTIQUES
```

`metrics.json` est versionné : après `./run.sh`, `git status` reste propre.

## Seuils de qualité (`params.yaml`, section `evaluate`)

| Seuil | Valeur | Pourquoi |
|---|---|---|
| ROC AUC | **0,80** | Le hasard donne 0,5. Le modèle actuel fait 0,859 : on garde ~0,06 de marge pour les variations d'un réglage à l'autre, mais un modèle nettement moins bon pour classer les heures à risque est refusé. |
| F1 | **0,50** | Environ 20 % des heures finissent « vide ». Prédire « vide » partout donne F1 ≈ 0,33 : en dessous de 0,50, le modèle n'apporte presque rien par rapport à cette règle naïve (camion envoyé pour rien ou trop tard). Le modèle actuel fait 0,587. |

Si l'une des deux métriques est sous son seuil, `src/porte_qualite.py` s'arrête avec un code d'erreur, donc `./run.sh` (et la CI) échouent :

```
PORTE DE QUALITÉ : modèle refusé (roc_auc = 0.8588 < 0.99)     # test avec un seuil volontairement trop haut
```

## Défauts trouvés

| # | Défaut | Cause | Correction |
|---|---|---|---|
| 1 | Deux lancements de la chaîne donnent des métriques différentes (ROC AUC 0,866 puis 0,891) | `train_test_split` sans `random_state` : le jeu de test change à chaque fois | `random_state=params["seed"]` dans `src/prepare.py` |
| 2 | (même symptôme, deuxième cause) | `RandomForestClassifier` sans `random_state` : les arbres changent à chaque fois ; les graines de `params.yaml` n'étaient **pas lues** | `random_state=params["seed"]` dans `src/train.py` |
| 3 | Le projet ne s'installera pas pareil dans six mois | `requirements.txt` sans versions : pip prend la dernière version de chaque bibliothèque | Versions épinglées avec `==` |
| 4 | Rien ne garantit que les données sont celles attendues | Pas d'empreinte des données | md5 de `releves.csv` dans `params.yaml`, vérifié par `src/verifier_donnees.py` (Python `hashlib` : marche sur Mac, Windows et dans la CI) et par un test |
| 5 | Sous Windows, l'empreinte md5 et `run.sh` pouvaient casser | Git convertit les fins de ligne en CRLF | `.gitattributes` : `eol=lf` partout |
| 6 | `"meteo": "neige"` → **erreur 500** (`KeyError` dans l'encodage) | Les champs de l'API sont de simples `str` / `int` sans contrôle | Modèle Pydantic strict : `Literal[...]` pour les catégories, `Field(ge=, le=)` pour les nombres, `extra="forbid"` → **422** |
| 7 | `"heure": 25`, `"velos_dispo": -4` acceptés : **200** avec un risque absurde | Même cause : aucune borne | `heure` entre 0 et 23, `velos_dispo` entre 0 et 35 (capacité de la station) → 422 |
| 8 | On pouvait livrer un modèle moins bon sans s'en rendre compte | Aucun seuil, aucun enchaînement automatique, aucun test | Seuils dans `params.yaml`, `src/porte_qualite.py`, `run.sh` (`set -euo pipefail`), tests pytest |
| 9 | `test_api.py` : 2 tests « skipped » | Squelette non complété | Tests de prédiction et de 13 cas invalides (dont `neige`, `heure` 25, champ inconnu, champ manquant) |
