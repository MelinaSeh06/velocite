# Journal des versions

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versionnage sémantique.

## [1.1.0] - 2026-12-06

### Modifié
- Modèle : `max_depth` 8 -> 4 dans `params.yaml` (arbres moins profonds). Seul réglage changé :
  même graine, même découpage, donc comparaison avant / après honnête.
- `compose.yaml` : image `velocite:1.1.0` par défaut.

### Métriques (jeu de test, 269 relevés) : avant (1.0.0) -> après (1.1.0)
| | 1.0.0 | 1.1.0 | écart |
|---|---|---|---|
| ROC AUC | 0.8588 | 0.8628 | +0.0040 |
| F1 | 0.5874 | 0.5882 | +0.0008 |
| accuracy | 0.7807 | 0.7658 | -0.0149 |

La porte de qualité accepte la 1.1.0 (0.8628 >= 0.80, 0.5882 >= 0.50) ; CI verte.

## [1.0.0] - 2026-12-06

Première version livrable : le prototype du data scientist devient un service.

### Ajouté
- Chaîne reproductible : graines lues dans `params.yaml`, versions épinglées (`==`),
  empreinte md5 de `releves.csv`, fins de ligne LF (`.gitattributes`)
- `run.sh` : données -> prepare -> train -> evaluate -> porte de qualité
- Porte de qualité : ROC AUC >= 0,80 et F1 >= 0,50
- Tests pytest : données, porte de qualité, API
- CI GitHub Actions (`./run.sh` + `pytest` à chaque push et pull request)
- Image Docker `python:3.12-slim` non-root, `compose.yaml` avec healthcheck
- `/health` renvoie la version (fichier `VERSION`)

### Corrigé
- API : entrée hors domaine (`"meteo": "neige"`, `"heure": 25`…) -> 422 au lieu de 500 ou d'une
  prédiction absurde

### Métriques (jeu de test, 269 relevés)
| accuracy | F1 | ROC AUC |
|---|---|---|
| 0.7807 | 0.5874 | 0.8588 |

Modèle : forêt aléatoire, `n_estimators: 200`, `max_depth: 8`, graine 42.
