"""Abstract storage backend contract.

Any content-addressed storage system (local disk, IPFS, S3, etc.) can be
plugged in by implementing this interface, decoupling the rest of the
application from a specific storage technology.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class StorageError(Exception):
    """Raised when a storage backend fails to store or retrieve content."""


class StorageBackend(ABC):
    """Content-addressed storage: put bytes in, get a content ID back."""

    @abstractmethod
    def add(self, file_path: str) -> str:
        """Store the file at ``file_path`` and return a content identifier."""
        raise NotImplementedError

    @abstractmethod
    def get(self, content_id: str, dest_path: str) -> None:
        """Fetch the content addressed by ``content_id`` into ``dest_path``."""
        raise NotImplementedError

    @property
    @abstractmethod
    def name(self) -> str:
        """Human readable backend name, e.g. 'local' or 'ipfs'."""
        raise NotImplementedError
