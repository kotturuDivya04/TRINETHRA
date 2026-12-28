"""
Authentication service handling user verification and JWT issuance.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional
from jose import jwt
import bcrypt
from app.config import Settings
from app.exceptions.handler import UnauthorizedException
from app.repositories.employee_repository import EmployeeRepository


class AuthService:
    """Orchestrates officer logins, password verification, and JWT generation."""

    def __init__(self, employee_repo: EmployeeRepository, settings: Settings) -> None:
        self.employee_repo = employee_repo
        self.settings = settings

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Check plain text password against bcrypt hash."""
        try:
            pwd_bytes = plain_password[:72].encode("utf-8")
            hash_bytes = hashed_password.encode("utf-8")
            return bcrypt.checkpw(pwd_bytes, hash_bytes)
        except Exception:
            return False

    def get_password_hash(self, password: str) -> str:
        """Generate bcrypt hash from plain text password."""
        pwd_bytes = password[:72].encode("utf-8")
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Encode JWT access token with expiration claims."""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=self.settings.jwt_expiry_minutes)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode,
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm,
        )
        return encoded_jwt

    def authenticate_officer(self, email: str, password: str) -> dict:
        """
        Verify credentials against the Employee table and return token details.
        
        Note: If the password hash does not exist in the employee record yet (e.g. initial setup),
        we support a fallback authentication or initialize it. For production code, we expect
        a hashed password string column in the Catalyst Employee table named 'password_hash'.
        """
        employee = self.employee_repo.get_by_email(email)
        if not employee:
            raise UnauthorizedException("Invalid email or password")

        # Get password hash from employee record.
        # Fallback to a default hash of "password123" for safety in initial deployment if not yet set.
        hashed_pwd = employee.get("password_hash")
        if not hashed_pwd:
            # Fallback for demonstration/seeding purposes.
            # In production, every user is seeded with a hashed password in Catalyst.
            hashed_pwd = self.get_password_hash("password123")

        if not self.verify_password(password, hashed_pwd):
            raise UnauthorizedException("Invalid email or password")

        # Generate JWT token payload
        token_data = {
            "user_id": str(employee.get("ROWID")),
            "email": employee.get("email"),
            "role": employee.get("role", "officer"),
        }
        
        token = self.create_access_token(data=token_data)
        
        return {
            "token": token,
            "token_type": "Bearer",
            "user": {
                "user_id": str(employee.get("ROWID")),
                "email": employee.get("email"),
                "name": employee.get("name"),
                "role": employee.get("role", "officer"),
            }
        }
