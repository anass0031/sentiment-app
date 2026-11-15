# sentiment-app 1.0.0

Classe le sentiment d'un avis client rédigé en français : `positive` ou `negative`, avec une confiance entre 0 et 1.
Le modèle (TF-IDF puis régression logistique) est embarqué dans le paquet : rien d'autre à télécharger.

## Installation

```
pip install sentiment_app-1.0.0-py3-none-any.whl
```

Python 3.11 ou plus. La roue s'installe sous Windows, Linux et macOS.

## Utilisation

En ligne de commande :

```
sentiment "Livraison rapide, produit conforme, très satisfait"
positive (confiance 78%)

sentiment --json "Produit cassé et service injoignable, à fuir"
{"label": "negative", "score": 0.7465}
```

Un texte vide renvoie le code de sortie 2.

En Python :

```python
from sentiment_app import predict

predict("Colis abîmé, je suis déçu")   # {'label': ..., 'score': ...}
```

Les commandes du TP6 restent disponibles : `sentiment predict`, `sentiment serve` (l'API) et `sentiment ui` (l'interface).

## Limites

- Modèle « sac de mots » : la négation (« pas du tout conforme ») et l'ironie (« bravo, colis en morceaux ») sont mal comprises.
- Vocabulaire limité (environ 300 termes) : un mot inconnu est ignoré, et le verdict repose sur le reste du texte.
- F1 macro de 0,879 sur le jeu de démonstration : le modèle commet des erreurs franches. L'API, elle, s'abstient sous une confiance de 0,60. `predict()` ne s'abstient pas.
- Le modèle ne se relit qu'avec scikit-learn 1.5.