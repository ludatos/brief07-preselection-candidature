# Brief 7 — Scénario B : présélection de candidatures et évaluation RH

Ce projet vise à préparer les données de recrutement, à les charger dans un data mart PostgreSQL et à auditer les écarts entre groupes. Ce guide couvre l'initialisation locale sous Windows avec PowerShell et la création du schéma. Le pipeline et l'audit restent à réaliser selon le [brief](./07_Brief_Data_Mart_Auditable_Autonomie.md).

## 1. Prérequis

- **[uv](https://docs.astral.sh/uv/)** pour installer Python 3.12 et gérer les dépendances.
- **Docker Desktop** démarré en mode conteneurs Linux, avec Docker Compose v2. PostgreSQL 16 et `psql` sont fournis par l'image Docker.

Si `uv` n'est pas installé, l'installer avec `winget install --id astral-sh.uv --exact`, puis rouvrir PowerShell. Depuis la racine du dépôt, vérifier les outils :

```powershell
uv --version
docker compose version
```

## 2. Créer l'environnement Python avec uv

Lors de la première configuration du projet, si `pyproject.toml` n'existe pas encore :

```powershell
uv python install 3.12
uv init --bare --python 3.12
uv python pin 3.12
uv add pandas scikit-learn missingno matplotlib pyarrow "SQLAlchemy>=2,<3" "psycopg[binary]>=3,<4" fairlearn jupyterlab shap
```

`uv add` déclare les dépendances dans `pyproject.toml`, crée `uv.lock` et installe les paquets dans `.venv`. Versionner `pyproject.toml`, `uv.lock` et `.python-version`, mais ignorer `.venv/` dans Git.

Sur un nouveau clone qui contient déjà ces fichiers, ne pas relancer `uv init` ni `uv add`. Installer les dépendances verrouillées et vérifier l'interpréteur :

```powershell
uv sync --locked
uv run --locked python --version
```

| Dépendances | Usage prévu |
| --- | --- |
| `pandas`, `scikit-learn` | Préparation des données, imputation et détection d'anomalies |
| `missingno`, `matplotlib` | Visualisation des données manquantes et des résultats |
| `pyarrow` | Écriture et lecture du format Parquet avec compression Snappy |
| `SQLAlchemy`, `psycopg` | Modélisation et connexion à PostgreSQL |
| `fairlearn`, `jupyterlab` | Audit d'équité et carnet d'analyse |
| `shap` | Explication des prédictions de la phase 5 |

## 3. Vérifier le fichier source

Le CSV [recruitment_data.csv](./data/recruitment_data.csv) est déjà présent. Il correspond au jeu de données [Predicting Hiring Decisions in Recruitment Data](https://www.kaggle.com/datasets/rabieelkharoua/predicting-hiring-decisions-in-recruitment-data). Conserver le fichier brut intact et écrire les résultats du pipeline dans des fichiers distincts.

```powershell
Get-Content -LiteralPath .\data\recruitment_data.csv -TotalCount 1
```

L'en-tête doit contenir 11 colonnes, de `Age` à `HiringDecision`, dont `Gender`. `HiringDecision` est la cible du scénario ; `Gender` est un attribut sensible à conserver pour les comparaisons d'équité. Ne pas publier les données ou leurs exports sans vérifier les conditions de diffusion.

## 4. Démarrer PostgreSQL avec Docker Compose

Copier le modèle une fois, puis renseigner deux mots de passe distincts dans `.env` : `POSTGRES_PASSWORD` pour l'administrateur et `RECRUTEMENT_DB_PASSWORD` pour l'application. Le fichier `.env` est ignoré par Git. Si le port `5432` est déjà pris, modifier `POSTGRES_PORT`.

```powershell
Copy-Item .\.env.example .\.env
```

Après avoir renseigné `.env`, lancer les services et attendre la fin de l'initialisation :

```powershell
docker compose up -d
docker compose wait postgres-init
```

Quand PostgreSQL est prêt, `postgres-init` crée le rôle sans privilèges d'administration `recrutement_app` et la base `recrutement` dont il est propriétaire, uniquement s'ils sont absents. Ce service s'arrête après l'initialisation ; son code de sortie doit être `0`. En cas d'échec, consulter `docker compose logs postgres postgres-init`.

Vérifier la connexion avec le mot de passe applicatif :

```powershell
docker compose exec postgres psql -h 127.0.0.1 -U recrutement_app -d recrutement -W -c "SELECT current_database(), current_user;"
```

Le résultat attendu est `recrutement` pour la base et `recrutement_app` pour le rôle. Depuis Windows, SQLAlchemy utilise le pilote `postgresql+psycopg`, l'hôte `127.0.0.1` et le port `POSTGRES_PORT` (par défaut `5432`).

`docker compose down` arrête les conteneurs sans supprimer le volume nommé `postgres_data`. Le prochain `docker compose up -d` retrouve les données. Ne pas ajouter `-v` si elles doivent être conservées. Modifier `.env` ne change pas les mots de passe déjà enregistrés dans PostgreSQL.

## 5. Ouvrir le notebook dans VS Code

Après `uv sync --locked`, ouvrir le dossier du projet dans VS Code avec les extensions **Python** et **Jupyter**. Ouvrir [audit_recrutement.ipynb](./audit_recrutement.ipynb), cliquer sur **Sélectionner un noyau** et choisir l'interpréteur `.\.venv\Scripts\python.exe`.

La première cellule Python charge le CSV et affiche ses dimensions et les types de colonnes. Elle ne nécessite ni JupyterLab dans le navigateur, ni PostgreSQL.

## 6. Créer le schéma PostgreSQL (Phase 2)

Une fois PostgreSQL démarré et `postgres-init` terminé, exécuter depuis la racine du dépôt :

```powershell
uv run --locked --env-file .env python .\schema_definition.py
```

Le script [schema_definition.py](./schema_definition.py) utilise le mot de passe applicatif et le port configurés dans `.env`. Il crée les trois dimensions et la table de faits avec `Base.metadata.create_all(engine)`. Une nouvelle exécution conserve les tables existantes et leurs données ; elle ne met pas à jour la structure des tables déjà créées. À cette étape, aucune donnée n'est chargée.

## 7. Exporter le Parquet et alimenter le data mart (Phase 4)

Depuis la racine du dépôt :

```powershell
uv run --locked python .\data_ingestion.py exporter
uv run --locked --env-file .env python .\data_ingestion.py charger
```

La première commande produit `data\donnees_assainies.parquet` avec Snappy, sans connexion à PostgreSQL. Comme la phase 3 n'a justifié ni correction ni exclusion, les 1 500 lignes sont conservées. La seconde commande lit ce Parquet et charge le schéma créé en phase 2. C'est un chargement initial : si `fact_candidature` contient déjà des lignes, il est refusé pour éviter les doublons. Le [notebook](./audit_recrutement.ipynb) détaille les étapes et propose une requête de restitution.

Si le lot est déjà chargé, la cellule de phase 4 ou la commande ci-dessous vérifie le nombre de lignes sans rien insérer :

```powershell
uv run --locked --env-file .env python .\data_ingestion.py verifier
```
