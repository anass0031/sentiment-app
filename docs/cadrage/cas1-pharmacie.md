
# Fiche de cadrage : Ordonnances incomplètes en pharmacie

> Remplir chaque rubrique en une à trois phrases. Les rubriques marquées (obligatoire) sont vérifiées par `pytest`.

## Besoin en une phrase (obligatoire)

Détecter les informations manquantes dans une ordonnance afin d’aider le pharmacien à repérer rapidement les éléments qui nécessitent une vérification avant le traitement de la demande.

## Utilisateur final (obligatoire)

Le pharmacien ou le préparateur en pharmacie utilise l’outil comme aide au contrôle administratif d’une ordonnance, sans remplacer son jugement professionnel ni la validation réglementaire.

## Approche retenue (obligatoire)

Cocher une seule case :

- [x] Règles métier
- [ ] Machine learning
- [ ] RAG
- [ ] Modèle génératif seul

## Justification (obligatoire, citer au moins deux critères de la grille : (a) données étiquetées, (b) vérifiabilité, (c) coût par requête, (d) conséquence d'une erreur)

Les champs obligatoires d’une ordonnance peuvent être contrôlés par des règles explicites et vérifiables, sans nécessiter un jeu de données étiquetées. Cette approche est peu coûteuse par requête et permet d’expliquer précisément chaque anomalie ; toutefois, toute décision liée à la délivrance d’un médicament reste sous la responsabilité du pharmacien en raison des conséquences possibles d’une erreur.

Critères explicitement considérés : (a) données étiquetées ; (b) vérifiabilité ; (c) coût par requête ; (d) conséquence d'une erreur.

## Données nécessaires et leur origine (obligatoire)

Les données nécessaires sont les champs présents sur une ordonnance (identité, date, prescripteur et informations de prescription pertinentes). Elles proviennent de documents de test anonymisés ou fictifs et des exigences de contrôle validées par le pharmacien ; aucune donnée réelle de patient ne doit être utilisée sans autorisation.

## Métrique de succès et seuil d'acceptation (obligatoire)

Sur un jeu de cas de test relu par un pharmacien, l’objectif est de détecter 100 % des champs manquants définis comme obligatoires, avec moins de 5 % de fausses alertes. Ces seuils sont des objectifs à confirmer lors de la validation du prototype.

## Conséquence d'une erreur et validation humaine prévue (obligatoire)

Une anomalie non détectée peut retarder le traitement ou contribuer à une erreur de prise en charge ; une alerte injustifiée peut également ralentir le travail. Le système signale les champs à vérifier, mais le pharmacien examine l’ordonnance et prend seul la décision finale.

## Risques éthiques ou de confidentialité (obligatoire)

Une ordonnance peut contenir des données personnelles et des données de santé sensibles. Il faut privilégier des données fictives ou anonymisées, limiter les accès, sécuriser le stockage et éviter toute conservation inutile des documents.

## Approche écartée et pourquoi (facultatif)

Le machine learning est écarté pour ce premier contrôle, car les champs obligatoires sont définissables par des règles explicites et leur vérification doit être directement explicable. Un modèle génératif seul serait moins prévisible pour un contrôle administratif strict.
