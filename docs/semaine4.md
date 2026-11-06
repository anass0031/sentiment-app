# Semaine 4 : tests approfondis et qualité, notes du binôme

> Une à deux pages. Uniquement des chiffres issus de VOS exécutions.

## 1. Couverture

- Avant (étape A) : **91 %** (`api/main.py` à 86 %, `model.py` et `schemas.py` à 100 %). Lignes jamais exécutées : 49, 77 à 79, 85 à 87 de `api/main.py`.
- Pour chacune, le comportement qu'aucun test ne vérifiait :
  - ligne 49 : la réponse **503** quand le modèle n'est pas chargé ; aucun test ne retirait le modèle d'une API démarrée ;
  - lignes 77 à 79 : la réponse **500** quand le modèle plante ; aucun test ne simulait une panne, donc personne n'avait vu qu'une panne `ValueError` sortait en 422 avant d'atteindre cette branche ;
  - lignes 85 à 87 : le lancement direct (`python api/main.py`), qui n'est pas une réponse de l'API.
- Après (étape D) : **97,78 %** (seuil de la CI : 95 %). Seules les lignes 85 à 87 restent non exécutées. Nous ne les avons pas exclues de la mesure : elles ne font que lancer uvicorn, ce que l'on vérifie à la main avec `uvicorn api.main:app`, et un `# pragma: no cover` n'apporterait qu'un chiffre plus flatteur.

## 2. Défauts trouvés

| Symptôme | Test qui l'a révélé | Correction |
| --- | --- | --- |
| `{"text": "   "}` reçoit 422, mais `detail` est une chaîne (`"texte vide"`) au lieu de la liste standard : deux formes pour un même refus | `test_frontieres_du_contrat[texte-espaces]` | `field_validator` dans `PredictRequest` : le schéma refuse lui-même les textes de blancs |
| Hypothesis trouve le contre-exemple minimal `texte='\x85'` : le schéma l'accepte (1 caractère), `predict()` le refuse, car `str.strip()` le retire | `test_tout_texte_de_blancs_est_refuse` | Même validateur, avec la règle exacte de `predict()` : `not valeur.strip()` |
| Des mots inventés (`xqzvb wlkptr grombu`) reçoivent un verdict forcé : NEGATIVE à 0,5162, le vecteur TF-IDF est nul et seule l'ordonnée à l'origine parle | Essai dans `/docs`, puis `courbe_seuil.py` | `SEUIL_ABSTENTION = 0.60` dans `api/model.py` : sous le seuil, l'étiquette devient INDETERMINE (même texte : INDETERMINE, 0,5162) |
| Une panne interne `ValueError("bug interne")` répond **422**, avec le message interne renvoyé au client | `test_panne_du_modele_repond_500[ValueError]` (1 failed avant correction) | Suppression de la conversion `ValueError` → 422 dans `main.py` : toute panne répond 500, `raise ... from None`, message générique |
| L'étiquette passe par `.upper()` sans contrôle : un modèle aux étiquettes inattendues renverrait n'importe quoi, et mypy ne voyait rien (`predict()` renvoyait un `dict`, donc des `Any`) | `test_refus_des_etiquettes_inconnues` | `TypedDict` et `Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]`, correspondance explicite `CORRESPONDANCE`, vérifiée au démarrage |

Résultat final : `python -m pytest -q` donne **82 passed, 3 xfailed** ; `test_limites.py` donne 10 passed trois fois de suite.

## 3. Seuil d'abstention

- Trois points de la courbe (`python src/courbe_seuil.py`, 58 avis de test) :

  | seuil | répond à | exactitude | erreurs | vers un humain |
  | --- | --- | --- | --- | --- |
  | 0,50 | 58 (100 %) | 0,879 | 7 | 0 |
  | 0,60 | 42 (72 %) | 0,952 | 2 | 16 |
  | 0,70 | 37 (64 %) | 1,000 | 0 | 21 |

- Seuil retenu : **0,60** ; part des avis envoyés à un humain : **16 sur 58, soit 28 %**.
- Justification : passer de 0,50 à 0,60 fait tomber les erreurs de 7 à 2 et l'exactitude de 0,879 à 0,952, au prix de 16 avis à relire. Monter à 0,70 supprime les deux dernières erreurs, mais envoie 5 avis de plus à un humain (36 %), soit plus d'un avis sur trois : le service client perdrait l'essentiel du gain d'automatisation. Au-delà de 0,80, l'API ne répond plus qu'à 22 % des avis.

## 4. Jeu d'or

- Bilan (`python src/bilan_jeu_or.py`, 20 avis dont 10 difficiles) : justes **7**, abstentions **10**, erreurs franches déclarées **3**.
- Ce que ces chiffres disent du modèle :
  - Sur les 10 avis simples, aucune erreur franche : 6 justes, 4 abstentions. Le modèle reste prudent dès qu'il sort du vocabulaire du jeu de démonstration (316 termes) : « carton éventré » ou « remboursement » le laissent entre 0,55 et 0,57.
  - Les 3 avis d'un autre domaine (film, restaurant, hôtel) sont tous en abstention, entre 0,51 et 0,59 : l'abstention joue son rôle, le modèle ne devine pas hors de son domaine.
  - Les 3 erreurs franches sont toutes des cas que le sac de mots ne peut pas voir : la négation « Pas du tout conforme » (POSITIVE, 0,68) et deux ironies, « Super, … merci beaucoup » (0,65) et « Bravo pour l'emballage » (0,62). Leur confiance dépasse le seuil : l'abstention ne protège pas contre une erreur sûre d'elle. Nous les gardons dans le jeu, déclarées dans `erreur_connue` ; avec `strict=True`, le test signalera le jour où un meilleur modèle (embeddings, semaine 9) les corrigera.
  - Un avis mitigé est juste (« … mais le produit fonctionne parfaitement », 0,64), l'autre est en abstention (« … sauf qu'il est tombé en panne », 0,59) : comme au TP2, les connecteurs de retournement restent la faiblesse du modèle.

## 5. Outils statiques

- Remarques au départ : ruff **11** (B904 ×2 dans `main.py` ; I001 et F401 dans `model.py` ; F401 et B905 ×2 dans `evaluate.py` ; I001 dans `test_api.py` ; E741 ×3 dans `test_cadrage.py` et `test_environment.py`), mypy **0** (`Success: no issues found in 4 source files`).
- Parmi les 5 défauts de la partie 2, ruff et mypy n'en ont signalé **aucun**. Le B904 visait bien la ligne du 422 (`raise HTTPException(status_code=422, detail=str(e))`), mais pour une raison de forme (`raise ... from`) : appliquer sa correction aurait laissé le défaut en place. mypy est resté muet tant que `predict()` renvoyait un `dict` ; il n'a commencé à voir les étiquettes qu'après l'ajout du `TypedDict` et du `Literal`.
- Conclusion : les outils statiques vérifient la forme du code et la cohérence des types qu'on leur déclare ; ils ne savent pas ce que l'API promet. Les défauts de comportement (forme d'un refus, verdict forcé, panne déguisée en 422) n'ont été trouvés que par des tests écrits depuis le contrat. Les deux se complètent : le crochet pre-commit et la CI empêchent les régressions de forme, les tests empêchent les régressions de comportement.
