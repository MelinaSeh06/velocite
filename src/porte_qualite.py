"""Porte de qualité : refuse un modèle dont les métriques sont sous les seuils de params.yaml."""
import json
import sys

import yaml


def echecs(metrics, seuils):
    """Liste des métriques sous leur seuil (liste vide : le modèle passe)."""
    return [f"{nom} = {metrics[nom]} < {seuils[f'seuil_{nom}']}"
            for nom in ("roc_auc", "f1") if metrics[nom] < seuils[f"seuil_{nom}"]]


if __name__ == "__main__":
    seuils = yaml.safe_load(open("params.yaml"))["evaluate"]
    metrics = json.load(open("metrics.json"))
    refus = echecs(metrics, seuils)
    if refus:
        sys.exit("PORTE DE QUALITÉ : modèle refusé (" + ", ".join(refus) + ")")
    print(f"Porte de qualité : modèle accepté (roc_auc {metrics['roc_auc']} >= "
          f"{seuils['seuil_roc_auc']}, f1 {metrics['f1']} >= {seuils['seuil_f1']})")
