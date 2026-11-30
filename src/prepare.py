"""Étape `prepare` du pipeline : nettoyage, suppression des doublons, découpage train/test.

Entrée  : data/demo_reviews.csv (colonnes review, label)
Sortie  : data/prepared/train.csv et data/prepared/test.csv
Paramètres lus dans params.yaml, section `prepare` : seed, test_size.
"""

import argparse
import re
from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]


def nettoyer(texte) -> str:
    """Retire les espaces en trop. Une valeur vide devient une chaîne vide."""
    if pd.isna(texte):
        return ""
    return re.sub(r"\s+", " ", str(texte)).strip()


def preparer(df: pd.DataFrame, seed: int, test_size: float):
    """Nettoie, retire les doublons et découpe en train/test, stratifié par classe."""
    df = df.dropna(subset=["label"]).copy()
    df["review"] = df["review"].map(nettoyer)
    df = df[df["review"] != ""].drop_duplicates(subset=["review"])
    train, test = train_test_split(
        df, test_size=test_size, random_state=seed, stratify=df["label"]
    )
    return train.reset_index(drop=True), test.reset_index(drop=True)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entree", type=Path, nargs="?", default=ROOT / "data" / "demo_reviews.csv")
    parser.add_argument("--sortie", type=Path, default=ROOT / "data" / "prepared")
    parser.add_argument("--params", type=Path, default=ROOT / "params.yaml")
    args = parser.parse_args(argv)

    params = yaml.safe_load(args.params.read_text(encoding="utf-8"))["prepare"]
    df = pd.read_csv(args.entree)
    train, test = preparer(df, params["seed"], params["test_size"])

    args.sortie.mkdir(parents=True, exist_ok=True)
    train.to_csv(args.sortie / "train.csv", index=False, encoding="utf-8")
    test.to_csv(args.sortie / "test.csv", index=False, encoding="utf-8")
    print(f"train : {len(train)} avis, test : {len(test)} avis -> {args.sortie}")


if __name__ == "__main__":
    main()
