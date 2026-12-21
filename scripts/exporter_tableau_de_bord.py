#!/usr/bin/env python
"""Prépare les données du tableau de bord : ui/donnees/tableau_de_bord.json.

L'interface n'a accès ni à mlflow.db ni au dépôt quand elle tourne dans son conteneur : on lui
donne un export, versionné dans Git. À relancer après un entraînement ou une promotion.

Usage, à la racine du dépôt : python scripts/exporter_tableau_de_bord.py
Sources : expérience MLflow `sentiment-app`, models/metrics.json, data/eval/resultats.json (TP7).
"""
import json
import os
from datetime import date
from pathlib import Path

import mlflow
import yaml

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "ui" / "donnees" / "tableau_de_bord.json"


def lire(chemin: Path) -> dict:
    return json.loads(chemin.read_text(encoding="utf-8"))


def essais(client: mlflow.MlflowClient, run_champion: str) -> list[dict]:
    """Une ligne par configuration : le dernier run terminé, et le nombre de runs identiques."""
    experience = client.get_experiment_by_name("sentiment-app")
    if experience is None:
        raise SystemExit("Expérience sentiment-app absente : lancez d'abord dvc repro.")
    par_config: dict[tuple[int, int], dict] = {}
    for run in client.search_runs([experience.experiment_id], "attributes.status = 'FINISHED'",
                                  order_by=["attributes.start_time ASC"]):
        cle = (int(run.data.params["ngram_max"]), int(run.data.params["min_df"]))
        ligne = par_config.setdefault(cle, {"ngram_max": cle[0], "min_df": cle[1], "runs": 0,
                                            "champion": False})
        ligne["runs"] += 1
        ligne["f1_macro"] = round(run.data.metrics["f1_macro"], 4)
        ligne["champion"] |= run.info.run_id == run_champion
    return [par_config[cle] for cle in sorted(par_config)]


def main() -> int:
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}"))
    client = mlflow.MlflowClient()
    promotion = yaml.safe_load((RACINE / "params.yaml").read_text(encoding="utf-8"))["promote"]
    version = client.get_model_version_by_alias(promotion["model_name"], promotion["alias"])
    donnees = {
        "exporte_le": date.today().isoformat(),
        "modele": lire(RACINE / "models" / "metrics.json"),
        "version_champion": int(version.version),
        "essais": essais(client, version.run_id),
        "rag": lire(RACINE / "data" / "eval" / "resultats.json"),
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(donnees, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(donnees['essais'])} configurations exportées dans {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
