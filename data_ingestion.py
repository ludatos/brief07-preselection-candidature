"""Export Parquet et chargement du lot de recrutement dans PostgreSQL."""

import argparse
from pathlib import Path

import pandas as pd
from pyarrow.parquet import read_metadata
from sqlalchemy import Connection, Engine, Table, func, inspect, select, text
from sqlalchemy.dialects.postgresql import insert

from schema_definition import (
    DimFormation,
    DimProfilCandidat,
    DimStrategieRecrutement,
    FactCandidature,
    creer_moteur,
)

DOSSIER_DATA = Path(__file__).resolve().parent / "data"
CHEMIN_CSV = DOSSIER_DATA / "recruitment_data.csv"
CHEMIN_PARQUET = DOSSIER_DATA / "donnees_assainies.parquet"

COLONNES = {
    "Age": "age",
    "Gender": "genre",
    "EducationLevel": "code_formation",
    "ExperienceYears": "annees_experience",
    "PreviousCompanies": "nb_entreprises_precedentes",
    "DistanceFromCompany": "distance_entreprise_km",
    "InterviewScore": "score_entretien",
    "SkillScore": "score_competences",
    "PersonalityScore": "score_personnalite",
    "RecruitmentStrategy": "code_strategie",
    "HiringDecision": "decision_embauche",
}
COLONNES_PROFIL = ["age", "genre", "annees_experience", "nb_entreprises_precedentes"]
FORMATIONS = {1: "Bachelor (type 1)", 2: "Bachelor (type 2)", 3: "Master", 4: "Doctorat"}
STRATEGIES = {1: "agressive", 2: "modérée", 3: "conservatrice"}


def selectionner_colonnes(donnees: pd.DataFrame) -> pd.DataFrame:
    if donnees.columns.has_duplicates:
        raise ValueError("Le lot contient des noms de colonnes en double.")
    absentes = set(COLONNES) - set(donnees.columns)
    if absentes:
        raise ValueError(f"Colonnes source manquantes : {', '.join(sorted(absentes))}")
    if donnees.empty:
        raise ValueError("Le lot ne contient aucune candidature.")
    return donnees.loc[:, list(COLONNES)]


def exporter_parquet(donnees: pd.DataFrame, chemin: Path = CHEMIN_PARQUET) -> Path:
    selectionner_colonnes(donnees).to_parquet(
        chemin, engine="pyarrow", compression="snappy", index=False
    )
    return chemin


def codes_et_libelles(
    donnees: pd.DataFrame, code: str, libelle: str, libelles: dict[int, str]
) -> pd.DataFrame:
    dimension = donnees[[code]].drop_duplicates().assign(
        **{libelle: lambda df: df[code].map(libelles)}
    )
    if dimension[libelle].isna().any():
        codes_inconnus = dimension.loc[dimension[libelle].isna(), code].tolist()
        raise ValueError(f"{code} : codes non documentés {codes_inconnus}")
    return dimension


def relier_dimension(
    connexion: Connection,
    faits: pd.DataFrame,
    table: Table,
    dimension: pd.DataFrame,
    colonnes_jointure: list[str],
    cle: str,
) -> pd.DataFrame:
    lignes = dimension.astype(object).where(dimension.notna(), None).to_dict("records")
    connexion.execute(insert(table).on_conflict_do_nothing(
        index_elements=colonnes_jointure
    ), lignes)

    # PostgreSQL attribue les identifiants ; on relit aussi ceux qui existaient déjà.
    cles = pd.read_sql(
        select(*(table.c[nom] for nom in [*colonnes_jointure, cle])), connexion
    )
    resultat = faits.merge(cles, on=colonnes_jointure, how="left", validate="many_to_one")
    if resultat[cle].isna().any():
        raise RuntimeError(f"Impossible de retrouver une clé pour {table.name}.")
    return resultat


def charger_parquet(engine: Engine, chemin: Path = CHEMIN_PARQUET) -> int:
    faits = selectionner_colonnes(pd.read_parquet(chemin, engine="pyarrow")).rename(
        columns=COLONNES
    )
    lots_dimensions = (
        (DimProfilCandidat.__table__, faits[COLONNES_PROFIL].drop_duplicates(),
         COLONNES_PROFIL, "profil_candidat_id"),
        (DimFormation.__table__,
         codes_et_libelles(faits, "code_formation", "libelle_formation", FORMATIONS),
         ["code_formation"], "formation_id"),
        (DimStrategieRecrutement.__table__,
         codes_et_libelles(faits, "code_strategie", "libelle_strategie", STRATEGIES),
         ["code_strategie"], "strategie_recrutement_id"),
    )
    table_faits = FactCandidature.__table__

    with engine.begin() as connexion:
        attendues = {table_faits.name, *(table.name for table, *_ in lots_dimensions)}
        absentes = attendues - set(inspect(connexion).get_table_names())
        if absentes:
            raise RuntimeError(
                f"Créer le schéma (phase 2) avant l'ingestion : {', '.join(sorted(absentes))}"
            )

        # Le verrou protège le contrôle de table vide contre deux chargements simultanés.
        connexion.execute(text("LOCK TABLE fact_candidature IN SHARE ROW EXCLUSIVE MODE"))
        if connexion.execute(select(1).select_from(table_faits).limit(1)).scalar() is not None:
            raise RuntimeError(
                "La table fact_candidature contient déjà des lignes. "
                "Chargement refusé pour éviter un doublon de lot sans identifiant source."
            )

        for table, dimension, colonnes_jointure, cle in lots_dimensions:
            faits = relier_dimension(connexion, faits, table, dimension, colonnes_jointure, cle)
        faits = faits.assign(nb_candidatures=1)
        colonnes_faits = [col.name for col in table_faits.columns if not col.primary_key]
        faits[colonnes_faits].to_sql(
            table_faits.name, connexion, if_exists="append", index=False, chunksize=500
        )
        total = connexion.execute(select(func.count()).select_from(table_faits)).scalar_one()
        if total != len(faits):
            raise RuntimeError(f"Nombre de faits inattendu : {total} au lieu de {len(faits)}.")
    return total


def verifier_chargement(engine: Engine, chemin: Path = CHEMIN_PARQUET) -> int:
    attendu = read_metadata(chemin).num_rows
    with engine.connect() as connexion:
        total = connexion.execute(
            select(func.count()).select_from(FactCandidature.__table__)
        ).scalar_one()
    if total != attendu:
        raise RuntimeError(f"PostgreSQL contient {total} candidatures ; Parquet en contient {attendu}.")
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["exporter", "charger", "verifier"])
    args = parser.parse_args()

    if args.action == "exporter":
        chemin = exporter_parquet(pd.read_csv(CHEMIN_CSV))
        print(f"Parquet Snappy écrit : {chemin}")
        return

    engine = creer_moteur()
    try:
        if args.action == "verifier":
            total = verifier_chargement(engine)
            print(f"PostgreSQL et Parquet : {total} candidatures chacun. Aucune insertion.")
        else:
            total = charger_parquet(engine)
            print(f"{total} candidatures chargées et vérifiées dans PostgreSQL.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
