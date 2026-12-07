# TP7 : prérequis à préparer une semaine avant

Module « Développement et déploiement d'applications intelligentes » · Chapitre 4 : RAG et intégration des modèles génératifs

À faire **avant la séance**. Comptez une heure, dont l'essentiel en téléchargements (environ 4 Go). Faites-le **chez vous** si le réseau de l'établissement filtre les téléchargements. Si une étape échoue, prévenez l'enseignant dès maintenant : le jour du TP, il n'y aura pas le temps de dépanner une installation.

Toutes les commandes sont données pour **PowerShell** sous Windows. Ouvrez PowerShell normalement (pas en administrateur) et placez-vous dans votre dépôt, pas dans `C:\WINDOWS\system32` :

```powershell
cd C:\IA-DEV\sentiment-app          # adaptez le chemin
```

Les marques *non vérifié* signalent une étape que l'auteur n'a pas pu exécuter dans son environnement de préparation (Linux, sans Ollama) : signalez toute différence.

## 1. Ce dont vous avez besoin

| Élément | Minimum conseillé |
|---|---|
| Système | Windows 10/11 64 bits, macOS 12 ou plus, ou Linux |
| Mémoire | 8 Go de RAM (16 Go confortables). Avec 8 Go, fermez le navigateur pendant les générations |
| Disque | 6 Go libres : modèle de langage 1,9 Go, bibliothèques Python 1,4 Go, modèle d'embedding 0,2 Go, Ollama, index |
| Processeur | Aucun GPU requis. Un GPU accélère la génération mais n'est pas utilisé dans les consignes |
| Python | 3.11, 3.12 ou 3.13 (3.13 vérifié), dans l'environnement virtuel du dépôt |
| Réseau | Accès à `ollama.com`, `pypi.org`, `download.pytorch.org`, `huggingface.co` (une seule fois, pour les téléchargements) |
| Dépôt | `sentiment-app` à l'état de fin de TP6 |

**Après les téléchargements, le TP fonctionne sans réseau.** Aucune clé d'API ni compte payant n'est nécessaire.

## 2. Installer Ollama

Ollama est le moteur qui exécute le modèle de langage sur votre machine et l'expose sur `http://localhost:11434`.

**Windows** (*non vérifié*) : téléchargez l'installeur `OllamaSetup.exe` sur le site officiel d'Ollama, lancez-le. Ollama démarre en arrière-plan (icône dans la zone de notification) et redémarre avec Windows. **Fermez puis rouvrez votre terminal** pour que la commande `ollama` soit reconnue.

**macOS** (*non vérifié*) : téléchargez l'application sur le site officiel, glissez-la dans Applications, lancez-la une fois.

**Linux** (*non vérifié*) : le site officiel fournit un script d'installation à exécuter avec les droits administrateur. Lisez-le avant de l'exécuter (c'est une bonne habitude pour tout script téléchargé), ou installez le paquet de votre distribution s'il existe. Le service démarre automatiquement ; sinon : `ollama serve`.

Vérification, dans un terminal (PowerShell sous Windows) :

```powershell
ollama --version
curl.exe http://localhost:11434/v1/models
```

**Sorties attendues** : un numéro de version, puis une réponse JSON du type `{"object":"list","data":[]}` (liste vide tant qu'aucun modèle n'est téléchargé). Écrivez bien `curl.exe` : sous PowerShell, `curl` seul est un alias d'une autre commande et les exemples bash du web (lignes terminées par `\`) échouent avec « Impossible de trouver un paramètre positionnel ». Équivalent natif : `Invoke-RestMethod http://localhost:11434/v1/models`. Sous Linux et macOS, `curl` sans `.exe`.

Si `curl.exe` répond `Failed to connect`, Ollama n'est pas lancé : sous Windows, relancez l'application depuis le menu Démarrer ; ailleurs, `ollama serve` dans un terminal séparé.

## 3. Télécharger le modèle de langage

```powershell
ollama pull qwen2.5:3b
ollama run qwen2.5:3b "Réponds en une phrase : qu'est-ce qu'une API ?"
ollama list
```

| Commande | Rôle |
|---|---|
| `ollama pull qwen2.5:3b` | Télécharge le modèle (environ 1,9 Go). Reprend là où il s'est arrêté si la connexion coupe. |
| `ollama run qwen2.5:3b "..."` | Charge le modèle en mémoire et génère une réponse. **Le premier appel est lent** (chargement), les suivants beaucoup moins. |
| `ollama list` | Liste les modèles présents et leur taille. |

**Sortie relevée sous Windows PowerShell** pour la deuxième commande :

```
Une API (Application Programming Interface) est un ensemble de règles et de protocoles permettant aux applications de s'interconnecter et de partager des données.
```

**Machine à 8 Go de RAM ou moins, ou message `model requires more system memory`** : utilisez le modèle de repli, deux fois plus rapide mais moins bon en français.

```powershell
ollama pull llama3.2:1b
```

| Modèle | Téléchargement | Mémoire nécessaire | Usage dans le TP |
|---|---|---|---|
| `qwen2.5:3b` | environ 1,9 Go | environ 4 Go libres | modèle de référence |
| `llama3.2:1b` | environ 1,3 Go | environ 2 Go libres | repli si la machine est juste |

Le jour du TP, le repli se choisit par une ligne dans `.env` (`LLM_MODEL=llama3.2:1b`), sans toucher au code.

## 4. Installer les bibliothèques Python

Dans le dossier `sentiment-app`, environnement virtuel **activé** :

```powershell
.venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-rag.txt
```

Si `Activate.ps1` est refusé (« l'exécution de scripts est désactivée sur ce système »), autorisez les scripts locaux une fois, puis recommencez :

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Variante bash : `source .venv/bin/activate`. Le fichier `requirements-rag.txt` est fourni à côté de ce document ; copiez-le à la racine du dépôt (le kit du TP7 le déposera aussi).

| Commande | Rôle |
|---|---|
| `pip install torch --index-url .../whl/cpu` | Installe PyTorch **en version processeur**, dont `sentence-transformers` a besoin. Sous Linux, la version par défaut tire les bibliothèques NVIDIA (plusieurs Go) inutiles ici. À faire **avant** la ligne suivante, sinon pip choisit lui-même la version par défaut. |
| `pip install -r requirements-rag.txt` | `openai` (client, utilisé aussi avec Ollama), `python-dotenv`, `pydantic` 2, `sentence-transformers`, `chromadb`, `httpx`. |

**Mesuré** (Linux, Python 3.13) : 18 s pour PyTorch, 18 s pour le reste, environnement de 1,4 Go au total. Sur un réseau d'établissement, comptez plusieurs minutes.

## 5. Télécharger le modèle d'embedding

```powershell
python -c "from sentence_transformers import SentenceTransformer as S; m = S('ibm-granite/granite-embedding-107m-multilingual'); print('dimension', m.encode(['test']).shape[1])"
```

**Sortie attendue** : `dimension 384`, précédée de messages de téléchargement (214 Mo) et d'un avertissement `This model was loaded in torch.bfloat16` **sans gravité** : le code du cours convertit le modèle en `float32`.

Le modèle est rangé dans le cache de Hugging Face (`%USERPROFILE%\.cache\huggingface` sous Windows, `~/.cache/huggingface` ailleurs). Ensuite, plus aucun accès réseau n'est nécessaire.

Le cours explique, avec des mesures, pourquoi ce modèle plutôt qu'un autre (support du chapitre 4, section 3.6).

## 6. Vérification automatique : contrôle T0

Copiez `verif_tp7.py` (fourni à côté de ce document) à la racine du dépôt, puis :

```powershell
python verif_tp7.py
```

**Sortie attendue** (les numéros de version et les durées varient) :

```
== Prérequis du TP7 ==
  [OK       ] P1  Python 3.12.x (3.11 ou plus requis)
  [OK       ] P2  openai ... | python-dotenv ... | pydantic 2.x | sentence-transformers ... | chromadb ... | torch ...+cpu
  [OK       ] P3  serveur joignable sur http://localhost:11434/v1 (1 modèle(s))
  [OK       ] P4  modèle qwen2.5:3b présent
  [OK       ] P5  génération JSON valide en 8.4 s (le premier appel charge le modèle)
  [OK       ] P6  embeddings granite-embedding-107m-multilingual : dimension 384, 2.8 s, proche 0.69 > loin 0.49
  [OK       ] P7  ... Go libres sur le disque du dépôt

Résultat : 7/7 vérifications réussies, 0 attention, 0 échec(s)
```

| Vérification | Ce qu'elle contrôle | Si elle échoue |
|---|---|---|
| P1 | Version de Python | Recréez l'environnement virtuel avec Python 3.11 ou plus |
| P2 | Bibliothèques importables, Pydantic en version 2 | Section 4 |
| P3 | Ollama répond sur `localhost:11434` | Section 2 : Ollama installé et lancé ? |
| P4 | Le modèle de langage est téléchargé | Section 3. ATTENTION si seul le repli est présent : c'est acceptable |
| P5 | Une vraie génération au format JSON | Mémoire insuffisante : passez au repli (section 3) |
| P6 | Le modèle d'embedding se charge **sans réseau** | Section 5 |
| P7 | Place libre sur le disque | Libérez de la place |

Le script n'écrit rien et ne contacte que `localhost`. Il renvoie le code de sortie 1 en cas d'échec.

**Ce qui a été vérifié pour ce script** : exécuté avec Ollama absent (P3 à P5 en échec, message d'action affiché), contre un faux serveur local compatible OpenAI dans trois configurations (modèle de référence, repli seul, aucun des deux), et avec un modèle d'embedding absent du cache (P6 en échec). **Non vérifié** : contre un vrai Ollama, sous Windows.

### Tester l'API d'Ollama depuis PowerShell

Copiez aussi `outils_tp7.ps1` (fourni à côté de ce document) à la racine du dépôt. Il définit des fonctions qui gèrent correctement les accents sous Windows PowerShell 5.1 :

```powershell
. .\outils_tp7.ps1                 # un point, une espace, le chemin
Test-Ollama                         # liste les modèles
Ask-Llm "Qu'est-ce qu'une API ?"    # réponse, tokens, durée
```

**Sortie attendue** : `Fonctions du TP7 chargees : ...`, la liste des modèles, puis une fiche `Reponse`, `Entree`, `Sortie`, `Secondes`. *Non vérifié* : ce script n'a pas pu être exécuté par l'auteur.

## 7. Variante Google Colab (*non vérifié*)

Si votre machine ne convient pas, un notebook `TP7-colab.ipynb` est fourni avec l'énoncé (J-2). Il installe Ollama dans la machine virtuelle de Colab, le lance en arrière-plan et télécharge les modèles. Il n'y a rien à préparer à J-7, sauf un compte Google.

Deux limites à connaître :

- la machine virtuelle est effacée à chaque fin de session : les téléchargements sont à refaire (environ 5 minutes) ;
- sur Colab, « local » signifie la machine de Google, pas la vôtre. C'est acceptable pour les énoncés du cours ; ce ne le serait pas pour des données personnelles. Le chapitre 4 (section 5.5) en fait une question.

## 8. Vérifier votre dépôt

```powershell
pytest -q
git status
```

Attendu : la suite du TP6 est verte (`25 passed` avec le paquet TP6) et `git status` ne montre ni `.env` ni `models/*.joblib`. Le TP7 n'a pas besoin de Docker, sauf pour l'extension facultative.

## 9. Lecture avant la séance

Support du chapitre 4, sections 0 à 2 : appeler un modèle, sortie JSON validée. Les sections 3 à 5 seront présentées le jour du TP.

## 10. Liste de contrôle

- [ ] `ollama --version` répond, `curl.exe http://localhost:11434/v1/models` renvoie du JSON
- [ ] `ollama list` montre `qwen2.5:3b` (ou `llama3.2:1b` si la machine est juste)
- [ ] `ollama run qwen2.5:3b "..."` génère une réponse
- [ ] PyTorch CPU puis `requirements-rag.txt` installés dans l'environnement du dépôt
- [ ] Le modèle d'embedding est téléchargé (`dimension 384`)
- [ ] `python verif_tp7.py` : aucun ÉCHEC
- [ ] `. .\outils_tp7.ps1` puis `Ask-Llm "Bonjour"` répond
- [ ] `pytest -q` vert sur le dépôt de fin de TP6

## 11. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| « Impossible de trouver un paramètre positionnel acceptant l'argument \ » | Commande bash collée dans PowerShell | `curl.exe` ou `Invoke-RestMethod`, sur une ligne, ou accent grave en fin de ligne |
| « l'exécution de scripts est désactivée » | Politique d'exécution de Windows | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Accents remplacés par `Ã©` dans les réponses | Windows PowerShell 5.1 lit le JSON en ISO-8859-1 | Utiliser les fonctions de `outils_tp7.ps1` |
| Fichiers introuvables, `Accès refusé` | Terminal ouvert dans `C:\WINDOWS\system32` | `cd` vers le dépôt |
| `ollama` : commande introuvable | Terminal ouvert avant l'installation | Fermez et rouvrez le terminal |
| P3 : `serveur injoignable` | Ollama arrêté | Windows : relancez l'application ; ailleurs : `ollama serve` |
| `model requires more system memory` | Moins de 4 Go libres pour `qwen2.5:3b` | Fermez des applications, ou `ollama pull llama3.2:1b` |
| `pip install torch` télécharge plusieurs Go | L'index CPU a été oublié (Linux) | `pip uninstall torch`, puis la commande de la section 4 |
| `SSL: CERTIFICATE_VERIFY_FAILED` ou délai dépassé pendant un téléchargement | Réseau d'établissement avec proxy ou inspection TLS | Faites les téléchargements chez vous, ou demandez les paramètres du proxy à l'enseignant |
| P6 : `absent du disque` alors que le téléchargement a réussi | Téléchargement fait dans un autre environnement, ou variable `HF_HOME` différente | Relancez la commande de la section 5 dans l'environnement du dépôt |
| Avertissement `loaded in torch.bfloat16` | Format de publication du modèle | Sans gravité : le code du cours appelle `.float()` |
| P5 très lent (plus de 60 s) | Premier chargement, ou machine chargée | Relancez `verif_tp7.py` : le modèle reste en mémoire 5 minutes |
| Le port 11434 est occupé | Une autre instance d'Ollama tourne déjà | Normal si P3 est OK ; sinon arrêtez l'autre instance |
