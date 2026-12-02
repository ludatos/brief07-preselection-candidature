# **Brief 7 : Conception d'un Data Mart Auditable & Conforme AI Act**

## Pipeline ETL/ELT de Bout en Bout, Diagnostic de Biais & Datasheet Réglementaire (Module 2\)

[**Datasets	1**](#datasets)

[Cadre du Projet : Ingénierie de Données de Bout en Bout & IA Éthique	2](#cadre-du-projet-:-ingénierie-de-données-de-bout-en-bout-&-ia-éthique)

[Contexte Métier & Finalité de l'Évaluation	2](#contexte-métier-&-finalité-de-l'évaluation)

[Compétences du Référentiel Officiel Atlas Évaluées	2](#compétences-du-référentiel-officiel-atlas-évaluées)

[Les Quatre Jeux de Données au Choix	3](#les-quatre-jeux-de-données-au-choix)

[Scénario A : Attribution d'Aides Sociales d'Urgence et Logement	3](#scénario-a-:-attribution-d'aides-sociales-d'urgence-et-logement)

[Scénario B : Présélection de Candidatures & Évaluation RH	3](#scénario-b-:-présélection-de-candidatures-&-évaluation-rh)

[Scénario C : Tarification & Souscription Prévoyance / Assurance Santé	4](#scénario-c-:-tarification-&-souscription-prévoyance-/-assurance-santé)

[Scénario D : Évaluation du Risque de Récidive Pénale (Système Type COMPAS)	4](#scénario-d-:-évaluation-du-risque-de-récidive-pénale-\(système-type-compas\))

[Cahier des Charges & Étapes de Réalisation	5](#cahier-des-charges-&-étapes-de-réalisation)

[Phase 1 : Cadrage Métier & Modélisation Dimensionnelle Kimball	5](#phase-1-:-cadrage-métier-&-modélisation-dimensionnelle-kimball)

[Phase 2 : Déclaration du Schéma & Persistance PostgreSQL avec SQLAlchemy	5](#phase-2-:-déclaration-du-schéma-&-persistance-postgresql-avec-sqlalchemy)

[Phase 3 : Pipeline de Data Preparation Avancée (Pandas & Scikit-Learn)	5](#phase-3-:-pipeline-de-data-preparation-avancée-\(pandas-&-scikit-learn\))

[Phase 4 : Format Pivot Apache Parquet & Ingestion Batch	6](#phase-4-:-format-pivot-apache-parquet-&-ingestion-batch)

[Phase 5 : Audit d'Équité (Fairness) & Conformité AI Act	6](#phase-5-:-audit-d'équité-\(fairness\)-&-conformité-ai-act)

[Phase 6 : Rédaction de la Datasheet for Dataset Réglementaire	6](#phase-6-:-rédaction-de-la-datasheet-for-dataset-réglementaire)

[Livrables Attendus et Critères d'Évaluation	7](#livrables-attendus-et-critères-d'évaluation)

[Livrables Obligatoires du Projet	7](#livrables-obligatoires-du-projet)

[Grille d'Évaluation par Compétence Atlas	7](#grille-d'évaluation-par-compétence-atlas)

# **Datasets** {#datasets}

* [household-prediction](https://www.kaggle.com/c/costa-rican-household-poverty-prediction/data)  
* [Predicting Hiring Decisions in Recruitment Data](https://www.kaggle.com/datasets/rabieelkharoua/predicting-hiring-decisions-in-recruitment-data)  
* [Medical Cost Personal Datasets \| Kaggle](https://www.kaggle.com/datasets/mirichoi0218/insurance)  
* [ProPublica COMPAS Recidivism Dataset](https://raw.githubusercontent.com/propublica/compas-analysis/master/compas-scores-two-years.csv)

# **Cadre du Projet : Ingénierie de Données de Bout en Bout & IA Éthique** {#cadre-du-projet-:-ingénierie-de-données-de-bout-en-bout-&-ia-éthique}

## **Contexte Métier & Finalité de l'Évaluation** {#contexte-métier-&-finalité-de-l'évaluation}

Dans l'exercice professionnel d'un ingénieur en intelligence artificielle ou d'un data engineer, les données ne sont jamais livrées propres, documentées et exemptes de biais. En application des règlements européens récents (RGPD et Règlement Européen sur l'Intelligence Artificielle \- EU AI Act), tout système d'IA à haut risque doit reposer sur des jeux de données d'entraînement et de validation traçables, représentatifs, audités contre les biais et stockés dans une infrastructure décisionnelle sécurisée et auditable.

Ce projet de synthèse du Module 2 vous place en situation d'autonomie complète d'ingénierie. Vous devez choisir un cas d'usage parmi quatre jeux de données bruts réels de l'entreprise, concevoir l'architecture dimensionnelle cible, développer le pipeline complet de nettoyage et d'assainissement, ingérer les flux dans une base relationnelle PostgreSQL, auditer rigoureusement les métriques d'équité (Fairness) et rédiger la Datasheet for Dataset officielle.

## **Compétences du Référentiel Officiel Atlas Évaluées** {#compétences-du-référentiel-officiel-atlas-évaluées}

* C1 (Niveau 1\) : Identifier, qualifier et structurer un jeu de données pour répondre aux besoins métiers et aux cas d'usage, en tenant compte des enjeux de représentativité, de gouvernance et de qualité de la donnée.  
* C3 (Niveau 2\) : Développer et automatiser un pipeline complet d'ingénierie des données hétérogènes intégrant détection d'outliers multivariés, traitement des données manquantes, encodage et stockage optimisé.  
* C2 (Niveau 1\) : Identifier et mesurer les risques éthiques et les discriminations indirectes (biais algorithmiques et variables proxies), conformément aux obligations de transparence et d'auditabilité du Règlement Européen sur l'IA (AI Act).  
* C7 (Niveau 1\) : Contribuer à la conception de l'architecture cible en modélisant un Schéma en Étoile (Star Schema) dénormalisé garantissant la rapidité des requêtes analytiques et l'intégrité relationnelle sous SQLAlchemy.

# **Les Quatre Jeux de Données au Choix** {#les-quatre-jeux-de-données-au-choix}

Chaque équipe choisit un cas d'usage parmi les quatre proposés ci-dessous. Tous ces jeux de données ont été volontairement injectés de données manquantes réalistes, d'incohérences de saisie, d'outliers multivariés et de biais démographiques.

## **Scénario A : Attribution d'Aides Sociales d'Urgence et Logement** {#scénario-a-:-attribution-d'aides-sociales-d'urgence-et-logement}

Contexte : Un organisme public souhaite auditer son algorithme de priorisation pour l'accès aux logements d'urgence et le versement des aides exceptionnelles aux foyers en difficulté.

* Variables présentes : Id, v2a1, hacdor, rooms, hacapo, v14a, refrig, v18q, v18q1, r4h1, r4h2, r4h3, r4m1, r4m2, r4m3, r4t1, r4t2, r4t3, tamhog, tamviv, escolari, rez\_esc, hhsize, paredblolad, paredzocalo, paredpreb, pareddes, paredmad, paredzinc, paredfibras, paredother, pisomoscer, pisocemento, pisoother, pisonatur, pisonotiene, pisomadera, techozinc, techoentrepiso, techocane, techootro, cielorazo, abastaguadentro, abastaguafuera, abastaguano, public, planpri, noelec, coopele, sanitario1, sanitario2, sanitario3, sanitario5, sanitario6, energcocinar1, energcocinar2, energcocinar3, energcocinar4, elimbasu1, elimbasu2, elimbasu3, elimbasu4, elimbasu5, elimbasu6, epared1, epared2, epared3, etecho1, etecho2, etecho3, eviv1, eviv2, eviv3, dis, male, female, estadocivil1, estadocivil2, estadocivil3, estadocivil4, estadocivil5, estadocivil6, estadocivil7, parentesco1, parentesco2, parentesco3, parentesco4, parentesco5, parentesco6, parentesco7, parentesco8, parentesco9, parentesco10, parentesco11, parentesco12, idhogar, hogar\_nin, hogar\_adul, hogar\_mayor, hogar\_total, dependency, edjefe, edjefa, meaneduc, instlevel1, instlevel2, instlevel3, instlevel4, instlevel5, instlevel6, instlevel7, instlevel8, instlevel9, bedrooms, overcrowding, tipovivi1, tipovivi2, tipovivi3, tipovivi4, tipovivi5, computer, television, mobilephone, qmobilephone, lugar1, lugar2, lugar3, lugar4, lugar5, lugar6, area1, area2, age, SQBescolari, SQBage, SQBhogar\_total, SQBedjefe, SQBhogar\_nin, SQBovercrowding, SQBdependency, SQBmeaned, agesq, Target.  
* Défis techniques : Forte proportion de valeurs manquantes sur les revenus non déclarés ; contradictions entre nombre d'enfants et composition familiale ; valeurs négatives de loyer.  
* Dilemme éthique : Risque de discrimination indirecte contre les familles monoparentales et biais territorial massif lié aux quartiers prioritaires (QPV).

## **Scénario B : Présélection de Candidatures & Évaluation RH**  {#scénario-b-:-présélection-de-candidatures-&-évaluation-rh}

Contexte : La direction des ressources humaines d'un grand groupe déploie un outil d'aide au tri automatique de milliers de CVs pour des postes d'ingénieurs et chefs de projets logiciels.

* Variables présentes : Age, Gender, EducationLevel, ExperienceYears, PreviousCompanies, DistanceFromCompany, InterviewScore, SkillScore, PersonalityScore, RecruitmentStrategy, HiringDecision.  
* Défis techniques : Trous de carrière non renseignés (données manquantes informatives) ; incohérences d'âge vs années d'expérience (ex. 23 ans avec 10 ans d'expérience ingénieur) ; scores de tests aberrants (\> 100).  
* Dilemme éthique : Le salaire précédent agit comme variable proxy pénalisant les femmes (écart salarial historique) ; surreprésentation des candidats masculins issus d'écoles d'élite.

## **Scénario C : Tarification & Souscription Prévoyance / Assurance Santé** {#scénario-c-:-tarification-&-souscription-prévoyance-/-assurance-santé}

Contexte : Une compagnie d'assurance mutualiste modernise son portail de souscription pour évaluer les surprimes ou les refus de garantie sur des contrats de prévoyance individuelle.

* Variables présentes : age, sex, bmi, children, smoker, region, charges.  
* Défis techniques : Non-réponse massive sur les antécédents médicaux déclaratifs ; valeurs d'IMC physiquement impossibles (IMC de 5 ou 180\) ; codes postaux mal formatés.  
* Dilemme éthique : Utilisation du code postal comme proxy de niveau socio-économique et d'espérance de vie ; risque de rupture d'égalité sur des pathologies non déclarées.

## 

## **Scénario D : Évaluation du Risque de Récidive Pénale (Système Type COMPAS)** {#scénario-d-:-évaluation-du-risque-de-récidive-pénale-(système-type-compas)}

Contexte : Une administration judiciaire expérimente un outil d'aide à la décision pour évaluer l'éligibilité à un aménagement de peine sous surveillance électronique (bracelet) pour des personnes condamnées.

* Variables présentes : id, name, first, last, compas\_screening\_date, sex, dob, age, age\_cat, race, juv\_fel\_count, decile\_score, juv\_misd\_count, juv\_other\_count, priors\_count, days\_b\_screening\_arrest, c\_jail\_in, c\_jail\_out, c\_case\_number, c\_offense\_date, c\_arrest\_date, c\_days\_from\_compas, c\_charge\_degree, c\_charge\_desc, is\_recid, r\_case\_number, r\_charge\_degree, r\_days\_from\_arrest, r\_offense\_date, r\_charge\_desc, r\_jail\_in, r\_jail\_out, violent\_recid, is\_violent\_recid, vr\_case\_number, vr\_charge\_degree, vr\_offense\_date, vr\_charge\_desc, type\_of\_assessment, decile\_score.1, score\_text, screening\_date, v\_type\_of\_assessment, v\_decile\_score, v\_score\_text, v\_screening\_date, in\_custody, out\_custody, priors\_count.1, start, end, event, two\_year\_recid.  
* Défis techniques : Déséquilibre de classe sévère (les récidives réelles représentent moins de 15 % des cas) ; doublons et saisies manuscrites tronquées.  
* Dilemme éthique : Risque majeur de disparité de taux de faux positifs (Equal Opportunity) pénalisant sévèrement les jeunes hommes issus de certains quartiers, même lorsqu'ils ne récidivent pas.

# 

# **Cahier des Charges & Étapes de Réalisation** {#cahier-des-charges-&-étapes-de-réalisation}

## **Phase 1 : Cadrage Métier & Modélisation Dimensionnelle Kimball** {#phase-1-:-cadrage-métier-&-modélisation-dimensionnelle-kimball}

Analysez la structure de votre jeu de données brut. Rédigez un schéma conceptuel en étoile (Star Schema) comportant obligatoirement une table de faits centrale (faits additifs et variables cibles) et au minimum trois tables de dimensions.

Documentez le dictionnaire des données : nom des colonnes, signification métier, clé primaire (PK) technique, clés étrangères (FK), et granularité de la table de faits.

## **Phase 2 : Déclaration du Schéma & Persistance PostgreSQL avec SQLAlchemy** {#phase-2-:-déclaration-du-schéma-&-persistance-postgresql-avec-sqlalchemy}

Dans un fichier schema\_definition.py, implémentez l'intégralité du modèle à l'aide de l'ORM SQLAlchemy. Vous devez déclarer :

* Les classes de chaque dimension avec clé primaire auto-générée.  
* La classe de la table de faits avec ses relations ForeignKey explicites vers les dimensions.  
* L'exécution automatique de la création des tables dans PostgreSQL via Base.metadata.create\_all(engine).

## **Phase 3 : Pipeline de Data Preparation Avancée (Pandas & Scikit-Learn)** {#phase-3-:-pipeline-de-data-preparation-avancée-(pandas-&-scikit-learn)}

Dans un script ou notebook data\_pipeline.py, concevez un pipeline étanche et reproductible :

* Diagnostic qualité : matrice et heatmap de complétude avec la bibliothèque missingno.  
* Imputation intelligente : exclusion formelle de l'imputation naïve aveugle ; mise en œuvre d'une imputation KNNImputer ou MICE / miceforest justifiée.  
* Détection d'anomalies multivariées : modélisation avec IsolationForest(contamination='auto') ; analyse de la distribution du score continu de décision et traitement des cas aberrants.  
* Détection des variables proxies : mesure des corrélations statistiques entre les variables sensibles et les variables autorisées.

## **Phase 4 : Format Pivot Apache Parquet & Ingestion Batch** {#phase-4-:-format-pivot-apache-parquet-&-ingestion-batch}

Exportez le jeu de données assaini au format binaire Parquet (donnees\_assainies.parquet) avec compression Snappy. Puis, développez le module d'ingestion qui découpe le DataFrame nettoyé en dimensions dédupliquées, calcule les clés techniques et alimente la table de faits dans PostgreSQL avec to\_sql(..., if\_exists='append').

## **Phase 5 : Audit d'Équité (Fairness) & Conformité AI Act** {#phase-5-:-audit-d'équité-(fairness)-&-conformité-ai-act}

Entraînez un modèle de référence (Random Forest ou Régression Logistique) sur les données assainies et auditez son comportement sur les attributs sensibles du scénario :

* Calculez le Disparate Impact Ratio (DIR) et vérifiez le respect de la règle des 80 % (\[0.80, 1.25\]).  
* Mesurez la Demographic Parity (\|Delta\_DP\|) et l'Equal Opportunity (\|Delta\_EO\|) à l'aide de la bibliothèque fairlearn.  
* Réalisez l'expérience 'Fairness through Unawareness' : montrez pourquoi la suppression directe des colonnes sensibles ne suffit pas à éliminer le biais.

## **Phase 6 : Rédaction de la Datasheet for Dataset Réglementaire** {#phase-6-:-rédaction-de-la-datasheet-for-dataset-réglementaire}

En exploitant le modèle officiel fourni dans DATASHEET\_TEMPLATE.md, complétez l'intégralité des huit sections de documentation du jeu de données (Motivation, Composition, Collecte, Prétraitements, Usages Recommandés, Distribution, Maintenance et Analyse d'Impact Éthique AI Act). Ce document constituera l'annexe légale de conformité de votre projet.

# 

# **Livrables Attendus et Critères d'Évaluation** {#livrables-attendus-et-critères-d'évaluation}

## **Livrables Obligatoires du Projet** {#livrables-obligatoires-du-projet}

* 1\. Le code source versionné dans un dépôt Git comprenant le pipeline de nettoyage, le schéma SQLAlchemy et le script d'ingestion.  
* 2\. Le fichier binaire Parquet intermédiaire issu de la phase de Data Preparation.  
* 3\. Le script de création de la base de données PostgreSQL et un export SQL (dump DDL) validant l'intégrité référentielle.  
* 4\. Un carnet de bord ou notebook Jupyter démontrant l'audit de nullité (missingno), la détection d'outliers (Isolation Forest) et l'audit d'équité (fairlearn).  
* 5\. Le fichier DATASHEET.md complété dans son intégralité selon les exigences de l'EU AI Act.  
* 6\. Une courte présentation orale (10 minutes) de restitution d'architecture devant jury.

## **Grille d'Évaluation par Compétence Atlas** {#grille-d'évaluation-par-compétence-atlas}

* C7 \- Architecture Dimensionnelle & SQLAlchemy (25%) : Qualité de la modélisation en étoile (Kimball), gestion des clés primaires/étrangères et respect des normes relationnelles.  
* C3 \- Pipeline Data Prep & Traitement des Outliers (30%) : Rigueur des imputations multivariées, pertinence de la détection d'anomalies avec Isolation Forest et efficacité du stockage Parquet.  
* C2 \- Audit Éthique, Biais & AI Act (25%) : Mesure rigoureuse des métriques d'équité (DIR, Delta\_DP, Delta\_EO) et qualité professionnelle de la Datasheet for Dataset.  
* C1 \- Cadrage Métier & Gouvernance (20%) : Justification des choix techniques, respect des contraintes d'intégrité et clarté de la restitution.