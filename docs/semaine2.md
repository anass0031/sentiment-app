# Analyse des erreurs — TP2

Sur les 58 avis du jeu de test, le modèle a commis 7 erreurs : 2 avis négatifs ont été classés positifs et 5 avis positifs ont été classés négatifs, principalement sur des avis mitigés.  
Ces erreurs s'expliquent par la présence simultanée de mots positifs et négatifs dans un même avis : le modèle utilise une approche Bag of Words qui ne tient pas compte de l'ordre des mots ni du retournement introduit par des expressions comme « mais finalement » ou « sauf que ensuite ».  
Pour corriger cette limite, il serait intéressant d'utiliser des embeddings capables de mieux représenter le contexte et le sens des phrases, une approche qui sera étudiée en semaine 9.
