# Semaine 5 : l'interface, notes du binôme

> Trois questions, quelques phrases chacune. Répondez avec ce que vous avez observé.

## 1. Pourquoi l'interface n'importe-t-elle jamais `predict()` ni le fichier `.joblib` ?

Parce que la page n'est qu'un client de l'API, comme le seront les agents du TP10. Le journal d'uvicorn le montre : chaque clic sur « Analyser » produit un `GET /health` puis un `POST /predict`, et rien d'autre. La page ne touche jamais au modèle. Tout ce qu'elle sait de l'API tient dans `ui/client.py`, qui parle HTTP à l'adresse `API_URL` et traduit chaque code en `Reponse`. Ainsi, une seule règle s'applique partout : le seuil d'abstention de 0,60 vit dans `api/model.py`, et la page affiche « Je ne sais pas » sans connaître ce seuil. Si l'interface chargeait le `.joblib` elle-même, il faudrait recopier ce seuil, la correspondance des étiquettes et les contrôles du contrat, et ces copies finiraient par diverger. Un modèle réentraîné ou un seuil modifié ne demandent aucun changement de l'interface ; une API déplacée ne change que `API_URL`. La page n'a pas non plus besoin de scikit-learn, et ses tests remplacent simplement `creer_session` par un `TestClient`.

## 2. Que montre l'interface quand le modèle hésite, et pourquoi est-ce mieux qu'un verdict forcé ?

Pour « xqzvb wlkptr grombu », l'API répond `INDETERMINE (0.52)` et la page affiche « Je ne sais pas : à faire vérifier par un humain », avec 52 %, et un encadré qui explique que la confiance est sous le seuil d'abstention. Au TP3, le même texte recevait NEGATIVE à 0,5162 : un verdict présenté comme une certitude, alors que le modèle ne reconnaissait aucun mot. L'abstention est honnête : l'agent du service client sait que cet avis lui revient, au lieu de classer un client comme mécontent sur un tirage à pile ou face. La confiance affichée lui permet aussi de doser son attention : « Pas déçu du tout, je recommande » sort POSITIVE à 62 %, juste au-dessus du seuil, alors que les avis évidents sortent entre 71 % et 80 %.

## 3. Que voit l'utilisateur quand l'API tombe ? Et le fichier `data/avis_exemple.csv` : combien d'avis partent vers un humain ?

Quand l'API est arrêtée (Ctrl+C dans son terminal), la page rechargée affiche en haut « API injoignable : lancez d'abord uvicorn api.main:app », au lieu d'une trace Python. `sante()` interroge `/health` à chaque réexécution, et le client transforme l'erreur de connexion (`httpx.TransportError`) en message. Les autres pannes ont aussi leur message : trois espaces donnent « Texte refusé : vide, fait d'espaces, ou de plus de 2000 caractères » (le journal montre `422 Unprocessable Entity`), et un modèle absent donnerait le message du 503. L'utilisateur sait toujours quoi faire, et la page n'interprète jamais un code HTTP elle-même.

Pour `data/avis_exemple.csv`, les 6 avis donnent le résumé `{'INDETERMINE': 1, 'NEGATIVE': 2, 'POSITIVE': 3}` : **1 avis sur 6 part vers un humain**, « xqzvb wlkptr grombu » (0,52). Les autres sont classés entre 0,62 et 0,80, et le tableau complété se télécharge en `resultats.csv`.
