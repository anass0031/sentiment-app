"""TP5 : pipeline DVC (prepare, train), suivi MLflow, promotion et prédiction depuis le registre.

Les tests qui touchent MLflow utilisent une base SQLite et un dossier temporaires :
ils ne modifient ni mlflow.db ni le registre du projet.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

mlflow = pytest.importorskip("mlflow")

from prepare import nettoyer, preparer  # noqa: E402

PARAMS = yaml.safe_load((RACINE / "params.yaml").read_text(encoding="utf-8"))


def jeu_demo() -> pd.DataFrame:
    """Le jeu de démonstration du projet, regénéré (déterministe) s'il manque."""
    csv = RACINE / "data" / "demo_reviews.csv"
    if not csv.exists():
        subprocess.run([sys.executable, str(RACINE / "src" / "make_demo.py")], check=True)
    return pd.read_csv(csv)


@pytest.fixture
def projet(tmp_path, monkeypatch):
    """Copie minimale du projet : params.yaml et données préparées. MLflow écrit dans tmp_path."""
    (tmp_path / "params.yaml").write_text((RACINE / "params.yaml").read_text(encoding="utf-8"),
                                          encoding="utf-8")
    p = PARAMS["prepare"]
    train, test = preparer(jeu_demo(), p["seed"], p["test_size"])
    dossier = tmp_path / "data" / "prepared"
    dossier.mkdir(parents=True)
    train.to_csv(dossier / "train.csv", index=False)
    test.to_csv(dossier / "test.csv", index=False)
    monkeypatch.chdir(tmp_path)  # les artefacts MLflow (./mlruns) restent dans tmp_path
    monkeypatch.delenv("MLFLOW_RUN_ID", raising=False)
    return tmp_path


@pytest.fixture
def uri(tmp_path):
    return f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"


def fixer_seuil(projet: Path, seuil: float) -> Path:
    params = projet / "params.yaml"
    contenu = yaml.safe_load(params.read_text(encoding="utf-8"))
    contenu["promote"]["min_f1"] = seuil
    params.write_text(yaml.safe_dump(contenu), encoding="utf-8")
    return params


# --- prepare ---------------------------------------------------------------------------------

def test_nettoyer_espaces_et_vides():
    assert nettoyer("  très   bien \n") == "très bien"
    assert nettoyer(float("nan")) == ""


def test_preparer_retire_vides_et_doublons_et_stratifie():
    df = pd.DataFrame({
        "review": ["bien", "bien", " ", "mal"] + [f"avis {i}" for i in range(20)],
        "label": ["positive", "positive", "negative", "negative"] + ["positive", "negative"] * 10,
    })
    train, test = preparer(df, seed=42, test_size=0.25)
    assert len(train) + len(test) == 22  # un doublon et un avis vide retirés
    assert not set(train["review"]) & set(test["review"])  # aucun recouvrement
    assert set(test["label"]) == {"positive", "negative"}  # stratifié


def test_preparer_reproductible():
    p = PARAMS["prepare"]
    a, _ = preparer(jeu_demo(), p["seed"], p["test_size"])
    b, _ = preparer(jeu_demo(), p["seed"], p["test_size"])
    pd.testing.assert_frame_equal(a, b)


# --- train et MLflow -------------------------------------------------------------------------

def test_train_produit_fichiers_et_run(projet, uri):
    import train

    f1, run_id = train.main(racine=projet, uri_suivi=uri)
    assert 0.0 <= f1 <= 1.0
    assert (projet / "models" / "sentiment.joblib").exists()
    metriques = json.loads((projet / "models" / "metrics.json").read_text(encoding="utf-8"))
    for cle in ["source", "f1_macro", "accuracy", "recall_negative", "n_train", "n_test"]:
        assert cle in metriques

    run = mlflow.MlflowClient(tracking_uri=uri).get_run(run_id)
    assert run.info.status == "FINISHED"
    assert run.data.params["ngram_max"] == str(PARAMS["train"]["ngram_max"])
    assert run.data.params["min_df"] == str(PARAMS["train"]["min_df"])
    assert run.data.metrics["f1_macro"] == pytest.approx(f1)
    modele = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    assert list(modele.predict(["Produit cassé à l'arrivée"])) == ["negative"]


def test_ngram_max_change_le_vocabulaire():
    import train

    p = PARAMS["prepare"]
    tr, te = preparer(jeu_demo(), p["seed"], p["test_size"])
    m1, _ = train.entrainer(tr, te, ngram_max=1, min_df=2, seed=42)
    m3, _ = train.entrainer(tr, te, ngram_max=3, min_df=2, seed=42)
    assert len(m3.named_steps["tfidf"].vocabulary_) > len(m1.named_steps["tfidf"].vocabulary_)


@pytest.mark.parametrize("ngram_max", [0, -1])
def test_ngram_max_inferieur_a_1_refuse(ngram_max):
    import train

    with pytest.raises(ValueError, match="ngram_max"):
        train.construire_pipeline(ngram_max, 2, 42)


# --- promote et registre ---------------------------------------------------------------------

def test_promotion_acceptee_pose_l_alias(projet, uri):
    import promote
    import train

    train.main(racine=projet, uri_suivi=uri)
    resultat = promote.promouvoir(uri, fixer_seuil(projet, 0.0))
    assert resultat["promu"] is True
    version = mlflow.MlflowClient(tracking_uri=uri).get_model_version_by_alias("sentiment",
                                                                               "champion")
    assert str(version.version) == str(resultat["version"])


def test_promotion_refusee_sous_le_seuil(projet, uri):
    import promote
    import train

    train.main(racine=projet, uri_suivi=uri)
    assert promote.main(["--uri", uri, "--params", str(fixer_seuil(projet, 1.01))]) == 1
    assert mlflow.MlflowClient(tracking_uri=uri).search_registered_models() == []


def test_prediction_depuis_le_registre(projet, uri):
    import promote
    import train

    train.main(racine=projet, uri_suivi=uri)
    promote.promouvoir(uri, fixer_seuil(projet, 0.0))
    r = subprocess.run(
        [sys.executable, str(RACINE / "src" / "predict.py"), "--registre",
         "Produit cassé à l'arrivée", "Service impeccable et livraison en avance"],
        capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "MLFLOW_TRACKING_URI": uri, "PYTHONIOENCODING": "utf-8"},
    )
    assert r.returncode == 0, r.stderr
    etiquettes = [ligne.split("\t")[0] for ligne in r.stdout.strip().splitlines()]
    assert etiquettes == ["negative", "positive"]


# --- cohérence des fichiers du pipeline --------------------------------------------------------

def test_dvc_yaml_coherent_avec_params_et_scripts():
    etapes = yaml.safe_load((RACINE / "dvc.yaml").read_text(encoding="utf-8"))["stages"]
    assert list(etapes) == ["prepare", "train"]
    for nom, etape in etapes.items():
        for dep in etape["deps"]:
            assert (RACINE / dep).exists() or dep.startswith("data/"), f"{nom} : {dep} absent"
        for param in etape["params"]:
            section, cle = param.split(".")
            assert cle in PARAMS[section], f"{nom} : {param} absent de params.yaml"
    assert "data/prepared" in etapes["prepare"]["outs"]
    assert "data/prepared" in etapes["train"]["deps"]
    assert "models/sentiment.joblib" in etapes["train"]["outs"]
    assert "models/metrics.json" in etapes["train"]["metrics"][0]


def test_seuil_de_promotion_et_registre():
    promote = PARAMS["promote"]
    assert promote["min_f1"] >= 0.80
    assert promote["model_name"] == "sentiment"
    assert promote["alias"] == "champion"
