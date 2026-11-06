
# Fiche de cadrage : Priorisation des avis négatifs

> Remplir chaque rubrique en une à trois phrases. Les rubriques marquées (obligatoire) sont vérifiées par `pytest`.

## Besoin en une phrase (obligatoire)

Analyser les avis des utilisateurs afin d’identifier les avis négatifs et de les classer par priorité pour aider l’équipe concernée à traiter en premier les retours les plus importants.

## Utilisateur final (obligatoire)

L’équipe de support client ou le responsable qualité consulte les avis classés afin d’identifier les problèmes récurrents et de décider quels retours nécessitent une intervention humaine rapide.

## Approche retenue (obligatoire)

Cocher une seule case :

- [ ] Règles métier
- [x] Machine learning
- [ ] RAG
- [ ] Modèle génératif seul

## Justification (obligatoire, citer au moins deux critères de la grille : (a) données étiquetées, (b) vérifiabilité, (c) coût par requête, (d) conséquence d'une erreur)

Le machine learning est adapté à la classification de textes lorsque des avis historiques étiquetés (positifs, négatifs ou neutres) sont disponibles. Les performances peuvent être mesurées sur un jeu de test indépendant ; le coût de prédiction reste maîtrisable, mais une mauvaise priorisation peut retarder le traitement d’un problème client et impose donc une vérification humaine.

Critères explicitement considérés : (a) données étiquetées ; (b) vérifiabilité ; (c) coût par requête ; (d) conséquence d'une erreur.

## Données nécessaires et leur origine (obligatoire)

Les données nécessaires sont des avis clients textuels accompagnés d’une étiquette de sentiment et, si elles existent, d’une priorité attribuée par l’équipe. Elles proviennent d’un jeu de démonstration ou d’archives autorisées, après suppression ou anonymisation des identifiants et informations personnelles.

## Métrique de succès et seuil d'acceptation (obligatoire)

Évaluer le modèle avec le F1 macro et le rappel de la classe négative sur un jeu de test indépendant. Les objectifs initiaux sont un F1 macro d’au moins 0,80 et un rappel des avis négatifs d’au moins 0,90 ; ces seuils devront être confirmés selon la qualité et la représentativité des données disponibles.

## Conséquence d'une erreur et validation humaine prévue (obligatoire)

Un avis négatif classé à tort comme positif peut ne pas être traité assez rapidement, tandis qu’un avis non urgent classé prioritaire peut mobiliser inutilement l’équipe. Le classement sert uniquement à orienter le travail : un agent examine les avis prioritaires et conserve la décision finale.

## Risques éthiques ou de confidentialité (obligatoire)

Les avis peuvent contenir des noms, coordonnées ou informations sensibles ; ils doivent être anonymisés et accessibles uniquement aux personnes autorisées. Le modèle peut aussi reproduire des biais présents dans les données historiques, d’où la nécessité de contrôler régulièrement ses erreurs selon les catégories d’avis.

## Approche écartée et pourquoi (facultatif)

Les règles métier seules risquent de manquer les formulations variées, l’ironie et le contexte des avis. Un modèle génératif seul est écarté pour éviter des décisions difficiles à reproduire et à évaluer ; un classifieur supervisé offre des métriques de validation plus directes.
