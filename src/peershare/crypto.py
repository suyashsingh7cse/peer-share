"""Encryption helpers.

The original implementation recovered a file's extension by appending it
as the last line of the *plaintext* before encrypting, then reading the
last line back after decrypting. That's fragile: it corrupts binary files
whose final bytes can be mis-split at a newline, and it mixes metadata
into file content. Here, the original filename is instead carried as
metadata on the blockchain record itself (see ``blockchain.py``), so the
file bytes are never modified before encryption.
"""
from __future__ import annotations

import os

import pyAesCrypt

from .storage.base import StorageError


class CryptoError(StorageError):
    """Raised when encryption or decryption fails."""


def encrypt_file(file_path: str, passphrase: str, buffer_size: int = 64 * 1024) -> str:
    """Encrypt ``file_path`` in place, returning the new ``.aes`` path."""
    encrypted_path = file_path + ".aes"
    try:
        pyAesCrypt.encryptFile(file_path, encrypted_path, passphrase, buffer_size)
    except Exception as exc:  # pyAesCrypt raises plain Exception/ValueError
        raise CryptoError(f"Encryption failed: {exc}") from exc
    return encrypted_path


def decrypt_file(encrypted_path: str, dest_path: str, passphrase: str, buffer_size: int = 64 * 1024) -> None:
    """Decrypt ``encrypted_path`` into ``dest_path``."""
    try:
        pyAesCrypt.decryptFile(encrypted_path, dest_path, passphrase, buffer_size)
    except ValueError as exc:
        # pyAesCrypt raises ValueError on wrong password / corrupted data / bad HMAC.
        raise CryptoError("Decryption failed: wrong key or corrupted file.") from exc
    except Exception as exc:
        raise CryptoError(f"Decryption failed: {exc}") from exc


def cleanup(*paths: str) -> None:
    """Best-effort removal of temporary files."""
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass
