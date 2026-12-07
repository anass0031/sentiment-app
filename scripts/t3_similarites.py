"""T3 : embeddings et similarités cosinus. Modifiez la liste PHRASES pour vos essais."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.index import Embedder  # noqa: E402

# Phrases du kit : la matrice de référence a été retrouvée (0.61, 0.73, 0.41), voir le rapport.
# Mes phrases : deux reformulations (0, 1), deux phrases d'un autre sujet (2, 3), une hors sujet (4).
# Prédiction écrite avant l'exécution : la paire 0-1 sera la plus proche.
PHRASES = [
    "Le colis est arrivé cassé et le vendeur ne répond pas",
    "Produit abîmé à la livraison, service client injoignable",
    "Le modèle s'abstient quand sa confiance est sous le seuil",
    "En dessous de 0,60, l'API renvoie INDETERMINE",
    "Le match de football a été reporté à cause de la pluie",
]
emb = Embedder()
E = np.array(emb.encode(PHRASES))
print(f"{len(PHRASES)} phrases, vecteurs de dimension {E.shape[1]}, norme de la première : {np.linalg.norm(E[0]):.2f}\n")
np.set_printoptions(precision=2, suppress=True)
print(E @ E.T)
print()
for i, p in enumerate(PHRASES):
    print(f"  {i} : {p}")
