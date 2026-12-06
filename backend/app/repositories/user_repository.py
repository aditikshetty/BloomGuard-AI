"""Repository for User persistence and lookup queries."""

from __future__ import annotations

from sqlalchemy import or_

from app.extensions import db
from app.models.user import User


class UserRepository:
    """Encapsulates all database operations on User records."""

    @staticmethod
    def get_by_id(user_id: int) -> User | None:
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_username(username: str) -> User | None:
        return User.query.filter_by(username=username).first()

    @staticmethod
    def get_by_email(email: str) -> User | None:
        return User.query.filter_by(email=email.lower()).first()

    @staticmethod
    def get_by_username_or_email(identifier: str) -> User | None:
        lowered = identifier.strip().lower()
        return User.query.filter(
            or_(User.username == identifier.strip(), User.email == lowered)
        ).first()

    @staticmethod
    def create(user: User) -> User:
        db.session.add(user)
        db.session.commit()
        return user
