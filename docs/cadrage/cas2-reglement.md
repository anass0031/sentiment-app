
# Fiche de cadrage : Questions sur le règlement intérieur

> Remplir chaque rubrique en une à trois phrases. Les rubriques marquées (obligatoire) sont vérifiées par `pytest`.

## Besoin en une phrase (obligatoire)

Permettre aux utilisateurs de poser des questions sur le règlement intérieur et d’obtenir des réponses fondées sur les passages pertinents du document officiel.

## Utilisateur final (obligatoire)

Les étudiants, les enseignants et le personnel administratif peuvent consulter l’assistant pour comprendre les règles de fonctionnement de l’établissement sans devoir parcourir manuellement tout le règlement.

## Approche retenue (obligatoire)

Cocher une seule case :

- [ ] Règles métier
- [ ] Machine learning
- [x] RAG
- [ ] Modèle génératif seul

## Justification (obligatoire, citer au moins deux critères de la grille : (a) données étiquetées, (b) vérifiabilité, (c) coût par requête, (d) conséquence d'une erreur)

Le RAG permet de retrouver les passages utiles du règlement puis de formuler une réponse à partir de ces sources, sans exiger un jeu de questions-réponses entièrement étiqueté. La vérifiabilité est essentielle : l’utilisateur doit pouvoir consulter le passage cité ; en cas de règle ambiguë ou absente, l’assistant doit le signaler plutôt que d’inventer une réponse.

Critères explicitement considérés : (a) données étiquetées ; (b) vérifiabilité ; (c) coût par requête ; (d) conséquence d'une erreur.

## Données nécessaires et leur origine (obligatoire)

La source principale est la version officielle et à jour du règlement intérieur, fournie ou validée par l’établissement. Le document est découpé en passages indexés pour la recherche ; sa date et sa version doivent être conservées afin d’éviter de répondre à partir d’un texte obsolète.

## Métrique de succès et seuil d'acceptation (obligatoire)

Sur un ensemble de questions de test validées par une personne connaissant le règlement, viser au moins 90 % de réponses jugées correctes et correctement appuyées par un passage source. Toute réponse sans source pertinente doit déclencher une abstention ou une demande de clarification plutôt qu’une réponse spéculative.

## Conséquence d'une erreur et validation humaine prévue (obligatoire)

Une réponse erronée peut conduire un utilisateur à mal comprendre ses droits ou ses obligations. Les réponses doivent afficher les références aux passages utilisés et les situations sensibles ou contestées doivent être confirmées auprès du service administratif compétent.

## Risques éthiques ou de confidentialité (obligatoire)

Les questions peuvent contenir des informations personnelles ; il faut éviter de collecter des données non nécessaires et limiter leur conservation. Le système doit rester neutre, protéger les échanges et distinguer clairement le texte officiel de toute explication générée.

## Approche écartée et pourquoi (facultatif)

Un modèle génératif seul est écarté, car il peut produire des règles plausibles mais absentes du règlement. Les règles métier seules ne couvriraient pas facilement la diversité des formulations des questions ni la recherche dans un document long.
