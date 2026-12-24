"""Vetted authenticated encryption by cryptography.Fernet; no custom cipher."""
from cryptography.fernet import Fernet

def encrypt(content: bytes, key: str) -> bytes:
    return Fernet(key.encode("ascii")).encrypt(content)

def decrypt(token: bytes, key: str) -> bytes:
    return Fernet(key.encode("ascii")).decrypt(token)
