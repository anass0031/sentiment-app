# Semaine 3 : l'API, notes du binôme

## 1. Pourquoi l'API refuse-t-elle de démarrer sans `models/sentiment.joblib`, plutôt que de démarrer et de répondre 503 ?

Lors de notre test, nous avons renommé temporairement `sentiment.joblib` en `sentiment.bak`, puis nous avons lancé l'API. Le démarrage a échoué avec une `FileNotFoundError`, suivie du message `Application startup failed`. Ce comportement est préférable car le modèle est indispensable au fonctionnement de l'application : démarrer sans lui donnerait l'impression que le service est opérationnel alors qu'il ne peut effectuer aucune prédiction. Le refus de démarrer permet donc de détecter immédiatement le problème.

## 2. Un texte vide est refusé deux fois : par Pydantic, puis par `predict()`. Est-ce redondant ?

Ce n'est pas une redondance inutile, mais une double protection. Pydantic vérifie les données reçues par l'API et renvoie une erreur HTTP 422 lorsque le texte est vide ou invalide. De son côté, `predict()` protège également la logique de prédiction si elle est appelée directement depuis un autre programme, sans passer par l'API. Cette séparation permet de garantir la validation des entrées à la fois au niveau de l'API et au niveau de la fonction métier.
