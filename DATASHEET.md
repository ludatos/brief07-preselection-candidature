# Datasheet — Scénario B : présélection de candidatures et évaluation RH

**Périmètre :** lot synthétique de recrutement utilisé dans le Brief 7, du CSV source à son export Parquet, au data mart et à l’audit d’équité.  
**Date de rédaction :** 2 décembre 2026.

> Le fichier `DATASHEET_TEMPLATE.md` cité dans le brief n’a pas été trouvé dans le dépôt. Cette fiche reprend les huit sections demandées par le [brief](./07_Brief_Data_Mart_Auditable_Autonomie.md) et s’appuie sur la structure de [Datasheets for Datasets](https://arxiv.org/abs/1803.09010). Elle documente les éléments disponibles ; elle ne constitue ni une certification ni une attestation de conformité.

## 1. Motivation

La [fiche source Kaggle](https://www.kaggle.com/datasets/rabieelkharoua/predicting-hiring-decisions-in-recruitment-data) attribue à **Rabie El Kharoua** la création d’un jeu synthétique destiné à l’apprentissage de la science des données. Dans ce projet, il sert à documenter la qualité d’un lot, à construire un data mart PostgreSQL et à comparer l’équité de modèles qui reproduisent une décision d’embauche **simulée**. Il n’a pas été sélectionné pour valider un outil RH réel.

L’auteur et le canal de publication sont identifiés. Le financement, le commanditaire éventuel et les autres contributeurs au jeu d’origine ne sont pas documentés dans la fiche consultée.

## 2. Composition

Le [CSV brut](./data/recruitment_data.csv) contient **1 500 lignes et 11 colonnes** : 10 variables d’entrée potentielles et une cible. Le grain retenu est **une candidature simulée par ligne**. Il n’y a ni identifiant candidat, ni date, ni identifiant de poste ou d’entreprise. On ne peut donc ni dénombrer les personnes distinctes ni reconstruire une chronologie ou des candidatures répétées.

| Variable | Contenu et domaine documenté |
| --- | --- |
| `Age` | Âge en années, de 20 à 50 ; variable d’audit. |
| `Gender` | `0` : homme ; `1` : femme, selon le codage binaire de la source ; variable d’audit. |
| `EducationLevel` | `1` et `2` : Bachelor de deux types ; `3` : Master ; `4` : Doctorat. |
| `ExperienceYears` | Années d’expérience professionnelle, de 0 à 15. |
| `PreviousCompanies` | Nombre d’employeurs précédents, de 1 à 5. |
| `DistanceFromCompany` | Distance domicile–entreprise en kilomètres ; plage annoncée de 1 à 50 km, maximum observé de 50,99 km. |
| `InterviewScore` | Note d’entretien, de 0 à 100. |
| `SkillScore` | Note de compétences techniques, de 0 à 100. |
| `PersonalityScore` | Note d’évaluation de la personnalité, de 0 à 100. |
| `RecruitmentStrategy` | `1` : agressive ; `2` : modérée ; `3` : conservatrice. |
| `HiringDecision` | Cible simulée : `0` non embauché ; `1` embauché. |

| Groupe selon la source | Lignes | Non-embauches | Embauches |
| --- | ---: | ---: | ---: |
| Hommes (`0`) | 762 | 525 | 237 |
| Femmes (`1`) | 738 | 510 | 228 |
| **Total** | **1 500** | **1 035** | **465 (31 %)** |

Le lot ne contient ni nom, ni coordonnées, ni CV. Le salaire précédent, cité dans le brief comme exemple de proxy, n’est pas présent. Le codage binaire du genre ne couvre pas d’autres identités ; des effectifs proches dans les deux groupes ne démontrent pas la représentativité d’une population réelle. Le [dictionnaire détaillé](./dataset_description.md) et le [schéma en étoile](./audit_recrutement.ipynb) complètent cette description.

## 3. Collecte

- **Provenance :** téléchargement du CSV publié par Rabie El Kharoua sur [Kaggle](https://www.kaggle.com/datasets/rabieelkharoua/predicting-hiring-decisions-in-recruitment-data). Date exacte du téléchargement local non consignée.
- **Génération :** selon l’auteur, le jeu a été généré à des fins pédagogiques. L’algorithme de simulation, les distributions de génération, les dépendances introduites entre variables et la règle de production de `HiringDecision` ne sont pas documentés dans la fiche consultée. Il n’est donc pas possible de reproduire la génération du jeu d’origine ni d’en valider le réalisme.
- **Personnes et annotation :** le projet n’a collecté aucun dossier auprès de candidats et n’a réalisé aucune annotation humaine. La provenance détaillée des éventuels intrants du générateur d’origine n’est pas documentée ; ne pas déduire du seul terme « synthétique » une garantie d’anonymisation.

## 4. Prétraitements

Les contrôles et les décisions sont consignés dans le [notebook](./audit_recrutement.ipynb). Le [CSV source](./data/recruitment_data.csv) est conservé intact.

| Contrôle | Constat et traitement |
| --- | --- |
| Complétude (`missingno`) | Aucune valeur manquante observée. La matrice montre un lot complet ; une heatmap de corrélation des absences n’est pas informative sans variation de la nullité. Aucune imputation n’a été appliquée. |
| Bornes, modalités et doublons | 34 distances au-dessus de 50 km, conservées faute d’erreur confirmée. Aucun score ni code de catégorie hors du domaine documenté ; aucun doublon exact. |
| Cohérence métier | `Age - ExperienceYears < 15` signale 183 lignes. Les ratios expérience/employeurs inférieurs à 3 ou à 6 mois par employeur sont exploratoires. Les valeurs sont conservées : la source ne permet pas de confirmer une erreur. |
| Anomalies multivariées | `IsolationForest(contamination="auto")`, ajusté sur 1 200 lignes, signale 234 cas sur 300 en test. Sans les 152 lignes d’entraînement signalées par la règle des 15 ans, il en signale 225 sur le même test. Ce nombre ne mesure pas un taux d’erreur ; aucun cas n’est exclu de l’export. |
| Proxies de `Gender` | Corrélation point-bisériale pour les variables numériques et V de Cramér pour les catégories. Plus grand coefficient numérique en valeur absolue : `PreviousCompanies`, −0,062 ; V de 0,029 pour `EducationLevel` et 0,031 pour `RecruitmentStrategy`. Pas de proxy individuel fort identifié avec ces mesures ; des associations conjointes restent possibles. |

Le [module d’ingestion](./data_ingestion.py) exporte les **1 500 lignes et 11 colonnes métier** en [Parquet Snappy](./data/donnees_assainies.parquet), sans index pandas ni scores d’anomalie. Il déduplique les dimensions, récupère les clés générées par PostgreSQL et les rattache aux faits. Le chargement initial réalisé a produit **1 500 faits**, **1 311 profils**, **4 formations** et **3 stratégies**. La clé de profil identifie une combinaison d’attributs, pas une personne.

Pour l’audit des modèles, le Parquet est divisé en **1 200 lignes d’entraînement et 300 de test** (`random_state=42`, stratification sur `HiringDecision`). La standardisation et l’encodage des catégories sont ajustés sur l’entraînement uniquement. Les trois versions de la régression logistique utilisent le même test.

## 5. Usages recommandés

**Recommandés :** exercices de contrôle qualité et de traçabilité, modélisation en étoile, ingestion Parquet/PostgreSQL, démonstration de la classification supervisée, de Fairlearn et de SHAP.

**À exclure :** trier, classer ou éliminer de vraies candidatures ; évaluer des compétences ou des aptitudes réelles ; estimer la représentativité d’un bassin d’emploi ; conclure à un effet causal ou à la conformité d’un système. `HiringDecision` représente l’issue du simulateur, pas une mesure de mérite ou de réussite professionnelle. Le jeu ne permet pas une validation externe ni une généralisation à d’autres postes, populations ou périodes.

## 6. Distribution

- **Source et attribution :** Rabie El Kharoua, *Predicting Hiring Decisions in Recruitment Data*, [Kaggle](https://www.kaggle.com/datasets/rabieelkharoua/predicting-hiring-decisions-in-recruitment-data). La fiche affiche une licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr) et demande de ne pas dupliquer le jeu sur Kaggle. Elle mentionne un DOI ; son identifiant n’est pas repris ici faute de vérification. Pour toute redistribution, conserver l’attribution et la licence, et indiquer les transformations réalisées.
- **Dérivés locaux :** le Parquet est un changement de format sans retrait de lignes ; le data mart PostgreSQL est une représentation relationnelle. Aucune publication indépendante de ces dérivés n’est documentée ici. Les commandes de reproduction figurent dans le [README](./README.md).

| Fichier | SHA-256 du lot à la rédaction |
| --- | --- |
| `recruitment_data.csv` | `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a` |
| `donnees_assainies.parquet` | `00a4ec0b7fd7b0a96ab69126362f40f61ea828bd53a5f18ad2993b188bbe6b26` |

Une réécriture du Parquet peut modifier son empreinte binaire, même si les données lues restent identiques. Le notebook vérifie séparément les valeurs et types après relecture.

## 7. Maintenance

La page Kaggle est le point de contact amont ; aucune cadence de mise à jour ni disponibilité d’un support n’a été vérifiée. Le dépôt de formation est le point de suivi du lot dérivé. Il n’y a pas d’ingestion incrémentale : le script refuse un second chargement sur une table de faits remplie, faute d’identifiant source pour dédupliquer les candidatures.

**En cas de nouvelle version :** conserver l’ancienne source et son empreinte si les conditions de diffusion le permettent ; consigner la provenance et les différences ; relancer les contrôles qualité, l’export et l’audit ; mettre à jour la présente fiche et vérifier le schéma avant tout nouveau chargement. Signaler les erreurs du projet dans le dépôt, sans y publier de dossier de candidature réel. Aucun service en production ni durée de conservation opérationnelle ne sont définis.

## 8. Analyse d’impact éthique — AI Act et RGPD

**Qualification du cas d’usage.** Un système destiné à filtrer ou à évaluer de vraies candidatures relève en principe de l’usage de recrutement visé par l’[AI Act, annexe III, point 4 a)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/fra). La qualification dépend de la finalité et des conditions d’usage réelles. Ici, l’expérience est pédagogique et synthétique : elle ne démontre ni l’aptitude du système à un usage réel ni sa conformité.

**Risques identifiés.** Un modèle peut apprendre les choix du simulateur plutôt que des aptitudes pertinentes pour le poste. Une variable telle que l’expérience peut fournir des indices sur l’âge ; une stratégie de recrutement ou une note dominante peut refléter un processus de sélection plutôt que la compétence de la personne. Le codage du genre, l’absence d’autres groupes et les petits effectifs limitent la portée de l’audit. Les contributions SHAP décrivent le modèle, pas les causes d’une embauche.

| Modèle | Balanced accuracy | DIR femmes/hommes | ΔDP par genre | ΔEO par genre |
| --- | ---: | ---: | ---: | ---: |
| A — avec âge et genre | 84,20 % | 1,0445 | 1,18 point | 2,97 points |
| B — sans genre | 83,66 % | 1,0728 | 1,87 point | 5,47 points |
| C — sans âge ni genre | 83,66 % | 1,0728 | 1,87 point | 5,47 points |

**Lecture.** Le DIR compare les taux d’embauche prédits ; ΔDP est leur écart absolu, et ΔEO est l’écart de rappel parmi les embauches observées dans le jeu synthétique. Les trois DIR se trouvent dans `[0,80 ; 1,25]`, le repère du brief, qui n’est pas un seuil de conformité. Retirer le genre dans B ne supprime pas les écarts. Retirer aussi l’âge dans C ne change aucune des 300 décisions prédites par rapport à B. Les écarts maximaux entre tranches d’âge de B et C (43,01 points pour ΔDP et 28,57 pour ΔEO) impliquent la tranche 50–59 ans, qui ne compte que 6 dossiers dont 2 embauches observées. Ces valeurs sont fragiles, et l’expérience n’identifie pas la cause des écarts.

**Mesures et preuves à réunir avant tout usage réel :**

| Sujet | Ce que couvre le projet et ce qui reste à faire |
| --- | --- |
| Gouvernance des données et biais — AI Act, art. 10 | La provenance, les contrôles et les limites sont documentés. Pour un usage réel, vérifier la pertinence et la représentativité des données pour les postes et publics concernés, analyser les biais et documenter les mesures de prévention et d’atténuation. |
| Gestion des risques et contrôle humain — AI Act, art. 9 et 14 | Le projet n’a pas de processus RH opérationnel. Définir les usages exclus, les procédures de contrôle humain, les responsabilités et le suivi des effets sur les candidats avant tout déploiement. |
| Minimisation et protection des données — RGPD, art. 5 et 6 | C n’utilise ni âge ni genre comme variables prédictives ; ils restent séparés pour l’audit pédagogique. Avec des données personnelles réelles, justifier séparément la finalité, la base légale, les variables nécessaires, les accès et la durée de conservation. |
| Impact sur les personnes — RGPD, art. 22 et 35 | En cas de projet réel, évaluer les conditions relatives aux décisions entièrement automatisées et la nécessité d’une analyse d’impact sur la protection des données. Les résultats du notebook ne remplacent pas cette évaluation. |

**Conclusion pour le brief :** C est une variante pédagogique plus sobre, sans perte observée par rapport à B sur ce test. Les résultats justifient de **continuer à mesurer les écarts** même après retrait des attributs des entrées. Ils ne justifient ni un déploiement RH ni une déclaration de conformité.

**Références :** [AI Act, règlement (UE) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/fra) · [RGPD, règlement (UE) 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj/fra) · [Guide du recrutement de la CNIL](https://www.cnil.fr/fr/le-guide-du-recrutement).
