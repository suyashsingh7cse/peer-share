"""Zero-dependency, content-addressed local storage backend.

Files are stored on disk keyed by the SHA-256 hash of their contents,
mirroring the addressing scheme IPFS uses (a CID), so the rest of the
application (blockchain records, download-by-hash flow) works identically
regardless of which backend is active. This lets the whole project run
end-to-end with no external services, which matters a lot for anyone
cloning the repo to try it out.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from .base import StorageBackend, StorageError


class LocalStorageBackend(StorageBackend):
    """Stores blobs under ``<root>/<sha256-hash>``."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    @property
    def name(self) -> str:
        return "local"

    @staticmethod
    def _hash_file(file_path: Path) -> str:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def add(self, file_path: str) -> str:
        source = Path(file_path)
        if not source.is_file():
            raise StorageError(f"No such file: {file_path}")

        content_id = self._hash_file(source)
        destination = self.root / content_id
        if not destination.exists():
            shutil.copyfile(source, destination)
        return content_id

    def get(self, content_id: str, dest_path: str) -> None:
        source = self.root / content_id
        if not source.is_file():
            raise StorageError(f"Content not found for id: {content_id}")
        shutil.copyfile(source, dest_path)
