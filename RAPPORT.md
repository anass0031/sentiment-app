# TP5 : MLflow et DVC — rapport

Projet : `sentiment-app` (classification de sentiment d'avis clients, TF-IDF + régression logistique).
Les traces de chaque étape (commande et sortie) sont dans `docs/tp5/captures/`, en `.txt` et `.png`.

## 1. Ce qui a été mis en place

Le TP a été appliqué au dépôt existant, sur `main`, sans remplacer le code des TP précédents.
L'API, l'interface Streamlit et le paquet continuent de lire `models/sentiment.joblib` :
le pipeline DVC produit ce fichier, et le registre MLflow en garde l'historique.

```mermaid
flowchart LR
    A[src/make_demo.py] -->|290 avis| B[(data/demo_reviews.csv<br/>suivi par DVC)]
    B --> C[prepare<br/>src/prepare.py]
    P[params.yaml] -.prepare.seed, test_size.-> C
    C -->|153 / 39 avis| D[(data/prepared/)]
    D --> E[train<br/>src/train.py]
    P -.train.seed, ngram_max, min_df.-> E
    E --> F[(models/sentiment.joblib)]
    E --> G[(models/metrics.json)]
    E -->|params, métriques, modèle| H[(MLflow<br/>mlflow.db)]
    H --> I[src/promote.py]
    P -.promote.min_f1.-> I
    I -->|alias champion| J[Registre : sentiment@champion]
    J --> K[src/predict.py --registre]
    F --> L[API / interface / paquet]
```

| Outil | Rôle dans le projet | Fichiers |
|---|---|---|
| Git | code, configuration, petits fichiers de contrôle | tout le dépôt |
| DVC | données et modèle (hash + cache + remote), pipeline reproductible | `.dvc/`, `data/demo_reviews.csv.dvc`, `dvc.yaml`, `dvc.lock`, `params.yaml` |
| MLflow Tracking | un run par entraînement : paramètres, métriques, artefacts, modèle | `src/train.py`, `mlflow.db` (hors Git) |
| MLflow Registry | version servie désignée par l'alias `champion` | `src/promote.py`, `src/predict.py` |
| MLflow Projects | point d'entrée `train` paramétré | `MLproject`, `python_env.yaml` |

### Remote DVC

```text
dépôt Git ──► data/demo_reviews.csv.dvc (hash md5)
cache local ─ .dvc/cache ──dvc push──► C:\dvc-remote  (remote « monstockage »)
                         ◄─dvc pull──
```

## 2. Déroulé et commits

| Étape | Commit | Contenu |
|---|---|---|
| Initialisation DVC | `c225988` | `dvc init`, règles `.gitignore` pour les fichiers de contrôle DVC |
| Données | `7b682a1` | `dvc add data/demo_reviews.csv` |
| Remote | `dd36a88` | `dvc remote add -d monstockage C:\dvc-remote` |
| Compatibilité | `83321ac` | version de `dulwich` compatible avec DVC 3.55 |
| Pipeline | `eba47da` | `dvc.yaml`, `params.yaml`, `src/prepare.py`, `src/train.py` avec suivi MLflow, `src/promote.py` |
| Expériences | `c8bc740` | essais `ngram_max` 1, 2, 3 ; adoption de 3 |
| Promotion | `b02a11f` | alias `champion`, refus sous le seuil |
| Prédiction | `204f0f7` | `src/predict.py --registre` |
| Exécution sélective | `35811bf` | effet de `min_df` |
| Tests | `58d71be` | `tests/test_tp5.py`, validation de `ngram_max` |
| MLflow Projects | `f5f134f` | `MLproject`, `python_env.yaml` |

## 3. Les trois essais

Jeu de démonstration du projet : 290 avis générés, 192 après retrait des vides et des doublons,
découpés en 153 avis d'entraînement et 39 de test (`test_size: 0.2`, stratifié, graine 42).
Les autres paramètres sont fixes : `min_df: 2`, `seed: 42`.

| n-gramme (`ngram_max`) | F1 macro (test) | Run MLflow | Lancement |
|---|---|---|---|
| 1 | 0,7692 | `c2567f783e00403f9532c4ef14f33026` | `dvc exp run --set-param train.ngram_max=1` |
| 2 | 0,7947 | `593df879211b4367ba97161aa4b49439` | `dvc repro` (configuration initiale) |
| 3 | **0,8718** | `b7a357005f7b42a995341b9db22344ec` | `dvc exp run --set-param train.ngram_max=3` |

La configuration `ngram_max: 3` a été adoptée dans `params.yaml` (commit `c8bc740`).
Captures : `etape5-1-exp-show`, `etape5-2-adoption-ngram3`.

Autres runs du même modèle :

| Essai | F1 macro | Run MLflow |
|---|---|---|
| `min_df: 3` (étape 8, seule l'étape `train` est rejouée) | 0,8205 | `2d619ec2d7554e7b8a9a3e56cd4607f2` |
| `mlflow run . -e train -P ngram_max=3` (étape 10) | 0,8718 | `fea675fe71414440b0c7a8c24c315b85` |

**Version servie :** `sentiment` version 1, alias `champion`, run `b7a357005f7b42a995341b9db22344ec`.

## 4. Réponses aux questions

### Pourquoi un vocabulaire plus long ne gagne pas toujours ?

Dans l'énoncé, `n = 1` donne le meilleur score sur le jeu de démonstration fourni avec le TP.
Dans ce projet, c'est l'inverse : `n = 3` gagne. Les deux résultats s'expliquent de la même façon.

- **Plus de n-grammes, c'est plus de dimensions pour peu d'exemples.** Avec 153 avis d'entraînement,
  la plupart des trigrammes n'apparaissent que quelques fois. Le modèle risque d'apprendre ces
  combinaisons rares par cœur (sur-apprentissage), au lieu de règles qui se généralisent.
- **`min_df: 2` limite cet effet** en retirant les termes vus dans un seul avis, mais ne le supprime pas.
- **Tout dépend de la structure du texte.** Les avis du projet sont mitigés à dessein : le sentiment
  qui compte est celui qui conclut la phrase (« au début … mais … »). Les bigrammes et trigrammes
  capturent ces enchaînements (« mais se casse », « pas du tout »), ce qu'un sac de mots seuls ne
  voit pas. Ici, le contexte apporte plus que le bruit qu'il ajoute. Avec les phrases du kit,
  courtes et formées de mots positifs ou négatifs isolés, les mots seuls suffisaient.
- **Le jeu de test est petit (39 avis).** Un avis de plus ou de moins bien classé déplace le F1
  d'environ 2,5 points. L'écart entre deux essais doit être confirmé par une validation croisée
  avant de conclure, et le choix final devrait se faire sur un jeu de validation distinct du test.

### Différence de rôle entre `dvc.yaml` et `MLproject`

| | `dvc.yaml` | `MLproject` |
|---|---|---|
| Décrit | tout le pipeline : étapes, dépendances, sorties, métriques | un ou plusieurs points d'entrée et leur environnement |
| Données | versionnées par hash, mises en cache, poussées sur un remote | non gérées : chemins passés en paramètre |
| Ré-exécution | sélective : `dvc repro` ne relance que les étapes dont une dépendance a changé | complète : `mlflow run` relance toujours la commande |
| Résultat | `dvc.lock` fige l'état exact (hash des entrées et sorties) | un run MLflow avec paramètres et métriques |

`MLproject` ne peut pas remplacer `dvc.yaml` pour reproduire le pipeline complet. Il ne connaît
ni l'étape `prepare`, ni le lien entre `data/prepared/` et `train`, ni les hash des données.
`mlflow run . -e train` suppose que `data/prepared/` existe déjà : il faut lancer `dvc repro` avant.
Il ne sait pas non plus dire ce qui est à jour : il ré-entraîne même quand rien n'a changé.
Les deux outils sont complémentaires : DVC reproduit les données et le pipeline,
MLflow trace et compare les runs, puis gère les versions du modèle.

## 5. Tests

Le fichier `tests/test_tp5.py` contient 12 tests. Ils couvrent le nettoyage et le découpage
stratifié, le run MLflow (statut, paramètres, métrique, modèle rechargeable) et l'effet de
`ngram_max` sur le vocabulaire. Ils vérifient aussi la promotion acceptée et refusée, la
prédiction depuis le registre et la cohérence entre `dvc.yaml` et `params.yaml`.
Chaque test qui touche MLflow utilise une base SQLite temporaire : le registre du projet n'est
jamais modifié par les tests.

**Exercice `ngram_max < 1`.** `TfidfVectorizer(ngram_range=(1, 0))` est accepté sans erreur
(capture `etape9-1-exercice-ngram`). `construire_pipeline` lève maintenant
`ValueError: ngram_max doit être >= 1`, et le test `test_ngram_max_inferieur_a_1_refuse` le vérifie
pour 0 et -1.

Sortie de `pytest -q` (suite complète du dépôt, TP1 à TP6 compris) :

```text
...........................................................................x.......................... [ 70%]
..........................................                                                             [100%]
========================================== short test summary info ==========================================
SKIPPED [1] tests\test_paquet.py:17: paquet non installé : python scripts/verifier_livrable.py
XFAIL tests/test_jeu_or.py::test_pas_d_erreur_franche[ligne-13] - sac de mots : « pas du tout » n'inverse rien et « conforme » pèse positif
143 passed, 1 skipped, 1 xfailed in 43.06s
```

Le test ignoré demande la roue installée (TP6). Le `xfail` est une limite connue du modèle sac de mots,
documentée au TP4.

## 6. Justification du seuil `min_f1`

`promote.min_f1` vaut **0,85** et non 0,80 comme dans le kit :

1. **Cohérence avec la porte de qualité existante.** `tests/test_model.py` refuse déjà tout modèle
   dont le F1 macro est sous 0,85, et `models/metrics.json` porte `seuil_f1: 0.85`. Un modèle
   promu dans le registre doit passer la même barre que celui que la CI accepte.
2. **Les modèles écartés sont bien ceux qu'on veut écarter.** Avec ce seuil, `ngram_max` 1 (0,77)
   et 2 (0,79), ainsi que `min_df: 3` (0,82), ne seraient pas promus. Seule la configuration retenue
   (0,87) passe.
3. **Une marge mesurée.** 0,87 − 0,85 = 2 points, soit moins d'un avis du jeu de test.
   Le seuil reste un minimum : il ne garantit pas qu'un modèle soit meilleur que le champion actuel.
   Une amélioration serait de comparer aussi au F1 de la version `champion` avant de déplacer l'alias.

Le refus a été vérifié : avec `min_f1: 0.90`, `promote.py` affiche
`Refusé : F1 0.8718 < seuil 0.9` et se termine avec le code 1 (capture `etape6-3-promotion-refusee`).

## 7. Incompatibilités rencontrées et configurations ajoutées

| Problème | Cause | Solution retenue |
|---|---|---|
| Le kit demande MLflow 3.x, le projet utilise MLflow 2.17 | l'API, la CI et le paquet sont figés sur `mlflow==2.17.*` | rester en 2.17 ; `log_model(modele, artifact_path="model")` au lieu de `name="model"` (argument de MLflow 3) |
| `dvc` 3.55 ne fonctionne pas avec toutes les versions de `dulwich` | dépendance transitive (accès Git de DVC) non bornée | `dulwich==1.1.*` fixé dans `requirements.txt` (commit `83321ac`) |
| Format des données différent | le projet utilise `review,label` et `positive/negative` ; le kit, `text,label` et `positif/neutre/negatif` | `prepare.py` et `train.py` écrits pour le format du projet : le modèle reste compatible avec l'API |
| Les fichiers `.dvc` seraient ignorés par Git | `.gitignore` exclut `data/*` et `models/*` | ajout de `!data/.gitignore`, `!data/*.dvc`, `!models/.gitignore` et `data/prepared/` |
| `/tmp/dvc-remote` n'existe pas sous Windows | chemin Unix | remote local `C:\dvc-remote` |
| `echo $?` et `export` ne marchent pas dans PowerShell | syntaxe bash | `$LASTEXITCODE` et `$env:MLFLOW_TRACKING_URI = "sqlite:///mlflow.db"` |
| `python_env.yaml` du kit demande Python 3.13 | le projet tourne sous Python 3.11.9 | `python: "3.11"` et versions alignées sur `requirements.txt` |
| Valeurs de F1 différentes de l'énoncé | jeu de données et `test_size` du projet (0,2 au lieu de 0,25) | valeurs mesurées reportées dans ce rapport |
| `mlflow run` réécrit `models/sentiment.joblib` | même sortie que l'étape `train` ; le pickle n'est pas identique octet pour octet | `dvc checkout --force models/sentiment.joblib` pour revenir à la version de `dvc.lock` |
| La CI n'a pas `data/prepared/` | dossier produit par DVC, hors Git | la CI lance `make_demo.py`, `prepare.py`, puis `train.py` avant les tests |

## 8. Commandes de reproduction

```powershell
.\.venv\Scripts\activate
$env:MLFLOW_TRACKING_URI = "sqlite:///mlflow.db"
dvc pull                      # récupère les données depuis le remote
dvc repro                     # prepare puis train
python src\promote.py         # promotion si F1 >= promote.min_f1
python src\predict.py --registre "Livraison rapide, produit conforme, très satisfait"
mlflow ui --backend-store-uri sqlite:///mlflow.db
python -m pytest -q
```
