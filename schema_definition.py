"""Modele en etoile du data mart de recrutement."""

import os

from sqlalchemy import (
    CheckConstraint,
    Double,
    ForeignKey,
    Identity,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    create_engine,
    text,
)
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class DimProfilCandidat(Base):
    __tablename__ = "dim_profil_candidat"
    __table_args__ = (
        UniqueConstraint(
            "age",
            "genre",
            "annees_experience",
            "nb_entreprises_precedentes",
            name="uq_dim_profil_candidat_attributs",
            postgresql_nulls_not_distinct=True,
        ),
    )

    profil_candidat_id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    age: Mapped[int | None] = mapped_column(SmallInteger)
    genre: Mapped[int | None] = mapped_column(SmallInteger)
    annees_experience: Mapped[int | None] = mapped_column(SmallInteger)
    nb_entreprises_precedentes: Mapped[int | None] = mapped_column(SmallInteger)


class DimFormation(Base):
    __tablename__ = "dim_formation"

    formation_id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    code_formation: Mapped[int] = mapped_column(SmallInteger, unique=True)
    libelle_formation: Mapped[str] = mapped_column(Text)


class DimStrategieRecrutement(Base):
    __tablename__ = "dim_strategie_recrutement"

    strategie_recrutement_id: Mapped[int] = mapped_column(
        Integer, Identity(), primary_key=True
    )
    code_strategie: Mapped[int] = mapped_column(SmallInteger, unique=True)
    libelle_strategie: Mapped[str] = mapped_column(Text)


class FactCandidature(Base):
    __tablename__ = "fact_candidature"
    __table_args__ = (
        CheckConstraint(
            "decision_embauche IN (0, 1)", name="ck_fact_candidature_decision_binaire"
        ),
        CheckConstraint("nb_candidatures = 1", name="ck_fact_candidature_unitaire"),
    )

    candidature_id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    profil_candidat_id: Mapped[int] = mapped_column(
        ForeignKey("dim_profil_candidat.profil_candidat_id"), nullable=False
    )
    formation_id: Mapped[int] = mapped_column(
        ForeignKey("dim_formation.formation_id"), nullable=False
    )
    strategie_recrutement_id: Mapped[int] = mapped_column(
        ForeignKey("dim_strategie_recrutement.strategie_recrutement_id"), nullable=False
    )
    score_entretien: Mapped[int | None] = mapped_column(SmallInteger)
    score_competences: Mapped[int | None] = mapped_column(SmallInteger)
    score_personnalite: Mapped[int | None] = mapped_column(SmallInteger)
    distance_entreprise_km: Mapped[float | None] = mapped_column(Double)
    decision_embauche: Mapped[int | None] = mapped_column(SmallInteger)
    nb_candidatures: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))

    profil_candidat: Mapped[DimProfilCandidat] = relationship()
    formation: Mapped[DimFormation] = relationship()
    strategie_recrutement: Mapped[DimStrategieRecrutement] = relationship()


def creer_moteur() -> Engine:
    mot_de_passe = os.environ.get("RECRUTEMENT_DB_PASSWORD")
    if not mot_de_passe:
        raise SystemExit("Renseigner RECRUTEMENT_DB_PASSWORD dans le fichier .env.")

    url = URL.create(
        "postgresql+psycopg",
        username="recrutement_app",
        password=mot_de_passe,
        host="127.0.0.1",
        port=int(os.environ.get("POSTGRES_PORT") or "5432"),
        database="recrutement",
    )
    return create_engine(url)


if __name__ == "__main__":
    engine = creer_moteur()
    try:
        Base.metadata.create_all(engine)
    finally:
        engine.dispose()
    print("Schema PostgreSQL initialise.")
