#!/usr/bin/env bash
# Enchaîne toute la chaîne : vérification des données -> prepare -> train -> evaluate -> porte de qualité.
# S'arrête à la première erreur (données modifiées, modèle sous les seuils…).
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python}"

"$PYTHON" src/verifier_donnees.py
"$PYTHON" src/prepare.py
"$PYTHON" src/train.py
"$PYTHON" src/evaluate.py
"$PYTHON" src/porte_qualite.py
