# app/utils/password.py
from passlib.context import CryptContext

# Use argon2 as primary, bcrypt as fallback (for legacy users)
pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto"  # auto-deprecate weaker schemes later
)

class PasswordHandler:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)