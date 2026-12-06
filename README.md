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
{'accuracy': 0.7658, 'f1': 0.5882, 'roc_auc': 0.8628}
Porte de qualité : modèle accepté (roc_auc 0.8628 >= 0.8, f1 0.5882 >= 0.5)

$ cp metrics.json /tmp/m1.json && ./run.sh > /dev/null && diff /tmp/m1.json metrics.json && echo IDENTIQUES
IDENTIQUES
```

`metrics.json` est versionné : après `./run.sh`, `git status` reste propre. (Métriques de la
v1.1.0 ; celles de la v1.0.0 sont dans le `CHANGELOG.md`.)

## Seuils de qualité (`params.yaml`, section `evaluate`)

| Seuil | Valeur | Pourquoi |
|---|---|---|
| ROC AUC | **0,80** | Le hasard donne 0,5. Le modèle v1.0.0 fait 0,859 (v1.1.0 : 0,863) : on garde ~0,06 de marge pour les variations d'un réglage à l'autre, mais un modèle nettement moins bon pour classer les heures à risque est refusé. |
| F1 | **0,50** | Environ 20 % des heures finissent « vide ». Prédire « vide » partout donne F1 ≈ 0,33 : en dessous de 0,50, le modèle n'apporte presque rien par rapport à cette règle naïve (camion envoyé pour rien ou trop tard). Le modèle v1.0.0 fait 0,587 (v1.1.0 : 0,588). |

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
| 10 | `/health` ne disait pas quelle version répond | Aucune version dans le projet | Fichier `VERSION`, lu par `app/main.py` : `{"status": "ok", "version": "1.0.0"}` (et un test) |
| 11 | Le service ne tournait que sur le poste du data scientist | Pas d'image ni de composition | `Dockerfile` (`python:3.12-slim`), `.dockerignore`, `compose.yaml` avec healthcheck |

## Intégration continue (étape 5)

`.github/workflows/ci.yml` se lance à chaque `push` et à chaque pull request : installation de
Python 3.12 et des dépendances épinglées, `./run.sh` (données, entraînement, évaluation, porte de
qualité), puis `pytest`. Si le modèle passe sous les seuils ou si un test échoue, la CI est rouge.
Le badge en haut de ce README affiche l'état du dernier passage sur `main`.

## Docker (étape 6)

L'image part de `python:3.12-slim`, installe les dépendances épinglées puis lance `run.sh`
pendant la construction : le modèle est réentraîné dans l'image, et **la construction échoue si
le modèle est sous les seuils**. `/health` sert de healthcheck (en Python : `curl` n'est pas
dans l'image slim).

~~~bash
docker compose up -d --build      # construit velocite:<VERSION> et lance le service
docker compose ps
docker compose down               # arrête le service
~~~

~~~
$ docker compose ps
NAME             IMAGE            COMMAND                  SERVICE   CREATED              STATUS                        PORTS
velocite-api-1   velocite:1.0.0   "uvicorn app.main:ap…"   api       About a minute ago   Up About a minute (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp

$ curl -s -w "\nHTTP %{http_code}\n" http://localhost:8000/health
{"status":"ok","version":"1.0.0"}
HTTP 200
~~~

Une sortie de concert (mardi 22 h, pluie, 3 vélos restants) :

~~~
$ curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.74,"vide_dans_1h":true}
HTTP 200
~~~

La même requête avec `"meteo": "neige"` est refusée (422, et non plus 500) :

~~~
$ curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]}
HTTP 422
~~~

## Deux versions : v1.0.0 et v1.1.0 (étape 7)

| | Étiquette | Image | Réglage | ROC AUC | F1 |
|---|---|---|---|---|---|
| v1.0.0 | `v1.0.0` | `velocite:1.0.0` | `max_depth: 8` | 0.8588 | 0.5874 |
| v1.1.0 | `v1.1.0` | `velocite:1.1.0` | `max_depth: 4` | 0.8628 | 0.5882 |

Un seul réglage change (`max_depth` dans `params.yaml`), sur la branche
`melina/v1.1.0-max-depth-4`, par pull request. Détail avant / après : `CHANGELOG.md`.

**La v1.1.0 est-elle meilleure ?** Très légèrement : ROC AUC +0,004, F1 stable (+0,001) ;
l'accuracy baisse un peu (-0,015) car le modèle signale un peu plus d'heures à risque. Sur 269
relevés de test, ces écarts restent dans le bruit.
**La garderions-nous en service ?** Oui : à performance égale, on préfère le modèle le plus
simple. Des arbres de profondeur 4 surapprennent moins sur 1075 lignes d'entraînement, et un
camion envoyé en trop coûte moins cher qu'une station vide à la sortie d'un concert.

Réglages testés avant de choisir (même graine, donc comparables) :

| Réglage | accuracy | F1 | ROC AUC |
|---|---|---|---|
| `max_depth: 8` (v1.0.0) | 0.7807 | 0.5874 | 0.8588 |
| **`max_depth: 4` (v1.1.0)** | 0.7658 | 0.5882 | **0.8628** |
| `max_depth: 6` | 0.7695 | 0.5811 | 0.8582 |
| `max_depth: 12` | 0.8141 | 0.6154 | 0.8524 |
| `max_depth: 16` | 0.8141 | 0.5968 | 0.8498 |
| `n_estimators: 50` | 0.7881 | 0.5957 | 0.8562 |
| `n_estimators: 500` | 0.7770 | 0.5833 | 0.8581 |

Construire les deux images depuis leurs étiquettes :

~~~bash
git switch --detach v1.0.0 && docker build -t velocite:1.0.0 .
git switch --detach v1.1.0 && docker build -t velocite:1.1.0 .
git switch main
~~~

Passer de l'une à l'autre (sans `--build`, pour lancer l'image existante) : on lance la
v1.1.0, puis on **revient à la v1.0.0** ; `/health` montre quelle version répond.

~~~
$ VELOCITE_VERSION=1.1.0 docker compose up -d
 Container velocite-api-1 Started 
$ docker compose ps
NAME             IMAGE            COMMAND                  SERVICE   CREATED          STATUS                    PORTS
velocite-api-1   velocite:1.1.0   "uvicorn app.main:ap…"   api       25 seconds ago   Up 24 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.1.0"}
$ curl -s -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.749,"vide_dans_1h":true}
$ curl -s -w " -> HTTP %{http_code}\n" -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]} -> HTTP 422
$ docker compose exec api whoami
velocite

# Retour à la v1.0.0
$ docker compose down && VELOCITE_VERSION=1.0.0 docker compose up -d
 Network velocite_default Removed 
 Container velocite-api-1 Started 
$ docker compose ps
NAME             IMAGE            COMMAND                  SERVICE   CREATED          STATUS                    PORTS
velocite-api-1   velocite:1.0.0   "uvicorn app.main:ap…"   api       24 seconds ago   Up 24 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}
$ curl -s -X POST http://127.0.0.1:8000/predict ... (même sortie de concert)
{"risque":0.74,"vide_dans_1h":true}
~~~

Revenir en arrière prend quelques secondes : l'ancienne image existe toujours, rien à reconstruire.

## Bonus

- **Image non-root** : le `Dockerfile` crée un utilisateur `velocite` (`USER velocite`). Si le
  service est compromis, l'attaquant n'est pas root dans le conteneur.

~~~
$ docker compose exec api whoami
velocite
~~~
