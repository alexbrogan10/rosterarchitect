"""Shared helpers for the what-if roster simulators.

All simulators mutate the current SQLAlchemy session in-memory (flush, but
never commit) so the existing analytics engine can be reused unchanged to
score the "after" state, then roll everything back so nothing persists.
"""
from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy.orm import Session


@contextmanager
def hypothetical(db: Session):
    """Scope for what-if ORM mutations: the caller mutates + flushes + scores
    the "after" state inside this block; everything is rolled back on exit
    so nothing persists."""
    try:
        yield db
    finally:
        db.rollback()
