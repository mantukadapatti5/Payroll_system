import os
from datetime import datetime, timedelta

import jwt
from cryptography.fernet import Fernet
from django.conf import settings

ENCRYPTION_KEY = os.environ.get("FERNET_KEY") or Fernet.generate_key().decode()
FernetCipher = Fernet(ENCRYPTION_KEY.encode())


def encrypt_field(value: str) -> str:
    return FernetCipher.encrypt(value.encode()).decode()


def decrypt_field(value: str) -> str:
    return FernetCipher.decrypt(value.encode()).decode()


def generate_jwt_token(user_id: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_jwt_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
