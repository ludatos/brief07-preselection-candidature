# Guide de révision — Brief 7 : du CSV à l’audit d’équité

Ce guide reprend le scénario B de la présélection de candidatures. **Le fil rouge : partir de 1 500 candidatures simulées, contrôler les données, puis expliquer ce que le modèle apprend et ce qu’on ne peut pas en conclure.** Le [notebook](./audit_recrutement.ipynb) contient les manipulations ; ce guide explique pourquoi on les fait.

**Pour réviser en cinq minutes :** regarde le schéma général, puis le [mémo final](#memo-final). Pour approfondir, choisis une phase :

| Phase | Question à savoir expliquer |
| --- | --- |
| [1. Schéma en étoile](#phase-1) | Que représente exactement une ligne de la table de faits ? |
| [2. PostgreSQL et SQLAlchemy](#phase-2) | Qui crée le schéma, et qui fait respecter les contraintes ? |
| [3. Qualité, anomalies et proxies](#phase-3) | Quelle différence entre une valeur invalide, une valeur manquante et une valeur rare ? |
| [4. Parquet et ingestion](#phase-4) | Pourquoi dédupliquer les dimensions mais pas les candidatures ? |
| [5. Modèle, équité et SHAP](#phase-5) | Pourquoi une bonne prédiction ne signifie-t-elle pas que le modèle est équitable ? |
| [6. Datasheet et gouvernance](#phase-6) | Que faut-il documenter pour que quelqu’un d’autre puisse comprendre les résultats et leurs limites ? |

```mermaid
flowchart LR
    CSV["CSV brut : les données de départ"] --> Qualite["Contrôler la qualité"]
    Qualite --> Parquet["Parquet : le lot contrôlé"]
    Parquet --> Base["Data mart PostgreSQL : requêtes SQL"]
    Parquet --> Modele["Modèle : prédire la décision simulée"]
    Modele --> Audit["Fairlearn : écarts entre groupes"]
    Modele --> Explication["SHAP : expliquer les scores"]
    Base --> Fiche["Datasheet : provenance, usages et limites"]
    Audit --> Fiche
    Explication --> Fiche
```

Le **data engineering** rend les données fiables, accessibles et traçables. Un **pipeline** est une suite d’étapes que l’on peut rejouer : lire, contrôler, transformer et charger. **ETL** veut dire *extraire, transformer, charger* ; ici, les contrôles et la préparation arrivent avant le chargement dans le data mart. Le [README](./README.md) explique l’environnement : **uv** gère Python et ses dépendances, **VS Code** exécute le notebook avec le noyau `.venv`, et **Docker Compose** démarre PostgreSQL avec un volume persistant. Si les schémas s’affichent comme du code, ouvrir ce fichier dans un aperçu Markdown qui prend en charge Mermaid, par exemple sur GitHub.

<a id="phase-1"></a>

## Phase 1 — Comprendre le schéma en étoile

Un **data mart** est une base organisée pour répondre à des questions d’analyse sur un sujet précis. Ici : « Combien de candidatures et quel taux d’embauche par diplôme ou stratégie ? » Le **grain** est la définition d’une ligne : **une candidature simulée observée**, et non un candidat unique.

```mermaid
erDiagram
    dim_profil_candidat ||..o{ fact_candidature : decrit
    dim_formation ||..o{ fact_candidature : decrit
    dim_strategie_recrutement ||..o{ fact_candidature : decrit
```

| Terme | Exemple concret |
| --- | --- |
| **Table de faits** : ce que l’on observe et mesure. | Une ligne de `fact_candidature` contient les notes, la décision `0/1` et `nb_candidatures = 1`. |
| **Dimension** : ce qui donne du contexte au fait. | `dim_formation` traduit un code source en libellé, par exemple `3` → Master. |
| **Clé primaire (PK)** : identifiant unique dans sa table. | `formation_id` identifie une ligne de formation. Il est généré par la base et se distingue du code source. |
| **Clé étrangère (FK)** : référence à une ligne d’une autre table. | `fact_candidature.formation_id` pointe vers la ligne de formation correspondante. |

**Exemple :** deux candidatures de niveau Master pointent vers le même `formation_id`, mais restent **deux faits**. Et comme le CSV n’a pas d’identifiant candidat, deux profils identiques ne prouvent pas qu’il s’agit de la même personne. Le **dictionnaire de données**, en phase 1 du [notebook](./audit_recrutement.ipynb), explique le sens, le type et l’origine de chaque champ.

<a id="phase-2"></a>

## Phase 2 — Créer et contrôler le schéma dans PostgreSQL

```mermaid
flowchart LR
    Modele["Classes Python : tables et colonnes"] --> ORM["SQLAlchemy traduit le modèle en SQL"]
    ORM --> PG["PostgreSQL crée les tables et contrôle les contraintes"]
```

Un **ORM** relie des classes Python à des tables SQL. Dans [schema_definition.py](./schema_definition.py), `Base.metadata.create_all(engine)` crée les tables manquantes : **cela ne charge pas les données** et ne migre pas une table existante si on change le modèle. Le notebook vérifie ensuite en lecture seule que les quatre tables, leurs clés primaires et les trois clés étrangères existent.

**Exemple :** si un fait référence un diplôme dont l’identifiant n’existe pas, **PostgreSQL refuse l’insertion**. C’est l’**intégrité référentielle**. La base sait vérifier que le diplôme référencé existe ; elle ne sait pas si le diplôme déclaré est vrai.

<a id="phase-3"></a>

## Phase 3 — Contrôler la qualité des données

### Avant les algorithmes : savoir ce que l’on cherche

| Ce que tu observes | Exemple du brief | Que faire ? |
| --- | --- | --- |
| **Manquant** : la valeur est absente. | Une note vide. En réalité, aucune valeur ne manque dans le lot. | La matrice `missingno` localise les trous. Sa heatmap indique si des colonnes sont souvent *manquantes ensemble* ; elle n’est pas informative si tout est renseigné. |
| **Invalide ou à vérifier** : la valeur enfreint une règle ou diffère de la documentation. | Une note de `110/100` serait invalide ; **34 distances dépassent les 50 km annoncés**, sans preuve qu’elles sont fausses. | Documenter l’écart. Corriger seulement si l’on a une règle ou une source fiable. |
| **Inhabituel** : la valeur ou la combinaison est rare. | `26 ans − 15 ans d’expérience = 11 ans` : âge de début **implicite**, pas vérifié. La règle des 15 ans signale **183 lignes**. `0` année et `4` employeurs peut aussi refléter des missions courtes. | Signaler et examiner ; ne pas supprimer automatiquement. Un ratio de mois par employeur n’est pas la durée réelle de chaque emploi. |

**Imputer** veut dire estimer une valeur manquante, pas retrouver la valeur réelle. Un **KNNImputer** cherche les lignes les plus proches sur les variables disponibles : pour une note absente, on pourrait utiliser les notes de profils comparables plutôt qu’une moyenne générale appliquée à tous. Les échelles doivent être comparables pour ne pas laisser une variable dominer la distance. Dans ce projet, **aucune imputation n’a été nécessaire ni appliquée**.

### Isolation Forest : repérer les combinaisons inhabituelles

Isolation Forest est un algorithme de **détection d’anomalies**. Il aide à repérer des observations inhabituelles, même quand personne n’a étiqueté les exemples comme « normaux » ou « anormaux ». On parle d’**apprentissage non supervisé**.

> **L’idée clé :** un point à l’écart d’un groupe est souvent plus facile à isoler qu’un point au milieu du groupe. L’algorithme mesure cette facilité en répétant des découpages aléatoires.

#### Une seule variable : des températures

Imaginons cinq températures enregistrées dans la même pièce : **19, 20, 21, 22 et 34 °C**. Découpons la liste avec une question : « La température est-elle inférieure ou égale à 27 °C ? »

Le seuil de 27 °C est **un exemple de tirage aléatoire**, pas une règle métier. Cette première coupure isole déjà 34 °C. Pour isoler 21 °C, un chemin possible demande des découpages supplémentaires :

```mermaid
flowchart TD
    Q1{"Température ≤ 27 °C ?"}
    Q1 -->|Non| T34["34 °C : isolée en 1 coupure"]
    Q1 -->|Oui| Q2{"19, 20, 21, 22 : température ≤ 20,5 °C ?"}
    Q2 -->|Oui| T1920["19 et 20 °C : coupures non détaillées"]
    Q2 -->|Non| Q3{"21, 22 : température ≤ 21,5 °C ?"}
    Q3 -->|Oui| T21["21 °C : isolée en 3 coupures"]
    Q3 -->|Non| T22["22 °C : isolée en 3 coupures"]
```

Ce dessin représente un **arbre** : chaque nœud pose une question, chaque branche correspond à une réponse, et chaque feuille termine un chemin. Le nombre de coupures entre le départ et la feuille est la **longueur du chemin**.

#### Pourquoi plusieurs arbres ?

Un arbre peut tomber sur une coupure peu informative. Pour que le résultat ne dépende pas d’un seul tirage, l’algorithme construit **plusieurs arbres**, chacun sur un échantillon de lignes. À chaque nœud, il choisit une variable au hasard, puis un seuil aléatoire entre ses valeurs minimale et maximale parmi les lignes du nœud. Les arbres s’arrêtent notamment lorsqu’une observation est seule ou que la profondeur maximale est atteinte. Si une feuille contient encore plusieurs observations, le calcul du score ajoute une estimation du chemin restant.

```mermaid
flowchart TD
    Ligne["Même observation"] --> A["Arbre 1 : 1 coupure"]
    Ligne --> B["Arbre 2 : 2 coupures"]
    Ligne --> C["Arbre 3 : 1 coupure"]
    A --> Score["Chemin moyen court : observation plus atypique"]
    B --> Score
    C --> Score
```

La forêt transforme les longueurs de chemin en un **score d’atypicité relatif aux données d’entraînement**, en tenant compte de la taille des échantillons. Elle ne calcule pas une probabilité d’erreur.

#### Plusieurs variables : c’est parfois la combinaison qui surprend

Un atelier produit deux modèles de pièces, légères et courtes (**100 g, 10 cm**) ou lourdes et longues (**300 g, 30 cm**). Une pièce de **100 g et 30 cm** a deux mesures ordinaires prises séparément, mais leur combinaison est inhabituelle.

Une règle **IQR** examine une colonne à la fois : elle utilise l’écart entre le premier et le troisième quartile (les bornes de la moitié centrale des valeurs). Elle peut ne rien signaler ici. Isolation Forest peut repérer la combinaison, car certaines branches coupent sur la masse, d’autres sur la longueur. La pièce pourrait néanmoins être un prototype parfaitement valide.

#### Lire les scores dans scikit-learn

| Méthode | Lecture du résultat |
| --- | --- |
| `fit(X_train)` | Construit les arbres à partir des variables d’entrée. Il n’y a pas besoin de cible `y`. |
| `score_samples(X)` | Score brut par ligne. Dans scikit-learn, **plus il est bas, plus la ligne est atypique**. |
| `decision_function(X)` | Score recentré pour que le seuil soit à **0** : `score_samples(X) - offset_`. C’est le score continu à tracer pour le brief. |
| `predict(X)` | `-1` si le score de décision est strictement négatif ; `+1` sinon. C’est un signal de tri, pas un verdict. |

- **`contamination="auto"`** : scikit-learn fixe `offset_` à `-0.5`. Cela ne fixe pas un pourcentage d’anomalies à trouver, et ne signifie pas que 50 % des lignes sont atypiques.
- **`n_estimators=100`** : construit 100 arbres. Augmenter ce nombre réduit en général la variabilité liée aux tirages, mais coûte plus de calcul.
- **`random_state=42`** : fixe les tirages pour pouvoir reproduire l’expérience avec les mêmes données et paramètres.

#### Exercice facultatif : tester sur des capteurs

On simule 200 mesures de capteurs relevées en fonctionnement habituel. Chaque ligne contient une **température** et une **pression**. On entraîne la forêt sur ces lignes, puis on lui soumet trois mesures qui n’ont pas servi à construire les arbres.

```python
import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import IsolationForest

rng = np.random.default_rng(42)
X_train = rng.normal(loc=[20, 100], scale=[1, 5], size=(200, 2))
X_a_examiner = np.array([[20, 100], [28, 135], [17, 114]])

foret = IsolationForest(
    n_estimators=100,
    contamination="auto",
    random_state=42,
)
foret.fit(X_train)

scores = foret.decision_function(X_a_examiner)
etiquettes = foret.predict(X_a_examiner)

for (temperature, pression), score, etiquette in zip(X_a_examiner, scores, etiquettes):
    print(f"{temperature:g} °C, {pression:g} kPa → score {score:+.3f}, étiquette {etiquette:+d}")

plt.hist(foret.decision_function(X_train), bins=20, color="steelblue")
plt.axvline(0, color="firebrick", linestyle="--", label="Seuil de signalement")
plt.xlabel("Score de décision")
plt.ylabel("Nombre d'observations")
plt.title("Distribution des scores sur les données d'entraînement")
plt.legend()
plt.show()
```

Dans l’environnement du projet, **20 °C / 100 kPa** obtient environ **+0,098**, contre **−0,268** pour **28 °C / 135 kPa**. Dans l’histogramme, l’axe horizontal représente les scores et la hauteur d’une barre indique combien de lignes tombent dans cet intervalle. Les barres à gauche du seuil correspondent aux observations signalées. Commence par examiner les scores les plus bas : ils indiquent *quelles lignes regarder*, pas *quelle variable est erronée*.

**Dans le brief :** le seuil automatique a signalé **234 lignes sur 300 (78 %)**. En ajustant la forêt sans les lignes d’entraînement signalées par la règle des 15 ans, ce nombre est passé à **225 (75 %)** sur le même test. Cela montre un changement de signalements, **pas** que la seconde forêt détecte mieux les erreurs. Aucune ligne n’a été exclue de l’export.

Pour aller plus loin : [documentation scikit-learn d’IsolationForest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html).

### Variables proxies : mesurer un lien indirect

Une variable **proxy** peut révéler indirectement une information qu’on ne donne pas au modèle. Par exemple, les années d’expérience peuvent donner un indice sur l’âge, sans le mesurer directement. Identifier une association ne prouve ni que le modèle l’exploite ni qu’il discrimine.

| Comparaison avec `Gender` | Mesure utilisée | Lecture |
| --- | --- | --- |
| Mesure numérique, comme `SkillScore` | **Corrélation point-bisériale** : Pearson avec un groupe codé `0/1`. | Entre −1 et +1 ; le signe indique dans quel groupe la moyenne est plus élevée. |
| Catégorie, comme `EducationLevel` | **V de Cramér**, calculé sur un tableau croisé des effectifs. | Entre 0 et 1 ; pas de signe. Les codes de diplômes ne sont pas interprétés comme des distances. |

Une **heatmap** colore les coefficients, elle ne les calcule pas. Celle-ci porte sur les **valeurs**, contrairement à la heatmap `missingno` qui porte sur leur **absence**. Dans le projet, `PreviousCompanies` présente le lien numérique le plus marqué avec `Gender` (−0,062), mais il reste faible. Cela n’exclut pas un lien non linéaire ou une combinaison de variables informative.

Si un diagnostic sert à choisir des entrées ou à ajuster une transformation, il faut l’effectuer sur **l’entraînement**, jamais sur le test. Sinon, le test influence le modèle : c’est une **fuite de données**.

<a id="phase-4"></a>

## Phase 4 — Exporter le Parquet et alimenter le data mart

Un **CSV** est un fichier texte : à la lecture, les types sont souvent déduits. **Parquet** est un format binaire par colonnes qui conserve ces types. **Snappy** compresse le fichier sans modifier les valeurs. À 1 500 lignes, l’objectif n’est pas la vitesse : le Parquet sert de **fichier pivot**, que le notebook et le module d’ingestion peuvent relire sans rejouer les contrôles.

```mermaid
flowchart LR
    Lot["Parquet : 1 500 lignes et 11 colonnes"] --> Dim["Dédupliquer les dimensions"]
    Dim --> Ids["Récupérer les identifiants PostgreSQL"]
    Ids --> Jointure["Joindre chaque candidature à ses dimensions"]
    Jointure --> Faits["Insérer 1 500 faits dans la table existante"]
```

**Exemple :** le module [data_ingestion.py](./data_ingestion.py) charge quatre formations distinctes, puis associe chaque candidature à l’identifiant de sa formation. Une **jointure** met en relation deux tables à partir de valeurs communes. Ici, plusieurs candidatures peuvent pointer vers une même formation, mais chacune ne doit en retrouver qu’une seule.

- **Transaction** : si une insertion échoue, l’ensemble du lot est annulé ; on ne garde pas une moitié de chargement.
- **`append`** : ajoute les faits à la table existante, sans remplacer la table et ses contraintes. Dans ce projet, un second chargement est refusé pour éviter les doublons.
- **Vérification** : le notebook compare les **1 500 lignes en base** et les **1 500 lignes du Parquet**. C’est un contrôle de volume, pas une comparaison ligne à ligne. On peut ensuite compter les candidatures par formation avec `SUM(nb_candidatures)` ou calculer le taux d’embauche parmi les décisions connues avec `AVG(decision_embauche)`.

<a id="phase-5"></a>

## Phase 5 — Prédire, mesurer l’équité et expliquer

Dans le [notebook](./audit_recrutement.ipynb), **Isolation Forest** repère des lignes inhabituelles sans connaître la décision d’embauche. La **régression logistique**, elle, apprend à prédire `HiringDecision` à partir d’exemples dont la décision est connue. C’est de l’**apprentissage supervisé**. Elle donne une probabilité estimée, puis la transforme en décision binaire avec un seuil. L’audit s’appuie sur ces décisions binaires : changer le seuil peut donc changer les résultats.

```mermaid
flowchart LR
    Train["Entraînement : 1 200 lignes"] --> Ajuster["Ajuster le prétraitement et la régression"]
    Test["Test : 300 lignes séparées"] --> Predire["Prédire sans réajuster"]
    Ajuster --> Predire
    Predire --> Perf["Performance : compare les prédictions à la cible"]
    Predire --> Equite["Équité : compare les groupes"]
    Groupe["Genre ou tranche d’âge, gardés à part"] --> Equite
```

Ici, `y_true` est la décision enregistrée dans le CSV synthétique, `y_pred` la décision prédite, et `sensitive_features` le groupe utilisé pour l’audit (`Gender`). La décision enregistrée n’est pas une mesure de la compétence réelle du candidat.

**Avant d’entraîner :** le découpage est **stratifié** pour conserver environ 31 % d’embauches dans chaque lot. La **standardisation** centre et met à l’échelle les variables numériques, avec des paramètres calculés sur l’entraînement uniquement. Le **one-hot encoding** remplace les codes de catégorie par des colonnes indicatrices (`EducationLevel_3 = 1` pour un Master, `0` sinon). La **graine aléatoire** permet de reproduire le découpage. La régression logistique combine les entrées en un score, le convertit en probabilité estimée, puis prédit une classe selon un seuil.

### Lire une matrice de confusion

La matrice croise la décision observée et la prédiction. « Positif » signifie ici **embauche**, pas « bonne prédiction ».

| Décision observée ↓ / Prédiction → | Non-embauche (`0`) | Embauche (`1`) |
| --- | --- | --- |
| **Non-embauche (`0`)** | Vrai négatif : le modèle retrouve la non-embauche. | Faux positif : le modèle prédit une embauche non observée. |
| **Embauche (`1`)** | Faux négatif : le modèle manque une embauche observée. | Vrai positif : le modèle retrouve l’embauche. |

### Exemple fictif : les mêmes prédictions, deux dénominateurs

Imaginons qu’**un même modèle** traite deux groupes fictifs : 100 candidatures d’hommes et 100 de femmes. Les chiffres ci-dessous ne sont pas ceux du CSV.

```mermaid
flowchart TD
    H["Hommes : 100 candidatures"] --> H1["40 embauches observées : 30 prédites 1, 10 prédites 0"]
    H --> H0["60 non-embauches : 10 prédites 1, 50 prédites 0"]
    F["Femmes : 100 candidatures"] --> F1["20 embauches observées : 10 prédites 1, 10 prédites 0"]
    F --> F0["80 non-embauches : 20 prédites 1, 60 prédites 0"]
```

| Mesure | Hommes (exemple fictif) | Femmes (exemple fictif) |
| --- | ---: | ---: |
| **Taux de sélection** (`selection_rate`) : prédictions `1` / toutes les candidatures | (30 + 10) / 100 = **40 %** | (10 + 20) / 100 = **30 %** |
| **Rappel des embauches** (`true_positive_rate`) : vrais positifs / embauches observées | 30 / 40 = **75 %** | 10 / 20 = **50 %** |

Le taux de sélection compte **toutes** les prédictions positives, y compris les faux positifs. Le rappel pose une autre question : **parmi les personnes effectivement embauchées dans les données, combien le modèle a-t-il retrouvées ?**

### Distinguer performance et écarts entre groupes

- **Balanced accuracy.** On fait la moyenne du rappel des embauches et du rappel des non-embauches. Dans l’exemple, les deux groupes réunis donnent `40 / 60 ≈ 66,7 %` pour les embauches et `110 / 140 ≈ 78,6 %` pour les non-embauches, soit **72,6 %** en moyenne. Cette mesure donne le même poids aux deux classes, même si les non-embauches sont plus nombreuses. Elle ne donne pas un score d’équité entre groupes.
- **DIR (*Disparate Impact Ratio*).** On divise le taux de sélection d’un groupe par celui du groupe de référence. Avec les hommes comme référence, `30 % / 40 % = 0,75` : le taux du groupe des femmes représente **75 % de celui des hommes**. Si le taux de référence est nul, le ratio n’est pas défini. L’intervalle `[0,80 ; 1,25]` demandé par le brief est un repère, pas une preuve d’équité ou de conformité.
- **ΔDP — écart de parité démographique.** On soustrait les **taux de sélection** : `|40 % − 30 %| =` **10 points de pourcentage**. Cet indicateur ne tient pas compte des décisions observées.
- **ΔEO — écart d’égalité des chances.** On soustrait les **rappels des embauches** : `|75 % − 50 %| =` **25 points de pourcentage**. Le calcul porte seulement sur les décisions observées positives. Si un groupe ne contient aucun positif observé, son rappel ne peut pas être interprété.

> **Mémo :** le DIR divise deux taux de sélection ; ΔDP soustrait ces mêmes taux ; ΔEO soustrait les rappels. Un écart proche de zéro signifie que les groupes se ressemblent selon **cette mesure**, pas que les résultats sont bons. Deux groupes sélectionnés à 0 % ont un ΔDP nul.

### Expérience : retirer l’âge et le genre des entrées

`MetricFrame` applique les mêmes mesures à tout le test (`audit.overall`) puis à chaque groupe (`audit.by_group`). `count` donne l’effectif du groupe ; `(y == 1).sum()` compte uniquement les embauches observées, le dénominateur du rappel. `pd.concat` rassemble les tableaux des deux modèles pour les comparer, et `display` les affiche dans le notebook. Les fonctions `demographic_parity_difference` et `equal_opportunity_difference` calculent les deux écarts ; le notebook calcule le DIR séparément pour fixer le groupe de référence.

```mermaid
flowchart LR
    Lots["Mêmes lots : entraînement et test"] --> A["Modèle A : avec Age et Gender"]
    Lots --> B["Modèle B : avec Age, sans Gender"]
    Lots --> C["Modèle C : sans Age ni Gender"]
    A --> Audit["Fairlearn compare les prédictions par groupe"]
    B --> Audit
    C --> Audit
    Attributs["Age et Gender restent disponibles pour l’audit"] --> Audit
```

C’est l’expérience de *fairness through unawareness* : retirer l’attribut sensible des entrées. **Les lettres A, B et C désignent des versions du modèle, pas des groupes de personnes.** Chaque version s’évalue sur les mêmes groupes. Retirer un attribut ne garantit pas des prédictions similaires : d’autres variables peuvent garder une partie de l’information, et les écarts varient selon l’échantillon.

| Résultat sur les mêmes 300 lignes | A | B | C |
| --- | ---: | ---: | ---: |
| Balanced accuracy | 84,20 % | 83,66 % | 83,66 % |
| ΔDP par genre | 1,18 point | 1,87 point | 1,87 point |
| ΔEO par genre | 2,97 points | 5,47 points | 5,47 points |

**A → B :** retirer le genre n’a pas supprimé les écarts. **B → C :** retirer aussi l’âge n’a changé aucune décision prédite, même si les probabilités ont légèrement bougé. Avec **40 embauches observées** chez les hommes dans ce test, une seule embauche retrouvée en moins fait baisser leur rappel de `1 / 40 =` **2,5 points**. Les taux de la tranche 50–59 ans reposent sur seulement **6 candidatures, dont 2 embauches observées** : on ne généralise pas ces résultats.

### SHAP : expliquer sur quoi le modèle s’appuie

```mermaid
flowchart LR
    Ref["Score de référence"] --> Somme["Additionner les contributions de la candidature"]
    Plus["Exemple : note technique qui augmente le score"] --> Somme
    Moins["Exemple : note d’entretien qui le diminue"] --> Somme
    Somme --> Score["Score logistique"] --> Proba["Probabilité estimée"]
```

- **Vue locale :** un graphique en cascade explique **une candidature**. Les contributions s’additionnent sur l’échelle du score logistique, **pas en points de probabilité**.
- **Vue globale :** on moyenne les contributions en valeur absolue sur le test pour voir quelles entrées déplacent le plus le score, sans distinguer le sens. Dans le projet, la stratégie de recrutement agressive et la note technique figurent parmi les entrées les plus influentes dans les versions A et B.

**SHAP explique un score**, pas la cause réelle d’une embauche. **Fairlearn mesure des écarts**, pas les variables qui les causent. Les deux approches répondent à des questions différentes.

<a id="phase-6"></a>

## Phase 6 — Rendre le projet auditable

Une **datasheet** est la fiche d’identité du **jeu de données**. Quelqu’un qui n’a pas suivi le projet doit pouvoir comprendre d’où vient le lot, ce qu’on lui a fait, dans quel contexte il est utilisable et ce qui reste inconnu.

| Ce que le lecteur demande | Rubriques de la [datasheet](./DATASHEET.md) |
| --- | --- |
| Pourquoi ce jeu et que contient-il ? | Motivation, Composition |
| D’où vient-il et qu’a-t-on changé ? | Collecte, Prétraitements |
| Peut-on l’utiliser, le partager et le tenir à jour ? | Usages recommandés, Distribution, Maintenance |
| Quels risques a-t-on identifiés, et que reste-t-il à vérifier ? | Analyse d’impact éthique — AI Act et RGPD |

**Exemple de traçabilité :** la fiche indique que 34 distances dépassent la plage annoncée, explique pourquoi elles ont été conservées et relève l’empreinte SHA‑256 du lot (une signature calculée à partir des octets du fichier, utile pour repérer un changement).

**Dans un usage réel**, le RGPD demande notamment de limiter les données personnelles à ce qui est nécessaire à la finalité. L’AI Act traite en principe le filtrage ou l’évaluation de vraies candidatures comme un usage à haut risque : documenter les données, les biais et les mesures de maîtrise fait partie du travail. **Une datasheet n’est pas une certification** ; ni le respect du repère DIR ni les résultats sur un jeu synthétique n’autorisent un déploiement RH.

<a id="memo-final"></a>

## Mémo final et auto-évaluation

| À ne pas confondre | La distinction |
| --- | --- |
| **CSV brut / Parquet / PostgreSQL** | Source d’origine / fichier préparé et typé / tables liées pour interroger les données. |
| **Fait / dimension** | Ce que je compte / le contexte qui permet de regrouper les comptes. |
| **Invalide / atypique** | Enfreint une règle vérifiée / se distingue statistiquement. |
| **Entraînement / test** | Sert à apprendre et ajuster / sert à évaluer sans réajuster. |
| **Taux de sélection / rappel** | Prédits positifs parmi tous / vrais positifs parmi les positifs observés. |
| **Fairlearn / SHAP** | Compare les résultats entre groupes / explique les contributions au score. |

<details>
<summary>Quatre questions pour vérifier que tu peux l’expliquer à l’oral</summary>

1. **Deux candidatures ont le même diplôme et le même profil. Combien de faits ?** Deux. Elles partagent des dimensions, mais restent deux observations.
2. **Isolation Forest signale 78 % du test. Faut-il supprimer 78 % du fichier ?** Non. Le seuil signale des cas à examiner, pas des erreurs vérifiées.
3. **Deux groupes ont des taux d’embauche prédits de 40 % et 30 %. Quel est le DIR du second par rapport au premier, et quel est ΔDP ?** `30 / 40 = 0,75` et `40 − 30 = 10` points. Impossible d’en déduire ΔEO sans connaître les rappels.
4. **Pourquoi donner `Gender` à Fairlearn si on ne le donne pas au modèle C ?** Parce qu’il faut identifier les groupes pour comparer les prédictions ; on n’a pas besoin de cette information pour les produire.

</details>
