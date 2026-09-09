"""SQLAlchemy Declarative Base for all PostgreSQL persistence models.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base declarative class for all domain and evidence persistence models."""
    pass
