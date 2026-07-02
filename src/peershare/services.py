"""Application service layer: the upload/download workflow.

This is the single implementation of the logic that used to be
duplicated (with subtle divergences) between ``main_server.py`` and
``client_server.py``. Both the coordinator and peer routes call into
this module.
"""
from __future__ import annotations

import os
import uuid
from dataclasses import dataclass

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from .blockchain import Blockchain, FileRecord
from .crypto import cleanup, decrypt_file, encrypt_file
from .storage.base import StorageBackend, StorageError
from .validation import allowed_extension, get_extension, matches_file_signature


class UploadError(Exception):
    """Raised for any user-facing failure during upload."""


class DownloadError(Exception):
    """Raised for any user-facing failure during download."""


@dataclass
class UploadResult:
    file_hash: str
    block_index: int


@dataclass
class DownloadResult:
    file_path: str
    download_name: str


def handle_upload(
    *,
    uploaded_file: FileStorage,
    sender: str,
    receiver: str,
    passphrase: str,
    upload_folder: str,
    allowed_extensions: set[str],
    storage: StorageBackend,
    blockchain: Blockchain,
) -> UploadResult:
    if not uploaded_file or uploaded_file.filename == "":
        raise UploadError("No file selected for uploading.")

    if not allowed_extension(uploaded_file.filename, allowed_extensions):
        allowed = ", ".join(sorted(allowed_extensions))
        raise UploadError(f"Unsupported file type. Allowed types: {allowed}.")

    if not sender or not receiver:
        raise UploadError("Sender and receiver names are required.")
    if not passphrase:
        raise UploadError("An encryption key is required.")

    extension = get_extension(uploaded_file.filename)
    safe_name = secure_filename(uploaded_file.filename) or f"upload.{extension}"
    # A random prefix avoids collisions/overwrites between concurrent
    # uploads that happen to share a filename.
    unique_name = f"{uuid.uuid4().hex}_{safe_name}"

    os.makedirs(upload_folder, exist_ok=True)
    plaintext_path = os.path.join(upload_folder, unique_name)
    uploaded_file.save(plaintext_path)

    if not matches_file_signature(plaintext_path, extension):
        cleanup(plaintext_path)
        raise UploadError("File content does not match its extension.")

    encrypted_path = None
    try:
        encrypted_path = encrypt_file(plaintext_path, passphrase)
        file_hash = storage.add(encrypted_path)
    except StorageError as exc:
        raise UploadError(str(exc)) from exc
    finally:
        cleanup(plaintext_path, encrypted_path)

    record = FileRecord(
        sender=sender,
        receiver=receiver,
        file_hash=file_hash,
        original_filename=safe_name,
        content_type=uploaded_file.mimetype or "",
    )
    block_index = blockchain.add_file(record)

    return UploadResult(file_hash=file_hash, block_index=block_index)


def _find_original_filename(blockchain: Blockchain, file_hash: str) -> str | None:
    for block in reversed(blockchain.chain):
        if block.get("file_hash") == file_hash:
            return block.get("original_filename") or None
    return None


def handle_download(
    *,
    file_hash: str,
    passphrase: str,
    download_folder: str,
    storage: StorageBackend,
    blockchain: Blockchain,
) -> DownloadResult:
    if not file_hash:
        raise DownloadError("No file hash provided.")
    if not passphrase:
        raise DownloadError("No decryption key provided.")

    os.makedirs(download_folder, exist_ok=True)
    encrypted_path = os.path.join(download_folder, f"{file_hash}.aes")
    decrypted_path = os.path.join(download_folder, file_hash)

    try:
        storage.get(file_hash, encrypted_path)
        decrypt_file(encrypted_path, decrypted_path, passphrase)
    except StorageError as exc:
        cleanup(encrypted_path, decrypted_path)
        raise DownloadError(str(exc)) from exc
    finally:
        cleanup(encrypted_path)

    original_filename = _find_original_filename(blockchain, file_hash)
    if original_filename:
        final_path = os.path.join(download_folder, f"{file_hash}_{original_filename}")
        os.replace(decrypted_path, final_path)
        download_name = original_filename
    else:
        final_path = decrypted_path
        download_name = file_hash

    return DownloadResult(file_path=final_path, download_name=download_name)
