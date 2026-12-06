"""Authentication service handling registration, login, and profile retrieval."""

from __future__ import annotations

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.error_handlers import AppError
from app.utils.security import generate_auth_token, hash_password, verify_password
from app.utils.validators import sanitize_text


class AuthService:
    """Encapsulates user account creation and credential verification."""

    @staticmethod
    def register_user(payload: dict[str, str]) -> dict[str, object]:
        username = sanitize_text(payload.get("username"), 64)
        email = sanitize_text(payload.get("email"), 120).lower()
        password = payload.get("password") or ""

        if len(username) < 3:
            raise AppError(
                "Username must be at least 3 characters.", status_code=422, code="INVALID_USERNAME"
            )
        if "@" not in email or "." not in email:
            raise AppError(
                "A valid email address is required.", status_code=422, code="INVALID_EMAIL"
            )
        if len(password) < 8:
            raise AppError(
                "Password must be at least 8 characters.", status_code=422, code="WEAK_PASSWORD"
            )

        if UserRepository.get_by_username(username):
            raise AppError(
                "Username is already registered.", status_code=409, code="USERNAME_TAKEN"
            )
        if UserRepository.get_by_email(email):
            raise AppError(
                "Email address is already registered.", status_code=409, code="EMAIL_TAKEN"
            )

        role = payload.get("role", "farmer")
        if role not in {"farmer", "agronomist"}:
            role = "farmer"

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            full_name=sanitize_text(payload.get("full_name", ""), 120),
            role=role,
            village=sanitize_text(payload.get("village", "Bengaluru Rural"), 120),
            district=sanitize_text(payload.get("district", ""), 120),
            preferred_language=sanitize_text(payload.get("preferred_language", "en"), 16) or "en",
        )
        created = UserRepository.create(user)
        token = generate_auth_token(created.id, created.role)
        return {"user": created.to_dict(), "access_token": token, "token_type": "Bearer"}

    @staticmethod
    def login_user(identifier: str, password: str) -> dict[str, object]:
        if not identifier or not password:
            raise AppError(
                "Username/email and password are required.",
                status_code=422,
                code="MISSING_CREDENTIALS",
            )

        user = UserRepository.get_by_username_or_email(identifier)
        if not user or not verify_password(user.password_hash, password):
            raise AppError(
                "Invalid username/email or password.", status_code=401, code="INVALID_CREDENTIALS"
            )
        if not user.is_active:
            raise AppError("User account is disabled.", status_code=403, code="ACCOUNT_DISABLED")

        token = generate_auth_token(user.id, user.role)
        return {"user": user.to_dict(), "access_token": token, "token_type": "Bearer"}

    @staticmethod
    def get_profile(user_id: int) -> dict[str, object]:
        user = UserRepository.get_by_id(user_id)
        if not user:
            raise AppError("User not found.", status_code=404, code="USER_NOT_FOUND")
        return user.to_dict()
