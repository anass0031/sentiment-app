#!/usr/bin/env python
"""Étape `train` du pipeline DVC (TP5) : entraîne, sauvegarde et trace le modèle.

Entrée  : data/prepared/train.csv et test.csv (étape prepare)
Sorties : models/sentiment.joblib, models/metrics.json
Suivi   : un run MLflow dans l'expérience `sentiment-app`
Paramètres : params.yaml, section `train` (seed, ngram_max, min_df).
"""
import argparse
import json
import os
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.pipeline import Pipeline

RACINE = Path(__file__).resolve().parents[1]
EXPERIENCE = "sentiment-app"
SEUIL_F1 = 0.85


def construire_pipeline(ngram_max: int = 2, min_df: int = 2, seed: int = 42) -> Pipeline:
    # TfidfVectorizer accepte ngram_range=(1, 0) sans erreur : on refuse la valeur dès ici.
    if ngram_max < 1:
        raise ValueError(f"ngram_max doit être >= 1 (reçu {ngram_max})")
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, ngram_max), min_df=min_df, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed)),
    ])


def entrainer(train, test, ngram_max, min_df, seed):
    modele = construire_pipeline(ngram_max, min_df, seed)
    modele.fit(train["review"], train["label"])
    rapport = classification_report(test["label"], modele.predict(test["review"]),
                                    output_dict=True, zero_division=0)
    return modele, rapport


def main(racine: Path = RACINE, uri_suivi: str | None = None, ngram_max: int | None = None):
    params = yaml.safe_load((racine / "params.yaml").read_text(encoding="utf-8"))["train"]
    if ngram_max is not None:
        params["ngram_max"] = ngram_max
    train = pd.read_csv(racine / "data" / "prepared" / "train.csv")
    test = pd.read_csv(racine / "data" / "prepared" / "test.csv")

    modele, rapport = entrainer(train, test, params["ngram_max"], params["min_df"], params["seed"])
    f1 = float(rapport["macro avg"]["f1-score"])
    metriques = {
        "source": "demo",
        "n_train": len(train),
        "n_test": len(test),
        "f1_macro": round(f1, 4),
        "accuracy": round(float(rapport["accuracy"]), 4),
        "recall_negative": round(float(rapport["negative"]["recall"]), 4),
        "seuil_f1": SEUIL_F1,
    }
    (racine / "models").mkdir(exist_ok=True)
    joblib.dump(modele, racine / "models" / "sentiment.joblib")
    fichier = racine / "models" / "metrics.json"
    fichier.write_text(json.dumps(metriques, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if uri_suivi:
        mlflow.set_tracking_uri(uri_suivi)
    run_impose = os.environ.get("MLFLOW_RUN_ID")  # cas de `mlflow run`
    if run_impose:
        contexte = mlflow.start_run(run_id=run_impose)
    else:
        mlflow.set_experiment(EXPERIENCE)
        contexte = mlflow.start_run(run_name=f"tfidf-logreg-ngram{params['ngram_max']}")
    with contexte as run:
        mlflow.log_params({"ngram_max": params["ngram_max"], "min_df": params["min_df"],
                           "seed": params["seed"]})
        mlflow.log_metrics({"f1_macro": f1, "accuracy": metriques["accuracy"],
                            "recall_negative": metriques["recall_negative"]})
        mlflow.log_artifact(str(fichier))
        mlflow.sklearn.log_model(modele, artifact_path="model")
        run_id = run.info.run_id

    print(f"F1 macro (test) : {f1:.4f} | run MLflow : {run_id}")
    return f1, run_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngram-max", type=int, default=None)
    main(ngram_max=parser.parse_args().ngram_max)
