"""Promotion d'un modèle dans le registre MLflow.

Choisit le run FINISHED de l'experiment `sentiment-app` ayant le meilleur F1 macro.
Si ce score atteint le seuil `promote.min_f1` (params.yaml), le modèle est enregistré
sous le nom `sentiment` et l'alias `champion` pointe vers la nouvelle version.
Sinon, rien n'est enregistré et le script se termine avec le code 1.
"""

import argparse
import sys
from pathlib import Path

import mlflow
import yaml
from mlflow import MlflowClient

ROOT = Path(__file__).resolve().parents[1]
EXPERIENCE = "sentiment-app"


def promouvoir(uri_suivi: str | None = None, params_path: Path = ROOT / "params.yaml") -> dict:
    """Retourne un dictionnaire décrivant la décision (promu ou non, F1, seuil, version)."""
    params = yaml.safe_load(params_path.read_text(encoding="utf-8"))["promote"]
    if uri_suivi:
        mlflow.set_tracking_uri(uri_suivi)

    client = MlflowClient()
    experience = client.get_experiment_by_name(EXPERIENCE)
    if experience is None:
        raise SystemExit(f"Experiment « {EXPERIENCE} » introuvable : lancez d'abord l'entraînement.")

    runs = client.search_runs(
        [experience.experiment_id],
        filter_string="attributes.status = 'FINISHED'",
        order_by=["metrics.f1_macro DESC"],
        max_results=1,
    )
    if not runs:
        raise SystemExit("Aucun run terminé dans l'experiment.")

    meilleur = runs[0]
    f1 = meilleur.data.metrics["f1_macro"]
    decision = {"f1_macro": f1, "seuil": params["min_f1"], "run_id": meilleur.info.run_id}
    if f1 < params["min_f1"]:
        return {**decision, "promu": False}

    version = mlflow.register_model(
        f"runs:/{meilleur.info.run_id}/model", params["model_name"]
    )
    client.set_registered_model_alias(params["model_name"], params["alias"], version.version)
    return {**decision, "promu": True, "version": version.version}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uri", default=None, help="URI de suivi MLflow (par défaut : MLFLOW_TRACKING_URI)")
    parser.add_argument("--params", type=Path, default=ROOT / "params.yaml")
    args = parser.parse_args(argv)

    resultat = promouvoir(args.uri, args.params)
    if resultat["promu"]:
        print(f"Promu : version {resultat['version']} (F1 {resultat['f1_macro']:.4f}, run {resultat['run_id']})")
        return 0
    print(f"Refusé : F1 {resultat['f1_macro']:.4f} < seuil {resultat['seuil']} (run {resultat['run_id']})")
    return 1


if __name__ == "__main__":
    sys.exit(main())
